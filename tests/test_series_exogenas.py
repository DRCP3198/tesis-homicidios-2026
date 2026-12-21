"""Suite de pruebas unitarias e integracion para `src/eda_espaciotemporal/series_exogenas.py`.

¿Qué es este archivo explicado para principiantes?
-------------------------------------------------
Este archivo es el "banco de pruebas de calidad" de `series_exogenas.py`. Aquí verificamos
dos cosas fundamentales usando `pytest` (el ejecutor automático de pruebas de Python):
  1. **Pruebas unitarias con datos sintéticos (`test_01` a `test_16`)**:
     Primero fabricamos en pocos milisegundos versiones en miniatura pero 100% válidas de
     los 4 insumos (el Excel del BCE, el Excel de 8 hojas del REESS y los 2 Parquets de
     Etapa 2). Luego comprobamos que:
       - Con insumos sanos, produce exactamente `(180, 30)` y `(4_140, 16)` con tipos y
         escalas exactas (`test_01`).
       - Si "saboteamos" quirúrgicamente UN solo dato (ej. una coma mal puesta, falta un
         mes de 2009, cambia el año base del IPC, descuadra una suma del REESS por 1 persona,
         falta una provincia o se bloquea un archivo con `PermissionError`), el programa
         detecta el defecto, lanza el error correcto y NO daña archivos previos (`test_02`..`test_16`).
  2. **Prueba de integración sobre los archivos REALES (`test_integracion_insumos_reales_y_determinismo`)**:
     Ejecuta el pipeline real DOS veces seguidas sobre los datos verdaderos del repositorio
     (redirigiendo la salida a una carpeta temporal) y comprueba que los `38,565` homicidios
     cuadran, la serie juvenil 2010 sin SSC es estable y el reporte `.md` genera EXACTAMENTE
     la misma huella digital `SHA-256` en ambas corridas (determinismo byte a byte).

Seguridad garantizada:
TODAS las escrituras ocurren exclusivamente dentro de `tmp_path` / `tmp_path_factory`
(carpetas temporales desechables), sin modificar jamás `data/processed/fase6a/` ni `reports/eda/`.
"""

# -------------------------------------------------------------------------
# IMPORTACIONES
# -------------------------------------------------------------------------
from __future__ import annotations  # Permite anotaciones de tipos modernas (`Path | None`, `list[str]`).

import hashlib  # Genera huellas digitales criptográficas (`sha256`) para comprobar igualdad exacta byte a byte de archivos.
from pathlib import Path  # Manejo seguro de rutas en Windows y Linux.
from typing import Callable  # Pista de tipo para funciones pasadas como argumento (ej. `mutador` que sabotea un Excel).

import openpyxl  # Para fabricar archivos `.xlsx` sintéticos reales en `tmp_path`.
import pandas as pd  # Para construir Parquets sintéticos y comparar tablas con `pd.testing.assert_frame_equal`.
import pytest  # Motor de pruebas (`fixture`, `raises`, `mark.parametrize`, `MonkeyPatch`, `CaptureFixture`, `TempPathFactory`, `skip`).

from src.eda_espaciotemporal import series_exogenas as se  # Módulo bajo prueba (alias `se`).
from src.eda_espaciotemporal.unidades_espaciales import (
    ANIO_FIN_ESTIMACION,  # `2022` (corte estimación vs proyección).
    ANIO_FIN_POBLACION,  # `2035` (último año de población cantonal).
    ANIO_FIN_VENTANA_PLAN,  # `2023` (corte Plan de Tesis vs extensión 2024).
    ANIO_INICIO_POBLACION,  # `2010` (primer año del estudio).
    ARCHIVO_POBLACION,  # `"poblacion_cantonal_2010_2035.parquet"`.
    ARCHIVO_TASAS_MENSUAL,  # `"tasas_homicidios_cantonal_mensual.parquet"`.
    DPA_PROVIN_GALAPAGOS,  # `"20"`.
)

# -------------------------------------------------------------------------
# CONSTANTES DE CATÁLOGO SINTÉTICO (las 24 provincias reales y etiquetas de meses)
# -------------------------------------------------------------------------
# Tupla con `(codigo_dpa, nombre_normalizado, etiqueta_con_tildes)` de las 24 provincias de Ecuador.
PROVINCIAS_CANONICAS_24: tuple[tuple[str, str, str], ...] = (
    ("01", "AZUAY", "Azuay"),
    ("02", "BOLIVAR", "Bolívar"),
    ("03", "CANAR", "Cañar"),
    ("04", "CARCHI", "Carchi"),
    ("05", "COTOPAXI", "Cotopaxi"),
    ("06", "CHIMBORAZO", "Chimborazo"),
    ("07", "EL ORO", "El Oro"),
    ("08", "ESMERALDAS", "Esmeraldas"),
    ("09", "GUAYAS", "Guayas"),
    ("10", "IMBABURA", "Imbabura"),
    ("11", "LOJA", "Loja"),
    ("12", "LOS RIOS", "Los Ríos"),
    ("13", "MANABI", "Manabí"),
    ("14", "MORONA SANTIAGO", "Morona Santiago"),
    ("15", "NAPO", "Napo"),
    ("16", "PASTAZA", "Pastaza"),
    ("17", "PICHINCHA", "Pichincha"),
    ("18", "TUNGURAHUA", "Tungurahua"),
    ("19", "ZAMORA CHINCHIPE", "Zamora Chinchipe"),
    ("20", "GALAPAGOS", "Galápagos"),
    ("21", "SUCUMBIOS", "Sucumbíos"),
    ("22", "ORELLANA", "Orellana"),
    ("23", "SANTO DOMINGO DE LOS TSACHILAS", "Santo Domingo de los Tsáchilas"),
    ("24", "SANTA ELENA", "Santa Elena"),
)

# Formatos exactos de nombres de mes usados en el Excel del BCE (`"Ene 2010"`) y en el REESS (`"ene.-10"`).
MESES_BCE: tuple[str, ...] = (
    "Ene",
    "Feb",
    "Mar",
    "Abr",
    "May",
    "Jun",
    "Jul",
    "Ago",
    "Sep",
    "Oct",
    "Nov",
    "Dic",
)

MESES_REESS: tuple[str, ...] = (
    "ene.",
    "feb.",
    "mar.",
    "abr.",
    "may.",
    "jun.",
    "jul.",
    "ago.",
    "sep.",
    "oct.",
    "nov.",
    "dic.",
)


# -------------------------------------------------------------------------
# FÁBRICAS DE INSUMOS SINTÉTICOS (generan Excels y Parquets de prueba livianos)
# -------------------------------------------------------------------------
def _fmt_coma(valor: float) -> str:
    """Formatea un decimal con 10 decimales y coma en lugar de punto (`98.5` -> `'98,5000000000'`), imitando al BCE."""
    return f"{valor:.10f}".replace(".", ",")


