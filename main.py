"""
main.py — Orquestador maestro del pipeline (Fases 1–5 y Fase 6A).

Ejecuta las Fases 1–5 (ingesta, limpieza textual, filtrado temporal/geográfico,
validación geoespacial y exportación/auditoría final) y la Fase 6A (auditoría de
fuentes exógenas, unidades espaciales/tasas cantonales y series exógenas
mensuales) dentro del mismo proceso de Python.

Uso interactivo (sin argumentos):
    python main.py

Uso no interactivo (banderas CLI):
    python main.py --todo
    python main.py --todo --incluir-auditoria
    python main.py --fase 1-5
    python main.py --fase 6a
    python main.py --fase 6a --incluir-auditoria
    python main.py --modulo-fase6a unidades_espaciales
"""

from __future__ import annotations

import argparse
import sys
from typing import Callable

# ── Imports Fase 1: Ingesta ──
# Importa las funciones encargadas de cargar los datos originales
# de homicidios y guardar una copia intermedia con los nombres de
# las columnas estandarizados.
# Sintaxis `from paquete.modulo import funcion`:
#   src.ingesta.cargar_datos → equivale a la ruta src/ingesta/cargar_datos.py
#   (en Python las carpetas se separan con puntos "." al importar).
from src.ingesta.cargar_datos import (
    cargar_homicidios_raw,
    guardar_intermedio_renombrado,
)

# ── Imports Fase 2: Limpieza textual ──
# Importa las funciones de normalización de texto (strip + upper + unidecode)
# y la auditoría de caracteres especiales (tildes, eñes, diéresis).
from src.limpieza.normalizar_texto import (
    normalizar_todas_columnas,
    guardar_intermedio_normalizado,
)
from src.reportes.auditoria_caracteres import auditar_caracteres_especiales

# ── Imports Fase 3: Filtrado temporal y geográfico ──
# Importa las funciones de filtrado por año y exclusión de Galápagos,
# así como el reporte de control que audita los conteos en cada paso.
from src.limpieza.filtros import (
    convertir_anio_a_entero,
    excluir_galapagos,
    filtrar_anio,
    guardar_insular,
    guardar_intermedio_filtrado,
)
from src.reportes.reporte_control import imprimir_conteos

# ── Imports Fase 4: Validación Geoespacial ──
# Importa los módulos del pipeline geoespacial completo:
# cartografía, creación de puntos, auditoría topológica,
# algoritmo reparador (4 escenarios) y ensamblaje final.
from src.validacion_geo.cartografia import (
    cargar_mapa_cantonal,
    cargar_mapa_galapagos,
)
from src.validacion_geo.ensamblaje import (
    ensamblar_base_final,
    guardar_artefactos_geo,
    imprimir_reporte_geo,
)
from src.validacion_geo.geometrias import (
    auditar_punto_en_poligono,
    crear_geodataframe_puntos,
    separar_por_formato,
)
from src.validacion_geo.insular import (
    construir_resumen_galapagos,
    validar_registros_galapagos,
)
from src.validacion_geo.reparacion import reparar_coordenadas_corruptas

# ── Imports Fase 5: Etiquetado Final, Exportación y Visualización ──
# Importa las librerías de tipos (`gpd`, `pd`) y los tres submódulos finales (Pasos 5.1 a 5.6):
#   1. exportador.py        → selección de 21 columnas, tipado estricto y escritura CSV/Parquet/GeoPackage.
#   2. metricas_pipeline.py → auditoría estadística del ciclo de vida completo (JSON + Markdown + consola).
#   3. mapa_diagnostico.py  → figuras cartográficas desatendidas (`Agg`) en alta resolución (300 DPI).
import geopandas as gpd
import pandas as pd

from src.exportacion.exportador import (
    exportar_todos_formatos,
    seleccionar_y_estandarizar_columnas,
)
from src.ingesta.config import (
    INTERIM_INSULAR_EXCLUIDO,
    PROCESSED_GEORREFERENCIADO,
    SALIDA_MAPA_GALAPAGOS,
    SALIDA_PARQUET_GALAPAGOS,
)
from src.reportes.metricas_pipeline import (
    ResumenAuditoriaPipeline,
    generar_auditoria_pipeline,
)
from src.visualizacion.mapa_diagnostico import (
    generar_mapa_diagnostico,
    generar_mapa_galapagos,
)

