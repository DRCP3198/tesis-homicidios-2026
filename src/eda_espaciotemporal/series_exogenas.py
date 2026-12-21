"""Construccion verificada de paneles mensuales de series exogenas (Fase 6A).

¿Qué hace este archivo explicado en sencillo?
---------------------------------------------
Imagina que ya tienes lista tu tabla de homicidios y población cantonal (gracias a
`unidades_espaciales.py`), pero ahora quieres explicarle a tus futuros modelos estadísticos
cómo estaba la economía del Ecuador cada mes entre enero 2010 y diciembre 2024 (180 meses):
  - ¿Subieron los precios de la vida y de los alimentos? -> Excel del **BCE** (Banco Central
    del Ecuador) con el **IPC** (Índice de Precios al Consumidor, o sea inflación).
  - ¿Cuánta gente tenía empleo formal privado, público, doméstico, campesino o juvenil, y
    cuánto ganaba en promedio? -> Excel del **INEC** con el **REESS** (Registro Estadístico
    de Empleo en la Seguridad Social, basado en afiliados al IESS).

Este script actúa como un "economista y auditor contable automático":
  1. Lee los 2 Excel crudos en modo solo lectura y "streaming" (fila por fila, sin saturar
     la memoria RAM) y lee los 2 Parquets de `unidades_espaciales.py`.
  2. Comprueba cuentas contables estrictas mes por mes (por ejemplo: que la suma de
     privado + público + doméstico + campesino cuadre al centavo/persona con el total; que
     la inflación publicada por el BCE coincida con nuestra fórmula; que la suma de las 24
     provincias + residuos cuadre con el total nacional).
  3. Construye **DOS paneles separados** para evitar la **pseudorreplicación** (un error
     estadístico grave que ocurriría si pegaras el mismo IPC o salario nacional repetido 23
     veces en cada provincia, fingiendo tener 23 datos distintos cuando solo hay 1):
       - `panel_nacional_mensual.parquet`: 180 filas (meses 2010-01..2024-12) × 30 columnas
         (homicidios, población, IPC general/alimentos, empleo total/sectorial/juvenil,
         salarios nominales y reales deflactados con el IPC).
       - `panel_provincial_mensual.parquet`: 23 provincias continentales × 180 meses =
         4,140 filas × 16 columnas (solo variables que SÍ existen con detalle provincial:
         homicidios, población, tasa, empleo privado y empleo público).
  4. Revisa TODAS las reglas matemáticas en RAM antes de tocar el disco y escribe ambos
     Parquets + un reporte Markdown **determinista byte a byte** (`verificacion_series_exogenas.md`:
     si lo corres 2 veces con los mismos datos, sale idéntico hasta el último carácter).
"""

# -------------------------------------------------------------------------
# IMPORTACIONES (las "cajas de herramientas" que traemos para no programar todo de cero)
# -------------------------------------------------------------------------
# `from __future__ import annotations`: los dobles guiones bajos `__` ("dunders", de
# "double underscore") marcan utilidades internas de Python. Esta línea pospone la lectura
# de las anotaciones de tipo (ej. `Path | None` o `-> ResultadoSeriesExogenas`) para evitar
# errores de orden entre clases y funciones.
from __future__ import annotations

# ── Librería estándar de Python (ya viene con Python, sin instalar nada extra) ──
import argparse  # `arg` (argumento) + `parse` (analizar): lee los flags `--opcion` escritos en la terminal.
from dataclasses import dataclass  # `@dataclass`: etiqueta para crear "cajas de datos" ordenadas y limpias.
from datetime import date, datetime  # Tipos oficiales de Python para fechas (`2024-01-01`) y fecha+hora (Excel a veces guarda cabeceras de mes como fecha real).
import math  # Funciones matemáticas básicas (`math.isnan`, `math.isfinite`, `math.isclose` para comparar decimales con margen de redondeo).
import os  # `os` = Operating System: lo usamos para `os.getpid()` (ID del proceso) y `os.replace()` (guardar archivos de forma atómica/segura).
from pathlib import Path  # `Path` (ruta): maneja carpetas y archivos de forma segura en Windows (`\`) y Linux (`/`).
import re  # `re` = Regular Expressions (expresiones regulares): buscador avanzado de patrones de texto (ej. `"ene.-09"` o `"01"`).
import statistics  # Estadística básica sin dependencias (`statistics.median` para calcular la mediana de los residuos provinciales).
import sys  # `sys` = System: lo usamos para imprimir errores en `sys.stderr` (canal de errores de la consola).
from types import MappingProxyType  # Envoltorio que convierte un diccionario (`dict`) en SOLO LECTURA (nadie puede alterarlo por accidente).
import unicodedata  # Tabla Unicode: permite quitar tildes y volver texto a ASCII seguro para consolas Windows `cp1252`.
import xml.etree.ElementTree as ET  # Lector XML estándar: como un `.xlsx` por dentro es un `.zip` lleno de archivos XML, importamos `ET` para atrapar `ET.ParseError` si un Excel está dañado.
from zipfile import BadZipFile  # Error que lanza Python si intentas abrir como `.xlsx` un archivo que NO es un ZIP válido (está corrupto).

# ── Librerías de terceros (instaladas en `.venv` desde `requirements.txt`) ──
import numpy as np  # `NumPy` (Numerical Python): cálculos rápidos con vectores/matrices numéricas (`np.where`, `np.isfinite`, `np.nan`).
import openpyxl  # `open` + `py` + `xl` (Excel): lee archivos `.xlsx` en modo streaming (`read_only=True`) sin abrir Microsoft Excel.
from openpyxl.utils.exceptions import InvalidFileException  # Error de `openpyxl` si le entregas un archivo con extensión o formato inválido.
import pandas as pd  # Librería principal para tablas de datos (`DataFrame`, parecido a hojas de cálculo potentes en memoria RAM).
import pyarrow as pa  # Motor rápido en C++ usado por `pandas` para leer y escribir archivos `.parquet` recordando los tipos exactos de cada columna.

# ── Importaciones propias de nuestro proyecto (SOLO LECTURA de `unidades_espaciales.py` y `config.py`) ──
# Reutilizamos exactamente las mismas constantes de años, cantones y columnas de Etapa 2
# para garantizar que Etapa 2 y Etapa 3 hablen exactamente el mismo idioma.
from src.eda_espaciotemporal.unidades_espaciales import (
    ANIO_FIN_ESTIMACION,  # `2022`: corte oficial INEC (`<=2022` = `"estimacion"`, `>=2023` = `"proyeccion"`).
    ANIO_FIN_POBLACION,  # `2035`: último año del Parquet de población cantonal.
    ANIO_FIN_TASAS,  # `2024`: último año de nuestra ventana de homicidios/tasas.
    ANIO_FIN_VENTANA_PLAN,  # `2023`: corte del Plan de Tesis (`<=2023` = `"plan_2010_2023"`, `2024` = `"extension_2024"`).
    ANIO_INICIO_POBLACION,  # `2010`: primer año de población y homicidios.
    ARCHIVO_POBLACION,  # Nombre del Parquet `"poblacion_cantonal_2010_2035.parquet"`.
    ARCHIVO_TASAS_MENSUAL,  # Nombre del Parquet `"tasas_homicidios_cantonal_mensual.parquet"`.
    COLUMNAS_POBLACION,  # Tupla cerrada con el orden exacto de columnas de `poblacion_cantonal`.
    COLUMNAS_TASAS_MENSUAL,  # Tupla cerrada con el orden exacto de columnas de `tasas_mensual`.
    DEFAULT_OUTPUT_DIR,  # Carpeta `data/processed/fase6a/` donde viven las entradas de Etapa 2 y salidas de Etapa 3.
    DPA_PROVIN_GALAPAGOS,  # `"20"`: código provincial oficial de Galápagos (excluido del universo continental).
    DPA_PROVIN_ZND,  # `"90"`: código histórico de las Zonas No Delimitadas en el REESS.
    NUM_CANTONES_CONTINENTALES,  # `218`: los 221 cantones menos los 3 de Galápagos.
    NUM_CANTONES_GALAPAGOS,  # `3`: San Cristóbal, Isabela y Santa Cruz.
    NUM_CANTONES_TOTALES,  # `221`: total oficial de cantones de Ecuador.
    NUM_PROVINCIAS_ESPERADAS,  # `24`: 23 provincias continentales + 1 insular (Galápagos).
)
from src.ingesta.config import (
    ARCHIVO_EXCEL_IPC_FASE6A,
    ARCHIVO_EXCEL_REESS_FASE6A,
    NOMBRE_EXCEL_IPC_FASE6A,
    NOMBRE_EXCEL_REESS_FASE6A,
    NOMBRE_PANEL_NACIONAL_FASE6A,
    NOMBRE_PANEL_PROVINCIAL_FASE6A,
    PROJECT_ROOT,
    SALIDA_REPORTE_SERIES_EXOGENAS,
)
from src.utils.texto import normalizar_texto  # Función de Fase 2: quita tildes, pasa `Ñ` -> `N` y pone todo en MAYÚSCULAS limpias.

# ---------------------------------------------------------------------------
# Rutas por defecto y nombres de artefactos (centralizados en config.py)
# ---------------------------------------------------------------------------
# Nombres exactos de los 2 libros Excel crudos (también los importa `ejecutar_fase6a.py`
# para deducir rutas en cascada sin duplicar texto).
NOMBRE_EXCEL_IPC = NOMBRE_EXCEL_IPC_FASE6A  # Libro del Banco Central del Ecuador (IPC).
NOMBRE_EXCEL_REESS = NOMBRE_EXCEL_REESS_FASE6A  # Libro del INEC (REESS: empleo/salarios).

# Rutas por omisión (`DEFAULT` = usadas si el usuario no pasa flags distintos en consola).
DEFAULT_EXCEL_IPC_PATH = ARCHIVO_EXCEL_IPC_FASE6A
DEFAULT_EXCEL_REESS_PATH = ARCHIVO_EXCEL_REESS_FASE6A
DEFAULT_POBLACION_PATH = DEFAULT_OUTPUT_DIR / ARCHIVO_POBLACION
DEFAULT_TASAS_MENSUAL_PATH = DEFAULT_OUTPUT_DIR / ARCHIVO_TASAS_MENSUAL
DEFAULT_REPORT_PATH = SALIDA_REPORTE_SERIES_EXOGENAS

# Nombres exactos de los 2 Parquets de salida que crea este script en `output_dir`:
ARCHIVO_PANEL_NACIONAL = NOMBRE_PANEL_NACIONAL_FASE6A
ARCHIVO_PANEL_PROVINCIAL = NOMBRE_PANEL_PROVINCIAL_FASE6A

# ---------------------------------------------------------------------------
# Constantes temporales, cardinalidades y tolerancias
# ---------------------------------------------------------------------------
# ¿Por qué necesitamos el año `2009` (`ANIO_REZAGO_IPC`) si el estudio empieza en `2010`?
# Porque para calcular la variación ANUAL (interanual) del IPC de `2010-01` (enero 2010),
# necesitas dividirlo contra `2009-01` (enero 2009, 12 meses atrás). Y para la variación
# MENSUAL de `2010-01`, necesitas `2009-12` (diciembre 2009, 1 mes atrás).
ANIO_REZAGO_IPC = 2009
ANIO_INICIO = ANIO_INICIO_POBLACION  # 2010 (primer año de los paneles finales).
ANIO_FIN = ANIO_FIN_TASAS  # 2024 (último año de los paneles finales).
NUM_MESES_PANEL = (ANIO_FIN - ANIO_INICIO + 1) * 12  # 15 años * 12 meses = 180 meses exactos.
NUM_MESES_INDICE_IPC = (ANIO_FIN - ANIO_REZAGO_IPC + 1) * 12  # 16 años (2009..2024) * 12 = 192 meses.
NUM_PROVINCIAS_CONTINENTALES = NUM_PROVINCIAS_ESPERADAS - 1  # 24 - 1 (Galápagos) = 23 provincias.
NUM_FILAS_PROVINCIAL = NUM_PROVINCIAS_CONTINENTALES * NUM_MESES_PANEL  # 23 * 180 = 4,140 filas exactas.

# Generamos la lista fija (tupla ordenada) de los 180 meses `"2010-01"`, `"2010-02"`, ..., `"2024-12"`.
# `{anio:04d}` formatea un entero con 4 dígitos; `{mes:02d}` agrega cero a la izquierda (`1` -> `"01"`).
PERIODOS_PANEL: tuple[str, ...] = tuple(
    f"{anio:04d}-{mes:02d}"
    for anio in range(ANIO_INICIO, ANIO_FIN + 1)
    for mes in range(1, 13)
)
# `frozenset` ("conjunto congelado"): misma lista de 180 periodos, pero en formato bolsa
# inmutable que permite preguntar `periodo in PERIODOS_PANEL_SET` o hacer restas de conjuntos
# (`esperados - observados`) instantáneamente.
PERIODOS_PANEL_SET: frozenset[str] = frozenset(PERIODOS_PANEL)
# Igual que arriba, pero cubriendo los 192 meses desde `2009-01` hasta `2024-12` para el índice IPC.
PERIODOS_IPC_INDICE: tuple[str, ...] = tuple(
    f"{anio:04d}-{mes:02d}"
    for anio in range(ANIO_REZAGO_IPC, ANIO_FIN + 1)
    for mes in range(1, 13)
)
PERIODOS_IPC_INDICE_SET: frozenset[str] = frozenset(PERIODOS_IPC_INDICE)

HOJA_BCE_IPC = "Cuadro"  # Pestaña exacta del libro del BCE donde están los datos del IPC.
# Año base oficial del IPC publicado por el BCE: en esa canasta base el índice promedio vale `100`.
# Si algún día el BCE cambia el año base, nuestra validación lo detecta y avisa al instante.
BASE_IPC_ESPERADA = "JULIO 2025-JUNIO 2026=100"
# Tolerancias numéricas en notación científica para absorber redondeos minúsculos de computadora:
# - `1e-6` = `0.000001` puntos porcentuales (1 millonésima) al comparar nuestra variación IPC vs BCE.
# - `1e-9` = `0.000000001` (diferencia relativa máxima al sumar masas salariales de millones de USD).
# - `1e-6` = `0.000001` dólares (1 millonésima de USD) al comparar `masa_salarial / empleo` vs salario publicado.
TOLERANCIA_VAR_IPC_PP = 1e-6
TOLERANCIA_REL_MASA_SALARIAL = 1e-9
TOLERANCIA_ABS_SALARIO_USD = 1e-6

# Las 8 pestañas ("hojas") exactas del Excel REESS que leemos (5 nacionales + 3 provinciales):
#   Nacionales: `1_1_5` (empleo por sector), `2_0_3` (edad total), `2_4_3` (edad SSC),
#               `4_2_3` (salario promedio), `5_1_3` (masa salarial).
#   Provinciales: `1_1_8` (empleo privado+público), `2_1_4` (solo privado), `2_2_4` (solo público).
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
# "Esquema cerrado" significa que la tabla de salida DEBE tener exactamente estas columnas,
# con estos nombres exactos y en este mismo orden (ni una más ni una menos).

# Contrato de las 30 columnas de `panel_nacional_mensual.parquet` (180 filas):
COLUMNAS_PANEL_NACIONAL: tuple[str, ...] = (
    "anio",  # Año calendario entero (`2010`..`2024`).
    "mes",  # Mes calendario entero (`1`..`12`).
    "periodo",  # Etiqueta textual ordenada `"YYYY-MM"` (ej. `"2010-01"`).
    "homicidios_continental",  # Suma de homicidios de los 218 cantones continentales en ese mes.
    "poblacion_continental",  # Suma de población de los 218 cantones continentales en ese año.
    "tasa_mensual_no_anualizada_100k",  # `(homicidios_continental / poblacion_continental) * 100,000` (NO multiplicada por 12).
    "poblacion_nacional_221",  # Población de TODOS los 221 cantones (incluyendo Galápagos), usada como denominador correcto del empleo nacional REESS.
    "ipc_general",  # Índice general de precios al consumidor (base `JULIO 2025-JUNIO 2026 = 100`).
    "ipc_general_var_mensual_pct",  # Inflación mensual general en %: `(IPC_t / IPC_{t-1} - 1) * 100`.
    "ipc_general_var_anual_pct",  # Inflación interanual general en %: `(IPC_t / IPC_{t-12} - 1) * 100`.
    "ipc_alimentos",  # Índice de precios del rubro "Alimentos y bebidas no alcohólicas".
    "ipc_alimentos_var_mensual_pct",  # Variación mensual (%) del IPC de alimentos.
    "ipc_alimentos_var_anual_pct",  # Variación interanual (%) del IPC de alimentos.
    "empleo_privado",  # Plazas registradas en el sector privado (hoja REESS `1_1_5`).
    "empleo_publico",  # Plazas registradas en el sector público (hoja REESS `1_1_5`).
    "empleo_domestico",  # Plazas registradas de trabajo doméstico (hoja REESS `1_1_5`).
    "empleo_ssc",  # Plazas del Seguro Social Campesino (`SSC`, hoja REESS `1_1_5`).
    "empleo_registrado_total",  # Total exacto `privado + publico + domestico + ssc`.
    "empleo_formal_sin_ssc",  # Empleo asalariado `privado + publico + domestico` (sin SSC, que es la base salarial real y evita el quiebre de 2010 del SSC).
    "razon_empleo_formal_sin_ssc_poblacion_nac",  # Fracción `empleo_formal_sin_ssc / poblacion_nacional_221` (en escala `0..1`, proxy de formalidad laboral).
    "empleo_joven_18_29",  # Afiliados de 18 a 29 años en empleo registrado total (hoja `2_0_3`).
    "empleo_joven_18_29_sin_ssc",  # Jóvenes de 18 a 29 años excluyendo SSC (`2_0_3 - 2_4_3`).
    "participacion_empleo_joven_sin_ssc_pct",  # Porcentaje de empleo formal (sin SSC) ocupado por jóvenes 18–29 años (`0..100`).
    "salario_promedio_nominal",  # Sueldo corriente medio mensual en dólares nominales de ese mes (hoja `4_2_3`).
    "salario_promedio_real",  # Salario deflactado a dólares de poder adquisitivo constante: `salario_nominal / (ipc_general / 100)`.
    "masa_salarial_nominal",  # Suma total de sueldos mensuales pagados en dólares corrientes (hoja `5_1_3`).
    "masa_salarial_real",  # Masa salarial deflactada con `ipc_general / 100` (elimina el efecto de la inflación).
    "tipo_serie_poblacion",  # `"estimacion"` (`2010..2022`) o `"proyeccion"` (`2023..2024`).
    "ventana_tesis",  # `"plan_2010_2023"` o `"extension_2024"`.
    "alerta_quiebre_ssc_2010",  # `True` solo en el año `2010` (marca el salto administrativo del Seguro Social Campesino en 2010-01..2010-12).
)

# Contrato de las 16 columnas de `panel_provincial_mensual.parquet` (23 provincias × 180 meses = 4,140 filas):
COLUMNAS_PANEL_PROVINCIAL: tuple[str, ...] = (
    "dpa_provin",  # Código oficial INEC de provincia de 2 dígitos (`"01"`..`"24"`, sin `"20"` Galápagos).
    "provincia",  # Nombre normalizado de provincia en MAYÚSCULAS sin tildes (para cruces exactos).
    "provincia_etiqueta",  # Nombre legible con tildes (ej. `"Manabí"`, para gráficas/tablas).
    "anio",  # Año calendario (`2010`..`2024`).
    "mes",  # Mes calendario (`1`..`12`).
    "periodo",  # Etiqueta `"YYYY-MM"`.
    "homicidios",  # Suma mensual de homicidios de todos los cantones de esa provincia.
    "poblacion",  # Población anual total de esa provincia.
    "tasa_mensual_no_anualizada_100k",  # `(homicidios / poblacion) * 100,000`.
    "empleo_formal_privado_publico",  # Plazas formales provinciales privado + público (hoja REESS `1_1_8`).
    "empleo_privado",  # Plazas privadas provinciales (hoja REESS `2_1_4`).
    "empleo_publico",  # Plazas públicas provinciales (hoja REESS `2_2_4`).
    "razon_empleo_formal_priv_pub_poblacion",  # Fracción `empleo_formal_privado_publico / poblacion` (escala `0..1`).
    "participacion_empleo_privado_pct",  # Porcentaje del empleo formal provincial que corresponde al sector privado (`0..100`).
    "tipo_serie_poblacion",  # `"estimacion"` o `"proyeccion"`.
    "ventana_tesis",  # `"plan_2010_2023"` o `"extension_2024"`.
)

# Contratos de tipos de dato (`dtype` = "data type"): aseguran que cada columna se guarde en
# Parquet con el tipo exacto (`int64` = entero 64 bits, `float64` = decimal alta precisión,
# `string` = texto limpio, `bool` = Verdadero/Falso). Envueltos en `MappingProxyType` (solo lectura).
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
# Traductor de abreviaturas de meses en español (incluye variantes de septiembre:
# `"sep"`, `"set"`, `"sept"`) a su número de mes (`1`..`12`).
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

# Expresiones regulares (`re.compile`, "patrones de búsqueda precompilados"):
# Explicación de símbolos clave:
#   `^` = inicio exacto del texto | `$` = fin exacto del texto | `\d` = un dígito `0..9`
#   `+` = uno o más | `?` = opcional (0 o 1 vez) | `\s+` = uno o más espacios
#   `(...)` = grupo capturado para extraer un pedazo | `(?:...)` = grupo solo para agrupar
# - `REGEX_DECIMAL_BCE`: acepta signo opcional `+`/`-`, dígitos, y parte decimal opcional con
#   punto `.` o coma `,` (ej. `"98,45"`, `"-0,12"`, `"100"`). Rechaza basura como `"1.234,56"`, `"N/D"`, `"-"`.
REGEX_DECIMAL_BCE = re.compile(r"^[+-]?\d+(?:[.,]\d+)?$")
# - `REGEX_PERIODO_BCE`: mes abreviado + espacio + año de 4 dígitos (ej. `"ene 2010"`).
REGEX_PERIODO_BCE = re.compile(
    r"^(ene|feb|mar|abr|may|jun|jul|ago|sep|set|sept|oct|nov|dic)\s+(\d{4})$"
)
# - `REGEX_PERIODO_REESS`: mes abreviado + punto opcional `\.?` + guion `-` + año de 2 o 4 dígitos (ej. `"ene.-09"` o `"ene-2009"`).
REGEX_PERIODO_REESS = re.compile(
    r"^(ene|feb|mar|abr|may|jun|jul|ago|sep|set|sept|oct|nov|dic)\.?-(\d{2}|\d{4})$"
)
# - `REGEX_DPA_PROVIN`: exactamente 2 dígitos seguidos (ej. `"01"`..`"24"`, `"90"`).
REGEX_DPA_PROVIN = re.compile(r"^\d{2}$")

# Textos "ancla" normalizados (en MAYÚSCULAS sin tildes) que identifican cada sección dentro
# de la hoja `Cuadro` del Excel del BCE (así no dependemos de números de fila fijos por si
# el BCE inserta filas arriba en una versión futura):
BCE_BLOQUE_INDICE = "UNIDAD: INDICE"
BCE_BLOQUE_PORCENTAJE = "UNIDAD: PORCENTAJE"
BCE_SUBBLOQUE_VAR_MENSUAL = "VARIACION MENSUAL DEL INDICE DE PRECIOS AL CONSUMIDOR"
BCE_SUBBLOQUE_VAR_ANUAL = "VARIACION ANUAL DEL INDICE DE PRECIOS AL CONSUMIDOR"
BCE_SUBBLOQUE_VAR_ACUMULADA = "VARIACION ACUMULADA DEL INDICE DE PRECIOS AL CONSUMIDOR"
BCE_SERIE_GENERAL = "INDICE GENERAL - IPC"
BCE_SERIE_ALIMENTOS = "ALIMENTOS Y BEBIDAS NO ALCOHOLICAS"

# Mapeo de las 2 series del BCE que nos interesan hacia sus alias cortos internos:
BCE_SERIES_REQUERIDAS: MappingProxyType[str, str] = MappingProxyType(
    {
        BCE_SERIE_GENERAL: "general",
        BCE_SERIE_ALIMENTOS: "alimentos",
    }
)

# Vocabularios cerrados ("listas blancas") de etiquetas permitidas en cada hoja del REESS.
# ¿Por qué listas cerradas? Si el INEC en una futura actualización cambia un nombre o agrega
# una categoría nueva desconocida, el script NO la ignora en silencio: lanza un error claro
# para que revisemos el cambio en lugar de corromper los totales sin darnos cuenta.
VOCABULARIO_REESS_1_1_5: frozenset[str] = frozenset(
    {
        "1_PRIVADO",
        "2_PUBLICO",
        "3_EMPLEO DOMESTICO",
        "4_SEGURO SOCIAL CAMPESINO",
        "TOTAL EMPLEO REGISTRADO",
        "5_SEMI CONTRIBUYENTE",  # Permitida en la hoja (afiliados IESS no asalariados), no consumida.
        "6_VOLUNTARIOS",  # Permitida en la hoja, no consumida.
        "TOTAL AFILIADOS IESS",  # Permitida en la hoja, no consumida.
    }
)

# Vocabulario de grupos de edad (compartido por hojas `2_0_3` total y `2_4_3` solo SSC):
VOCABULARIO_REESS_EDAD: frozenset[str] = frozenset(
    {
        "0_MENOR A 15 ANOS",
        "1_ENTRE 15 Y 17 ANOS",
        "2_ENTRE 18 Y 29 ANOS",  # Esta es la franja juvenil que extraemos para el panel nacional.
        "3_ENTRE 30 Y 44 ANOS",
        "4_ENTRE 45 Y 64 ANOS",
        "5_65 ANOS Y MAS",
        "TOTAL EMPLEO REGISTRADO",
    }
)

# Vocabulario de la hoja `4_2_3` (sueldo corriente medio mensual en USD):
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

# Vocabulario de la hoja `5_1_3` (masa salarial total mensual en USD):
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

# Filas especiales (no provinciales / residuales) permitidas al pie de las hojas provinciales REESS:
VOCABULARIO_REESS_PROVINCIAL_BASE: frozenset[str] = frozenset(
    {
        "Z0_NOCLA_UBICACION",  # Empleos sin ubicación provincial clasificada.
        "Z1_DOMESTICO",  # Empleo doméstico (en el REESS NO se desagrega por provincia; aparece aquí junto).
        "Z2_CAMPESINO",  # Seguro Social Campesino (tampoco se desagrega por provincia en `1_1_8`).
        "Z3_SEMICONTRIBUYENTE",
        "Z4_VOLUNTARIO",
        "TOTAL EMPLEO REGISTRADO",
    }
)

# El operador `|` entre dos `frozenset` hace la UNIÓN de conjuntos (agrega `"TOTAL AFILIADOS IESS"`).
VOCABULARIO_REESS_1_1_8: frozenset[str] = VOCABULARIO_REESS_PROVINCIAL_BASE | frozenset(
    {"TOTAL AFILIADOS IESS"}
)

VOCABULARIO_REESS_PROVINCIAL_SECTOR: frozenset[str] = VOCABULARIO_REESS_PROVINCIAL_BASE

# Las 5 categorías "residuales" (lo que NO entra en las 23 provincias continentales) que
# auditamos y documentamos transparentemente en el reporte Markdown (`clave_interna`, `etiqueta_bonita`):
CATEGORIAS_RESIDUO_REPORTE: tuple[tuple[str, str], ...] = (
    (DPA_PROVIN_GALAPAGOS, "20_Galapagos"),
    (DPA_PROVIN_ZND, "90_Zonas_no_delimitadas"),
    ("Z0_NOCLA_UBICACION", "Z0_Nocla_ubicacion"),
    ("Z1_DOMESTICO", "Z1_Domestico"),
    ("Z2_CAMPESINO", "Z2_Campesino"),
)


# ---------------------------------------------------------------------------
# Estructuras inmutables de resultado y validacion ("cajas selladas")
# ---------------------------------------------------------------------------
# Cada `@dataclass(frozen=True)` crea un molde de datos inmutable (de solo lectura una vez
# construido) para transportar resultados entre funciones sin usar diccionarios sueltos.


