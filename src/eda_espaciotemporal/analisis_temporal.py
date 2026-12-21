"""Modulo 6B.1 - Analisis temporal y cambios de regimen (Fase 6B).

Lee en modo solo lectura `homi_final.parquet` (Fase 5) y `panel_nacional_mensual.parquet`
(Fase 6A) y produce:

* 4 Parquets cerrados en `data/processed/fase6b/` (catalogo de hitos, series `MS`/`QS`/`YS`
  con `STL`, quiebres `PELT` y composicion temporal),
* 6 figuras PNG (300 DPI) en `reports/figures/eda/`,
* un reporte Markdown determinista en `reports/eda/analisis_temporal.md`.

Anti-fuga: `STL` y `PELT` del alcance `entrenamiento` se calculan sobre una copia recortada
a `anio <= anio_max`; ninguna estadistica observa meses posteriores.

Uso: `python -m src.eda_espaciotemporal.analisis_temporal [--anio-max 2023]`.
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import ruptures as rpt
from statsmodels.tsa.seasonal import STL

from src.eda_espaciotemporal._figuras_temporales import (
    NOMBRES_FIGURAS_TEMPORALES,
    generar_figuras_temporales,
)
from src.eda_espaciotemporal._utilidades_fase6b import (
    a_ascii_seguro,
    calcular_consenso_quiebres,
    escapar_celda_markdown,
    formatear_ruta_reporte,
    promover_temporales_en_dos_fases,
    ruta_temporal_hermana,
)
from src.eda_espaciotemporal.series_exogenas import (
    COLUMNAS_PANEL_NACIONAL,
    DTYPES_PANEL_NACIONAL,
    PERIODOS_PANEL,
    PERIODOS_PANEL_SET,
)
from src.eda_espaciotemporal.unidades_espaciales import (
    MESES_ES_A_INT,
    TOLERANCIA_ADITIVA_TASAS,
)
from src.ingesta.config import (
    ANIO_CORTE_ANALISIS,
    ANIO_INICIO_ESTUDIO,
    ANIO_MAXIMO,
    DATA_PROCESSED_FASE6B_DIR,
    NOMBRE_CATALOGO_HITOS_FASE6B,
    NOMBRE_SERIES_TEMPORALES_FASE6B,
    REPORTS_EDA_DIR,
    REPORTS_FIGURES_EDA_DIR,
    SALIDA_PANEL_NACIONAL_FASE6A,
    SALIDA_PARQUET_FINAL,
)

# ---------------------------------------------------------------------------
# Constantes publicas
# ---------------------------------------------------------------------------
DEFAULT_HOMI_PATH = SALIDA_PARQUET_FINAL
DEFAULT_PANEL_NACIONAL_PATH = SALIDA_PANEL_NACIONAL_FASE6A
DEFAULT_OUTPUT_DIR = DATA_PROCESSED_FASE6B_DIR
DEFAULT_FIGURES_DIR = REPORTS_FIGURES_EDA_DIR
DEFAULT_REPORT_PATH = REPORTS_EDA_DIR / "analisis_temporal.md"
DEFAULT_ANIO_MAX = ANIO_CORTE_ANALISIS

ARCHIVO_CATALOGO_HITOS = NOMBRE_CATALOGO_HITOS_FASE6B
ARCHIVO_SERIES_TEMPORALES = NOMBRE_SERIES_TEMPORALES_FASE6B
ARCHIVO_QUIEBRES_PELT = "quiebres_pelt_6b.parquet"
ARCHIVO_COMPOSICION_TEMPORAL = "composicion_temporal_6b.parquet"
FIGURAS_TEMPORALES_6B = NOMBRES_FIGURAS_TEMPORALES

COLUMNAS_HOMI_REQUERIDAS: tuple[str, ...] = (
    "fecha_hecho",
    "anio_hecho",
    "mes_hecho",
    "dia_semana",
    "hora_aproximada",
    "AUX_HORA_SISTEMA",
    "tipo_arma",
    "zona_tipo",
    "lugar_especifico",
    "tipo_delito",
)

COLUMNAS_HITOS_DUMMIES: tuple[str, ...] = (
    "hito_covid_confinamiento",
    "hito_crisis_carcelaria",
    "hito_estado_excepcion_seguridad",
    "hito_conflicto_armado_interno",
)

COLUMNAS_CATALOGO_HITOS: tuple[str, ...] = (
    "periodo",
    *COLUMNAS_HITOS_DUMMIES,
    "hito_codigo",
    "hito_nombre",
    "marco_normativo",
    "cobertura_territorial",
    "notas",
)
DTYPES_CATALOGO_HITOS: Mapping[str, str] = MappingProxyType(
    {
        "periodo": "string",
        **{c: "int8" for c in COLUMNAS_HITOS_DUMMIES},
        "hito_codigo": "string",
        "hito_nombre": "string",
        "marco_normativo": "string",
        "cobertura_territorial": "string",
        "notas": "string",
    }
)

COLUMNAS_SERIES_TEMPORALES: tuple[str, ...] = (
    "alcance",
    "anio_max_alcance",
    "frecuencia",
    "periodo",
    "fecha_inicio",
    "anio",
    "mes",
    "trimestre",
    "homicidios_continental",
    "poblacion_continental",
    "tasa_periodo_100k",
    "log1p_homicidios",
    "stl_nivel_tendencia",
    "stl_nivel_estacional",
    "stl_nivel_residuo",
    "stl_log1p_tendencia",
    "stl_log1p_estacional",
    "stl_log1p_residuo",
)
DTYPES_SERIES_TEMPORALES: Mapping[str, str] = MappingProxyType(
    {
        "alcance": "string",
        "anio_max_alcance": "int64",
        "frecuencia": "string",
        "periodo": "string",
        "fecha_inicio": "datetime64[ns]",
        "anio": "int64",
        "mes": "Int64",
        "trimestre": "Int64",
        "homicidios_continental": "int64",
        "poblacion_continental": "int64",
        "tasa_periodo_100k": "float64",
        "log1p_homicidios": "float64",
        "stl_nivel_tendencia": "float64",
        "stl_nivel_estacional": "float64",
        "stl_nivel_residuo": "float64",
        "stl_log1p_tendencia": "float64",
        "stl_log1p_estacional": "float64",
        "stl_log1p_residuo": "float64",
    }
)

COLUMNAS_QUIEBRES_PELT: tuple[str, ...] = (
    "alcance",
    "anio_max_alcance",
    "serie",
    "modelo",
    "multiplicador_pen",
    "sigma_hat",
    "sigma_hat_fallback_std",
    "gamma_rbf",
    "pen_base",
    "pen_efectiva",
    "n_quiebres_config",
    "orden_quiebre",
    "indice_quiebre",
    "periodo_quiebre",
    "en_hito_activo",
    "hito_inicio_mas_cercano",
    "distancia_meses",
)
DTYPES_QUIEBRES_PELT: Mapping[str, str] = MappingProxyType(
    {
        "alcance": "string",
        "anio_max_alcance": "int64",
        "serie": "string",
        "modelo": "string",
        "multiplicador_pen": "float64",
        "sigma_hat": "float64",
        "sigma_hat_fallback_std": "bool",
        "gamma_rbf": "float64",
        "pen_base": "float64",
        "pen_efectiva": "float64",
        "n_quiebres_config": "int64",
        "orden_quiebre": "int64",
        "indice_quiebre": "Int64",
        "periodo_quiebre": "string",
        "en_hito_activo": "bool",
        "hito_inicio_mas_cercano": "string",
        "distancia_meses": "Int64",
    }
)

COLUMNAS_COMPOSICION_TEMPORAL: tuple[str, ...] = (
    "frecuencia",
    "periodo",
    "anio",
    "mes",
    "variable",
    "categoria",
    "homicidios",
    "total_periodo",
    "porcentaje",
)
DTYPES_COMPOSICION_TEMPORAL: Mapping[str, str] = MappingProxyType(
    {
        "frecuencia": "string",
        "periodo": "string",
        "anio": "int64",
        "mes": "Int64",
        "variable": "string",
        "categoria": "string",
        "homicidios": "int64",
        "total_periodo": "int64",
        "porcentaje": "float64",
    }
)

_MARCO_EXCEPCION_2021 = "D.E. 224 (18-oct-2021) y D.E. 257 (18-nov-2021)"

# Tabla normativa declarativa (orden canonico 1..4). Cada tramo:
# (mes_inicio, mes_fin, marco_normativo, cobertura_territorial).
DEFINICION_HITOS_SEGURIDAD: tuple[Mapping[str, object], ...] = (
    MappingProxyType(
        {
            "orden": 1,
            "columna": "hito_covid_confinamiento",
            "codigo": "COVID_CONFINAMIENTO",
            "nombre": "Confinamiento sanitario COVID-19",
            "tramos": (
                (
                    "2020-03",
                    "2020-09",
                    "D.E. 1017 (16-mar-2020), D.E. 1047, D.E. 1074 y D.E. 1126 (hasta 13-sep-2020)",
                    "NACIONAL",
                ),
            ),
        }
    ),
    MappingProxyType(
        {
            "orden": 2,
            "columna": "hito_crisis_carcelaria",
            "codigo": "CRISIS_CARCELARIA",
            "nombre": "Crisis del sistema penitenciario",
            "tramos": (
                (
                    "2021-02",
                    "2023-12",
                    "Masacre penitenciaria 23-feb-2021; D.E. 210 (29-sep-2021) y D.E. 276 (28-nov-2021)",
                    "SISTEMA_PENITENCIARIO",
                ),
            ),
        }
    ),
    MappingProxyType(
        {
            "orden": 3,
            "columna": "hito_estado_excepcion_seguridad",
            "codigo": "ESTADO_EXCEPCION_SEGURIDAD",
            "nombre": "Estados de excepci\u00f3n por seguridad",
            "tramos": (
                ("2021-10", "2021-10", _MARCO_EXCEPCION_2021, "NACIONAL"),
                ("2021-11", "2021-12", _MARCO_EXCEPCION_2021, "FOCALIZADO_PROVINCIAL"),
                ("2022-05", "2022-06", "D.E. 411 (29-abr-2022)", "FOCALIZADO_PROVINCIAL"),
                (
                    "2022-08",
                    "2022-09",
                    "D.E. 527 (14-ago-2022) y D.E. 561 (12-sep-2022)",
                    "FOCALIZADO_PROVINCIAL",
                ),
                ("2022-11", "2022-12", "D.E. 588 (01-nov-2022)", "FOCALIZADO_PROVINCIAL"),
                (
                    "2023-03",
                    "2023-05",
                    "D.E. 681 (03-mar-2023) y D.E. 706 (01-abr-2023)",
                    "FOCALIZADO_PROVINCIAL",
                ),
                (
                    "2023-08",
                    "2023-09",
                    "D.E. 824 (24-jul-2023) y D.E. 841/843 (10-ago-2023)",
                    "NACIONAL",
                ),
                (
                    "2024-01",
                    "2024-03",
                    "D.E. 110 (08-ene-2024) y D.E. 193 (07-mar-2024)",
                    "NACIONAL",
                ),
                (
                    "2024-05",
                    "2024-12",
                    "D.E. 250, D.E. 275, D.E. 318/351, D.E. 377, D.E. 410 y D.E. 469",
                    "FOCALIZADO_PROVINCIAL",
                ),
            ),
        }
    ),
    MappingProxyType(
        {
            "orden": 4,
            "columna": "hito_conflicto_armado_interno",
            "codigo": "CONFLICTO_ARMADO_INTERNO",
            "nombre": "Declaratoria de conflicto armado interno",
            "tramos": (("2024-01", "2024-12", "D.E. 111 (09-ene-2024)", "NACIONAL"),),
        }
    ),
)

NOTAS_TRANSICION_HITOS: Mapping[str, str] = MappingProxyType(
    {
        "2023-12": "Cierre de r\u00e9gimen penitenciario (CRISIS_CARCELARIA) previo al relevo normativo de 2024-01.",
        "2024-01": "Relevo normativo desde CRISIS_CARCELARIA (2023-12) hacia CONFLICTO_ARMADO_INTERNO (D.E. 111).",
        "2024-04": "hito_estado_excepcion_seguridad = 0 por regla >= 10 d\u00edas: D.E. 193 expir\u00f3 el 07-abr-2024 y D.E. 250 se emiti\u00f3 el 30-abr-2024 (8 d\u00edas < 10).",
    }
)

DIAS_SEMANA_ORDEN: tuple[str, ...] = (
    "LUNES",
    "MARTES",
    "MIERCOLES",
    "JUEVES",
    "VIERNES",
    "SABADO",
    "DOMINGO",
)
COBERTURAS_TERRITORIALES_VALIDAS: frozenset[str] = frozenset(
    {"NACIONAL", "FOCALIZADO_PROVINCIAL", "SISTEMA_PENITENCIARIO", "MIXTO", "NINGUNO"}
)
VARIABLES_COMPOSICION: tuple[str, ...] = ("tipo_arma", "zona_tipo", "lugar_especifico", "tipo_delito")
MULTIPLICADORES_PELT: tuple[float, ...] = (0.5, 1.0, 2.0)

STL_PERIOD = 12
STL_SEASONAL = 7
STL_ROBUST = True
PELT_JUMP = 1
PELT_MIN_SIZE = 6
VENTANA_CRUCE_HITOS_MESES = 3
VENTANA_CONSENSO_PELT_MESES = 1
CONSTANTE_MAD_NORMAL = 0.6744897501960817
TOP_K_COMPOSICION_FIGURA = 5
ANIO_MAX_MINIMO = ANIO_INICIO_ESTUDIO + 1
ANIO_MAX_LIMITE_SUPERIOR = ANIO_MAXIMO - 1

_ALCANCES = ("completo", "entrenamiento")
_SERIES_PELT: tuple[tuple[str, str], ...] = (
    ("log1p_homicidios", "log1p_homicidios"),
    ("tasa_mensual_no_anualizada_100k", "tasa_periodo_100k"),
)
_MODELOS_PELT = ("l2", "rbf")
_PRINCIPAL = 1.0
_N_MESES = len(PERIODOS_PANEL)


# ---------------------------------------------------------------------------
# Estructuras inmutables
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class AuditoriaHoraria:
    n_total_homi: int
    n_incluidos_heatmap: int
    n_excluidos_heatmap: int
    n_hora_valida: int
    n_aux_nulo: int
    n_aux_en_rango: int
    n_aux_fuera_rango: int
    n_discrepancias_exactas: int
    n_discrepancias_circulares_gt_1h: int


@dataclass(frozen=True)
class ResumenValidacionTemporal:
    anio_max: int
    total_homicidios: int
    max_abs_diff_mensual_homi_panel: int
    max_error_aditivo_tasas_qs: float
    max_error_aditivo_tasas_ys: float
    max_error_stl_nivel: float
    max_error_stl_log1p: float
    n_configs_pelt: int
    n_configs_pelt_fallback_std: int
    n_configs_pelt_cero_quiebres: int
    meses_alerta_ssc_2010: int
    auditoria_dummies_hitos: tuple[dict[str, object], ...]
    rango_matriz_hitos_completo: int
    rango_matriz_hitos_entrenamiento: int
    dummies_excluidas_entrenamiento: tuple[str, ...]
    colinealidad_exacta_completo: bool
    colinealidad_exacta_entrenamiento: bool
    auditoria_horaria: AuditoriaHoraria


@dataclass(frozen=True)
class ResultadoAnalisisTemporal:
    df_catalogo_hitos: pd.DataFrame
    df_series_temporales: pd.DataFrame
    df_quiebres_pelt: pd.DataFrame
    df_composicion_temporal: pd.DataFrame
    matriz_dia_hora: pd.DataFrame
    validacion: ResumenValidacionTemporal
    reporte_markdown: str


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------
def _validar_anio_max(anio_max: object) -> int:
    if isinstance(anio_max, bool) or not isinstance(anio_max, (int, np.integer)):
        raise ValueError(f"anio_max debe ser un entero (recibido: {anio_max!r}).")
    if not ANIO_MAX_MINIMO <= int(anio_max) <= ANIO_MAX_LIMITE_SUPERIOR:
        raise ValueError(
            f"anio_max={anio_max} fuera de rango [{ANIO_MAX_MINIMO}, {ANIO_MAX_LIMITE_SUPERIOR}]."
        )
    return int(anio_max)


def _t_train(anio_max: int) -> int:
    return (anio_max - ANIO_INICIO_ESTUDIO + 1) * 12


def _sin_cero_negativo(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza `-0.0` a `0.0` en columnas float64 (NaN se conserva)."""
    for col in df.columns:
        if df[col].dtype == np.float64:
            df[col] = df[col].to_numpy() + 0.0
    return df