# ── Imports Fase 6A: Unidades espaciales, tasas y series exógenas ──
from src.eda_espaciotemporal.auditar_exogenas import main as auditar_exogenas_main
from src.eda_espaciotemporal.ejecutar_fase6a import ejecutar_fase6a
from src.eda_espaciotemporal.series_exogenas import main as series_exogenas_main
from src.eda_espaciotemporal.unidades_espaciales import main as unidades_espaciales_main

MODULOS_FASE6A: tuple[str, ...] = (
    "auditar_exogenas",
    "unidades_espaciales",
    "series_exogenas",
)

#pipeline = proceso general que coordina las etapas de preprocesamiento.
#ingesta = módulo encargado de cargar los datos originales.


# ¿Por qué todos los parámetros de `ejecutar_exportacion_final` tienen `| None = None`?
#   • `pd.DataFrame | None = None` indica un parámetro OPCIONAL: puede recibir el objeto en
#     memoria (cuando lo llama `main()` tras terminar la Fase 4) o puede omitirse (`None`).
#   • Si se omite, la propia función carga automáticamente desde disco los artefactos Parquet
#     y el shapefile cantonal, permitiendo re-ejecutar solo la etapa final sin repetir Fases 1-4.
def ejecutar_exportacion_final(
    df_georreferenciado: pd.DataFrame | None = None,
    mapa_cantones: gpd.GeoDataFrame | None = None,
    df_insular: pd.DataFrame | None = None,
    mapa_galapagos: gpd.GeoDataFrame | None = None,
    n_brutos_iniciales: int | None = None,
    n_excluidos_temporal: int | None = None,
    n_excluidos_insular: int | None = None,
    n_universo_filtrado: int | None = None,
    n_geo_correctos: int | None = None,
    n_rescatados_algoritmo: int | None = None,
    n_limbo_retenidos: int | None = None,
    n_descartados_irreversibles: int | None = None,
    detalle_escenarios: dict[str, int] | None = None,
) -> tuple[pd.DataFrame, ResumenAuditoriaPipeline]:
    """
    Orquesta los Pasos 5.1 a 5.6 (Etiquetado Final, Exportación, Auditoría y Mapas).

    Puede invocarse al final de `main()` pasando los objetos en memoria, o bien de
    manera independiente (`ejecutar_exportacion_final()`) leyendo `data/processed/homi_georreferenciado.parquet`.
    La trazabilidad espacial y visual de Galápagos corre de forma estrictamente separada
    para no alterar ni contaminar `homi_final.parquet` ni las 3 ecuaciones de balance continental.
    """
    print("=" * 60)
    print("  FASE 5: ETIQUETADO FINAL, EXPORTACIÓN Y VISUALIZACIÓN")
    print("=" * 60)

    # Carga perezosa (lazy fallback): solo lee de disco si el dato no vino ya en RAM.
    if df_georreferenciado is None:
        df_georreferenciado = pd.read_parquet(PROCESSED_GEORREFERENCIADO)

    if mapa_cantones is None:
        mapa_cantones = cargar_mapa_cantonal()

    # Paso 5.1: Proyecta únicamente las 21 columnas limpias, renombra `lat_num`/`lon_num`
    # hacia `latitud`/`longitud`, descarta `ID_temp` y convierte cada columna a su dtype óptimo.
    df_etiquetado = seleccionar_y_estandarizar_columnas(df_georreferenciado)

    # Pasos 5.2, 5.3 y 5.4: Persiste simultáneamente CSV (UTF-8), Parquet (Snappy) y GeoPackage (EPSG:4326).
    exportar_todos_formatos(df_etiquetado)

    # Trazabilidad espacial y visual de Galápagos (estrictamente separada de la base continental):
    # Valida los registros de `homi_insular_excluido.parquet` contra los 3 cantones insulares,
    # exporta `homi_galapagos_referencia.parquet` y genera `mapa_diagnostico_galapagos.png`.
    trazabilidad_galapagos: dict | None = None
    if df_insular is None and INTERIM_INSULAR_EXCLUIDO.exists():
        df_insular = pd.read_parquet(INTERIM_INSULAR_EXCLUIDO)

    if df_insular is not None:
        if mapa_galapagos is None:
            mapa_galapagos = cargar_mapa_galapagos()
        gdf_galapagos = validar_registros_galapagos(
            df_insular=df_insular,
            mapa_galapagos=mapa_galapagos,
            ruta_salida=SALIDA_PARQUET_GALAPAGOS,
        )
        ruta_mapa_galapagos = generar_mapa_galapagos(
            eventos=gdf_galapagos,
            mapa_galapagos=mapa_galapagos,
            ruta_salida=SALIDA_MAPA_GALAPAGOS,
        )
        trazabilidad_galapagos = construir_resumen_galapagos(
            datos_galapagos=gdf_galapagos,
            mapa_galapagos=mapa_galapagos,
            ruta_referencia=SALIDA_PARQUET_GALAPAGOS,
            ruta_mapa=ruta_mapa_galapagos,
        )

    # Paso 5.5: Calcula métricas extremo a extremo, verifica cuadre contable y escribe JSON + Markdown.
    resumen_auditoria = generar_auditoria_pipeline(
        df_final=df_etiquetado,
        n_brutos_iniciales=n_brutos_iniciales,
        n_excluidos_temporal=n_excluidos_temporal,
        n_excluidos_insular=n_excluidos_insular,
        n_universo_filtrado=n_universo_filtrado,
        n_geo_correctos=n_geo_correctos,
        n_rescatados_algoritmo=n_rescatados_algoritmo,
        n_limbo_retenidos=n_limbo_retenidos,
        n_descartados_irreversibles=n_descartados_irreversibles,
        detalle_escenarios=detalle_escenarios,
        trazabilidad_galapagos=trazabilidad_galapagos,
    )

    # Paso 5.6: Renderiza el mapa diagnóstico continental sobre cantones y provincias disueltas a 300 DPI.
    generar_mapa_diagnostico(df_etiquetado, mapa_cantones)

    # Devuelve una tupla `(DataFrame_final, ResumenAuditoriaPipeline)` para inspección o tests.
    return df_etiquetado, resumen_auditoria