def crear_excel_bce_sintetico(
    ruta: Path,
    *,
    base_texto: str = "Unidad del cuadro: Índice, julio 2025-junio 2026=100; variación anual, mensual y acumulada",
    omitir_periodo_indice: str | None = None,
    desalinear_var_mensual: bool = False,
    perturbar_var_mensual: tuple[str, float] | None = None,
    celda_corrupta_indice: tuple[str, object] | None = None,
) -> Path:
    """Genera un libro BCE `Cuadro` sintético ligero con bloques desplazados y coma decimal.

    Imita fielmente las peculiaridades del archivo real del Banco Central:
      - Bloque `UNIDAD: INDICE` (Ene 2006..Dic 2024) con meses de inflación positiva y
        meses de deflación negativa válida (cada julio baja ligeramente el índice).
      - Bloque `UNIDAD: PORCENTAJE` desplazado 11 columnas (empieza en Feb 2005 en vez de
        Ene 2006, exactamente como el archivo real del BCE) con sub-bloques de variación
        mensual, anual y acumulada (la cual el lector debe ignorar).
    Además trae 5 "perillas de sabotaje" opcionales (`base_texto`, `omitir_periodo_indice`,
    `desalinear_var_mensual`, `perturbar_var_mensual`, `celda_corrupta_indice`) para que
    los tests `test_02`..`test_05` puedan inyectar un fallo específico y verificar que el
    validador lo atrapa. (También se reutiliza en `test_ejecutar_fase6a.py`.)
    """
    ruta.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Cuadro"

    ws["A1"] = "BCEData Series Estadisticas y Datos - Banco Central del Ecuador"
    ws["A5"] = "4.2.1 Índice de Precios al Consumidor"
    ws["A6"] = base_texto
    ws["A9"] = "Frecuencia: Mensual"

    # Bloque 1: Indice (Ene 2006..Dic 2024 = 228 meses)
    periodos_idx_completos = [
        (anio, mes)
        for anio in range(2006, 2025)
        for mes in range(1, 13)
    ]
    periodos_idx = [
        (anio, mes)
        for anio, mes in periodos_idx_completos
        if f"{anio:04d}-{mes:02d}" != omitir_periodo_indice
    ]
    idx_general: dict[str, float] = {}
    idx_alimentos: dict[str, float] = {}

    val_g = 60.0
    val_a = 52.0
    for i, (anio, mes) in enumerate(periodos_idx_completos):
        p = f"{anio:04d}-{mes:02d}"
        # Incluye meses con deflacion negativa valida (mes == 7)
        factor_g = 0.9985 if mes == 7 else 1.0020
        factor_a = 0.9960 if mes == 7 else 1.0028
        if i > 0:
            val_g *= factor_g
            val_a *= factor_a
        idx_general[p] = val_g
        idx_alimentos[p] = val_a

    ws["A11"] = "Unidad: Indice"
    ws.cell(row=12, column=1, value="Serie")
    for j, (anio, mes) in enumerate(periodos_idx, start=2):
        ws.cell(row=12, column=j, value=f"{MESES_BCE[mes - 1]} {anio}")

    ws.cell(row=13, column=1, value="Índice General - IPC")
    ws.cell(row=14, column=1, value="Alimentos y bebidas no alcohólicas")
    for j, (anio, mes) in enumerate(periodos_idx, start=2):
        p = f"{anio:04d}-{mes:02d}"
        if celda_corrupta_indice is not None and celda_corrupta_indice[0] == p:
            ws.cell(row=13, column=j, value=celda_corrupta_indice[1])
        else:
            ws.cell(row=13, column=j, value=_fmt_coma(idx_general[p]))
        ws.cell(row=14, column=j, value=_fmt_coma(idx_alimentos[p]))

    # Bloque 2: Porcentaje desplazado 11 columnas (Feb 2005..Dic 2024)
    periodos_pct = [(2005, m) for m in range(2, 13)] + [
        (anio, mes) for anio in range(2006, 2025) for mes in range(1, 13)
    ]
    ws["A28"] = "Unidad: Porcentaje"
    ws.cell(row=29, column=1, value="Serie")
    for j, (anio, mes) in enumerate(periodos_pct, start=2):
        ws.cell(row=29, column=j, value=f"{MESES_BCE[mes - 1]} {anio}")

    # Sub-bloque 2.1: Variacion Mensual
    ws["A30"] = "Variación Mensual del Índice de Precios al Consumidor"
    ws["A31"] = "Índice General - IPC"
    ws["A32"] = "Alimentos y bebidas no alcohólicas"
    # Sub-bloque 2.2: Variacion Anual
    ws["A45"] = "Variación Anual del Índice de Precios al Consumidor"
    ws["A46"] = "Índice General - IPC"
    ws["A47"] = "Alimentos y bebidas no alcohólicas"
    # Sub-bloque 2.3: Variacion Acumulada (ignorado, con celdas vacias en 2005)
    ws["A60"] = "Variación Acumulada del Índice de Precios al Consumidor"
    ws["A61"] = "Índice General - IPC"
    ws["A62"] = "Alimentos y bebidas no alcohólicas"

    for j, (anio, mes) in enumerate(periodos_pct, start=2):
        p = f"{anio:04d}-{mes:02d}"
        if anio == 2005:
            # 2005 vacio en anual y acumulada (como en el Excel real)
            ws.cell(row=31, column=j, value="0,15")
            ws.cell(row=32, column=j, value="0,20")
            continue
        p_m1 = se._periodo_anterior(p, meses=1)
        p_m12 = se._periodo_anterior(p, meses=12)
        if p in idx_general and p_m1 in idx_general:
            vm_g = (idx_general[p] / idx_general[p_m1] - 1.0) * 100.0
            vm_a = (idx_alimentos[p] / idx_alimentos[p_m1] - 1.0) * 100.0
            if perturbar_var_mensual is not None and perturbar_var_mensual[0] == p:
                vm_g += perturbar_var_mensual[1]
            col_destino = j + 1 if desalinear_var_mensual and j < len(periodos_pct) + 1 else j
            ws.cell(row=31, column=col_destino, value=_fmt_coma(vm_g))
            ws.cell(row=32, column=col_destino, value=_fmt_coma(vm_a))
        if p in idx_general and p_m12 in idx_general:
            va_g = (idx_general[p] / idx_general[p_m12] - 1.0) * 100.0
            va_a = (idx_alimentos[p] / idx_alimentos[p_m12] - 1.0) * 100.0
            ws.cell(row=46, column=j, value=_fmt_coma(va_g))
            ws.cell(row=47, column=j, value=_fmt_coma(va_a))
        # Acumulada presente para verificar que el parser la ignora limpiamente
        ws.cell(row=61, column=j, value="1,23")
        ws.cell(row=62, column=j, value="2,34")

    wb.save(ruta)
    wb.close()
    return ruta


