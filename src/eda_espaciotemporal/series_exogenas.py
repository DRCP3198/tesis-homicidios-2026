"""
Construccion verificada de paneles mensuales de series exogenas (Fase 6A).

Lee en modo de solo lectura:
1. IPC mensual nacional del Banco Central del Ecuador (`Cuadro`, decimales con coma).
2. 8 hojas seleccionadas del REESS del INEC (`1_1_5`, `2_0_3`, `2_4_3`, `4_2_3`,
   `5_1_3`, `1_1_8`, `2_1_4`, `2_2_4`).
3. Salidas verificadas de `unidades_espaciales.py` (`poblacion_cantonal_2010_2035.parquet`
   y `tasas_homicidios_cantonal_mensual.parquet`).

Produce en `data/processed/fase6a/` dos paneles mensuales balanceados sin
pseudorreplicacion para `2010-01` a `2024-12`:
- `panel_nacional_mensual.parquet` (180 filas x 30 columnas)
- `panel_provincial_mensual.parquet` (23 provincias continentales x 180 meses = 4,140 filas x 16 columnas)
y un reporte de verificacion determinista byte a byte en
`reports/eda/verificacion_series_exogenas.md`.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date, datetime
import math
import os
from pathlib import Path
import re
import statistics
import sys
from types import MappingProxyType
import unicodedata
import xml.etree.ElementTree as ET
from zipfile import BadZipFile

import numpy as np
import openpyxl
from openpyxl.utils.exceptions import InvalidFileException
import pandas as pd
import pyarrow as pa

from src.eda_espaciotemporal.unidades_espaciales import (
    ANIO_FIN_ESTIMACION,
    ANIO_FIN_POBLACION,
    ANIO_FIN_TASAS,
    ANIO_FIN_VENTANA_PLAN,
    ANIO_INICIO_POBLACION,
    ARCHIVO_POBLACION,
    ARCHIVO_TASAS_MENSUAL,
    COLUMNAS_POBLACION,
    COLUMNAS_TASAS_MENSUAL,
    DEFAULT_OUTPUT_DIR,
    DPA_PROVIN_GALAPAGOS,
    DPA_PROVIN_ZND,
    NUM_CANTONES_CONTINENTALES,
    NUM_CANTONES_GALAPAGOS,
    NUM_CANTONES_TOTALES,
    NUM_PROVINCIAS_ESPERADAS,
)
from src.ingesta.config import PROJECT_ROOT, RAW_DIR, REPORTS_DIR
from src.utils.texto import normalizar_texto

# ---------------------------------------------------------------------------
# Rutas por defecto y nombres de artefactos
# ---------------------------------------------------------------------------

NOMBRE_EXCEL_IPC = "BCEData-4.2.1-202611302213.xlsx"
NOMBRE_EXCEL_REESS = "Indicadores Laborales_Empleo_05_2026.xlsx"

DEFAULT_EXCEL_IPC_PATH = RAW_DIR / "variables_adicionales" / NOMBRE_EXCEL_IPC
DEFAULT_EXCEL_REESS_PATH = RAW_DIR / "variables_adicionales" / NOMBRE_EXCEL_REESS
DEFAULT_POBLACION_PATH = DEFAULT_OUTPUT_DIR / ARCHIVO_POBLACION
DEFAULT_TASAS_MENSUAL_PATH = DEFAULT_OUTPUT_DIR / ARCHIVO_TASAS_MENSUAL
DEFAULT_REPORT_PATH = REPORTS_DIR / "eda" / "verificacion_series_exogenas.md"

ARCHIVO_PANEL_NACIONAL = "panel_nacional_mensual.parquet"
ARCHIVO_PANEL_PROVINCIAL = "panel_provincial_mensual.parquet"

# ---------------------------------------------------------------------------
# Constantes temporales, cardinalidades y tolerancias
# ---------------------------------------------------------------------------

ANIO_REZAGO_IPC = 2009
ANIO_INICIO = ANIO_INICIO_POBLACION  # 2010
ANIO_FIN = ANIO_FIN_TASAS  # 2024
NUM_MESES_PANEL = (ANIO_FIN - ANIO_INICIO + 1) * 12  # 180
NUM_MESES_INDICE_IPC = (ANIO_FIN - ANIO_REZAGO_IPC + 1) * 12  # 192
NUM_PROVINCIAS_CONTINENTALES = NUM_PROVINCIAS_ESPERADAS - 1  # 23
NUM_FILAS_PROVINCIAL = NUM_PROVINCIAS_CONTINENTALES * NUM_MESES_PANEL  # 4_140

PERIODOS_PANEL: tuple[str, ...] = tuple(
    f"{anio:04d}-{mes:02d}"
    for anio in range(ANIO_INICIO, ANIO_FIN + 1)
    for mes in range(1, 13)
)
PERIODOS_PANEL_SET: frozenset[str] = frozenset(PERIODOS_PANEL)
PERIODOS_IPC_INDICE: tuple[str, ...] = tuple(
    f"{anio:04d}-{mes:02d}"
    for anio in range(ANIO_REZAGO_IPC, ANIO_FIN + 1)
    for mes in range(1, 13)
)
PERIODOS_IPC_INDICE_SET: frozenset[str] = frozenset(PERIODOS_IPC_INDICE)

HOJA_BCE_IPC = "Cuadro"
BASE_IPC_ESPERADA = "JULIO 2025-JUNIO 2026=100"
TOLERANCIA_VAR_IPC_PP = 1e-6
TOLERANCIA_REL_MASA_SALARIAL = 1e-9
TOLERANCIA_ABS_SALARIO_USD = 1e-6

HOJAS_REESS_REQUERIDAS: tuple[str, ...] = (
    "1_1_5",
    "2_0_3",
    "2_4_3",
    "4_2_3",
    "5_1_3",
    "1_1_8",
    "2_1_4",
    "2_2_4",
)

# ---------------------------------------------------------------------------
# Contratos de columnas (esquemas cerrados)
# ---------------------------------------------------------------------------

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

DTYPES_PANEL_NACIONAL: MappingProxyType[str, str] = MappingProxyType(
    {
        "anio": "int64",
        "mes": "int64",
        "periodo": "string",
        "homicidios_continental": "int64",
        "poblacion_continental": "int64",
        "tasa_mensual_no_anualizada_100k": "float64",
        "poblacion_nacional_221": "int64",
        "ipc_general": "float64",
        "ipc_general_var_mensual_pct": "float64",
        "ipc_general_var_anual_pct": "float64",
        "ipc_alimentos": "float64",
        "ipc_alimentos_var_mensual_pct": "float64",
        "ipc_alimentos_var_anual_pct": "float64",
        "empleo_privado": "int64",
        "empleo_publico": "int64",
        "empleo_domestico": "int64",
        "empleo_ssc": "int64",
        "empleo_registrado_total": "int64",
        "empleo_formal_sin_ssc": "int64",
        "razon_empleo_formal_sin_ssc_poblacion_nac": "float64",
        "empleo_joven_18_29": "int64",
        "empleo_joven_18_29_sin_ssc": "int64",
        "participacion_empleo_joven_sin_ssc_pct": "float64",
        "salario_promedio_nominal": "float64",
        "salario_promedio_real": "float64",
        "masa_salarial_nominal": "float64",
        "masa_salarial_real": "float64",
        "tipo_serie_poblacion": "string",
        "ventana_tesis": "string",
        "alerta_quiebre_ssc_2010": "bool",
    }
)

DTYPES_PANEL_PROVINCIAL: MappingProxyType[str, str] = MappingProxyType(
    {
        "dpa_provin": "string",
        "provincia": "string",
        "provincia_etiqueta": "string",
        "anio": "int64",
        "mes": "int64",
        "periodo": "string",
        "homicidios": "int64",
        "poblacion": "int64",
        "tasa_mensual_no_anualizada_100k": "float64",
        "empleo_formal_privado_publico": "int64",
        "empleo_privado": "int64",
        "empleo_publico": "int64",
        "razon_empleo_formal_priv_pub_poblacion": "float64",
        "participacion_empleo_privado_pct": "float64",
        "tipo_serie_poblacion": "string",
        "ventana_tesis": "string",
    }
)

# ---------------------------------------------------------------------------
# Mapas temporales y vocabularios cerrados (BCE y REESS)
# ---------------------------------------------------------------------------

MESES_ABREV_ES_A_INT: MappingProxyType[str, int] = MappingProxyType(
    {
        "ene": 1,
        "feb": 2,
        "mar": 3,
        "abr": 4,
        "may": 5,
        "jun": 6,
        "jul": 7,
        "ago": 8,
        "sep": 9,
        "set": 9,
        "sept": 9,
        "oct": 10,
        "nov": 11,
        "dic": 12,
    }
)

REGEX_DECIMAL_BCE = re.compile(r"^[+-]?\d+(?:[.,]\d+)?$")
REGEX_PERIODO_BCE = re.compile(
    r"^(ene|feb|mar|abr|may|jun|jul|ago|sep|set|sept|oct|nov|dic)\s+(\d{4})$"
)
REGEX_PERIODO_REESS = re.compile(
    r"^(ene|feb|mar|abr|may|jun|jul|ago|sep|set|sept|oct|nov|dic)\.?-(\d{2}|\d{4})$"
)
REGEX_DPA_PROVIN = re.compile(r"^\d{2}$")

BCE_BLOQUE_INDICE = "UNIDAD: INDICE"
BCE_BLOQUE_PORCENTAJE = "UNIDAD: PORCENTAJE"
BCE_SUBBLOQUE_VAR_MENSUAL = "VARIACION MENSUAL DEL INDICE DE PRECIOS AL CONSUMIDOR"
BCE_SUBBLOQUE_VAR_ANUAL = "VARIACION ANUAL DEL INDICE DE PRECIOS AL CONSUMIDOR"
BCE_SUBBLOQUE_VAR_ACUMULADA = "VARIACION ACUMULADA DEL INDICE DE PRECIOS AL CONSUMIDOR"
BCE_SERIE_GENERAL = "INDICE GENERAL - IPC"
BCE_SERIE_ALIMENTOS = "ALIMENTOS Y BEBIDAS NO ALCOHOLICAS"

BCE_SERIES_REQUERIDAS: MappingProxyType[str, str] = MappingProxyType(
    {
        BCE_SERIE_GENERAL: "general",
        BCE_SERIE_ALIMENTOS: "alimentos",
    }
)

VOCABULARIO_REESS_1_1_5: frozenset[str] = frozenset(
    {
        "1_PRIVADO",
        "2_PUBLICO",
        "3_EMPLEO DOMESTICO",
        "4_SEGURO SOCIAL CAMPESINO",
        "TOTAL EMPLEO REGISTRADO",
        "5_SEMI CONTRIBUYENTE",
        "6_VOLUNTARIOS",
        "TOTAL AFILIADOS IESS",
    }
)

VOCABULARIO_REESS_EDAD: frozenset[str] = frozenset(
    {
        "0_MENOR A 15 ANOS",
        "1_ENTRE 15 Y 17 ANOS",
        "2_ENTRE 18 Y 29 ANOS",
        "3_ENTRE 30 Y 44 ANOS",
        "4_ENTRE 45 Y 64 ANOS",
        "5_65 ANOS Y MAS",
        "TOTAL EMPLEO REGISTRADO",
    }
)

VOCABULARIO_REESS_4_2_3: frozenset[str] = frozenset(
    {
        "1_PRIVADO",
        "2_PUBLICO",
        "3_EMPLEO DOMESTICO",
        "4_SEGURO SOCIAL CAMPESINO",
        "4_SUBTOTAL_PRIVADO(1+3)",
        "5_SEMI CONTRIBUYENTE",
        "6_VOLUNTARIOS",
        "TOTAL SUELDO CORRIENTE MEDIO",
    }
)

VOCABULARIO_REESS_5_1_3: frozenset[str] = frozenset(
    {
        "1_PRIVADO",
        "2_PUBLICO",
        "3_EMPLEO DOMESTICO",
        "4_SEGURO SOCIAL CAMPESINO",
        "5_SEMI CONTRIBUYENTE",
        "6_VOLUNTARIOS",
        "TOTAL MASA SALARIAL",
    }
)

VOCABULARIO_REESS_PROVINCIAL_BASE: frozenset[str] = frozenset(
    {
        "Z0_NOCLA_UBICACION",
        "Z1_DOMESTICO",
        "Z2_CAMPESINO",
        "Z3_SEMICONTRIBUYENTE",
        "Z4_VOLUNTARIO",
        "TOTAL EMPLEO REGISTRADO",
    }
)

VOCABULARIO_REESS_1_1_8: frozenset[str] = VOCABULARIO_REESS_PROVINCIAL_BASE | frozenset(
    {"TOTAL AFILIADOS IESS"}
)

VOCABULARIO_REESS_PROVINCIAL_SECTOR: frozenset[str] = VOCABULARIO_REESS_PROVINCIAL_BASE

CATEGORIAS_RESIDUO_REPORTE: tuple[tuple[str, str], ...] = (
    (DPA_PROVIN_GALAPAGOS, "20_Galapagos"),
    (DPA_PROVIN_ZND, "90_Zonas_no_delimitadas"),
    ("Z0_NOCLA_UBICACION", "Z0_Nocla_ubicacion"),
    ("Z1_DOMESTICO", "Z1_Domestico"),
    ("Z2_CAMPESINO", "Z2_Campesino"),
)


# ---------------------------------------------------------------------------
# Estructuras inmutables de resultado y validacion
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ResumenResiduoProvincial:
    """Peso porcentual y rango absoluto de una fila residual en REESS `1_1_8`."""

    categoria: str
    meses_no_nulos: int
    pct_min: float
    pct_mediana: float
    pct_max: float
    valor_min: int
    valor_max: int


@dataclass(frozen=True)
class ResumenValidacionExogenas:
    """Metricas verificadas por la compuerta de invariantes de Fase 6A."""

    total_homicidios: int
    max_diff_ipc_var_mensual_pp: float
    max_diff_ipc_var_anual_pp: float
    max_rel_diff_masa_salarial: float
    max_abs_diff_salario_usd: float
    max_diff_provincial_priv_pub: int
    max_diff_provincial_vs_nacional: int
    residuos_provinciales: tuple[ResumenResiduoProvincial, ...]
    galapagos_pct_pob_min: float
    galapagos_pct_pob_max: float


@dataclass(frozen=True)
class ResultadoSeriesExogenas:
    """Salida en memoria del pipeline de series exogenas."""

    df_nacional: pd.DataFrame
    df_provincial: pd.DataFrame
    validacion: ResumenValidacionExogenas
    reporte_markdown: str


# ---------------------------------------------------------------------------
# Helpers locales privados
# ---------------------------------------------------------------------------


def _limpiar_espacios(valor: object) -> str:
    """Normaliza espacios en blanco y devuelve cadena vacia para nulos/NaN."""
    if valor is None:
        return ""
    if isinstance(valor, float) and math.isnan(valor):
        return ""
    if not isinstance(valor, (str, bytes, int, bool, date, datetime)):
        try:
            if pd.isna(valor):
                return ""
        except (TypeError, ValueError):
            pass
    texto = str(valor).replace("\xa0", " ")
    return re.sub(r"\s+", " ", texto).strip()


def _normalizar_clave(valor: object) -> str:
    """Limpia espacios/NBSP y aplica `normalizar_texto` para anclaje semantico."""
    limpio = _limpiar_espacios(valor)
    if not limpio:
        return ""
    return normalizar_texto(limpio)


def _a_ascii_seguro(texto: str) -> str:
    """Convierte texto a ASCII seguro para consolas Windows `cp1252`."""
    descompuesto = unicodedata.normalize("NFKD", texto)
    sin_diacriticos = "".join(
        ch for ch in descompuesto if unicodedata.category(ch) != "Mn"
    )
    return sin_diacriticos.encode("ascii", errors="replace").decode("ascii")


def _formatear_ruta_reporte(ruta: Path) -> str:
    """Formatea una ruta como POSIX relativa a `PROJECT_ROOT` o `<externo>/<nombre>`."""
    try:
        rel = ruta.resolve().relative_to(PROJECT_ROOT.resolve())
        return rel.as_posix()
    except ValueError:
        return f"<externo>/{ruta.name}"


def _parsear_decimal_bce(
    valor: object,
    *,
    contexto: str,
    solo_positivos: bool = False,
) -> float:
    """Parsea un valor numerico BCE (coma decimal en `str` o numerico finito) sin `locale`."""
    if isinstance(valor, bool) or valor is None:
        raise ValueError(f"{contexto}: valor invalido ({valor!r})")

    numero: float
    if isinstance(valor, (int, float)):
        numero = float(valor)
    elif isinstance(valor, str):
        limpio = _limpiar_espacios(valor)
        if not limpio or not REGEX_DECIMAL_BCE.match(limpio):
            raise ValueError(f"{contexto}: formato decimal BCE invalido ({valor!r})")
        numero = float(limpio.replace(",", "."))
    else:
        raise ValueError(f"{contexto}: tipo no soportado ({type(valor).__name__})")

    if not math.isfinite(numero):
        raise ValueError(f"{contexto}: valor no finito ({numero!r})")
    if solo_positivos and numero <= 0.0:
        raise ValueError(f"{contexto}: se esperaba valor > 0, recibido {numero!r}")
    return numero


def _parsear_entero_reess(
    valor: object,
    *,
    contexto: str,
    permitir_cero: bool = False,
) -> int:
    """Parsea un conteo entero finito del REESS rechazando `bool`, `str`, `None` y `NaN`."""
    if isinstance(valor, bool) or valor is None:
        raise ValueError(f"{contexto}: entero REESS invalido ({valor!r})")
    if isinstance(valor, int):
        entero = valor
    elif isinstance(valor, float):
        if not math.isfinite(valor) or not valor.is_integer():
            raise ValueError(f"{contexto}: valor flotante no entero ({valor!r})")
        entero = int(valor)
    else:
        raise ValueError(f"{contexto}: tipo no soportado ({type(valor).__name__})")

    if permitir_cero:
        if entero < 0:
            raise ValueError(f"{contexto}: se esperaba entero >= 0, recibido {entero}")
    else:
        if entero <= 0:
            raise ValueError(f"{contexto}: se esperaba entero > 0, recibido {entero}")
    return entero


def _parsear_flotante_reess(valor: object, *, contexto: str) -> float:
    """Parsea un valor monetario positivo finito de hojas salariales REESS (`4_2_3`, `5_1_3`)."""
    if isinstance(valor, bool) or valor is None:
        raise ValueError(f"{contexto}: flotante REESS invalido ({valor!r})")
    if not isinstance(valor, (int, float)):
        raise ValueError(
            f"{contexto}: se esperaba int/float en hoja salarial REESS, recibido {type(valor).__name__}"
        )
    numero = float(valor)
    if not math.isfinite(numero) or numero <= 0.0:
        raise ValueError(f"{contexto}: se esperaba flotante finito > 0, recibido {valor!r}")
    return numero


def _parsear_periodo_bce(valor: object) -> str | None:
    """Parsea una cabecera temporal BCE (`Ene 2006`) a `"YYYY-MM"`."""
    limpio = _limpiar_espacios(valor).lower()
    if not limpio:
        return None
    m = REGEX_PERIODO_BCE.match(limpio)
    if not m:
        return None
    mes = MESES_ABREV_ES_A_INT[m.group(1)]
    anio = int(m.group(2))
    return f"{anio:04d}-{mes:02d}"


def _parsear_periodo_reess(valor: object) -> str | None:
    """Parsea una cabecera temporal REESS (`ene.-09`, `ene-2009`, `date`/`datetime`) a `"YYYY-MM"`."""
    if isinstance(valor, (datetime, date)):
        return f"{valor.year:04d}-{valor.month:02d}"
    limpio = _limpiar_espacios(valor).lower()
    if not limpio:
        return None
    m = REGEX_PERIODO_REESS.match(limpio)
    if not m:
        return None
    mes = MESES_ABREV_ES_A_INT[m.group(1)]
    anio_raw = m.group(2)
    anio = int(anio_raw) if len(anio_raw) == 4 else 2000 + int(anio_raw)
    return f"{anio:04d}-{mes:02d}"


def _periodo_anterior(periodo: str, *, meses: int) -> str:
    """Retorna el periodo `"YYYY-MM"` rezagado `meses` hacia atras."""
    anio_str, mes_str = periodo.split("-")
    total = int(anio_str) * 12 + (int(mes_str) - 1) - meses
    anio, mes_zero = divmod(total, 12)
    return f"{anio:04d}-{mes_zero + 1:02d}"


def _normalizar_dpa_provin_reess(valor: object) -> str | None:
    """Normaliza codigo DPA provincial (`01`..`24` o `90`) aceptando `str` o `int` no booleano."""
    if isinstance(valor, bool) or valor is None:
        return None
    if isinstance(valor, int):
        if 1 <= valor <= 99:
            return f"{valor:02d}"
        return None
    if isinstance(valor, float) and math.isfinite(valor) and valor.is_integer():
        entero = int(valor)
        if 1 <= entero <= 99:
            return f"{entero:02d}"
        return None
    limpio = _limpiar_espacios(valor)
    if REGEX_DPA_PROVIN.match(limpio):
        return limpio
    return None


def _es_fila_vacia(fila: tuple[object, ...]) -> bool:
    """Retorna True si todas las celdas de una fila son nulas o espacios en blanco."""
    return all(_limpiar_espacios(celda) == "" for celda in fila)


def _es_fila_pie_reess(clave_b: str) -> bool:
    """Detecta el inicio del bloque de pie (`FUENTE:` o `NOTAS:`) en hojas REESS."""
    return clave_b.startswith("FUENTE:") or clave_b.startswith("NOTAS:")


# ---------------------------------------------------------------------------
# Sub-etapa 3.1: Cargadores y validadores de insumos en solo lectura
# ---------------------------------------------------------------------------


def _cargar_y_agregar_fase6a(
    poblacion_path: Path,
    tasas_mensual_path: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, str], tuple[float, float]]:
    """Carga y agrega en solo lectura los dos Parquet verificados de `unidades_espaciales.py`."""
    for ruta, nombre in (
        (poblacion_path, "poblacion_cantonal_2010_2035.parquet"),
        (tasas_mensual_path, "tasas_homicidios_cantonal_mensual.parquet"),
    ):
        if not ruta.is_file():
            raise FileNotFoundError(f"Insumo de Fase 6A no encontrado ({nombre}): {ruta}")

    df_pob = pd.read_parquet(poblacion_path)
    df_tasas = pd.read_parquet(tasas_mensual_path)

    errores: list[str] = []

    # 1. Esquema exacto
    if tuple(df_pob.columns) != COLUMNAS_POBLACION:
        errores.append(
            f"Esquema inesperado en poblacion_cantonal: {tuple(df_pob.columns)} != {COLUMNAS_POBLACION}"
        )
    if tuple(df_tasas.columns) != COLUMNAS_TASAS_MENSUAL:
        errores.append(
            f"Esquema inesperado en tasas_mensual: {tuple(df_tasas.columns)} != {COLUMNAS_TASAS_MENSUAL}"
        )
    if errores:
        raise ValueError("Errores de esquema en insumos Fase 6A:\n- " + "\n- ".join(errores))

    # 2. Cardinalidades y nulos
    filas_pob_esperadas = NUM_CANTONES_TOTALES * (ANIO_FIN_POBLACION - ANIO_INICIO_POBLACION + 1)
    filas_tasas_esperadas = NUM_CANTONES_CONTINENTALES * NUM_MESES_PANEL
    if len(df_pob) != filas_pob_esperadas:
        errores.append(
            f"Cardinalidad invalida en poblacion_cantonal: {len(df_pob)} != {filas_pob_esperadas}"
        )
    if len(df_tasas) != filas_tasas_esperadas:
        errores.append(
            f"Cardinalidad invalida en tasas_mensual: {len(df_tasas)} != {filas_tasas_esperadas}"
        )

    nulos_pob = int(df_pob.isna().sum().sum())
    nulos_tasas = int(df_tasas.isna().sum().sum())
    if nulos_pob > 0:
        errores.append(f"poblacion_cantonal contiene {nulos_pob} valores nulos")
    if nulos_tasas > 0:
        errores.append(f"tasas_mensual contiene {nulos_tasas} valores nulos")

    if int((df_pob["poblacion"] <= 0).sum()) > 0:
        errores.append("poblacion_cantonal contiene filas con poblacion <= 0")
    if int((df_tasas["poblacion"] <= 0).sum()) > 0:
        errores.append("tasas_mensual contiene filas con poblacion <= 0")
    if int((df_tasas["homicidios"] < 0).sum()) > 0:
        errores.append("tasas_mensual contiene filas con homicidios < 0")

    # 3. Universos territoriales y temporales
    cantones_totales = int(df_pob["dpa_canton"].nunique())
    cantones_gal = int(df_pob.loc[df_pob["es_galapagos"].astype(bool), "dpa_canton"].nunique())
    cantones_cont = int(df_pob.loc[~df_pob["es_galapagos"].astype(bool), "dpa_canton"].nunique())
    provincias_totales = int(df_pob["dpa_provin"].nunique())

    if cantones_totales != NUM_CANTONES_TOTALES:
        errores.append(
            f"Cantones totales en poblacion_cantonal: {cantones_totales} != {NUM_CANTONES_TOTALES}"
        )
    if cantones_gal != NUM_CANTONES_GALAPAGOS:
        errores.append(
            f"Cantones Galapagos en poblacion_cantonal: {cantones_gal} != {NUM_CANTONES_GALAPAGOS}"
        )
    if cantones_cont != NUM_CANTONES_CONTINENTALES:
        errores.append(
            f"Cantones continentales en poblacion_cantonal: {cantones_cont} != {NUM_CANTONES_CONTINENTALES}"
        )
    if provincias_totales != NUM_PROVINCIAS_ESPERADAS:
        errores.append(
            f"Provincias totales en poblacion_cantonal: {provincias_totales} != {NUM_PROVINCIAS_ESPERADAS}"
        )

    if DPA_PROVIN_GALAPAGOS in set(df_tasas["dpa_provin"].astype(str)):
        errores.append("tasas_mensual incluye provincia Galapagos ('20')")

    periodos_obs = set(df_tasas["periodo"].astype(str).unique())
    if periodos_obs != PERIODOS_PANEL_SET:
        faltantes = sorted(PERIODOS_PANEL_SET - periodos_obs)[:5]
        sobrantes = sorted(periodos_obs - PERIODOS_PANEL_SET)[:5]
        errores.append(
            f"Periodos invalidos en tasas_mensual (faltantes={faltantes}, sobrantes={sobrantes})"
        )

    # 4. Reglas de tipo_serie_poblacion y ventana_tesis
    serie_esperada_pob = np.where(
        df_pob["anio"].to_numpy() <= ANIO_FIN_ESTIMACION, "estimacion", "proyeccion"
    )
    if not bool((df_pob["tipo_serie_poblacion"].astype(str).to_numpy() == serie_esperada_pob).all()):
        errores.append(
            f"tipo_serie_poblacion en poblacion_cantonal no coincide con corte ANIO_FIN_ESTIMACION={ANIO_FIN_ESTIMACION}"
        )

    serie_esperada_tasas = np.where(
        df_tasas["anio"].to_numpy() <= ANIO_FIN_ESTIMACION, "estimacion", "proyeccion"
    )
    if not bool(
        (df_tasas["tipo_serie_poblacion"].astype(str).to_numpy() == serie_esperada_tasas).all()
    ):
        errores.append(
            f"tipo_serie_poblacion en tasas_mensual no coincide con corte ANIO_FIN_ESTIMACION={ANIO_FIN_ESTIMACION}"
        )

    ventana_esperada_tasas = np.where(
        df_tasas["anio"].to_numpy() <= ANIO_FIN_VENTANA_PLAN,
        "plan_2010_2023",
        "extension_2024",
    )
    if not bool(
        (df_tasas["ventana_tesis"].astype(str).to_numpy() == ventana_esperada_tasas).all()
    ):
        errores.append(
            f"ventana_tesis en tasas_mensual no coincide con corte ANIO_FIN_VENTANA_PLAN={ANIO_FIN_VENTANA_PLAN}"
        )

    # 5. Catalogo biyectivo de 24 provincias
    prov_cat_df = (
        df_pob[["dpa_provin", "provincia"]]
        .drop_duplicates()
        .sort_values("dpa_provin")
    )
    if len(prov_cat_df) != NUM_PROVINCIAS_ESPERADAS:
        errores.append(
            f"Catalogo provincial no biyectivo en poblacion_cantonal: {len(prov_cat_df)} filas"
        )
    catalogo_24_provincias: dict[str, str] = {
        str(row.dpa_provin): _normalizar_clave(row.provincia)
        for row in prov_cat_df.itertuples(index=False)
    }

    # 6. Consistencia cruzada de poblacion continental entre ambos archivos Parquet
    df_pob_ventana = df_pob.loc[
        (df_pob["anio"] >= ANIO_INICIO) & (df_pob["anio"] <= ANIO_FIN)
    ].copy()
    pob_nac_221 = (
        df_pob_ventana.groupby("anio", as_index=False)["poblacion"]
        .sum()
        .rename(columns={"poblacion": "poblacion_nacional_221"})
    )
    pob_gal = (
        df_pob_ventana.loc[df_pob_ventana["es_galapagos"].astype(bool)]
        .groupby("anio", as_index=False)["poblacion"]
        .sum()
        .rename(columns={"poblacion": "poblacion_galapagos"})
    )
    pob_cont_anio = (
        df_pob_ventana.loc[~df_pob_ventana["es_galapagos"].astype(bool)]
        .groupby("anio", as_index=False)["poblacion"]
        .sum()
        .rename(columns={"poblacion": "poblacion_cont_pob"})
    )
    pob_cont_prov = (
        df_pob_ventana.loc[~df_pob_ventana["es_galapagos"].astype(bool)]
        .groupby(["dpa_provin", "anio"], as_index=False)["poblacion"]
        .sum()
        .rename(columns={"poblacion": "poblacion_prov_pob"})
    )

    df_homi_nacional = (
        df_tasas.groupby(["anio", "mes", "periodo"], as_index=False)
        .agg(
            homicidios_continental=("homicidios", "sum"),
            poblacion_continental=("poblacion", "sum"),
            tipo_serie_poblacion=("tipo_serie_poblacion", "first"),
            ventana_tesis=("ventana_tesis", "first"),
            n_series=("tipo_serie_poblacion", "nunique"),
            n_ventanas=("ventana_tesis", "nunique"),
        )
        .sort_values(["anio", "mes"])
        .reset_index(drop=True)
    )
    if int((df_homi_nacional["n_series"] != 1).sum()) > 0:
        errores.append("tipo_serie_poblacion no es unico por periodo en tasas_mensual")
    if int((df_homi_nacional["n_ventanas"] != 1).sum()) > 0:
        errores.append("ventana_tesis no es unico por periodo en tasas_mensual")
    df_homi_nacional = df_homi_nacional.drop(columns=["n_series", "n_ventanas"])

    # Verificar igualdad entera exacta nacional
    cruce_nac = df_homi_nacional.merge(pob_cont_anio, on="anio", how="left", validate="many_to_one")
    diff_nac = (cruce_nac["poblacion_continental"] - cruce_nac["poblacion_cont_pob"]).abs()
    if cruce_nac["poblacion_cont_pob"].isna().any() or int(diff_nac.max()) != 0:
        errores.append(
            f"Descuadre de poblacion_continental nacional entre poblacion_cantonal y tasas_mensual (max_diff={diff_nac.max()})"
        )

    df_homi_nacional = df_homi_nacional.merge(
        pob_nac_221, on="anio", how="left", validate="many_to_one"
    )
    df_homi_nacional["tasa_mensual_no_anualizada_100k"] = (
        df_homi_nacional["homicidios_continental"] / df_homi_nacional["poblacion_continental"]
    ) * 100_000.0

    # Agregacion provincial continental (23 provincias x 180 meses = 4,140 filas)
    df_homi_provincial = (
        df_tasas.groupby(
            ["dpa_provin", "provincia", "provincia_etiqueta", "anio", "mes", "periodo"],
            as_index=False,
        )
        .agg(
            homicidios=("homicidios", "sum"),
            poblacion=("poblacion", "sum"),
            tipo_serie_poblacion=("tipo_serie_poblacion", "first"),
            ventana_tesis=("ventana_tesis", "first"),
        )
        .sort_values(["dpa_provin", "anio", "mes"])
        .reset_index(drop=True)
    )
    if len(df_homi_provincial) != NUM_FILAS_PROVINCIAL:
        errores.append(
            f"Agregacion provincial no produjo {NUM_FILAS_PROVINCIAL} filas: {len(df_homi_provincial)}"
        )

    cruce_prov = df_homi_provincial.merge(
        pob_cont_prov, on=["dpa_provin", "anio"], how="left", validate="many_to_one"
    )
    diff_prov = (cruce_prov["poblacion"] - cruce_prov["poblacion_prov_pob"]).abs()
    if cruce_prov["poblacion_prov_pob"].isna().any() or int(diff_prov.max()) != 0:
        errores.append(
            f"Descuadre de poblacion provincial entre poblacion_cantonal y tasas_mensual (max_diff={diff_prov.max()})"
        )

    df_homi_provincial["tasa_mensual_no_anualizada_100k"] = (
        df_homi_provincial["homicidios"] / df_homi_provincial["poblacion"]
    ) * 100_000.0

    # Peso poblacional de Galapagos en 2010..2024
    cruce_gal = pob_nac_221.merge(pob_gal, on="anio", how="left", validate="one_to_one")
    if cruce_gal["poblacion_galapagos"].isna().any():
        errores.append("Falta poblacion de Galapagos en alguno de los anios 2010..2024")
        galapagos_pct_rango = (0.0, 0.0)
    else:
        pct_gal = (cruce_gal["poblacion_galapagos"] / cruce_gal["poblacion_nacional_221"]) * 100.0
        galapagos_pct_rango = (float(pct_gal.min()), float(pct_gal.max()))

    if errores:
        raise ValueError(
            "Validacion de insumos Fase 6A fallida:\n- " + "\n- ".join(errores)
        )

    return df_homi_nacional, df_homi_provincial, catalogo_24_provincias, galapagos_pct_rango


def _cargar_ipc_bce(excel_ipc_path: Path) -> tuple[pd.DataFrame, float, float]:
    """Lee en streaming `BCEData-4.2.1-*.xlsx` (`Cuadro`), recalcula y valida variaciones IPC."""
    if not excel_ipc_path.is_file():
        raise FileNotFoundError(f"Excel BCE IPC no encontrado: {excel_ipc_path}")

    wb = openpyxl.load_workbook(excel_ipc_path, read_only=True, data_only=True)
    try:
        if HOJA_BCE_IPC not in wb.sheetnames:
            raise ValueError(
                f"El libro BCE no contiene la hoja requerida '{HOJA_BCE_IPC}' (hojas={wb.sheetnames})"
            )
        ws = wb[HOJA_BCE_IPC]

        errores: list[str] = []
        base_verificada = False
        unidad_actual: str | None = None
        bloque_activo: str | None = None
        mapa_cols_actual: dict[int, str] | None = None

        extraidos: dict[str, dict[str, dict[str, float]]] = {
            "INDICE": {},
            "VAR_MENSUAL": {},
            "VAR_ANUAL": {},
        }
        conteos_match: dict[tuple[str, str], int] = {}

        for row_idx, fila in enumerate(ws.iter_rows(values_only=True), start=1):
            if not fila:
                continue
            clave_a = _normalizar_clave(fila[0])
            if not clave_a:
                continue

            if row_idx <= 10 and clave_a.startswith("UNIDAD DEL CUADRO:"):
                if BASE_IPC_ESPERADA in clave_a:
                    base_verificada = True
                else:
                    errores.append(
                        f"Base oficial IPC inesperada en fila {row_idx}: {fila[0]!r} "
                        f"(se esperaba '{BASE_IPC_ESPERADA}')"
                    )
                continue

            if clave_a == BCE_BLOQUE_INDICE:
                unidad_actual = "INDICE"
                bloque_activo = "INDICE"
                mapa_cols_actual = None
                continue

            if clave_a == BCE_BLOQUE_PORCENTAJE:
                unidad_actual = "PORCENTAJE"
                bloque_activo = None
                mapa_cols_actual = None
                continue

            if clave_a == "SERIE":
                if unidad_actual is None:
                    errores.append(
                        f"Fila SERIE en fila {row_idx} sin encabezado de unidad previo"
                    )
                    continue
                mapa_cols: dict[int, str] = {}
                periodos_vistos: set[str] = set()
                for col_idx, celda in enumerate(fila[1:], start=1):
                    texto_col = _limpiar_espacios(celda)
                    if not texto_col:
                        continue
                    periodo = _parsear_periodo_bce(texto_col)
                    if periodo is None:
                        errores.append(
                            f"Encabezado temporal BCE invalido en fila {row_idx}, col {col_idx + 1}: {celda!r}"
                        )
                        continue
                    if periodo in periodos_vistos:
                        errores.append(
                            f"Periodo duplicado en fila SERIE ({unidad_actual}) fila {row_idx}: {periodo}"
                        )
                        continue
                    periodos_vistos.add(periodo)
                    mapa_cols[col_idx] = periodo
                mapa_cols_actual = mapa_cols
                continue

            if unidad_actual == "PORCENTAJE":
                if clave_a == BCE_SUBBLOQUE_VAR_MENSUAL:
                    bloque_activo = "VAR_MENSUAL"
                    continue
                if clave_a == BCE_SUBBLOQUE_VAR_ANUAL:
                    bloque_activo = "VAR_ANUAL"
                    continue
                if clave_a == BCE_SUBBLOQUE_VAR_ACUMULADA or clave_a.startswith(
                    "VARIACION ACUMULADA"
                ):
                    bloque_activo = None
                    continue

            if bloque_activo in ("INDICE", "VAR_MENSUAL", "VAR_ANUAL") and (
                clave_a in BCE_SERIES_REQUERIDAS
            ):
                alias_serie = BCE_SERIES_REQUERIDAS[clave_a]
                llave_match = (bloque_activo, alias_serie)
                conteos_match[llave_match] = conteos_match.get(llave_match, 0) + 1
                if conteos_match[llave_match] > 1:
                    errores.append(
                        f"Serie duplicada en BCE bloque {bloque_activo}: '{clave_a}' (fila {row_idx})"
                    )
                    continue
                if mapa_cols_actual is None:
                    errores.append(
                        f"Serie '{clave_a}' encontrada en fila {row_idx} sin fila SERIE previa en bloque {bloque_activo}"
                    )
                    continue

                ventana_requerida = (
                    PERIODOS_IPC_INDICE_SET if bloque_activo == "INDICE" else PERIODOS_PANEL_SET
                )
                solo_positivos = bloque_activo == "INDICE"
                serie_dict: dict[str, float] = {}
                for col_idx, periodo in mapa_cols_actual.items():
                    if periodo not in ventana_requerida:
                        continue
                    valor_celda = fila[col_idx] if col_idx < len(fila) else None
                    try:
                        serie_dict[periodo] = _parsear_decimal_bce(
                            valor_celda,
                            contexto=f"BCE {bloque_activo}/{alias_serie}/{periodo}",
                            solo_positivos=solo_positivos,
                        )
                    except ValueError as exc:
                        errores.append(str(exc))
                extraidos[bloque_activo][alias_serie] = serie_dict
    finally:
        wb.close()

    if not base_verificada:
        errores.append(
            f"No se encontro la cabecera de base oficial '{BASE_IPC_ESPERADA}' en las primeras 10 filas de '{HOJA_BCE_IPC}'"
        )

    for bloque in ("INDICE", "VAR_MENSUAL", "VAR_ANUAL"):
        for alias in ("general", "alimentos"):
            if conteos_match.get((bloque, alias), 0) != 1:
                errores.append(
                    f"Bloque BCE {bloque} debe tener exactamente 1 coincidencia para '{alias}', "
                    f"encontradas={conteos_match.get((bloque, alias), 0)}"
                )

    for alias in ("general", "alimentos"):
        if conteos_match.get(("INDICE", alias), 0) == 1:
            faltantes_idx = sorted(PERIODOS_IPC_INDICE_SET - set(extraidos["INDICE"][alias]))
            if faltantes_idx:
                errores.append(
                    f"Faltan {len(faltantes_idx)} meses en BCE INDICE/{alias} "
                    f"(ej. {faltantes_idx[:5]})"
                )
        for bloque in ("VAR_MENSUAL", "VAR_ANUAL"):
            if conteos_match.get((bloque, alias), 0) == 1:
                faltantes_var = sorted(PERIODOS_PANEL_SET - set(extraidos[bloque][alias]))
                if faltantes_var:
                    errores.append(
                        f"Faltan {len(faltantes_var)} meses en BCE {bloque}/{alias} "
                        f"(ej. {faltantes_var[:5]})"
                    )

    if errores:
        raise ValueError(
            "Validacion de Excel BCE IPC fallida:\n- " + "\n- ".join(errores[:30])
        )

    filas_ipc: list[dict[str, object]] = []
    max_diff_vm = 0.0
    max_diff_va = 0.0

    for periodo in PERIODOS_PANEL:
        p_m1 = _periodo_anterior(periodo, meses=1)
        p_m12 = _periodo_anterior(periodo, meses=12)
        fila_out: dict[str, object] = {"periodo": periodo}

        for alias in ("general", "alimentos"):
            idx_t = extraidos["INDICE"][alias][periodo]
            idx_m1 = extraidos["INDICE"][alias][p_m1]
            idx_m12 = extraidos["INDICE"][alias][p_m12]

            calc_vm = (idx_t / idx_m1 - 1.0) * 100.0
            calc_va = (idx_t / idx_m12 - 1.0) * 100.0

            pub_vm = extraidos["VAR_MENSUAL"][alias][periodo]
            pub_va = extraidos["VAR_ANUAL"][alias][periodo]

            diff_vm = abs(calc_vm - pub_vm)
            diff_va = abs(calc_va - pub_va)
            max_diff_vm = max(max_diff_vm, diff_vm)
            max_diff_va = max(max_diff_va, diff_va)

            if diff_vm > TOLERANCIA_VAR_IPC_PP:
                errores.append(
                    f"Discrepancia BCE VAR_MENSUAL/{alias}/{periodo}: "
                    f"calc={calc_vm:.8f}, pub={pub_vm:.8f}, abs_diff={diff_vm:.3e} > {TOLERANCIA_VAR_IPC_PP}"
                )
            if diff_va > TOLERANCIA_VAR_IPC_PP:
                errores.append(
                    f"Discrepancia BCE VAR_ANUAL/{alias}/{periodo}: "
                    f"calc={calc_va:.8f}, pub={pub_va:.8f}, abs_diff={diff_va:.3e} > {TOLERANCIA_VAR_IPC_PP}"
                )

            fila_out[f"ipc_{alias}"] = idx_t
            fila_out[f"ipc_{alias}_var_mensual_pct"] = calc_vm
            fila_out[f"ipc_{alias}_var_anual_pct"] = calc_va

        filas_ipc.append(fila_out)

    if errores:
        raise ValueError(
            "Validacion cruzada de variaciones BCE IPC fallida:\n- "
            + "\n- ".join(errores[:30])
        )

    return pd.DataFrame(filas_ipc), max_diff_vm, max_diff_va


def _extraer_encabezado_temporal_reess(
    ws: openpyxl.worksheet.worksheet.Worksheet,
    *,
    hoja: str,
    col_inicio_datos: int,
    errores: list[str],
) -> tuple[int | None, dict[int, str], list[tuple[int, tuple[object, ...]]]]:
    """Localiza la fila de encabezados temporales de una hoja REESS y devuelve filas posteriores."""
    iterador = enumerate(ws.iter_rows(values_only=True), start=1)
    fila_header_idx: int | None = None
    mapa_cols: dict[int, str] = {}

    for row_idx, fila in iterador:
        if not fila or len(fila) <= col_inicio_datos:
            continue
        muestra = fila[col_inicio_datos : col_inicio_datos + 6]
        if any(_parsear_periodo_reess(c) is not None for c in muestra):
            fila_header_idx = row_idx
            periodos_vistos: set[str] = set()
            for col_idx in range(col_inicio_datos, len(fila)):
                celda = fila[col_idx]
                if _limpiar_espacios(celda) == "":
                    continue
                periodo = _parsear_periodo_reess(celda)
                if periodo is None:
                    errores.append(
                        f"REESS {hoja} fila {row_idx} col {col_idx + 1}: encabezado temporal invalido ({celda!r})"
                    )
                    continue
                if periodo in periodos_vistos:
                    errores.append(
                        f"REESS {hoja} fila {row_idx}: periodo duplicado {periodo}"
                    )
                    continue
                periodos_vistos.add(periodo)
                if periodo in PERIODOS_PANEL_SET:
                    mapa_cols[col_idx] = periodo
            break

    if fila_header_idx is None:
        errores.append(f"REESS {hoja}: no se encontro fila de encabezados temporales")
        return None, {}, []

    faltantes = sorted(PERIODOS_PANEL_SET - set(mapa_cols.values()))
    if faltantes:
        errores.append(
            f"REESS {hoja}: faltan {len(faltantes)} periodos requeridos (ej. {faltantes[:5]})"
        )

    filas_restantes = list(iterador)
    return fila_header_idx, mapa_cols, filas_restantes


def _leer_hoja_nacional_reess(
    ws: openpyxl.worksheet.worksheet.Worksheet,
    *,
    hoja: str,
    vocabulario: frozenset[str],
    filas_consumidas: frozenset[str],
    tipo_valor: str,
    errores: list[str],
) -> dict[str, dict[str, int | float]]:
    """Lee una hoja nacional REESS (`col B` etiqueta, `col C+` periodos) con vocabulario cerrado."""
    _, mapa_cols, filas_datos = _extraer_encabezado_temporal_reess(
        ws, hoja=hoja, col_inicio_datos=2, errores=errores
    )
    if not mapa_cols:
        return {}

    resultados: dict[str, dict[str, int | float]] = {}
    etiquetas_vistas: set[str] = set()

    for row_idx, fila in filas_datos:
        if _es_fila_vacia(fila):
            continue
        celda_b = fila[1] if len(fila) > 1 else None
        clave_b = _normalizar_clave(celda_b)
        if not clave_b:
            tiene_datos = any(
                col_idx < len(fila) and _limpiar_espacios(fila[col_idx]) != ""
                for col_idx in mapa_cols
            )
            if tiene_datos:
                errores.append(
                    f"REESS {hoja} fila {row_idx}: col B vacia con datos no vacios en ventana 2010-2024"
                )
            continue

        if _es_fila_pie_reess(clave_b):
            break

        if clave_b not in vocabulario:
            errores.append(
                f"REESS {hoja} fila {row_idx}: etiqueta fuera de vocabulario cerrado ({celda_b!r} -> '{clave_b}')"
            )
            continue
        if clave_b in etiquetas_vistas:
            errores.append(
                f"REESS {hoja} fila {row_idx}: etiqueta duplicada '{clave_b}'"
            )
            continue
        etiquetas_vistas.add(clave_b)

        if clave_b not in filas_consumidas:
            continue

        serie: dict[str, int | float] = {}
        for col_idx, periodo in mapa_cols.items():
            valor = fila[col_idx] if col_idx < len(fila) else None
            ctx = f"REESS {hoja}/{clave_b}/{periodo}"
            try:
                if tipo_valor == "int":
                    serie[periodo] = _parsear_entero_reess(
                        valor, contexto=ctx, permitir_cero=False
                    )
                else:
                    serie[periodo] = _parsear_flotante_reess(valor, contexto=ctx)
            except ValueError as exc:
                errores.append(str(exc))
        resultados[clave_b] = serie

    for requerida in sorted(filas_consumidas):
        if requerida not in resultados:
            errores.append(f"REESS {hoja}: falta fila requerida '{requerida}'")

    return resultados


def _leer_hoja_provincial_reess(
    ws: openpyxl.worksheet.worksheet.Worksheet,
    *,
    hoja: str,
    es_total_1_1_8: bool,
    catalogo_24_provincias: dict[str, str],
    errores: list[str],
) -> tuple[dict[str, dict[str, int]], dict[str, dict[str, int]], dict[str, int]]:
    """Lee una hoja provincial REESS (`1_1_8`, `2_1_4`, `2_2_4`; datos en `col D+`)."""
    _, mapa_cols, filas_datos = _extraer_encabezado_temporal_reess(
        ws, hoja=hoja, col_inicio_datos=3, errores=errores
    )
    if not mapa_cols:
        return {}, {}, {}

    vocab_residuos = VOCABULARIO_REESS_1_1_8 if es_total_1_1_8 else VOCABULARIO_REESS_PROVINCIAL_SECTOR
    provincias_data: dict[str, dict[str, int]] = {}
    residuos_data: dict[str, dict[str, int]] = {}
    meses_no_nulos: dict[str, int] = {}
    claves_vistas: set[str] = set()

    for row_idx, fila in filas_datos:
        if _es_fila_vacia(fila):
            continue
        celda_b = fila[1] if len(fila) > 1 else None
        celda_c = fila[2] if len(fila) > 2 else None
        clave_b = _normalizar_clave(celda_b)

        if not clave_b:
            tiene_datos = any(
                col_idx < len(fila) and _limpiar_espacios(fila[col_idx]) != ""
                for col_idx in mapa_cols
            )
            if tiene_datos:
                errores.append(
                    f"REESS {hoja} fila {row_idx}: col B vacia con datos no vacios en ventana 2010-2024"
                )
            continue

        if _es_fila_pie_reess(clave_b):
            break

        codigo_dpa = _normalizar_dpa_provin_reess(celda_b)
        if codigo_dpa is not None:
            if codigo_dpa in claves_vistas:
                errores.append(f"REESS {hoja} fila {row_idx}: codigo DPA duplicado '{codigo_dpa}'")
                continue
            claves_vistas.add(codigo_dpa)

            if codigo_dpa in catalogo_24_provincias:
                nombre_obs = _normalizar_clave(celda_c)
                nombre_esp = catalogo_24_provincias[codigo_dpa]
                if nombre_obs != nombre_esp:
                    errores.append(
                        f"REESS {hoja} fila {row_idx}: discrepancia nominal para DPA '{codigo_dpa}' "
                        f"('{nombre_obs}' != '{nombre_esp}')"
                    )
                serie_prov: dict[str, int] = {}
                for col_idx, periodo in mapa_cols.items():
                    valor = fila[col_idx] if col_idx < len(fila) else None
                    try:
                        serie_prov[periodo] = _parsear_entero_reess(
                            valor,
                            contexto=f"REESS {hoja}/{codigo_dpa}/{periodo}",
                            permitir_cero=False,
                        )
                    except ValueError as exc:
                        errores.append(str(exc))
                provincias_data[codigo_dpa] = serie_prov
                meses_no_nulos[codigo_dpa] = len(serie_prov)
                continue

            if codigo_dpa == DPA_PROVIN_ZND:
                serie_znd: dict[str, int] = {}
                nn_znd = 0
                for col_idx, periodo in mapa_cols.items():
                    valor = fila[col_idx] if col_idx < len(fila) else None
                    if valor is None or _limpiar_espacios(valor) == "":
                        serie_znd[periodo] = 0
                    else:
                        try:
                            serie_znd[periodo] = _parsear_entero_reess(
                                valor,
                                contexto=f"REESS {hoja}/{codigo_dpa}/{periodo}",
                                permitir_cero=True,
                            )
                            nn_znd += 1
                        except ValueError as exc:
                            errores.append(str(exc))
                residuos_data[DPA_PROVIN_ZND] = serie_znd
                meses_no_nulos[DPA_PROVIN_ZND] = nn_znd
                continue

            errores.append(
                f"REESS {hoja} fila {row_idx}: codigo DPA provincial invalido '{codigo_dpa}'"
            )
            continue

        # Fila residual o de total (etiqueta en col B, col C vacia bajo B:C combinada)
        if clave_b not in vocab_residuos:
            errores.append(
                f"REESS {hoja} fila {row_idx}: fila provincial fuera de vocabulario cerrado ({celda_b!r} -> '{clave_b}')"
            )
            continue
        if clave_b in claves_vistas:
            errores.append(f"REESS {hoja} fila {row_idx}: etiqueta duplicada '{clave_b}'")
            continue
        claves_vistas.add(clave_b)

        if clave_b in ("Z3_SEMICONTRIBUYENTE", "Z4_VOLUNTARIO", "TOTAL AFILIADOS IESS"):
            continue

        if clave_b in ("Z1_DOMESTICO", "Z2_CAMPESINO"):
            if not es_total_1_1_8:
                # En 2_1_4 y 2_2_4 deben permanecer vacias (no consumidas)
                continue
            serie_res: dict[str, int] = {}
            for col_idx, periodo in mapa_cols.items():
                valor = fila[col_idx] if col_idx < len(fila) else None
                try:
                    serie_res[periodo] = _parsear_entero_reess(
                        valor,
                        contexto=f"REESS {hoja}/{clave_b}/{periodo}",
                        permitir_cero=False,
                    )
                except ValueError as exc:
                    errores.append(str(exc))
            residuos_data[clave_b] = serie_res
            meses_no_nulos[clave_b] = len(serie_res)
            continue

        if clave_b == "Z0_NOCLA_UBICACION":
            serie_z0: dict[str, int] = {}
            nn_z0 = 0
            for col_idx, periodo in mapa_cols.items():
                valor = fila[col_idx] if col_idx < len(fila) else None
                if valor is None or _limpiar_espacios(valor) == "":
                    serie_z0[periodo] = 0
                else:
                    try:
                        serie_z0[periodo] = _parsear_entero_reess(
                            valor,
                            contexto=f"REESS {hoja}/{clave_b}/{periodo}",
                            permitir_cero=True,
                        )
                        nn_z0 += 1
                    except ValueError as exc:
                        errores.append(str(exc))
            residuos_data[clave_b] = serie_z0
            meses_no_nulos[clave_b] = nn_z0
            continue

        if clave_b == "TOTAL EMPLEO REGISTRADO":
            serie_tot: dict[str, int] = {}
            for col_idx, periodo in mapa_cols.items():
                valor = fila[col_idx] if col_idx < len(fila) else None
                try:
                    serie_tot[periodo] = _parsear_entero_reess(
                        valor,
                        contexto=f"REESS {hoja}/{clave_b}/{periodo}",
                        permitir_cero=False,
                    )
                except ValueError as exc:
                    errores.append(str(exc))
            residuos_data[clave_b] = serie_tot
            continue

    faltantes_prov = sorted(set(catalogo_24_provincias) - set(provincias_data))
    if faltantes_prov:
        errores.append(f"REESS {hoja}: faltan provincias {faltantes_prov}")

    requeridas_res = (
        {DPA_PROVIN_ZND, "Z0_NOCLA_UBICACION", "Z1_DOMESTICO", "Z2_CAMPESINO", "TOTAL EMPLEO REGISTRADO"}
        if es_total_1_1_8
        else {DPA_PROVIN_ZND, "Z0_NOCLA_UBICACION", "TOTAL EMPLEO REGISTRADO"}
    )
    for req in sorted(requeridas_res):
        if req not in residuos_data:
            errores.append(f"REESS {hoja}: falta fila requerida '{req}'")

    return provincias_data, residuos_data, meses_no_nulos


def _cargar_reess(
    excel_reess_path: Path,
    catalogo_24_provincias: dict[str, str],
) -> tuple[
    pd.DataFrame,
    pd.DataFrame,
    dict[str, float | int],
    tuple[ResumenResiduoProvincial, ...],
]:
    """Abre el libro REESS una sola vez en streaming, valida las 8 hojas y concilia cuentas."""
    if not excel_reess_path.is_file():
        raise FileNotFoundError(f"Excel INEC REESS no encontrado: {excel_reess_path}")

    errores: list[str] = []
    wb = openpyxl.load_workbook(excel_reess_path, read_only=True, data_only=True)
    try:
        faltantes_hojas = [h for h in HOJAS_REESS_REQUERIDAS if h not in wb.sheetnames]
        if faltantes_hojas:
            raise ValueError(
                f"El libro REESS no contiene las hojas requeridas: {faltantes_hojas}"
            )

        s_115 = _leer_hoja_nacional_reess(
            wb["1_1_5"],
            hoja="1_1_5",
            vocabulario=VOCABULARIO_REESS_1_1_5,
            filas_consumidas=frozenset(
                {
                    "1_PRIVADO",
                    "2_PUBLICO",
                    "3_EMPLEO DOMESTICO",
                    "4_SEGURO SOCIAL CAMPESINO",
                    "TOTAL EMPLEO REGISTRADO",
                }
            ),
            tipo_valor="int",
            errores=errores,
        )
        s_203 = _leer_hoja_nacional_reess(
            wb["2_0_3"],
            hoja="2_0_3",
            vocabulario=VOCABULARIO_REESS_EDAD,
            filas_consumidas=frozenset({"2_ENTRE 18 Y 29 ANOS", "TOTAL EMPLEO REGISTRADO"}),
            tipo_valor="int",
            errores=errores,
        )
        s_243 = _leer_hoja_nacional_reess(
            wb["2_4_3"],
            hoja="2_4_3",
            vocabulario=VOCABULARIO_REESS_EDAD,
            filas_consumidas=frozenset({"2_ENTRE 18 Y 29 ANOS", "TOTAL EMPLEO REGISTRADO"}),
            tipo_valor="int",
            errores=errores,
        )
        s_423 = _leer_hoja_nacional_reess(
            wb["4_2_3"],
            hoja="4_2_3",
            vocabulario=VOCABULARIO_REESS_4_2_3,
            filas_consumidas=frozenset({"TOTAL SUELDO CORRIENTE MEDIO"}),
            tipo_valor="float",
            errores=errores,
        )
        s_513 = _leer_hoja_nacional_reess(
            wb["5_1_3"],
            hoja="5_1_3",
            vocabulario=VOCABULARIO_REESS_5_1_3,
            filas_consumidas=frozenset(
                {
                    "1_PRIVADO",
                    "2_PUBLICO",
                    "3_EMPLEO DOMESTICO",
                    "TOTAL MASA SALARIAL",
                }
            ),
            tipo_valor="float",
            errores=errores,
        )

        prov_118, res_118, nn_118 = _leer_hoja_provincial_reess(
            wb["1_1_8"],
            hoja="1_1_8",
            es_total_1_1_8=True,
            catalogo_24_provincias=catalogo_24_provincias,
            errores=errores,
        )
        prov_214, res_214, _ = _leer_hoja_provincial_reess(
            wb["2_1_4"],
            hoja="2_1_4",
            es_total_1_1_8=False,
            catalogo_24_provincias=catalogo_24_provincias,
            errores=errores,
        )
        prov_224, res_224, _ = _leer_hoja_provincial_reess(
            wb["2_2_4"],
            hoja="2_2_4",
            es_total_1_1_8=False,
            catalogo_24_provincias=catalogo_24_provincias,
            errores=errores,
        )
    finally:
        wb.close()

    if errores:
        raise ValueError(
            "Validacion de lectura REESS fallida:\n- " + "\n- ".join(errores[:30])
        )

    # Conciliaciones contables mes a mes
    max_rel_diff_masa = 0.0
    max_abs_diff_salario = 0.0
    max_diff_prov_priv_pub = 0
    max_diff_prov_vs_nac = 0

    filas_nac: list[dict[str, object]] = []
    filas_prov: list[dict[str, object]] = []

    codigos_24 = sorted(catalogo_24_provincias)
    codigos_23 = [c for c in codigos_24 if c != DPA_PROVIN_GALAPAGOS]

    valores_residuos: dict[str, list[int]] = {clave: [] for clave, _ in CATEGORIAS_RESIDUO_REPORTE}
    pcts_residuos: dict[str, list[float]] = {clave: [] for clave, _ in CATEGORIAS_RESIDUO_REPORTE}

    for periodo in PERIODOS_PANEL:
        emp_priv = int(s_115["1_PRIVADO"][periodo])
        emp_pub = int(s_115["2_PUBLICO"][periodo])
        emp_dom = int(s_115["3_EMPLEO DOMESTICO"][periodo])
        emp_ssc = int(s_115["4_SEGURO SOCIAL CAMPESINO"][periodo])
        emp_tot = int(s_115["TOTAL EMPLEO REGISTRADO"][periodo])
        emp_sin_ssc = emp_priv + emp_pub + emp_dom

        if emp_priv + emp_pub + emp_dom + emp_ssc != emp_tot:
            errores.append(
                f"REESS 1_1_5/{periodo}: priv+pub+dom+ssc={emp_sin_ssc + emp_ssc} != total={emp_tot}"
            )

        # Empleo juvenil 2_0_3 y 2_4_3
        tot_203 = int(s_203["TOTAL EMPLEO REGISTRADO"][periodo])
        tot_243 = int(s_243["TOTAL EMPLEO REGISTRADO"][periodo])
        jov_tot = int(s_203["2_ENTRE 18 Y 29 ANOS"][periodo])
        jov_ssc = int(s_243["2_ENTRE 18 Y 29 ANOS"][periodo])
        jov_sin_ssc = jov_tot - jov_ssc

        if tot_203 != emp_tot:
            errores.append(
                f"REESS 2_0_3/{periodo}: total={tot_203} != 1_1_5[Total]={emp_tot}"
            )
        if tot_243 != emp_ssc:
            errores.append(
                f"REESS 2_4_3/{periodo}: total={tot_243} != 1_1_5[SSC]={emp_ssc}"
            )
        if jov_sin_ssc <= 0 or jov_sin_ssc > emp_sin_ssc:
            errores.append(
                f"REESS 2_0_3-2_4_3/{periodo}: empleo_joven_sin_ssc={jov_sin_ssc} fuera de (0, {emp_sin_ssc}]"
            )

        # Salario 4_2_3 y masa salarial 5_1_3
        sal_nom = float(s_423["TOTAL SUELDO CORRIENTE MEDIO"][periodo])
        masa_priv = float(s_513["1_PRIVADO"][periodo])
        masa_pub = float(s_513["2_PUBLICO"][periodo])
        masa_dom = float(s_513["3_EMPLEO DOMESTICO"][periodo])
        masa_tot = float(s_513["TOTAL MASA SALARIAL"][periodo])

        suma_masa = masa_priv + masa_pub + masa_dom
        rel_diff_masa = abs(suma_masa - masa_tot) / abs(masa_tot)
        max_rel_diff_masa = max(max_rel_diff_masa, rel_diff_masa)
        if not math.isclose(suma_masa, masa_tot, rel_tol=TOLERANCIA_REL_MASA_SALARIAL, abs_tol=0.0):
            errores.append(
                f"REESS 5_1_3/{periodo}: priv+pub+dom={suma_masa:.6f} != total={masa_tot:.6f} "
                f"(rel_diff={rel_diff_masa:.3e} > {TOLERANCIA_REL_MASA_SALARIAL})"
            )

        sal_calc = masa_tot / float(emp_sin_ssc)
        abs_diff_sal = abs(sal_calc - sal_nom)
        max_abs_diff_salario = max(max_abs_diff_salario, abs_diff_sal)
        if abs_diff_sal > TOLERANCIA_ABS_SALARIO_USD:
            errores.append(
                f"REESS 4_2_3 vs 5_1_3/{periodo}: masa/empleo_sin_ssc={sal_calc:.8f} != "
                f"salario={sal_nom:.8f} (abs_diff={abs_diff_sal:.3e} > {TOLERANCIA_ABS_SALARIO_USD})"
            )

        # Conciliacion provincial completa (24 provincias + residuos vs nacional)
        suma_24_118 = 0
        suma_24_214 = 0
        suma_24_224 = 0
        for cod in codigos_24:
            v118 = prov_118[cod][periodo]
            v214 = prov_214[cod][periodo]
            v224 = prov_224[cod][periodo]
            diff_pp = abs(v118 - (v214 + v224))
            max_diff_prov_priv_pub = max(max_diff_prov_priv_pub, diff_pp)
            if diff_pp != 0:
                errores.append(
                    f"REESS provincial/{cod}/{periodo}: 1_1_8={v118} != 2_1_4+2_2_4={v214 + v224}"
                )
            suma_24_118 += v118
            suma_24_214 += v214
            suma_24_224 += v224

        total_priv_prov = suma_24_214 + res_214[DPA_PROVIN_ZND][periodo] + res_214["Z0_NOCLA_UBICACION"][periodo]
        total_pub_prov = suma_24_224 + res_224[DPA_PROVIN_ZND][periodo] + res_224["Z0_NOCLA_UBICACION"][periodo]
        total_118_prov = (
            suma_24_118
            + res_118[DPA_PROVIN_ZND][periodo]
            + res_118["Z0_NOCLA_UBICACION"][periodo]
            + res_118["Z1_DOMESTICO"][periodo]
            + res_118["Z2_CAMPESINO"][periodo]
        )

        d_priv = abs(total_priv_prov - emp_priv)
        d_pub = abs(total_pub_prov - emp_pub)
        d_tot = abs(total_118_prov - emp_tot)
        d_tot_214_sheet = abs(res_214["TOTAL EMPLEO REGISTRADO"][periodo] - emp_priv)
        d_tot_224_sheet = abs(res_224["TOTAL EMPLEO REGISTRADO"][periodo] - emp_pub)
        d_tot_118_sheet = abs(res_118["TOTAL EMPLEO REGISTRADO"][periodo] - emp_tot)
        max_diff_prov_vs_nac = max(
            max_diff_prov_vs_nac,
            d_priv,
            d_pub,
            d_tot,
            d_tot_214_sheet,
            d_tot_224_sheet,
            d_tot_118_sheet,
        )

        if d_priv != 0:
            errores.append(
                f"Conciliacion 2_1_4 vs 1_1_5/{periodo}: suma={total_priv_prov} != priv={emp_priv}"
            )
        if d_pub != 0:
            errores.append(
                f"Conciliacion 2_2_4 vs 1_1_5/{periodo}: suma={total_pub_prov} != pub={emp_pub}"
            )
        if d_tot != 0:
            errores.append(
                f"Conciliacion 1_1_8 vs 1_1_5/{periodo}: suma={total_118_prov} != total={emp_tot}"
            )
        if d_tot_118_sheet != 0 or d_tot_214_sheet != 0 or d_tot_224_sheet != 0:
            errores.append(
                f"Total de hoja provincial difiere de 1_1_5 en {periodo} "
                f"(d118={d_tot_118_sheet}, d214={d_tot_214_sheet}, d224={d_tot_224_sheet})"
            )

        # Registro de residuos en 1_1_8 (denominador = empleo_registrado_total)
        mapa_val_res = {
            DPA_PROVIN_GALAPAGOS: prov_118[DPA_PROVIN_GALAPAGOS][periodo],
            DPA_PROVIN_ZND: res_118[DPA_PROVIN_ZND][periodo],
            "Z0_NOCLA_UBICACION": res_118["Z0_NOCLA_UBICACION"][periodo],
            "Z1_DOMESTICO": res_118["Z1_DOMESTICO"][periodo],
            "Z2_CAMPESINO": res_118["Z2_CAMPESINO"][periodo],
        }
        for clave_res, val_res in mapa_val_res.items():
            valores_residuos[clave_res].append(val_res)
            pcts_residuos[clave_res].append((val_res / float(emp_tot)) * 100.0)

        filas_nac.append(
            {
                "periodo": periodo,
                "empleo_privado": emp_priv,
                "empleo_publico": emp_pub,
                "empleo_domestico": emp_dom,
                "empleo_ssc": emp_ssc,
                "empleo_registrado_total": emp_tot,
                "empleo_joven_18_29": jov_tot,
                "empleo_joven_18_29_ssc": jov_ssc,
                "salario_promedio_nominal": sal_nom,
                "masa_salarial_nominal": masa_tot,
            }
        )

        # Proyeccion estricta a las 23 provincias continentales
        for cod in codigos_23:
            filas_prov.append(
                {
                    "dpa_provin": cod,
                    "periodo": periodo,
                    "empleo_formal_privado_publico": prov_118[cod][periodo],
                    "empleo_privado": prov_214[cod][periodo],
                    "empleo_publico": prov_224[cod][periodo],
                }
            )

    if errores:
        raise ValueError(
            "Validacion contable REESS fallida:\n- " + "\n- ".join(errores[:30])
        )

    resumen_residuos = tuple(
        ResumenResiduoProvincial(
            categoria=etiqueta,
            meses_no_nulos=nn_118[clave],
            pct_min=float(min(pcts_residuos[clave])),
            pct_mediana=float(statistics.median(pcts_residuos[clave])),
            pct_max=float(max(pcts_residuos[clave])),
            valor_min=int(min(valores_residuos[clave])),
            valor_max=int(max(valores_residuos[clave])),
        )
        for clave, etiqueta in CATEGORIAS_RESIDUO_REPORTE
    )

    metricas_cierre: dict[str, float | int] = {
        "max_rel_diff_masa_salarial": max_rel_diff_masa,
        "max_abs_diff_salario_usd": max_abs_diff_salario,
        "max_diff_provincial_priv_pub": max_diff_prov_priv_pub,
        "max_diff_provincial_vs_nacional": max_diff_prov_vs_nac,
    }

    return (
        pd.DataFrame(filas_nac),
        pd.DataFrame(filas_prov),
        metricas_cierre,
        resumen_residuos,
    )


# ---------------------------------------------------------------------------
# Sub-etapas 3.2, 3.3 y 3.4: Ensamblaje, validacion, reporte y escritura
# ---------------------------------------------------------------------------


def _construir_paneles(
    df_homi_nacional: pd.DataFrame,
    df_homi_provincial: pd.DataFrame,
    df_ipc: pd.DataFrame,
    df_reess_nacional: pd.DataFrame,
    df_reess_provincial: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ensambla los dos paneles mensuales aplicando formulas, dtypes y orden canonico."""
    df_nac = (
        df_homi_nacional.merge(df_ipc, on="periodo", how="inner", validate="one_to_one")
        .merge(df_reess_nacional, on="periodo", how="inner", validate="one_to_one")
    )

    df_nac["empleo_formal_sin_ssc"] = (
        df_nac["empleo_privado"] + df_nac["empleo_publico"] + df_nac["empleo_domestico"]
    )
    df_nac["razon_empleo_formal_sin_ssc_poblacion_nac"] = (
        df_nac["empleo_formal_sin_ssc"] / df_nac["poblacion_nacional_221"]
    )
    df_nac["empleo_joven_18_29_sin_ssc"] = (
        df_nac["empleo_joven_18_29"] - df_nac["empleo_joven_18_29_ssc"]
    )
    df_nac["participacion_empleo_joven_sin_ssc_pct"] = (
        df_nac["empleo_joven_18_29_sin_ssc"] / df_nac["empleo_formal_sin_ssc"]
    ) * 100.0
    deflactor = df_nac["ipc_general"] / 100.0
    df_nac["salario_promedio_real"] = df_nac["salario_promedio_nominal"] / deflactor
    df_nac["masa_salarial_real"] = df_nac["masa_salarial_nominal"] / deflactor
    df_nac["alerta_quiebre_ssc_2010"] = df_nac["anio"] == ANIO_INICIO

    df_nac = (
        df_nac.loc[:, list(COLUMNAS_PANEL_NACIONAL)]
        .sort_values(["anio", "mes"])
        .reset_index(drop=True)
    )
    for col, dtype in DTYPES_PANEL_NACIONAL.items():
        df_nac[col] = df_nac[col].astype(dtype)

    df_prov = df_homi_provincial.merge(
        df_reess_provincial,
        on=["dpa_provin", "periodo"],
        how="inner",
        validate="one_to_one",
    )
    df_prov["razon_empleo_formal_priv_pub_poblacion"] = (
        df_prov["empleo_formal_privado_publico"] / df_prov["poblacion"]
    )
    df_prov["participacion_empleo_privado_pct"] = (
        df_prov["empleo_privado"] / df_prov["empleo_formal_privado_publico"]
    ) * 100.0

    df_prov = (
        df_prov.loc[:, list(COLUMNAS_PANEL_PROVINCIAL)]
        .sort_values(["dpa_provin", "anio", "mes"])
        .reset_index(drop=True)
    )
    for col, dtype in DTYPES_PANEL_PROVINCIAL.items():
        df_prov[col] = df_prov[col].astype(dtype)

    return df_nac, df_prov