def ejecutar_fases_1_a_5() -> int:
    """Ejecuta el pipeline completo de preprocesamiento (Fases 1 a 5)."""

    # ── FASE 1: Ingesta y Renombrado ──
    # Carga los datos originales de homicidios y guarda
    # una versión intermedia con las columnas renombradas.
    df = cargar_homicidios_raw()         # Lee el CSV crudo, renombra las 21 columnas y la devuelvo.
    guardar_intermedio_renombrado(df)    # Guarda data/interim/homi_renombrado.parquet.

    # ── FASE 2: Limpieza y Normalización Textual ──
    # Aplica strip() + upper() + unidecode() a las 13 columnas de texto.
    # Equivale al bloque mutate() con iconv() + str_trim() + str_to_upper() del R.
    df = normalizar_todas_columnas(df)   # MAYÚSCULAS + sin tildes/eñes + sin espacios extra; obtengo un df actualizado.
    auditar_caracteres_especiales(df)    # pasa un verificador (regex) que no haya quedado ni una tilde, enie, dieresis. Devuleve un data class a manera informe
    guardar_intermedio_normalizado(df)   # Guarda el checkpoint data/interim/homi_normalizado.parquet.

    # ── FASE 3: Filtrado temporal y geográfico ──
    # Aplica los filtros de año (<=2024) y excluye cantones insulares.
    # Equivale al bloque filter() del R (líneas 132-150).
    print("=" * 60)
    print("  FASE 3: FILTRADO TEMPORAL Y GEOGRÁFICO")
    print("=" * 60)

    # Guardamos una "foto" (.copy()) de la tabla antes de cada paso, para que
    # al final `imprimir_conteos` pueda comparar cuántos registros había en cada tapa.
    df_entrada_fase3 = df.copy()

    # Paso 3.1: Conversión de anio_hecho a entero
    df = convertir_anio_a_entero(df) #convierte y elimina filas si el anio no es válido
    df_post_conversion = df.copy() # botengo una copia

    # Paso 3.2: Filtro temporal (anio_hecho <= 2024)
    df = filtrar_anio(df) # ANIO_MAXIMO = 2024
    df_post_filtro_anio = df.copy() # luego vuelvo a sacar copia para auditar

    # Pasos 3.3 y 3.4: Exclusión de Galápagos + separación insular
    # `excluir_galapagos` devuelve 2 tablas a la vez; las recibimos separadas por coma.
    df_continental, df_insular = excluir_galapagos(df)
    guardar_insular(df_insular)  # Guarda los insulares aparte para no perder trazabilidad.

    # Paso 3.5: Reporte de conteos (auditoría de integridad)
    # Comprueba que: originales == eliminados + insulares + continentales.
    imprimir_conteos(
        df_original=df_entrada_fase3,
        df_post_conversion=df_post_conversion,
        df_post_filtro_anio=df_post_filtro_anio,
        df_continental=df_continental,
        df_insular=df_insular,
    )

    # Paso 3.6: Guardar intermedio continental filtrado
    guardar_intermedio_filtrado(df_continental)  # data/interim/homi_filtrado_2024.parquet

    # ── FASE 4: Validación Geoespacial Completa ──
    # Corresponde a las Fases R 5-9 (líneas 206-484).
    print("=" * 60)
    print("  FASE 4: VALIDACIÓN GEOESPACIAL COMPLETA")
    print("=" * 60)

    # Pasos 4.1–4.2: Carga y homologación del mapa cantonal
    # Abre nxcantones.shp (la ruta en config.py), pasa a EPSG:4326 en base WGS84 (ve al mundo como un elipsoide) ( como maneja las coordenadas)
    # #, repara polígonos (automaticamente a aprte de corregir errores de tipeo) y quita Galápagos.
    mapa = cargar_mapa_cantonal() # adicionalmente especifica las 3 antiguas Zonas No Delimitadas a sus cantones

    # Paso 4.3: Crear GeoDataFrame de puntos desde coordenadas
    # Convierte latitud/longitud en objetos geométricos Point (en unca capa aislada) y asigna ID_temp.
    gdf_puntos = crear_geodataframe_puntos(df_continental)
    n_entrada_fase4 = len(gdf_puntos)  # Total de puntos que entraron a validarse.

    # Paso 4.4: Primera auditoría topológica (sjoin vectorizado)
    # Separa los que caen DENTRO de su cantón (geo_correctos) vs. FUERA (geo_corregir).
    geo_correctos, geo_corregir = auditar_punto_en_poligono(gdf_puntos, mapa)

    # Paso 4.5: Separar por formato decimal ######
    # De los que cayeron fuera: ¿tienen punto decimal (limbo) o les falta (a reparar)?
    limbo_formato_correcto, geo_corregir_decimales = separar_por_formato(
        geo_corregir
    )

    # Paso 4.6: Algoritmo reparador de coordenadas corruptas (4 escenarios)
    # Prueba en orden: X.XXX → 0.XXX → -X.XXX → -0.XXX y valida cada intento con sjoin.
    esc1, esc2, esc3, esc4, no_reparados = reparar_coordenadas_corruptas(
        geo_corregir_decimales, mapa
    )
    # Suma total de casos rescatados entre los 4 escenarios.
    n_reparados_total = sum(len(d) for d in [esc1, esc2, esc3, esc4])

    # Paso 4.7: Ensamblaje y limpieza final
    # Une correctos + reparados + limbo, borra columnas auxiliares y filtra NaN.
    df_georreferenciado = ensamblar_base_final(
        geo_correctos=geo_correctos,
        reparados_esc1=esc1,
        reparados_esc2=esc2,
        reparados_esc3=esc3,
        reparados_esc4=esc4,
        limbo_formato_correcto=limbo_formato_correcto, #tienen la coordenada bien escrita pero caenfuera de catones
        no_reparados=no_reparados,
    )

    # Paso 4.8: Exportar artefactos Parquet
    # Guarda geo_correctos.parquet (interim) y homi_georreferenciado.parquet (processed).
    guardar_artefactos_geo(geo_correctos, df_georreferenciado)

    # Reporte estadístico de la Fase 4
    imprimir_reporte_geo(
        n_procesados=n_entrada_fase4,
        n_correctos=len(geo_correctos),
        n_reparados_total=n_reparados_total,
        n_limbo=len(limbo_formato_correcto),
        n_no_reparados=len(no_reparados),
        n_final=len(df_georreferenciado),
    )

    # ── FASE 5: Etiquetado final, exportación multiformato, auditoría y mapa ──
    # Corresponde a las Fases R 10-13 (líneas 486-627): concluye la migración completa.
    # Armamos un diccionario con cuántos registros rescató individualmente cada uno
    # de los 4 escenarios decimales para dejarlo documentado en `auditoria_pipeline.json`.
    detalle_escenarios = {
        "escenario_1_positivo_entero": len(esc1),
        "escenario_2_positivo_cero": len(esc2),
        "escenario_3_negativo_entero": len(esc3),
        "escenario_4_negativo_cero": len(esc4),
    }
    # Pasamos los objetos ya cargados en memoria (`df_georreferenciado`, `mapa`) y los
    # conteos exactos de cada etapa para verificar el cuadre contable de extremo a extremo.
    ejecutar_exportacion_final(
        df_georreferenciado=df_georreferenciado,
        mapa_cantones=mapa,
        df_insular=df_insular,
        n_brutos_iniciales=len(df_entrada_fase3),                                # Total inicial (Fase 1)
        n_excluidos_temporal=len(df_entrada_fase3) - len(df_post_filtro_anio),   # Excluidos por año > 2024 o NaN
        n_excluidos_insular=len(df_insular),                                     # Excluidos por Galápagos
        n_universo_filtrado=len(df_continental),                                 # Universo continental 2010-2024
        n_geo_correctos=len(geo_correctos),                                      # Validados al 1er sjoin
        n_rescatados_algoritmo=n_reparados_total,                                # Rescatados por los 4 escenarios
        n_limbo_retenidos=len(limbo_formato_correcto),                           # Con punto decimal retenidos
        n_descartados_irreversibles=len(df_continental) - len(df_georreferenciado),  # Irrecuperables excluidos
        detalle_escenarios=detalle_escenarios,
    )

    print("\n[OK] Pipeline completo (Fases 1 a 5) ejecutado exitosamente.")
    return 0