def crear_excel_reess_sintetico(
    ruta: Path,
    *,
    escala: float = 1.0,
    omitir_hoja: str | None = None,
    mutador: Callable[[openpyxl.Workbook], None] | None = None,
) -> Path:
    """Genera un libro REESS sintético de 8 hojas con nombres canónicos de 24 provincias.

    Construye desde cero un archivo Excel contablemente perfecto donde TODAS las identidades
    cuadran al milímetro (`1_1_5`, `2_0_3`, `2_4_3`, `4_2_3`, `5_1_3`, `1_1_8`, `2_1_4`, `2_2_4`),
    incluyendo 2009 y 2025 fuera de ventana, celdas vacías en ZND (`90`) desde 2023 y el salto
    del Seguro Social Campesino en junio 2010.
    El parámetro `mutador` permite pasar una pequeña función "saboteadora" que modifica el
    `Workbook` justo antes de guardarlo (ej. sumar `+5` a una celda para probar que `series_exogenas.py`
    detecta el descuadre contable).
    """
    ruta.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    wb.remove(wb.active)  # Borramos la pestaña vacía por defecto `"Sheet"` que crea `openpyxl`.

    # Incluye 2009 y 2025 fuera de ventana para verificar acotamiento estricto 2010-2024
    periodos_all = [
        (anio, mes) for anio in range(2009, 2026) for mes in range(1, 13)
    ]
    etiquetas_fecha = [
        f"{MESES_REESS[mes - 1]}-{anio % 100:02d}" for anio, mes in periodos_all
    ]

    # Construir series consistentes por periodo
    priv_prov: dict[str, list[int]] = {}
    pub_prov: dict[str, list[int]] = {}
    znd_priv: list[int | None] = []
    z0_priv: list[int] = []
    dom_nac: list[int] = []
    ssc_nac: list[int] = []
    priv_nac: list[int] = []
    pub_nac: list[int] = []
    tot_nac: list[int] = []
    jov_sin_ssc_nac: list[int] = []
    jov_ssc_nac: list[int] = []
    sal_priv: list[float] = []
    sal_pub: list[float] = []
    sal_dom: list[float] = []
    masa_priv: list[float] = []
    masa_pub: list[float] = []
    masa_dom: list[float] = []
    masa_tot: list[float] = []
    sal_tot: list[float] = []

    for cod, _, _ in PROVINCIAS_CANONICAS_24:
        priv_prov[cod] = []
        pub_prov[cod] = []

    for idx_t, (anio, mes) in enumerate(periodos_all):
        suma_pr = 0
        suma_pu = 0
        for p_idx, (cod, _, _) in enumerate(PROVINCIAS_CANONICAS_24):
            # Escala pequena por defecto (max ~2,000 empleados/provincia) para respetar razon <= 1
            base_pr = max(10, int(round((120 + p_idx * 15 + (idx_t % 12)) * escala)))
            base_pu = max(5, int(round((40 + p_idx * 5) * escala)))
            priv_prov[cod].append(base_pr)
            pub_prov[cod].append(base_pu)
            suma_pr += base_pr
            suma_pu += base_pu

        znd_val: int | None = None if anio >= 2023 else max(1, int(round(3 * escala)))
        z0_val = max(1, int(round(2 * escala)))
        znd_priv.append(znd_val)
        z0_priv.append(z0_val)

        p_nac = suma_pr + (znd_val or 0) + z0_val
        u_nac = suma_pu
        d_nac = max(5, int(round(35 * escala)))
        # Salto administrativo SSC en 2010-06
        ssc_base = 80 if (anio < 2010 or (anio == 2010 and mes < 6)) else 220
        s_nac = max(5, int(round(ssc_base * escala)))
        t_nac = p_nac + u_nac + d_nac + s_nac
        sin_ssc = p_nac + u_nac + d_nac

        priv_nac.append(p_nac)
        pub_nac.append(u_nac)
        dom_nac.append(d_nac)
        ssc_nac.append(s_nac)
        tot_nac.append(t_nac)

        j_sin = max(2, int(round(sin_ssc * 0.315)))
        j_ssc = max(1, int(round(s_nac * 0.12)))
        jov_sin_ssc_nac.append(j_sin)
        jov_ssc_nac.append(j_ssc)

        sp = 500.0 + (anio - 2009) * 10.0
        su = 720.0 + (anio - 2009) * 12.0
        sd = 360.0 + (anio - 2009) * 6.0
        mp = sp * p_nac
        mu = su * u_nac
        md = sd * d_nac
        mt = mp + mu + md
        sal_priv.append(sp)
        sal_pub.append(su)
        sal_dom.append(sd)
        masa_priv.append(mp)
        masa_pub.append(mu)
        masa_dom.append(md)
        masa_tot.append(mt)
        sal_tot.append(mt / float(sin_ssc))

    def _escribir_hoja_nacional(
        nombre: str,
        filas: list[tuple[str, list[object] | None]],
    ) -> None:
        """Helper interno: crea una pestaña nacional con encabezados en fila 6 y pie `Fuente:`/`Notas:`."""
        if omitir_hoja == nombre:
            return
        ws = wb.create_sheet(title=nombre)
        ws["B2"] = f"Cuadro {nombre}"
        ws["B6"] = "Categoria"
        for j, lbl in enumerate(etiquetas_fecha, start=3):
            ws.cell(row=6, column=j, value=lbl)
        row_cur = 7
        for label, vals in filas:
            ws.cell(row=row_cur, column=2, value=label)
            if vals is not None:
                for j, v in enumerate(vals, start=3):
                    ws.cell(row=row_cur, column=j, value=v)
            row_cur += 1
        # Fila separadora completamente vacia antes de Fuente:/Notas:
        row_cur += 1
        ws.cell(row=row_cur, column=2, value="Fuente: REESS - INEC")
        ws.cell(row=row_cur + 1, column=2, value="Notas:")

    semi_vals = [
        None if (anio < 2015 or (anio == 2015 and mes <= 9)) else 15
        for anio, mes in periodos_all
    ]
    vol_vals = [25 for _ in periodos_all]
    afiliados_tot = [
        t + (s or 0) + v for t, s, v in zip(tot_nac, semi_vals, vol_vals)
    ]

    _escribir_hoja_nacional(
        "1_1_5",
        [
            ("1_Privado", priv_nac),
            ("2_Público", pub_nac),
            ("3_Empleo doméstico", dom_nac),
            ("4_Seguro Social Campesino", ssc_nac),
            ("Total Empleo registrado", tot_nac),
            ("5_Semi contribuyente", semi_vals),
            ("6_Voluntarios", vol_vals),
            ("Total afiliados IESS", afiliados_tot),
        ],
    )

    jov_tot = [a + b for a, b in zip(jov_sin_ssc_nac, jov_ssc_nac)]
    resto_203 = [t - j for t, j in zip(tot_nac, jov_tot)]
    resto_243 = [s - j for s, j in zip(ssc_nac, jov_ssc_nac)]

    _escribir_hoja_nacional(
        "2_0_3",
        [
            ("0_Menor a 15 años", None),
            ("1_Entre 15 y 17 años", [1 for _ in periodos_all]),
            ("2_Entre 18 y 29 años", jov_tot),
            ("3_Entre 30 y 44 años", resto_203),
            ("4_Entre 45 y 64 años", [0 for _ in periodos_all]),
            ("5_65 años y más", [0 for _ in periodos_all]),
            ("Total Empleo registrado", tot_nac),
        ],
    )

    _escribir_hoja_nacional(
        "2_4_3",
        [
            ("0_Menor a 15 años", None),
            ("1_Entre 15 y 17 años", [1 for _ in periodos_all]),
            ("2_Entre 18 y 29 años", jov_ssc_nac),
            ("3_Entre 30 y 44 años", resto_243),
            ("4_Entre 45 y 64 años", [0 for _ in periodos_all]),
            ("5_65 años y más", [0 for _ in periodos_all]),
            ("Total Empleo registrado", ssc_nac),
        ],
    )

    sub_priv_sal = [
        (mp + md) / float(p + d)
        for mp, md, p, d in zip(masa_priv, masa_dom, priv_nac, dom_nac)
    ]
    _escribir_hoja_nacional(
        "4_2_3",
        [
            ("1_Privado", sal_priv),
            ("2_Público", sal_pub),
            ("3_Empleo doméstico", sal_dom),
            ("4_Seguro Social Campesino", None),
            ("4_Subtotal_Privado(1+3)", sub_priv_sal),
            ("5_Semi contribuyente", None),
            ("6_Voluntarios", None),
            ("Total sueldo corriente medio", sal_tot),
        ],
    )

    _escribir_hoja_nacional(
        "5_1_3",
        [
            ("1_Privado", masa_priv),
            ("2_Público", masa_pub),
            ("3_Empleo doméstico", masa_dom),
            ("4_Seguro Social Campesino", None),
            ("5_Semi contribuyente", None),
            ("6_Voluntarios", None),
            ("Total masa salarial", masa_tot),
        ],
    )

    def _escribir_hoja_provincial(nombre: str, modo: str) -> None:
        """Helper interno: crea una pestaña provincial (`1_1_8`, `2_1_4` o `2_2_4`) con celdas combinadas `B:C` en residuos."""
        if omitir_hoja == nombre:
            return
        ws = wb.create_sheet(title=nombre)
        ws["B2"] = f"Cuadro {nombre}"
        ws["B6"] = "Provincia"
        ws.merge_cells("B6:C6")
        for j, lbl in enumerate(etiquetas_fecha, start=4):
            ws.cell(row=6, column=j, value=lbl)
        row_cur = 7
        for cod, _, etiqueta in PROVINCIAS_CANONICAS_24:
            ws.cell(row=row_cur, column=2, value=cod)
            ws.cell(row=row_cur, column=3, value=etiqueta)
            if modo == "total":
                vals = [a + b for a, b in zip(priv_prov[cod], pub_prov[cod])]
            elif modo == "priv":
                vals = priv_prov[cod]
            else:
                vals = pub_prov[cod]
            for j, v in enumerate(vals, start=4):
                ws.cell(row=row_cur, column=j, value=v)
            row_cur += 1

        # Fila 90 (Zonas no delimitadas): col B + col C
        ws.cell(row=row_cur, column=2, value="90")
        ws.cell(row=row_cur, column=3, value="Zonas no delimitadas")
        if modo in ("total", "priv"):
            for j, v in enumerate(znd_priv, start=4):
                if v is not None:
                    ws.cell(row=row_cur, column=j, value=v)
        row_cur += 1

        # Filas residuales y totales: col B solamente (col C = None bajo merge B:C)
        def _add_merged_row(label: str, vals: list[object] | None) -> None:
            # `nonlocal row_cur` permite avanzar el contador `row_cur` de la función externa `_escribir_hoja_provincial`.
            nonlocal row_cur
            ws.cell(row=row_cur, column=2, value=label)
            ws.merge_cells(start_row=row_cur, start_column=2, end_row=row_cur, end_column=3)
            if vals is not None:
                for j, v in enumerate(vals, start=4):
                    if v is not None:
                        ws.cell(row=row_cur, column=j, value=v)
            row_cur += 1

        if modo == "total":
            _add_merged_row("Z0_Nocla_ubicacion", z0_priv)
            _add_merged_row("Z1_Doméstico", dom_nac)
            _add_merged_row("Z2_Campesino", ssc_nac)
            _add_merged_row("Total Empleo registrado", tot_nac)
            _add_merged_row("Z3_Semicontribuyente", semi_vals)
            _add_merged_row("Z4_Voluntario", vol_vals)
            _add_merged_row("Total afiliados IESS", afiliados_tot)
        elif modo == "priv":
            _add_merged_row("Z0_Nocla_ubicacion", z0_priv)
            _add_merged_row("Z1_Doméstico", None)
            _add_merged_row("Z2_Campesino", None)
            _add_merged_row("Z3_Semicontribuyente", None)
            _add_merged_row("Z4_Voluntario", None)
            _add_merged_row("Total Empleo registrado", priv_nac)
        else:
            _add_merged_row("Z0_Nocla_ubicacion", None)
            _add_merged_row("Z1_Doméstico", None)
            _add_merged_row("Z2_Campesino", None)
            _add_merged_row("Z3_Semicontribuyente", None)
            _add_merged_row("Z4_Voluntario", None)
            _add_merged_row("Total Empleo registrado", pub_nac)

        # Separador vacio + Fuente / Notas
        row_cur += 1
        ws.cell(row=row_cur, column=2, value="Fuente: REESS - INEC")
        ws.cell(row=row_cur + 1, column=2, value="Notas:")

    _escribir_hoja_provincial("1_1_8", "total")
    _escribir_hoja_provincial("2_1_4", "priv")
    _escribir_hoja_provincial("2_2_4", "pub")

    # Si el test pasó un `mutador` (función saboteadora), la aplicamos justo antes de guardar.
    if mutador is not None:
        mutador(wb)

    wb.save(ruta)
    wb.close()
    return ruta