@dataclass(frozen=True)
class ResumenResiduoProvincial:
    """Peso porcentual y rango absoluto de una fila residual en REESS `1_1_8`.

    Resume cuánto pesa cada categoría que queda fuera de las 23 provincias continentales
    (Galápagos, Zonas No Delimitadas, sin ubicación, empleo doméstico y campesino) respecto
    al empleo registrado nacional total, a lo largo de los 180 meses.
    """

    categoria: str  # Etiqueta legible (ej. `"20_Galapagos"` o `"Z2_Campesino"`).
    meses_no_nulos: int  # En cuántos de los 180 meses esa fila trajo número (no vino vacía).
    pct_min: float  # Porcentaje mínimo sobre el empleo registrado total en los 180 meses.
    pct_mediana: float  # Porcentaje mediano (el valor justo a la mitad al ordenar los 180 meses).
    pct_max: float  # Porcentaje máximo sobre el empleo registrado total.
    valor_min: int  # Menor número de empleos registrados en un mes.
    valor_max: int  # Mayor número de empleos registrados en un mes.


@dataclass(frozen=True)
class ResumenValidacionExogenas:
    """Metricas verificadas por la compuerta de invariantes de Fase 6A.

    Es la "boleta de calificaciones" que demuestra con números exactos que todas las
    conciliaciones entre homicidios, población, BCE (IPC) e INEC (REESS) cuadraron dentro
    de tolerancia antes de escribir archivos en el disco.
    """

    total_homicidios: int  # Suma total de homicidios continentales (debe coincidir entre ambos paneles: `38,565` en datos reales).
    max_diff_ipc_var_mensual_pp: float  # Mayor diferencia absoluta (en puntos porcentuales) entre nuestra variación mensual IPC y la publicada por el BCE.
    max_diff_ipc_var_anual_pp: float  # Mayor diferencia absoluta (en puntos porcentuales) en variación interanual IPC vs BCE.
    max_rel_diff_masa_salarial: float  # Mayor diferencia relativa entre `priv + pub + dom` y `TOTAL MASA SALARIAL` (`5_1_3`).
    max_abs_diff_salario_usd: float  # Mayor diferencia absoluta en dólares entre `masa / empleo_sin_ssc` y `salario_promedio_nominal` (`4_2_3`).
    max_diff_provincial_priv_pub: int  # Mayor descuadre entero entre hoja `1_1_8` y `2_1_4 + 2_2_4` en las 24 provincias (debe ser `0`).
    max_diff_provincial_vs_nacional: int  # Mayor descuadre entero al sumar 24 provincias + residuos contra el total nacional `1_1_5` (debe ser `0`).
    residuos_provinciales: tuple[ResumenResiduoProvincial, ...]  # Tupla con el resumen de las 5 categorías residuales.
    galapagos_pct_pob_min: float  # Porcentaje mínimo que representa la población de Galápagos sobre los 221 cantones (`~0.16%`).
    galapagos_pct_pob_max: float  # Porcentaje máximo que representa la población de Galápagos (`~0.17%`).


@dataclass(frozen=True)
class ResultadoSeriesExogenas:
    """Salida en memoria del pipeline de series exogenas.

    Empaqueta todo lo que produjo `ejecutar_pipeline(...)` ya verificado: las dos tablas
    (`DataFrame`), la boleta de validación y el texto completo del reporte Markdown.
    """

    df_nacional: pd.DataFrame  # Tabla final nacional (180 filas × 30 columnas).
    df_provincial: pd.DataFrame  # Tabla final provincial continental (4,140 filas × 16 columnas).
    validacion: ResumenValidacionExogenas  # Métricas exactas de la compuerta de calidad.
    reporte_markdown: str  # Texto completo del archivo `verificacion_series_exogenas.md`.


# ---------------------------------------------------------------------------
# Helpers locales privados (pequeñas herramientas de limpieza, parseo y fechas)
# ---------------------------------------------------------------------------
# Nota: el guion bajo `_` al inicio del nombre indica por convención en Python que son
# funciones auxiliares internas de este archivo.


