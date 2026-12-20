"""Capa de contratos y lectura validada (solo lectura) para la Fase 6B.

Garantiza que todos los módulos de la Fase 6B consuman los artefactos
verificados de la Fase 6A (`data/processed/fase6a/`) y Fase 5
(`data/processed/homi_final.parquet`) sin modificarlos, validando:
- Existencia física y huella criptográfica SHA-256 de los insumos.
- Esquema exacto de columnas y llaves primarias sin duplicados.
- Ausencia de valores nulos o no finitos en tablas de Fase 6A.
- Conservación exacta de los 38,565 homicidios continentales (2010–2024)
  a través de todas las escalas geográficas (nacional, provincial,
  cantonal mensual, cantonal anual y eventos individuales).
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd

from src.eda_espaciotemporal.series_exogenas import (
    ARCHIVO_PANEL_NACIONAL,
    ARCHIVO_PANEL_PROVINCIAL,
    NUM_FILAS_PROVINCIAL,
    NUM_MESES_PANEL,
    NUM_PROVINCIAS_CONTINENTALES,
)
from src.eda_espaciotemporal.unidades_espaciales import (
    ARCHIVO_GPKG_CONTINENTAL as ARCHIVO_GEOPACKAGE,
    ARCHIVO_POBLACION,
    ARCHIVO_TASAS_ANUAL,
    ARCHIVO_TASAS_MENSUAL,
    DEFAULT_OUTPUT_DIR as FASE6A_DIR,
    EPSG_SALIDA as CRS_UNIDADES_EPSG,
    NUM_CANTONES_CONTINENTALES,
    NUM_CANTONES_TOTALES,
)
from src.ingesta.config import (
    FIGURAS_DIR,
    REPORTS_DIR,
    SALIDA_PARQUET_FINAL,
)

# ---------------------------------------------------------------------------
# Rutas por defecto de entrada (solo lectura) y salida (Fase 6B)
# ---------------------------------------------------------------------------

PATH_PANEL_NACIONAL: Path = FASE6A_DIR / ARCHIVO_PANEL_NACIONAL
PATH_PANEL_PROVINCIAL: Path = FASE6A_DIR / ARCHIVO_PANEL_PROVINCIAL
PATH_POBLACION_CANTONAL: Path = FASE6A_DIR / ARCHIVO_POBLACION
PATH_TASAS_CANTONAL_MENSUAL: Path = FASE6A_DIR / ARCHIVO_TASAS_MENSUAL
PATH_TASAS_CANTONAL_ANUAL: Path = FASE6A_DIR / ARCHIVO_TASAS_ANUAL
PATH_UNIDADES_CANTONALES_GPKG: Path = FASE6A_DIR / ARCHIVO_GEOPACKAGE
PATH_HOMI_FINAL: Path = SALIDA_PARQUET_FINAL

DEFAULT_TABLAS_FASE6B_DIR: Path = REPORTS_DIR / "eda" / "tablas_fase6b"
DEFAULT_FIGURAS_FASE6B_DIR: Path = FIGURAS_DIR / "fase6b"
DEFAULT_REPORTE_ETAPA1_PATH: Path = (
    REPORTS_DIR / "eda" / "etapa1_descriptivo_univariable.md"
)

# ---------------------------------------------------------------------------
# Invariantes estructurales y esquemas verificados de Fase 6A / Fase 5
# ---------------------------------------------------------------------------

TOTAL_HOMICIDIOS_ESPERADOS: int = 38_565
FILAS_NACIONAL_ESPERADAS: int = NUM_MESES_PANEL  # 180
FILAS_PROVINCIAL_ESPERADAS: int = NUM_FILAS_PROVINCIAL  # 4_140
FILAS_CANTONAL_MENSUAL_ESPERADAS: int = (
    NUM_CANTONES_CONTINENTALES * NUM_MESES_PANEL
)  # 39_240
FILAS_CANTONAL_ANUAL_ESPERADAS: int = NUM_CANTONES_CONTINENTALES * 15  # 3_270
FILAS_POBLACION_ESPERADAS: int = NUM_CANTONES_TOTALES * 26  # 5_746

COLUMNAS_PANEL_NACIONAL: tuple[str, ...] = (
    "anio",
    "mes",
    "periodo",
    "homicidios_continental",
    "poblacion_continental",
    "tasa_mensual_no_anualizada_100k",
    "poblacion_nacional_221",
    "ipc_general",
    "ipc_general_var_mensual_pct",
    "ipc_general_var_anual_pct",
    "ipc_alimentos",
    "ipc_alimentos_var_mensual_pct",
    "ipc_alimentos_var_anual_pct",
    "empleo_privado",
    "empleo_publico",
    "empleo_domestico",
    "empleo_ssc",
    "empleo_registrado_total",
    "empleo_formal_sin_ssc",
    "razon_empleo_formal_sin_ssc_poblacion_nac",
    "empleo_joven_18_29",
    "empleo_joven_18_29_sin_ssc",
    "participacion_empleo_joven_sin_ssc_pct",
    "salario_promedio_nominal",
    "salario_promedio_real",
    "masa_salarial_nominal",
    "masa_salarial_real",
    "tipo_serie_poblacion",
    "ventana_tesis",
    "alerta_quiebre_ssc_2010",
)

COLUMNAS_PANEL_PROVINCIAL: tuple[str, ...] = (
    "dpa_provin",
    "provincia",
    "provincia_etiqueta",
    "anio",
    "mes",
    "periodo",
    "homicidios",
    "poblacion",
    "tasa_mensual_no_anualizada_100k",
    "empleo_formal_privado_publico",
    "empleo_privado",
    "empleo_publico",
    "razon_empleo_formal_priv_pub_poblacion",
    "participacion_empleo_privado_pct",
    "tipo_serie_poblacion",
    "ventana_tesis",
)

COLUMNAS_POBLACION_CANTONAL: tuple[str, ...] = (
    "dpa_provin",
    "dpa_canton",
    "dpa_canton_shp",
    "provincia",
    "canton",
    "provincia_etiqueta",
    "canton_etiqueta",
    "anio",
    "poblacion",
    "tipo_serie_poblacion",
    "es_galapagos",
)

COLUMNAS_TASAS_CANTONAL_MENSUAL: tuple[str, ...] = (
    "dpa_provin",
    "dpa_canton",
    "dpa_canton_shp",
    "provincia",
    "canton",
    "provincia_etiqueta",
    "canton_etiqueta",
    "anio",
    "mes",
    "periodo",
    "homicidios",
    "poblacion",
    "tasa_mensual_no_anualizada_100k",
    "tipo_serie_poblacion",
    "ventana_tesis",
)

COLUMNAS_TASAS_CANTONAL_ANUAL: tuple[str, ...] = (
    "dpa_provin",
    "dpa_canton",
    "dpa_canton_shp",
    "provincia",
    "canton",
    "provincia_etiqueta",
    "canton_etiqueta",
    "anio",
    "homicidios",
    "poblacion",
    "tasa_anual_100k",
    "tipo_serie_poblacion",
    "ventana_tesis",
)

COLUMNAS_HOMI_FINAL: tuple[str, ...] = (
    "codigo_caso",
    "tipo_delito",
    "fecha_hecho",
    "anio_hecho",
    "mes_hecho",
    "dia_semana",
    "hora_aproximada",
    "provincia",
    "canton",
    "zona_tipo",
    "lugar_especifico",
    "tipo_arma",
    "motivacion_detalle",
    "causa_especifica",
    "edad_victima",
    "sexo_victima",
    "nacionalidad_victima",
    "latitud",
    "longitud",
    "AUX_HORA_SISTEMA",
    "AUX_MINUTO_SISTEMA",
)

# Regímenes temporales definidos en el diagnóstico inicial de Fase 6B
REGIMEN_2010_2017: str = "2010-2017"
REGIMEN_2018_2020: str = "2018-2020"
REGIMEN_2021_2024: str = "2021-2024"
ORDEN_REGIMENES: tuple[str, ...] = (
    REGIMEN_2010_2017,
    REGIMEN_2018_2020,
    REGIMEN_2021_2024,
)
ETIQUETAS_REGIMENES: dict[str, str] = {
    REGIMEN_2010_2017: "2010-2017 (Descenso)",
    REGIMEN_2018_2020: "2018-2020 (Transicion)",
    REGIMEN_2021_2024: "2021-2024 (Escalada)",
}


# ---------------------------------------------------------------------------
# Contenedor inmutable de insumos cargados
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DatasetFase6B:
    """Contenedor validado de insumos de Fase 6A y Fase 5 para la Fase 6B."""

    nacional: pd.DataFrame
    provincial: pd.DataFrame
    cantonal_mensual: pd.DataFrame
    cantonal_anual: pd.DataFrame
    poblacion: pd.DataFrame
    homi_final: pd.DataFrame
    unidades_geo: gpd.GeoDataFrame | None
    hashes_sha256: dict[str, str]
    resumen_validacion: dict[str, Any]


# ---------------------------------------------------------------------------
# Utilidades de integridad, validación y escritura atómica
# ---------------------------------------------------------------------------


def calcular_sha256_archivo(ruta: Path) -> str:
    """Calcula el digest SHA-256 hexadecimal de un archivo en bloques."""
    if not ruta.exists():
        raise FileNotFoundError(f"Archivo requerido no encontrado: {ruta}")
    hasher = hashlib.sha256()
    with ruta.open("rb") as fh:
        for bloque in iter(lambda: fh.read(65_536), b""):
            hasher.update(bloque)
    return hasher.hexdigest()


def validar_esquema_y_calidad(
    df: pd.DataFrame,
    *,
    nombre: str,
    columnas_requeridas: tuple[str, ...],
    llave: tuple[str, ...] | None,
    filas_esperadas: int | None = None,
    permitir_nulos_cols: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Valida columnas, cardinalidad, nulos, infinitos y unicidad de llave."""
    faltantes = [c for c in columnas_requeridas if c not in df.columns]
    if faltantes:
        raise ValueError(
            f"[{nombre}] Faltan columnas requeridas: {faltantes}. "
            f"Columnas encontradas: {list(df.columns)}"
        )

    if filas_esperadas is not None and len(df) != filas_esperadas:
        raise ValueError(
            f"[{nombre}] Cardinalidad inesperada: {len(df)} filas "
            f"(se esperaban {filas_esperadas})."
        )

    # Validar nulos no permitidos y valores no finitos
    cols_con_nulos_prohibidos: dict[str, int] = {}
    cols_con_inf: dict[str, int] = {}
    for col in columnas_requeridas:
        serie = df[col]
        n_nulos = int(serie.isna().sum())
        if n_nulos > 0 and col not in permitir_nulos_cols:
            cols_con_nulos_prohibidos[col] = n_nulos
        if pd.api.types.is_numeric_dtype(serie) and not pd.api.types.is_bool_dtype(serie):
            vals = serie.dropna().to_numpy(dtype=float, copy=False)
            n_inf = int(np.isinf(vals).sum())
            if n_inf > 0:
                cols_con_inf[col] = n_inf

    if cols_con_nulos_prohibidos:
        raise ValueError(
            f"[{nombre}] Se detectaron valores nulos no permitidos: "
            f"{cols_con_nulos_prohibidos}"
        )
    if cols_con_inf:
        raise ValueError(
            f"[{nombre}] Se detectaron valores infinitos: {cols_con_inf}"
        )

    dup_llave = 0
    if llave is not None:
        dup_llave = int(df.duplicated(subset=list(llave)).sum())
        if dup_llave > 0:
            raise ValueError(
                f"[{nombre}] Se detectaron {dup_llave} duplicados en llave {llave}."
            )

    return {
        "nombre": nombre,
        "filas": int(len(df)),
        "columnas": int(df.shape[1]),
        "duplicados_llave": dup_llave,
        "nulos_permitidos": {
            col: int(df[col].isna().sum()) for col in sorted(permitir_nulos_cols)
            if col in df.columns
        },
    }