def _aplicar_esquema(
    df: pd.DataFrame, columnas: tuple[str, ...], dtypes: Mapping[str, str], orden: list[str]
) -> pd.DataFrame:
    salida = df[list(columnas)].astype(dict(dtypes))
    salida = _sin_cero_negativo(salida)
    return salida.sort_values(orden, kind="mergesort").reset_index(drop=True)


def _periodo_homi(df_homi: pd.DataFrame) -> pd.Series:
    return df_homi["fecha_hecho"].dt.strftime("%Y-%m")


def _episodios_por_hito(df_catalogo: pd.DataFrame) -> list[tuple[int, str, int, int]]:
    """Corridas contiguas de `1` por dummy: `(orden, codigo, idx_inicio, idx_fin)`."""
    episodios: list[tuple[int, str, int, int]] = []
    for definicion in DEFINICION_HITOS_SEGURIDAD:
        serie = df_catalogo[str(definicion["columna"])].to_numpy()
        inicio = None
        for i, valor in enumerate(serie):
            if valor == 1 and inicio is None:
                inicio = i
            if valor != 1 and inicio is not None:
                episodios.append((int(definicion["orden"]), str(definicion["codigo"]), inicio, i - 1))
                inicio = None
        if inicio is not None:
            episodios.append(
                (int(definicion["orden"]), str(definicion["codigo"]), inicio, len(serie) - 1)
            )
    return episodios


def _inicios_episodios(df_catalogo: pd.DataFrame) -> list[tuple[int, int, str]]:
    """Transiciones `0 -> 1` como `(indice_inicio, orden_canonico, codigo)`."""
    return sorted((ini, orden, codigo) for orden, codigo, ini, _ in _episodios_por_hito(df_catalogo))


# ---------------------------------------------------------------------------
# Etapa 1: validacion de parametros y carga de insumos
# ---------------------------------------------------------------------------
def _validar_anio_max_y_rutas(
    anio_max: int,
    *,
    output_dir: Path,
    figures_dir: Path,
    report_path: Path,
    escribir: bool,
) -> int:
    anio = _validar_anio_max(anio_max)
    if escribir and anio != DEFAULT_ANIO_MAX:
        canonicas = {
            "output_dir": (Path(output_dir), DEFAULT_OUTPUT_DIR),
            "figures_dir": (Path(figures_dir), DEFAULT_FIGURES_DIR),
            "report_path": (Path(report_path), DEFAULT_REPORT_PATH),
        }
        coincidentes = [
            nombre
            for nombre, (ruta, canonica) in canonicas.items()
            if ruta.resolve() == canonica.resolve()
        ]
        if coincidentes:
            raise ValueError(
                f"anio_max={anio} != {DEFAULT_ANIO_MAX}: se rechaza escribir sobre rutas canonicas "
                f"({', '.join(coincidentes)}). Indique --output-dir, --figures-dir y --report-path separados."
            )
    return anio


def _tipo_normalizado(dtype: object) -> str:
    return str(dtype).replace("[python]", "").replace("[pyarrow]", "")