def _limpiar_espacios(valor: object) -> str:
    """Normaliza espacios en blanco y devuelve cadena vacia para nulos/NaN.

    Explicación en sencillo:
    Las celdas de Excel pueden venir vacías (`None`), como `NaN` ("Not a Number", vacío
    numérico de pandas/float), con espacios invisibles "duros" (`\xa0`, llamados NBSP =
    Non-Breaking Space, muy comunes al copiar desde web/PDF), saltos de línea o espacios
    dobles. Esta función deja cualquier valor convertido en texto limpio o `""` si estaba vacío.
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_limpiar_espacios(valor)`
    # ==============================================================================
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    # - `object`: tipo más general en Python (acepta lo que sea que venga de una celda Excel).
    # - `math.isnan(valor)`: pregunta si un decimal `float` es `NaN` ("no es un número").
    # - `pd.isna(valor)`: detector universal de vacíos de `pandas` (incluye `pd.NA`, `NaT`).
    # - `"\xa0"` (NBSP = Non-Breaking Space): espacio invisible especial de HTML/Excel que
    #   a veces confunde a los programas; aquí lo cambiamos por un espacio normal `" "`.
    # - `re.sub(r"\s+", " ", texto).strip()`: reemplaza cualquier secuencia de espacios,
    #   tabulaciones o saltos de línea (`\s+`) por UN solo espacio y borra los de los bordes.
    #
    # B. EJEMPLO MAESTRO (en RAM; no toca disco):
    #    - `None` o `float("nan")`       -> `""`
    #    - `"  Ene\xa0\xa0 2010 \n"`    -> `"Ene 2010"`
    # ==============================================================================
    if valor is None:
        return ""
    if isinstance(valor, float) and math.isnan(valor):
        return ""
    # Para tipos raros (ej. `pd.NA` o tipos NumPy), consultamos `pd.isna` con resguardo.
    if not isinstance(valor, (str, bytes, int, bool, date, datetime)):
        try:
            if pd.isna(valor):
                return ""
        except (TypeError, ValueError):
            pass
    texto = str(valor).replace("\xa0", " ")
    return re.sub(r"\s+", " ", texto).strip()


def _normalizar_clave(valor: object) -> str:
    """Limpia espacios/NBSP —NBSP (Non-Breaking Space) es un espacio blanco "gemelo" 
    invisible a la simple vista— y aplica `normalizar_texto` para anclaje semantico.

    ¿Qué es "anclaje semántico"?
    En vez de decir "el dato está en la fila 14", buscamos la fila por su SIGNIFICADO
    (por ejemplo `"1_PRIVADO"` o `"INDICE GENERAL - IPC"`). Para que `"Índice  General - IPC"`
    coincida siempre con `"INDICE GENERAL - IPC"`, primero limpiamos espacios y luego
    pasamos por `normalizar_texto` (quita tildes, `Ñ` -> `N`, todo a MAYÚSCULAS).
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_normalizar_clave(valor)`
    # ==============================================================================
    # A. GLOSARIO COMPACTO:
    # - `normalizar_texto`: función importada de `src/utils/texto.py` (Fase 2).
    #
    # B. EJEMPLO MAESTRO (en RAM):
    #    - `"  2_Público\xa0"` -> `"2_PUBLICO"`
    #    - `"2_Entre 18 y 29 años"` -> `"2_ENTRE 18 Y 29 ANOS"`
    #    - `None` -> `""`
    # ==============================================================================
    limpio = _limpiar_espacios(valor)
    if not limpio:
        return ""
    return normalizar_texto(limpio)


def _a_ascii_seguro(texto: str) -> str:
    """Convierte cualquier texto a ASCII (tabla básica de solo 128 caracteres,
    numerados del 0 al 127: letras inglesas sin tilde ni ñ, números y signos
    simples) para evitar errores al imprimir en consolas de Windows configuradas
    con cp1252 (tabla de caracteres de Windows que sí acepta ó, ñ, —, ² y el
    espacio no rompible `\\xa0`, pero falla con símbolos como →).

    Qué hace en 3 pasos (solo en memoria RAM —memoria temporal mientras corre el
    programa—; no lee, crea ni cambia ningún archivo en disco):
    1. Aplica `NFKD` (regla estándar llamada "descomposición por compatibilidad":
       parte una letra con acento en letra normal + marca suelta, por ejemplo `ó`
       en `o` + `´` y `ñ` en `n` + `~`; además simplifica símbolos de formato,
       como `²` -> `2` o el espacio no rompible `\\xa0` -> espacio normal).
    2. Borra todas las marcas de categoría `Mn` (abreviatura de "marca sin
       espacio propio": acentos, diéresis o la rayita `~` de la ñ que se dibujan
       encima o debajo de la letra).
    3. Pasa el texto resultante a `bytes` (números del 0 al 255 que usa la
       computadora internamente) usando solo ASCII, cambiando por `?` cualquier
       carácter que no exista en esa tabla de 0..127 (en vez de lanzar
       `UnicodeEncodeError`, error que detiene el programa cuando la consola no
       sabe cómo imprimir un símbolo), y lo devuelve otra vez como `str` (texto
       normal de Python).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO (paso a paso en RAM; disco intacto)
    # ==============================================================================
    # 1. ENTRA:
    #    texto = "Verificación OK → 180 meses"
    #
    # 2. LÍNEA 1: `unicodedata.normalize("NFKD", texto)`
    #    (`unicodedata` = módulo interno de Python con la ficha oficial de cada
    #    carácter; `normalize` = aplicar la regla indicada, aquí `NFKD` = partir
    #    letras compuestas y simplificar símbolos de formato):
    #      'ó' -> 'o' + '´' (ahora son 2 piezas separadas)
    #      '→' -> sigue igual porque no se puede partir en letras básicas
    #
    # 3. LÍNEA 2: `sin_diacriticos = "".join(ch for ch in descompuesto if unicodedata.category(ch) != "Mn")`
    #    (`diacríticos` = marcas como tildes o la `~` de la ñ;
    #     `ch` = abreviatura de *character*, cada carácter individual;
    #     `category(ch) != "Mn"` = conservar todo menos las marcas sin espacio propio;
    #     `"".join(...)` = pegar los caracteres conservados en un solo texto continuo):
    #      borra '´' -> "Verificacion OK → 180 meses"
    #
    # 4. LÍNEA 3: `.encode("ascii", errors="replace").decode("ascii")`
    #    (`encode` = pasar texto a bytes solo con ASCII 0..127;
    #     `errors="replace"` = sustituir lo que no quepa por "?" sin lanzar error;
    #     `decode("ascii")` = devolver esos bytes como texto normal `str`):
    #      '→' no está en ASCII -> pasa a '?'
    #      Devuelve: "Verificacion OK ? 180 meses"
    #      (`texto` original NO cambia en memoria RAM.)
    #
    # 5. OTROS CASOS RÁPIDOS (para prever qué se altera o se pierde):
    #    "Año 2024 — ¡éxito!" -> "Ano 2024 ? ?exito!"  (quita `~` y tilde; `—` y `¡` -> `?`)
    #    "100 m²"             -> "100 m2"              (`NFKD` baja `²` a `2`)
    #    "EL\xa0EMPALME"      -> "EL EMPALME"          (`NFKD` vuelve `\xa0` en espacio normal)
    #    "Niño: 5€"           -> "Nino: 5?"            (`ñ` -> `n`; `€` -> `?`)
    #    "¿Dónde?"            -> "?Donde?"             (`¿` -> `?`; `ó` -> `o`)
    #    "ﬁle"                -> "file"                (`NFKD` separa el carácter doble `ﬁ` en `f`+`i`)
    #    "½"                  -> "1?2"                 (la barra fraccionaria no es ASCII)
    #    "ß"                  -> "?"                   (no se parte en `ss`)
    # ==============================================================================
    descompuesto = unicodedata.normalize("NFKD", texto)
    sin_diacriticos = "".join(
        ch for ch in descompuesto if unicodedata.category(ch) != "Mn"
    )
    return sin_diacriticos.encode("ascii", errors="replace").decode("ascii")


def _formatear_ruta_reporte(ruta: Path) -> str:
    """Acorta una ruta (`Path`, objeto que maneja direcciones de archivos/carpetas
    en vez de texto suelto) para escribirla en el reporte Markdown (texto simple
    con extensión `.md`) siempre con barras inclinadas `/` —estilo POSIX (estándar
    de sistemas tipo Linux/macOS, distinto a la barra invertida `\\` de Windows)—.

    Por qué se hace así:
    - Para que el reporte sea más privado: no imprime carpetas personales como
      `C:/Users/usuario/Documents/TESIS/...` (aunque sí conserva el nombre final
      del archivo).
    - Para que sea determinista (que con la misma entrada genere el mismo texto en
      cualquier PC) y facilite la reproducibilidad byte a byte (que dos archivos
      generados en distintas computadoras queden idénticos en cada unidad mínima
      de datos, llamada *byte*):
      * Si el archivo está dentro de `PROJECT_ROOT` (constante con la carpeta raíz
        del proyecto, importada desde `src/ingesta/config.py`), devuelve solo la
        subruta relativa (la parte de la dirección que va *después* de esa carpeta).
      * Si está fuera (por ejemplo, en una carpeta temporal), devuelve
        `"<externo>/<nombre_del_archivo>"`.

    Qué toca en RAM vs. disco:
    - Consulta al sistema operativo la ubicación real de la ruta al llamar
      `.resolve()` (no falla si el archivo aún no existe), pero NO lee el contenido
      del archivo ni crea, edita ni borra nada en disco. Devuelve un texto (`str`)
      en memoria RAM (memoria temporal de trabajo).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO (paso a paso; rutas inventadas para entender rápido)
    # ==============================================================================
    # Supón que `PROJECT_ROOT` = Path("C:/Users/ana/Documents/TESIS")
    #
    # 1. CASO DENTRO DEL PROYECTO:
    #    Entra: `ruta` = Path("C:/Users/ana/Documents/TESIS/data/../data/processed/panel.parquet")
    #    - `ruta.resolve()` ("resolver"): calcula la dirección completa y limpia
    #      atajos como `..` (subir una carpeta) y enlaces simbólicos (accesos
    #      directos internos del sistema de archivos; usa `strict=False` por defecto,
    #      así que no falla si el archivo todavía no existe):
    #        -> "C:/Users/ana/Documents/TESIS/data/processed/panel.parquet"
    #    - `.relative_to(PROJECT_ROOT.resolve())` ("relativa a"): recorta la parte
    #      inicial que coincide con la raíz del proyecto -> "data/processed/panel.parquet"
    #    - `.as_posix()` ("como POSIX"): fuerza barras `/` en vez de `\` en Windows ->
    #        Devuelve: "data/processed/panel.parquet"
    #
    # 2. CASO FUERA DEL PROYECTO:
    #    Entra: `ruta` = Path("C:/Temp/pytest_42/ipc.xlsx")
    #    - `.relative_to(...)` nota que no está dentro de `TESIS` (también ocurre si
    #      está en otro disco, ej. `D:` frente a `C:`) y lanza `ValueError` (error de
    #      valor inválido).
    #    - `except ValueError:` atrapa ese error y ejecuta el texto formateado `f"..."`,
    #      usando `ruta.name` (solo el nombre final con su extensión, sin carpetas; si
    #      es un enlace simbólico externo, usa el nombre del enlace, no el destino):
    #        Devuelve: "<externo>/ipc.xlsx"
    #
    # 3. CASOS BORDE RÁPIDOS:
    #    - Si `ruta` es exactamente `PROJECT_ROOT` -> "."
    #    - Si `ruta` es `Path("/")` o `Path(".")` fuera del proyecto (`ruta.name` vacío) -> "<externo>/"
    #    - Archivo inexistente dentro del proyecto (ej. `TESIS/no_existe/x.md`) -> "no_existe/x.md"
    # ==============================================================================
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
    """Convierte a `float` (número con decimales de Python) una celda numérica del
    Excel del Banco Central sin depender de `locale` (configuración de idioma/región
    de Windows que decide si el separador decimal es coma o punto).

    "Parsear" (del inglés *parse*, analizar) significa revisar un dato de entrada
    (aquí `valor: object`, donde `object` indica que puede venir cualquier tipo:
    texto, número, vacío, etc.) y transformarlo en un `float` válido. El `*` en la
    firma obliga a escribir por nombre `contexto=...` (texto que identifica qué
    celda o campo falló, para armar el mensaje de error) y `solo_positivos=...`
    (`bool`, valor verdadero o falso; si es `True`, exige que el resultado sea `> 0`,
    por ejemplo en un índice de precios IPC —Índice de Precios al Consumidor— que no
    admite 0 ni negativos; por defecto es `False`).

    Qué hace (solo en memoria RAM —memoria temporal de trabajo—; no lee, crea ni
    modifica archivos en disco):
    1. Rechaza `bool` (`True`/`False`) y `None` (vacío en Python). En Python `True`
       y `False` valen `1` y `0` internamente y cuentan como `int` (número entero),
       así que se filtran antes para que no se cuelen como números.
    2. Si `valor` ya es `int` (entero) o `float` (decimal), lo pasa a `float`.
    3. Si es `str` (cadena de texto), primero limpia espacios con `_limpiar_espacios`
       (función auxiliar definida fuera de este bloque), comprueba que cumpla el
       patrón de `REGEX_DECIMAL_BCE` (expresión regular —regla escrita con símbolos
       para validar formatos de texto— que, según la nota previa, es
       `^[+-]?\d+(?:[.,]\d+)?$`: `^` inicio del texto, `[+-]?` signo `+` o `-`
       opcional, `\d+` uno o más dígitos, `(?:[.,]\d+)?` parte decimal opcional con
       punto o coma y dígitos, `$` fin del texto) y cambia `,` por `.` antes de
       convertir a `float`.
    4. Rechaza cualquier otro tipo de dato (como `Decimal`, `list` o fechas).
    5. Comprueba con `math.isfinite` ("es finito": descarta `NaN` —sigla de *Not a
       Number*, "no es un número", resultado inválido— y los infinitos `+inf`/`-inf`)
       y, si `solo_positivos=True`, descarta valores `<= 0.0`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO (paso a paso en RAM; disco intacto)
    # ==============================================================================
    # Suponiendo `contexto="IPC 2024-01"` y `REGEX_DECIMAL_BCE = r"^[+-]?\d+(?:[.,]\d+)?$"`:
    #
    # 1. TEXTO CON COMA -> `"98,45"` con `solo_positivos=True`:
    #    - No es `bool` ni `None`, y entra al bloque `elif isinstance(valor, str):`
    #      (`isinstance` = "es una instancia de", pregunta de qué tipo es un dato).
    #    - `limpio = "98,45"` -> cumple `REGEX_DECIMAL_BCE.match(limpio)` (`match` =
    #      "coincidir desde el inicio del texto").
    #    - `limpio.replace(",", ".")` -> `"98.45"` -> `float("98.45")` -> `98.45`.
    #    - Es finito y `> 0.0` -> DEVUELVE: `98.45` (`float`).
    #
    # 2. TEXTO NEGATIVO -> `"-0,12"` con `solo_positivos=False`:
    #    - Pasa el patrón (acepta `-` al inicio), cambia `,` por `.`, es finito y no
    #      se exige `> 0.0` (útil en variaciones porcentuales) -> DEVUELVE: `-0.12`.
    #
    # 3. CASOS QUE ACEPTA TAMBIÉN:
    #    - `"98.45"` (`solo_positivos=True`)  -> `98.45` (el patrón también admite punto).
    #    - `98` (`int`) o `98.45` (`float`)   -> `98.0` / `98.45` (`float`).
    #    - `0.0` (`solo_positivos=False`)     -> `0.0`.
    #
    # 4. CASOS QUE DETIENEN CON `ValueError` (error de valor inválido; `!r` llama a
    #    `repr`, que muestra comillas/tipo real como `'N/D'` o `None` en el mensaje):
    #    - `True` o `None`                    -> `IPC 2024-01: valor invalido (True)` / `(None)`
    #    - `"1.234,56"` (trae miles + coma)   -> `formato decimal BCE invalido ('1.234,56')`
    #    - `"N/D"`, `""`, `"12,"`, `",5"`, `"1e-5"` -> `formato decimal BCE invalido (...)`
    #    - `Decimal("12.34")`                 -> `tipo no soportado (Decimal)`
    #      (`type(valor).__name__` extrae el nombre del tipo, aquí `"Decimal"`).
    #    - `float("nan")`, `float("inf")`, `float("-inf")`, `"1" + "0"*400` -> `valor no finito (...)`
    #    - `0.0` o `-0.0` con `solo_positivos=True` -> `se esperaba valor > 0, recibido 0.0`
    #
    #    Nota: un entero gigante `10**400` lanza `OverflowError` (desbordamiento) al
    #    ejecutar `float(valor)`, antes de llegar a `math.isfinite`.
    #    RAM vs. disco: solo calcula y devuelve un `float` en RAM; el archivo Excel no se toca.
    # ==============================================================================
    
    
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

#REESS son las siglas del Registro Estadístico de Empleo en la Seguridad Social
def _parsear_entero_reess(
    valor: object,
    *,
    contexto: str,
    permitir_cero: bool = False,
) -> int:
    """Convierte a `int` (número entero, sin decimales) un conteo de personas del
    REESS (Registro Estadístico de Empleo en la Seguridad Social, operación del INEC
    con datos de personas y plazas afiliadas al IESS).

    "Parsear" (del inglés *parse*, analizar) significa revisar un dato de entrada
    (`valor: object`, donde `object` indica que puede venir cualquier tipo: número,
    texto o vacío) y devolver un `int` válido. El `*` en la firma obliga a pasar por
    nombre `contexto` (`str`, cadena de texto que identifica qué provincia/celda se
    está leyendo para armar el mensaje de error) y `permitir_cero` (`bool`, valor
    verdadero `True` o falso `False`; con `False` por defecto exige `> 0` para
    provincias y sectores, y con `True` acepta `>= 0` para residuos como Zonas No
    Delimitadas o sin clasificar).

    Solo trabaja en memoria RAM (memoria temporal mientras corre el programa); no
    lee, crea ni modifica archivos en disco.

    Por qué acepta ciertos números con decimales:
    Excel a veces guarda enteros como `float` (número con decimales en Python) con
    `.0` al final (ej. `12500.0`). Por eso acepta `int` o un `float` sin fracción
    real, pero rechaza fracciones (`12.5`), texto (`"12500"`), vacío (`None`) y
    booleanos (`True`/`False`).

    Qué revisa paso a paso:
    1. Si `valor` es `bool` (`True`/`False`) o `None` (vacío), detiene con `ValueError`
       (error por dato inválido). Se filtra `bool` primero porque en Python `True` y
       `False` cuentan como `int` (`1` y `0`) y pasarían el siguiente `if`.
    2. Si `valor` es `int` nativo de Python, lo usa directo. (Nota: un entero
       `np.int64` de tablas `pandas`/`numpy` NO cuenta como `int` nativo y falla.)
    3. Si `valor` es `float`, comprueba que `math.isfinite(valor)` ("es finito":
       descarta `NaN` —*Not a Number*, "no es un número"— y los infinitos `+inf` y
       `-inf`) y que `valor.is_integer()` (pregunta si no tiene decimales reales:
       `12500.0` da `True`, `12.5` da `False`); luego lo pasa a `int`.
    4. Cualquier otro tipo (`str`, `Decimal`, `np.int64`, etc.) lanza `ValueError`
       mostrando `type(valor).__name__` (el nombre del tipo recibido).
    5. Por último, verifica `entero >= 0` (si `permitir_cero=True`) o `entero > 0`
       (si `permitir_cero=False`).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO (paso a paso en memoria RAM; disco intacto)
    # ==============================================================================
    # Suponiendo `contexto="REESS Pichincha"` (el `!r` en los mensajes llama a
    # `repr`, que muestra comillas y tipo real, ej. `'12500'` para distinguir texto):
    #
    # 1. ENTERO Y FLOTANTE EXACTO (válidos):
    #    - `12500` con `permitir_cero=False`   -> es `int` y `> 0` -> DEVUELVE: `12500` (`int`)
    #    - `12500.0` con `permitir_cero=False` -> es `float`, finito y `is_integer()` da `True`
    #      -> pasa a `int(12500.0)` -> `> 0` -> DEVUELVE: `12500` (`int`)
    #    - `1e20` con `permitir_cero=False`    -> DEVUELVE: `100000000000000000000` (`int`)
    #
    # 2. CERO Y NEGATIVOS (dependen de `permitir_cero`):
    #    - `0`, `0.0` o `-0.0` con `permitir_cero=True`  -> DEVUELVE: `0` (`int`)
    #    - `0`, `0.0` o `-0.0` con `permitir_cero=False` -> `ValueError`:
    #      `REESS Pichincha: se esperaba entero > 0, recibido 0`
    #    - `-5` o `-5.0` con `permitir_cero=True`        -> `ValueError`:
    #      `REESS Pichincha: se esperaba entero >= 0, recibido -5`
    #
    # 3. RECHAZADOS SIEMPRE (`ValueError`):
    #    - `True`, `False` o `None` -> `REESS Pichincha: entero REESS invalido (True)` / `(False)` / `(None)`
    #    - `12.5`, `float("nan")`, `float("inf")`, `float("-inf")`
    #      -> `REESS Pichincha: valor flotante no entero (...)`
    #    - `"12500"` (`str`), `Decimal("10")`, `np.int64(5)`
    #      -> `REESS Pichincha: tipo no soportado (str)` / `(Decimal)` / `(int64)`
    #
    #    RAM vs. disco: solo valida y devuelve un `int` en RAM; el archivo fuente no se toca.
    # ==============================================================================
    
    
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


#REESS son las siglas del Registro Estadístico de Empleo en la Seguridad Social
def _parsear_flotante_reess(valor: object, *, contexto: str) -> float:
    """Convierte a `float` (del inglés *floating-point number*, número con decimales,
    ej. `742.85`) un monto en dólares de las hojas salariales `4_2_3` (sueldo promedio)
    y `5_1_3` (masa salarial: suma de salarios de las plazas y/o empleos registrados)
    del REESS (Registro Estadístico de Empleo en la Seguridad Social, operación del
    INEC —Instituto Nacional de Estadística y Censos— con datos de afiliados al IESS
    —Instituto Ecuatoriano de Seguridad Social—).

    "Parsear" (del inglés *parse*, analizar) significa revisar `valor` (anotado como
    `object`, es decir, cualquier tipo de dato: número, texto o vacío) y devolver un
    `float` válido. El `*` en la firma obliga a escribir por nombre `contexto` (`str`,
    cadena de texto que dice qué hoja o celda se revisa para armar el mensaje de error).

    Solo trabaja en memoria RAM (memoria temporal mientras corre el programa): no lee,
    crea ni modifica archivos en disco.

    Qué exige paso a paso:
    1. Rechaza `bool` (booleano: `True` verdadero o `False` falso) y `None` (vacío en
       Python) lanzando `ValueError` (error por dato inválido). Se filtran los booleanos
       antes de revisar números porque en Python `True` y `False` valen `1` y `0` como
       subtipos de `int` (entero) y pasarían el siguiente `if`.
    2. Comprueba con `isinstance(valor, (int, float))` ("es instancia de", pregunta si
       pertenece a alguno de esos tipos) que sea un número `int` (entero sin decimales)
       o `float` (decimal); rechaza texto (`str`), `Decimal`, `complex` (complejos) o
       enteros `np.int64` de `pandas`/`numpy` mostrando `type(valor).__name__` (nombre
       del tipo recibido). (`np.float64` sí entra porque hereda de `float`.)
    3. Lo convierte con `float(valor)` para garantizar siempre un `float` nativo de
       Python (ej. `742` -> `742.0`). Un entero gigante como `10**400` falla aquí con
       `OverflowError` (desbordamiento al no caber en `float`).
    4. Comprueba `math.isfinite(numero)` ("es finito": descarta `NaN` —*Not a Number*,
       "no es un número"— y los infinitos `+inf`/`-inf`) y que no sea `<= 0.0` (exige
       estrictamente mayor que cero, `> 0.0`; no redondea a 2 decimales).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO (paso a paso en memoria RAM; disco intacto)
    # ==============================================================================
    # Suponiendo `contexto="REESS 4_2_3 Pichincha"` (`!r` llama a `repr`, que imprime
    # el dato tal como lo ve Python —con comillas si es texto— para detectar el error):
    #
    # 1. VÁLIDOS (devuelven `float` nativo):
    #    - `742.85` (`float`)        -> finito y `> 0.0` -> DEVUELVE: `742.85` (`float`)
    #    - `742` (`int`)             -> `float(742)` = `742.0` -> DEVUELVE: `742.0` (`float`)
    #    - `np.float64(742.85)`      -> sí cuenta como `float` -> DEVUELVE: `742.85` (`float`)
    #    - `1e-308` (`float`)        -> minúsculo pero finito y `> 0.0` -> DEVUELVE: `1e-308`
    #
    # 2. RECHAZADOS CON `ValueError` (error por dato inválido):
    #    - `True`, `False`, `None`   -> cae en el 1er `if`:
    #        `REESS 4_2_3 Pichincha: flotante REESS invalido (True)` / `(False)` / `(None)`
    #    - `"742.85"`, `Decimal("742.85")`, `np.int64(742)`, `1+2j` -> cae en el 2do `if`:
    #        `REESS 4_2_3 Pichincha: se esperaba int/float en hoja salarial REESS, recibido str`
    #        (o `Decimal`, `int64`, `complex`, según el caso)
    #    - `0`, `0.0`, `-0.0`, `-50.0`, `float("nan")`, `float("inf")`, `float("-inf")`
    #      -> cae en el 3er `if`:
    #        `REESS 4_2_3 Pichincha: se esperaba flotante finito > 0, recibido 0.0`
    #        (o `0`, `-0.0`, `-50.0`, `nan`, `inf`, `-inf`)
    #
    # 3. RECHAZADO CON `OverflowError` (antes del 3er `if`):
    #    - `10**400` (`int` gigante) -> `float(valor)` falla por desbordamiento.
    #
    #    RAM vs. disco: solo valida y devuelve un `float` en RAM; no toca ningún archivo.
    # ==============================================================================
    
    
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
    
    """Convierte un encabezado de mes del Banco Central (ej. `"Ene 2006"`,
    `"Ene 2010"` o `"Sept 2024"`) al formato `"YYYY-MM"` (4 dígitos de año,
    guion y 2 dígitos de mes, ej. `"2010-01"` o `"2024-09"`).

    "Parsear" (del inglés *parse*, analizar) es revisar `valor` (anotado como
    `object`: admite texto, número, vacío u otro tipo) y devolver `str` (cadena
    de texto) si encaja con mes+año, o `None` (vacío en Python) si NO encaja
    (ej. `"Total"`), para que quien llamó a la función decida cómo reportar el
    error. Solo trabaja en memoria RAM (memoria temporal de trabajo); no lee,
    crea ni modifica archivos en disco.

    Paso a paso:
    1. `_limpiar_espacios(valor).lower()`: usa la función auxiliar de arriba para
       quitar espacios sobrantes (y NBSP —*Non-Breaking Space*, espacio no
       rompible `\\xa0`— si esa función lo convierte), y `.lower()` (del inglés
       "más bajo") pasa todo a minúsculas (`"Ene 2010"` -> `"ene 2010"`). Si esa
       función devolviera `None` en vez de `""`, `.lower()` fallaría con
       `AttributeError`.
    2. `if not limpio: return None`: si quedó texto vacío `""`, sale devolviendo `None`.
    3. `REGEX_PERIODO_BCE.match(limpio)`: comprueba desde el inicio del texto si
       cumple el patrón de `REGEX_PERIODO_BCE` (expresión regular —regla con
       símbolos para validar formatos— definida arriba: mes + espacio + 4 dígitos).
       `.match()` ("coincidir") devuelve un objeto de coincidencia `m`, o `None`
       si no encaja.
    4. `MESES_ABREV_ES_A_INT[m.group(1)]`: `m.group(1)` ("grupo 1") extrae el
       primer paréntesis capturado por el patrón (la abreviatura del mes, ej.
       `"ene"`) y lo busca en el diccionario `MESES_ABREV_ES_A_INT` (tabla
       clave -> número definida arriba, ej. `"ene"` -> `1`, `"dic"` -> `12`).
       Si el patrón dejara pasar una palabra que no esté en esa tabla, lanza
       `KeyError` (error por clave inexistente) en lugar de devolver `None`.
    5. `int(m.group(2))`: `m.group(2)` ("grupo 2") extrae el segundo paréntesis
       (los 4 dígitos del año) e `int(...)` lo vuelve número entero (`"2010"` -> `2010`).
    6. `f"{anio:04d}-{mes:02d}"`: *f-string* (texto formateado que reemplaza lo
       que va entre `{...}`); `:04d` rellena el año con ceros a la izquierda
       hasta 4 dígitos y `:02d` rellena el mes hasta 2 dígitos (`d` = entero decimal).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO (en memoria RAM; disco intacto)
    # ==============================================================================
    # - "Ene 2010"  -> limpio="ene 2010"  -> group(1)="ene" (1), group(2)="2010" -> "2010-01"
    # - "Sept 2024" -> limpio="sept 2024" -> group(1)="sept" (9), group(2)="2024" -> "2024-09"
    #   (requiere que REGEX_PERIODO_BCE y MESES_ABREV_ES_A_INT incluyan "sept")
    # - "Total"     -> limpio="total"     -> match devuelve None -> None
    # - "" / None   -> limpio=""          -> if not limpio -> None
    #
    # Casos borde si arriba no están acotados:
    # - "Ene 0099"       -> "0099-01" (no valida rango del año)
    # - "Ene 2010 extra" -> "2010-01" si REGEX_PERIODO_BCE no termina en `$` o `\Z`
    # - "foo 2020"       -> KeyError('foo') si el patrón acepta letras libres `[a-z]+`
    # ==============================================================================

    limpio = _limpiar_espacios(valor).lower()
    if not limpio:
        return None
    m = REGEX_PERIODO_BCE.match(limpio)
    if not m:
        return None
    mes = MESES_ABREV_ES_A_INT[m.group(1)]
    anio = int(m.group(2))
    return f"{anio:04d}-{mes:02d}"


    #REESS son las siglas del Registro Estadístico de Empleo en la Seguridad Social
    def _parsear_periodo_reess(valor: object) -> str | None:
        
        """Convierte un encabezado de mes del Banco Central (ej. `"Ene 2006"`,
    `"Ene 2010"` o `"Sept 2024"`) al formato `"YYYY-MM"` (4 dígitos de año,
    guion y 2 dígitos de mes, ej. `"2010-01"` o `"2024-09"`).

    "Parsear" (del inglés *parse*, analizar) es revisar `valor` (anotado como
    `object`: admite texto, número, vacío u otro tipo) y devolver `str` (cadena
    de texto) si encaja con mes+año, o `None` (vacío en Python) si NO encaja
    (ej. `"Total"`), para que quien llamó a la función decida cómo reportar el
    error. Solo trabaja en memoria RAM (memoria temporal de trabajo); no lee,
    crea ni modifica archivos en disco.

    Paso a paso:
    1. `_limpiar_espacios(valor).lower()`: usa la función auxiliar de arriba para
       quitar espacios sobrantes (y NBSP —*Non-Breaking Space*, espacio no
       rompible `\\xa0`— si esa función lo convierte), y `.lower()` (del inglés
       "más bajo") pasa todo a minúsculas (`"Ene 2010"` -> `"ene 2010"`). Si esa
       función devolviera `None` en vez de `""`, `.lower()` fallaría con
       `AttributeError`.
    2. `if not limpio: return None`: si quedó texto vacío `""`, sale devolviendo `None`.
    3. `REGEX_PERIODO_BCE.match(limpio)`: comprueba desde el inicio del texto si
       cumple el patrón de `REGEX_PERIODO_BCE` (expresión regular —regla con
       símbolos para validar formatos— definida arriba: mes + espacio + 4 dígitos).
       `.match()` ("coincidir") devuelve un objeto de coincidencia `m`, o `None`
       si no encaja.
    4. `MESES_ABREV_ES_A_INT[m.group(1)]`: `m.group(1)` ("grupo 1") extrae el
       primer paréntesis capturado por el patrón (la abreviatura del mes, ej.
       `"ene"`) y lo busca en el diccionario `MESES_ABREV_ES_A_INT` (tabla
       clave -> número definida arriba, ej. `"ene"` -> `1`, `"dic"` -> `12`).
       Si el patrón dejara pasar una palabra que no esté en esa tabla, lanza
       `KeyError` (error por clave inexistente) en lugar de devolver `None`.
    5. `int(m.group(2))`: `m.group(2)` ("grupo 2") extrae el segundo paréntesis
       (los 4 dígitos del año) e `int(...)` lo vuelve número entero (`"2010"` -> `2010`).
    6. `f"{anio:04d}-{mes:02d}"`: *f-string* (texto formateado que reemplaza lo
       que va entre `{...}`); `:04d` rellena el año con ceros a la izquierda
       hasta 4 dígitos y `:02d` rellena el mes hasta 2 dígitos (`d` = entero decimal).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO (en memoria RAM; disco intacto)
    # ==============================================================================
    # - "Ene 2010"  -> limpio="ene 2010"  -> group(1)="ene" (1), group(2)="2010" -> "2010-01"
    # - "Sept 2024" -> limpio="sept 2024" -> group(1)="sept" (9), group(2)="2024" -> "2024-09"
    #   (requiere que REGEX_PERIODO_BCE y MESES_ABREV_ES_A_INT incluyan "sept")
    # - "Total"     -> limpio="total"     -> match devuelve None -> None
    # - "" / None   -> limpio=""          -> if not limpio -> None
    #
    # Casos borde si arriba no están acotados:
    # - "Ene 0099"       -> "0099-01" (no valida rango del año)
    # - "Ene 2010 extra" -> "2010-01" si REGEX_PERIODO_BCE no termina en `$` o `\Z`
    # - "foo 2020"       -> KeyError('foo') si el patrón acepta letras libres `[a-z]+`
    # ==============================================================================
        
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
    """Devuelve el periodo `"YYYY-MM"` (4 dígitos de año, guion y 2 dígitos de mes)
    retrocedido `meses` hacia atrás. Solo calcula en memoria RAM (memoria temporal
    mientras corre el programa); no lee, crea ni modifica archivos en disco.

    El `*` en la firma obliga a pasar `meses` (`int`, número entero) por nombre
    (ej. `_periodo_anterior("2010-01", meses=1)`). `periodo` es un `str` (cadena
    de texto) en formato `"YYYY-MM"`, y `-> str` indica que devuelve otro texto.

    Cómo evita llenar el código de `if mes == 1: anio -= 1; mes = 12`:
    1. Convierte año y mes a un único contador lineal de meses (`total`), restando
       `1` al mes para pasarlo de rango `1..12` a rango `0..11` (base cero, lo que
       facilita dividir entre `12` sin desfasarse en diciembre).
    2. Resta `meses` a ese contador (`total`). Si `meses` es `0`, deja el mismo
       periodo; si es negativo, avanza hacia adelante.
    3. Usa `divmod(total, 12)` (del inglés *division* + *modulo*: calcula de una
       sola vez el cociente —división entera— y el residuo —lo que sobra— al dividir
       `total` entre `12`, aplicando aritmética modular de 12 meses: el residuo
       `mes_zero` siempre queda entre `0` y `11`, incluso si `total` es negativo).
    4. Suma `+ 1` a `mes_zero` para volver a `1..12` y arma el texto final con un
       *f-string* (`f"..."`, texto donde se insertan variables entre llaves): `:04d`
       rellena el año con ceros a la izquierda hasta 4 dígitos y `:02d` rellena el
       mes hasta 2 dígitos (`d` = entero decimal).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO (paso a paso en memoria RAM; disco intacto)
    # ==============================================================================
    # 1. CRUCE DE AÑO -> `_periodo_anterior("2010-01", meses=1)`:
    #    - `"2010-01".split("-")` (`split` = "partir") -> `["2010", "01"]`
    #      (`anio_str = "2010"`, `mes_str = "01"`).
    #    - `int("2010") * 12 + (int("01") - 1) - 1`
    #      = `24120 + 0 - 1` = `24119` (`total`).
    #    - `divmod(24119, 12)` -> `(2009, 11)` (`anio = 2009`, `mes_zero = 11`).
    #    - `f"{2009:04d}-{11 + 1:02d}"` -> DEVUELVE: `"2009-12"` (`str`).
    #
    # 2. OTROS CASOS NORMALES:
    #    - `_periodo_anterior("2010-01", meses=12)` -> `total=24108`, `divmod=(2009, 0)`  -> `"2009-01"`
    #    - `_periodo_anterior("2024-03", meses=5)`  -> `total=24285`, `divmod=(2023, 9)`  -> `"2023-10"`
    #    - `_periodo_anterior("2024-12", meses=1)`  -> `total=24298`, `divmod=(2024, 10)` -> `"2024-11"`
    #    - `_periodo_anterior("2010-01", meses=25)` -> `total=24095`, `divmod=(2007, 11)` -> `"2007-12"`
    #
    # 3. CASOS BORDE (esta función no valida rango ni formato):
    #    - `("2024-03", meses=0)`   -> `"2024-03"` (no retrocede)
    #    - `("2024-03", meses=-2)`  -> `"2024-05"` (avanza)
    #    - `("0001-01", meses=1)`   -> `"0000-12"` (baja del año 1)
    #    - `("2024-13", meses=1)`   -> `"2024-12"` (no frena mes inválido)
    #    - `("2024-00", meses=1)`   -> `"2023-11"` (no frena mes inválido)
    #    - `("2024-01-01", meses=1)`-> `ValueError: too many values to unpack (expected 2)`
    #    - `("2024/01", meses=1)`   -> `ValueError: not enough values to unpack (expected 2, got 1)`
    #    - `("2024-01", meses=1.5)` -> `ValueError: Unknown format code 'd' for object of type 'float'`
    # ==============================================================================
    
    anio_str, mes_str = periodo.split("-")
    total = int(anio_str) * 12 + (int(mes_str) - 1) - meses
    anio, mes_zero = divmod(total, 12)
    return f"{anio:04d}-{mes_zero + 1:02d}"


def _normalizar_dpa_provin_reess(valor: object) -> str | None:
    """Normaliza el código DPA (División Político-Administrativa: código único
    oficial del INEC —Instituto Nacional de Estadística y Censos— de 2 dígitos
    para identificar cada provincia: "01" Azuay .. "24" Santa Elena, más "90"
    para Zonas No Delimitadas) en las hojas provinciales del REESS (Registro
    Estadístico de Empleo en la Seguridad Social, operación del INEC con datos
    principalmente de afiliados al IESS —Instituto Ecuatoriano de Seguridad
    Social—), por ejemplo las hojas `1_1_8`, `2_1_4` y `2_2_4`.

    Recibe `valor` anotado como `object` (puede venir un número, texto o vacío)
    y devuelve `str | None` (un texto de 2 dígitos `"00"`..`"99"` o `None` —vacío
    en Python— si no sirve como código DPA —División Político-Administrativa,
    código único provincial—). Solo trabaja en memoria RAM (memoria temporal
    mientras corre el programa); no lee, crea ni modifica archivos en disco.

    Por qué existe:
    En Excel, una celda con el código DPA (División Político-Administrativa) de
    Azuay a veces llega como número `1` o `1.0` (sin el cero inicial) y otras
    como texto `"01"`. Esta función los unifica a `"01"` y descarta etiquetas
    que no son códigos provinciales (ej. `"Z0_Nocla_ubicacion"`, `"Z1_Domestico"`
    o `"Total empleo registrado"`).

    Paso a paso (con cada término explicado aquí mismo):
    1. `isinstance(valor, bool) or valor is None`: (`isinstance` = pregunta de
       qué tipo es un dato; `bool` = booleano `True` verdadero / `False` falso;
       `None` = vacío). Descarta `bool` antes de revisar números porque en
       Python `True` y `False` cuentan como `int` (`1` y `0`).
    2. `isinstance(valor, int)`: (`int` = número entero nativo de Python, sin
       decimales). Si está entre `1` y `99`, devuelve `f"{valor:02d}"` (*f-string*
       —texto donde `{...}` inserta una variable—; `:02d` rellena con cero a la
       izquierda hasta 2 dígitos, `d` = entero decimal, ej. `1` -> `"01"`). Si
       no (ej. `0`, `-1`, `105`), devuelve `None`.
    3. `isinstance(valor, float) and math.isfinite(valor) and valor.is_integer()`:
       (`float` = número con decimales; `math.isfinite` = descarta `NaN` —*Not a
       Number*, resultado inválido— y los infinitos `+inf`/`-inf`;
       `is_integer()` = `True` solo si no tiene decimales reales, ej. `1.0` sí,
       `1.5` no). Convierte a entero con `int(valor)` y, si está entre `1` y
       `99`, lo formatea a 2 dígitos (`"01"`..`"99"`); si no, devuelve `None`.
    4. `limpio = _limpiar_espacios(valor)`: usa la función auxiliar definida
       fuera de este bloque para limpiar espacios sobrantes (y convertir el
       `NBSP` —*Non-Breaking Space*, espacio no rompible `\\xa0`— si esa función
       lo reemplaza) y devolver texto.
    5. `if REGEX_DPA_PROVIN.match(limpio): return limpio`: comprueba desde el
       inicio con `REGEX_DPA_PROVIN` (expresión regular —regla con símbolos para
       validar formatos de texto— que, según tu nota previa, es `^\\d{2}$`: `^`
       inicio, `\\d{2}` exactamente 2 dígitos, `$` fin). Si encaja (`.match` =
       "coincidir"), devuelve `limpio` como código DPA (División
       Político-Administrativa); si no, devuelve `None`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO (en memoria RAM; disco intacto)
    # ==============================================================================
    # - 1, 1.0 o "01"         -> "01" (código DPA —División Político-Administrativa— de Azuay)
    # - " 01\xa0"             -> "01" (si `_limpiar_espacios` quita bordes y NBSP `\xa0`)
    # - 24                    -> "24" (código DPA de Santa Elena)
    # - 90 o "90"             -> "90" (código DPA de Zonas No Delimitadas)
    # - "Z0_Nocla_ubicacion", "Z1_Domestico", "Total empleo registrado" -> None
    # - True, False, None, 105, -1, 1.5, float("nan"), float("inf")     -> None
    #
    # Casos borde reales (por las reglas exactas del código):
    # - 0 o 0.0 -> None  |  "00" -> "00"  (no coinciden entre número y texto)
    # - 1       -> "01"  |  "1"  -> None  (en texto exige 2 dígitos exactos)
    # - 25, "50", 99 -> "25", "50", "99"  (deja pasar 25..99, no solo 01..24 y 90)
    # - np.int64(1) -> None  |  np.int64(12) -> "12"  |  np.float64(1.0) -> "01"
    #   (`np.int64` no es `int` nativo de Python, así que cae al paso de texto)
    # - "01\n" -> "01" (si `_limpiar_espacios` no quita `\n`)  |  "١٢" -> "١٢"
    # ==============================================================================
    
    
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
    """Devuelve `True` (verdadero) si todas las celdas de una fila de Excel están
    vacías o solo tienen espacios; si alguna tiene contenido, devuelve `False` (falso).
    Sirve para saltar filas en blanco usadas como separadores visuales en la hoja.

    Firma: `fila: tuple[object, ...]` (`tuple` = tupla, secuencia fija de valores
    entre paréntesis; `object` = cualquier tipo de dato: texto, número o vacío;
    `...` = cantidad variable de celdas) y `-> bool` (booleano: `True` o `False`).
    Solo revisa datos en memoria RAM (memoria temporal mientras corre el programa);
    no lee, crea ni modifica archivos en disco.

    Cómo funciona la línea de retorno:
    - `for celda in fila` ("para cada celda en la fila"): recorre la fila una celda
      a la vez usando una expresión generadora (las evalúa sobre la marcha sin crear
      una lista extra en memoria RAM).
    - `_limpiar_espacios(celda) == ""`: llama a la función auxiliar definida fuera
      de este bloque para quitar espacios sobrantes (y el `NBSP` —*Non-Breaking Space*,
      espacio no rompible `\\xa0`— si esa función lo reemplaza) y comprueba si quedó
      texto vacío `""`.
    - `all(...)` (literalmente "todos"): devuelve `True` solo si todas las celdas
      cumplieron `== ""`. Usa evaluación en cortocircuito: apenas encuentra la primera
      celda con contenido, deja de revisar el resto y devuelve `False`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO (en memoria RAM; disco intacto)
    # ==============================================================================
    # Suponiendo que `_limpiar_espacios` devuelve `""` para `None` y espacios/`\xa0`:
    # - (None, None)             -> True  (todas quedan en "")
    # - ("", "   ", "\xa0")      -> True  (espacios normales y NBSP quedan en "")
    # - (None, "\t\n")           -> True  (tabulación y salto de línea quedan en "")
    # - ()                       -> True  (tupla sin celdas: `all` no ve fallos)
    # - (None, " ", "Azuay")     -> False ("Azuay" != "")
    # - ("dato", None, None)     -> False (cortocircuito: frena en "dato", ni mira las 2 `None`)
    #
    # Casos que dependen de cómo esté escrita `_limpiar_espacios` arriba:
    # - (0, None), (False, None), (float("nan"), None) -> False si convierte con `str(...)`
    #   sin filtrar `NaN` (porque "0", "False" y "nan" != "").
    # ==============================================================================
    
    
    return all(_limpiar_espacios(celda) == "" for celda in fila)


def _es_fila_pie_reess(clave_b: str) -> bool:
    """Detecta el inicio del pie de página (`FUENTE:` o `NOTAS:`) en las hojas del
    REESS (Registro Estadístico de Empleo en la Seguridad Social, operación del INEC
    —Instituto Nacional de Estadística y Censos— cuya fuente principal es el IESS
    —Instituto Ecuatoriano de Seguridad Social—).

    Al final de cada hoja aparecen textos como `"Fuente: IESS..."` o `"Notas: ..."`.
    Cuando la columna B ya limpia y en mayúsculas (`clave_b: str`, cadena de texto)
    comienza por `"FUENTE:"` o `"NOTAS:"`, devuelve `True` (verdadero) para que quien
    llama a esta función corte la lectura y no confunda esas notas con filas de datos;
    en otro caso devuelve `False` (falso). Solo evalúa texto en memoria RAM (memoria
    temporal de trabajo); no lee, crea ni modifica archivos en disco.

    Cómo funciona la línea de retorno:
    - `.startswith(...)` (literalmente "empieza con"): comprueba coincidencia exacta
      al inicio del texto (distingue mayúsculas/minúsculas y exige los dos puntos `:`).
    - `or` ("o"): devuelve `True` si se cumple la primera condición, la segunda o ambas.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO (en memoria RAM; disco intacto)
    # ==============================================================================
    # - "FUENTE: IESS"               -> True
    # - "NOTAS: CIFRAS PROVISIONALES"-> True
    # - "FUENTE:" / "NOTAS:"         -> True
    # - "01" / ""                    -> False
    # - "fuente: iess"               -> False (sensible a mayúsculas)
    # - " FUENTE: IESS"              -> False (espacio inicial)
    # - "FUENTES: IESS"              -> False (plural no coincide con "FUENTE:")
    # - "NOTA: ACLARATORIA"          -> False (singular no coincide con "NOTAS:")
    # - "NOTAS PRELIMINARES"         -> False (faltan los dos puntos `:`)
    # - None                         -> AttributeError (no tiene método `.startswith`)
    # ==============================================================================

    return clave_b.startswith("FUENTE:") or clave_b.startswith("NOTAS:")


# ---------------------------------------------------------------------------
# Sub-etapa 3.1: Cargadores y validadores de insumos en solo lectura
# ---------------------------------------------------------------------------


def _cargar_y_agregar_fase6a(
    poblacion_path: Path,
    tasas_mensual_path: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, str], tuple[float, float]]:
    """Lee en solo lectura (no crea, edita ni borra nada en el disco) los dos
    archivos `.parquet` (formato compacto por columnas para guardar tablas) que
    produjo `unidades_espaciales.py`, los revisa como "aduana" y los condensa de
    nivel cantonal a nivel país y provincial en memoria RAM (memoria temporal
    mientras corre el programa).

    Hace tres trabajos en orden (no solo condensar y contar):

    1. Inspección de "aduana" (antes de devolver nada):
       - Archivos existentes: si falta alguno, frena con `FileNotFoundError`
         (error de archivo no encontrado).
       - Esquema (nombres y orden exacto de las columnas): si cambia una sola
         columna o su orden, frena de inmediato con `ValueError` (error por dato
         inválido).
       - Conteos y signos de control: verifica la cardinalidad (cantidad exacta
         de filas esperadas: `221 × 26 = 5,746` y `218 × 180 = 39,240`), cero
         celdas vacías (`NaN` —"no es un número"— o `None` —vacío en Python—),
         población `> 0` y homicidios `>= 0`.
       - Cobertura geográfica y temporal: confirma 221 cantones (`218`
         continentales + `3` de Galápagos), 24 provincias identificadas con
         código DPA (División Político-Administrativa: código único oficial del
         INEC —Instituto Nacional de Estadística y Censos— de 2 dígitos para
         provincia, `"01"`..`"24"` más `"90"` Zonas No Delimitadas, y de 4
         dígitos para cantón, donde los 2 primeros indican la provincia), que
         Galápagos (`"20"`) NO aparezca en la tabla de tasas, y que estén
         exactamente los 180 meses (`2010-01`..`2024-12`).
       - Etiquetas coherentes con los cortes temporales (según tus comentarios:
         `ANIO_FIN_ESTIMACION=2022` -> `"estimacion"` hasta 2022 y `"proyeccion"`
         desde 2023; `ANIO_FIN_VENTANA_PLAN=2023` -> `"plan_2010_2023"` hasta
         2023 y `"extension_2024"` en 2024) y únicas dentro de cada mes.
       - Cuadre exacto entre ambos archivos: comprueba que la población
         continental sume exactamente igual en el `.parquet` de población y en
         el `.parquet` de tasas (tanto a nivel nacional como por provincia y año).
         (Si algo falla en los pasos 2 al 6, junta los mensajes y al final
         lanza `ValueError`.)

    2. Condensación (agrupa y suma los 218 cantones continentales) y cálculos:
       - Nivel nacional mensual (180 filas): suma homicidios y población
         continental por mes, pega `poblacion_nacional_221` (incluye Galápagos,
         usada como denominador —el número de abajo en una división— para el
         empleo nacional del REESS —Registro Estadístico de Empleo en la
         Seguridad Social, operación del INEC con datos de afiliados al IESS,
         Instituto Ecuatoriano de Seguridad Social—) y calcula la tasa mensual
         no anualizada (`(homicidios / poblacion) * 100,000`, sin multiplicar
         por `12`).
       - Nivel provincial mensual continental (23 provincias × 180 meses =
         4,140 filas): mismas sumas y misma tasa cruda por provincia y mes.

    3. Datos de apoyo que devuelve junto a las dos tablas:
       - Catálogo de 24 provincias (`dict`, diccionario clave -> valor: código
         DPA `"01"`..`"24"` -> nombre limpio en mayúsculas) para contrastar
         nombres en las hojas del REESS. (Ojo: solo verifica que un código no
         tenga dos nombres originales distintos, no si dos códigos repiten el
         mismo nombre.)
       - Rango porcentual de Galápagos (`(mínimo, máximo)` del porcentaje que
         representan los 3 cantones de Galápagos dentro de la población total
         de 221 cantones entre 2010 y 2024).

    Qué devuelve: una `tuple` (grupo fijo y ordenado entre paréntesis) de 4
    elementos en RAM:
      (df_homi_nacional, df_homi_provincial, catalogo_24_provincias, galapagos_pct_rango)
    donde los dos primeros son `pd.DataFrame` (tablas de filas y columnas de la
    librería `pandas`), el tercero es `dict[str, str]` (texto -> texto) y el
    cuarto es `tuple[float, float]` (par de números con decimales).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON MINI-DATOS CON NOMBRE (todo en RAM; NO escribe en disco)
    # ==============================================================================
    # Códigos DPA (División Político-Administrativa del INEC) REALES:
    #   "01" Azuay:     0101 Cuenca, 0103 Gualaceo
    #   "17" Pichincha: 1701 Quito
    #   "20" Galápagos: 2001 San Cristóbal
    # Cantidades de habitantes y homicidios INVENTADAS (números redondos) solo para
    # ver cada suma y cada división a simple vista.
    # (En tus archivos reales son 221 cantones × 26 años = 5,746 filas en población,
    #  218 cantones × 180 meses = 39,240 filas en tasas y 23 provincias × 180 meses
    #  = 4,140 filas en la salida provincial.)
    #
    # ------------------------------------------------------------------------------
    # 1. LO QUE ENTRA (2 archivos `.parquet` leídos en solo lectura; se muestran
    #    solo las columnas que usa esta función):
    #
    #    [Entrada A] `poblacion_cantonal_2010_2035.parquet` -> `df_pob` (año 2024):
    #      dpa_provin | provincia | dpa_canton (nombre)       | es_galapagos | anio | poblacion | tipo_serie_poblacion
    #      "01"       | "AZUAY"   | "0101" (Cuenca)           | False        | 2024 |   350,000 | "proyeccion"
    #      "01"       | "AZUAY"   | "0103" (Gualaceo)         | False        | 2024 |    50,000 | "proyeccion"
    #      "17"       | "PICHINCHA"| "1701" (Quito)           | False        | 2024 |   600,000 | "proyeccion"
    #      "20"       | "GALAPAGOS"| "2001" (San Cristóbal)   | True         | 2024 |     2,000 | "proyeccion"
    #      *(Como 2024 > 2022, la etiqueta esperada es "proyeccion"; en <= 2022 es "estimacion".)*
    #
    #    [Entrada B] `tasas_homicidios_cantonal_mensual.parquet` -> `df_tasas` (2 meses; SIN Galápagos):
    #      dpa_provin | provincia  | provincia_etiqueta | dpa_canton (nombre) | anio | mes | periodo   | homicidios | poblacion | tipo_serie_poblacion | ventana_tesis
    #      "01"       | "AZUAY"    | "Azuay"            | "0101" (Cuenca)     | 2024 |  1  | "2024-01" |          5 |   350,000 | "proyeccion"         | "extension_2024"
    #      "01"       | "AZUAY"    | "Azuay"            | "0103" (Gualaceo)   | 2024 |  1  | "2024-01" |          3 |    50,000 | "proyeccion"         | "extension_2024"
    #      "17"       | "PICHINCHA"| "Pichincha"        | "1701" (Quito)      | 2024 |  1  | "2024-01" |          9 |   600,000 | "proyeccion"         | "extension_2024"
    #      "01"       | "AZUAY"    | "Azuay"            | "0101" (Cuenca)     | 2024 |  2  | "2024-02" |          4 |   350,000 | "proyeccion"         | "extension_2024"
    #      "01"       | "AZUAY"    | "Azuay"            | "0103" (Gualaceo)   | 2024 |  2  | "2024-02" |          0 |    50,000 | "proyeccion"         | "extension_2024"
    #      "17"       | "PICHINCHA"| "Pichincha"        | "1701" (Quito)      | 2024 |  2  | "2024-02" |         12 |   600,000 | "proyeccion"         | "extension_2024"
    #      *(Como 2024 > 2023, `ventana_tesis` es "extension_2024"; en 2010..2023 es "plan_2010_2023".)*
    #
    # ------------------------------------------------------------------------------
    # 2. SUMAS INTERMEDIAS DE `df_pob` (se usan para cuadrar contra `df_tasas`):
    #    - `pob_nac_221` (todos, incluye San Cristóbal):
    #        2024 -> 350,000 + 50,000 + 600,000 + 2,000 = 1,002,000
    #    - `pob_gal` (solo `es_galapagos == True`):
    #        2024 -> 2,000
    #    - `pob_cont_anio` (solo `es_galapagos == False`):
    #        2024 -> 350,000 + 50,000 + 600,000 = 1,000,000
    #    - `pob_cont_prov` (por provincia continental y año):
    #        "01" Azuay,     2024 -> 350,000 + 50,000 = 400,000
    #        "17" Pichincha, 2024 -> 600,000
    #
    # ------------------------------------------------------------------------------
    # 3. LO QUE DEVUELVE (4 objetos exactos en RAM; cero archivos escritos en disco):
    #
    #    [Salida 1] `df_homi_nacional` (1 fila por mes; junta los 3 cantones continentales):
    #      - Fila 1 (`"2024-01"`):
    #          homicidios_continental = 5 + 3 + 9 = 17
    #          poblacion_continental  = 350,000 + 50,000 + 600,000 = 1,000,000
    #            (cuadra exacto con `pob_cont_anio` -> diferencia = 0)
    #          poblacion_nacional_221 = 1,002,000  (traída de `pob_nac_221`, incluye Galápagos)
    #          tasa_mensual_no_anualizada_100k = (17 / 1,000,000) * 100,000 = 1.70
    #          tipo_serie_poblacion = "proyeccion", ventana_tesis = "extension_2024"
    #      - Fila 2 (`"2024-02"`):
    #          homicidios_continental = 4 + 0 + 12 = 16
    #          poblacion_continental  = 1,000,000  |  poblacion_nacional_221 = 1,002,000
    #          tasa_mensual_no_anualizada_100k = (16 / 1,000,000) * 100,000 = 1.60
    #          tipo_serie_poblacion = "proyeccion", ventana_tesis = "extension_2024"
    #      *(La población anual se repite en enero y febrero porque el INEC la publica por año.)*
    #      *(Corrida real: 180 filas desde "2010-01" hasta "2024-12".)*
    #
    #    [Salida 2] `df_homi_provincial` (1 fila por provincia continental y mes):
    #      - Azuay ("01"), 2024-01 -> junta Cuenca (0101) + Gualaceo (0103):
    #          homicidios = 5 + 3 = 8  |  poblacion = 350,000 + 50,000 = 400,000
    #          tasa_mensual_no_anualizada_100k = (8 / 400,000) * 100,000 = 2.00
    #      - Azuay ("01"), 2024-02:
    #          homicidios = 4 + 0 = 4  |  poblacion = 400,000
    #          tasa_mensual_no_anualizada_100k = (4 / 400,000) * 100,000 = 1.00
    #      - Pichincha ("17"), 2024-01 -> solo Quito (1701):
    #          homicidios = 9  |  poblacion = 600,000
    #          tasa_mensual_no_anualizada_100k = (9 / 600,000) * 100,000 = 1.50
    #      - Pichincha ("17"), 2024-02:
    #          homicidios = 12 |  poblacion = 600,000
    #          tasa_mensual_no_anualizada_100k = (12 / 600,000) * 100,000 = 2.00
    #      *(Cada fila conserva también `provincia`, `provincia_etiqueta`, `anio`, `mes`,
    #        `periodo`, `tipo_serie_poblacion` y `ventana_tesis`; cada provincia cuadra con
    #        `pob_cont_prov` -> diferencia = 0. Corrida real: 23 × 180 = 4,140 filas.)*
    #
    #    [Salida 3] `catalogo_24_provincias` (código DPA -> nombre limpio):
    #      {"01": "AZUAY", "17": "PICHINCHA", "20": "GALAPAGOS"}
    #      *(Corrida real: las 24 provincias de "01" a "24".)*
    #
    #    [Salida 4] `galapagos_pct_rango` (peso % de Galápagos sobre población total):
    #      2024: (2,000 / 1,002,000) * 100 = 0.1996% (redondeado a 4 decimales)
    #      -> Con 1 solo año devuelve `(0.1996..., 0.1996...)`.
    #      *(Corrida real: calcula ese % para cada uno de los 15 años 2010..2024 y
    #        devuelve el par `(porcentaje_mínimo, porcentaje_máximo)`.)*
    # ==============================================================================
    

    for ruta, nombre in (
        (poblacion_path, "poblacion_cantonal_2010_2035.parquet"),
        (tasas_mensual_path, "tasas_homicidios_cantonal_mensual.parquet"),
    ):
        if not ruta.is_file():
            raise FileNotFoundError(f"Insumo de Fase 6A no encontrado ({nombre}): {ruta}")

    df_pob = pd.read_parquet(poblacion_path)
    df_tasas = pd.read_parquet(tasas_mensual_path)

    errores: list[str] = []

    # 1. Esquema exacto (si faltan columnas o cambiaron de nombre, abortamos de inmediato).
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

    # 2. Cardinalidades y nulos (revisamos conteos de filas, cero vacíos y signos válidos).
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

    # 3. Universos territoriales y temporales (221 = 218 continentales + 3 Galápagos; 180 meses).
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

    # 4. Reglas de tipo_serie_poblacion y ventana_tesis (coherencia con los cortes 2022 y 2023).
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

    # 5. Catalogo biyectivo de 24 provincias (se pasará al lector del REESS para verificar nombres).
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

    # 6. Consistencia cruzada de poblacion continental entre ambos archivos Parquet.
    # Recortamos población a la ventana del panel (2010..2024) y sacamos 4 sumas por año/provincia.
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

    # Agregación mensual nacional sumando los 218 cantones continentales de cada mes.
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
    # Comprobamos que dentro de cada mes todos los cantones tenían la misma etiqueta (`nunique == 1`).
    if int((df_homi_nacional["n_series"] != 1).sum()) > 0:
        errores.append("tipo_serie_poblacion no es unico por periodo en tasas_mensual")
    if int((df_homi_nacional["n_ventanas"] != 1).sum()) > 0:
        errores.append("ventana_tesis no es unico por periodo en tasas_mensual")
    df_homi_nacional = df_homi_nacional.drop(columns=["n_series", "n_ventanas"])

    # Verificar igualdad entera exacta nacional entre ambos Parquets (`diff == 0`).
    cruce_nac = df_homi_nacional.merge(pob_cont_anio, on="anio", how="left", validate="many_to_one")
    diff_nac = (cruce_nac["poblacion_continental"] - cruce_nac["poblacion_cont_pob"]).abs()
    if cruce_nac["poblacion_cont_pob"].isna().any() or int(diff_nac.max()) != 0:
        errores.append(
            f"Descuadre de poblacion_continental nacional entre poblacion_cantonal y tasas_mensual (max_diff={diff_nac.max()})"
        )

    df_homi_nacional = df_homi_nacional.merge(
        pob_nac_221, on="anio", how="left", validate="many_to_one"
    )
    # Tasa mensual cruda (NO anualizada: no se multiplica por 12) por cada 100,000 habitantes.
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

    # Verificamos igualdad entera exacta de la población provincial contra `poblacion_cantonal`.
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

    # Peso poblacional de Galapagos en 2010..2024 (dato transparente para el reporte Markdown).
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

#IPC —Índice de Precios al Consumidor—
def _cargar_ipc_bce(excel_ipc_path: Path) -> tuple[pd.DataFrame, float, float]:
    """Lee un archivo Excel `.xlsx` del BCE (Banco Central del Ecuador; en
    concreto el cuadro `4.2.1` de su Información Estadística Mensual —IEM—, que
    publica la serie histórica del IPC —Índice de Precios al Consumidor—,
    indicador elaborado por el INEC —Instituto Nacional de Estadística y Censos—
    que mide cómo cambian en el tiempo los precios de una canasta de bienes y
    servicios; desde julio de 2026 su año base oficial es `julio 2025 - junio
    2026 = 100`, en reemplazo de la base 2014).

    Lee la hoja `Cuadro` (definida en `HOJA_BCE_IPC`) en modo *streaming*
    (lectura por flujo, una fila a la vez sin cargar toda la hoja en memoria
    RAM —memoria temporal mientras corre el programa—), extrae el IPC general y
    el de alimentos, recalcula por su cuenta las variaciones porcentuales y las
    verifica contra las que publica el propio BCE. Solo lee el `.xlsx` en disco:
    NO crea, edita ni borra ningún archivo.

    Firma: recibe `excel_ipc_path: Path` (`Path` = objeto de Python que maneja
    rutas/direcciones de archivo) y devuelve una `tuple` (tupla: grupo fijo y
    ordenado entre paréntesis) de 3 elementos en RAM:
      1. `pd.DataFrame` (tabla de filas y columnas de la librería `pandas`) con
         180 filas (`2010-01`..`2024-12`) × 7 columnas:
         `periodo`, `ipc_general`, `ipc_general_var_mensual_pct`,
         `ipc_general_var_anual_pct`, `ipc_alimentos`,
         `ipc_alimentos_var_mensual_pct`, `ipc_alimentos_var_anual_pct`.
      2. `max_diff_vm` (`float`, número con decimales): la mayor diferencia
         encontrada al comparar la variación mensual recalculada contra la
         publicada por el BCE (en las 180 × 2 = 360 comparaciones).
      3. `max_diff_va` (`float`): la mayor diferencia en la variación anual
         (también llamada interanual: mismo mes del año anterior) frente al BCE.

    Cómo funciona por dentro (dos fases, todo en RAM):

    Fase A — Lectura como "máquina de estados" (recorrer de arriba hacia abajo
    usando variables "semáforo" que recuerdan en qué sección del Excel se está):
    - Abre el archivo con `openpyxl.load_workbook(..., read_only=True,
      data_only=True)` (`read_only=True` = solo lectura en flujo; `data_only=True`
      = lee el valor ya guardado por Excel en caché en vez de la fórmula escrita,
      sin recalcular fórmulas). El bloque `try ... finally: wb.close()` garantiza
      cerrar el `.xlsx` aunque ocurra un error, evitando archivos bloqueados en
      Windows.
    - La hoja `Cuadro` apila bloques uno debajo del otro:
      * Primeras 10 filas (`row_idx <= 10`, usando `enumerate(..., start=1)`
        para numerar filas desde `1` igual que Excel): busca el encabezado que
        inicia con `"UNIDAD DEL CUADRO:"` y comprueba que contenga
        `BASE_IPC_ESPERADA` (`JULIO 2025-JUNIO 2026=100`).
      * `UNIDAD: INDICE` (valores nivel del IPC, todos deben ser `> 0`; exige
        192 meses: 16 años de `2009-01` a `2024-12`, porque 2009 hace falta para
        calcular los rezagos —valores de meses pasados— de 2010).
      * `UNIDAD: PORCENTAJE`, partida en 3 sub-bloques: variación mensual (se
        lee), variación anual (se lee) y variación acumulada (se ignora apagando
        `bloque_activo = None`, donde `None` = nada/vacío en Python). Exige 180
        meses (`2010-01`..`2024-12`) y aquí sí admite negativos o cero.
    - Dos semáforos controlan la lectura: `unidad_actual` (bloque grande:
      `"INDICE"` o `"PORCENTAJE"`) y `bloque_activo` (sub-bloque exacto que se
      está guardando: `"INDICE"`, `"VAR_MENSUAL"`, `"VAR_ANUAL"` o `None`).
    - Cada fila `"SERIE"` trae los encabezados de meses desde la columna B
      (`fila[1:]`, con `enumerate(..., start=1)` de modo que `col_idx=1` apunta a
      la columna B, reportada como `col_idx + 1 = 2` en los errores) y construye
      `mapa_cols_actual` (`dict` —diccionario clave -> valor— `{col_idx: "YYYY-MM"}`),
      rechazando encabezados inválidos o meses repetidos con un `set` (conjunto
      sin duplicados). Ojo: al cambiar entre sub-bloques de `PORCENTAJE` no se
      borra `mapa_cols_actual`, así que reutiliza la última fila `"SERIE"` vista
      en ese bloque.
    - Cada serie requerida (`BCE_SERIES_REQUERIDAS` asigna un `alias` —nombre
      corto interno: `"general"` o `"alimentos"`—) se guarda en `extraidos`
      (`dict` de 3 niveles: `extraidos[bloque][alias][periodo] = float`), y
      `conteos_match` verifica que cada una aparezca exactamente `1` vez por
      bloque (ni `0` = faltante ni `2` = duplicada).

    Fase B — Controles y recálculo cruzado (si algo falla, lanza `ValueError`
    —error por dato inválido— mostrando hasta 30 errores, o `FileNotFoundError`
    al inicio si no existe el `.xlsx`):
    - Para cada uno de los 180 meses (`periodo` en `PERIODOS_PANEL`) y para
      `"general"` y `"alimentos"`, calcula usando `t-1` (`p_m1`, mes anterior) y
      `t-12` (`p_m12`, mismo mes del año anterior) con máxima precisión `float64`
      (número decimal de 64 bits de doble precisión, con ~15–17 dígitos útiles):
        * variación mensual (%) = `(idx_t / idx_{t-1} - 1) * 100`
        * variación anual   (%) = `(idx_t / idx_{t-12} - 1) * 100`
    - Compara con `abs(recalculado - publicado)` (`abs` = valor absoluto, siempre
      positivo) contra `TOLERANCIA_VAR_IPC_PP` (`1e-6` = `0.000001` puntos
      porcentuales —diferencia directa por resta entre dos porcentajes, ej.
      `5.04% - 5.00% = 0.04` puntos porcentuales—). Guarda el valor recalculado
      (no el redondeado del Excel) en `df_ipc`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON MINI-DATOS CON NOMBRE (lee 1 Excel -> todo en RAM; NO escribe disco)
    # ==============================================================================
    # Valores de IPC (Índice de Precios al Consumidor) INVENTADOS solo para seguir
    # cada paso y comprobar la aritmética. (En tu archivo real, como
    # `BCEData-4.2.1-202611302213.xlsx`, la hoja `Cuadro` trae 192 meses en INDICE
    # —`2009-01`..`2024-12`— y 180 meses en variaciones —`2010-01`..`2024-12`—.)
    #
    # ------------------------------------------------------------------------------
    # 1. LO QUE VA ENCONTRANDO EN LA HOJA `Cuadro` (fila por fila):
    #
    #    - Fila 3 (<= 10): "UNIDAD DEL CUADRO: ... JULIO 2025-JUNIO 2026=100"
    #        -> `base_verificada = True`.
    #
    #    - Bloque `UNIDAD: INDICE` -> `unidad_actual = "INDICE"`, `bloque_activo = "INDICE"`:
    #        Fila `SERIE` -> `mapa_cols_actual = {1: "2009-01", ..., 12: "2009-12", 13: "2010-01"}`
    #        (col 1 en Python = columna B de Excel)
    #        Serie `"general"`   (`solo_positivos=True`): 2009-01 = 100.0 | 2009-12 = 104.0 | 2010-01 = 105.04
    #        Serie `"alimentos"` (`solo_positivos=True`): 2009-01 =  95.0 | 2009-12 =  99.5 | 2010-01 = 100.0
    #        -> se guarda en `extraidos["INDICE"]["general"]["2010-01"] = 105.04`, etc.
    #
    #    - Bloque `UNIDAD: PORCENTAJE` -> `unidad_actual = "PORCENTAJE"`, `bloque_activo = None`:
    #        Fila `SERIE` -> `mapa_cols_actual = {..., 13: "2010-01"}`
    #        Sub-bloque variación mensual -> `bloque_activo = "VAR_MENSUAL"` (`solo_positivos=False`):
    #          `"general"`   publicado 2010-01 = 1.0
    #          `"alimentos"` publicado 2010-01 = 0.502513
    #        Sub-bloque variación anual -> `bloque_activo = "VAR_ANUAL"` (`solo_positivos=False`):
    #          `"general"`   publicado 2010-01 = 5.04
    #          `"alimentos"` publicado 2010-01 = 5.263158
    #        Sub-bloque variación acumulada -> `bloque_activo = None` (se ignora).
    #
    #    - Conteo `conteos_match`:
    #        ("INDICE","general")=1, ("INDICE","alimentos")=1,
    #        ("VAR_MENSUAL","general")=1, ("VAR_MENSUAL","alimentos")=1,
    #        ("VAR_ANUAL","general")=1, ("VAR_ANUAL","alimentos")=1  -> OK.
    #
    # ------------------------------------------------------------------------------
    # 2. RECÁLCULO Y CRUCE PARA `periodo = "2010-01"` (`p_m1 = "2009-12"`, `p_m12 = "2009-01"`):
    #
    #    - `alias = "general"`:
    #        calc_vm = (105.04 / 104.0 - 1.0) * 100.0 = 1.0000000000000009%
    #          (el `...0009` es ruido binario normal de `float64`)
    #        diff_vm = abs(1.0000000000000009 - 1.0)  = 8.882e-16 <= 1e-6 -> OK
    #        calc_va = (105.04 / 100.0 - 1.0) * 100.0 = 5.04%
    #        diff_va = abs(5.04 - 5.04)               = 0.0 <= 1e-6       -> OK
    #
    #    - `alias = "alimentos"` (simulando un Excel publicado a 6 decimales):
    #        calc_vm = (100.0 / 99.5 - 1.0) * 100.0   = 0.5025125628...%
    #        diff_vm = abs(0.5025125628... - 0.502513)= 4.372e-07 <= 1e-6 -> OK
    #        calc_va = (100.0 / 95.0 - 1.0) * 100.0   = 5.2631578947...%
    #        diff_va = abs(5.2631578947... - 5.263158)= 1.053e-07 <= 1e-6 -> OK
    #        *(Si el Excel hubiera publicado solo 2 decimales —`0.50`—, la resta daría
    #          `0.00251256... > 1e-6` y dispararía `ValueError`.)*
    #
    # ------------------------------------------------------------------------------
    # 3. LO QUE DEVUELVE (3 objetos en RAM; cero archivos escritos en disco):
    #
    #    - Objeto 1 (`df_ipc`, 180 filas × 7 columnas en corrida real; aquí 1 fila):
    #        periodo                       = "2010-01"
    #        ipc_general                   = 105.04
    #        ipc_general_var_mensual_pct   = 1.0000000000000009  (recalculada, no `pub_vm`)
    #        ipc_general_var_anual_pct     = 5.04
    #        ipc_alimentos                 = 100.0
    #        ipc_alimentos_var_mensual_pct = 0.5025125628...
    #        ipc_alimentos_var_anual_pct   = 5.2631578947...
    #    - Objeto 2 (`max_diff_vm`): max(8.882e-16, 4.372e-07) = 4.372e-07 (`float`)
    #    - Objeto 3 (`max_diff_va`): max(0.0, 1.053e-07)       = 1.053e-07 (`float`)
    # ==============================================================================
    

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
        unidad_actual: str | None = None  # Semáforo externo: `"INDICE"` o `"PORCENTAJE"`.
        bloque_activo: str | None = None  # Semáforo fino: `"INDICE"`, `"VAR_MENSUAL"`, `"VAR_ANUAL"` o `None`.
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
            clave_a = _normalizar_clave(fila[0])  # Columna A normalizada (donde van los títulos y series).
            if not clave_a:
                continue

            # Verificación del año base oficial en las primeras 10 filas de la pestaña.
            if row_idx <= 10 and clave_a.startswith("UNIDAD DEL CUADRO:"):
                if BASE_IPC_ESPERADA in clave_a:
                    base_verificada = True
                else:
                    errores.append(
                        f"Base oficial IPC inesperada en fila {row_idx}: {fila[0]!r} "
                        f"(se esperaba '{BASE_IPC_ESPERADA}')"
                    )
                continue

            # Cambio de bloque mayor: `UNIDAD: INDICE` o `UNIDAD: PORCENTAJE`.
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

            # Fila `"SERIE"`: contiene los encabezados de meses (`Ene 2006`, ..., `Dic 2024`) desde col B.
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

            # Dentro de `PORCENTAJE`, activamos o apagamos el sub-bloque según el subtítulo.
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
                    bloque_activo = None  # Ignoramos la variación acumulada en lo que resta del bloque.
                    continue

            # Si estamos en un bloque activo y la fila corresponde a `IPC General` o `Alimentos`, la leemos.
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

                # Para `INDICE` exigimos 192 meses (2009..2024) y valores > 0; para variaciones, 180 meses (pueden ser negativos).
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

    # Validaciones estructurales post-lectura (base oficial, presencia única y cero meses faltantes).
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

    # Recálculo y verificación cruzada de variaciones mensuales y anuales para los 180 meses (2010-01..2024-12).
    filas_ipc: list[dict[str, object]] = []
    max_diff_vm = 0.0
    max_diff_va = 0.0

    for periodo in PERIODOS_PANEL:
        p_m1 = _periodo_anterior(periodo, meses=1)  # Mes inmediatamente anterior (t - 1).
        p_m12 = _periodo_anterior(periodo, meses=12)  # Mismo mes del año anterior (t - 12).
        fila_out: dict[str, object] = {"periodo": periodo}

        for alias in ("general", "alimentos"):
            idx_t = extraidos["INDICE"][alias][periodo]
            idx_m1 = extraidos["INDICE"][alias][p_m1]
            idx_m12 = extraidos["INDICE"][alias][p_m12]

            # Fórmulas estándar de tasa de inflación mensual e interanual (%):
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

            # Guardamos nuestra variación recalculada (precisión float64 completa, sin redondeo prematuro).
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


#REESS Registro Estadístico de Empleo en la Seguridad Social
def _extraer_encabezado_temporal_reess(
    ws: openpyxl.worksheet.worksheet.Worksheet,
    *,
    hoja: str,
    col_inicio_datos: int,
    errores: list[str],
) -> tuple[int | None, dict[int, str], list[tuple[int, tuple[object, ...]]]]:
    """Busca en una pestaña de Excel la fila donde están los encabezados de mes
    del REESS (Registro Estadístico de Empleo en la Seguridad Social, operación
    del INEC —Instituto Nacional de Estadística y Censos— hecha principalmente
    con registros de afiliados al IESS —Instituto Ecuatoriano de Seguridad
    Social—), arma el mapa de columnas para `2010-01`..`2024-12` y entrega las
    filas de datos que vienen debajo sin volver a abrir la pestaña desde cero.

    Por qué existe:
    En las 8 hojas del Excel del REESS (Registro Estadístico de Empleo en la
    Seguridad Social), los títulos y subtítulos de arriba cambian de alto, pero
    siempre aparece una fila con meses (ej. `ene.-09`, `feb.-09`, ..., `dic.-24`)
    desde la columna C (`col_inicio_datos=2` en hojas nacionales) o columna D
    (`col_inicio_datos=3` en hojas provinciales).

    Firma y tipos de datos:
    - `ws`: objeto `Worksheet` (una pestaña individual de `openpyxl`, librería
      de Python para leer/escribir archivos `.xlsx`).
    - `*`: obliga a pasar los siguientes argumentos por nombre.
    - `hoja: str` (cadena de texto): nombre de la pestaña (ej. `"1_1_5"`), usado
      para identificarla en los mensajes de error.
    - `col_inicio_datos: int` (número entero): índice de columna en base 0
      (A=`0`, B=`1`, C=`2`, D=`3`) donde empiezan los meses.
    - `errores: list[str]` (lista mutable de textos recibida por referencia:
      `mutable` = modificable por dentro, así que cada `errores.append(...)`
      —"agregar al final"— añade el mensaje directo a la lista de quien llamó
      a esta función, sin tener que devolverla).
    - Devuelve una `tuple` (tupla: grupo fijo y ordenado entre paréntesis) de
      3 elementos en memoria RAM (memoria temporal mientras corre el programa):
      1. `int | None`: número de fila del encabezado (base 1, igual que Excel),
         o `None` (vacío en Python) si no se encontró.
      2. `dict[int, str]` (diccionario: tabla clave -> valor): `{col_idx: "YYYY-MM"}`
         con las columnas base 0 que caen dentro de `2010-01`..`2024-12`.
      3. `list[tuple[int, tuple[object, ...]]]` (lista de pares `(num_fila, celdas)`
         donde `object` = cualquier tipo de dato: texto, número o vacío): todas
         las filas que quedan debajo del encabezado.

    Qué toca en disco vs. RAM:
    NO escribe, crea ni borra nada en disco. Avanza sobre la pestaña ya abierta
    con un `iterador` (puntero de lectura que entrega una fila a la vez y
    recuerda dónde se quedó), usando `ws.iter_rows(values_only=True)` (lee solo
    los valores de cada celda, sin estilos ni colores) y `enumerate(..., start=1)`
    (numera cada fila desde `1` como Excel). Al final, `list(iterador)` pasa
    todas las filas restantes a una lista en RAM (ya no es *streaming* —lectura
    fila a fila sin acumular— en esa última línea).

    Paso a paso:
    1. Salta filas vacías o más cortas que `col_inicio_datos`.
    2. Toma `muestra = fila[col_inicio_datos : col_inicio_datos + 6]` (rebanada o
       *slice*: las primeras 6 celdas de datos; el límite derecho no se incluye).
       Si `any(...)` ("alguno": basta que una celda cumpla) detecta al menos un
       mes válido con `_parsear_periodo_reess` (función auxiliar definida fuera
       de este bloque), fija `fila_header_idx = row_idx` y recorre toda la fila
       desde `col_inicio_datos` hasta el final:
       - Celdas vacías o con solo espacios (`_limpiar_espacios`, auxiliar externa)
         se saltan con `continue` (pasa a la siguiente columna).
       - Encabezados no válidos anotan error con `col {col_idx + 1}` (base 1,
         igual que Excel) y `{celda!r}` (`repr`: muestra comillas/tipo real, ej.
         `'Total'`).
       - `periodos_vistos` (`set`, conjunto sin duplicados) registra TODOS los
         periodos válidos —también fuera de 2010–2024, como `2009-01`— para
         detectar duplicados.
       - Solo si el periodo está en `PERIODOS_PANEL_SET` (conjunto externo con
         los 180 meses `"2010-01"`..`"2024-12"`) se guarda en `mapa_cols`.
       - Ejecuta `break` (sale del bucle dejando el `iterador` parado justo en
         la fila siguiente).
    3. Si nunca halló fila de meses (`fila_header_idx is None`), agrega error y
       devuelve `(None, {}, [])` de inmediato.
    4. Calcula `faltantes = sorted(PERIODOS_PANEL_SET - set(mapa_cols.values()))`
       (resta de conjuntos para hallar meses ausentes, ordenada con `sorted`;
       si hay faltantes, anota el conteo y hasta 5 ejemplos `[:5]`, pero NO corta
       la ejecución).
    5. Recoge `filas_restantes = list(iterador)` (todas las filas debajo del
       encabezado) y devuelve `(fila_header_idx, mapa_cols, filas_restantes)`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON MINI-DATOS CON NOMBRE (todo en RAM; disco intacto)
    # ==============================================================================
    # Para que quepa entero a la vista, en este ejemplo suponemos una hoja `"1_1_5"`
    # (nacional, `col_inicio_datos=2`, o sea columna C) y acortamos hipotéticamente
    # `PERIODOS_PANEL_SET` a solo 3 meses: `{"2010-01", "2010-02", "2010-03"}`.
    # (En tu corrida real son 180 meses `2010-01`..`2024-12`: si `ene.-09` está en
    #  índice `2` —col C—, `2010-01` queda en índice `14` y `2024-12` en índice `193`.)
    #
    # ------------------------------------------------------------------------------
    # 1. ENTRADA (`ws` abierta con 6 filas):
    #    Fila 1: ("REESS - EMPLEO REGISTRADO",)                    -> len=1 <= 2, se salta
    #    Fila 2: ("Periodo 2009-2025", None, None)                 -> muestra=(None,), no hay mes
    #    Fila 3: (None, None, None, None)                          -> muestra=(None, None), no hay mes
    #    Fila 4: ("Codigo"[0], "Categoria"[1], "ene.-09"[2], "dic.-09"[3],
    #             "ene.-10"[4], "feb.-10"[5], "ene.-10"[6], "Total"[7], "ene.-25"[8])
    #    Fila 5: ("T0", "Total empleo registrado", 100, 105, 110, 112, 999, 1000, 120)
    #    Fila 6: ("FUENTE: IESS", None, None, None, None, None, None, None, None)
    #    *(Los números entre corchetes son `col_idx` en base 0: 0=A, 1=B, 2=C, ..., 8=I.)*
    #
    # ------------------------------------------------------------------------------
    # 2. QUÉ HACE EN FILA 4:
    #    - `muestra` = fila[2:8] -> ("ene.-09", "dic.-09", "ene.-10", "feb.-10", "ene.-10", "Total")
    #      `any(...)` da `True` -> `fila_header_idx = 4`.
    #    - Recorre `col_idx` de `2` a `8`:
    #        idx 2 ("ene.-09") -> periodo="2009-01" (se añade a `periodos_vistos`; NO entra a `mapa_cols`)
    #        idx 3 ("dic.-09") -> periodo="2009-12" (igual: fuera del panel requerido)
    #        idx 4 ("ene.-10") -> periodo="2010-01" (entra a `mapa_cols[4] = "2010-01"`)
    #        idx 5 ("feb.-10") -> periodo="2010-02" (entra a `mapa_cols[5] = "2010-02"`)
    #        idx 6 ("ene.-10") -> periodo="2010-01" (YA está en `periodos_vistos` -> error duplicado)
    #        idx 7 ("Total")   -> `_parsear_periodo_reess` da `None` -> error en `col 8` (H en Excel)
    #        idx 8 ("ene.-25") -> periodo="2025-01" (se añade a `periodos_vistos`; NO entra a `mapa_cols`)
    #    - `break` detiene el bucle justo al terminar la fila 4.
    #    - `faltantes` = `{"2010-01","2010-02","2010-03"} - {"2010-01","2010-02"}` = `["2010-03"]`
    #      -> agrega error, pero sigue adelante.
    #    - `list(iterador)` recoge automáticamente filas 5 y 6 (no relee filas 1..4).
    #
    # ------------------------------------------------------------------------------
    # 3. LO QUE DEVUELVE (tupla de 3 elementos en RAM) + `errores` modificada afuera:
    #    - `fila_header_idx`: 4
    #    - `mapa_cols`:       {4: "2010-01", 5: "2010-02"}
    #    - `filas_restantes`: [
    #          (5, ("T0", "Total empleo registrado", 100, 105, 110, 112, 999, 1000, 120)),
    #          (6, ("FUENTE: IESS", None, None, None, None, None, None, None, None)),
    #      ]
    #    - `errores` (lista recibida, actualizada in situ):
    #          [
    #            "REESS 1_1_5 fila 4: periodo duplicado 2010-01",
    #            "REESS 1_1_5 fila 4 col 8: encabezado temporal invalido ('Total')",
    #            "REESS 1_1_5: faltan 1 periodos requeridos (ej. ['2010-03'])",
    #          ]
    #
    # 4. OTROS CASOS RÁPIDOS:
    #    - Sin fila de meses (o si el 1er mes está en `col_inicio_datos + 6` o más):
    #        devuelve `(None, {}, [])` y anota `"REESS 1_1_5: no se encontro fila de encabezados temporales"`.
    #    - `"ene.-09"` repetido en fila 1 (aunque 2009 no se guarde en `mapa_cols`):
    #        anota `"REESS 1_1_5 fila 1: periodo duplicado 2009-01"`.
    # ==============================================================================
    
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
                # Solo guardamos en `mapa_cols` los 180 meses dentro de nuestra ventana 2010-2024
                # (los meses de 2009 o 2025/2026 que existan en el Excel se ignoran ordenadamente).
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

    # Como el bucle se detuvo con `break` justo en los encabezados, `list(iterador)` lee
    # automáticamente el resto de filas que vienen debajo.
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
    """Lee una pestaña nacional del REESS (Registro Estadístico de Empleo en la
    Seguridad Social, operación del INEC —Instituto Nacional de Estadística y
    Censos— basada principalmente en registros de afiliados al IESS —Instituto
    Ecuatoriano de Seguridad Social—) con cifras del total del país: hojas de
    conteo de personas (`1_1_5`, `2_0_3`, `2_4_3`, números enteros) y hojas
    salariales en USD —dólares estadounidenses— (`4_2_3` sueldo promedio y
    `5_1_3` masa salarial, números con decimales). En estas hojas, la columna B
    trae el nombre de cada fila y desde la columna C en adelante van los meses.

    Trabaja únicamente en memoria RAM (memoria temporal mientras corre el
    programa) sobre la pestaña ya abierta (`ws`): NO crea, edita ni borra
    archivos en disco.

    Firma y parámetros:
    - `ws`: objeto `Worksheet` (una pestaña individual de `openpyxl`, librería
      de Python para leer/escribir archivos `.xlsx`).
    - `*`: obliga a pasar los demás argumentos por nombre.
    - `hoja: str` (`str` = cadena de texto): nombre de la pestaña (ej. `"4_2_3"`)
      para identificarla en los mensajes de error.
    - `vocabulario: frozenset[str]` (`frozenset` = conjunto *inmutable*, es decir,
      que no se puede modificar después de crearse, de textos sin duplicados):
      lista cerrada de TODAS las etiquetas legales de esa hoja, incluyendo filas
      reconocidas que no se van a guardar (como `"6_VOLUNTARIOS"`).
    - `filas_consumidas: frozenset[str]`: subconjunto de `vocabulario` con las
      etiquetas cuyos 180 números mensuales SÍ se extraen y devuelven.
    - `tipo_valor: str`: `"int"` para enteros positivos (`> 0`, personas) o
      `"float"` para decimales positivos (`> 0`, dólares); ojo: cualquier texto
      distinto de `"int"` cae al `else:` y se lee como decimal.
    - `errores: list[str]` (lista *mutable* —editable por dentro— recibida por
      referencia): cada `errores.append(...)` ("agregar al final") suma mensajes
      directo a la lista de quien llamó a esta función, sin devolverla.
    - Devuelve `dict[str, dict[str, int | float]]` (diccionario anidado —tabla
      clave -> valor dentro de otra—): `{etiqueta: {"YYYY-MM": numero}}`, donde
      cada valor es `int` (entero) o `float` (decimal).

    Paso a paso:
    1. Llama a `_extraer_encabezado_temporal_reess(...)` (auxiliar de arriba) con
       `col_inicio_datos=2` (índice en base 0: A=`0`, B=`1`, C=`2`, donde
       empiezan los meses) para obtener `mapa_cols` (`{col_idx: "YYYY-MM"}` para
       `2010-01`..`2024-12`) y `filas_datos` (las filas que quedan debajo).
       El `_` descarta el primer valor (número de fila del encabezado), que aquí
       no se usa. Si `mapa_cols` llega vacío (`{}`), devuelve `{}` de inmediato
       sin revisar `filas_consumidas`.
    2. Prepara `resultados` (diccionario vacío) y `etiquetas_vistas: set[str]`
       (`set` = conjunto *mutable* sin repetidos) para detectar filas duplicadas.
    3. Recorre `filas_datos` fila por fila (`row_idx` = número de fila de Excel):
       - `_es_fila_vacia(fila)`: si todas las celdas son vacías o espacios, salta
         a la siguiente fila con `continue`.
       - `celda_b = fila[1] if len(fila) > 1 else None`: toma la columna B
         (índice `1` en base 0) o `None` (vacío en Python) si la fila es más
         corta que 2 celdas.
       - `clave_b = _normalizar_clave(celda_b)`: limpia espacios y pasa a
         mayúsculas sin tildes ni `Ñ` (auxiliar definida fuera). Si queda vacía,
         revisa con `any(...)` ("alguno": basta que una celda cumpla) y
         `_limpiar_espacios(...)` (quita espacios sobrantes) si hay datos en
         alguna columna de `mapa_cols` (`2010-2024`); si los hay, anota error y
         salta con `continue`.
       - `_es_fila_pie_reess(clave_b)`: si empieza por `"FUENTE:"` o `"NOTAS:"`,
         ejecuta `break` (sale del bucle y deja de leer lo que siga abajo).
       - Comprueba que `clave_b` esté en `vocabulario` (`{celda_b!r}` usa `repr`
         para mostrar comillas y tipo real, ej. `'Fila inesperada'`) y que no se
         haya repetido en `etiquetas_vistas`; si falla, anota error y salta.
       - Si `clave_b` SÍ es legal pero NO está en `filas_consumidas`, la ignora.
       - Si SÍ está en `filas_consumidas`, recorre `mapa_cols.items()` (pares
         `(col_idx, periodo)`) y *parsea* ("analiza y convierte" a número real)
         cada celda con `_parsear_entero_reess(..., permitir_cero=False)` (exige
         entero `> 0`) si `tipo_valor == "int"`, o con `_parsear_flotante_reess`
         (exige `int`/`float` finito `> 0`) en caso contrario. Si una celda
         lanza `ValueError` (error por dato inválido), lo agrega a `errores` y
         continúa; al terminar la fila guarda `resultados[clave_b] = serie`
         (aunque haya quedado incompleta por algún error).
    4. `for requerida in sorted(filas_consumidas):` (`sorted` = orden alfabético
       para que los errores salgan siempre en el mismo orden): verifica que cada
       fila pedida exista como llave en `resultados`; si falta, anota error.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON MINI-DATOS CON NOMBRE (todo en RAM; disco intacto)
    # ==============================================================================
    # Para que quepa entero a la vista, simulamos la hoja `"4_2_3"` (sueldo promedio
    # en USD, `tipo_valor="float"`) recortada a 2 meses (`2010-01` y `2010-02`):
    #
    # ------------------------------------------------------------------------------
    # 1. ENTRADAS QUE RECIBE:
    #    - `mapa_cols` (devuelto por `_extraer_encabezado_temporal_reess`):
    #        {2: "2010-01", 3: "2010-02"}   (2 = col C, 3 = col D)
    #    - `vocabulario`      = frozenset({"TOTAL SUELDO CORRIENTE MEDIO", "6_VOLUNTARIOS"})
    #    - `filas_consumidas` = frozenset({"TOTAL SUELDO CORRIENTE MEDIO"})
    #    - `filas_datos` (8 filas debajo del encabezado):
    #        Fila  7: (None, None, None, None)                                -> vacía: se salta
    #        Fila  8: ("T", "Total sueldo corriente medio", 512.34, 515.60)   -> válida y consumida
    #        Fila  9: ("6", "6_Voluntarios", 300.00, 305.00)                  -> legal, NO consumida: se salta
    #        Fila 10: ("X", "Fila inesperada", 10.0, 20.0)                    -> fuera de vocabulario -> error
    #        Fila 11: ("T", "TOTAL SUELDO CORRIENTE MEDIO", 999.0, 999.0)     -> repetida -> error
    #        Fila 12: ("",  None, 123.45, None)                               -> col B vacía con dato en col C -> error
    #        Fila 13: ("",  "Fuente: IESS", None, None)                       -> pie de página -> `break`
    #        Fila 14: ("Z", "Nota tardia fuera de vocabulario", 1.0, 2.0)     -> ni se lee por el `break`
    #
    # ------------------------------------------------------------------------------
    # 2. LO QUE DEVUELVE EN RAM + `errores` ACTUALIZADA (disco sin cambios):
    #    - `resultados`:
    #        {"TOTAL SUELDO CORRIENTE MEDIO": {"2010-01": 512.34, "2010-02": 515.6}}
    #      *(Python imprime `515.60` como `515.6` al ser un `float`.)*
    #    - `errores` (modificada dentro de la lista recibida):
    #        [
    #          "REESS 4_2_3 fila 10: etiqueta fuera de vocabulario cerrado ('Fila inesperada' -> 'FILA INESPERADA')",
    #          "REESS 4_2_3 fila 11: etiqueta duplicada 'TOTAL SUELDO CORRIENTE MEDIO'",
    #          "REESS 4_2_3 fila 12: col B vacia con datos no vacios en ventana 2010-2024",
    #        ]
    #
    # 3. OTROS CASOS RÁPIDOS (para ver qué pasa en bordes):
    #    - Hoja `"1_1_5"` (`tipo_valor="int"`), fila `("T", "Total empleo registrado", 2500000, 2510000.0)`:
    #        -> `{"TOTAL EMPLEO REGISTRADO": {"2010-01": 2500000, "2010-02": 2510000}}` (ambos `int`).
    #    - Fila 8 con `("T", "Total sueldo corriente medio", 512.34, "N/D")`:
    #        -> `resultados = {"TOTAL SUELDO CORRIENTE MEDIO": {"2010-01": 512.34}}` (parcial)
    #        -> `errores` agrega `"REESS 4_2_3/TOTAL SUELDO CORRIENTE MEDIO/2010-02: se esperaba int/float en hoja salarial REESS, recibido str"`,
    #           pero NO agrega `"falta fila requerida"`.
    #    - `mapa_cols = {}` -> devuelve `{}` sin verificar `filas_consumidas`.
    #    - `filas_consumidas` con una etiqueta que no está en `vocabulario` (ej. `"OTRA COSA"`):
    #        -> nunca entra a `resultados` y anota `"etiqueta fuera de vocabulario cerrado"`
    #           (si aparece en la hoja) + `"REESS 4_2_3: falta fila requerida 'OTRA COSA'"`.
    # ==============================================================================
    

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
        celda_b = fila[1] if len(fila) > 1 else None  # Columna B en Excel (índice 1 en Python).
        clave_b = _normalizar_clave(celda_b)
        if not clave_b:
            # Si la columna B está vacía pero sí hay números en las columnas de meses, avisamos error.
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
            break  # Llegamos a las notas al pie (`Fuente:` / `Notas:`): dejamos de leer la hoja.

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

        # Es una etiqueta legal reconocida (ej. `"6_VOLUNTARIOS"`), pero no la necesitamos.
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
    """Lee una pestaña provincial del REESS (Registro Estadístico de Empleo en
    la Seguridad Social, operación del INEC —Instituto Nacional de Estadística y
    Censos— construida principalmente con registros de afiliados al IESS
    —Instituto Ecuatoriano de Seguridad Social—): hojas `1_1_8` (empleo total),
    `2_1_4` (solo sector privado) y `2_2_4` (solo sector público).

    Trabaja únicamente en memoria RAM (memoria temporal mientras corre el
    programa) sobre la pestaña ya abierta (`ws`): NO crea, edita ni borra
    archivos en disco. Tampoco verifica aquí sumas contra el total (solo separa,
    valida formato y devuelve las series).

    Estructura esperada de las 3 hojas:
    - Columna B (`fila[1]`, índice base 0): código DPA (División
      Político-Administrativa: código único oficial del INEC de 2 dígitos para
      identificar cada provincia —`"01"` Azuay .. `"24"` Santa Elena— más `"90"`
      para ZND —Zonas No Delimitadas, territorios que históricamente no estaban
      asignados a una provincia definitiva—), o una etiqueta residual/total
      (`"Z0_Nocla_ubicacion"`, `"Z1_Domestico"`, `"Z2_Campesino"`,
      `"Total empleo registrado"`, etc.).
    - Columna C (`fila[2]`): nombre de la provincia (se compara contra
      `catalogo_24_provincias` para detectar si cambió un código o nombre; en
      filas residuales o de total no se revisa porque suelen estar combinadas
      en `B:C`).
    - Columna D en adelante (`col_inicio_datos=3`, porque A=0, B=1, C=2, D=3):
      los 180 valores mensuales (`2010-01`..`2024-12`).

    Firma y parámetros:
    - `ws`: objeto `Worksheet` (pestaña individual de `openpyxl`, librería de
      Python para leer/escribir archivos `.xlsx`).
    - `*`: obliga a pasar los siguientes parámetros por nombre.
    - `hoja: str` (`str` = cadena de texto): nombre de la pestaña (ej. `"1_1_8"`)
      para los mensajes de error.
    - `es_total_1_1_8: bool` (`bool` = booleano `True`/`False`): `True` solo en
      `1_1_8` (usa `VOCABULARIO_REESS_1_1_8` y SÍ exige y lee `"Z1_DOMESTICO"` y
      `"Z2_CAMPESINO"`). `False` en `2_1_4` y `2_2_4` (usa
      `VOCABULARIO_REESS_PROVINCIAL_SECTOR` y salta `"Z1_DOMESTICO"` y
      `"Z2_CAMPESINO"` sin revisar si traen celdas vacías).
    - `catalogo_24_provincias: dict[str, str]` (`dict` = diccionario clave ->
      valor): `{"01": "AZUAY", ..., "24": "SANTA ELENA"}` venido del `.parquet`
      de población (códigos DPA -> nombres limpios en mayúsculas).
    - `errores: list[str]` (lista *mutable* —editable por dentro— recibida por
      referencia): cada `errores.append(...)` ("agregar al final") suma mensajes
      directo a la lista de quien llamó a la función.
    - Devuelve una `tuple` (tupla: grupo fijo y ordenado de 3 elementos entre
      paréntesis) en RAM: `(provincias_data, residuos_data, meses_no_nulos)`,
      donde `int` = número entero sin decimales:
      1. `provincias_data` (`dict[str, dict[str, int]]`):
         `{codigo_dpa_2_digitos: {"YYYY-MM": personas_int}}` para las 24 provincias.
      2. `residuos_data` (`dict[str, dict[str, int]]`):
         `{clave_residual_o_total: {"YYYY-MM": personas_int}}` para `"90"`
         (ZND), `"Z0_NOCLA_UBICACION"`, `"TOTAL EMPLEO REGISTRADO"` y, solo en
         `1_1_8`, `"Z1_DOMESTICO"` y `"Z2_CAMPESINO"`.
      3. `meses_no_nulos` (`dict[str, int]`): cuántos meses tuvieron dato
         explícito (en `"90"` y `"Z0_NOCLA_UBICACION"`, un `0` escrito SÍ cuenta,
         pero una celda vacía o con solo espacios se guarda como `0` y NO cuenta;
         en `"TOTAL EMPLEO REGISTRADO"` no se registra conteo).

    Paso a paso:
    1. Llama a `_extraer_encabezado_temporal_reess(...)` con `col_inicio_datos=3`
       (col D) para obtener `mapa_cols` (`{col_idx: "YYYY-MM"}`) y `filas_datos`
       (el `_` descarta el número de fila del encabezado). Si `mapa_cols` llega
       vacío, devuelve `({}, {}, {})` sin revisar filas faltantes.
    2. Recorre `filas_datos` con `claves_vistas: set[str]` (`set` = conjunto sin
       duplicados que mezcla códigos DPA y etiquetas residuales):
       - `_es_fila_vacia(fila)`: salta filas totalmente en blanco (`continue`).
       - Si columna B normalizada (`_normalizar_clave`, auxiliar que quita
         espacios, tildes y `Ñ` -> `N` en mayúsculas) está vacía, usa `any(...)`
         ("alguno") y `_limpiar_espacios(...)` para avisar si igual hay datos en
         las columnas de `mapa_cols`.
       - `_es_fila_pie_reess(clave_b)`: corta la lectura (`break`) si empieza
         por `"FUENTE:"` o `"NOTAS:"`.
    3. Caso A — `_normalizar_dpa_provin_reess(celda_b)` devuelve un código de 2
       dígitos (no `None`, donde `None` = vacío en Python):
       - Rechaza códigos duplicados (ej. `1` y `"01"` en filas distintas).
       - Subcaso A1 (está en `catalogo_24_provincias`): compara nombre en col C
         contra el catálogo (si difiere anota error, pero igual guarda la fila),
         y parsea ("analiza y convierte") cada mes con `_parsear_entero_reess(...,
         permitir_cero=False)` (exige entero `> 0`).
       - Subcaso A2 (es `DPA_PROVIN_ZND`, `"90"`): vacío o espacios -> `0` (sin
         sumar a `nn_znd`); si hay dato, exige entero `>= 0` (`permitir_cero=True`)
         y suma `nn_znd += 1`.
       - Cualquier otro código (ej. `"00"` o `"25"`..`"99"`): anota error de
         código DPA (División Político-Administrativa) inválido.
    4. Caso B — no es código numérico DPA (fila residual o de total):
       - Exige que `clave_b` esté en `vocab_residuos` (`frozenset` —conjunto
         inmutable— cerrado; `{celda_b!r}` usa `repr` para mostrar comillas/tipo
         real) y que no esté repetida en `claves_vistas`.
       - `"Z3_SEMICONTRIBUYENTE"`, `"Z4_VOLUNTARIO"` y `"TOTAL AFILIADOS IESS"`:
         reconocidas como legales pero ignoradas (`continue`).
       - `"Z1_DOMESTICO"` y `"Z2_CAMPESINO"`: se ignoran si `es_total_1_1_8` es
         `False`; si es `True`, exigen entero `> 0` (`permitir_cero=False`).
       - `"Z0_NOCLA_UBICACION"`: misma regla que `"90"` (vacío -> `0` sin sumar a
         `nn_z0`; dato explícito `>= 0` sí suma `nn_z0 += 1`).
       - `"TOTAL EMPLEO REGISTRADO"`: exige entero `> 0` (`permitir_cero=False`)
         y se guarda en `residuos_data` (no en `meses_no_nulos`).
    5. Al final, usando `set(...)` y resta de conjuntos con `sorted(...)`
       (ordenado), comprueba que no falte ninguna de las 24 provincias ni ninguna
       fila de `requeridas_res` (`5` claves si `es_total_1_1_8=True`; `3` si `False`).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON MINI-DATOS CON NOMBRE (todo en RAM; disco intacto)
    # ==============================================================================
    # Simulamos la hoja `"1_1_8"` (`es_total_1_1_8=True`, empleo total) recortada a
    # 2 provincias reales —"01" Azuay y "17" Pichincha— y 2 meses (`2010-01` y `2010-02`).
    # Cantidades de personas INVENTADAS para ver cada rama y cada contador con claridad.
    # (En tu corrida real son las 24 provincias `"01"`..`"24"` × 180 meses.)
    #
    # ------------------------------------------------------------------------------
    # 1. ENTRADAS:
    #    - `catalogo_24_provincias` = {"01": "AZUAY", "17": "PICHINCHA"}
    #    - `mapa_cols`              = {3: "2010-01", 4: "2010-02"}   (3=col D, 4=col E)
    #    - `filas_datos` (col A[0], col B[1], col C[2], col D[3], col E[4]):
    #        Fila  7: (None, 1,                       "Azuay",               100000, 101000)   # int `1` -> "01"
    #        Fila  8: (None, "17",                    "Pichincha",           500000, 502000.0) # float .0 -> int
    #        Fila  9: (None, "90",                    "Zonas No Delimitadas", None,  250)      # None -> 0 (no cuenta)
    #        Fila 10: (None, "Z0_Nocla_ubicacion",    None,                  0,      "  ")     # 0 sí cuenta; "  " no
    #        Fila 11: (None, "Z1_Domestico",          None,                  4000,   4050)     # > 0 obligatorio
    #        Fila 12: (None, "Z2_Campesino",          None,                  1000,   1010)     # > 0 obligatorio
    #        Fila 13: (None, "Z3_Semicontribuyente",  None,                  300,    310)      # ignorada
    #        Fila 14: (None, "Total empleo registrado", None,                605000, 608310)   # > 0; no va a meses_no_nulos
    #        Fila 15: (None, "Fuente: IESS",          None,                  None,   None)     # pie -> `break`
    #    *(En las filas 10..14 el `None` en col C representa la celda combinada `B:C`.)*
    #
    # ------------------------------------------------------------------------------
    # 2. LO QUE DEVUELVE EN RAM (tupla de 3 diccionarios; `errores` queda `[]`; disco intacto):
    #    *(Cifras de personas INVENTADAS en el ejemplo; `"YYYY-MM"` = año-mes y el
    #      número que le sigue es la cantidad de personas con empleo registrado en ese
    #      mes para la hoja `1_1_8` —total—; en `2_1_4` es privado y en `2_2_4` público.
    #      `DPA` = División Político-Administrativa, código único oficial del INEC de
    #      2 dígitos por provincia.)*
    #
    #    - `provincias_data` (`{codigo_DPA_provincia: {mes: personas}}`):
    #        {
    #          "01": {                         # código DPA "01" = provincia de Azuay
    #            "2010-01": 100000,            # ene 2010: 100,000 personas
    #            "2010-02": 101000,            # feb 2010: 101,000 personas
    #          },
    #          "17": {                         # código DPA "17" = provincia de Pichincha
    #            "2010-01": 500000,            # ene 2010: 500,000 personas
    #            "2010-02": 502000,            # feb 2010: 502,000 personas
    #          },
    #        }
    #
    #    - `residuos_data` (`{codigo_o_etiqueta: {mes: personas}}` — categorías sin
    #      provincia oficial de "01".."24" + el total general de la hoja):
    #        {
    #          "90": {                         # código DPA especial "90" = ZND (Zonas No Delimitadas: límites/jurisdicción pendientes)
    #            "2010-01": 0,                 # ene 2010: 0 personas (celda vacía `None` rellenada con 0)
    #            "2010-02": 250,               # feb 2010: 250 personas con dato explícito
    #          },
    #          "Z0_NOCLA_UBICACION": {         # etiqueta REESS: provincia no determinada
    #            "2010-01": 0,                 # ene 2010: 0 personas (el `0` SÍ estaba escrito en Excel)
    #            "2010-02": 0,                 # feb 2010: 0 personas (celda `"  "` solo espacios, rellenada con 0)
    #          },
    #          "Z1_DOMESTICO": {               # etiqueta REESS: sector Doméstico (sin ubicación geográfica; solo se lee en `1_1_8`)
    #            "2010-01": 4000,              # ene 2010: 4,000 personas
    #            "2010-02": 4050,              # feb 2010: 4,050 personas
    #          },
    #          "Z2_CAMPESINO": {               # etiqueta REESS: sector Campesino / Seguro Social Campesino (sin ubicación; solo en `1_1_8`)
    #            "2010-01": 1000,              # ene 2010: 1,000 personas
    #            "2010-02": 1010,              # feb 2010: 1,010 personas
    #          },
    #          "TOTAL EMPLEO REGISTRADO": {    # total reportado en la hoja (suma ilustrativa en este ejemplo)
    #            "2010-01": 605000,            # ene 2010: 100000 + 500000 + 0 + 0 + 4000 + 1000
    #            "2010-02": 608310,            # feb 2010: 101000 + 502000 + 250 + 0 + 4050 + 1010
    #          },
    #        }
    #
    #    - `meses_no_nulos` (`{codigo_o_etiqueta: cantidad_de_meses_con_dato_explicito}`):
    #        {
    #          "01": 2,                        # Azuay: 2 de 2 meses con número explícito
    #          "17": 2,                        # Pichincha: 2 de 2 meses con número explícito
    #          "90": 1,                        # ZND: 1 de 2 meses (solo feb 2010 = 250; ene era `None` vacío)
    #          "Z0_NOCLA_UBICACION": 1,        # Provincia no determinada: 1 de 2 meses (ene traía `0` escrito; feb era `"  "`)
    #          "Z1_DOMESTICO": 2,              # Sector Doméstico: 2 de 2 meses con número explícito
    #          "Z2_CAMPESINO": 2,              # Sector Campesino: 2 de 2 meses con número explícito
    #        }
    #        *("TOTAL EMPLEO REGISTRADO" no se incluye en `meses_no_nulos` porque el
    #          código no lo agrega a ese diccionario.)*
    # ------------------------------------------------------------------------------
    # 3. CASOS BORDE RÁPIDOS:
    #    - `"01"` con col C `"OTRO NOMBRE"` -> anota error nominal, PERO igual guarda `"01"` en `provincias_data`.
    #    - Fila con `1` (`int`) y luego otra con `"01"` (`str`) -> `codigo DPA duplicado '01'`.
    #    - `"00"` o `"25"` -> `codigo DPA provincial invalido`.
    #    - `"90"` con `"N/D"` -> anota `tipo no soportado (str)`, no guarda ese mes ni suma a `meses_no_nulos["90"]`.
    #    - `es_total_1_1_8=False` (hojas `2_1_4`/`2_2_4`): salta `Z1_DOMESTICO` y `Z2_CAMPESINO` aunque traigan datos.
    #    - `mapa_cols={}` -> devuelve `({}, {}, {})` sin reportar faltantes.
    # ==============================================================================
    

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
        celda_b = fila[1] if len(fila) > 1 else None  # Columna B (código DPA o etiqueta residual).
        celda_c = fila[2] if len(fila) > 2 else None  # Columna C (nombre oficial de provincia).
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

        # Caso A: La columna B es un código numérico DPA de 2 dígitos (`"01"`..`"24"` o `"90"`).
        codigo_dpa = _normalizar_dpa_provin_reess(celda_b)
        if codigo_dpa is not None:
            if codigo_dpa in claves_vistas:
                errores.append(f"REESS {hoja} fila {row_idx}: codigo DPA duplicado '{codigo_dpa}'")
                continue
            claves_vistas.add(codigo_dpa)

            # Subcaso A1: Una de las 24 provincias oficiales de Ecuador.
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

            # Subcaso A2: Código `"90"` (antiguas Zonas No Delimitadas; puede tener celdas vacías -> `0`).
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

        # Caso B: Fila residual o de total (etiqueta en col B, col C vacia bajo B:C combinada).
        if clave_b not in vocab_residuos:
            errores.append(
                f"REESS {hoja} fila {row_idx}: fila provincial fuera de vocabulario cerrado ({celda_b!r} -> '{clave_b}')"
            )
            continue
        if clave_b in claves_vistas:
            errores.append(f"REESS {hoja} fila {row_idx}: etiqueta duplicada '{clave_b}'")
            continue
        claves_vistas.add(clave_b)

        # Filas legales del IESS no asalariado/total afiliados que no entran al panel.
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

    # Verificación final de completitud: deben existir las 24 provincias y todas las filas residuales/totales.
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
    """Abre una sola vez el libro Excel del REESS (Registro Estadístico de Empleo
    en la Seguridad Social, operación del INEC —Instituto Nacional de Estadística
    y Censos— basada principalmente en afiliados al IESS —Instituto Ecuatoriano de
    Seguridad Social—), lee y valida 8 pestañas (5 nacionales y 3 provinciales) y
    concilia cuentas (verifica que distintas hojas del mismo libro sumen exactamente
    lo mismo, como cuadrar un balance contable) en los 180 meses (`2010-01`..`2024-12`).

    Solo lee el archivo `.xlsx` en disco: NO crea, edita ni borra ningún archivo.
    Todo el armado y las verificaciones ocurren en memoria RAM (memoria temporal
    mientras corre el programa).

    Firma y tipos de datos:
    - `excel_reess_path: Path` (`Path` = objeto de Python para rutas de archivo):
      ubicación del libro `.xlsx` del REESS. Si no existe, lanza `FileNotFoundError`
      (error de archivo no encontrado).
    - `catalogo_24_provincias: dict[str, str]` (`dict` = diccionario clave -> valor):
      mapa de las 24 provincias (`{"01": "AZUAY", ..., "24": "SANTA ELENA"}`) usando
      código DPA (División Político-Administrativa: código único oficial del INEC
      de 2 dígitos por provincia, `"01"`..`"24"`, más `"90"` para ZND —Zonas No
      Delimitadas, territorios con límites o jurisdicción pendientes—).
    - Devuelve una `tuple` (tupla: grupo fijo y ordenado entre paréntesis) de 4
      objetos en RAM:
      1. `pd.DataFrame` (tabla de filas y columnas de la librería `pandas`) nacional:
         180 filas × 10 columnas (`periodo`, `empleo_privado`, `empleo_publico`,
         `empleo_domestico`, `empleo_ssc`, `empleo_registrado_total`,
         `empleo_joven_18_29`, `empleo_joven_18_29_ssc`, `salario_promedio_nominal`,
         `masa_salarial_nominal`).
      2. `pd.DataFrame` provincial continental: `23 × 180 = 4,140` filas × 5
         columnas (`dpa_provin`, `periodo`, `empleo_formal_privado_publico`,
         `empleo_privado`, `empleo_publico`), excluyendo Galápagos (`"20"`).
      3. `metricas_cierre` (`dict[str, float | int]`, donde `float` = decimal e
         `int` = entero): 4 discrepancias máximas halladas en los 180 meses.
      4. `resumen_residuos` (`tuple[ResumenResiduoProvincial, ...]`, `...` = largo
         definido por `CATEGORIAS_RESIDUO_REPORTE`; 5 categorías según tu nota:
         `"20"` Galápagos, `"90"` ZND, `"Z0_NOCLA_UBICACION"` provincia no
         determinada, `"Z1_DOMESTICO"` sector Doméstico y `"Z2_CAMPESINO"` sector
         Campesino / SSC —Seguro Social Campesino—).

    Fase A — Lectura única del libro:
    - Abre con `openpyxl.load_workbook(..., read_only=True, data_only=True)`
      (`openpyxl` = librería de Python para archivos `.xlsx`; `read_only` = "solo
      lectura", lee en *streaming* —flujo fila a fila sin cargar todo el libro de
      golpe, aunque el extractor interno retiene una pestaña a la vez—; `data_only`
      = "solo datos", lee el resultado guardado por Excel en vez de la fórmula).
      `try ... finally: wb.close()` garantiza cerrar el archivo aunque falle algo.
    - Comprueba que estén las hojas de `HOJAS_REESS_REQUERIDAS` (si falta alguna,
      lanza `ValueError` —error por dato inválido—).
    - Llama a `_leer_hoja_nacional_reess` para las 5 hojas nacionales usando
      `frozenset` ("conjunto congelado", lista inmutable sin repetidos):
        * `1_1_5`: empleo registrado por sector (privado, público, doméstico,
          SSC —Seguro Social Campesino— y total; `int`).
        * `2_0_3`: empleo total por edad (`2_ENTRE 18 Y 29 ANOS` y total; `int`).
        * `2_4_3`: empleo del SSC por edad (`int`).
        * `4_2_3`: sueldo corriente medio nominal en USD —dólares estadounidenses— (`float`).
        * `5_1_3`: masa salarial nominal (suma total de salarios) por sector (`float`).
    - Llama a `_leer_hoja_provincial_reess` para las 3 hojas provinciales (`1_1_8`
      total, `2_1_4` privado y `2_2_4` público); solo conserva `nn_118` (conteo de
      meses con dato explícito en `1_1_8`) e ignora los conteos de `2_1_4` y `2_2_4`
      con `_`. Si hubo errores de lectura, corta con `ValueError` (tope `[:30]`).

    Fase B — 6 ecuaciones contables mes a mes (`PERIODOS_PANEL`, 180 meses):
    1. `1_1_5`: `privado + publico + domestico + ssc == TOTAL EMPLEO REGISTRADO`
       (diferencia exacta `0`). Define `emp_sin_ssc = privado + publico + domestico`
       (base sin SSC).
    2. `2_0_3` y `2_4_3`: `tot_203 == emp_tot`, `tot_243 == emp_ssc`, y los jóvenes
       de 18 a 29 años sin SSC (`jov_tot - jov_ssc`) deben quedar en `(0, emp_sin_ssc]`.
       (No revisa por separado `jov_tot <= emp_tot` ni `jov_ssc <= emp_ssc`.)
    3. `5_1_3`: `masa_priv + masa_pub + masa_dom == TOTAL MASA SALARIAL`. Compara
       con `math.isclose(a, b, rel_tol=..., abs_tol=0.0)` (`isclose` = "está cerca";
       `rel_tol` = tolerancia relativa, aquí `1e-9` según tus notas —diferencia
       proporcional mínima para ruido de aritmética binaria—; `abs_tol` = tolerancia
       absoluta fija, apagada en `0.0`).
    4. `4_2_3` vs `5_1_3`: `masa_tot / float(emp_sin_ssc)` debe igualar el sueldo
       publicado `sal_nom` dentro de `TOLERANCIA_ABS_SALARIO_USD` (`1e-6` USD, con
       `>` estricto). Se divide entre `emp_sin_ssc` porque el SSC no reporta sueldo
       mensual. (Al final guarda `sal_nom`, no `sal_calc`.)
    5. Provincial interno: en cada una de las 24 provincias (código DPA), `1_1_8`
       debe ser exactamente igual a `2_1_4 + 2_2_4` (diferencia `0`).
    6. Provincial vs. nacional: la suma de las 24 provincias + residuos (`"90"`
       ZND, `"Z0_NOCLA_UBICACION"`, y en `1_1_8` además `"Z1_DOMESTICO"` y
       `"Z2_CAMPESINO"`), así como la fila `TOTAL EMPLEO REGISTRADO` de cada hoja
       provincial, deben cuadrar exactamente (`0`) con `1_1_5`. (No compara `Z1` y
       `Z2` por separado contra `emp_dom` y `emp_ssc`.)

    Por último: registra los 180 valores y porcentajes (sobre `emp_tot`) de cada
    categoría residual para calcular `min`, `max` y `statistics.median` ("mediana":
    valor central al ordenar los 180 porcentajes), arma `filas_prov` filtrando a
    `codigos_23` (las 23 provincias continentales, sin `"20"` Galápagos) y, si
    `errores` no está vacía, lanza `ValueError` (primeros 30 mensajes).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON MINI-DATOS CON NOMBRE (lee 1 Excel -> todo en RAM; NO escribe disco)
    # ==============================================================================
    # Simulamos 1 solo mes (`"2024-01"`) y 3 provincias reales (códigos DPA —División
    # Político-Administrativa del INEC—: "01" Azuay, "17" Pichincha y "20" Galápagos).
    # Todas las cantidades de personas y dólares (USD) están INVENTADAS para ver las
    # 6 ecuaciones y cada etiqueta sin ambigüedad.
    # (En tu corrida real, ej. `Indicadores Laborales_Empleo_05_2026.xlsx`, son 24
    #  provincias, 180 meses `2010-01`..`2024-12` y 23 × 180 = 4,140 filas provinciales.)
    #
    # ------------------------------------------------------------------------------
    # 1. LO QUE EXTRAE DE LAS 8 HOJAS PARA `"2024-01"`:
    #    - `1_1_5` (nacional, personas):
    #        emp_priv=600,000 | emp_pub=250,000 | emp_dom=50,000 | emp_ssc=100,000
    #        -> emp_sin_ssc = 900,000   |   emp_tot (TOTAL EMPLEO REGISTRADO) = 1,000,000
    #    - `2_0_3` (edad total, personas):
    #        tot_203=1,000,000 | jov_tot (18 a 29 años)=300,000
    #    - `2_4_3` (edad SSC —Seguro Social Campesino—, personas):
    #        tot_243=100,000   | jov_ssc (18 a 29 años)=20,000
    #    - `5_1_3` (masa salarial nominal en USD):
    #        masa_priv=360,000,000.0 | masa_pub=225,000,000.0 | masa_dom=27,000,000.0
    #        masa_tot (TOTAL MASA SALARIAL) = 612,000,000.0
    #    - `4_2_3` (sueldo corriente medio en USD):
    #        sal_nom = 680.0000004   (diferencia de redondeo ficticia para probar tolerancia)
    #    - `2_1_4` (provincial privado, personas):
    #        "01" Azuay=140,000 | "17" Pichincha=450,000 | "20" Galápagos=9,000
    #        "90" ZND=400       | "Z0_NOCLA_UBICACION"=600
    #        fila TOTAL EMPLEO REGISTRADO = 600,000
    #    - `2_2_4` (provincial público, personas):
    #        "01" Azuay=60,000  | "17" Pichincha=188,000 | "20" Galápagos=1,000
    #        "90" ZND=600       | "Z0_NOCLA_UBICACION"=400
    #        fila TOTAL EMPLEO REGISTRADO = 250,000
    #    - `1_1_8` (provincial total formal privado+público + residuos, personas):
    #        "01" Azuay=200,000 | "17" Pichincha=638,000 | "20" Galápagos=10,000
    #        "90" ZND (Zonas No Delimitadas)=1,000
    #        "Z0_NOCLA_UBICACION" (provincia no determinada)=1,000
    #        "Z1_DOMESTICO" (sector Doméstico)=50,000
    #        "Z2_CAMPESINO" (sector Campesino / SSC)=100,000
    #        fila TOTAL EMPLEO REGISTRADO = 1,000,000
    #
    # ------------------------------------------------------------------------------
    # 2. CÓMO SE VERIFICAN LAS 6 ECUACIONES (todas pasan con `errores == []`):
    #    - Ec. 1 (`1_1_5`): 600,000 + 250,000 + 50,000 + 100,000 = 1,000,000 == emp_tot -> diff = 0
    #    - Ec. 2 (`2_0_3`/`2_4_3`): tot_203=1,000,000==emp_tot; tot_243=100,000==emp_ssc;
    #        jov_sin_ssc = 300,000 - 20,000 = 280,000 (está dentro de (0, 900,000]) -> OK
    #    - Ec. 3 (`5_1_3`): 360,000,000 + 225,000,000 + 27,000,000 = 612,000,000.0 -> rel_diff = 0.0 <= 1e-9
    #    - Ec. 4 (`4_2_3` vs `5_1_3`): sal_calc = 612,000,000.0 / 900,000 = 680.0
    #        abs(680.0 - 680.0000004) = 4.000e-07 <= 1e-6 -> OK
    #    - Ec. 5 (interno por DPA):
    #        "01" Azuay:     140,000 +  60,000 = 200,000 == 1_1_8["01"] -> diff = 0
    #        "17" Pichincha: 450,000 + 188,000 = 638,000 == 1_1_8["17"] -> diff = 0
    #        "20" Galápagos:   9,000 +   1,000 =  10,000 == 1_1_8["20"] -> diff = 0
    #    - Ec. 6 (provincial vs `1_1_5`):
    #        2_1_4: 140,000 + 450,000 + 9,000 + 400 + 600 = 600,000 == emp_priv (y fila total=600,000)
    #        2_2_4:  60,000 + 188,000 + 1,000 + 600 + 400 = 250,000 == emp_pub  (y fila total=250,000)
    #        1_1_8: 200,000 + 638,000 + 10,000 + 1,000 + 1,000 + 50,000 + 100,000 = 1,000,000 == emp_tot
    #
    # ------------------------------------------------------------------------------
    # 3. LO QUE DEVUELVE EN RAM (tupla de 4 objetos; CERO archivos escritos en disco):
    #
    #    [Salida 1] `df_reess_nac` (180 filas × 10 columnas en corrida real; aquí 1 fila):
    #      periodo="2024-01", empleo_privado=600000, empleo_publico=250000,
    #      empleo_domestico=50000, empleo_ssc=100000, empleo_registrado_total=1000000,
    #      empleo_joven_18_29=300000, empleo_joven_18_29_ssc=20000,
    #      salario_promedio_nominal=680.0000004 (el publicado `sal_nom`, no `sal_calc`),
    #      masa_salarial_nominal=612000000.0
    #
    #    [Salida 2] `df_reess_prov` (excluye "20" Galápagos; 23 × 180 = 4,140 filas en real):
    #      - dpa_provin="01" (Azuay),     periodo="2024-01": formal_priv_pub=200000, privado=140000, publico=60000
    #      - dpa_provin="17" (Pichincha), periodo="2024-01": formal_priv_pub=638000, privado=450000, publico=188000
    #      *("20" Galápagos NO entra aquí, pero sí se resume en la Salida 4.)*
    #
    #    [Salida 3] `metricas_cierre`:
    #      {
    #        "max_rel_diff_masa_salarial":      0.0,
    #        "max_abs_diff_salario_usd":        4.000e-07,
    #        "max_diff_provincial_priv_pub":    0,
    #        "max_diff_provincial_vs_nacional": 0,
    #      }
    #
    #    [Salida 4] `resumen_residuos` (porcentaje sobre `emp_tot = 1,000,000` en `1_1_8`):
    #      - "20" (Galápagos):                 10,000 personas ->  1.00%
    #      - "90" (ZND):                        1,000 personas ->  0.10%
    #      - "Z0_NOCLA_UBICACION" (sin ubic.):  1,000 personas ->  0.10%
    #      - "Z1_DOMESTICO" (Doméstico):       50,000 personas ->  5.00%
    #      - "Z2_CAMPESINO" (Campesino / SSC):100,000 personas -> 10.00%
    #      *(Con 1 solo mes, `pct_min = pct_mediana = pct_max` y `valor_min = valor_max`;
    #        en corrida real resume los 180 meses, tomando `meses_no_nulos` de `nn_118`.)*
    # ==============================================================================
    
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

        # Lectura de las 5 hojas nacionales (`1_1_5`, `2_0_3`, `2_4_3`, `4_2_3`, `5_1_3`):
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

        # Lectura de las 3 hojas provinciales (`1_1_8`, `2_1_4`, `2_2_4`):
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

    # Conciliaciones contables mes a mes (los 180 meses `2010-01`..`2024-12`).
    max_rel_diff_masa = 0.0
    max_abs_diff_salario = 0.0
    max_diff_prov_priv_pub = 0
    max_diff_prov_vs_nac = 0

    filas_nac: list[dict[str, object]] = []
    filas_prov: list[dict[str, object]] = []

    codigos_24 = sorted(catalogo_24_provincias)
    codigos_23 = [c for c in codigos_24 if c != DPA_PROVIN_GALAPAGOS]

    # Acumuladores de los 180 valores y porcentajes para cada categoría residual del reporte.
    valores_residuos: dict[str, list[int]] = {clave: [] for clave, _ in CATEGORIAS_RESIDUO_REPORTE}
    pcts_residuos: dict[str, list[float]] = {clave: [] for clave, _ in CATEGORIAS_RESIDUO_REPORTE}

    for periodo in PERIODOS_PANEL:
        # 1. Cierre sectorial nacional (`1_1_5`).
        emp_priv = int(s_115["1_PRIVADO"][periodo])
        emp_pub = int(s_115["2_PUBLICO"][periodo])
        emp_dom = int(s_115["3_EMPLEO DOMESTICO"][periodo])
        emp_ssc = int(s_115["4_SEGURO SOCIAL CAMPESINO"][periodo])
        emp_tot = int(s_115["TOTAL EMPLEO REGISTRADO"][periodo])
        emp_sin_ssc = emp_priv + emp_pub + emp_dom  # Base asalariada sin Seguro Social Campesino.

        if emp_priv + emp_pub + emp_dom + emp_ssc != emp_tot:
            errores.append(
                f"REESS 1_1_5/{periodo}: priv+pub+dom+ssc={emp_sin_ssc + emp_ssc} != total={emp_tot}"
            )

        # 2. Empleo juvenil 2_0_3 (total) y 2_4_3 (solo SSC) -> resta limpia para jóvenes sin SSC.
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

        # 3 y 4. Salario 4_2_3 y masa salarial 5_1_3 (identidad `masa / empleo_sin_ssc == salario`).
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

        # 5 y 6. Conciliacion provincial completa (24 provincias + residuos vs nacional `1_1_5`).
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

        # Proyeccion estricta a las 23 provincias continentales (excluye `"20"` Galápagos).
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
    """Une en memoria RAM (memoria temporal mientras corre el programa) las 5
    tablas ya limpias de la Sub-etapa 3.1 para armar los dos paneles mensuales
    finales, calcular sus variables derivadas, fijar el orden canónico (orden
    oficial y fijo de columnas y filas para que siempre salga idéntico) y aplicar
    los dtypes (del inglés *data types*: tipos de dato exactos de cada columna,
    como `int64` entero de 64 bits, `float64` decimal de 64 bits, `string` texto
    y `bool` booleano `True` verdadero / `False` falso).

    NO lee, crea, edita ni borra archivos en disco.

    Firma: recibe 5 `pd.DataFrame` (tablas de filas y columnas de la librería
    `pandas`) —homicidios/población nacional y provincial, IPC (Índice de Precios
    al Consumidor, indicador que mide el cambio de precios de una canasta de
    bienes y servicios) del BCE (Banco Central del Ecuador), y empleo/salarios
    del REESS (Registro Estadístico de Empleo en la Seguridad Social, operación
    del INEC —Instituto Nacional de Estadística y Censos— construida
    principalmente con registros de afiliados al IESS —Instituto Ecuatoriano de
    Seguridad Social—) nacional y provincial— y devuelve una `tuple` (tupla: par
    fijo y ordenado entre paréntesis) con `(df_nac, df_prov)`.

    Qué construye en cada tabla:

    1. `df_nac` (panel nacional: 180 filas × 30 columnas en corrida real):
       - Une (`merge`, cruce parecido a un `BUSCARV` de Excel) homicidios
         nacionales + IPC + REESS nacional usando `periodo` (`"YYYY-MM"`) con
         `how="inner"` (unión interna: conserva SOLO meses presentes en ambas
         tablas; si falta uno en un lado, lo descarta sin avisar) y
         `validate="one_to_one"` ("uno a uno": exige que cada periodo salga una
         sola vez en cada tabla; si hay repetidos, `pandas` lanza `MergeError`).
       - Calcula 7 columnas derivadas:
         * `empleo_formal_sin_ssc`: suma de privado + público + doméstico (excluye
           SSC —Seguro Social Campesino—).
         * `razon_empleo_formal_sin_ssc_poblacion_nac`: empleo sin SSC dividido
           entre `poblacion_nacional_221` (221 cantones incluyendo Galápagos).
           Queda como proporción sin multiplicar por 100 (ej. `0.06`).
         * `empleo_joven_18_29_sin_ssc`: jóvenes totales (18 a 29 años) menos
           jóvenes del SSC.
         * `participacion_empleo_joven_sin_ssc_pct`: jóvenes sin SSC entre
           empleo sin SSC, multiplicado por `100.0` (porcentaje).
         * `salario_promedio_real` y `masa_salarial_real`: divide los montos en
           USD (dólares estadounidenses) nominales (también llamados corrientes:
           a precios de ese mismo año) entre `deflactor = ipc_general / 100.0`
           (factor que quita el efecto de la inflación) para expresarlos en
           dólares reales (constantes, con el mismo poder de compra del periodo
           base `julio 2025 - junio 2026 = 100`).
         * `alerta_quiebre_ssc_2010`: bandera booleana (`True`/`False`) que vale
           `True` en todos los meses donde `anio == ANIO_INICIO` (`2010`).
       - Filtra y reordena columnas con `.loc[:, list(COLUMNAS_PANEL_NACIONAL)]`
         (`loc` = selección por etiqueta; `:` = todas las filas; `list(...)` =
         solo las columnas del contrato cerrado y en ese orden, descartando
         auxiliares como `empleo_joven_18_29_ssc`).
       - Ordena cronológicamente con `.sort_values(["anio", "mes"])`, renumera
         filas `0, 1, 2...` descartando la numeración vieja con
         `.reset_index(drop=True)` y convierte cada columna con `.astype(dtype)`
         ("como tipo") según `DTYPES_PANEL_NACIONAL` (diccionario externo
         `{columna: tipo}`).

    2. `df_prov` (panel provincial continental: 23 provincias × 180 meses =
       4,140 filas × 16 columnas en corrida real):
       - Une homicidios provinciales + REESS provincial por las 2 llaves
         `["dpa_provin", "periodo"]` (`dpa_provin` = código DPA —División
         Político-Administrativa: código único oficial del INEC de 2 dígitos por
         provincia, `"01"` Azuay .. `"24"` Santa Elena, más `"90"` Zonas No
         Delimitadas; aquí van solo las 23 continentales sin `"20"` Galápagos—),
         usando igual `how="inner"` y `validate="one_to_one"`.
       - NO pega aquí el IPC nacional para evitar pseudorreplicación (error
         estadístico de repetir una única serie nacional en las 23 provincias de
         un mismo mes como si fueran 23 datos independientes).
       - Calcula 2 columnas derivadas:
         * `razon_empleo_formal_priv_pub_poblacion`: empleo formal privado+público
           (hoja `1_1_8` del REESS) dividido entre `poblacion` provincial
           (proporción sin multiplicar por 100).
         * `participacion_empleo_privado_pct`: empleo privado entre empleo formal
           privado+público, multiplicado por `100.0` (porcentaje).
       - Aplica orden de columnas (`COLUMNAS_PANEL_PROVINCIAL`), orden de filas
         `["dpa_provin", "anio", "mes"]`, `reset_index(drop=True)` y tipos
         (`DTYPES_PANEL_PROVINCIAL`).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON MINI-DATOS CON NOMBRE (todo en RAM; disco intacto)
    # ==============================================================================
    # Cifras de población, homicidios, IPC y empleo INVENTADAS (números redondos)
    # para ver cada cálculo exacto a simple vista. Los códigos DPA (División
    # Político-Administrativa del INEC) "01" Azuay y "17" Pichincha sí son reales.
    # *(En la corrida real: `df_nac` tiene 180 filas × 30 cols; `df_prov` tiene
    #   23 × 180 = 4,140 filas × 16 cols.)*
    #
    # ------------------------------------------------------------------------------
    # PARTE A — PANEL NACIONAL (`df_nac`): 2 meses para comparar 2010 vs. 2024
    #
    # 1. ENTRADAS QUE SE CRUZAN POR `periodo`:
    #    - Mes `"2010-01"` (`anio=2010`, `mes=1`):
    #        df_homi_nacional : poblacion_nacional_221 = 15,000,000
    #        df_ipc           : ipc_general = 75.0   (precios más bajos que la base = 100)
    #        df_reess_nacional: empleo_privado=600,000 | empleo_publico=250,000 | empleo_domestico=50,000
    #                           empleo_joven_18_29=300,000 | empleo_joven_18_29_ssc=30,000
    #                           salario_promedio_nominal=480.00 | masa_salarial_nominal=432,000,000.0
    #    - Mes `"2024-01"` (`anio=2024`, `mes=1`):
    #        df_homi_nacional : poblacion_nacional_221 = 16,000,000
    #        df_ipc           : ipc_general = 96.0
    #        df_reess_nacional: empleo_privado=700,000 | empleo_publico=240,000 | empleo_domestico=60,000
    #                           empleo_joven_18_29=350,000 | empleo_joven_18_29_ssc=30,000
    #                           salario_promedio_nominal=720.00 | masa_salarial_nominal=720,000,000.0
    #
    # 2. CÁLCULOS Y SALIDA EN `df_nac` (se descarta `empleo_joven_18_29_ssc` al filtrar columnas):
    #    - Fila 0 (`"2010-01"`):
    #        empleo_formal_sin_ssc                  = 600,000 + 250,000 + 50,000 = 900,000
    #        razon_empleo_formal_sin_ssc_poblacion_nac = 900,000 / 15,000,000    = 0.06    (proporción, sin * 100)
    #        empleo_joven_18_29_sin_ssc             = 300,000 - 30,000           = 270,000
    #        participacion_empleo_joven_sin_ssc_pct = (270,000 / 900,000) * 100  = 30.0    (%)
    #        deflactor                              = 75.0 / 100.0               = 0.75
    #        salario_promedio_real                  = 480.00 / 0.75              = 640.0   (USD constantes)
    #        masa_salarial_real                     = 432,000,000.0 / 0.75       = 576,000,000.0 (USD constantes)
    #        alerta_quiebre_ssc_2010                = (2010 == 2010)             = True
    #    - Fila 1 (`"2024-01"`):
    #        empleo_formal_sin_ssc                  = 700,000 + 240,000 + 60,000 = 1,000,000
    #        razon_empleo_formal_sin_ssc_poblacion_nac = 1,000,000 / 16,000,000  = 0.0625
    #        empleo_joven_18_29_sin_ssc             = 350,000 - 30,000           = 320,000
    #        participacion_empleo_joven_sin_ssc_pct = (320,000 / 1,000,000) * 100= 32.0    (%)
    #        deflactor                              = 96.0 / 100.0               = 0.96
    #        salario_promedio_real                  = 720.00 / 0.96              = 750.0   (USD constantes)
    #        masa_salarial_real                     = 720,000,000.0 / 0.96       = 750,000,000.0 (USD constantes)
    #        alerta_quiebre_ssc_2010                = (2024 == 2010)             = False
    #    *(Si en algún mes `ipc_general` fuera `> 100`, ej. `105.0`, `deflactor=1.05` y un
    #      salario nominal de `500.00` bajaría a `500.00 / 1.05 = 476.19` USD constantes.)*
    #
    # ------------------------------------------------------------------------------
    # PARTE B — PANEL PROVINCIAL (`df_prov`): 2 provincias independientes en `"2010-01"`
    # *(Mini-datos ilustrativos aparte; no pretenden sumar el total nacional de la Parte A.)*
    #
    # 1. ENTRADAS QUE SE CRUZAN POR `["dpa_provin", "periodo"]` (SIN IPC nacional):
    #    - Azuay (`"01"`), `"2010-01"`:
    #        df_homi_provincial : poblacion=800,000 | homicidios=5 | tasa_mensual_no_anualizada_100k=0.625
    #        df_reess_provincial: empleo_formal_privado_publico=160,000 | empleo_privado=120,000 | empleo_publico=40,000
    #    - Pichincha (`"17"`), `"2010-01"`:
    #        df_homi_provincial : poblacion=2,500,000 | homicidios=15 | tasa_mensual_no_anualizada_100k=0.6
    #        df_reess_provincial: empleo_formal_privado_publico=600,000 | empleo_privado=420,000 | empleo_publico=180,000
    #
    # 2. CÁLCULOS Y SALIDA EN `df_prov` (ordenado por `dpa_provin`, `anio`, `mes`):
    #    - Fila 0 (`"01"` Azuay, `"2010-01"`):
    #        razon_empleo_formal_priv_pub_poblacion = 160,000 / 800,000          = 0.20    (proporción, sin * 100)
    #        participacion_empleo_privado_pct       = (120,000 / 160,000) * 100  = 75.0    (%)
    #    - Fila 1 (`"17"` Pichincha, `"2010-01"`):
    #        razon_empleo_formal_priv_pub_poblacion = 600,000 / 2,500,000        = 0.24
    #        participacion_empleo_privado_pct       = (420,000 / 600,000) * 100  = 70.0    (%)
    #
    # 3. RETORNO FINAL: `(df_nac, df_prov)` en RAM; CERO archivos escritos en disco.
    # ==============================================================================
    
    df_nac = (
        df_homi_nacional.merge(df_ipc, on="periodo", how="inner", validate="one_to_one")
        .merge(df_reess_nacional, on="periodo", how="inner", validate="one_to_one")
    )

    # Fórmulas económicas y demográficas derivadas del panel nacional:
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
    # Deflactación salarial: pasamos de dólares corrientes ("nominales") a poder adquisitivo constante ("reales").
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

    # Ensamblaje del panel provincial continental (23 provincias × 180 meses = 4,140 filas):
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
    """Compuerta final de control de calidad en memoria RAM (memoria temporal
    mientras corre el programa): NO lee, crea, edita ni borra archivos en disco.
    Antes de escribir un solo *byte* (unidad mínima de datos), comprueba 9 bloques
    de invariantes (reglas matemáticas y estructurales que SIEMPRE deben cumplirse)
    sobre los dos paneles ya ensamblados y devuelve un `ResumenValidacionExogenas`
    (objeto de resumen con las métricas finales para el reporte Markdown `.md`;
    definido fuera de este bloque y marcado en tus notas como inmutable —no
    editable—). Si falla 1 o más reglas, junta TODOS los fallos (sin recorte
    `[:30]`) y lanza un único `ValueError` (error por dato inválido) impidiendo
    guardar en disco.

    Por qué no usa `assert` (palabra clave de Python para verificar condiciones):
    Si alguien ejecuta el script con `python -O` (modo optimizado), Python ignora
    y elimina todos los `assert`. Usando `if ...: errores.append(...)` + `raise
    ValueError(...)`, esta compuerta siempre se ejecuta.

    Parámetros clave:
    - `df_nacional` y `df_provincial`: `pd.DataFrame` (tablas de filas y columnas
      de la librería `pandas`) ya construidas en RAM.
    - `*`: obliga a pasar los siguientes argumentos por nombre:
      * `total_homicidios_origen` (`int`, número entero): total de homicidios de
        referencia (ej. `38,565` según tu nota).
      * `max_diff_ipc_vm` y `max_diff_ipc_va` (`float`, número con decimales):
        discrepancia máxima en variación mensual y anual del IPC (Índice de
        Precios al Consumidor: mide cómo varían los precios de una canasta de
        bienes y servicios) publicado por el BCE (Banco Central del Ecuador).
      * `metricas_reess` (`dict[str, float | int]`, diccionario clave -> valor):
        4 métricas de cierre del REESS (Registro Estadístico de Empleo en la
        Seguridad Social, operación del INEC —Instituto Nacional de Estadística
        y Censos— basada principalmente en afiliados al IESS —Instituto
        Ecuatoriano de Seguridad Social—).
      * `residuos_provinciales` (`tuple[ResumenResiduoProvincial, ...]`, tupla
        —grupo fijo y ordenado— de largo variable) y `galapagos_pct_rango`
        (`tuple[float, float]`, par mínimo/máximo % poblacional de Galápagos):
        se copian directo al objeto devuelto sin revalidarse aquí.

    Los 9 bloques de control:
    1. Cardinalidad (cantidad exacta de filas): `180` en `df_nacional`
       (`NUM_MESES_PANEL`) y `4,140` en `df_provincial` (`NUM_FILAS_PROVINCIAL`).
    2. Esquema cerrado (nombres y orden exacto de columnas contra las constantes
       `COLUMNAS_PANEL_NACIONAL` y `COLUMNAS_PANEL_PROVINCIAL`). Ojo: si falta
       una columna, no corta aquí y los pasos siguientes pueden lanzar `KeyError`
       (error por columna inexistente).
    3. Tipos de dato (`dtype`, del inglés *data type*: formato exacto de cada
       columna, como `int64` entero de 64 bits, `float64` decimal de 64 bits,
       `string` texto y `bool` booleano `True`/`False`), cotejados como texto
       contra `DTYPES_PANEL_*`.
    4. Cero vacíos y cero no finitos: `.isna().sum().sum()` cuenta `NaN` (*Not a
       Number*, "no es un número") y `None` (vacío en Python) en toda la tabla
       (el 1er `.sum()` suma por columna y el 2do suma todas). Luego
       `.select_dtypes(include=["float64", "int64"])` toma solo columnas de esos
       dos tipos numéricos, las pasa a vector con `.to_numpy(dtype=float)` y
       exige con `np.isfinite(arr).all()` (de la librería `numpy`) que no haya
       `NaN` ni infinitos (`+inf`/`-inf`).
    5. Llaves primarias únicas: `.duplicated(subset=[...]).sum()` cuenta filas
       repetidas en `periodo` (`df_nacional`) y en `(dpa_provin, periodo)`
       (`df_provincial`), donde `dpa_provin` es el código DPA (División
       Político-Administrativa: código único oficial del INEC de 2 dígitos por
       provincia, `"01"` Azuay .. `"24"` Santa Elena, más `"90"` ZND —Zonas No
       Delimitadas—).
    6. Universo continental estricto: que `"20"` (código DPA de Galápagos) NO
       esté en `df_provincial` y que `.nunique()` ("number of unique", conteo de
       valores distintos) sea `23` (`NUM_PROVINCIAS_CONTINENTALES`).
    7. Conservación exacta de homicidios: `tot_homi_nac == total_homicidios_origen`
       y `tot_homi_prov == total_homicidios_origen`.
    8. Rangos lógicos: ambas razones empleo/población en `(0, 1.0]` (`> 0.0` y
       `<= 1.0`, sin incluir `0.0`) y ambos porcentajes (`participacion_*_pct`)
       en `(0, 100.0]`. El `&` combina dos condiciones fila por fila en `pandas`
       (como un `and` vectorizado) y `.all()` exige que todas las filas cumplan.
    9. Revalidación de tolerancias del BCE (IPC mensual/anual en puntos
       porcentuales vs. `TOLERANCIA_VAR_IPC_PP`) y del REESS (masa salarial
       relativa vs. `TOLERANCIA_REL_MASA_SALARIAL`, sueldo medio absoluto en USD
       —dólares estadounidenses— vs. `TOLERANCIA_ABS_SALARIO_USD`, y diferencias
       enteras `0` en `1_1_8 == 2_1_4 + 2_2_4` y provincial vs. nacional). Usa `>`
       estricto (un valor igual a la tolerancia pasa; un `NaN` o negativo también
       pasaría sin error).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON MINI-DATOS CON NOMBRE (todo en RAM; disco intacto)
    # ==============================================================================
    # Códigos DPA (División Político-Administrativa del INEC) REALES:
    #   "01" Azuay  |  "17" Pichincha  (y se comprueba ausencia de "20" Galápagos).
    # Cantidades de homicidios, razones y porcentajes INVENTADOS (redondos) para
    # seguir el control sin ruido. *(En la corrida real: 180 filas nacionales,
    # 23 × 180 = 4,140 filas provinciales y `total_homicidios_origen` ej. 38,565.)*
    #
    # ------------------------------------------------------------------------------
    # ESCENARIO 1 — TODO PASA (suponiendo temporalmente constantes reducidas:
    # `NUM_MESES_PANEL=1`, `NUM_FILAS_PROVINCIAL=2`, `NUM_PROVINCIAS_CONTINENTALES=2`):
    #
    #   [Entradas en RAM]
    #   - `df_nacional` (1 fila, `"2024-01"`, columnas y dtypes exactos, 0 nulos/inf):
    #       periodo="2024-01", homicidios_continental=10,
    #       razon_empleo_formal_sin_ssc_poblacion_nac=0.06   (en (0, 1.0])
    #       participacion_empleo_joven_sin_ssc_pct=30.0      (en (0, 100.0])
    #   - `df_provincial` (2 filas, `"2024-01"`, sin `"20"` Galápagos, 0 nulos/inf):
    #       Fila 0: dpa_provin="01" (Azuay),     periodo="2024-01", homicidios=4,
    #               razon_empleo_formal_priv_pub_poblacion=0.20, participacion_empleo_privado_pct=75.0
    #       Fila 1: dpa_provin="17" (Pichincha), periodo="2024-01", homicidios=6,
    #               razon_empleo_formal_priv_pub_poblacion=0.24, participacion_empleo_privado_pct=70.0
    #   - `total_homicidios_origen` = 10   (cuadra: 10 == 10 == 4 + 6)
    #   - `max_diff_ipc_vm` = 4.4e-07 (<= 1e-6)  |  `max_diff_ipc_va` = 1.1e-07 (<= 1e-6)
    #   - `metricas_reess`  = {
    #         "max_rel_diff_masa_salarial":      0.0,     # <= 1e-9 -> OK
    #         "max_abs_diff_salario_usd":        4.0e-07, # <= 1e-6 -> OK
    #         "max_diff_provincial_priv_pub":    0,       # == 0    -> OK
    #         "max_diff_provincial_vs_nacional": 0,       # == 0    -> OK
    #     }
    #   - `galapagos_pct_rango`   = (0.16, 0.17)  (ilustrativo; no se revalida aquí)
    #   - `residuos_provinciales` = (ResumenResiduoProvincial(...), ...) (pasa directo)
    #
    #   [Salida en RAM — disco intacto]
    #   Devuelve `ResumenValidacionExogenas`:
    #     total_homicidios=10,
    #     max_diff_ipc_var_mensual_pp=4.4e-07,
    #     max_diff_ipc_var_anual_pp=1.1e-07,
    #     max_rel_diff_masa_salarial=0.0,
    #     max_abs_diff_salario_usd=4.0e-07,
    #     max_diff_provincial_priv_pub=0,
    #     max_diff_provincial_vs_nacional=0,
    #     residuos_provinciales=residuos_provinciales,
    #     galapagos_pct_pob_min=0.16,
    #     galapagos_pct_pob_max=0.17
    #
    # ------------------------------------------------------------------------------
    # ESCENARIO 2 — FALLAN 2 REGLAS A LA VEZ (NO se detiene en la primera):
    #
    #   Si `total_homicidios_origen = 11` (falta 1 homicidio) y en `df_nacional`
    #   `razon_empleo_formal_sin_ssc_poblacion_nac = 1.05` (> 1.0):
    #   -> Acumula ambos mensajes en `errores` y lanza UN único `ValueError`:
    #        Compuerta cruzada de invariantes de Fase 6A fallida:
    #        - Conservacion de homicidios rota: origen=11, nacional=10, provincial=10
    #        - razon_empleo_formal_sin_ssc_poblacion_nac fuera de (0, 1.0]: min=1.050000, max=1.050000
    #   -> Impide continuar hacia la escritura de archivos en disco.
    # ==============================================================================

    errores: list[str] = []

    # 1. Cardinalidad (cantidad exacta de filas).
    if len(df_nacional) != NUM_MESES_PANEL:
        errores.append(
            f"panel_nacional_mensual: cardinalidad {len(df_nacional)} != {NUM_MESES_PANEL}"
        )
    if len(df_provincial) != NUM_FILAS_PROVINCIAL:
        errores.append(
            f"panel_provincial_mensual: cardinalidad {len(df_provincial)} != {NUM_FILAS_PROVINCIAL}"
        )

    # 2. Esquema cerrado (nombres y orden exacto de columnas).
    if tuple(df_nacional.columns) != COLUMNAS_PANEL_NACIONAL:
        errores.append("panel_nacional_mensual: columnas no coinciden con contrato cerrado")
    if tuple(df_provincial.columns) != COLUMNAS_PANEL_PROVINCIAL:
        errores.append("panel_provincial_mensual: columnas no coinciden con contrato cerrado")

    # 3. Tipos de datos exactos (`int64`, `float64`, `string`, `bool`).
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

    # 4. Cero nulos y cero valores no finitos (`NaN` / `+inf` / `-inf`).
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

    # 5. Unicidad de llaves primarias.
    if int(df_nacional.duplicated(subset=["periodo"]).sum()) != 0:
        errores.append("panel_nacional_mensual tiene llaves duplicadas en periodo")
    if int(df_provincial.duplicated(subset=["dpa_provin", "periodo"]).sum()) != 0:
        errores.append("panel_provincial_mensual tiene llaves duplicadas en (dpa_provin, periodo)")

    # 6. Universo continental estricto (23 provincias, sin Galápagos `"20"`).
    if DPA_PROVIN_GALAPAGOS in set(df_provincial["dpa_provin"].astype(str)):
        errores.append("panel_provincial_mensual contiene Galapagos ('20')")
    if int(df_provincial["dpa_provin"].nunique()) != NUM_PROVINCIAS_CONTINENTALES:
        errores.append(
            f"panel_provincial_mensual tiene {df_provincial['dpa_provin'].nunique()} provincias "
            f"!= {NUM_PROVINCIAS_CONTINENTALES}"
        )

    # 7. Conservación exacta de homicidios entre origen, panel nacional y panel provincial.
    tot_homi_nac = int(df_nacional["homicidios_continental"].sum())
    tot_homi_prov = int(df_provincial["homicidios"].sum())
    if tot_homi_nac != total_homicidios_origen or tot_homi_prov != total_homicidios_origen:
        errores.append(
            f"Conservacion de homicidios rota: origen={total_homicidios_origen}, "
            f"nacional={tot_homi_nac}, provincial={tot_homi_prov}"
        )

    # 8. Rangos validos de razones (0, 1.0] y participaciones (0, 100.0].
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

    # 9. Revalidación de tolerancias BCE y REESS.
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
    """Arma (*renderiza*, es decir, construye un texto final formateado a partir
    de variables y tablas en memoria) el reporte `verificacion_series_exogenas.md`
    en formato Markdown (texto plano que usa símbolos como `#`, `**` y `|` para
    dar formato a títulos, negritas y tablas). Trabaja exclusivamente en memoria
    RAM (memoria temporal mientras corre el programa): NO lee, crea, edita ni
    borra archivos en disco.

    Por qué es determinista (produce exactamente el mismo texto en cada corrida
    con los mismos insumos) hasta el nivel *byte a byte* (idéntico en cada unidad
    mínima de datos, llamada *byte*):
    - Omite *timestamps* (marcas de reloj como `"2026-12-21 13:46:00"`), que
      cambiarían el hash SHA-256 (huella digital única de 64 caracteres usada para
      comprobar si un archivo cambió aunque sea en un solo carácter).
    - Acorta rutas mediante `_formatear_ruta_reporte(...)` (auxiliar externa que
      usa barras `/` estilo POSIX —estándar tipo Linux/macOS, distinto a `\\` de
      Windows— y oculta carpetas personales fuera del proyecto).
    - Une las líneas con `"\n"` (salto de línea estándar LF). Para que siga
      siendo idéntico al guardarse en disco, `_escribir_artefactos` debe fijar
      siempre la misma codificación y el mismo tipo de salto de línea.

    Firma y parámetros (el `*` obliga a pasar todos por nombre):
    - Seis `Path` (objetos de Python que manejan rutas de archivo/carpeta):
      `excel_ipc_path`, `excel_reess_path`, `poblacion_path`, `tasas_mensual_path`,
      `output_dir` y `report_path` (solo se formatean como texto; no se abren).
    - `df_nacional` y `df_provincial`: `pd.DataFrame` (tablas de filas y columnas
      de la librería `pandas`) ya validadas en RAM.
    - `validacion: ResumenValidacionExogenas`: objeto con las métricas de cierre
      y los resúmenes de residuos devuelto por `_validar_invariantes_cruzados`.
    - Devuelve `str` (una única cadena de texto): en la corrida real (5 filas
      residuales + 6 hitos + 15 años `2010`..`2024`), `lineas` tiene 102 elementos
      -> 101 líneas de texto más un `\n` final.

    Las 8 secciones que construye (explicando cada sigla en línea):
    1. Fuentes y artefactos: rutas relativas de entrada y salida; menciona BCE
       (Banco Central del Ecuador), IPC (Índice de Precios al Consumidor: mide
       la variación de precios de una canasta de bienes y servicios) e INEC
       (Instituto Nacional de Estadística y Censos) con su REESS (Registro
       Estadístico de Empleo en la Seguridad Social, basado principalmente en
       afiliados al IESS —Instituto Ecuatoriano de Seguridad Social—).
    2. Matriz de 10 invariantes (reglas que deben cumplirse siempre), con columna
       `Estado` fijada literalmente en `PASS` ("aprobado"; confía en que la
       compuerta previa ya frenó cualquier `FAIL` —"fallo"—):
       - Cardinalidad (cantidad exacta de filas y columnas), llaves únicas sin
         `NaN` (*Not a Number*, resultado inválido) ni `inf` (infinito),
         conservación de homicidios, errores máximos del IPC en `pp` (puntos
         porcentuales: resta directa entre dos porcentajes, ej. `5.04% - 5.00% =
         0.04 pp`), cierres de las hojas nacionales (`1_1_5`, `2_0_3`, `2_4_3`,
         `4_2_3`, `5_1_3`) incluyendo SSC (Seguro Social Campesino) y tolerancia
         relativa `rel_tol` (`1e-9`) en masa salarial (suma total de salarios) y
         absoluta en USD (dólares estadounidenses), más los cierres provinciales
         (`1_1_8 == 2_1_4 + 2_2_4` y suma provincial + residuos vs. `1_1_5`).
    3. Resumen de esquemas publicados (filas, columnas, llave y escalas; la
       llave provincial usa `dpa_provin`, código DPA —División
       Político-Administrativa: código único oficial del INEC de 2 dígitos por
       provincia, `"01"` Azuay .. `"24"` Santa Elena, más `"90"` para ZND,
       Zonas No Delimitadas—). Nota: resume `razon_*` como `[0, 1]` y `*_pct`
       como `0-100`, aunque la compuerta previa exige `> 0`.
    4. Conciliación territorial (218 cantones / 23 provincias continentales vs.
       221 / 24 con Galápagos `"20"`) y subtabla `4.1` de filas residuales en
       `1_1_8` (recorre `validacion.residuos_provinciales`: `"20"` Galápagos,
       `"90"` ZND, `"Z0_NOCLA_UBICACION"` provincia no determinada,
       `"Z1_DOMESTICO"` sector Doméstico y `"Z2_CAMPESINO"` sector Campesino /
       SSC; incluye nota de que celdas vacías `None` —vacío en Python— en `"90"`
       desde `2023-01` hasta `2024-12` y en `2_2_4` se tratan como `0`).
    5. Verificación del IPC BCE y ejemplo de deflactación (quitar el efecto de
       la inflación dividiendo USD nominales —a precios de ese año— entre
       `ipc_general / 100.0` para pasarlos a USD reales —constantes, con el
       poder de compra de `BASE_IPC_ESPERADA`, `julio 2025 - junio 2026 = 100`,
       base oficial vigente del INEC—). Toma `"2010-01"` y `"2024-12"` con
       `.iloc[0]` (primer elemento por posición; lanza `IndexError` si faltan).
    6. Evidencia del quiebre administrativo del SSC en 2010 y serie juvenil
       (18 a 29 años): imprime 6 fechas hito protegiendo cada una con
       `if len(sub) == 1:` (si falta una fecha, simplemente la omite).
    7. Resumen anual 2010–2024: `df_nacional.groupby("anio", sort=True)` agrupa
       por año en orden ascendente, suma homicidios del año, toma la población
       del primer mes (`.iloc[0]`) para calcular la tasa anual por 100,000 hab.,
       toma la inflación interanual de diciembre (`mes == 12`, `.iloc[0]`) y
       calcula el promedio anual (`.mean()`) del empleo sin SSC y del salario real.
    8. Limitaciones metodológicas del REESS e IPC: domicilio fiscal matriz en
       el SRI (Servicio de Rentas Internas), exclusión de militares en el
       ISSFA (Instituto de Seguridad Social de las Fuerzas Armadas) y policías
       en el ISSPOL (Instituto de Seguridad Social de la Policía Nacional),
       exclusión de empleo informal, cobertura solo `Privado + Publico` en
       provincias, quiebre del SSC en 2010, riesgo de *look-ahead bias* (sesgo
       de mirar al futuro: usar hoy cifras que recién se corrigieron meses
       después por planillas reprocesadas), base futura del IPC (`julio 2025 -
       junio 2026 = 100`, que según la nota deja `ipc_general < 100` en toda la
       ventana) y escalón de enero (salto artificial al cambiar de año porque la
       población INEC es anual al 30 de junio).

    Formatos de *f-string* (`f"..."`, texto donde `{...}` inserta variables):
    - `:,`     -> separador de miles (`38565` -> `38,565`).
    - `:,.1f`  -> separador de miles con 1 decimal (`900000.5` -> `900,000.5`).
    - `:.2f` / `:.4f` -> fijo con 2 o 4 decimales (`0.16` -> `0.16`, `0.1234` -> `0.1234`).
    - `:.3e`   -> notación científica con 3 decimales en la mantisa (`4.99e-7` -> `4.990e-07`).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON MINI-DATOS CON NOMBRE (todo en RAM; NO escribe en disco)
    # ==============================================================================
    # Cifras de homicidios, IPC, empleo y salarios INVENTADAS (números redondos)
    # para verificar cómo los formatos `f"..."` arman cada línea de Markdown.
    # *(En la corrida real devuelve 101 líneas + `\n` final; aquí solo mostramos
    #   el resultado exacto de las partes dinámicas clave.)*
    #
    # ------------------------------------------------------------------------------
    # 1. ENTRADAS CLAVE EN RAM:
    #    - `validacion`:
    #        total_homicidios = 38565
    #        max_diff_ipc_var_mensual_pp = 4.99e-7  |  max_diff_ipc_var_anual_pp = 1.1e-7
    #        galapagos_pct_pob_min = 0.16           |  galapagos_pct_pob_max = 0.17
    #    - `df_nacional` (2 fechas de muestra + año 2024 completo simulado):
    #        "2010-01": ipc_general=75.0, ipc_alimentos=70.0, salario_nominal=480.0,
    #                   salario_real=640.0, alerta_quiebre_ssc_2010=True,
    #                   empleo_ssc=100000, empleo_formal_sin_ssc=900000,
    #                   empleo_joven_18_29_sin_ssc=270000, participacion_joven=30.0
    #        "2024-12": ipc_general=96.0, ipc_alimentos=95.0, salario_nominal=720.0,
    #                   salario_real=750.0, ipc_general_var_anual_pct=3.50
    #        Año 2024 (12 meses de 100 homicidios c/u = 1,200; pob_cont = 15,000,000;
    #                  promedio empleo_formal_sin_ssc = 900,000.5; salario_real prom = 750.00)
    #
    # ------------------------------------------------------------------------------
    # 2. LÍNEAS EXACTAS QUE ARMA `"\n".join(lineas)` (fragmento de salida en `str`):
    #    - Sección 2 (formatos `:,` y `:.3e`; `PASS` siempre fijo):
    #        | Conservacion exacta de homicidios | PASS | 38,565 eventos identicos en `tasas_mensual`, panel nacional y panel provincial |
    #        | Variaciones IPC BCE (`<= 1e-6 pp`) | PASS | Error max mensual = `4.990e-07` pp; anual = `1.100e-07` pp |
    #    - Sección 4 (formatos `:.2f` para Galápagos, código DPA "20"):
    #        | ... | ... | ... | Galapagos representa `0.16%` a `0.17%` de `poblacion_nacional_221` |
    #    - Sección 5 (formatos `:.4f` para IPC y `:.2f` para USD):
    #        - **Referencia `2010-01`**: `ipc_general = 75.0000`, `ipc_alimentos = 70.0000`, `salario_promedio_nominal = 480.00` USD, `salario_promedio_real = 640.00` USD constantes.
    #        - **Referencia `2024-12`**: `ipc_general = 96.0000`, `ipc_alimentos = 95.0000`, `salario_promedio_nominal = 720.00` USD, `salario_promedio_real = 750.00` USD constantes.
    #    - Sección 6 (fila hito `2010-01`):
    #        | `2010-01` | `True` | 100,000 | 900,000 | 270,000 | 30.00% |
    #    - Sección 7 (año 2024; tasa_anual = (1,200 / 15,000,000) * 100,000 = 8.00):
    #        | 2024 | `extension_2024` | 1,200 | 8.00 | 3.50% | 900,000.5 | 750.00 |
    #
    # 3. RETORNO: un único `str` en RAM (102 elementos unidos por `"\n"` -> 101 líneas
    #    + salto de línea final); CERO archivos escritos en disco.
    # ==============================================================================
    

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
    """Guarda en disco los 3 artefactos finales de la corrida (2 tablas `.parquet`
    y 1 reporte Markdown `.md`) usando temporales hermanos `.tmp.<pid>` y
    `os.replace()` para evitar dejar un archivo corrupto a la mitad si ocurre un
    fallo durante la escritura.

    Esta es la etapa que SÍ escribe en disco (crea carpetas si faltan, crea
    archivos temporales, los mueve/reemplaza en su nombre final y borra residuos
    en caso de fallo). Recibe `resultado` (`ResultadoSeriesExogenas`, contenedor
    en memoria RAM —memoria temporal mientras corre el programa— con las tablas
    `df_nacional` y `df_provincial` más el texto `reporte_markdown`), `output_dir`
    y `report_path` (ambos `Path`, objetos de Python para rutas de archivo o
    carpeta), y devuelve `None` (no retorna datos; su efecto es escribir en disco).

    Qué hace cada herramienta en el mismo sitio donde aparece:
    - `.mkdir(parents=True, exist_ok=True)`: crea las carpetas destino (y la
      carpeta padre de `report_path` con `.parent`). `parents=True` crea todas
      las carpetas intermedias que falten; `exist_ok=True` no lanza error si ya
      existen.
    - `pid = os.getpid()`: obtiene el *PID* (*Process ID*, número entero único
      que el sistema operativo asigna a esta ejecución de Python) para incluirlo
      en el nombre temporal y reducir el riesgo de que dos ejecuciones paralelas
      se sobrescriban entre sí.
    - Operador `/` en `Path`: concatena carpetas y nombre de archivo (ej.
      `output_dir / ARCHIVO_PANEL_NACIONAL`).
    - `.stem` y `.suffix`: parten el nombre del archivo en raíz y extensión (en
      `panel_nacional_mensual.parquet`, `.stem` es `"panel_nacional_mensual"` y
      `.suffix` es `".parquet"`; con varios puntos como `panel.v2.parquet`,
      `.stem` es `"panel.v2"`). El punto inicial `.` antes de `.stem` hace que
      el archivo se considere oculto en Linux/macOS (en Windows sigue visible
      porque Windows usa el atributo `FILE_ATTRIBUTE_HIDDEN`, no el punto).
      Se guarda como temporal "hermano" (en `.parent`, la misma carpeta del
      destino) para que ambos vivan en el mismo sistema de archivos y
      `os.replace()` no falle por intento de movimiento entre discos distintos.
    - Paso 1 — Escritura de temporales completos (dentro de `try:`):
      * `.to_parquet(..., engine="pyarrow", compression="snappy", index=False)`:
        guarda cada `DataFrame` (tabla de `pandas` en RAM) en formato binario
        por columnas `.parquet` usando `pyarrow` (librería motor que codifica y
        escribe el archivo), `snappy` (algoritmo de compresión rápida, opción por
        defecto de `pandas`) e `index=False` (no guarda la numeración interna
        `0, 1, 2...` de filas como columna extra).
      * `.write_text(..., encoding="utf-8", newline="\n")`: guarda el texto del
        reporte codificado en `utf-8` (estándar que conserva tildes y caracteres
        especiales) con `newline="\n"` (evita que Python convierta `\n` en
        `\r\n` en Windows; no transforma `\r\n` si ya viniera dentro del texto).
    - Paso 2 — Promoción con `os.replace(tmp_path, dest_path)`:
      renombra cada temporal sobre su ruta definitiva de forma atómica a nivel
      individual (si `dest_path` ya existe como archivo y hay permisos, lo
      reemplaza de una vez sin pasar por un archivo vacío; no hace `copy+delete`
      ni llama a `os.fsync()` para forzar vaciado físico de caché). Ojo: la
      atomicidad es **por archivo**, no para los 3 juntos en bloque. Si falla
      por bloqueo o falta de permisos (`PermissionError`), lo relanza con un
      mensaje más claro usando `from exc` (encadena la causa original sin
      perderla).
    - `finally:` (bloque que se ejecuta SIEMPRE, haya habido éxito o error):
      recorre la tupla `temporales` y, si alguno sigue existiendo (`.exists()`),
      lo borra con `.unlink()`. Si borrar falla (`OSError`, error del sistema
      operativo), `pass` lo ignora en silencio.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON NOMBRES Y RUTAS CONCRETAS (ÚNICA etapa que escribe en DISCO)
    # ==============================================================================
    # Suponiendo una corrida con:
    #   - `pid`         = 48210  (valor real asignado por el sistema operativo)
    #   - `output_dir`  = Path("data/processed/fase6a")
    #   - `report_path` = Path("reports/eda/verificacion_series_exogenas.md")
    #   - `ARCHIVO_PANEL_NACIONAL`   = "panel_nacional_mensual.parquet"
    #   - `ARCHIVO_PANEL_PROVINCIAL` = "panel_provincial_mensual.parquet"
    #   - `resultado`   = tabla nacional (180 × 30), tabla provincial (4,140 × 16)
    #                     y reporte Markdown (101 líneas + `\n` final).
    #
    # ------------------------------------------------------------------------------
    # 1. RUTAS QUE ARMA EN RAM (y carpetas que asegura en disco):
    #    - Crea (si no existen): `data/processed/fase6a/` y `reports/eda/`
    #      *(Si `report_path` fuera un nombre suelto `"reporte.md"`, `.parent` es `"."`.)*
    #    - Destinos finales:
    #        dest_nac  = data/processed/fase6a/panel_nacional_mensual.parquet
    #        dest_prov = data/processed/fase6a/panel_provincial_mensual.parquet
    #        dest_rep  = reports/eda/verificacion_series_exogenas.md
    #    - Temporales hermanos (misma carpeta `.parent` que su destino):
    #        tmp_nac   = data/processed/fase6a/.panel_nacional_mensual.tmp.48210.parquet
    #        tmp_prov  = data/processed/fase6a/.panel_provincial_mensual.tmp.48210.parquet
    #        tmp_rep   = reports/eda/.verificacion_series_exogenas.tmp.48210.md
    #
    # ------------------------------------------------------------------------------
    # 2. LOS 3 ESCENARIOS POSIBLES EN DISCO:
    #
    #    [Escenario A — Todo sale bien]
    #      Paso 1: escribe completos los 3 temporales `.tmp.48210.*` (los `.parquet`
    #              sin índice de filas y comprimidos con `snappy`; el `.md` en UTF-8
    #              conservando saltos `\n`).
    #      Paso 2: `os.replace(tmp_nac, dest_nac)`, luego `tmp_prov -> dest_prov` y
    #              por último `tmp_rep -> dest_rep`. Los 3 `.tmp.48210.*` dejan de
    #              existir al moverse.
    #      `finally`: `tmp_path.exists()` da `False` en los 3; no borra nada.
    #      Resultado en disco: los 3 destinos actualizados, cero temporales sobrantes.
    #
    #    [Escenario B — Fallo en Paso 1 (ej. disco lleno al escribir `tmp_prov`)]
    #      - `tmp_nac` ya se escribió, `tmp_prov` quedó a medias y `tmp_rep` no se creó.
    #      - Paso 2 nunca corre -> `dest_nac`, `dest_prov` y `dest_rep` siguen intactos
    #        con su versión anterior (o sin existir si era la primera corrida).
    #      - `finally`: borra `tmp_nac` y `tmp_prov` con `.unlink()`; ignora `tmp_rep`.
    #      - El error original sube hacia quien llamó a esta función.
    #
    #    [Escenario C — Fallo en Paso 2 (ej. `dest_prov` está abierto/bloqueado en Windows)]
    #      - `os.replace(tmp_nac, dest_nac)` SÍ alcanzó a reemplazar `dest_nac` (NUEVO).
    #      - `os.replace(tmp_prov, dest_prov)` lanza `PermissionError` -> la función
    #        relanza `PermissionError: No se pudo reemplazar '...panel_provincial_mensual.parquet' ...`.
    #      - `finally`: borra `tmp_prov` y `tmp_rep` (`tmp_nac` ya no existe porque se movió).
    #      - OJO: en disco queda mezcla —`dest_nac` NUEVO, `dest_prov` y `dest_rep` VIEJOS—
    #        porque `os.replace()` solo es atómico archivo por archivo.
    # ==============================================================================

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
        # Paso 1: escribimos primero los 3 archivos temporales completos.
        resultado.df_nacional.to_parquet(
            tmp_nac, engine="pyarrow", compression="snappy", index=False
        )
        resultado.df_provincial.to_parquet(
            tmp_prov, engine="pyarrow", compression="snappy", index=False
        )
        tmp_rep.write_text(resultado.reporte_markdown, encoding="utf-8", newline="\n")

        # Paso 2: promovemos cada temporal a su destino final con `os.replace`.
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
        # Limpieza garantizada: si ocurrió un error a mitad de camino, borramos temporales sueltos.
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
    """Orquesta el *pipeline* (cadena secuencial de pasos automáticos de datos)
    completo de `series_exogenas.py` de principio a fin y, solo si `escribir` es
    verdadero y todos los pasos anteriores terminaron sin error, guarda los 3
    archivos finales en disco.

    Firma y parámetros (el `*` obliga a pasar los 7 parámetros por nombre; si se
    pasa alguno por posición lanza `TypeError`):
    - Cuatro `Path` (objetos de Python para rutas de archivo) de ENTRADA (solo
      lectura), con valores por defecto `DEFAULT_*` definidos fuera de este bloque:
      * `excel_ipc_path`: libro `.xlsx` del BCE (Banco Central del Ecuador) con
        el IPC (Índice de Precios al Consumidor: mide cuánto cambian los precios
        de una canasta de bienes y servicios).
      * `excel_reess_path`: libro `.xlsx` del REESS (Registro Estadístico de
        Empleo en la Seguridad Social, operación del INEC —Instituto Nacional de
        Estadística y Censos— construida principalmente con registros de afiliados
        al IESS —Instituto Ecuatoriano de Seguridad Social—).
      * `poblacion_path` y `tasas_mensual_path`: los dos archivos `.parquet`
        (formato binario compacto por columnas para tablas) de población cantonal
        y tasas mensuales de homicidios.
    - Dos `Path` de SALIDA (solo se usan en disco si `escribir` es verdadero;
      `_renderizar_reporte_verificacion` también los recibe para citarlos como
      texto en la Sección 1 del reporte):
      * `output_dir`: carpeta destino de los 2 `.parquet` finales.
      * `report_path`: ruta completa del reporte Markdown `.md` (texto plano
        con formato usando `#`, `**`, `|`), independiente de `output_dir`.
    - `escribir: bool = True` (`bool` = booleano `True` verdadero / `False`
      falso; ojo: `if escribir:` evalúa *truthiness*, así que un texto no vacío
      como `"false"` se trataría como `True` y escribiría en disco).
    - Devuelve `ResultadoSeriesExogenas` (contenedor en memoria RAM —memoria
      temporal mientras corre el programa—, definido fuera de este bloque) con
      4 campos: `df_nacional`, `df_provincial`, `validacion` y `reporte_markdown`.

    Los 6 pasos en orden (si cualquiera lanza error, los siguientes NO corren y
    no se escribe nada en disco):
    1. `_cargar_y_agregar_fase6a(...)` [DISCO: lee 2 `.parquet` -> RAM]:
       valida y agrupa los datos cantonales a nivel nacional y provincial;
       entrega `df_homi_nacional`, `df_homi_provincial`,
       `catalogo_24_provincias` (diccionario código DPA —División
       Político-Administrativa: código único oficial del INEC de 2 dígitos por
       provincia, `"01"` Azuay .. `"24"` Santa Elena, más `"90"` Zonas No
       Delimitadas— -> nombre limpio) y `galapagos_pct_rango`.
    2. `_cargar_ipc_bce(...)` [DISCO: lee 1 `.xlsx` -> RAM]:
       extrae el IPC general y de alimentos, recalcula variaciones porcentuales
       y entrega `df_ipc`, `max_diff_vm` y `max_diff_va`.
    3. `_cargar_reess(...)` [DISCO: lee 1 `.xlsx` -> RAM]:
       lee las 8 hojas requeridas del REESS, verifica los nombres provinciales
       contra `catalogo_24_provincias`, concilia las 6 ecuaciones contables y
       entrega `df_reess_nacional`, `df_reess_provincial`, `metricas_reess` y
       `residuos_provinciales`.
    4. `_construir_paneles(...)` [SOLO RAM]:
       cruza las 5 tablas (`DataFrame`, tablas de filas y columnas de `pandas`)
       y calcula variables derivadas para producir `df_nacional` (180 filas × 30
       columnas en corrida real) y `df_provincial` (23 provincias continentales
       × 180 meses = 4,140 filas × 16 columnas, excluyendo Galápagos `"20"`).
    5. `_validar_invariantes_cruzados(...)` [SOLO RAM]:
       compuerta final de invariantes (reglas que siempre deben cumplirse).
       Toma `total_homicidios_origen` sumando `df_homi_nacional` ya agregada en
       el paso 1 (verifica que los cruces del paso 4 no alteraran el total, sin
       releer el `.parquet` crudo) y devuelve `validacion`
       (`ResumenValidacionExogenas`).
    6. `_renderizar_reporte_verificacion(...)` [SOLO RAM]:
       construye `reporte_md` (`str`, cadena de texto) incluso cuando
       `escribir=False`, y lo empaqueta junto a las tablas y `validacion` dentro
       de `resultado` (`ResultadoSeriesExogenas`).
       Luego, si `escribir` es verdadero, llama a `_escribir_artefactos(...)`
       [DISCO: crea carpetas si faltan y escribe los 2 `.parquet` + 1 `.md` con
       temporales `.tmp.<pid>` y `os.replace()`]; si es `False`, omite toda
       escritura. Al final devuelve `resultado`.

    Nota de memoria: todas las tablas intermedias siguen vivas en variables
    locales en RAM hasta que termina la función.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON FLUJOS CONCRETOS (RAM vs. DISCO)
    # ==============================================================================
    # Rutas ilustrativas tomadas de ejemplos previos (los valores reales vienen de
    # `DEFAULT_*` cuando no se pasan argumentos):
    #   - Entradas (siempre solo lectura, incluso si `escribir=False`):
    #       1. `poblacion_cantonal_2010_2035.parquet`
    #       2. `tasas_homicidios_cantonal_mensual.parquet`
    #       3. `BCEData-4.2.1-202611302213.xlsx`        (IPC BCE)
    #       4. `Indicadores Laborales_Empleo_05_2026.xlsx` (REESS INEC)
    #   - Salidas (solo si `escribir` es verdadero y pasos 1..6 pasan):
    #       1. `<output_dir>/panel_nacional_mensual.parquet`    (180 × 30)
    #       2. `<output_dir>/panel_provincial_mensual.parquet`  (4,140 × 16)
    #       3. `<report_path>` (ej. `reports/eda/verificacion_series_exogenas.md`)
    #
    # ------------------------------------------------------------------------------
    # ESCENARIO A — MODO SIMULACIÓN / PRUEBA (`escribir=False`):
    #   Llamada: `res = ejecutar_pipeline(escribir=False)`
    #   - Disco: LEE los 4 archivos de entrada; NO crea carpetas ni escribe archivos.
    #   - RAM:   ejecuta pasos 1, 2, 3, 4, 5 y 6 (SÍ renderiza `reporte_md`).
    #   - Retorna `res` (`ResultadoSeriesExogenas`) con:
    #       * `res.df_nacional`      -> DataFrame (180 × 30)
    #       * `res.df_provincial`    -> DataFrame (4,140 × 16)
    #       * `res.validacion`       -> ResumenValidacionExogenas
    #       * `res.reporte_markdown` -> str (reporte `.md` completo en texto)
    #
    # ESCENARIO B — CORRIDA NORMAL (`escribir=True` por defecto):
    #   Llamada: `res = ejecutar_pipeline()`
    #   - Hace todo lo del Escenario A y además ejecuta `_escribir_artefactos(...)`,
    #     dejando los 2 `.parquet` y el `.md` en disco.
    #   - Retorna el mismo objeto `res` en RAM.
    #
    # ESCENARIO C — FALLO INTERMEDIO (ej. error en paso 3 `_cargar_reess` o paso 5):
    #   Llamada: `res = ejecutar_pipeline()`
    #   - Lanza `ValueError` (o `FileNotFoundError` si falta un insumo).
    #   - Pasos 6 y `_escribir_artefactos` NO llegan a ejecutarse -> CERO archivos
    #     nuevos ni sobrescritos en disco.
    #
    # ESCENARIO D — LLAMADAS INCORRECTAS:
    #   - `ejecutar_pipeline("archivo.xlsx")` -> `TypeError` (exige argumentos por nombre).
    #   - `ejecutar_pipeline(escribir="false")` -> `bool("false")` es `True`, ¡SÍ escribe!
    # ==============================================================================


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