def asignar_regimen_temporal(anios: pd.Series) -> pd.Series:
    """Clasifica años (2010–2024) en los tres regímenes temporales de la tesis.

    No modifica la serie original; devuelve una nueva Serie categórica ordenada.
    """
    valores = pd.to_numeric(anios, errors="raise")
    fuera_rango = valores[(valores < 2010) | (valores > 2024)]
    if not fuera_rango.empty:
        raise ValueError(
            f"Años fuera de la ventana 2010–2024: {sorted(fuera_rango.unique().tolist())}"
        )

    condiciones = [
        valores <= 2017,
        (valores >= 2018) & (valores <= 2020),
        valores >= 2021,
    ]
    etiquetas = np.select(condiciones, list(ORDEN_REGIMENES), default="FUERA_RANGO")
    return pd.Series(
        pd.Categorical(etiquetas, categories=list(ORDEN_REGIMENES), ordered=True),
        index=anios.index,
        name="regimen_temporal",
    )


def escribir_texto_atomico(ruta: Path, contenido: str) -> None:
    """Escribe un archivo UTF-8 de forma atómica vía archivo temporal + os.replace."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(f"{ruta.name}.tmp.{os.getpid()}")
    try:
        tmp.write_text(contenido, encoding="utf-8", newline="\n")
        os.replace(tmp, ruta)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)


def escribir_csv_atomico(df: pd.DataFrame, ruta: Path) -> None:
    """Escribe un DataFrame a CSV UTF-8 de forma atómica."""
    contenido = df.to_csv(index=False, lineterminator="\n")
    escribir_texto_atomico(ruta, contenido)


def escribir_json_atomico(payload: dict[str, Any], ruta: Path) -> None:
    """Escribe un diccionario JSON indentado y determinista de forma atómica."""
    contenido = json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    escribir_texto_atomico(ruta, contenido)


# ---------------------------------------------------------------------------
# Lectores validados individuales (solo lectura)
# ---------------------------------------------------------------------------


def cargar_panel_nacional(
    ruta: Path = PATH_PANEL_NACIONAL,
    *,
    validar_cardinalidad: bool = True,
) -> pd.DataFrame:
    """Lee y valida `panel_nacional_mensual.parquet` ordenado por `periodo`."""
    if not ruta.exists():
        raise FileNotFoundError(f"No existe el panel nacional: {ruta}")
    df = pd.read_parquet(ruta, engine="pyarrow")
    validar_esquema_y_calidad(
        df,
        nombre="panel_nacional_mensual",
        columnas_requeridas=COLUMNAS_PANEL_NACIONAL,
        llave=("periodo",),
        filas_esperadas=FILAS_NACIONAL_ESPERADAS if validar_cardinalidad else None,
    )
    return df.sort_values("periodo").reset_index(drop=True)


def cargar_panel_provincial(
    ruta: Path = PATH_PANEL_PROVINCIAL,
    *,
    validar_cardinalidad: bool = True,
) -> pd.DataFrame:
    """Lee y valida `panel_provincial_mensual.parquet` ordenado por `(dpa_provin, periodo)`."""
    if not ruta.exists():
        raise FileNotFoundError(f"No existe el panel provincial: {ruta}")
    df = pd.read_parquet(ruta, engine="pyarrow")
    validar_esquema_y_calidad(
        df,
        nombre="panel_provincial_mensual",
        columnas_requeridas=COLUMNAS_PANEL_PROVINCIAL,
        llave=("dpa_provin", "periodo"),
        filas_esperadas=FILAS_PROVINCIAL_ESPERADAS if validar_cardinalidad else None,
    )
    if validar_cardinalidad and int(df["dpa_provin"].nunique()) != NUM_PROVINCIAS_CONTINENTALES:
        raise ValueError(
            f"[panel_provincial_mensual] Provincias únicas = {df['dpa_provin'].nunique()} "
            f"(esperadas {NUM_PROVINCIAS_CONTINENTALES})."
        )
    return df.sort_values(["dpa_provin", "periodo"]).reset_index(drop=True)


def cargar_poblacion_cantonal(
    ruta: Path = PATH_POBLACION_CANTONAL,
    *,
    validar_cardinalidad: bool = True,
) -> pd.DataFrame:
    """Lee y valida `poblacion_cantonal_2010_2035.parquet`."""
    if not ruta.exists():
        raise FileNotFoundError(f"No existe la tabla de población cantonal: {ruta}")
    df = pd.read_parquet(ruta, engine="pyarrow")
    validar_esquema_y_calidad(
        df,
        nombre="poblacion_cantonal_2010_2035",
        columnas_requeridas=COLUMNAS_POBLACION_CANTONAL,
        llave=("dpa_canton", "anio"),
        filas_esperadas=FILAS_POBLACION_ESPERADAS if validar_cardinalidad else None,
    )
    return df.sort_values(["dpa_canton", "anio"]).reset_index(drop=True)


def cargar_tasas_cantonal_mensual(
    ruta: Path = PATH_TASAS_CANTONAL_MENSUAL,
    *,
    validar_cardinalidad: bool = True,
) -> pd.DataFrame:
    """Lee y valida `tasas_homicidios_cantonal_mensual.parquet`."""
    if not ruta.exists():
        raise FileNotFoundError(f"No existen las tasas cantonales mensuales: {ruta}")
    df = pd.read_parquet(ruta, engine="pyarrow")
    validar_esquema_y_calidad(
        df,
        nombre="tasas_homicidios_cantonal_mensual",
        columnas_requeridas=COLUMNAS_TASAS_CANTONAL_MENSUAL,
        llave=("dpa_canton", "anio", "mes"),
        filas_esperadas=FILAS_CANTONAL_MENSUAL_ESPERADAS if validar_cardinalidad else None,
    )
    return df.sort_values(["dpa_canton", "periodo"]).reset_index(drop=True)


def cargar_tasas_cantonal_anual(
    ruta: Path = PATH_TASAS_CANTONAL_ANUAL,
    *,
    validar_cardinalidad: bool = True,
) -> pd.DataFrame:
    """Lee y valida `tasas_homicidios_cantonal_anual.parquet`."""
    if not ruta.exists():
        raise FileNotFoundError(f"No existen las tasas cantonales anuales: {ruta}")
    df = pd.read_parquet(ruta, engine="pyarrow")
    validar_esquema_y_calidad(
        df,
        nombre="tasas_homicidios_cantonal_anual",
        columnas_requeridas=COLUMNAS_TASAS_CANTONAL_ANUAL,
        llave=("dpa_canton", "anio"),
        filas_esperadas=FILAS_CANTONAL_ANUAL_ESPERADAS if validar_cardinalidad else None,
    )
    return df.sort_values(["dpa_canton", "anio"]).reset_index(drop=True)


def cargar_homi_final(
    ruta: Path = PATH_HOMI_FINAL,
    *,
    validar_cardinalidad: bool = True,
) -> pd.DataFrame:
    """Lee y valida `homi_final.parquet` (solo permite nulos en `edad_victima`)."""
    if not ruta.exists():
        raise FileNotFoundError(f"No existe la base final de homicidios: {ruta}")
    df = pd.read_parquet(ruta, engine="pyarrow")
    validar_esquema_y_calidad(
        df,
        nombre="homi_final",
        columnas_requeridas=COLUMNAS_HOMI_FINAL,
        llave=("codigo_caso",),
        filas_esperadas=TOTAL_HOMICIDIOS_ESPERADOS if validar_cardinalidad else None,
        permitir_nulos_cols=frozenset({"edad_victima"}),
    )
    return df


def cargar_unidades_cantonales(
    ruta: Path = PATH_UNIDADES_CANTONALES_GPKG,
    *,
    validar_cardinalidad: bool = True,
) -> gpd.GeoDataFrame:
    """Lee y valida `unidades_cantonales_continental.gpkg` (`EPSG:32717`)."""
    if not ruta.exists():
        raise FileNotFoundError(f"No existe el GeoPackage cantonal: {ruta}")
    gdf = gpd.read_file(ruta)
    validar_esquema_y_calidad(
        gdf,
        nombre="unidades_cantonales_continental",
        columnas_requeridas=("dpa_canton", "dpa_canton_shp", "geometry"),
        llave=("dpa_canton",),
        filas_esperadas=NUM_CANTONES_CONTINENTALES if validar_cardinalidad else None,
    )
    epsg = gdf.crs.to_epsg() if gdf.crs is not None else None
    if epsg != CRS_UNIDADES_EPSG:
        raise ValueError(
            f"[unidades_cantonales_continental] CRS inesperado: {gdf.crs} "
            f"(se esperaba EPSG:{CRS_UNIDADES_EPSG})."
        )
    n_invalidas = int((~gdf.geometry.is_valid).sum())
    if n_invalidas > 0:
        raise ValueError(
            f"[unidades_cantonales_continental] {n_invalidas} geometrías inválidas."
        )
    return gdf.sort_values("dpa_canton").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Cargador maestro con compuerta cruzada de conservación de homicidios
# ---------------------------------------------------------------------------


def cargar_insumos_fase6b(
    *,
    ruta_nacional: Path = PATH_PANEL_NACIONAL,
    ruta_provincial: Path = PATH_PANEL_PROVINCIAL,
    ruta_poblacion: Path = PATH_POBLACION_CANTONAL,
    ruta_cantonal_mensual: Path = PATH_TASAS_CANTONAL_MENSUAL,
    ruta_cantonal_anual: Path = PATH_TASAS_CANTONAL_ANUAL,
    ruta_homi_final: Path = PATH_HOMI_FINAL,
    ruta_unidades_gpkg: Path = PATH_UNIDADES_CANTONALES_GPKG,
    incluir_geometria: bool = False,
    validar_cardinalidad: bool = True,
) -> DatasetFase6B:
    """Carga y verifica todos los insumos de Fase 6A/5 en modo solo lectura.

    Comprueba el cuadre exacto de los 38,565 homicidios entre las cinco tablas
    y registra los hashes SHA-256 de los archivos fuente para trazabilidad.
    """
    rutas_verificadas: dict[str, Path] = {
        ARCHIVO_PANEL_NACIONAL: ruta_nacional,
        ARCHIVO_PANEL_PROVINCIAL: ruta_provincial,
        ARCHIVO_POBLACION: ruta_poblacion,
        ARCHIVO_TASAS_MENSUAL: ruta_cantonal_mensual,
        ARCHIVO_TASAS_ANUAL: ruta_cantonal_anual,
        ruta_homi_final.name: ruta_homi_final,
    }
    if incluir_geometria:
        rutas_verificadas[ARCHIVO_GEOPACKAGE] = ruta_unidades_gpkg

    hashes = {
        nombre: calcular_sha256_archivo(ruta)
        for nombre, ruta in rutas_verificadas.items()
    }

    df_nac = cargar_panel_nacional(
        ruta_nacional, validar_cardinalidad=validar_cardinalidad
    )
    df_prov = cargar_panel_provincial(
        ruta_provincial, validar_cardinalidad=validar_cardinalidad
    )
    df_pob = cargar_poblacion_cantonal(
        ruta_poblacion, validar_cardinalidad=validar_cardinalidad
    )
    df_cant_m = cargar_tasas_cantonal_mensual(
        ruta_cantonal_mensual, validar_cardinalidad=validar_cardinalidad
    )
    df_cant_a = cargar_tasas_cantonal_anual(
        ruta_cantonal_anual, validar_cardinalidad=validar_cardinalidad
    )
    df_homi = cargar_homi_final(
        ruta_homi_final, validar_cardinalidad=validar_cardinalidad
    )
    gdf_uni = (
        cargar_unidades_cantonales(
            ruta_unidades_gpkg, validar_cardinalidad=validar_cardinalidad
        )
        if incluir_geometria
        else None
    )

    # Compuerta cruzada de conservación de homicidios entre escalas
    totales = {
        "nacional": int(df_nac["homicidios_continental"].sum()),
        "provincial": int(df_prov["homicidios"].sum()),
        "cantonal_mensual": int(df_cant_m["homicidios"].sum()),
        "cantonal_anual": int(df_cant_a["homicidios"].sum()),
        "homi_final": int(len(df_homi)),
    }
    valores_unicos = set(totales.values())
    if len(valores_unicos) != 1:
        raise ValueError(
            f"Descuadre de conservación de homicidios entre escalas: {totales}"
        )
    if validar_cardinalidad and next(iter(valores_unicos)) != TOTAL_HOMICIDIOS_ESPERADOS:
        raise ValueError(
            f"Total de homicidios = {next(iter(valores_unicos))} "
            f"(se esperaban {TOTAL_HOMICIDIOS_ESPERADOS})."
        )

    resumen = {
        "homicidios_por_escala": totales,
        "conservacion_exacta": True,
        "total_homicidios_verificado": next(iter(valores_unicos)),
        "dimensiones": {
            "nacional": [int(df_nac.shape[0]), int(df_nac.shape[1])],
            "provincial": [int(df_prov.shape[0]), int(df_prov.shape[1])],
            "cantonal_mensual": [int(df_cant_m.shape[0]), int(df_cant_m.shape[1])],
            "cantonal_anual": [int(df_cant_a.shape[0]), int(df_cant_a.shape[1])],
            "poblacion": [int(df_pob.shape[0]), int(df_pob.shape[1])],
            "homi_final": [int(df_homi.shape[0]), int(df_homi.shape[1])],
        },
        "periodo_min": str(df_nac["periodo"].min()),
        "periodo_max": str(df_nac["periodo"].max()),
        "n_provincias_continentales": int(df_prov["dpa_provin"].nunique()),
        "n_cantones_continentales": int(df_cant_m["dpa_canton"].nunique()),
        "n_cantones_poblacion_total": int(df_pob["dpa_canton"].nunique()),
    }

    return DatasetFase6B(
        nacional=df_nac,
        provincial=df_prov,
        cantonal_mensual=df_cant_m,
        cantonal_anual=df_cant_a,
        poblacion=df_pob,
        homi_final=df_homi,
        unidades_geo=gdf_uni,
        hashes_sha256=hashes,
        resumen_validacion=resumen,
    )