def _crear_parquets_fase6a_sinteticos(
    directorio: Path,
    *,
    descuadrar_pob_continental: bool = False,
) -> tuple[Path, Path]:
    """Construye los dos Parquet sintéticos de Fase 6A con cardinalidad exacta (221x26 y 218x180).

    Fabrica `poblacion_cantonal_2010_2035.parquet` (5,746 filas) y
    `tasas_homicidios_cantonal_mensual.parquet` (39,240 filas) consistentes entre sí.
    Si `descuadrar_pob_continental=True`, suma `+77` habitantes en un solo mes de un cantón
    para comprobar en `test_12` que el cruce de población entre ambos Parquets detecta el error.
    """
    directorio.mkdir(parents=True, exist_ok=True)

    # Distribuir 221 cantones: 3 en Galapagos ('20'), 218 repartidos en las 23 continentales
    cantones: list[tuple[str, str, str, str, str, str, str, bool]] = []
    # 218 = 23 * 9 + 11 => primeras 11 continentales tienen 10 cantones, restantes 12 tienen 9
    cont_provs = [p for p in PROVINCIAS_CANONICAS_24 if p[0] != DPA_PROVIN_GALAPAGOS]
    for idx_p, (dpa_p, prov_norm, prov_etq) in enumerate(cont_provs):
        n_c = 10 if idx_p < 11 else 9
        for c in range(1, n_c + 1):
            dpa_c = f"{dpa_p}{c:02d}"
            cantones.append(
                (dpa_p, dpa_c, dpa_c, prov_norm, f"CANTON {dpa_c}", prov_etq, f"Cantón {dpa_c}", False)
            )
    # 3 cantones en Galapagos
    for c in range(1, 4):
        dpa_c = f"20{c:02d}"
        cantones.append(
            ("20", dpa_c, dpa_c, "GALAPAGOS", f"CANTON {dpa_c}", "Galápagos", f"Cantón {dpa_c}", True)
        )

    assert len(cantones) == 221

    filas_pob: list[dict[str, object]] = []
    pob_lookup: dict[tuple[str, int], int] = {}
    for anio in range(ANIO_INICIO_POBLACION, ANIO_FIN_POBLACION + 1):
        serie = "estimacion" if anio <= ANIO_FIN_ESTIMACION else "proyeccion"
        for dpa_p, dpa_c, dpa_shp, prov, cant, prov_e, cant_e, es_gal in cantones:
            pob = 10_000 + (anio - 2010) * 100 + int(dpa_p) * 50
            pob_lookup[(dpa_c, anio)] = pob
            filas_pob.append(
                {
                    "dpa_provin": dpa_p,
                    "dpa_canton": dpa_c,
                    "dpa_canton_shp": dpa_shp,
                    "provincia": prov,
                    "canton": cant,
                    "provincia_etiqueta": prov_e,
                    "canton_etiqueta": cant_e,
                    "anio": anio,
                    "poblacion": pob,
                    "tipo_serie_poblacion": serie,
                    "es_galapagos": es_gal,
                }
            )

    df_pob = pd.DataFrame(filas_pob)
    ruta_pob = directorio / ARCHIVO_POBLACION
    df_pob.to_parquet(ruta_pob, engine="pyarrow", compression="snappy", index=False)

    filas_tasas: list[dict[str, object]] = []
    cantones_cont = [c for c in cantones if not c[7]]
    for anio in range(2010, 2025):
        serie = "estimacion" if anio <= ANIO_FIN_ESTIMACION else "proyeccion"
        ventana = "plan_2010_2023" if anio <= ANIO_FIN_VENTANA_PLAN else "extension_2024"
        for mes in range(1, 13):
            periodo = f"{anio:04d}-{mes:02d}"
            for idx_c, (dpa_p, dpa_c, dpa_shp, prov, cant, prov_e, cant_e, _) in enumerate(cantones_cont):
                pob = pob_lookup[(dpa_c, anio)]
                if descuadrar_pob_continental and anio == 2015 and mes == 1 and idx_c == 0:
                    pob += 77
                homi = 1 if (idx_c + mes) % 10 == 0 else 0
                filas_tasas.append(
                    {
                        "dpa_provin": dpa_p,
                        "dpa_canton": dpa_c,
                        "dpa_canton_shp": dpa_shp,
                        "provincia": prov,
                        "canton": cant,
                        "provincia_etiqueta": prov_e,
                        "canton_etiqueta": cant_e,
                        "anio": anio,
                        "mes": mes,
                        "periodo": periodo,
                        "homicidios": homi,
                        "poblacion": pob,
                        "tasa_mensual_no_anualizada_100k": (homi / float(pob)) * 100_000.0,
                        "tipo_serie_poblacion": serie,
                        "ventana_tesis": ventana,
                    }
                )

    df_tasas = pd.DataFrame(filas_tasas)
    ruta_tasas = directorio / ARCHIVO_TASAS_MENSUAL
    df_tasas.to_parquet(ruta_tasas, engine="pyarrow", compression="snappy", index=False)
    return ruta_pob, ruta_tasas