def ejecutar_fase_6a(*, incluir_auditoria: bool = False) -> int:
    """Ejecuta la Fase 6A en proceso mediante `ejecutar_fase6a(...)`."""
    print("=" * 60)
    etiqueta = (
        "FASE 6A: AUDITORIA + UNIDADES ESPACIALES + SERIES EXOGENAS"
        if incluir_auditoria
        else "FASE 6A: UNIDADES ESPACIALES + SERIES EXOGENAS"
    )
    print(f"  {etiqueta}")
    print("=" * 60)

    resultado = ejecutar_fase6a(incluir_auditoria=incluir_auditoria)
    if resultado.exit_code == 0:
        print("\n[OK] Fase 6A ejecutada exitosamente.")
    else:
        print(
            f"\n[ERROR] Fase 6A termino con codigo de salida {resultado.exit_code}.",
            file=sys.stderr,
        )
    return resultado.exit_code


def ejecutar_modulo_fase_6a(modulo: str) -> int:
    """Ejecuta un módulo individual de Fase 6A en proceso con rutas por defecto."""
    despachadores: dict[str, Callable[[list[str] | None], int]] = {
        "auditar_exogenas": auditar_exogenas_main,
        "unidades_espaciales": unidades_espaciales_main,
        "series_exogenas": series_exogenas_main,
    }
    if modulo not in despachadores:
        raise ValueError(
            f"Modulo de Fase 6A no reconocido: {modulo!r}. "
            f"Opciones validas: {', '.join(MODULOS_FASE6A)}."
        )

    print("=" * 60)
    print(f"  FASE 6A — MODULO INDIVIDUAL: {modulo}")
    print("=" * 60)
    return despachadores[modulo]([])