def _cargar_y_validar_insumos(
    homi_path: Path, panel_nacional_path: Path
) -> tuple[pd.DataFrame, pd.DataFrame]:
    for ruta in (homi_path, panel_nacional_path):
        if not Path(ruta).is_file():
            raise FileNotFoundError(f"No existe el insumo: {formatear_ruta_reporte(Path(ruta))}")

    faltantes = [c for c in COLUMNAS_HOMI_REQUERIDAS if c not in pq.read_schema(homi_path).names]
    if faltantes:
        raise ValueError(f"homi_final sin columnas requeridas: {faltantes}")
    df_homi = pd.read_parquet(homi_path, engine="pyarrow", columns=list(COLUMNAS_HOMI_REQUERIDAS))
    df_panel = pd.read_parquet(panel_nacional_path, engine="pyarrow")

    errores: list[str] = []
    if list(df_panel.columns) != list(COLUMNAS_PANEL_NACIONAL):
        raise ValueError("panel_nacional con columnas distintas a COLUMNAS_PANEL_NACIONAL.")
    for col, esperado in DTYPES_PANEL_NACIONAL.items():
        if _tipo_normalizado(df_panel[col].dtype) != esperado:
            errores.append(f"panel '{col}' dtype {df_panel[col].dtype} != {esperado}")
    if len(df_panel) != _N_MESES:
        errores.append(f"panel con {len(df_panel)} filas (esperado {_N_MESES}).")
    elif df_panel["periodo"].astype(str).tolist() != list(PERIODOS_PANEL):
        errores.append("panel['periodo'] no coincide con el orden exacto PERIODOS_PANEL.")
    if errores:
        raise ValueError("Insumos invalidos: " + "; ".join(errores))

    nulos_panel = [c for c in ("anio", "mes", "periodo", "homicidios_continental", "poblacion_continental") if df_panel[c].isna().any()]
    if nulos_panel:
        errores.append(f"panel con nulos en {nulos_panel}")
    if (df_panel["poblacion_continental"] <= 0).any():
        errores.append("panel con poblacion_continental <= 0")
    if (df_panel["homicidios_continental"] < 0).any():
        errores.append("panel con homicidios_continental < 0")
    esperado_periodo = df_panel["anio"].astype(str) + "-" + df_panel["mes"].astype(str).str.zfill(2)
    if (esperado_periodo.to_numpy() != df_panel["periodo"].astype(str).to_numpy()).any():
        errores.append("panel con anio/mes inconsistentes con periodo")

    if len(df_homi) == 0:
        errores.append("homi_final esta vacio")
    else:
        nulos = [c for c in ("fecha_hecho", "anio_hecho", "mes_hecho") if df_homi[c].isna().any()]
        if nulos:
            errores.append(f"homi_final con nulos en {nulos}")
        else:
            mes_txt = df_homi["mes_hecho"].astype("string").str.strip().str.upper()
            mes_num = mes_txt.astype(object).map(dict(MESES_ES_A_INT))
            if mes_num.isna().any():
                errores.append("homi_final con mes_hecho fuera de MESES_ES_A_INT")
            else:
                if (df_homi["fecha_hecho"].dt.year.to_numpy() != df_homi["anio_hecho"].to_numpy(dtype="int64")).any():
                    errores.append("homi_final con anio_hecho inconsistente con fecha_hecho")
                if (df_homi["fecha_hecho"].dt.month.to_numpy() != mes_num.to_numpy(dtype="int64")).any():
                    errores.append("homi_final con mes_hecho inconsistente con fecha_hecho")
                periodos = _periodo_homi(df_homi)
                if not set(periodos.unique()).issubset(PERIODOS_PANEL_SET):
                    errores.append("homi_final con fechas fuera de PERIODOS_PANEL")
                elif not errores:
                    conteo = periodos.value_counts().reindex(list(PERIODOS_PANEL), fill_value=0)
                    diff = np.abs(
                        conteo.to_numpy(dtype="int64")
                        - df_panel["homicidios_continental"].to_numpy(dtype="int64")
                    )
                    if diff.max() != 0:
                        errores.append(f"paridad mensual homi_final vs panel: diferencia maxima {int(diff.max())}")
    if errores:
        raise ValueError("Insumos invalidos: " + "; ".join(errores))
    return df_homi, df_panel


# ---------------------------------------------------------------------------
# Etapa 2: catalogo de hitos
# ---------------------------------------------------------------------------
def _rango_con_intercepto(columnas: list[np.ndarray]) -> tuple[int, bool]:
    k = len(columnas)
    if k == 0:
        return 0, False
    n = len(columnas[0])
    matriz = np.column_stack([np.ones(n), *[c.astype(np.float64) for c in columnas]])
    rango = int(np.linalg.matrix_rank(matriz))
    return rango, rango < k + 1


def construir_catalogo_hitos(anio_max: int) -> tuple[pd.DataFrame, dict[str, object]]:
    anio = _validar_anio_max(anio_max)
    t_train = _t_train(anio)
    pos = {p: i for i, p in enumerate(PERIODOS_PANEL)}
    n = _N_MESES
    dummies = {str(d["columna"]): np.zeros(n, dtype=np.int8) for d in DEFINICION_HITOS_SEGURIDAD}
    codigos: list[list[str]] = [[] for _ in range(n)]
    nombres: list[list[str]] = [[] for _ in range(n)]
    marcos: list[list[str]] = [[] for _ in range(n)]
    coberturas: list[set[str]] = [set() for _ in range(n)]
    for d in DEFINICION_HITOS_SEGURIDAD:
        for inicio, fin, marco, cobertura in d["tramos"]:  # type: ignore[misc]
            for i in range(pos[inicio], pos[fin] + 1):
                dummies[str(d["columna"])][i] = 1
                codigos[i].append(str(d["codigo"]))
                nombres[i].append(str(d["nombre"]))
                marcos[i].append(marco)
                coberturas[i].add(cobertura)

    def _cobertura(conjunto: set[str]) -> str:
        if not conjunto:
            return "NINGUNO"
        return next(iter(conjunto)) if len(conjunto) == 1 else "MIXTO"

    df = pd.DataFrame(
        {
            "periodo": list(PERIODOS_PANEL),
            **dummies,
            "hito_codigo": [" | ".join(c) if c else "NINGUNO" for c in codigos],
            "hito_nombre": [" | ".join(c) if c else "NINGUNO" for c in nombres],
            "marco_normativo": [" | ".join(c) if c else "NINGUNO" for c in marcos],
            "cobertura_territorial": [_cobertura(c) for c in coberturas],
            "notas": [NOTAS_TRANSICION_HITOS.get(p, "") for p in PERIODOS_PANEL],
        }
    )
    df = _aplicar_esquema(df, COLUMNAS_CATALOGO_HITOS, DTYPES_CATALOGO_HITOS, ["periodo"])

    filas: list[dict[str, object]] = []
    elegibles_completo: list[np.ndarray] = []
    elegibles_train: list[np.ndarray] = []
    excluidas: list[str] = []
    for d in DEFINICION_HITOS_SEGURIDAD:
        col = str(d["columna"])
        x = df[col].to_numpy(dtype=np.int8)
        x_train = x[:t_train]
        var_c = float(np.var(x.astype(np.float64), ddof=1))
        var_t = float(np.var(x_train.astype(np.float64), ddof=1))
        elegible = var_t > 0.0
        if var_c > 0.0:
            elegibles_completo.append(x)
        if elegible:
            elegibles_train.append(x_train)
        else:
            excluidas.append(col)
        filas.append(
            {
                "columna": col,
                "hito_codigo": str(d["codigo"]),
                "meses_activos_completo": int(x.sum()),
                "varianza_completo": var_c,
                "meses_activos_entrenamiento": int(x_train.sum()),
                "varianza_entrenamiento": var_t,
                "elegible_entrenamiento": bool(elegible),
            }
        )
    rango_c, col_c = _rango_con_intercepto(elegibles_completo)
    rango_t, col_t = _rango_con_intercepto(elegibles_train)
    auditoria: dict[str, object] = {
        "dummies": tuple(filas),
        "rango_completo": rango_c,
        "rango_entrenamiento": rango_t,
        "dummies_excluidas_entrenamiento": tuple(excluidas),
        "colinealidad_exacta_completo": col_c,
        "colinealidad_exacta_entrenamiento": col_t,
    }
    return df, auditoria


# ---------------------------------------------------------------------------
# Etapa 3: series multirresolucion y STL
# ---------------------------------------------------------------------------
def _metricas(df: pd.DataFrame) -> pd.DataFrame:
    h = df["homicidios_continental"].to_numpy(dtype=np.float64)
    pob = df["poblacion_continental"].to_numpy(dtype=np.float64)
    df["tasa_periodo_100k"] = 100_000.0 * h / pob
    df["log1p_homicidios"] = np.log1p(h)
    return df