# `@pytest.fixture` ("preparador reutilizable"): cada vez que un test pide `insumos_sinteticos`
# en sus parámetros, `pytest` ejecuta esta función antes del test y le entrega el diccionario
# recién creado en su propia carpeta temporal `tmp_path` (aislado de los demás tests).
@pytest.fixture
def insumos_sinteticos(tmp_path: Path) -> dict[str, Path]:
    """Crea un conjunto completo de insumos sinteticos validos en `tmp_path`."""
    raw_dir = tmp_path / "raw"
    p6a_in = tmp_path / "fase6a_in"
    out_dir = tmp_path / "out"
    rep_path = tmp_path / "reports" / "verificacion_series_exogenas.md"

    ipc_path = crear_excel_bce_sintetico(raw_dir / se.NOMBRE_EXCEL_IPC)
    reess_path = crear_excel_reess_sintetico(raw_dir / se.NOMBRE_EXCEL_REESS)
    pob_path, tasas_path = _crear_parquets_fase6a_sinteticos(p6a_in)

    return {
        "ipc": ipc_path,
        "reess": reess_path,
        "pob": pob_path,
        "tasas": tasas_path,
        "out": out_dir,
        "report": rep_path,
    }


# ---------------------------------------------------------------------------
# 16 escenarios unitarios (prueban el "camino feliz" y 15 tipos de sabotaje)
# ---------------------------------------------------------------------------
# Nota sobre `with pytest.raises(ValueError, match="..."):` que verás repetido abajo:
# Es una "trampa de error esperada": la prueba SOLO pasa en VERDE si el código de adentro
# rechaza el dato roto lanzando `ValueError` con un mensaje que coincida con `match`. Si el
# código NO fallara (dejando pasar un dato corrupto), la prueba fallaría en ROJO.


def test_01_corrida_sintetica_valida_esquemas_y_escalas(insumos_sinteticos: dict[str, Path]) -> None:
    """Camino feliz completo: verifica dimensiones, nombres, tipos (`dtypes`), escalas, alerta 2010, exclusiones y deflación negativa."""
    res = se.ejecutar_pipeline(
        excel_ipc_path=insumos_sinteticos["ipc"],
        excel_reess_path=insumos_sinteticos["reess"],
        poblacion_path=insumos_sinteticos["pob"],
        tasas_mensual_path=insumos_sinteticos["tasas"],
        output_dir=insumos_sinteticos["out"],
        report_path=insumos_sinteticos["report"],
        escribir=True,
    )

    df_nac = res.df_nacional
    df_prov = res.df_provincial

    # Comprueba formas exactas: 180 meses x 30 columnas (nacional) y 4,140 filas x 16 columnas (provincial).
    assert df_nac.shape == (180, 30)
    assert df_prov.shape == (4_140, 16)
    assert tuple(df_nac.columns) == se.COLUMNAS_PANEL_NACIONAL
    assert tuple(df_prov.columns) == se.COLUMNAS_PANEL_PROVINCIAL

    for col, dtype_esp in se.DTYPES_PANEL_NACIONAL.items():
        assert str(df_nac[col].dtype) == dtype_esp
    for col, dtype_esp in se.DTYPES_PANEL_PROVINCIAL.items():
        assert str(df_prov[col].dtype) == dtype_esp

    # Tasas, participaciones 0-100, razones 0-1 y alerta 2010 (exactamente 12 meses True solo en 2010).
    assert "tasa_mensual_no_anualizada_100k" in df_nac.columns
    assert "tasa_mensual_no_anualizada_100k" in df_prov.columns
    assert ((df_nac["participacion_empleo_joven_sin_ssc_pct"] > 0) & (df_nac["participacion_empleo_joven_sin_ssc_pct"] <= 100)).all()
    assert ((df_prov["participacion_empleo_privado_pct"] > 0) & (df_prov["participacion_empleo_privado_pct"] <= 100)).all()
    assert ((df_nac["razon_empleo_formal_sin_ssc_poblacion_nac"] > 0) & (df_nac["razon_empleo_formal_sin_ssc_poblacion_nac"] <= 1.0)).all()
    assert ((df_prov["razon_empleo_formal_priv_pub_poblacion"] > 0) & (df_prov["razon_empleo_formal_priv_pub_poblacion"] <= 1.0)).all()
    assert int(df_nac["alerta_quiebre_ssc_2010"].sum()) == 12
    assert bool(df_nac.loc[df_nac["anio"] == 2010, "alerta_quiebre_ssc_2010"].all())
    assert not bool(df_nac.loc[df_nac["anio"] > 2010, "alerta_quiebre_ssc_2010"].any())

    # Exclusiones: 5_Semi contribuyente / 6_Voluntarios ausentes en nacional, Galapagos '20' ausente en provincial, 4_1_1 no leida
    assert "20" not in set(df_prov["dpa_provin"])
    assert "4_1_1" not in se.HOJAS_REESS_REQUERIDAS
    assert (df_nac["empleo_privado"] + df_nac["empleo_publico"] + df_nac["empleo_domestico"] + df_nac["empleo_ssc"] == df_nac["empleo_registrado_total"]).all()
    # Verificar que variaciones negativas de deflacion (mes == 7) fueron preservadas
    assert (df_nac.loc[df_nac["mes"] == 7, "ipc_general_var_mensual_pct"] < 0).all()