def ejecutar_todo(*, incluir_auditoria: bool = False) -> int:
    """Ejecuta el pipeline completo desde 0: Fases 1–5 seguidas de Fase 6A."""
    rc_1_5 = ejecutar_fases_1_a_5()
    if rc_1_5 != 0:
        return rc_1_5
    return ejecutar_fase_6a(incluir_auditoria=incluir_auditoria)


def _elegir_modulo_fase6a_interactivo(input_fn: Callable[[str], str]) -> int | None:
    """Submenú interactivo para elegir y ejecutar un módulo individual de Fase 6A.

    Retorna el código de salida del módulo ejecutado, o `None` si el usuario
    decide volver al menú principal (`0`).
    """
    opciones_modulo = {
        "1": "auditar_exogenas",
        "2": "unidades_espaciales",
        "3": "series_exogenas",
    }
    while True:
        print("\n--- Modulos individuales de Fase 6A ---")
        print("  1) auditar_exogenas    (Auditoria de solo lectura de Excel crudos)")
        print("  2) unidades_espaciales (Poblacion, tasas cantonales y GeoPackage)")
        print("  3) series_exogenas     (Paneles mensuales nacional y provincial)")
        print("  0) Volver al menu principal")
        try:
            seleccion = input_fn("Selecciona un modulo [0-3]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nEjecucion cancelada por el usuario.")
            return 0

        if seleccion == "0":
            return None
        if seleccion in opciones_modulo:
            return ejecutar_modulo_fase_6a(opciones_modulo[seleccion])
        print("Opcion no valida. Ingresa 0, 1, 2 o 3.")