def _stl(y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    ajuste = STL(
        np.asarray(y, dtype=np.float64), period=STL_PERIOD, seasonal=STL_SEASONAL, robust=STL_ROBUST
    ).fit()
    return (
        np.asarray(ajuste.trend, dtype=np.float64),
        np.asarray(ajuste.seasonal, dtype=np.float64),
        np.asarray(ajuste.resid, dtype=np.float64),
    )


def _agregar_stl(ms: pd.DataFrame) -> pd.DataFrame:
    ms = ms.copy()
    t, s, r = _stl(ms["homicidios_continental"].to_numpy(dtype=np.float64))
    ms["stl_nivel_tendencia"], ms["stl_nivel_estacional"], ms["stl_nivel_residuo"] = t, s, r
    t, s, r = _stl(ms["log1p_homicidios"].to_numpy(dtype=np.float64))
    ms["stl_log1p_tendencia"], ms["stl_log1p_estacional"], ms["stl_log1p_residuo"] = t, s, r
    return ms


def construir_series_y_stl(df_panel: pd.DataFrame, anio_max: int) -> pd.DataFrame:
    anio = _validar_anio_max(anio_max)
    t_train = _t_train(anio)
    panel = df_panel.reset_index(drop=True)
    if not pd.api.types.is_integer_dtype(panel["poblacion_continental"]):
        raise ValueError("poblacion_continental debe ser entera (int64).")
    if (panel.groupby("anio")["poblacion_continental"].nunique() > 1).any():
        raise ValueError("poblacion_continental no es constante dentro de algun anio.")

    mes = panel["mes"].to_numpy(dtype=np.int64)
    anios = panel["anio"].to_numpy(dtype=np.int64)
    ms = pd.DataFrame(
        {
            "periodo": panel["periodo"].astype(str).to_numpy(),
            "fecha_inicio": pd.to_datetime(panel["periodo"].astype(str) + "-01"),
            "anio": anios,
            "mes": pd.array(mes, dtype="Int64"),
            "trimestre": pd.array((mes - 1) // 3 + 1, dtype="Int64"),
            "homicidios_continental": panel["homicidios_continental"].to_numpy(dtype=np.int64),
            "poblacion_continental": panel["poblacion_continental"].to_numpy(dtype=np.int64),
        }
    )
    ms = _metricas(ms)
    ms["frecuencia"] = "MS"

    tmp = ms.assign(tri=ms["trimestre"].astype("int64"))
    qs = (
        tmp.groupby(["anio", "tri"], sort=True)
        .agg(
            homicidios_continental=("homicidios_continental", "sum"),
            poblacion_continental=("poblacion_continental", "first"),
        )
        .reset_index()
    )
    qs["periodo"] = qs["anio"].astype(str) + "-Q" + qs["tri"].astype(str)
    qs["fecha_inicio"] = pd.to_datetime(
        {"year": qs["anio"], "month": 3 * (qs["tri"] - 1) + 1, "day": 1}
    )
    qs["mes"] = pd.array([pd.NA] * len(qs), dtype="Int64")
    qs["trimestre"] = pd.array(qs["tri"].to_numpy(dtype=np.int64), dtype="Int64")
    qs = _metricas(qs.drop(columns="tri"))
    qs["frecuencia"] = "QS"

    ys = (
        tmp.groupby("anio", sort=True)
        .agg(
            homicidios_continental=("homicidios_continental", "sum"),
            poblacion_continental=("poblacion_continental", "first"),
        )
        .reset_index()
    )
    ys["periodo"] = ys["anio"].astype(str)
    ys["fecha_inicio"] = pd.to_datetime({"year": ys["anio"], "month": 1, "day": 1})
    ys["mes"] = pd.array([pd.NA] * len(ys), dtype="Int64")
    ys["trimestre"] = pd.array([pd.NA] * len(ys), dtype="Int64")
    ys = _metricas(ys)
    ys["frecuencia"] = "YS"

    ms_completo = _agregar_stl(ms)
    ms_train = _agregar_stl(ms.iloc[:t_train].copy())

    bloques = []
    for alcance, anio_alc, frame in (
        ("completo", ANIO_MAXIMO, ms_completo),
        ("completo", ANIO_MAXIMO, qs),
        ("completo", ANIO_MAXIMO, ys),
        ("entrenamiento", anio, ms_train),
    ):
        bloque = frame.copy()
        bloque["alcance"] = alcance
        bloque["anio_max_alcance"] = anio_alc
        for col in COLUMNAS_SERIES_TEMPORALES:
            if col not in bloque.columns:
                bloque[col] = np.nan
        bloques.append(bloque[list(COLUMNAS_SERIES_TEMPORALES)])
    df = pd.concat(bloques, ignore_index=True)
    return _aplicar_esquema(
        df, COLUMNAS_SERIES_TEMPORALES, DTYPES_SERIES_TEMPORALES, ["alcance", "frecuencia", "periodo"]
    )


# ---------------------------------------------------------------------------
# Etapa 4a: quiebres PELT
# ---------------------------------------------------------------------------
def _quiebres_modelo(y_sub: np.ndarray, modelo: str) -> tuple[dict[str, object], dict[float, list[int]]]:
    t_sub = len(y_sub)
    vacios = {m: [] for m in MULTIPLICADORES_PELT}
    if modelo == "l2":
        d = np.diff(y_sub)
        mad = float(np.median(np.abs(d - np.median(d))))
        fallback = mad == 0.0
        if not fallback:
            sigma = mad / (CONSTANTE_MAD_NORMAL * math.sqrt(2.0))
        else:
            sigma = float(np.std(d, ddof=1)) / math.sqrt(2.0) if len(d) > 1 else 0.0
        if float(np.ptp(y_sub)) == 0.0 or sigma == 0.0:
            meta = {"sigma_hat": 0.0, "fallback": fallback, "gamma": np.nan, "pen_base": 0.0}
            return meta, vacios
        pen_base = 2.0 * (sigma**2) * math.log(t_sub)
        algo = rpt.Pelt(model="l2", min_size=PELT_MIN_SIZE, jump=PELT_JUMP).fit(y_sub)
        gamma = np.nan
        meta = {"sigma_hat": sigma, "fallback": fallback, "gamma": gamma, "pen_base": pen_base}
    else:
        algo = rpt.Pelt(model="rbf", min_size=PELT_MIN_SIZE, jump=PELT_JUMP).fit(y_sub)
        if not hasattr(algo.cost, "gamma"):
            raise ValueError("ruptures: el costo rbf no expone el atributo 'gamma'.")
        gamma = algo.cost.gamma
        if not isinstance(gamma, (float, np.floating)) or not math.isfinite(float(gamma)):
            raise ValueError(f"ruptures: gamma rbf invalido ({gamma!r}).")
        pen_base = math.log(t_sub)
        meta = {"sigma_hat": np.nan, "fallback": False, "gamma": float(gamma), "pen_base": pen_base}
    resultado: dict[float, list[int]] = {}
    for mult in MULTIPLICADORES_PELT:
        bkps = algo.predict(pen=mult * pen_base)
        resultado[mult] = [int(b) for b in bkps if int(b) != t_sub]
    return meta, resultado


def detectar_quiebres_pelt(
    df_series: pd.DataFrame, df_catalogo_hitos: pd.DataFrame, anio_max: int
) -> pd.DataFrame:
    _validar_anio_max(anio_max)
    dummies = df_catalogo_hitos[list(COLUMNAS_HITOS_DUMMIES)].to_numpy(dtype=np.int8)
    inicios = _inicios_episodios(df_catalogo_hitos)
    filas: list[dict[str, object]] = []
    for alcance in _ALCANCES:
        ms = df_series[(df_series["alcance"] == alcance) & (df_series["frecuencia"] == "MS")]
        ms = ms.sort_values("periodo", kind="mergesort")
        periodos = ms["periodo"].astype(str).tolist()
        t_sub = len(periodos)
        anio_alc = int(ms["anio_max_alcance"].iloc[0])
        inicios_alc = [i for i in inicios if i[0] < t_sub]
        for serie, columna in _SERIES_PELT:
            y_sub = np.asarray(ms[columna].to_numpy(), dtype=np.float64).copy()
            for modelo in _MODELOS_PELT:
                meta, por_mult = _quiebres_modelo(y_sub, modelo)
                for mult in MULTIPLICADORES_PELT:
                    ks = por_mult[mult]
                    base = {
                        "alcance": alcance,
                        "anio_max_alcance": anio_alc,
                        "serie": serie,
                        "modelo": modelo,
                        "multiplicador_pen": mult,
                        "sigma_hat": meta["sigma_hat"],
                        "sigma_hat_fallback_std": bool(meta["fallback"]),
                        "gamma_rbf": meta["gamma"],
                        "pen_base": meta["pen_base"],
                        "pen_efectiva": mult * float(meta["pen_base"]),  # type: ignore[arg-type]
                        "n_quiebres_config": len(ks),
                    }
                    if not ks:
                        filas.append(
                            {
                                **base,
                                "orden_quiebre": 0,
                                "indice_quiebre": pd.NA,
                                "periodo_quiebre": "SIN_QUIEBRE",
                                "en_hito_activo": False,
                                "hito_inicio_mas_cercano": "NINGUNO",
                                "distancia_meses": pd.NA,
                            }
                        )
                        continue
                    for orden, k in enumerate(ks, start=1):
                        candidatos = [
                            (abs(k - ini), ord_h, ini, codigo)
                            for ini, ord_h, codigo in inicios_alc
                            if abs(k - ini) <= VENTANA_CRUCE_HITOS_MESES
                        ]
                        if candidatos:
                            _, _, ini, codigo = min(candidatos)
                            distancia: object = int(k - ini)
                        else:
                            codigo, distancia = "NINGUNO", pd.NA
                        filas.append(
                            {
                                **base,
                                "orden_quiebre": orden,
                                "indice_quiebre": k,
                                "periodo_quiebre": periodos[k],
                                "en_hito_activo": bool(dummies[k].any()),
                                "hito_inicio_mas_cercano": codigo,
                                "distancia_meses": distancia,
                            }
                        )
    df = pd.DataFrame(filas)
    return _aplicar_esquema(
        df,
        COLUMNAS_QUIEBRES_PELT,
        DTYPES_QUIEBRES_PELT,
        ["alcance", "serie", "modelo", "multiplicador_pen", "orden_quiebre"],
    )


# ---------------------------------------------------------------------------
# Etapa 4b: composicion temporal
# ---------------------------------------------------------------------------
def construir_composicion_temporal(df_homi: pd.DataFrame) -> pd.DataFrame:
    periodo_ms = _periodo_homi(df_homi).to_numpy(dtype=object)
    periodo_ys = df_homi["fecha_hecho"].dt.strftime("%Y").to_numpy(dtype=object)
    anios_ys = [str(a) for a in range(ANIO_INICIO_ESTUDIO, ANIO_MAXIMO + 1)]
    bloques: list[pd.DataFrame] = []
    for variable in VARIABLES_COMPOSICION:
        cat = df_homi[variable].astype("string").str.strip()
        cat = cat.mask(cat == "", pd.NA).fillna("SIN_DATO").astype(object)
        categorias = sorted(set(cat.unique()))
        for frecuencia, periodos_ref, periodos in (
            ("MS", list(PERIODOS_PANEL), periodo_ms),
            ("YS", anios_ys, periodo_ys),
        ):
            conteo = (
                pd.DataFrame({"periodo": periodos, "categoria": cat.to_numpy(dtype=object)})
                .groupby(["periodo", "categoria"])
                .size()
            )
            rejilla = pd.MultiIndex.from_product([periodos_ref, categorias], names=["periodo", "categoria"])
            conteo = conteo.reindex(rejilla, fill_value=0).astype("int64").rename("homicidios").reset_index()
            conteo["frecuencia"] = frecuencia
            conteo["variable"] = variable
            bloques.append(conteo)
    df = pd.concat(bloques, ignore_index=True)
    df["anio"] = df["periodo"].str.slice(0, 4).astype("int64")
    df["mes"] = pd.array(
        [int(p[5:7]) if len(p) == 7 else pd.NA for p in df["periodo"]], dtype="Int64"
    )
    df["total_periodo"] = df.groupby(["frecuencia", "periodo", "variable"])["homicidios"].transform("sum")
    total = df["total_periodo"].to_numpy(dtype=np.float64)
    h = df["homicidios"].to_numpy(dtype=np.float64)
    porcentaje = np.zeros(len(df), dtype=np.float64)
    mascara = total > 0
    porcentaje[mascara] = 100.0 * h[mascara] / total[mascara]
    df["porcentaje"] = porcentaje
    return _aplicar_esquema(
        df,
        COLUMNAS_COMPOSICION_TEMPORAL,
        DTYPES_COMPOSICION_TEMPORAL,
        ["frecuencia", "periodo", "variable", "categoria"],
    )


# ---------------------------------------------------------------------------
# Etapa 4c: perfil semanal/circadiano
# ---------------------------------------------------------------------------
def construir_perfil_dia_hora(df_homi: pd.DataFrame) -> tuple[pd.DataFrame, AuditoriaHoraria]:
    n_total = len(df_homi)
    dia = df_homi["dia_semana"].astype("string").str.strip()
    dia_valido = dia.isin(list(DIAS_SEMANA_ORDEN)).to_numpy(dtype=bool, na_value=False)
    h = pd.to_numeric(df_homi["hora_aproximada"], errors="coerce").to_numpy(
        dtype="float64", na_value=np.nan
    )
    hora_valida = np.isfinite(h) & (h >= 0.0) & (h < 24.0)
    hora_int = np.floor(np.where(hora_valida, h, 0.0)).astype(np.int64)
    incluidos = dia_valido & hora_valida
    codigos = pd.Categorical(dia, categories=list(DIAS_SEMANA_ORDEN)).codes.astype(np.int64)
    matriz = np.zeros((7, 24), dtype=np.int64)
    np.add.at(matriz, (codigos[incluidos], hora_int[incluidos]), 1)
    df_matriz = pd.DataFrame(matriz, index=list(DIAS_SEMANA_ORDEN), columns=list(range(24)))

    aux = pd.to_numeric(df_homi["AUX_HORA_SISTEMA"], errors="coerce").astype("Float64")
    aux = aux.to_numpy(dtype="float64", na_value=np.nan)
    aux_v = aux[hora_valida]
    hora_v = hora_int[hora_valida]
    nulo = np.isnan(aux_v)
    en_rango = ~nulo & (aux_v >= 0.0) & (aux_v < 24.0)
    fuera = ~nulo & ~en_rango
    d_abs = np.abs(aux_v[en_rango] - hora_v[en_rango])
    d_circ = np.minimum(d_abs, 24.0 - d_abs)
    auditoria = AuditoriaHoraria(
        n_total_homi=int(n_total),
        n_incluidos_heatmap=int(incluidos.sum()),
        n_excluidos_heatmap=int((~dia_valido | ~hora_valida).sum()),
        n_hora_valida=int(hora_valida.sum()),
        n_aux_nulo=int(nulo.sum()),
        n_aux_en_rango=int(en_rango.sum()),
        n_aux_fuera_rango=int(fuera.sum()),
        n_discrepancias_exactas=int((d_abs != 0).sum()),
        n_discrepancias_circulares_gt_1h=int((d_circ > 1).sum()),
    )
    return df_matriz, auditoria


# ---------------------------------------------------------------------------
# Etapa 5: compuerta de validacion en RAM
# ---------------------------------------------------------------------------
def validar_resultados_en_memoria(
    df_homi: pd.DataFrame,
    df_panel: pd.DataFrame,
    df_catalogo_hitos: pd.DataFrame,
    df_series_temporales: pd.DataFrame,
    df_quiebres_pelt: pd.DataFrame,
    df_composicion_temporal: pd.DataFrame,
    matriz_dia_hora: pd.DataFrame,
    auditoria_hitos: dict[str, object],
    auditoria_horaria: AuditoriaHoraria,
    *,
    anio_max: int,
) -> ResumenValidacionTemporal:
    errores: list[str] = []
    t_train = _t_train(anio_max)
    total_homi = len(df_homi)
    tol = TOLERANCIA_ADITIVA_TASAS

    # (1) paridad mensual y conservacion
    conteo = _periodo_homi(df_homi).value_counts().reindex(list(PERIODOS_PANEL), fill_value=0)
    diff = np.abs(
        conteo.to_numpy(dtype="int64") - df_panel["homicidios_continental"].to_numpy(dtype="int64")
    )
    max_diff = int(diff.max()) if len(diff) else 0
    if max_diff != 0:
        errores.append(f"[1] paridad mensual homi/panel con diferencia maxima {max_diff}")
    if total_homi != int(df_panel["homicidios_continental"].sum()):
        errores.append("[1] total de homi_final distinto de la suma del panel")

    # (2) catalogo
    cat = df_catalogo_hitos
    if list(cat.columns) != list(COLUMNAS_CATALOGO_HITOS):
        errores.append("[2] catalogo con columnas distintas al esquema")
    if len(cat) != _N_MESES or cat["periodo"].tolist() != list(PERIODOS_PANEL):
        errores.append("[2] catalogo sin 180 periodos unicos en orden PERIODOS_PANEL")
    for col in COLUMNAS_HITOS_DUMMIES:
        if not set(cat[col].unique()).issubset({0, 1}):
            errores.append(f"[2] {col} no es binaria")
        if int(cat[col].sum()) < 2:
            errores.append(f"[2] {col} con menos de 2 meses activos en completo")
    fila_abril = cat.loc[cat["periodo"] == "2024-04", "hito_estado_excepcion_seguridad"]
    if len(fila_abril) != 1 or int(fila_abril.iloc[0]) != 0:
        errores.append("[2] hito_estado_excepcion_seguridad debe ser 0 en 2024-04")
    if not set(cat["cobertura_territorial"].unique()).issubset(COBERTURAS_TERRITORIALES_VALIDAS):
        errores.append("[2] cobertura_territorial fuera del vocabulario cerrado")

    # (3) series
    ser = df_series_temporales
    if len(ser) != 255 + t_train:
        errores.append(f"[3] series con {len(ser)} filas (esperado {255 + t_train})")
    if ser.duplicated(["alcance", "frecuencia", "periodo"]).any():
        errores.append("[3] series con llave primaria duplicada")
    comp = ser[ser["alcance"] == "completo"]
    for freq, n_esp in (("MS", _N_MESES), ("QS", 60), ("YS", 15)):
        bloque = comp[comp["frecuencia"] == freq]
        if len(bloque) != n_esp:
            errores.append(f"[3] completo/{freq} con {len(bloque)} filas (esperado {n_esp})")
        if int(bloque["homicidios_continental"].sum()) != total_homi:
            errores.append(f"[3] completo/{freq} no conserva total_homicidios")
    if not pd.api.types.is_integer_dtype(ser["poblacion_continental"]):
        errores.append("[3] poblacion_continental no es entera")
    ms_c = comp[comp["frecuencia"] == "MS"]
    if (ms_c.groupby("anio")["poblacion_continental"].nunique() != 1).any():
        errores.append("[3] poblacion_continental no constante intra-anual")
    ms_tr = ser[(ser["alcance"] == "entrenamiento") & (ser["frecuencia"] == "MS")]
    if len(ms_tr) != t_train or (ser["alcance"] == "entrenamiento").sum() != t_train:
        errores.append(f"[3] entrenamiento con {len(ms_tr)} filas MS (esperado {t_train})")
    if len(ms_tr) and int(ms_tr["anio"].max()) > anio_max:
        errores.append("[3] entrenamiento contiene anios > anio_max")
    err_qs = err_ys = 0.0
    qs = comp[comp["frecuencia"] == "QS"]
    ys = comp[comp["frecuencia"] == "YS"]
    if len(qs) == 60 and len(ys) == 15 and len(ms_c) == _N_MESES:
        suma_q = ms_c.groupby(["anio", "trimestre"])["tasa_periodo_100k"].sum()
        qs_idx = qs.set_index(["anio", "trimestre"])["tasa_periodo_100k"]
        err_qs = float(np.abs(qs_idx.reindex(suma_q.index).to_numpy(dtype=float) - suma_q.to_numpy()).max())
        suma_y = ms_c.groupby("anio")["tasa_periodo_100k"].sum()
        ys_idx = ys.set_index("anio")["tasa_periodo_100k"]
        err_ys = float(np.abs(ys_idx.reindex(suma_y.index).to_numpy(dtype=float) - suma_y.to_numpy()).max())
    if not err_qs <= tol:
        errores.append(f"[3] cierre aditivo QS {err_qs}")
    if not err_ys <= tol:
        errores.append(f"[3] cierre aditivo YS {err_ys}")
    err_nivel = err_log = 0.0
    stl_cols = [c for c in COLUMNAS_SERIES_TEMPORALES if c.startswith("stl_")]
    for alcance in _ALCANCES:
        ms = ser[(ser["alcance"] == alcance) & (ser["frecuencia"] == "MS")]
        if len(ms) == 0:
            continue
        if not np.isfinite(ms[stl_cols].to_numpy(dtype=float)).all():
            errores.append(f"[3] {alcance}/MS con STL no finito")
            continue
        r_n = ms["stl_nivel_tendencia"] + ms["stl_nivel_estacional"] + ms["stl_nivel_residuo"]
        r_l = ms["stl_log1p_tendencia"] + ms["stl_log1p_estacional"] + ms["stl_log1p_residuo"]
        err_nivel = max(err_nivel, float(np.abs(r_n - ms["homicidios_continental"]).max()))
        err_log = max(err_log, float(np.abs(r_l - ms["log1p_homicidios"]).max()))
    if not (err_nivel <= tol and err_log <= tol):
        errores.append(f"[3] reconstruccion STL fuera de tolerancia ({err_nivel}, {err_log})")
    no_ms = ser[ser["frecuencia"] != "MS"]
    if len(no_ms) and not no_ms[stl_cols].isna().all().all():
        errores.append("[3] QS/YS con valores STL (deben ser NaN)")

    # (4) quiebres
    q = df_quiebres_pelt
    claves_cfg = ["alcance", "serie", "modelo", "multiplicador_pen"]
    esperadas = len(_ALCANCES) * len(_SERIES_PELT) * len(_MODELOS_PELT) * len(MULTIPLICADORES_PELT)
    n_cfg = int(len(q.drop_duplicates(claves_cfg)))
    if n_cfg != esperadas:
        errores.append(f"[4] quiebres con {n_cfg} configuraciones (esperado {esperadas})")
    if q.duplicated(claves_cfg + ["orden_quiebre"]).any():
        errores.append("[4] quiebres con llave primaria duplicada")
    for alcance in _ALCANCES:
        t_sub = _N_MESES if alcance == "completo" else t_train
        qa = q[(q["alcance"] == alcance) & (q["orden_quiebre"] > 0)]
        ks = qa["indice_quiebre"].astype("int64")
        if len(ks) and ((ks < PELT_MIN_SIZE) | (ks > t_sub - PELT_MIN_SIZE)).any():
            errores.append(f"[4] {alcance}: indice_quiebre fuera de [6, T_sub-6]")
        dist = qa["distancia_meses"]
        con = qa[dist.notna()]
        if len(con):
            if (con["distancia_meses"].astype("int64").abs() > VENTANA_CRUCE_HITOS_MESES).any():
                errores.append(f"[4] {alcance}: abs(distancia_meses) > 3")
            inicio = con["indice_quiebre"].astype("int64") - con["distancia_meses"].astype("int64")
            if (inicio >= t_sub).any():
                errores.append(f"[4] {alcance}: indice_inicio_hito >= T_sub")
    rbf = q[q["modelo"] == "rbf"]
    if len(rbf) and not np.isfinite(rbf["gamma_rbf"].to_numpy(dtype=float)).all():
        errores.append("[4] gamma_rbf no finito en rbf")
    por_cfg = q.groupby(claves_cfg)
    n_eventos = por_cfg["orden_quiebre"].apply(lambda s: int((s > 0).sum()))
    n_decl = por_cfg["n_quiebres_config"].first()
    if (n_eventos.to_numpy() != n_decl.to_numpy()).any():
        errores.append("[4] n_quiebres_config inconsistente con las filas de eventos")
    cfg_l2 = q[q["modelo"] == "l2"].drop_duplicates(claves_cfg)
    n_fallback = int(cfg_l2["sigma_hat_fallback_std"].sum())
    n_cero = int((n_decl == 0).sum())

    # (5) composicion
    c = df_composicion_temporal
    for variable in VARIABLES_COMPOSICION:
        for freq, n_per in (("MS", _N_MESES), ("YS", ANIO_MAXIMO - ANIO_INICIO_ESTUDIO + 1)):
            b = c[(c["variable"] == variable) & (c["frecuencia"] == freq)]
            n_cat = b["categoria"].nunique()
            if len(b) != n_per * n_cat or b.duplicated(["periodo", "categoria"]).any():
                errores.append(f"[5] composicion {variable}/{freq} sin rejilla cartesiana completa")
            if int(b["homicidios"].sum()) != total_homi:
                errores.append(f"[5] composicion {variable}/{freq} no conserva total_homicidios")
            if (b["homicidios"] < 0).any():
                errores.append(f"[5] composicion {variable}/{freq} con conteos negativos")
            suma_pct = b.groupby("periodo")["porcentaje"].sum()
            tot = b.groupby("periodo")["total_periodo"].first()
            suma_h = b.groupby("periodo")["homicidios"].sum()
            if (suma_h != tot).any():
                errores.append(f"[5] composicion {variable}/{freq} con total_periodo inconsistente")
            esperado = np.where(tot.to_numpy() > 0, 100.0, 0.0)
            if (np.abs(suma_pct.to_numpy() - esperado) > tol).any():
                errores.append(f"[5] composicion {variable}/{freq} con porcentajes que no suman 100")

    # (6) auditoria horaria
    a = auditoria_horaria
    if a.n_total_homi != total_homi:
        errores.append("[6] n_total_homi distinto de len(df_homi)")
    if a.n_incluidos_heatmap + a.n_excluidos_heatmap != a.n_total_homi:
        errores.append("[6] incluidos + excluidos != total")
    if a.n_aux_en_rango + a.n_aux_fuera_rango + a.n_aux_nulo != a.n_hora_valida:
        errores.append("[6] particion de AUX_HORA_SISTEMA no cierra con n_hora_valida")
    if int(matriz_dia_hora.to_numpy().sum()) != a.n_incluidos_heatmap:
        errores.append("[6] la matriz 7x24 no suma n_incluidos_heatmap")
    if matriz_dia_hora.shape != (7, 24):
        errores.append("[6] matriz_dia_hora no es 7x24")

    if errores:
        raise ValueError("Compuerta de validacion en memoria fallida:\n- " + "\n- ".join(errores))

    return ResumenValidacionTemporal(
        anio_max=int(anio_max),
        total_homicidios=int(total_homi),
        max_abs_diff_mensual_homi_panel=max_diff,
        max_error_aditivo_tasas_qs=err_qs,
        max_error_aditivo_tasas_ys=err_ys,
        max_error_stl_nivel=err_nivel,
        max_error_stl_log1p=err_log,
        n_configs_pelt=n_cfg,
        n_configs_pelt_fallback_std=n_fallback,
        n_configs_pelt_cero_quiebres=n_cero,
        meses_alerta_ssc_2010=int(df_panel["alerta_quiebre_ssc_2010"].sum()),
        auditoria_dummies_hitos=tuple(auditoria_hitos["dummies"]),  # type: ignore[arg-type]
        rango_matriz_hitos_completo=int(auditoria_hitos["rango_completo"]),  # type: ignore[arg-type]
        rango_matriz_hitos_entrenamiento=int(auditoria_hitos["rango_entrenamiento"]),  # type: ignore[arg-type]
        dummies_excluidas_entrenamiento=tuple(auditoria_hitos["dummies_excluidas_entrenamiento"]),  # type: ignore[arg-type]
        colinealidad_exacta_completo=bool(auditoria_hitos["colinealidad_exacta_completo"]),
        colinealidad_exacta_entrenamiento=bool(auditoria_hitos["colinealidad_exacta_entrenamiento"]),
        auditoria_horaria=auditoria_horaria,
    )


# ---------------------------------------------------------------------------
# Etapa 6: reporte Markdown
# ---------------------------------------------------------------------------
def _tabla(encabezados: list[str], filas: list[list[object]]) -> list[str]:
    lineas = [
        "| " + " | ".join(encabezados) + " |",
        "| " + " | ".join(["---"] * len(encabezados)) + " |",
    ]
    for fila in filas:
        lineas.append("| " + " | ".join(escapar_celda_markdown(v) for v in fila) + " |")
    return lineas


def _etiqueta_config(serie: str, modelo: str) -> str:
    return f"{'log1p' if serie.startswith('log1p') else 'tasa'}/{modelo}"


def _indices_principales(df_quiebres: pd.DataFrame, alcance: str) -> dict[str, list[int]]:
    sel = df_quiebres[
        (df_quiebres["alcance"] == alcance) & (df_quiebres["multiplicador_pen"] == _PRINCIPAL)
    ]
    resultado: dict[str, list[int]] = {}
    for (serie, modelo), g in sel.groupby(["serie", "modelo"], sort=True):
        ks = g.loc[g["orden_quiebre"] > 0, "indice_quiebre"].astype("int64").tolist()
        resultado[_etiqueta_config(str(serie), str(modelo))] = sorted(ks)
    return resultado


def _renderizar_seccion_temporal(
    df_catalogo_hitos: pd.DataFrame,
    df_series_temporales: pd.DataFrame,
    df_quiebres_pelt: pd.DataFrame,
    df_composicion_temporal: pd.DataFrame,
    matriz_dia_hora: pd.DataFrame,
    validacion: ResumenValidacionTemporal,
    *,
    nivel_base: int = 2,
) -> str:
    if isinstance(nivel_base, bool) or not isinstance(nivel_base, int) or not 1 <= nivel_base <= 4:
        raise ValueError(f"nivel_base debe ser un entero entre 1 y 4 (recibido: {nivel_base!r}).")
    h = "#" * nivel_base
    anio_max = validacion.anio_max
    t_train = _t_train(anio_max)
    periodos = df_catalogo_hitos["periodo"].astype(str).tolist()
    L: list[str] = []

    # 1. Multirresolucion y STL
    L += [f"{h} 1. Multirresolución y descomposición STL", ""]
    L += [
        f"- Alcances: `completo` (2010-2024, `MS`/`QS`/`YS`) y `entrenamiento` (`anio <= {anio_max}`, solo `MS`, {t_train} meses).",
        f"- `STL(period={STL_PERIOD}, seasonal={STL_SEASONAL}, robust={STL_ROBUST})` aplicada en niveles y en `log1p(y)`; el alcance `entrenamiento` se descompone sobre una copia recortada (sin fuga de `{anio_max + 1}` en adelante).",
        f"- Total de homicidios conservado en `MS`/`QS`/`YS`: **{validacion.total_homicidios}**; diferencia mensual máxima contra Fase 6A: **{validacion.max_abs_diff_mensual_homi_panel}**.",
        f"- Error máximo de reconstrucción STL: niveles `{validacion.max_error_stl_nivel:.3e}`, `log1p` `{validacion.max_error_stl_log1p:.3e}`; cierre aditivo de tasas: `QS` `{validacion.max_error_aditivo_tasas_qs:.3e}`, `YS` `{validacion.max_error_aditivo_tasas_ys:.3e}`.",
        "",
    ]
    ys = df_series_temporales[
        (df_series_temporales["alcance"] == "completo") & (df_series_temporales["frecuencia"] == "YS")
    ].sort_values("periodo", kind="mergesort")
    L += _tabla(
        ["Año", "Homicidios", "Población continental", "Tasa anual por 100k"],
        [
            [r.periodo, int(r.homicidios_continental), int(r.poblacion_continental), f"{r.tasa_periodo_100k:.4f}"]
            for r in ys.itertuples()
        ],
    )
    L.append("")

    # 2. Quiebres PELT
    L += [f"{h} 2. Quiebres PELT y consenso entre alcances", ""]
    L += [
        f"- `PELT(jump={PELT_JUMP}, min_size={PELT_MIN_SIZE})`: {validacion.n_configs_pelt} configuraciones `{{completo, entrenamiento}} x {{log1p, tasa}} x {{l2, rbf}} x {{0.5, 1.0, 2.0}}`.",
        f"- Configuraciones `l2` con respaldo `std` (MAD = 0): {validacion.n_configs_pelt_fallback_std}; configuraciones con 0 quiebres (fila centinela `SIN_QUIEBRE`): {validacion.n_configs_pelt_cero_quiebres}.",
        "- Contrato para consumidores: filtrar `orden_quiebre > 0` al contar o graficar quiebres.",
        "",
    ]
    filas_cfg: list[list[object]] = []
    for g, sub in df_quiebres_pelt.groupby(
        ["alcance", "serie", "modelo", "multiplicador_pen"], sort=True
    ):
        ev = sub[sub["orden_quiebre"] > 0]
        detalle = []
        for r in ev.itertuples():
            nota = (
                f" [{r.hito_inicio_mas_cercano} {int(r.distancia_meses):+d}]"
                if r.hito_inicio_mas_cercano != "NINGUNO"
                else ""
            )
            detalle.append(f"{r.periodo_quiebre}{nota}")
        primero = sub.iloc[0]
        filas_cfg.append(
            [
                g[0],
                _etiqueta_config(str(g[1]), str(g[2])),
                f"{g[3]:.1f}",
                len(ev),
                "NaN" if pd.isna(primero["sigma_hat"]) else f"{primero['sigma_hat']:.4f}",
                "NaN" if pd.isna(primero["gamma_rbf"]) else f"{primero['gamma_rbf']:.6f}",
                f"{primero['pen_efectiva']:.4f}",
                ", ".join(detalle) if detalle else "SIN_QUIEBRE",
            ]
        )
    L += _tabla(
        ["Alcance", "Serie/modelo", "Mult.", "N quiebres", "sigma_hat", "gamma_rbf", "pen_efectiva", "Quiebres [hito más cercano, distancia]"],
        filas_cfg,
    )
    L.append("")
    L += [f"{'#' * (nivel_base + 1)} Consenso (±{VENTANA_CONSENSO_PELT_MESES} mes) y concordancia entre alcances (multiplicador 1.0x)", ""]
    idx_por_alcance = {a: _indices_principales(df_quiebres_pelt, a) for a in _ALCANCES}
    for alcance in _ALCANCES:
        t_sub = _N_MESES if alcance == "completo" else t_train
        consenso = calcular_consenso_quiebres(idx_por_alcance[alcance], VENTANA_CONSENSO_PELT_MESES)
        L += [f"**{alcance}** (T={t_sub}):", ""]
        if consenso:
            L += _tabla(
                ["Periodo ancla", "Configuraciones coincidentes"],
                [[periodos[k], f"{len(cfgs)}: " + ", ".join(cfgs)] for k, cfgs in consenso],
            )
        else:
            L.append("- Sin quiebres de consenso entre configuraciones principales.")
        L.append("")
    filas_conc: list[list[object]] = []
    for etiqueta, ks_c in idx_por_alcance["completo"].items():
        ks_t = idx_por_alcance["entrenamiento"].get(etiqueta, [])
        previos = [k for k in ks_c if k < t_train]
        conc = [k for k in previos if any(abs(k - j) <= VENTANA_CONSENSO_PELT_MESES for j in ks_t)]
        filas_conc.append(
            [
                etiqueta,
                ", ".join(periodos[k] for k in ks_c) or "-",
                ", ".join(periodos[k] for k in ks_t) or "-",
                f"{len(conc)}/{len(previos)}",
            ]
        )
    L += _tabla(["Config. 1.0x", "Quiebres completo", "Quiebres entrenamiento", "Concordantes (completo < T_train)"], filas_conc)
    L.append("")
    ult_c = f"{periodos[-5]}..{periodos[-1]}"
    ult_t = f"{periodos[t_train - 5]}..{periodos[t_train - 1]}"
    L += [
        "**Límites metodológicos**:",
        "",
        "- *Efecto escalera*: `PELT` con modelos constantes por tramos (`l2`/`rbf`) aproxima la rampa 2021-2023 con saltos escalonados; los quiebres múltiples sucesivos son esperables y no equivalen a múltiples shocks.",
        f"- *Puntos ciegos* por `min_size={PELT_MIN_SIZE}`: inicial `{periodos[0]}..{periodos[PELT_MIN_SIZE - 1]}` y terminal (últimos 5 meses): `{ult_c}` en `completo` y `{ult_t}` en `entrenamiento`.",
        "- `alerta_quiebre_ssc_2010` no es un quiebre en homicidios (ver sección 4).",
        "",
    ]

    # 3. Hitos
    L += [f"{h} 3. Catálogo de hitos y auditoría de colinealidad", ""]
    L += _tabla(
        ["Dummy", "Meses activos (completo)", "Varianza (completo)", f"Meses activos (anio <= {anio_max})", "Varianza (entrenamiento)", "Elegible"],
        [
            [
                d["columna"],
                d["meses_activos_completo"],
                f"{d['varianza_completo']:.6f}",
                d["meses_activos_entrenamiento"],
                f"{d['varianza_entrenamiento']:.6f}",
                "sí" if d["elegible_entrenamiento"] else "no (varianza cero)",
            ]
            for d in validacion.auditoria_dummies_hitos
        ],
    )
    L += [
        "",
        f"- Rango de `[1, X_elegibles]`: completo = {validacion.rango_matriz_hitos_completo} (colinealidad exacta: {'sí' if validacion.colinealidad_exacta_completo else 'no'}); entrenamiento = {validacion.rango_matriz_hitos_entrenamiento} (colinealidad exacta: {'sí' if validacion.colinealidad_exacta_entrenamiento else 'no'}).",
        f"- Dummies excluidas en entrenamiento: {', '.join(f'`{c}`' for c in validacion.dummies_excluidas_entrenamiento) or 'ninguna'}.",
        "- `6B.3` y Fase 7 deben recalcular `var(ddof=1) == 0.0` sobre su ventana y excluir las dummies constantes.",
        "",
    ]
    L += _tabla(
        ["Hito", "Inicio", "Fin", "Meses"],
        [
            [codigo, periodos[ini], periodos[fin], fin - ini + 1]
            for _, codigo, ini, fin in sorted(_episodios_por_hito(df_catalogo_hitos), key=lambda e: (e[2], e[0]))
        ],
    )
    L += ["", "Notas de transición del catálogo:", ""]
    for _, fila in df_catalogo_hitos[df_catalogo_hitos["notas"] != ""].iterrows():
        L.append(f"- `{fila['periodo']}`: {escapar_celda_markdown(fila['notas'])}")
    L.append("")
    L += ["Quiebres `PELT` 1.0x sobre mes con hito activo:", ""]
    sel = df_quiebres_pelt[
        (df_quiebres_pelt["multiplicador_pen"] == _PRINCIPAL) & (df_quiebres_pelt["orden_quiebre"] > 0)
    ]
    L += _tabla(
        ["Alcance", "Quiebres 1.0x", "En hito activo", "Con inicio de hito a ±3 meses"],
        [
            [
                a,
                int((sel["alcance"] == a).sum()),
                int(sel.loc[sel["alcance"] == a, "en_hito_activo"].sum()),
                int((sel.loc[sel["alcance"] == a, "hito_inicio_mas_cercano"] != "NINGUNO").sum()),
            ]
            for a in _ALCANCES
        ],
    )
    L.append("")

    # 4. Advertencia exogena
    L += [
        f"{h} 4. Advertencia exógena REESS/IESS 2010",
        "",
        f"- `alerta_quiebre_ssc_2010` marca {validacion.meses_alerta_ssc_2010} meses del panel de Fase 6A y corresponde a un corte administrativo del Seguro Social Campesino (SSC) dentro del REESS/IESS en 2010, no a un quiebre en homicidios policiales.",
        "- Debe tratarse como advertencia de covariable exógena en `6B.3`/Fase 7 y mantenerse separada de los quiebres `PELT`.",
        "",
    ]

    # 5. Composicion
    L += [f"{h} 5. Composición delictiva", ""]
    L.append("Totales acumulados 2010-2024 (`YS`); la figura 5 agrupa en `OTRAS_CATEGORIAS` tras el Top-5 por variable.")
    L.append("")
    ys_comp = df_composicion_temporal[df_composicion_temporal["frecuencia"] == "YS"]
    for variable in VARIABLES_COMPOSICION:
        tot = ys_comp[ys_comp["variable"] == variable].groupby("categoria")["homicidios"].sum()
        tot = tot.reset_index().sort_values(["homicidios", "categoria"], ascending=[False, True], kind="mergesort")
        total = int(tot["homicidios"].sum())
        L.append(f"**{variable}** ({len(tot)} categorías):")
        L.append("")
        L += _tabla(
            ["Categoría", "Homicidios", "Porcentaje"],
            [
                [r.categoria, int(r.homicidios), f"{100.0 * r.homicidios / total:.2f}" if total else "0.00"]
                for r in tot.itertuples()
            ],
        )
        L.append("")

    # 6. Perfil horario
    a = validacion.auditoria_horaria
    L += [f"{h} 6. Perfil semanal/circadiano 7×24 y diagnóstico AUX_HORA_SISTEMA", ""]
    L += _tabla(
        ["Indicador", "Valor"],
        [
            ["n_total_homi", a.n_total_homi],
            ["n_incluidos_heatmap", a.n_incluidos_heatmap],
            ["n_excluidos_heatmap", a.n_excluidos_heatmap],
            ["n_hora_valida", a.n_hora_valida],
            ["n_aux_nulo", a.n_aux_nulo],
            ["n_aux_en_rango", a.n_aux_en_rango],
            ["n_aux_fuera_rango", a.n_aux_fuera_rango],
            ["n_discrepancias_exactas", a.n_discrepancias_exactas],
            ["n_discrepancias_circulares_gt_1h", a.n_discrepancias_circulares_gt_1h],
        ],
    )
    L += [
        "",
        "- `hora_aproximada` inválida se excluye sin imputar desde `AUX_HORA_SISTEMA`, que se usa solo como diagnóstico (`0-23`).",
        "",
    ]
    totales_dia = matriz_dia_hora.sum(axis=1)
    L += _tabla(["Día", "Homicidios incluidos"], [[d, int(v)] for d, v in totales_dia.items()])
    L.append("")
    celdas = sorted(
        ((int(matriz_dia_hora.iloc[i, j]), d, int(j)) for i, d in enumerate(matriz_dia_hora.index) for j in range(24)),
        key=lambda t: (-t[0], DIAS_SEMANA_ORDEN.index(t[1]), t[2]),
    )[:5]
    L += ["Celdas más frecuentes (día, hora):", ""]
    L += _tabla(["Día", "Hora", "Homicidios"], [[d, f"{hh:02d}", n] for n, d, hh in celdas])
    L.append("")
    return "\n".join(L)


def renderizar_seccion_temporal(resultado: ResultadoAnalisisTemporal, *, nivel_base: int = 2) -> str:
    """Fachada publica para `6B.4`: devuelve la seccion analitica sin H1/H2 propios."""
    return _renderizar_seccion_temporal(
        resultado.df_catalogo_hitos,
        resultado.df_series_temporales,
        resultado.df_quiebres_pelt,
        resultado.df_composicion_temporal,
        resultado.matriz_dia_hora,
        resultado.validacion,
        nivel_base=nivel_base,
    )


def renderizar_reporte_analisis_temporal(
    df_catalogo_hitos: pd.DataFrame,
    df_series_temporales: pd.DataFrame,
    df_quiebres_pelt: pd.DataFrame,
    df_composicion_temporal: pd.DataFrame,
    matriz_dia_hora: pd.DataFrame,
    validacion: ResumenValidacionTemporal,
    *,
    homi_path: Path,
    panel_nacional_path: Path,
    output_dir: Path,
    figures_dir: Path,
    report_path: Path,
) -> str:
    seccion = _renderizar_seccion_temporal(
        df_catalogo_hitos,
        df_series_temporales,
        df_quiebres_pelt,
        df_composicion_temporal,
        matriz_dia_hora,
        validacion,
        nivel_base=2,
    )
    cabecera = [
        "# Análisis temporal y cambios de régimen (Fase 6B.1)",
        "",
        f"- **Insumo homicidios**: `{formatear_ruta_reporte(homi_path)}`",
        f"- **Insumo panel nacional**: `{formatear_ruta_reporte(panel_nacional_path)}`",
        f"- **Directorio de Parquets**: `{formatear_ruta_reporte(output_dir)}`",
        f"- **Directorio de figuras**: `{formatear_ruta_reporte(figures_dir)}`",
        f"- **Reporte**: `{formatear_ruta_reporte(report_path)}`",
        f"- **anio_max (entrenamiento)**: {validacion.anio_max}",
        f"- **Parquets**: `{ARCHIVO_CATALOGO_HITOS}`, `{ARCHIVO_SERIES_TEMPORALES}`, `{ARCHIVO_QUIEBRES_PELT}`, `{ARCHIVO_COMPOSICION_TEMPORAL}`",
        "- **Figuras**: " + ", ".join(f"`{n}`" for n in FIGURAS_TEMPORALES_6B),
        "",
    ]
    return "\n".join(cabecera) + "\n" + seccion.rstrip("\n") + "\n"


# ---------------------------------------------------------------------------
# Escritura en dos fases y pipeline
# ---------------------------------------------------------------------------
def _escribir_artefactos(
    resultado: ResultadoAnalisisTemporal,
    *,
    output_dir: Path,
    figures_dir: Path,
    report_path: Path,
) -> None:
    output_dir, figures_dir, report_path = Path(output_dir), Path(figures_dir), Path(report_path)
    for carpeta in (output_dir, figures_dir, report_path.parent):
        carpeta.mkdir(parents=True, exist_ok=True)
    tablas = (
        (ARCHIVO_CATALOGO_HITOS, resultado.df_catalogo_hitos),
        (ARCHIVO_SERIES_TEMPORALES, resultado.df_series_temporales),
        (ARCHIVO_QUIEBRES_PELT, resultado.df_quiebres_pelt),
        (ARCHIVO_COMPOSICION_TEMPORAL, resultado.df_composicion_temporal),
    )
    pares: list[tuple[Path, Path]] = []
    try:
        for nombre, df in tablas:
            destino = output_dir / nombre
            temporal = ruta_temporal_hermana(destino)
            pares.append((temporal, destino))
            df.to_parquet(temporal, engine="pyarrow", compression="snappy", index=False)
        pares += list(
            generar_figuras_temporales(
                resultado.df_catalogo_hitos,
                resultado.df_series_temporales,
                resultado.df_quiebres_pelt,
                resultado.df_composicion_temporal,
                resultado.matriz_dia_hora,
                resultado.validacion,
                figures_dir,
                top_k=TOP_K_COMPOSICION_FIGURA,
            )
        )
        temporal_md = ruta_temporal_hermana(report_path)
        pares.append((temporal_md, report_path))
        with open(temporal_md, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(resultado.reporte_markdown)
        promover_temporales_en_dos_fases(pares)
    finally:
        for temporal, _ in pares:
            temporal.unlink(missing_ok=True)


def ejecutar_pipeline(
    *,
    homi_path: Path = DEFAULT_HOMI_PATH,
    panel_nacional_path: Path = DEFAULT_PANEL_NACIONAL_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    figures_dir: Path = DEFAULT_FIGURES_DIR,
    report_path: Path = DEFAULT_REPORT_PATH,
    anio_max: int = DEFAULT_ANIO_MAX,
    escribir: bool = True,
) -> ResultadoAnalisisTemporal:
    anio = _validar_anio_max_y_rutas(
        anio_max,
        output_dir=Path(output_dir),
        figures_dir=Path(figures_dir),
        report_path=Path(report_path),
        escribir=escribir,
    )
    df_homi, df_panel = _cargar_y_validar_insumos(Path(homi_path), Path(panel_nacional_path))
    df_catalogo, auditoria_hitos = construir_catalogo_hitos(anio)
    df_series = construir_series_y_stl(df_panel, anio)
    df_quiebres = detectar_quiebres_pelt(df_series, df_catalogo, anio)
    df_comp = construir_composicion_temporal(df_homi)
    matriz, auditoria_horaria = construir_perfil_dia_hora(df_homi)
    validacion = validar_resultados_en_memoria(
        df_homi,
        df_panel,
        df_catalogo,
        df_series,
        df_quiebres,
        df_comp,
        matriz,
        auditoria_hitos,
        auditoria_horaria,
        anio_max=anio,
    )
    reporte = renderizar_reporte_analisis_temporal(
        df_catalogo,
        df_series,
        df_quiebres,
        df_comp,
        matriz,
        validacion,
        homi_path=Path(homi_path),
        panel_nacional_path=Path(panel_nacional_path),
        output_dir=Path(output_dir),
        figures_dir=Path(figures_dir),
        report_path=Path(report_path),
    )
    resultado = ResultadoAnalisisTemporal(
        df_catalogo_hitos=df_catalogo,
        df_series_temporales=df_series,
        df_quiebres_pelt=df_quiebres,
        df_composicion_temporal=df_comp,
        matriz_dia_hora=matriz,
        validacion=validacion,
        reporte_markdown=reporte,
    )
    if escribir:
        _escribir_artefactos(
            resultado, output_dir=Path(output_dir), figures_dir=Path(figures_dir), report_path=Path(report_path)
        )
    return resultado


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _construir_parser_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.analisis_temporal",
        description=(
            "Modulo 6B.1 de la Fase 6B: series multirresolucion con STL, quiebres PELT, "
            "catalogo de hitos, composicion temporal y perfil 7x24 (4 Parquets, 6 figuras y 1 reporte)."
        ),
        epilog=(
            "Nota: si --anio-max es distinto de 2023 se deben indicar rutas separadas "
            "(--output-dir, --figures-dir y --report-path); el programa rechaza (codigo 1) "
            "escribir sobre las rutas canonicas por defecto."
        ),
    )
    parser.add_argument("--homi-path", type=Path, default=DEFAULT_HOMI_PATH, help="Parquet homi_final.parquet (Fase 5).")
    parser.add_argument(
        "--panel-nacional-path", type=Path, default=DEFAULT_PANEL_NACIONAL_PATH, help="Parquet panel_nacional_mensual.parquet (Fase 6A)."
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Directorio plano para los 4 Parquets.")
    parser.add_argument("--figures-dir", type=Path, default=DEFAULT_FIGURES_DIR, help="Directorio plano para las 6 figuras PNG.")
    parser.add_argument("--report-path", type=Path, default=DEFAULT_REPORT_PATH, help="Ruta del reporte Markdown de salida.")
    parser.add_argument(
        "--anio-max",
        type=str,
        default=str(DEFAULT_ANIO_MAX),
        help="Ultimo anio de entrenamiento (2011..2023, defecto 2023).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _construir_parser_cli().parse_args(argv)
    try:
        try:
            anio_max = int(args.anio_max)
        except ValueError:
            raise ValueError(f"--anio-max debe ser un entero (recibido: {args.anio_max!r}).") from None
        resultado = ejecutar_pipeline(
            homi_path=args.homi_path,
            panel_nacional_path=args.panel_nacional_path,
            output_dir=args.output_dir,
            figures_dir=args.figures_dir,
            report_path=args.report_path,
            anio_max=anio_max,
            escribir=True,
        )
    except (ValueError, OSError) as exc:
        print(a_ascii_seguro(f"[ERROR] analisis_temporal: {exc}"), file=sys.stderr)
        return 1
    v = resultado.validacion
    print(
        a_ascii_seguro(
            f"analisis_temporal OK | anio_max={v.anio_max} | homicidios={v.total_homicidios} | "
            f"series={len(resultado.df_series_temporales)} | quiebres={len(resultado.df_quiebres_pelt)} | "
            f"reporte={formatear_ruta_reporte(args.report_path)}"
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