# `@pytest.mark.parametrize` corre este test 6 veces probando 6 valores corruptos distintos en el bloque INDICE del BCE:
# texto libre (`"abc"`), separador de miles (`"1.234,56"`), vacío (`None`), booleano (`True`), cero (`0.0`) y negativo (`-5.0`).
@pytest.mark.parametrize("valor_malo", ["abc", "1.234,56", None, True, 0.0, -5.0])
def test_02_decimales_bce_corruptos_y_negativos_en_indice(
    insumos_sinteticos: dict[str, Path],
    tmp_path: Path,
    valor_malo: object,
) -> None:
    """Verifica que el lector del BCE rechace cualquier valor inválido, nulo, cero o negativo en el índice IPC."""
    ipc_malo = crear_excel_bce_sintetico(
        tmp_path / "bce_corrupto.xlsx",
        celda_corrupta_indice=("2012-03", valor_malo),
    )
    with pytest.raises(ValueError, match="BCE"):
        se.ejecutar_pipeline(
            excel_ipc_path=ipc_malo,
            excel_reess_path=insumos_sinteticos["reess"],
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )


def test_03_falta_mes_rezago_2009_bce(insumos_sinteticos: dict[str, Path], tmp_path: Path) -> None:
    """Verifica que si falta un mes de rezago de 2009 (`2009-06`), el lector del BCE lo detecta porque no podría calcular la inflación anual de `2010-06`."""
    ipc_sin_2009 = crear_excel_bce_sintetico(
        tmp_path / "bce_sin_2009.xlsx",
        omitir_periodo_indice="2009-06",
    )
    with pytest.raises(ValueError, match="2009-06|Faltan"):
        se.ejecutar_pipeline(
            excel_ipc_path=ipc_sin_2009,
            excel_reess_path=insumos_sinteticos["reess"],
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )


def test_04_cambio_base_unidad_del_cuadro_bce(
    insumos_sinteticos: dict[str, Path], tmp_path: Path
) -> None:
    """Verifica que si el BCE cambia el año base oficial (ej. `año 2014=100` en lugar de `julio 2025-junio 2026=100`), el pipeline aborte con error claro."""
    ipc_otra_base = crear_excel_bce_sintetico(
        tmp_path / "bce_otra_base.xlsx",
        base_texto="Unidad del cuadro: Índice, año 2014=100; variación anual, mensual y acumulada",
    )
    with pytest.raises(ValueError, match="Base oficial IPC"):
        se.ejecutar_pipeline(
            excel_ipc_path=ipc_otra_base,
            excel_reess_path=insumos_sinteticos["reess"],
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )


def test_05_discrepancia_variacion_bce_y_desalineacion(
    insumos_sinteticos: dict[str, Path], tmp_path: Path
) -> None:
    """Verifica 2 sabotajes de variación del BCE: perturbar `2018-04` en `+0.005` pp y correr 1 columna todo el bloque de variación mensual."""
    ipc_diff = crear_excel_bce_sintetico(
        tmp_path / "bce_diff.xlsx",
        perturbar_var_mensual=("2018-04", 0.005),
    )
    with pytest.raises(ValueError, match="Discrepancia BCE VAR_MENSUAL"):
        se.ejecutar_pipeline(
            excel_ipc_path=ipc_diff,
            excel_reess_path=insumos_sinteticos["reess"],
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )

    ipc_desal = crear_excel_bce_sintetico(
        tmp_path / "bce_desal.xlsx",
        desalinear_var_mensual=True,
    )
    with pytest.raises(ValueError, match="Discrepancia BCE|BCE"):
        se.ejecutar_pipeline(
            excel_ipc_path=ipc_desal,
            excel_reess_path=insumos_sinteticos["reess"],
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )


def test_06_hoja_reess_faltante_o_categoria_desconocida_1_1_5(
    insumos_sinteticos: dict[str, Path], tmp_path: Path
) -> None:
    """Verifica 2 defectos estructurales del REESS: falta la pestaña `2_4_3` o aparece una etiqueta nueva fuera del vocabulario cerrado en `1_1_5`."""
    reess_sin_hoja = crear_excel_reess_sintetico(
        tmp_path / "reess_sin_243.xlsx", omitir_hoja="2_4_3"
    )
    with pytest.raises(ValueError, match="2_4_3"):
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=reess_sin_hoja,
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )

    def _agregar_cat(wb: openpyxl.Workbook) -> None:
        ws = wb["1_1_5"]
        ws.insert_rows(15)
        ws.cell(row=15, column=2, value="7_Categoria_Nueva_Inesperada")
        ws.cell(row=15, column=15, value=123)

    reess_cat = crear_excel_reess_sintetico(
        tmp_path / "reess_cat_extra.xlsx", mutador=_agregar_cat
    )
    with pytest.raises(ValueError, match="vocabulario cerrado"):
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=reess_cat,
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )


def test_07_descuadre_sectorial_1_1_5(
    insumos_sinteticos: dict[str, Path], tmp_path: Path
) -> None:
    """Verifica que si la fila `TOTAL EMPLEO REGISTRADO` de `1_1_5` difiere por `+5` de `priv+pub+dom+ssc`, el lector aborte."""
    def _romper_115(wb: openpyxl.Workbook) -> None:
        ws = wb["1_1_5"]
        ws.cell(row=11, column=15, value=int(ws.cell(row=11, column=15).value) + 5)

    reess_malo = crear_excel_reess_sintetico(tmp_path / "reess_115.xlsx", mutador=_romper_115)
    with pytest.raises(ValueError, match="REESS 1_1_5"):
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=reess_malo,
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )


def test_08_descuadre_2_0_3_o_2_4_3(
    insumos_sinteticos: dict[str, Path], tmp_path: Path
) -> None:
    """Verifica que un descuadre de `+1` persona en los totales de las hojas de edad `2_0_3` o `2_4_3` respecto a `1_1_5` sea atrapado."""
    def _romper_203(wb: openpyxl.Workbook) -> None:
        ws = wb["2_0_3"]
        ws.cell(row=13, column=15, value=int(ws.cell(row=13, column=15).value) + 1)

    reess_203 = crear_excel_reess_sintetico(tmp_path / "reess_203.xlsx", mutador=_romper_203)
    with pytest.raises(ValueError, match="REESS 2_0_3"):
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=reess_203,
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )

    def _romper_243(wb: openpyxl.Workbook) -> None:
        ws = wb["2_4_3"]
        ws.cell(row=13, column=15, value=int(ws.cell(row=13, column=15).value) + 1)

    reess_243 = crear_excel_reess_sintetico(tmp_path / "reess_243.xlsx", mutador=_romper_243)
    with pytest.raises(ValueError, match="REESS 2_4_3"):
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=reess_243,
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )


def test_09_descuadre_masa_salarial_o_identidad_salarial(
    insumos_sinteticos: dict[str, Path], tmp_path: Path
) -> None:
    """Verifica 2 sabotajes salariales: romper el total de masa salarial (`5_1_3`) en 0.1% y sumar `$0.05` al salario promedio (`4_2_3`)."""
    def _romper_masa(wb: openpyxl.Workbook) -> None:
        ws = wb["5_1_3"]
        ws.cell(row=13, column=15, value=float(ws.cell(row=13, column=15).value) * 1.001)

    reess_masa = crear_excel_reess_sintetico(tmp_path / "reess_513.xlsx", mutador=_romper_masa)
    with pytest.raises(ValueError, match="REESS 5_1_3"):
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=reess_masa,
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )

    def _romper_salario(wb: openpyxl.Workbook) -> None:
        ws = wb["4_2_3"]
        ws.cell(row=14, column=15, value=float(ws.cell(row=14, column=15).value) + 0.05)

    reess_sal = crear_excel_reess_sintetico(tmp_path / "reess_423.xlsx", mutador=_romper_salario)
    with pytest.raises(ValueError, match="REESS 4_2_3 vs 5_1_3"):
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=reess_sal,
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )


def test_10_descuadre_provincial_y_conciliacion_nacional(
    insumos_sinteticos: dict[str, Path], tmp_path: Path
) -> None:
    """Verifica las dos ecuaciones provinciales: `1_1_8 == 2_1_4 + 2_2_4` y conciliación provincial + residuos contra `1_1_5`."""
    def _romper_118(wb: openpyxl.Workbook) -> None:
        ws = wb["1_1_8"]
        ws.cell(row=7, column=16, value=int(ws.cell(row=7, column=16).value) + 3)

    reess_118 = crear_excel_reess_sintetico(tmp_path / "reess_118.xlsx", mutador=_romper_118)
    with pytest.raises(ValueError, match="REESS provincial"):
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=reess_118,
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )

    def _romper_conciliacion(wb: openpyxl.Workbook) -> None:
        # Incrementa 1_1_8 y 2_1_4 por igual (mantiene 1_1_8 == 2_1_4 + 2_2_4) pero descuadra contra 1_1_5
        for h in ("1_1_8", "2_1_4"):
            ws = wb[h]
            ws.cell(row=7, column=16, value=int(ws.cell(row=7, column=16).value) + 4)

    reess_conc = crear_excel_reess_sintetico(
        tmp_path / "reess_conc.xlsx", mutador=_romper_conciliacion
    )
    with pytest.raises(ValueError, match="Conciliacion"):
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=reess_conc,
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )


def test_11_provincia_faltante_dpa_invalido_o_nombre_discrepante(
    insumos_sinteticos: dict[str, Path], tmp_path: Path
) -> None:
    """Verifica el control territorial en REESS: rechaza códigos DPA inexistentes (`'99'`) o nombres de provincia que no coinciden con el catálogo INEC."""
    def _dpa_invalido(wb: openpyxl.Workbook) -> None:
        wb["1_1_8"].cell(row=7, column=2, value="99")

    reess_dpa = crear_excel_reess_sintetico(tmp_path / "reess_dpa.xlsx", mutador=_dpa_invalido)
    with pytest.raises(ValueError, match="codigo DPA provincial invalido|faltan provincias"):
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=reess_dpa,
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )

    def _nombre_discrepante(wb: openpyxl.Workbook) -> None:
        wb["1_1_8"].cell(row=7, column=3, value="Provincia Inventada")

    reess_nom = crear_excel_reess_sintetico(
        tmp_path / "reess_nom.xlsx", mutador=_nombre_discrepante
    )
    with pytest.raises(ValueError, match="discrepancia nominal"):
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=reess_nom,
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )


def test_12_inconsistencia_poblacion_continental_entre_parquets(
    insumos_sinteticos: dict[str, Path], tmp_path: Path
) -> None:
    """Verifica que si `poblacion_cantonal` y `tasas_mensual` difieren en población (+77 hab.), `_cargar_y_agregar_fase6a` lo rechace."""
    pob_bad, tasas_bad = _crear_parquets_fase6a_sinteticos(
        tmp_path / "p6a_bad", descuadrar_pob_continental=True
    )
    with pytest.raises(ValueError, match="Descuadre de poblacion"):
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=insumos_sinteticos["reess"],
            poblacion_path=pob_bad,
            tasas_mensual_path=tasas_bad,
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=False,
        )


def test_13_no_sobrescritura_salidas_previas_si_falla_validacion(
    insumos_sinteticos: dict[str, Path], tmp_path: Path
) -> None:
    """Garantía de seguridad ("todo o nada"): genera salidas válidas, luego corre con un BCE roto y comprueba que los 3 archivos previos quedan INTACTOS byte a byte."""
    se.ejecutar_pipeline(
        excel_ipc_path=insumos_sinteticos["ipc"],
        excel_reess_path=insumos_sinteticos["reess"],
        poblacion_path=insumos_sinteticos["pob"],
        tasas_mensual_path=insumos_sinteticos["tasas"],
        output_dir=insumos_sinteticos["out"],
        report_path=insumos_sinteticos["report"],
        escribir=True,
    )
    nac_path = insumos_sinteticos["out"] / se.ARCHIVO_PANEL_NACIONAL
    prov_path = insumos_sinteticos["out"] / se.ARCHIVO_PANEL_PROVINCIAL
    rep_path = insumos_sinteticos["report"]

    # Guardamos una "fotografía" en bytes de los 3 archivos válidos antes de provocar el error.
    bytes_previos = {
        p: p.read_bytes() for p in (nac_path, prov_path, rep_path)
    }

    ipc_malo = crear_excel_bce_sintetico(
        tmp_path / "bce_falla.xlsx", perturbar_var_mensual=("2020-02", 0.5)
    )
    with pytest.raises(ValueError):
        se.ejecutar_pipeline(
            excel_ipc_path=ipc_malo,
            excel_reess_path=insumos_sinteticos["reess"],
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=True,
        )

    for p, contenido in bytes_previos.items():
        assert p.read_bytes() == contenido