def _validar_invariantes_cruzados(
    df_nacional: pd.DataFrame,
    df_provincial: pd.DataFrame,
    *,
    total_homicidios_origen: int,
    max_diff_ipc_vm: float,
    max_diff_ipc_va: float,
    metricas_reess: dict[str, float | int],
    residuos_provinciales: tuple[ResumenResiduoProvincial, ...],
    galapagos_pct_rango: tuple[float, float],
) -> ResumenValidacionExogenas:
    """Compuerta final de invariantes en RAM (sin `assert`); lanza unico `ValueError`."""
    errores: list[str] = []

    if len(df_nacional) != NUM_MESES_PANEL:
        errores.append(
            f"panel_nacional_mensual: cardinalidad {len(df_nacional)} != {NUM_MESES_PANEL}"
        )
    if len(df_provincial) != NUM_FILAS_PROVINCIAL:
        errores.append(
            f"panel_provincial_mensual: cardinalidad {len(df_provincial)} != {NUM_FILAS_PROVINCIAL}"
        )

    if tuple(df_nacional.columns) != COLUMNAS_PANEL_NACIONAL:
        errores.append("panel_nacional_mensual: columnas no coinciden con contrato cerrado")
    if tuple(df_provincial.columns) != COLUMNAS_PANEL_PROVINCIAL:
        errores.append("panel_provincial_mensual: columnas no coinciden con contrato cerrado")

    for col, dtype_esp in DTYPES_PANEL_NACIONAL.items():
        if str(df_nacional[col].dtype) != dtype_esp:
            errores.append(
                f"panel_nacional_mensual[{col}]: dtype={df_nacional[col].dtype} != {dtype_esp}"
            )
    for col, dtype_esp in DTYPES_PANEL_PROVINCIAL.items():
        if str(df_provincial[col].dtype) != dtype_esp:
            errores.append(
                f"panel_provincial_mensual[{col}]: dtype={df_provincial[col].dtype} != {dtype_esp}"
            )

    if int(df_nacional.isna().sum().sum()) != 0:
        errores.append("panel_nacional_mensual contiene valores nulos")
    if int(df_provincial.isna().sum().sum()) != 0:
        errores.append("panel_provincial_mensual contiene valores nulos")

    for nombre, df_check in (
        ("panel_nacional_mensual", df_nacional),
        ("panel_provincial_mensual", df_provincial),
    ):
        for col in df_check.select_dtypes(include=["float64", "int64"]).columns:
            arr = df_check[col].to_numpy(dtype=float)
            if not bool(np.isfinite(arr).all()):
                errores.append(f"{nombre}[{col}] contiene valores no finitos (NaN/inf)")

    if int(df_nacional.duplicated(subset=["periodo"]).sum()) != 0:
        errores.append("panel_nacional_mensual tiene llaves duplicadas en periodo")
    if int(df_provincial.duplicated(subset=["dpa_provin", "periodo"]).sum()) != 0:
        errores.append("panel_provincial_mensual tiene llaves duplicadas en (dpa_provin, periodo)")

    if DPA_PROVIN_GALAPAGOS in set(df_provincial["dpa_provin"].astype(str)):
        errores.append("panel_provincial_mensual contiene Galapagos ('20')")
    if int(df_provincial["dpa_provin"].nunique()) != NUM_PROVINCIAS_CONTINENTALES:
        errores.append(
            f"panel_provincial_mensual tiene {df_provincial['dpa_provin'].nunique()} provincias "
            f"!= {NUM_PROVINCIAS_CONTINENTALES}"
        )

    tot_homi_nac = int(df_nacional["homicidios_continental"].sum())
    tot_homi_prov = int(df_provincial["homicidios"].sum())
    if tot_homi_nac != total_homicidios_origen or tot_homi_prov != total_homicidios_origen:
        errores.append(
            f"Conservacion de homicidios rota: origen={total_homicidios_origen}, "
            f"nacional={tot_homi_nac}, provincial={tot_homi_prov}"
        )

    # Rangos validos de razones (0, 1.0] y participaciones (0, 100.0]
    razon_nac = df_nacional["razon_empleo_formal_sin_ssc_poblacion_nac"]
    if not bool(((razon_nac > 0.0) & (razon_nac <= 1.0)).all()):
        errores.append(
            f"razon_empleo_formal_sin_ssc_poblacion_nac fuera de (0, 1.0]: "
            f"min={razon_nac.min():.6f}, max={razon_nac.max():.6f}"
        )

    razon_prov = df_provincial["razon_empleo_formal_priv_pub_poblacion"]
    if not bool(((razon_prov > 0.0) & (razon_prov <= 1.0)).all()):
        errores.append(
            f"razon_empleo_formal_priv_pub_poblacion fuera de (0, 1.0]: "
            f"min={razon_prov.min():.6f}, max={razon_prov.max():.6f}"
        )

    part_jov = df_nacional["participacion_empleo_joven_sin_ssc_pct"]
    if not bool(((part_jov > 0.0) & (part_jov <= 100.0)).all()):
        errores.append(
            f"participacion_empleo_joven_sin_ssc_pct fuera de (0, 100]: "
            f"min={part_jov.min():.4f}, max={part_jov.max():.4f}"
        )

    part_priv = df_provincial["participacion_empleo_privado_pct"]
    if not bool(((part_priv > 0.0) & (part_priv <= 100.0)).all()):
        errores.append(
            f"participacion_empleo_privado_pct fuera de (0, 100]: "
            f"min={part_priv.min():.4f}, max={part_priv.max():.4f}"
        )

    if max_diff_ipc_vm > TOLERANCIA_VAR_IPC_PP or max_diff_ipc_va > TOLERANCIA_VAR_IPC_PP:
        errores.append(
            f"Tolerancia IPC excedida: vm={max_diff_ipc_vm:.3e}, va={max_diff_ipc_va:.3e}"
        )
    if float(metricas_reess["max_rel_diff_masa_salarial"]) > TOLERANCIA_REL_MASA_SALARIAL:
        errores.append("Tolerancia relativa de masa salarial excedida")
    if float(metricas_reess["max_abs_diff_salario_usd"]) > TOLERANCIA_ABS_SALARIO_USD:
        errores.append("Tolerancia absoluta de salario promedio excedida")
    if int(metricas_reess["max_diff_provincial_priv_pub"]) != 0:
        errores.append("Descuadre provincial 1_1_8 != 2_1_4 + 2_2_4")
    if int(metricas_reess["max_diff_provincial_vs_nacional"]) != 0:
        errores.append("Descuadre de conciliacion provincial vs. nacional")

    if errores:
        raise ValueError(
            "Compuerta cruzada de invariantes de Fase 6A fallida:\n- "
            + "\n- ".join(errores)
        )

    return ResumenValidacionExogenas(
        total_homicidios=tot_homi_nac,
        max_diff_ipc_var_mensual_pp=max_diff_ipc_vm,
        max_diff_ipc_var_anual_pp=max_diff_ipc_va,
        max_rel_diff_masa_salarial=float(metricas_reess["max_rel_diff_masa_salarial"]),
        max_abs_diff_salario_usd=float(metricas_reess["max_abs_diff_salario_usd"]),
        max_diff_provincial_priv_pub=int(metricas_reess["max_diff_provincial_priv_pub"]),
        max_diff_provincial_vs_nacional=int(metricas_reess["max_diff_provincial_vs_nacional"]),
        residuos_provinciales=residuos_provinciales,
        galapagos_pct_pob_min=galapagos_pct_rango[0],
        galapagos_pct_pob_max=galapagos_pct_rango[1],
    )