def ejecutar_menu_interactivo(input_fn: Callable[[str], str] = input) -> int:
    """Despliega el menú interactivo en consola cuando `main.py` se ejecuta sin argumentos."""
    while True:
        print("\n" + "=" * 62)
        print("  PIPELINE DE HOMICIDIOS ECUADOR (2010-2024)")
        print("=" * 62)
        print("  1) Ejecutar TODO desde 0 (Fases 1-5 + Fase 6A)")
        print("  2) Solo Fases 1-5")
        print("  3) Solo Fase 6A (unidades espaciales + series exogenas)")
        print("  4) Solo Fase 6A con auditoria (--incluir-auditoria)")
        print("  5) Elegir modulo individual de Fase 6A")
        print("  0) Salir")
        print("=" * 62)
        try:
            opcion = input_fn("Elige una opcion [0-5]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nEjecucion cancelada por el usuario.")
            return 0

        if opcion == "0":
            print("Saliendo sin ejecutar procesos.")
            return 0
        if opcion == "1":
            return ejecutar_todo(incluir_auditoria=False)
        if opcion == "2":
            return ejecutar_fases_1_a_5()
        if opcion == "3":
            return ejecutar_fase_6a(incluir_auditoria=False)
        if opcion == "4":
            return ejecutar_fase_6a(incluir_auditoria=True)
        if opcion == "5":
            rc_mod = _elegir_modulo_fase6a_interactivo(input_fn)
            if rc_mod is not None:
                return rc_mod
            continue

        print("Opcion no valida. Ingresa un numero del 0 al 5.")


def construir_parser_cli() -> argparse.ArgumentParser:
    """Construye el parser CLI de `main.py` para ejecución no interactiva."""
    parser = argparse.ArgumentParser(
        prog="python main.py",
        description=(
            "Orquestador maestro del proyecto (Fases 1-5 y Fase 6A). "
            "Si se ejecuta sin argumentos abre un menu interactivo."
        ),
    )
    grupo_modo = parser.add_mutually_exclusive_group()
    grupo_modo.add_argument(
        "--todo",
        action="store_true",
        default=False,
        help="Ejecuta el pipeline completo desde 0 (Fases 1-5 + Fase 6A).",
    )
    grupo_modo.add_argument(
        "--fase",
        choices=("1-5", "6a"),
        default=None,
        help="Ejecuta solo un bloque del pipeline: '1-5' (preprocesamiento) o '6a' (unidades + exogenas).",
    )
    grupo_modo.add_argument(
        "--modulo-fase6a",
        choices=MODULOS_FASE6A,
        default=None,
        help="Ejecuta un modulo individual de Fase 6A en proceso con rutas por defecto.",
    )
    parser.add_argument(
        "--incluir-auditoria",
        action="store_true",
        default=False,
        help="Incluye auditar_exogenas antes de Fase 6A (solo valido con --todo o --fase 6a).",
    )
    return parser


def main(
    argv: list[str] | None = None,
    *,
    input_fn: Callable[[str], str] = input,
) -> int:
    """Punto de entrada CLI e interactivo del orquestador raíz."""
    parser = construir_parser_cli()
    args = parser.parse_args(argv)

    if args.incluir_auditoria and not (args.todo or args.fase == "6a"):
        parser.error("--incluir-auditoria solo se puede combinar con --todo o --fase 6a.")

    if args.todo:
        return ejecutar_todo(incluir_auditoria=args.incluir_auditoria)
    if args.fase == "1-5":
        return ejecutar_fases_1_a_5()
    if args.fase == "6a":
        return ejecutar_fase_6a(incluir_auditoria=args.incluir_auditoria)
    if args.modulo_fase6a is not None:
        return ejecutar_modulo_fase_6a(args.modulo_fase6a)

    return ejecutar_menu_interactivo(input_fn=input_fn)


# Punto de entrada del programa:
# Cuando ejecutas `python main.py` en la terminal, Python pone "__main__" en
# la variable especial `__name__` y entra aquí llamando a main().
if __name__ == "__main__":
    raise SystemExit(main())