def test_14_limpieza_temporales_ante_permission_error(
    insumos_sinteticos: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Simula con `monkeypatch` que Windows bloquea el archivo destino (`PermissionError`) y comprueba que `finally:` borra TODOS los archivos `.tmp.*`."""
    def _fallar_replace(src: object, dst: object) -> None:
        raise PermissionError("archivo bloqueado simulado")

    monkeypatch.setattr(se.os, "replace", _fallar_replace)

    with pytest.raises(PermissionError) as excinfo:
        se.ejecutar_pipeline(
            excel_ipc_path=insumos_sinteticos["ipc"],
            excel_reess_path=insumos_sinteticos["reess"],
            poblacion_path=insumos_sinteticos["pob"],
            tasas_mensual_path=insumos_sinteticos["tasas"],
            output_dir=insumos_sinteticos["out"],
            report_path=insumos_sinteticos["report"],
            escribir=True,
        )

    assert se.ARCHIVO_PANEL_NACIONAL in str(excinfo.value)
    # `.glob("*.tmp.*")` busca cualquier archivo temporal rezagado; ambas listas deben quedar vacías `[]`.
    assert list(insumos_sinteticos["out"].glob("*.tmp.*")) == []
    assert list(insumos_sinteticos["report"].parent.glob("*.tmp.*")) == []


def test_15_determinismo_e_idempotencia_cli(insumos_sinteticos: dict[str, Path]) -> None:
    """Ejecuta `se.main(argv)` DOS veces seguidas y comprueba que los Parquets son idénticos, el `.md` es igual byte a byte, no fuga rutas absolutas ni incluye reloj (`Fecha UTC`)."""
    argv = [
        "--excel-ipc-path",
        str(insumos_sinteticos["ipc"]),
        "--excel-reess-path",
        str(insumos_sinteticos["reess"]),
        "--poblacion-path",
        str(insumos_sinteticos["pob"]),
        "--tasas-mensual-path",
        str(insumos_sinteticos["tasas"]),
        "--output-dir",
        str(insumos_sinteticos["out"]),
        "--report-path",
        str(insumos_sinteticos["report"]),
    ]

    assert se.main(argv) == 0
    nac_1 = pd.read_parquet(insumos_sinteticos["out"] / se.ARCHIVO_PANEL_NACIONAL)
    prov_1 = pd.read_parquet(insumos_sinteticos["out"] / se.ARCHIVO_PANEL_PROVINCIAL)
    rep_1 = insumos_sinteticos["report"].read_bytes()

    assert se.main(argv) == 0
    nac_2 = pd.read_parquet(insumos_sinteticos["out"] / se.ARCHIVO_PANEL_NACIONAL)
    prov_2 = pd.read_parquet(insumos_sinteticos["out"] / se.ARCHIVO_PANEL_PROVINCIAL)
    rep_2 = insumos_sinteticos["report"].read_bytes()

    # `assert_frame_equal` compara ambos DataFrames celda por celda, índice y dtype exacto.
    pd.testing.assert_frame_equal(nac_1, nac_2)
    pd.testing.assert_frame_equal(prov_1, prov_2)
    assert rep_1 == rep_2

    texto_rep = rep_1.decode("utf-8")
    assert "<externo>/" in texto_rep
    assert str(insumos_sinteticos["out"]).replace("\\", "/") not in texto_rep
    assert "Fecha UTC" not in texto_rep


def test_16_manejo_errores_cli(
    insumos_sinteticos: dict[str, Path],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Comprueba que `se.main(...)` devuelve código `1` y un mensaje `[ERROR]` ASCII-seguro en `stderr` ante un archivo inexistente o un `.xlsx` corrupto."""
    # 1. Archivo faltante
    rc_missing = se.main(
        [
            "--excel-ipc-path",
            str(tmp_path / "inexistente.xlsx"),
            "--excel-reess-path",
            str(insumos_sinteticos["reess"]),
            "--poblacion-path",
            str(insumos_sinteticos["pob"]),
            "--tasas-mensual-path",
            str(insumos_sinteticos["tasas"]),
            "--output-dir",
            str(insumos_sinteticos["out"]),
            "--report-path",
            str(insumos_sinteticos["report"]),
        ]
    )
    assert rc_missing == 1
    err_missing = capsys.readouterr().err
    assert "[ERROR] series_exogenas:" in err_missing
    err_missing.encode("ascii")

    # 2. Excel corrupto (ZIP invalido)
    corrupto = tmp_path / "corrupto.xlsx"
    corrupto.write_bytes(b"esto no es un archivo xlsx valido")
    rc_bad = se.main(
        [
            "--excel-ipc-path",
            str(corrupto),
            "--excel-reess-path",
            str(insumos_sinteticos["reess"]),
            "--poblacion-path",
            str(insumos_sinteticos["pob"]),
            "--tasas-mensual-path",
            str(insumos_sinteticos["tasas"]),
            "--output-dir",
            str(insumos_sinteticos["out"]),
            "--report-path",
            str(insumos_sinteticos["report"]),
        ]
    )
    assert rc_bad == 1
    err_bad = capsys.readouterr().err
    assert "[ERROR] series_exogenas:" in err_bad
    err_bad.encode("ascii")


# ---------------------------------------------------------------------------
# Prueba de integracion solo lectura sobre insumos reales congelados
# ---------------------------------------------------------------------------
# `@pytest.fixture(scope="module")`: se ejecuta UNA sola vez para todo este archivo (ahorra
# tiempo al correr sobre los Excel reales de varios megabytes). Como `tmp_path` solo existe
# por función, aquí usamos `tmp_path_factory.mktemp(...)` para crear carpetas temporales.


@pytest.fixture(scope="module")
def integracion_real(tmp_path_factory: pytest.TempPathFactory) -> dict[str, object]:
    """Ejecuta `ejecutar_pipeline` 2 veces sobre los 4 archivos REALES en carpetas temporales y calcula sus huellas SHA-256."""
    for ruta in (
        se.DEFAULT_EXCEL_IPC_PATH,
        se.DEFAULT_EXCEL_REESS_PATH,
        se.DEFAULT_POBLACION_PATH,
        se.DEFAULT_TASAS_MENSUAL_PATH,
    ):
        if not ruta.is_file():
            pytest.skip(f"Insumo real no disponible: {ruta}")

    out_dir = tmp_path_factory.mktemp("fase6a_real_out")
    rep_path = tmp_path_factory.mktemp("fase6a_real_rep") / "verificacion_series_exogenas.md"

    # Corrida 1 + huella digital criptográfica SHA-256 del reporte generado:
    res1 = se.ejecutar_pipeline(output_dir=out_dir, report_path=rep_path, escribir=True)
    sha1 = hashlib.sha256(rep_path.read_bytes()).hexdigest()

    # Corrida 2 idéntica + segunda huella digital SHA-256:
    res2 = se.ejecutar_pipeline(output_dir=out_dir, report_path=rep_path, escribir=True)
    sha2 = hashlib.sha256(rep_path.read_bytes()).hexdigest()

    return {"res1": res1, "res2": res2, "sha1": sha1, "sha2": sha2, "out_dir": out_dir, "rep_path": rep_path}


def test_integracion_insumos_reales_y_determinismo(integracion_real: dict[str, object]) -> None:
    """Verifica con los datos REALES de Ecuador los `38,565` homicidios, tolerancias <= 1e-6, estabilidad juvenil en el quiebre SSC 2010 y determinismo SHA-256."""
    res1 = integracion_real["res1"]
    res2 = integracion_real["res2"]
    assert isinstance(res1, se.ResultadoSeriesExogenas)
    assert isinstance(res2, se.ResultadoSeriesExogenas)

    assert res1.df_nacional.shape == (180, 30)
    assert res1.df_provincial.shape == (4_140, 16)
    assert res1.validacion.total_homicidios == 38_565
    assert int(res1.df_nacional["homicidios_continental"].sum()) == 38_565
    assert int(res1.df_provincial["homicidios"].sum()) == 38_565
    assert int(res1.df_nacional.isna().sum().sum()) == 0
    assert int(res1.df_provincial.isna().sum().sum()) == 0
    assert res1.validacion.max_diff_ipc_var_mensual_pp <= 1e-6
    assert res1.validacion.max_diff_ipc_var_anual_pp <= 1e-6
    assert res1.validacion.max_abs_diff_salario_usd <= 1e-6

    # Estabilidad de participacion juvenil sin SSC entre 2010-03 y 2010-06 (< 0.1 pp):
    # demuestra que al restar el Seguro Social Campesino (`2_0_3 - 2_4_3`) la serie juvenil
    # NO sufre el salto artificial de junio 2010!
    mar_2010 = float(
        res1.df_nacional.loc[
            res1.df_nacional["periodo"] == "2010-03",
            "participacion_empleo_joven_sin_ssc_pct",
        ].iloc[0]
    )
    jun_2010 = float(
        res1.df_nacional.loc[
            res1.df_nacional["periodo"] == "2010-06",
            "participacion_empleo_joven_sin_ssc_pct",
        ].iloc[0]
    )
    assert abs(jun_2010 - mar_2010) < 0.1

    # Igualdad SHA-256 byte a byte entre dos corridas consecutivas (reproducibilidad total).
    assert integracion_real["sha1"] == integracion_real["sha2"]
    pd.testing.assert_frame_equal(res1.df_nacional, res2.df_nacional)
    pd.testing.assert_frame_equal(res1.df_provincial, res2.df_provincial)