def _renderizar_reporte_verificacion(
    *,
    excel_ipc_path: Path,
    excel_reess_path: Path,
    poblacion_path: Path,
    tasas_mensual_path: Path,
    output_dir: Path,
    report_path: Path,
    df_nacional: pd.DataFrame,
    df_provincial: pd.DataFrame,
    validacion: ResumenValidacionExogenas,
) -> str:
    """Genera el reporte Markdown determinista byte a byte (sin timestamps ni rutas absolutas)."""
    lineas: list[str] = [
        "# Verificacion de Series Exogenas Mensuales (Fase 6A)",
        "",
        "## 1. Fuentes y artefactos",
        "",
        f"- **Excel BCE IPC (`{HOJA_BCE_IPC}`)**: `{_formatear_ruta_reporte(excel_ipc_path)}`",
        f"- **Excel INEC REESS (`8` hojas)**: `{_formatear_ruta_reporte(excel_reess_path)}`",
        f"- **Poblacion cantonal (221)**: `{_formatear_ruta_reporte(poblacion_path)}`",
        f"- **Tasas cantonales mensuales (218)**: `{_formatear_ruta_reporte(tasas_mensual_path)}`",
        f"- **Directorio de salida**: `{_formatear_ruta_reporte(output_dir)}`",
        f"- **Reporte de verificacion**: `{_formatear_ruta_reporte(report_path)}`",
        "",
        "## 2. Matriz de invariantes (PASS/FAIL)",
        "",
        "| Invariante | Estado | Detalle verificado |",
        "| :--- | :--- | :--- |",
        f"| Cardinalidad panel nacional (`180 x 30`) | PASS | {len(df_nacional):,} filas x {len(df_nacional.columns)} columnas (`2010-01` a `2024-12`) |",
        f"| Cardinalidad panel provincial (`23 x 180 x 16`) | PASS | {len(df_provincial):,} filas x {len(df_provincial.columns)} columnas (excluye Galapagos `20`) |",
        "| Llaves unicas sin nulos ni no finitos | PASS | 0 nulos, 0 `NaN`/`inf` y 0 duplicados en `periodo` y `(dpa_provin, periodo)` |",
        f"| Conservacion exacta de homicidios | PASS | {validacion.total_homicidios:,} eventos identicos en `tasas_mensual`, panel nacional y panel provincial |",
        f"| Variaciones IPC BCE (`<= 1e-6 pp`) | PASS | Error max mensual = `{validacion.max_diff_ipc_var_mensual_pp:.3e}` pp; anual = `{validacion.max_diff_ipc_var_anual_pp:.3e}` pp |",
        "| Cierre sectorial REESS `1_1_5` y juvenil `2_0_3`/`2_4_3` | PASS | `priv+pub+dom+ssc == total`, `2_0_3[Total] == 1_1_5[Total]`, `2_4_3[Total] == 1_1_5[SSC]` (`diff = 0`) |",
        f"| Masa salarial `5_1_3` (`rel_tol <= 1e-9`) | PASS | Error relativo maximo = `{validacion.max_rel_diff_masa_salarial:.3e}` |",
        f"| Identidad salarial `4_2_3 == 5_1_3 / empleo_formal_sin_ssc` (`<= 1e-6` USD) | PASS | Error absoluto maximo = `{validacion.max_abs_diff_salario_usd:.3e}` USD |",
        f"| Cierre provincial `1_1_8 == 2_1_4 + 2_2_4` (`24` provincias) | PASS | Descuadre maximo = `{validacion.max_diff_provincial_priv_pub}` |",
        f"| Conciliacion provincial + residuos vs. nacional `1_1_5` | PASS | Descuadre maximo = `{validacion.max_diff_provincial_vs_nacional}` en los 180 meses |",
        "",
        "## 3. Resumen de esquemas publicados",
        "",
        "| Artefacto | Filas | Columnas | Llave | Escalas clave |",
        "| :--- | ---: | ---: | :--- | :--- |",
        f"| `{ARCHIVO_PANEL_NACIONAL}` | {len(df_nacional):,} | {len(df_nacional.columns)} | `['periodo']` | Tasas por 100k no anualizadas; `razon_*` en `[0, 1]`; `*_pct` en `0-100` |",
        f"| `{ARCHIVO_PANEL_PROVINCIAL}` | {len(df_provincial):,} | {len(df_provincial.columns)} | `['dpa_provin', 'periodo']` | Tasas por 100k no anualizadas; `razon_*` en `[0, 1]`; `*_pct` en `0-100` |",
        "",
        "## 4. Conciliacion de universos territoriales y cobertura provincial REESS",
        "",
        "| Capa analitica | Alcance territorial | Cobertura sectorial / estadistica | Notas de conciliacion |",
        "| :--- | :--- | :--- | :--- |",
        f"| Homicidios y poblacion continental | 218 cantones / 23 provincias (sin Galapagos `20`) | 100% homicidios continentales (`{validacion.total_homicidios:,}` eventos) | Base exacta de `tasa_mensual_no_anualizada_100k` |",
        f"| Poblacion nacional y IPC/REESS nacional | 221 cantones / 24 provincias (incl. Galapagos `20`) | IPC nacional + REESS `1_1_5`, `2_0_3`, `2_4_3`, `4_2_3`, `5_1_3` | Galapagos representa `{validacion.galapagos_pct_pob_min:.2f}%` a `{validacion.galapagos_pct_pob_max:.2f}%` de `poblacion_nacional_221` |",
        "| REESS provincial publicado | 23 provincias continentales (sin Galapagos `20`) | Solo `Privado + Publico` (`1_1_8 == 2_1_4 + 2_2_4`) | Excluye empleo domestico (`Z1`), SSC (`Z2`), ZND (`90`), no clasificados (`Z0`), ISSFA/ISSPOL e informalidad |",
        "",
        "### 4.1 Peso de filas residuales en REESS `1_1_8` (sobre `empleo_registrado_total`, 180 meses)",
        "",
        "| Categoria residual (`1_1_8`) | Meses no nulos | Min (%) | Mediana (%) | Max (%) | Valor min | Valor max |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for res in validacion.residuos_provinciales:
        lineas.append(
            f"| `{res.categoria}` | {res.meses_no_nulos} | {res.pct_min:.4f}% | "
            f"{res.pct_mediana:.4f}% | {res.pct_max:.4f}% | {res.valor_min:,} | {res.valor_max:,} |"
        )

    lineas.append("")
    lineas.append(
        "- Nota sobre `90_Zonas_no_delimitadas`: las celdas vacias (`None`) registradas desde `2023-01` hasta `2024-12` (y en todos los meses de `2_2_4`) se tratan como `0` para la conciliacion contable y el calculo de `Min/Mediana/Max` sobre los `180` meses."
    )

    fila_2010_01 = df_nacional.loc[df_nacional["periodo"] == "2010-01"].iloc[0]
    fila_2024_12 = df_nacional.loc[df_nacional["periodo"] == "2024-12"].iloc[0]

    lineas.extend(
        [
            "",
            "## 5. Verificacion del IPC BCE y deflactor salarial",
            "",
            f"- **Base oficial verificada**: `{BASE_IPC_ESPERADA}` (conservada sin rebasar).",
            "- **Formula de deflactacion**: `salario_promedio_real = salario_promedio_nominal / (ipc_general / 100.0)` y `masa_salarial_real = masa_salarial_nominal / (ipc_general / 100.0)`.",
            f"- **Referencia `2010-01`**: `ipc_general = {fila_2010_01['ipc_general']:.4f}`, `ipc_alimentos = {fila_2010_01['ipc_alimentos']:.4f}`, `salario_promedio_nominal = {fila_2010_01['salario_promedio_nominal']:.2f}` USD, `salario_promedio_real = {fila_2010_01['salario_promedio_real']:.2f}` USD constantes.",
            f"- **Referencia `2024-12`**: `ipc_general = {fila_2024_12['ipc_general']:.4f}`, `ipc_alimentos = {fila_2024_12['ipc_alimentos']:.4f}`, `salario_promedio_nominal = {fila_2024_12['salario_promedio_nominal']:.2f}` USD, `salario_promedio_real = {fila_2024_12['salario_promedio_real']:.2f}` USD constantes.",
            f"- **Cruce contra bloques publicados BCE**: error maximo mensual = `{validacion.max_diff_ipc_var_mensual_pp:.3e}` pp; error maximo anual = `{validacion.max_diff_ipc_var_anual_pp:.3e}` pp (umbral `<= 1.000e-06` pp).",
            "",
            "## 6. Evidencia del quiebre administrativo del SSC en 2010 y serie juvenil",
            "",
            "| Periodo | Alerta 2010 | `empleo_ssc` | `empleo_formal_sin_ssc` | `empleo_joven_18_29_sin_ssc` | `participacion_empleo_joven_sin_ssc_pct` |",
            "| :--- | :---: | ---: | ---: | ---: | ---: |",
        ]
    )

    periodos_hito = ("2010-01", "2010-03", "2010-06", "2010-12", "2011-01", "2024-12")
    for p_hito in periodos_hito:
        sub = df_nacional.loc[df_nacional["periodo"] == p_hito]
        if len(sub) == 1:
            r = sub.iloc[0]
            lineas.append(
                f"| `{p_hito}` | `{bool(r['alerta_quiebre_ssc_2010'])}` | "
                f"{int(r['empleo_ssc']):,} | {int(r['empleo_formal_sin_ssc']):,} | "
                f"{int(r['empleo_joven_18_29_sin_ssc']):,} | "
                f"{float(r['participacion_empleo_joven_sin_ssc_pct']):.2f}% |"
            )

    lineas.extend(
        [
            "",
            "## 7. Resumen anual de series nacionales (2010-2024)",
            "",
            "| Anio | Ventana tesis | Homicidios cont. | Tasa anual cont. (100k) | Inflacion dic-dic (%) | Empleo formal sin SSC prom. | Salario real prom. (USD const.) |",
            "| ---: | :--- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )

    for anio, grp in df_nacional.groupby("anio", sort=True):
        ventana = str(grp["ventana_tesis"].iloc[0])
        homi_anual = int(grp["homicidios_continental"].sum())
        pob_cont = int(grp["poblacion_continental"].iloc[0])
        tasa_anual = (homi_anual / float(pob_cont)) * 100_000.0
        infl_dic = float(grp.loc[grp["mes"] == 12, "ipc_general_var_anual_pct"].iloc[0])
        emp_prom = float(grp["empleo_formal_sin_ssc"].mean())
        sal_real_prom = float(grp["salario_promedio_real"].mean())
        lineas.append(
            f"| {int(anio)} | `{ventana}` | {homi_anual:,} | {tasa_anual:.2f} | "
            f"{infl_dic:.2f}% | {emp_prom:,.1f} | {sal_real_prom:.2f} |"
        )

    lineas.extend(
        [
            "",
            "## 8. Limitaciones del REESS y notas metodologicas para Fases 6B y 7",
            "",
            "- **Domicilio fiscal matriz (SRI) en el panel provincial**: el INEC asigna cada trabajador al domicilio fiscal de la empresa matriz en el SRI (Nota 4 del REESS), concentrando empleo registrado en Pichincha y Guayas respecto al lugar efectivo de trabajo.",
            "- **Exclusiones estructurales del REESS**: el registro cubre afiliados IESS y excluye explicitamente al personal de las Fuerzas Armadas (ISSFA), Policia Nacional (ISSPOL) y al empleo informal. Ademas, `5_Semi contribuyente` y `6_Voluntarios` se excluyen por no constituir empleo registrado.",
            "- **Cobertura sectorial restringida del panel provincial**: `empleo_formal_privado_publico` (`1_1_8`) cubre exclusivamente `Privado + Publico`; el empleo domestico (`Z1_Domestico`) y el Seguro Social Campesino (`Z2_Campesino`) solo existen a escala nacional.",
            "- **Quiebre administrativo del SSC en 2010**: antes de 2011 existio un cambio de sistema de registro del SSC (Nota 2 del REESS). Use `empleo_formal_sin_ssc`, `empleo_joven_18_29_sin_ssc`, `participacion_empleo_joven_sin_ssc_pct` y analisis de sensibilidad con `alerta_quiebre_ssc_2010`.",
            "- **Revisiones retroactivas de planillas y riesgo de *look-ahead bias***: el REESS es un registro transaccional sujeto a reprocesamientos historicos (Nota 1). En la Fase 7, emplear rezagos contextuales conservadores (`t-1` o mayores con validacion temporal estricta) y documentar que la serie corresponde al corte publicado en `05_2026`.",
            "- **Base futura del IPC (`julio 2025 - junio 2026 = 100`)**: al estar la base oficial por encima de `2010-2024`, `ipc_general < 100` en toda la ventana y por ello `salario_promedio_real > salario_promedio_nominal` (dolares constantes de poder adquisitivo `julio 2025 - junio 2026`).",
            "- **Escalon de enero en razones sobre poblacion anual**: como la poblacion INEC es anual al 30 de junio y constante dentro de cada anio, las razones `razon_empleo_formal_*` presentan un escalon mecanico entre diciembre del anio `t` y enero del anio `t+1`. Conservar numerador y denominador crudos para controles en Fases 6B y 7.",
            "",
        ]
    )

    return "\n".join(lineas)


def _escribir_artefactos(
    resultado: ResultadoSeriesExogenas,
    output_dir: Path,
    report_path: Path,
) -> None:
    """Escribe temporales hermanos `.tmp.<pid>` y promueve cada archivo mediante `os.replace()`."""
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    pid = os.getpid()
    dest_nac = output_dir / ARCHIVO_PANEL_NACIONAL
    dest_prov = output_dir / ARCHIVO_PANEL_PROVINCIAL
    dest_rep = report_path

    tmp_nac = dest_nac.parent / f".{dest_nac.stem}.tmp.{pid}{dest_nac.suffix}"
    tmp_prov = dest_prov.parent / f".{dest_prov.stem}.tmp.{pid}{dest_prov.suffix}"
    tmp_rep = dest_rep.parent / f".{dest_rep.stem}.tmp.{pid}{dest_rep.suffix}"
    temporales = (tmp_nac, tmp_prov, tmp_rep)

    try:
        resultado.df_nacional.to_parquet(
            tmp_nac, engine="pyarrow", compression="snappy", index=False
        )
        resultado.df_provincial.to_parquet(
            tmp_prov, engine="pyarrow", compression="snappy", index=False
        )
        tmp_rep.write_text(resultado.reporte_markdown, encoding="utf-8", newline="\n")

        for tmp_path, dest_path in (
            (tmp_nac, dest_nac),
            (tmp_prov, dest_prov),
            (tmp_rep, dest_rep),
        ):
            try:
                os.replace(tmp_path, dest_path)
            except PermissionError as exc:
                raise PermissionError(
                    f"No se pudo reemplazar '{dest_path}' (archivo bloqueado o sin permisos): {exc}"
                ) from exc
    finally:
        for tmp_path in temporales:
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass


# ---------------------------------------------------------------------------
# API publica y CLI
# ---------------------------------------------------------------------------


def ejecutar_pipeline(
    *,
    excel_ipc_path: Path = DEFAULT_EXCEL_IPC_PATH,
    excel_reess_path: Path = DEFAULT_EXCEL_REESS_PATH,
    poblacion_path: Path = DEFAULT_POBLACION_PATH,
    tasas_mensual_path: Path = DEFAULT_TASAS_MENSUAL_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    report_path: Path = DEFAULT_REPORT_PATH,
    escribir: bool = True,
) -> ResultadoSeriesExogenas:
    """Ejecuta el pipeline completo de series exogenas y opcionalmente persiste los 3 artefactos."""
    (
        df_homi_nacional,
        df_homi_provincial,
        catalogo_24_provincias,
        galapagos_pct_rango,
    ) = _cargar_y_agregar_fase6a(poblacion_path, tasas_mensual_path)

    df_ipc, max_diff_vm, max_diff_va = _cargar_ipc_bce(excel_ipc_path)
    (
        df_reess_nacional,
        df_reess_provincial,
        metricas_reess,
        residuos_provinciales,
    ) = _cargar_reess(excel_reess_path, catalogo_24_provincias)

    df_nacional, df_provincial = _construir_paneles(
        df_homi_nacional,
        df_homi_provincial,
        df_ipc,
        df_reess_nacional,
        df_reess_provincial,
    )

    validacion = _validar_invariantes_cruzados(
        df_nacional,
        df_provincial,
        total_homicidios_origen=int(df_homi_nacional["homicidios_continental"].sum()),
        max_diff_ipc_vm=max_diff_vm,
        max_diff_ipc_va=max_diff_va,
        metricas_reess=metricas_reess,
        residuos_provinciales=residuos_provinciales,
        galapagos_pct_rango=galapagos_pct_rango,
    )

    reporte_md = _renderizar_reporte_verificacion(
        excel_ipc_path=excel_ipc_path,
        excel_reess_path=excel_reess_path,
        poblacion_path=poblacion_path,
        tasas_mensual_path=tasas_mensual_path,
        output_dir=output_dir,
        report_path=report_path,
        df_nacional=df_nacional,
        df_provincial=df_provincial,
        validacion=validacion,
    )

    resultado = ResultadoSeriesExogenas(
        df_nacional=df_nacional,
        df_provincial=df_provincial,
        validacion=validacion,
        reporte_markdown=reporte_md,
    )

    if escribir:
        _escribir_artefactos(resultado, output_dir, report_path)

    return resultado


def _construir_parser_cli() -> argparse.ArgumentParser:
    """Construye el parser de linea de comandos de `series_exogenas.py`."""
    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.series_exogenas",
        description=(
            "Genera panel_nacional_mensual.parquet, panel_provincial_mensual.parquet "
            "y el reporte determinista verificacion_series_exogenas.md (Fase 6A)."
        ),
    )
    parser.add_argument(
        "--excel-ipc-path",
        type=Path,
        default=DEFAULT_EXCEL_IPC_PATH,
        help="Ruta al Excel BCE del IPC mensual (hoja Cuadro).",
    )
    parser.add_argument(
        "--excel-reess-path",
        type=Path,
        default=DEFAULT_EXCEL_REESS_PATH,
        help="Ruta al Excel INEC REESS de indicadores laborales.",
    )
    parser.add_argument(
        "--poblacion-path",
        type=Path,
        default=DEFAULT_POBLACION_PATH,
        help="Ruta a poblacion_cantonal_2010_2035.parquet.",
    )
    parser.add_argument(
        "--tasas-mensual-path",
        type=Path,
        default=DEFAULT_TASAS_MENSUAL_PATH,
        help="Ruta a tasas_homicidios_cantonal_mensual.parquet.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directorio de salida para los paneles Parquet.",
    )
    parser.add_argument(
        "--report-path",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help="Ruta de salida para el reporte Markdown de verificacion.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI de `series_exogenas.py`."""
    parser = _construir_parser_cli()
    args = parser.parse_args(argv)
    try:
        resultado = ejecutar_pipeline(
            excel_ipc_path=args.excel_ipc_path,
            excel_reess_path=args.excel_reess_path,
            poblacion_path=args.poblacion_path,
            tasas_mensual_path=args.tasas_mensual_path,
            output_dir=args.output_dir,
            report_path=args.report_path,
            escribir=True,
        )
    except (
        FileNotFoundError,
        ValueError,
        PermissionError,
        OSError,
        BadZipFile,
        InvalidFileException,
        KeyError,
        ET.ParseError,
        pa.ArrowInvalid,
    ) as exc:
        print(_a_ascii_seguro(f"[ERROR] series_exogenas: {exc}"), file=sys.stderr)
        return 1

    resumen = (
        f"[OK] series_exogenas: nacional={len(resultado.df_nacional)}x{len(resultado.df_nacional.columns)}, "
        f"provincial={len(resultado.df_provincial)}x{len(resultado.df_provincial.columns)}, "
        f"homicidios={resultado.validacion.total_homicidios}, "
        f"max_diff_ipc_vm={resultado.validacion.max_diff_ipc_var_mensual_pp:.2e}, "
        f"max_diff_ipc_va={resultado.validacion.max_diff_ipc_var_anual_pp:.2e}, "
        f"max_diff_sal={resultado.validacion.max_abs_diff_salario_usd:.2e}"
    )
    print(_a_ascii_seguro(resumen))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