#BANDERAS
def _construir_parser_cli() -> argparse.ArgumentParser:
    """Construye y devuelve el *parser* (del inglés *parse*, "analizar": objeto
    encargado de leer y traducir texto) de la **CLI** (*Command-Line Interface*:
    interfaz de línea de comandos, usada para correr el módulo desde la terminal)
    de `series_exogenas.py`.

    Trabaja exclusivamente en memoria RAM (memoria temporal mientras corre el
    programa): NO lee, crea, edita ni borra archivos en disco, ni comprueba si
    las rutas existen. Solo arma la configuración que luego usará `main()` para
    leer lo que escriba el usuario —o el orquestador externo `ejecutar_fase6a.py`—
    en la consola.

    Firma y tipos:
    - No recibe parámetros.
    - Devuelve un `argparse.ArgumentParser` (clase de la librería estándar
      `argparse` de Python; *argument parser* = "analizador de argumentos").

    Configuración general del parser:
    - `prog="python -m src.eda_espaciotemporal.series_exogenas"`: nombre del
      comando que se imprime en la ayuda y en los mensajes de error (`-m` indica
      a Python que ejecute un módulo por su nombre de paquete en vez de la ruta
      de un archivo `.py`).
    - `description`: texto breve que aparece en la ayuda automática (generada
      por los flags `-h` / `--help`, que `ArgumentParser` añade solo porque
      `add_help=True` viene activo por defecto). Menciona los 3 archivos de
      salida: dos `.parquet` (formato binario compacto por columnas para tablas)
      y el reporte determinista Markdown `.md` (texto plano con formato usando
      símbolos `#`, `**`, `|`).
    - `allow_abbrev=True` (valor por defecto de `ArgumentParser`): permite usar
      prefijos no ambiguos (ej. `--excel-ipc` en lugar de `--excel-ipc-path`).

    Los 6 *flags* ("banderas": opciones nombradas con doble guion `--`):
    Todos son opcionales (ninguno fija `required=True`); si se omiten, toman su
    constante `DEFAULT_*` (definida fuera de este bloque). El parámetro
    `type=Path` convierte el texto recibido en un objeto `Path` (de `pathlib`,
    librería estándar de Python para manejar rutas de archivo/carpeta) sin
    revisar el disco (una cadena vacía `""` se convierte en `Path(".")`, carpeta
    actual). Al ejecutar `parse_args(...)` sobre el `parser`, `argparse` cambia
    los guiones `-` por guiones bajos `_` para crear los atributos del objeto
    `Namespace` (contenedor de resultados):
    1. `--excel-ipc-path`     -> `args.excel_ipc_path`: Excel del BCE (Banco
       Central del Ecuador) con el IPC (Índice de Precios al Consumidor: mide
       cuánto varían los precios de una canasta de bienes y servicios; hoja
       `Cuadro`).
    2. `--excel-reess-path`   -> `args.excel_reess_path`: Excel del INEC
       (Instituto Nacional de Estadística y Censos) con el REESS (Registro
       Estadístico de Empleo en la Seguridad Social, basado principalmente en
       afiliados al IESS —Instituto Ecuatoriano de Seguridad Social—).
    3. `--poblacion-path`     -> `args.poblacion_path`: ruta a
       `poblacion_cantonal_2010_2035.parquet`.
    4. `--tasas-mensual-path` -> `args.tasas_mensual_path`: ruta a
       `tasas_homicidios_cantonal_mensual.parquet`.
    5. `--output-dir`         -> `args.output_dir`: carpeta de salida para los
       2 paneles `.parquet`.
    6. `--report-path`        -> `args.report_path`: ruta de salida del reporte
       Markdown de verificación.

    Nota: NO define ningún flag para controlar `escribir=False` de
    `ejecutar_pipeline`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON COMANDOS CONCRETOS (solo RAM; disco intacto)
    # ==============================================================================
    # Llamar `parser = _construir_parser_cli()` únicamente devuelve el objeto
    # configurado en RAM; quien lee la terminal luego es `args = parser.parse_args(...)`.
    #
    # ------------------------------------------------------------------------------
    # ESCENARIO A — SIN FLAGS (usa los 6 valores `DEFAULT_*`):
    #   Comando: `python -m src.eda_espaciotemporal.series_exogenas`
    #   Equivale a `parser.parse_args([])`, que produce un `Namespace` con:
    #     args.excel_ipc_path     = DEFAULT_EXCEL_IPC_PATH     (Path)
    #     args.excel_reess_path   = DEFAULT_EXCEL_REESS_PATH   (Path)
    #     args.poblacion_path     = DEFAULT_POBLACION_PATH     (Path)
    #     args.tasas_mensual_path = DEFAULT_TASAS_MENSUAL_PATH (Path)
    #     args.output_dir         = DEFAULT_OUTPUT_DIR         (Path)
    #     args.report_path        = DEFAULT_REPORT_PATH        (Path)
    #
    # ESCENARIO B — SOBRESCRIBIENDO RUTAS (acepta espacio o `=`):
    #   Comando: `python -m src.eda_espaciotemporal.series_exogenas \
    #               --excel-ipc-path=otro_ipc.xlsx --output-dir salida_tmp`
    #   Resultado en RAM:
    #     args.excel_ipc_path = Path("otro_ipc.xlsx")   # reemplaza el default
    #     args.output_dir     = Path("salida_tmp")      # reemplaza el default
    #     (los otros 4 atributos conservan sus valores `DEFAULT_*`)
    #
    # ESCENARIO C — CASOS BORDE Y ERRORES DE `parse_args(...)`:
    #   - `--excel-ipc x.xlsx`        -> `Path("x.xlsx")` (abreviatura válida por `allow_abbrev=True`)
    #   - `--excel-ipc-path no_ex.xlsx` -> `Path("no_ex.xlsx")` (NO comprueba si existe en disco)
    #   - `--excel-ipc-path ""`       -> `Path(".")` (apunta a la carpeta actual)
    #   - `--excel-ipc-path a.xlsx --excel-ipc-path b.xlsx` -> `Path("b.xlsx")` (gana el último)
    #   - `--no-existe`               -> error + `SystemExit(2)` (`unrecognized arguments: --no-existe`)
    #   - `--output-dir` (sin valor)  -> error + `SystemExit(2)` (`expected one argument`)
    #   - `--excel-ipc-path a.xlsx extra` -> error + `SystemExit(2)` (`unrecognized arguments: extra`)
    # ==============================================================================
    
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
    """Construye y devuelve el *parser* (del inglés *parse*, "analizar": objeto
    encargado de leer y traducir texto) de la **CLI** (*Command-Line Interface*:
    interfaz de línea de comandos, usada para correr el módulo desde la terminal)
    de `series_exogenas.py`.

    Trabaja exclusivamente en memoria RAM (memoria temporal mientras corre el
    programa): NO lee, crea, edita ni borra archivos en disco, ni comprueba si
    las rutas existen. Solo arma la configuración que luego usará `main()` para
    leer lo que escriba el usuario —o el orquestador externo `ejecutar_fase6a.py`—
    en la consola.

    Firma y tipos:
    - No recibe parámetros.
    - Devuelve un `argparse.ArgumentParser` (clase de la librería estándar
      `argparse` de Python; *argument parser* = "analizador de argumentos").

    Configuración general del parser:
    - `prog="python -m src.eda_espaciotemporal.series_exogenas"`: nombre del
      comando que se imprime en la ayuda y en los mensajes de error (`-m` indica
      a Python que ejecute un módulo por su nombre de paquete en vez de la ruta
      de un archivo `.py`).
    - `description`: texto breve que aparece en la ayuda automática (generada
      por los flags `-h` / `--help`, que `ArgumentParser` añade solo porque
      `add_help=True` viene activo por defecto). Menciona los 3 archivos de
      salida: dos `.parquet` (formato binario compacto por columnas para tablas)
      y el reporte determinista Markdown `.md` (texto plano con formato usando
      símbolos `#`, `**`, `|`).
    - `allow_abbrev=True` (valor por defecto de `ArgumentParser`): permite usar
      prefijos no ambiguos (ej. `--excel-ipc` en lugar de `--excel-ipc-path`).

    Los 6 *flags* ("banderas": opciones nombradas con doble guion `--`):
    Todos son opcionales (ninguno fija `required=True`); si se omiten, toman su
    constante `DEFAULT_*` (definida fuera de este bloque). El parámetro
    `type=Path` convierte el texto recibido en un objeto `Path` (de `pathlib`,
    librería estándar de Python para manejar rutas de archivo/carpeta) sin
    revisar el disco (una cadena vacía `""` se convierte en `Path(".")`, carpeta
    actual). Al ejecutar `parse_args(...)` sobre el `parser`, `argparse` cambia
    los guiones `-` por guiones bajos `_` para crear los atributos del objeto
    `Namespace` (contenedor de resultados):
    1. `--excel-ipc-path`     -> `args.excel_ipc_path`: Excel del BCE (Banco
       Central del Ecuador) con el IPC (Índice de Precios al Consumidor: mide
       cuánto varían los precios de una canasta de bienes y servicios; hoja
       `Cuadro`).
    2. `--excel-reess-path`   -> `args.excel_reess_path`: Excel del INEC
       (Instituto Nacional de Estadística y Censos) con el REESS (Registro
       Estadístico de Empleo en la Seguridad Social, basado principalmente en
       afiliados al IESS —Instituto Ecuatoriano de Seguridad Social—).
    3. `--poblacion-path`     -> `args.poblacion_path`: ruta a
       `poblacion_cantonal_2010_2035.parquet`.
    4. `--tasas-mensual-path` -> `args.tasas_mensual_path`: ruta a
       `tasas_homicidios_cantonal_mensual.parquet`.
    5. `--output-dir`         -> `args.output_dir`: carpeta de salida para los
       2 paneles `.parquet`.
    6. `--report-path`        -> `args.report_path`: ruta de salida del reporte
       Markdown de verificación.

    Nota: NO define ningún flag para controlar `escribir=False` de
    `ejecutar_pipeline`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO CON COMANDOS CONCRETOS (solo RAM; disco intacto)
    # ==============================================================================
    # Llamar `parser = _construir_parser_cli()` únicamente devuelve el objeto
    # configurado en RAM; quien lee la terminal luego es `args = parser.parse_args(...)`.
    #
    # ------------------------------------------------------------------------------
    # ESCENARIO A — SIN FLAGS (usa los 6 valores `DEFAULT_*`):
    #   Comando: `python -m src.eda_espaciotemporal.series_exogenas`
    #   Equivale a `parser.parse_args([])`, que produce un `Namespace` con:
    #     args.excel_ipc_path     = DEFAULT_EXCEL_IPC_PATH     (Path)
    #     args.excel_reess_path   = DEFAULT_EXCEL_REESS_PATH   (Path)
    #     args.poblacion_path     = DEFAULT_POBLACION_PATH     (Path)
    #     args.tasas_mensual_path = DEFAULT_TASAS_MENSUAL_PATH (Path)
    #     args.output_dir         = DEFAULT_OUTPUT_DIR         (Path)
    #     args.report_path        = DEFAULT_REPORT_PATH        (Path)
    #
    # ESCENARIO B — SOBRESCRIBIENDO RUTAS (acepta espacio o `=`):
    #   Comando: `python -m src.eda_espaciotemporal.series_exogenas \
    #               --excel-ipc-path=otro_ipc.xlsx --output-dir salida_tmp`
    #   Resultado en RAM:
    #     args.excel_ipc_path = Path("otro_ipc.xlsx")   # reemplaza el default
    #     args.output_dir     = Path("salida_tmp")      # reemplaza el default
    #     (los otros 4 atributos conservan sus valores `DEFAULT_*`)
    #
    # ESCENARIO C — CASOS BORDE Y ERRORES DE `parse_args(...)`:
    #   - `--excel-ipc x.xlsx`        -> `Path("x.xlsx")` (abreviatura válida por `allow_abbrev=True`)
    #   - `--excel-ipc-path no_ex.xlsx` -> `Path("no_ex.xlsx")` (NO comprueba si existe en disco)
    #   - `--excel-ipc-path ""`       -> `Path(".")` (apunta a la carpeta actual)
    #   - `--excel-ipc-path a.xlsx --excel-ipc-path b.xlsx` -> `Path("b.xlsx")` (gana el último)
    #   - `--no-existe`               -> error + `SystemExit(2)` (`unrecognized arguments: --no-existe`)
    #   - `--output-dir` (sin valor)  -> error + `SystemExit(2)` (`expected one argument`)
    #   - `--excel-ipc-path a.xlsx extra` -> error + `SystemExit(2)` (`unrecognized arguments: extra`)
    # ==============================================================================
    parser = _construir_parser_cli()
    args = parser.parse_args(argv)
    #OBSERVACION:
    # Python llama a main() sin pasarle nada → el parámetro argv toma su valor
    # por defecto None (vacío) → parser.parse_args(None) detecta que recibió None
    # y va automáticamente a leer sys.argv[1:] (es decir, ["--output-dir", "salida_tmp"] osea lo de la consola),
    # comparándolo contra las 6 reglas de _construir_parser_cli().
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


# Solo arranca automáticamente cuando ejecutas el módulo directamente desde la terminal;
# al importarlo desde `ejecutar_fase6a.py` o `pytest`, esto NO se dispara.
if __name__ == "__main__":
    raise SystemExit(main())
