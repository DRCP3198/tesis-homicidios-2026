"""Auditoría de solo lectura de fuentes exógenas Excel (Fase 6).

Inspecciona libros ``.xlsx`` institucionales (INEC, BCE, MDG, SNAI) sin
modificar los insumos originales ni archivos de las Fases 1 a 5. Combina una
sonda liviana ZIP/OOXML en librería estándar con streaming ``openpyxl`` en modo
``read_only=True, data_only=True``, acumula conteos factuales con evidencia
literal de celda y genera ``reports/eda/auditoria_exogenas_raw.md`` junto con
un resumen compacto ASCII para consola.

Uso:
    python -m src.eda_espaciotemporal.auditar_exogenas
    python -m src.eda_espaciotemporal.auditar_exogenas --input-dir data/external
"""

# -------------------------------------------------------------------------
# ¿QUÉ ES `from __future__ import annotations` Y POR QUÉ TIENE `__`?
#   • En Python, los nombres rodeados de doble guion bajo (`__nombre__`) se
#     llaman "dunder" (Double UNDERscore). Son nombres reservados por el propio
#     lenguaje para funciones internas o especiales (como `__init__`, `__name__`).
#   • `__future__` es un módulo especial que permite activar hoy características
#     de versiones futuras de Python. Debe ir SIEMPRE al principio del archivo
#     (justo después del docstring inicial).
#   • `annotations` em pocas hace mas facil poner auto referencias de clases,
#     por ejemplo en una clase llamada Nodo pongo en un parametro de entrada 
#     de un metodo >> siguiente: "Nodo"    esto funciona bien pero mas facil poner
#     >> siguiente: Nodo    te ahoras las comillas, y tiene ademas de eso
#     implica ciertas ventajas especificas dentro del python. 
# -------------------------------------------------------------------------
from __future__ import annotations

# ── Librería estándar de Python (ya viene instalada con Python) ──
import argparse  # Permite que tu programa reciba órdenes desde la consola y tu puedes especificar cada bandera.
from collections import deque  # meter y sacar datos por ambos extremos, como usar append o pop por ejempol.
from dataclasses import dataclass, field  # Decorador y ayudante para crear clases de datos sin código repetitivo.
                                            # y field: Instanciar estructuras de datos de forma facil, y reglas personalizadas
from datetime import date, datetime, timezone  # Manejo de fechas, horas y zona horaria universal (UTC).
import fnmatch  # filtro simple para buscar nombres de archivos usando asteriscos tipo Windows (ej. `"*.xlsx"`).
import html  # limpia símbolos (`<`, `>`) a `&lt;`, `&gt;` para no romper bloques HTML en vistas rapidas HTML.
from pathlib import Path, PurePosixPath  # Sirven para manejar rutas de carpetas y archivos sin importar el SO (`Path` en disco; 
        #PurePosixPath solo manipula el texto de la ruta con barras /
import platform  # Consulta datos del sistema operativo y la versión exacta de Python.
import re  # Son las expresiones regulares. Imagínalo como un "Buscar" con superpoderes: en vez de buscar una palabra exacta, buscas patrones
            #(por ejemplo, "encuéntrame cualquier número de 4 dígitos que parezca un año").
import sys  # Te da control sobre el programa y el sistema. Aquí se usa para imprimir mensajes de error o salir del programa
import time  # Cronómetro de alta precisión (`perf_counter`) para medir cuántos segundos tarda cada archivo.
from typing import Literal  # Permite restringir una variable a una lista cerrada de textos válidos.
                            #Por ejemplo, decir "esta variable solo puede valer 'si' o 'no', nada más".
import xml.etree.ElementTree as ET  # Sirve para leer archivos XML (archivos de texto estructurados con etiquetas).
import zipfile  # Sirve para abrir archivos comprimidos

# ── Librerías externas (instaladas en `.venv` desde `requirements.txt`) ──
import geopandas as gpd  # Extensión geográfica de pandas; aquí solo lee la tabla `.dbf` del shapefile INEC.
import openpyxl  # Motor especializado para leer libros `.xlsx` fila por fila sin cargar todo en RAM.
from openpyxl.chartsheet import Chartsheet  # Sirve para identificar si una pestaña de Excel contiene solo un gráfico para ignorarla
from openpyxl.utils import get_column_letter  # Convierte número de columna a letra de Excel (`1 → 'A'`, `12 → 'L'`).
from openpyxl.utils.exceptions import InvalidFileException  # Error específico cuando un `.xlsx` está dañado o mal formado.

# ── Módulos propios de este proyecto (Fases 1–5) ──
from src.ingesta.config import (
    ANIO_MAXIMO,                    # Año tope del análisis continental (`2024`).
    ARCHIVO_SHAPEFILE_CANTONES,     # Ruta a `data/raw/cartografia/nxcantones.shp`.
    MAPEO_CARACTERES_CORRUPTOS_SHP, # Diccionario `{'Ð': 'N', 'ð': 'n'}` para reparar `RUMIÐAHUI` / `LOGROÐO`.
    PROJECT_ROOT,                   # Carpeta raíz del proyecto en disco.
    PROVINCIA_INSULAR,              # Constante `"GALAPAGOS"`.
    RAW_DIR,                        # Carpeta `data/raw/` (datos originales de solo lectura).
    REPORTS_DIR,                    # Carpeta `reports/` donde se guardan informes y figuras.
)
from src.utils.texto import normalizar_texto  # Limpia espacios, pasa a MAYÚSCULAS y quita tildes.

# ── Rutas locales por defecto (trasladar a src/ingesta/config.py en Fase 6) ──
# El operador `/` entre un `Path` y un texto une carpetas de forma segura en Windows y Linux.
DEFAULT_INPUT_DIR: Path = RAW_DIR / "variables_adicionales"
DEFAULT_OUTPUT_MD: Path = REPORTS_DIR / "eda" / "auditoria_exogenas_raw.md" #Guardo lo que encontré

# ── Umbrales y límites de escaneo ──
# Protegen la memoria RAM en laptops de 8 GB si algún Excel viene gigante o con millones de filas vacías.
UMBRAL_MB_COMPRIMIDO: float = 30.0          # Alerta por tamaño comprimido (referencia cercana al límite práctico en Git).
UMBRAL_MB_XML_ALERTA: float = 150.0         # Alerta temprana cuando el XML interno descomprimido crece demasiado.
UMBRAL_MB_XML_MAX: float = 300.0            # Tope duro: si pasa de 300 MB descomprimidos, se omite por seguridad.
UMBRAL_MB_SHARED_STRINGS_MAX: float = 100.0 # Tope duro para el diccionario interno de textos compartidos del Excel.

# En Python, los guiones bajos dentro de un número (`100_000`) no cambian su valor: solo ayudan a leer miles.
MAX_SCAN_ROWS: int = 100_000              # Máximo de filas que escanea por pestaña antes de cortar.
MAX_CONSECUTIVE_EMPTY_ROWS: int = 500     # Si ve 500 filas vacías seguidas tras haber visto datos, asume fin de hoja.
MAX_FILAS_HEAD: int = 15                  # Cuántas filas iniciales no vacías muestra en la vista previa.
MAX_FILAS_TAIL: int = 5                   # Cuántas filas finales no vacías muestra en la vista previa.
MAX_FILAS_HEADER_SCAN: int = 20           # Primeras filas no vacías donde busca encabezados anchos (todas las columnas).
MAX_COL_ETIQUETA_SCAN: int = 6  # Columnas A..F (primeras 6 columnas donde suelen estar provincias, cantones o códigos).
MAX_COLS_PREVIEW: int = 12  # Columnas A..L (máximo de columnas mostradas en la tabla de vista previa).
MAX_CHARS_CELDA: int = 70                 # Trunca textos muy largos a 70 caracteres para no deformar la tabla Markdown.
MAX_MERGES_MUESTRA: int = 10              # Máximo de ejemplos de celdas combinadas guardados por hoja.
MAX_EVIDENCIA_TEMPORAL: int = 5           # Máximo de ejemplos literales guardados para años y periodicidad.
MAX_EVIDENCIA_GEO: int = 8                # Máximo de ejemplos literales guardados para coincidencias territoriales.

ANIO_MIN_DETECCION: int = 2000            # Año mínimo aceptado para no confundir números pequeños con años.
ANIO_MAX_DETECCION: int = 2035            # Año máximo aceptado (incluye proyecciones INEC hasta 2035).
# `tuple(...)` crea una tupla inmutable (lista fija que no se puede alterar por accidente).
# Recuerda que en Python `range(2010, 2024)` llega hasta `2023` (el límite derecho es exclusivo).
VENTANA_PLAN: tuple[int, ...] = tuple(range(2010, 2024)) #... indican que acepta cualquier longitud
VENTANA_AMPLIADA: tuple[int, ...] = tuple(range(2010, ANIO_MAXIMO + 1))

# `frozenset` = conjunto "congelado" (inmutable): para buscar rapidamente.
EXTENSIONES_NO_SOPORTADAS_OTRAS: frozenset[str] = frozenset({".xlsb", ".ods", ".xlsm"})
PREFIJOS_PIE_PAGINA: tuple[str, ...] = ("FUENTE:", "NOTA:", "ELABORACION:", "OBSERVACION:")
PALABRAS_ENCABEZADO_DPA: tuple[str, ...] = ("DPA", "COD", "CANTON", "PROV")
ETIQUETAS_NACIONAL: frozenset[str] = frozenset(
    {"NACIONAL", "TOTAL NACIONAL", "ECUADOR", "REPUBLICA DEL ECUADOR", "PAIS"}
)

# ── Vocabularios cerrados ──
# `Literal[...]` estrututa de datos con valores pre-estipulados, permite validar (con editores/linters) qué palabras exactas están permitidas como estado o bandera.
FileStatus = Literal[
    "OK",                 # Todo el archivo `.xlsx` y sus pestañas se leyeron sin errores.
    "UNSUPPORTED_XLS",    # Archivo antiguo `.xls` (requiere convertirse a `.xlsx`).
    "UNSUPPORTED_FORMAT", # Otro formato de hoja (`.xlsb`, `.ods`, `.xlsm`).
    "SKIPPED_TOO_LARGE",  # Omitido porque su XML supera los topes de seguridad de memoria.
    "READ_ERROR",         # Dañado, cifrado, bloqueado por Excel (`PermissionError`) o falló una pestaña.
]
SheetKind = Literal["HOJA_CON_DATOS", "HOJA_VACIA", "HOJA_GRAFICO"]
AlertFlag = Literal[
    "SIZE_GT_30MB", #Size Greater Than 30MB
    "XML_GT_150MB",
    "XML_TOO_LARGE",
    "MERGED_CELLS_IN_HEAD",
    "FORMULA_NO_CACHE",
    "HIDDEN_SHEET",
    "CHARTSHEET",
    "SCAN_TRUNCATED_ROW_CAP",
    "SCAN_TRUNCATED_EMPTY_STREAK",
    "ROMAN_AMBIGUOUS",
    "MIXED_CADENCE",
    "HOMONYM_PROV_CANTON",
    "MULTI_PROVINCE_CANTON",
    "SUBSET_CANTONAL_3_10",
    "DPA_LEADING_ZERO_LOST",
    "YEARS_MISSING_2010_2023",
    "YEAR_2024_MISSING",
]

# ── Expresiones regulares temporales ──
# `re.compile(...)` crea un (regex) objeto buscador (un molde ya armado) para reutilizarlo miles de veces rápido.
# El prefijo `r"..."` (raw string / texto crudo) le dice a Python que NO interprete `\d` o `\b` como escapes de texto.
# Piezas clave usadas aquí:
_RE_ANIO_EXPLICITO = re.compile(r"(?<!\d)(20(?:0\d|1\d|2\d|3[0-5]))(?!\d)")  # Detecta años 2000..2035.
# 1. (?<!\d)             -> Candado izquierdo: que NO haya un número pegado antes.
#    Ejemplo: acepta "Año 2023" o "_2023", pero rechaza "92023".

# 2. (20(?:0\d|1\d|2\d|3[0-5])) -> El objetivo: busca cualquier año del 2000 al 2035.
#    Ejemplo: acepta "2005", "2023" o "2035", pero rechaza "1999" o "2040".

# 3. (?!\d)              -> Candado derecho: que NO haya un número pegado después.
#    Ejemplo: acepta "2023.xlsx" o "2023 ", pero rechaza "20234".

_RE_ANIO_MES_NUM = re.compile(
    r"(?<!\d)(20(?:0\d|1\d|2\d|3[0-5]))[-/.](0?[1-9]|1[0-2])(?!\d)"  # Ej: `2023-01` o `2023/12`.
)
# 1. (?<!\d)                 -> Candado izquierdo: que NO haya un número pegado antes.
#    Ejemplo: acepta "2023-05" o "_2023/12", pero rechaza "12023-05".

# 2. (20(?:0\d|1\d|2\d|3[0-5])) -> El año: busca cualquier año del 2000 al 2035.
#    Ejemplo: acepta "2023", pero rechaza "1999" o "2040".

# 3. [-/.]                   -> El separador: exige un guion, una barra o un punto.
#    Ejemplo: acepta "2023-05", "2023/05" o "2023.05", pero rechaza "2023_05" o "2023 05".

# 4. (0?[1-9]|1[0-2])        -> El mes: busca un mes válido del 1 al 12 (con o sin cero inicial).
#    Ejemplo: acepta "5", "05" o "12", pero rechaza "00" o "13".

# 5. (?!\d)                  -> Candado derecho: que NO haya un número pegado después.
#    Ejemplo: acepta "2023-05.xlsx", pero rechaza "2023-051" o "2023-125".


_RE_MES_ANIO_NUM = re.compile(
    r"(?<!\d)(0?[1-9]|1[0-2])[-/.](20(?:0\d|1\d|2\d|3[0-5]))(?!\d)"  # Ej: `01-2023` o `12/2023`.
)
# 1. (?<!\d)                     -> Candado izquierdo: que NO haya un número pegado antes.
#    Ejemplo: acepta "05-2023" o " 5/2023", pero rechaza "105-2023".

# 2. (0?[1-9]|1[0-2])            -> El mes: busca un mes válido del 1 al 12 (con o sin cero inicial).
#    Ejemplo: acepta "5", "05" o "12", pero rechaza "00" o "13".

# 3. [-/.]                       -> El separador: exige un guion, una barra o un punto.
#    Ejemplo: acepta "05-2023", "05/2023" o "05.2023", pero rechaza "05_2023".

# 4. (20(?:0\d|1\d|2\d|3[0-5]))  -> El año: busca cualquier año del 2000 al 2035.
#    Ejemplo: acepta "2023", pero rechaza "1999" o "2040".

# 5. (?!\d)                      -> Candado derecho: que NO haya un número pegado después.
#    Ejemplo: acepta "05-2023.xlsx", pero rechaza "05-20231".



_RE_ANIO_TRIM = re.compile(
    r"(?<!\d)(20(?:0\d|1\d|2\d|3[0-5]))[\s\-_/.]*(?:T|Q|TRIM(?:ESTRE)?\.?\s*)([1-4])(?!\d)"  # Ej: `2023T1`, `2023 Q2`.
)
#Año seguido de trimestre
# 1. (?<!\d)                        -> Candado izquierdo: sin número pegado antes.
#    Ejemplo: acepta "2023T1", rechaza "12023T1".

# 2. (20(?:0\d|1\d|2\d|3[0-5]))     -> El año (del 2000 al 2035).
#    Ejemplo: acepta "2023", rechaza "1998".

# 3. [\s\-_/.]*                     -> Separador opcional (espacio, -, _, /, . o nada).
#    Ejemplo: acepta "2023T1", "2023-T1" o "2023 Q2".

# 4. (?:T|Q|TRIM(?:ESTRE)?\.?\s*)   -> Etiqueta de trimestre (T, Q, TRIM, TRIM., TRIMESTRE).
#    Ejemplo: acepta "T", "Q", "TRIM." o "TRIMESTRE ", rechaza "SEM".

# 5. ([1-4])                        -> Número de trimestre (solo del 1 al 4).
#    Ejemplo: acepta "1" o "4", rechaza "5" o "0".

# 6. (?!\d)                         -> Candado derecho: sin número pegado después.
#    Ejemplo: acepta "2023T1 ", rechaza "2023T10".

_RE_TRIM_ANIO = re.compile(
    r"(?:T|Q|TRIM(?:ESTRE)?\.?\s*)([1-4])[\s\-_/.]*(20(?:0\d|1\d|2\d|3[0-5]))(?!\d)"  # Ej: `T1-2023`, `TRIM 4 2022`.
)
#trimestre, luego el año

# 1. (?:T|Q|TRIM(?:ESTRE)?\.?\s*)   -> Etiqueta de trimestre (T, Q, TRIM, TRIMESTRE).
#    Ejemplo: acepta "T1-2023" o "TRIM 4 2022".

# 2. ([1-4])                        -> Número de trimestre (1 al 4).
#    Ejemplo: acepta "T2-2023", rechaza "T6-2023".

# 3. [\s\-_/.]*                     -> Separador opcional (espacio, -, _, /, . o nada).
#    Ejemplo: acepta "T12023", "T1-2023" o "TRIM 4 2022".

# 4. (20(?:0\d|1\d|2\d|3[0-5]))     -> El año (2000 al 2035).
#    Ejemplo: acepta "2022", rechaza "2040".

# 5. (?!\d)                         -> Candado derecho: sin número pegado después.
#    Ejemplo: acepta "T1-2023.xlsx", rechaza "T1-20235".


_RE_ROMANO_ANIO = re.compile(
    r"\b(IV|III|II|I)\b[\s\-_/.]*(20(?:0\d|1\d|2\d|3[0-5]))(?!\d)"  # Ej: `I-2024`, `IV 2023`.
)
# Número romano + año

# 1. \b(IV|III|II|I)\b              -> Romano del 1 al 4 como palabra suelta (\b = borde de palabra).
#    Ejemplo: acepta "I-2024" o "IV 2023", rechaza la "I" dentro de "INDICE 2023".

# 2. [\s\-_/.]*                     -> Separador opcional.
#    Ejemplo: acepta "I-2024", "IV 2023" o "II/2022".

# 3. (20(?:0\d|1\d|2\d|3[0-5]))     -> El año (2000 al 2035).
#    Ejemplo: acepta "2024", rechaza "1999".

# 4. (?!\d)                         -> Candado derecho: sin número pegado después.
#    Ejemplo: acepta "I-2024", rechaza "I-20240".


_RE_ANIO_ROMANO = re.compile(
    r"(?<!\d)(20(?:0\d|1\d|2\d|3[0-5]))[\s\-_/.]*\b(IV|III|II|I)\b"  # Ej: `2024-II`.
)
#Año + número romano
# (Igual que el anterior, pero invertido: primero el año, luego el romano)

# 1. (?<!\d)                        -> Candado izquierdo: sin número pegado antes.
#    Ejemplo: acepta "2024-II", rechaza "92024-II".

# 2. (20(?:0\d|1\d|2\d|3[0-5]))     -> El año (2000 al 2035).
#    Ejemplo: acepta "2024", rechaza "2050".

# 3. [\s\-_/.]*                     -> Separador opcional.
#    Ejemplo: acepta "2024-II" o "2024 IV".

# 4. \b(IV|III|II|I)\b              -> Romano del 1 al 4 como palabra suelta.
#    Ejemplo: acepta "2024-II", rechaza "2024-INFO".


_RE_TRIM_SOLO = re.compile(r"\b(?:T|Q)([1-4])\b|\bTRIM(?:ESTRE)?\.?\s*([1-4])\b")  # Ej: `T1`, `Q3`, `TRIMESTRE 2`.
#Trimestre suelto, sin año
# 1. \b(?:T|Q)([1-4])\b             -> Opción A: T o Q pegado a un número del 1 al 4, suelto.
#    Ejemplo: acepta "T1" o "Q3", rechaza "T5" o "AT1".

# 2. |                              -> Significa "O" (sirve cualquiera de las dos opciones).

# 3. \bTRIM(?:ESTRE)?\.?\s*([1-4])\b -> Opción B: TRIM o TRIMESTRE (con punto/espacio opcional) + 1 al 4.
#    Ejemplo: acepta "TRIM 2", "TRIM.3" o "TRIMESTRE 4", rechaza "TRIMESTRE 6".

_RE_ROMANO_CORTO = re.compile(r"^(?:TRIM(?:ESTRE)?\.?\s*)?(I|II|III|IV)$")  # Celda corta con `I`..`IV` (`^` inicio, `$` fin).
#contiene un romano
# 1. ^ ... $                        -> Candados de celda completa (^ inicio, $ fin): no puede haber nada más.
#    Ejemplo: acepta "II", rechaza "Trimestre II de ventas".

# 2. (?:TRIM(?:ESTRE)?\.?\s*)?      -> Prefijo opcional "TRIM" o "TRIMESTRE" (el ? final lo hace opcional).
#    Ejemplo: acepta tanto "II" solo, como "TRIM II" o "TRIMESTRE IV".

# 3. (I|II|III|IV)                  -> El número romano del 1 al 4.
#    Ejemplo: acepta "I", "III", "IV", rechaza "V" o "X".

_RE_ROMANO_EN_TEXTO = re.compile(r"\b(I|II|III|IV)\b")  # Romano suelto dentro de una frase más larga (posible ruido).
#Romano suelto dentro de una frase
# 1. \b ... \b                      -> Bordes de palabra: asegura que el romano esté aislado.
#    Ejemplo: acepta "Fase II del plan", rechaza la "I" dentro de "PROVINCIA".

# 2. (I|II|III|IV)                  -> Busca cualquier romano del 1 al 4 en medio de un texto largo.
#    Ejemplo: atrapa "I" en "Anexo I" (por eso el comentario avisa que puede ser ruido).


_RE_FILA_MERGE = re.compile(r"^[A-Z]+(\d+)")  # Saca el número de fila inicial en rangos combinados (ej. `"B5:D5"` → `5`).
#Número de fila en un rango de Excel)
# 1. ^                              -> Empieza estrictamente desde el primer carácter.
#    Ejemplo: acepta "B5:D5", rechaza " B5:D5" (con espacio adelante).

# 2. [A-Z]+                         -> Una o más letras mayúsculas (el nombre de la columna).
#    Ejemplo: lee "B" en "B5:D5" o "AA" en "AA12:AC12".

# 3. (\d+)                          -> Captura uno o más dígitos seguidos (el número de fila inicial).
#    Ejemplo: en "B5:D5" captura "5"; en "AA12:AC12" captura "12".


_RE_SOLO_DIGITOS = re.compile(r"^\d{3,4}$")  # Celdas con exactamente 3 o 4 dígitos (posibles códigos DPA cantón).
#Celda con exactamente 3 o 4 números
# 1. ^ ... $                        -> Toda la celda completa de inicio a fin (sin letras ni espacios).
#    Ejemplo: acepta "1701", rechaza "1701A" o "Cod 1701".

# 2. \d{3,4}                        -> Exige entre 3 y 4 dígitos exactos (ej. códigos DPA de cantón).
#    Ejemplo: acepta "101" (3 dígitos) o "1701" (4 dígitos), rechaza "12" o "17015".


# Diccionario de traducción: cualquier variante de mes en español/inglés → código uniforme `M01`..`M12`.
_MESES_MAP: dict[str, str] = {
    "ENERO": "M01",
    "ENE": "M01",
    "JAN": "M01",
    "JANUARY": "M01",
    "FEBRERO": "M02",
    "FEB": "M02",
    "FEBRUARY": "M02",
    "MARZO": "M03",
    "MAR": "M03",
    "MARCH": "M03",
    "ABRIL": "M04",
    "ABR": "M04",
    "APR": "M04",
    "APRIL": "M04",
    "MAYO": "M05",
    "MAY": "M05",
    "JUNIO": "M06",
    "JUN": "M06",
    "JUNE": "M06",
    "JULIO": "M07",
    "JUL": "M07",
    "JULY": "M07",
    "AGOSTO": "M08",
    "AGO": "M08",
    "AUG": "M08",
    "AUGUST": "M08",
    "SEPTIEMBRE": "M09",
    "SETIEMBRE": "M09",
    "SEP": "M09",
    "SEPT": "M09",
    "SEPTEMBER": "M09",
    "OCTUBRE": "M10",
    "OCT": "M10",
    "OCTOBER": "M10",
    "NOVIEMBRE": "M11",
    "NOV": "M11",
    "NOVEMBER": "M11",
    "DICIEMBRE": "M12",
    "DIC": "M12",
    "DEC": "M12",
    "DECEMBER": "M12",
}
# ── Buscador automático de meses (Devuelve todos los meses encontrados) ──
# 1. sorted(..., key=len, reverse=True) -> Ordena los meses del más largo al más corto
#    para atrapar primero la palabra completa (ej. "SEPTIEMBRE" antes que "SEP").
# 2. "|".join(...)                      -> Los une con "|" (operador "O"): "SEPTIEMBRE|ENERO|SEP|ENE".
# 3. r"\b(" + ... + r")\b"              -> Pone bordes de palabra para atrapar solo meses sueltos
#    (ej. acepta "Ventas ENERO" o "SEP-2023", pero ignora "MAR" si esta dentro de "MARGEN", y tengo como
#  resultado por ejemplo: ['JAN', 'FEB'] , o ['enero', 'feb', 'april'] o ['january', 'enero', 'ene']).
_RE_MES_TOKEN = re.compile( #egular Expression (Expresión Regular)
    r"\b(" + "|".join(sorted(_MESES_MAP.keys(), key=len, reverse=True)) + r")\b"
)

# ── Traductor de números romanos a trimestres estándar ──
# Diccionario texto->texto para unificar formatos (ej. si el Excel dice "II", lo traduce a "Q2").
_ROMANO_A_TRIM: dict[str, str] = {"I": "Q1", "II": "Q2", "III": "Q3", "IV": "Q4"}


# ── Contratos de datos inmutables ──
# -------------------------------------------------------------------------
# GUÍA RÁPIDA: ¿Qué es `class` y qué hace `@dataclass(frozen=True)`?
#   • Una `class` (clase) es un PLANO o MOLDE para fabricar objetos ("instancias").
#     Por ejemplo, `EvidenciaCelda` es el plano, y cuando hacemos
#     `EvidenciaCelda(fila=12, columna="A", ...)` fabricamos un objeto concreto.
#   • `@dataclass` es un "decorador" (lleva `@` arriba) que escribe por nosotros
#     el constructor (`__init__`), la impresión legible y la comparación `==`.
#   • `frozen=True` "congela" el objeto: una vez fabricado NO se puede alterar
#     ninguno de sus campos (es de solo lectura; evita bugs accidentales).
#   • Cuando un campo lleva `= field(default_factory=set)` en vez de `= set()`,
#     es para que cada objeto nuevo reciba su propio conjunto/lista independiente
#     y no compartan la misma memoria entre objetos distintos.
# -------------------------------------------------------------------------


@dataclass(frozen=True) #anotacion en java pero en python es decorador, inizializa metodos repetitivos en clases
#frozen: objeto completo sea inmutable (solo lectura) una vez que se crea.
class CatalogoTerritorialINEC:
    """Catálogo territorial INEC cargado en solo lectura sin geometrías."""

    disponible: bool                                       # `True` si se pudo leer el shapefile oficial.
    nota: str                                              # Resumen legible de cuántas provincias/cantones se cargaron.
    provincias: frozenset[str] = frozenset()               # Las 24 provincias oficiales normalizadas.
    provincias_continentales: frozenset[str] = frozenset() # 23 provincias (sin Galápagos).
    cantones_nombres_unicos: frozenset[str] = frozenset()  # Nombres únicos de cantón (219 porque hay homónimos).
    cantones_galapagos: frozenset[str] = frozenset()       # 3 cantones insulares (`ISABELA`, `SAN CRISTOBAL`, `SANTA CRUZ`).
    ex_znd: frozenset[str] = frozenset()                   # 3 códigos de ex Zonas No Delimitadas (`9001`, `9003`, `9004`).
    # `tuple[tuple[str, str], ...]` significa "una tupla de pares (código, nombre) de largo variable".
    dpa_provincias: tuple[tuple[str, str], ...] = ()       # Pares `(cod_2_digitos, nombre_provincia)`.
    dpa_cantones: tuple[tuple[str, str], ...] = ()         # Pares `(cod_4_digitos, nombre_canton)`.
    homonimos_prov_canton: frozenset[str] = frozenset()    # Nombres que son a la vez provincia y cantón (ej. `LOJA`).
    cantones_multiprovincia: frozenset[str] = frozenset()  # Cantones cuyo nombre se repite en >1 provincia (ej. `BOLIVAR`).


@dataclass(frozen=True)
class EvidenciaCelda:
    """Cita literal de una celda donde se observó una señal factual."""

    fila: int          # Número de fila real en Excel (empieza en 1).
    columna: str       # Letra de columna en Excel (`"A"`, `"B"`, `"AA"`, etc.).
    valor_literal: str # Texto exacto visto en la celda (recortado si era muy largo).
    categoria: str     # Tipo de pista detectada (`"fecha"`, `"canton"`, `"dpa_canton"`, etc.).


@dataclass(frozen=True)
class FilaPreview:
    """Fila no vacía recortada a las columnas A..L para vista previa."""

    fila_excel: int            # Fila real en la hoja de Excel.
    celdas: tuple[object, ...] # Tupla con los valores de las primeras hasta 12 columnas (`A..L`).
    cols_omitidas: int         # Cuántas columnas quedaron fuera a la derecha de la `L`.


@dataclass(frozen=True)
class MetadatosXmlHoja:
    """Metadatos estructurales OOXML obtenidos mediante sonda stdlib."""

    num_merge_cells: int = 0              # Total de bloques de celdas combinadas en la pestaña.
    merges_en_head: tuple[str, ...] = ()  # Muestra de combinaciones que tocan las filas 1..15 (ej. `"A1:F1"`).
    formulas_sin_cache: int = 0           # Celdas con fórmula `<f>` pero sin valor guardado `<v>` (saldrían vacías).


@dataclass
class AcumuladorPistasHoja:
    """Acumulador mutable interno utilizado durante el recorrido en streaming."""

    # Nota: esta clase NO tiene `frozen=True` porque es la "libreta de apuntes" que va
    # acumulando conteos fila por fila mientras leemos la hoja; al final se congela en `SheetAudit`.
    # Los campos con `_` al inicio (ej. `_evidencia_geo_valores`) son índices auxiliares internos.
    anios: set[int] = field(default_factory=set)
    evidencia_anios: list[EvidenciaCelda] = field(default_factory=list)
    senales_periodicidad: set[str] = field(default_factory=set) #aca se usa set para evitar almacenar duplicados. y con filed creo una caja vacia de sets
    periodos_por_anio: dict[int, set[str]] = field(default_factory=dict)
    evidencia_periodicidad: list[EvidenciaCelda] = field(default_factory=list)
    romano_ambiguo: bool = False
    provincias_match: set[str] = field(default_factory=set)
    cantones_nombre_match: set[str] = field(default_factory=set)
    dpa_canton_match: set[str] = field(default_factory=set)
    ex_znd_match: set[str] = field(default_factory=set)
    mencion_nacional: bool = False
    dpa_sin_cero_inicial: bool = False
    evidencia_geo: list[EvidenciaCelda] = field(default_factory=list)
    _evidencia_geo_valores: set[str] = field(default_factory=set)
    cols_dpa_header: set[int] = field(default_factory=set)
    _anios_por_col_header: dict[int, int] = field(default_factory=dict)


@dataclass(frozen=True)
class SheetAudit:
    """Resultado factual consolidado para una pestaña de Excel."""

    sheet_id: str        # Identificador único en el reporte, ej. `"F01.S01"`.
    nombre: str          # Nombre visible de la pestaña en Excel.
    sheet_state: str     # Visibilidad en Excel: `"visible"`, `"hidden"` o `"veryHidden"`.
    tipo_hoja: SheetKind # `"HOJA_CON_DATOS"`, `"HOJA_VACIA"` o `"HOJA_GRAFICO"`.
    dim_declarada: str   # Rango que Excel dice tener (a veces miente o está `"unsized"`).
    filas_no_vacias: int
    ultima_fila_no_vacia: int
    max_col_real: int
    filas_escaneadas: int
    meta_xml: MetadatosXmlHoja | None
    head_rows: tuple[FilaPreview, ...]
    tail_rows: tuple[FilaPreview, ...]
    anios_detectados: tuple[int, ...]
    faltantes_2010_2023: tuple[int, ...]
    tiene_2024: bool
    evidencia_anios: tuple[EvidenciaCelda, ...]
    senales_periodicidad: tuple[str, ...]
    cadencia_por_anio: tuple[tuple[int, int], ...]
    evidencia_periodicidad: tuple[EvidenciaCelda, ...]
    coincidencias_prov: int
    coincidencias_canton_nombre: int
    coincidencias_dpa_canton: int
    coincidencias_ex_znd: int
    mencion_nacional: bool
    evidencia_geo: tuple[EvidenciaCelda, ...]
    banderas: tuple[AlertFlag, ...] #una tupla inmutable que guarda cuantas etiquetas de alerta sean necesarias
    error_hoja: str | None = None


@dataclass(frozen=True)
class FileAudit:
    """Resultado factual consolidado para un archivo descubierto."""

    file_id: str # Identificador en el reporte, ej. `"F01"`, `"F02"`.
    nombre: str
    ruta_relativa_posix: str
    extension: str
    tamano_mb: float
    tamano_xml_mb: float | None
    tamano_shared_strings_mb: float | None
    estado: FileStatus
    banderas: tuple[AlertFlag, ...]
    nota_diagnostica: str
    tiempo_seg: float
    hojas: tuple[SheetAudit, ...] = () # Tupla de fichas `SheetAudit` (una por cada pestaña del libro).


@dataclass(frozen=True)
class AuditReport:
    """Contenedor raíz compartido por los renderizadores Markdown y consola."""

    fecha_utc: str
    python_version: str
    openpyxl_version: str
    input_dir_posix: str
    output_md_posix: str
    catalogo_disponible: bool
    catalogo_nota: str
    total_descubiertos: int
    temporales_office: int
    otros_no_excel: int
    archivos: tuple[FileAudit, ...] # Tupla con todos los `FileAudit` inspeccionados.


# ── Utilidades auxiliares ──
# NOTA SOBRE EL GUION BAJO INICIAL (`_nombre`):
#   En Python, empezar una función o variable con UN guion bajo (`_`) es una convención:
#   significa "ayudante interno de este archivo" (no está pensado para importarse desde fuera).
#   Es distinto del doble guion bajo (`__nombre__`), que usa el lenguaje para magia interna.


def _celda_no_vacia(valor: object) -> bool:
    """Retorna True si la celda contiene un dato real (preserva 0 y False)."""
    if valor is None:
        return False
    if isinstance(valor, str):
        # `\xa0` es el "espacio irrompible" (&nbsp;) que Excel suele pegar en celdas aparentemente vacías.
        # Si quitamos ese carácter y espacios extremos (`.strip()`) y no queda nada, la celda está vacía.
        return valor.replace("\xa0", " ").strip() != ""
    # Si es `0` o `False`, `None` no aplica y no es `str`, así que cuenta como dato válido (`True`).
    return True


def _reparar_y_normalizar_texto_shp(texto: object) -> str:
    """Aplica MAPEO_CARACTERES_CORRUPTOS_SHP (dentro del shp tengo tabla de atributos con los nombres de cada zona) antes de normalizar_texto()."""
    if not isinstance(texto, str):
        return ""
    reparado = texto
    # En `nxcantones.shp` la letra Ñ quedó grabada como `Ð` (`RUMIÐAHUI`, `LOGROÐO`).
    # La cambiamos por `N` ANTES de `normalizar_texto`, porque `unidecode("Ð")` daría `D` (`RUMIDAHUI`).
    for corrupto, reemplazo in MAPEO_CARACTERES_CORRUPTOS_SHP.items():
        reparado = reparado.replace(corrupto, reemplazo)
    return str(normalizar_texto(reparado))


def _ruta_relativa_segura(ruta: Path, base_alterna: Path) -> str:
    """Formatea una ruta POSIX relativa a PROJECT_ROOT sin exponer rutas absolutas."""
    """RESUMEN: hace que la ruta empieze desde la carpeta principal del proyecto, usando barras normales / y ocultando las capetas personales del PC"""
    # Convierte rutas como `C:\Users\usuario\...\archivo.xlsx` en `data/raw/.../archivo.xlsx`
    # con barras `/` estilo POSIX, para no filtrar nombres de usuario locales en el reporte.
    ruta_res = ruta.resolve()
    try:
        return ruta_res.relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        # Si el archivo viene de una carpeta fuera del proyecto (`--input-dir C:\OtraCarpeta`),
        # intentamos expresarlo relativo a esa carpeta externa; si falla, dejamos solo el nombre.
        try:
            rel_alt = ruta_res.relative_to(base_alterna.resolve()).as_posix()
            return rel_alt if rel_alt != "." else ruta_res.name
        except ValueError:
            return ruta_res.name


def _local_name(tag: str) -> str: #local (propio/corto) + name (nombre)
    """Extrae el nombre local de una etiqueta XML eliminando el namespace."""
    # Al leer los XML de Excel, el parser de Python (ElementTree) representa cada etiqueta
    # prefijándola con la URL del namespace entre llaves: `"{http://schemas...}sheet"`.
    # sheet es "hoja" (una pestaña de Excel).
    # `.rsplit("}", 1)[1]` corta por la última `}` y devuelve solo `"sheet"`. 
    # PARA: Para no escribir la URL larga en cada if y 
    # asegurar que el script funcione sin importar qué versión de Excel creó el archivo.
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def _anchor_id(raw_id: str) -> str: #anchor (ancla) + id (identificador).
    """Devuelve un identificador limpio y válido para usarlo en anclas HTML (tipo clicj en índice de Wikipedia)."""
    """Ejempol del identificador>> Archivo 1 (ventas_2023.xlsx), pestaña 1 (Resumen) → F01.S01 """
    # Convierte `"F01.S01"` en `"f01-s01"` para que los enlaces internos `#f01-s01` de la tabla
    # salten directo a la ficha `<a id="f01-s01"></a>` correspondiente en el Markdown.
    return re.sub(r"[^a-z0-9]+", "-", raw_id.lower()).strip("-") #


# ── Etapa 0: Catálogo territorial INEC ──
#EJEMPLO MAESTRO
# ==============================================================================
# EJEMPLO COMPLETO DE ENTRADA Y SALIDA DE `cargar_catalogo_territorial_inec()`
# ==============================================================================
# * Sigla DPA = División Político Administrativa (estándar oficial del INEC).
#
# 1. ENTRADA: Ruta a `nxcantones.shp` cuya tabla interna (.dbf) tiene estas 6 filas:
#    | DPA_PROVIN       | DPA_DESPRO           | DPA_CANTON    | DPA_DESCAN        | Caso especial que prueba              |
#    | (Cód. Provincia) | (Nombre Provincia)   | (Cód. Cantón) | (Nombre Cantón)   |                                       |
#    |------------------|----------------------|---------------|-------------------|---------------------------------------|
#    | "3"              | "CAÐAR"              | "301"         | "Azogues"         | Ceros faltantes + letra `Ð` corrupta  |
#    | "4"              | "Carchi"             | "402"         | "Bolívar"         | Cantón repetido (1ra vez) + tilde     |
#    | "13"             | "Manabí"             | "1302"        | "Bolívar"         | Cantón repetido (2da vez, otra prov.) |
#    | "11"             | "Loja"               | "1101"        | "Loja"            | Homónimo (mismo nombre prov. y cant.) |
#    | "20"             | "Galápagos"          | "2001"        | "San Cristóbal"   | Provincia insular (código 20)         |
#    | "90"             | "Zona No Delimitada" | "9001"        | "Las Golondrinas" | Ex-ZND (código 90 -> se aparta)       |
#
# 2. SALIDA: Devuelve un objeto inmutable `CatalogoTerritorialINEC` con estos valores:
#    - disponible              = True
#    - nota                    = "INEC cargado (5 provincias, 5 códigos DPA cantón [4 cont. + 1 Galápagos],
#                                 4 nombres únicos de cantón, 1 ex-ZND código 90)"
#    - provincias              = frozenset({"CANAR", "CARCHI", "LOJA", "MANABI", "GALAPAGOS"})
#    - provincias_continentales= frozenset({"CANAR", "CARCHI", "LOJA", "MANABI"})  # Sin Galápagos
#    - cantones_nombres_unicos = frozenset({"AZOGUES", "BOLIVAR", "LOJA", "SAN CRISTOBAL"})  # 4 únicos (BOLIVAR se fusiona)
#    - cantones_galapagos      = frozenset({"SAN CRISTOBAL"})
#    - ex_znd                  = frozenset({"9001"})  # Apartado; no infla provincias ni cantones
#    - dpa_provincias          = (("03", "CANAR"), ("04", "CARCHI"), ("11", "LOJA"), ("13", "MANABI"), ("20", "GALAPAGOS"))
#    - dpa_cantones            = (("0301", "AZOGUES"), ("0402", "BOLIVAR"), ("1101", "LOJA"), ("1302", "BOLIVAR"), ("2001", "SAN CRISTOBAL"))
#    - homonimos_prov_canton   = frozenset({"LOJA"})     # Existe a la vez como provincia y cantón
#    - cantones_multiprovincia = frozenset({"BOLIVAR"})  # Existe en 2 provincias (CARCHI y MANABI)
#
# * NOTA (Caso de error): Si el archivo no existe, falla al leer o le falta alguna columna DPA,
#   no lanza error: devuelve `CatalogoTerritorialINEC(disponible=False, nota="Motivo del fallo...")`.
# ==============================================================================


def cargar_catalogo_territorial_inec(
    ruta_shp: Path = ARCHIVO_SHAPEFILE_CANTONES,
) -> CatalogoTerritorialINEC:
    """Carga únicamente la tabla de atributos de nxcantones.shp (sin geometrías)."""
    # Si el shapefile no existe, no abortamos: devolvemos el catálogo apagado (`disponible=False`)
    # para que el auditor pueda seguir revisando cualquier Excel sin cruce territorial.
    if not ruta_shp.exists():
        return CatalogoTerritorialINEC(
            disponible=False,
            nota=f"Shapefile INEC no encontrado en {_ruta_relativa_segura(ruta_shp, PROJECT_ROOT)}",
        )

    try:
        # `ignore_geometry=True` lee solo la tabla `.dbf` e ignora los polígonos (17 MB):
        # arranca en milisegundos y ahorra memoria RAM.
        tabla = gpd.read_file(ruta_shp, ignore_geometry=True)
    # `# noqa: BLE001` le indica al verificador de estilo (linter) que capturar `Exception` general
    # aquí es intencional: queremos degradar suavemente sin romper toda la auditoría.
    except Exception as exc:  # noqa: BLE001
        return CatalogoTerritorialINEC(
            disponible=False,
            nota=f"Error al leer atributos del shapefile INEC ({type(exc).__name__}: {exc})",
        )

    # Resta de conjuntos (`set`): verifica en una línea si falta alguna columna obligatoria.
    # es decir verifico que existan los 4 encabezados de columna obligatorios en la tabla del shapefile
    columnas_requeridas = {"DPA_PROVIN", "DPA_DESPRO", "DPA_CANTON", "DPA_DESCAN"}

    faltantes = columnas_requeridas - set(tabla.columns)
    if faltantes:
        return CatalogoTerritorialINEC(
            disponible=False,
            nota=f"Faltan columnas DPA en shapefile INEC: {sorted(faltantes)}",
        )


    #For siguiente en resumen:    
    # Recorre cada fila (cantón) de la tabla INEC:
    # - Estandariza códigos DPA con ceros a la izquierda (2 dígitos provincia, 4 cantón) y limpia nombres.
    # - Aparta el código "90" (ex-ZND) (exzona no delimitada) con `continue` para no alterar el conteo oficial.
    # - Llena los conjuntos/mapas, registra en qué provincias aparece cada cantón y separa Galápagos ("20").

    provincias: set[str] = set()
    provincias_cont: set[str] = set()
    cantones_nombres: set[str] = set()
    cantones_galapagos: set[str] = set()
    ex_znd: set[str] = set()
    dpa_prov: dict[str, str] = {}
    dpa_canton: dict[str, str] = {}
    canton_a_provs: dict[str, set[str]] = {}

    # En `for _, fila in ...`, el `_` solitario significa "el índice de fila no nos interesa".
    for _, fila in tabla.iterrows():
        # `.zfill(2)` y `.zfill(4)` rellenan con ceros a la izquierda (`"1"` → `"01"`, `"101"` → `"0101"`).
        cod_prov = str(fila["DPA_PROVIN"]).strip().zfill(2)
        cod_canton = str(fila["DPA_CANTON"]).strip().zfill(4)
        nom_prov = _reparar_y_normalizar_texto_shp(fila["DPA_DESPRO"])
        nom_canton = _reparar_y_normalizar_texto_shp(fila["DPA_DESCAN"])

        # Código `90` = 3 antiguas Zonas No Delimitadas (`Las Golondrinas`, `Manga del Cura`, `El Piedrero`).
        # Las apartamos a `ex_znd` para no inflar el conteo oficial de 24 provincias y 221 cantones.
        if cod_prov == "90":
            ex_znd.add(cod_canton)
            continue

        provincias.add(nom_prov)
        dpa_prov[cod_prov] = nom_prov
        dpa_canton[cod_canton] = nom_canton
        cantones_nombres.add(nom_canton)
        # `.setdefault(clave, set()).add(...)`: si el cantón no estaba en el diccionario, crea un `set()` vacío y añade la provincia.
        canton_a_provs.setdefault(nom_canton, set()).add(nom_prov)

        # Separa los 3 cantones insulares de Galápagos (código provincia `20`) del resto continental.
        if nom_prov == PROVINCIA_INSULAR or cod_prov == "20":
            cantones_galapagos.add(nom_canton)
        else:
            provincias_cont.add(nom_prov)

    # Intersección de conjuntos (`&`): nombres que aparecen a la vez como provincia y como cantón (ej. `LOJA`, `BOLIVAR`).
    homonimos_prov_canton = frozenset(provincias & cantones_nombres)
    # Comprensión de conjunto: cantones cuyo nombre existe en más de 1 provincia distinta (ej. `BOLIVAR` en Carchi y Manabí).
    cantones_multiprov = frozenset(
        canton for canton, provs in canton_a_provs.items() if len(provs) > 1
    )

    nota = (
        f"INEC cargado ({len(dpa_prov)} provincias, {len(dpa_canton)} códigos DPA cantón "
        f"[{len(dpa_canton) - len(cantones_galapagos)} cont. + {len(cantones_galapagos)} Galápagos], "
        f"{len(cantones_nombres)} nombres únicos de cantón, {len(ex_znd)} ex-ZND código 90)"
    )

    return CatalogoTerritorialINEC(
        disponible=True,
        nota=nota,
        provincias=frozenset(provincias),
        provincias_continentales=frozenset(provincias_cont),
        cantones_nombres_unicos=frozenset(cantones_nombres),
        cantones_galapagos=frozenset(cantones_galapagos),
        ex_znd=frozenset(ex_znd),
        dpa_provincias=tuple(sorted(dpa_prov.items())),
        dpa_cantones=tuple(sorted(dpa_canton.items())),
        homonimos_prov_canton=homonimos_prov_canton,
        cantones_multiprovincia=cantones_multiprov,
    )


# ── Etapa 1b: Sonda ZIP/OOXML en librería estándar ──
# ¿Por qué miramos el archivo `.xlsx` por dentro antes de usar `openpyxl`?
#   1. Un `.xlsx` moderno (formato OOXML) es en realidad un archivo `.zip` que guarda carpetas
#      como `xl/workbook.xml`, `xl/sharedStrings.xml` y `xl/worksheets/sheet1.xml`.
#   2. `openpyxl` en modo rápido (`read_only=True`) NO expone cuántas celdas combinadas hay ni
#      distingue si una fórmula quedó sin resultado guardado. Esta sonda ligera lo lee directo del XML.
#   3. Permite medir cuánto pesa el XML descomprimido ANTES de abrirlo, evitando colapsar la RAM.


def _normalizar_destino_ooxml(target: str) -> str | None: #ooxml → Sigla en inglés de Office Open XML
    """Normaliza una ruta interna de workbook.xml.rels (que es un indice interno de excel) rechazando rutas inseguras.
    Cabe recalcar que esta ruta (o rutas) se obtiene previamente del excel"""
    limpio = target.replace("\\", "/").strip()
    if not limpio:
        return None
    if limpio.startswith("/"):
        candidato = limpio.lstrip("/") #"/xl/worksheets/sheet1.xml"->"xl/worksheets/sheet1.xml"
    else:
        candidato = f"xl/{limpio}" # "worksheets/sheet1.xml" -> "xl/worksheets/sheet1.xml"
    partes = PurePosixPath(candidato).parts #corta el texto en pedacitos (una tupla) y de paso limpia basura como barras dobles
    #"xl/worksheets/sheet1.xml" → ("xl", "worksheets", "sheet1.xml")

    # Guardía de seguridad (path traversal): rechaza rutas con `..` que intenten salirse del directorio interno.
    if ".." in partes: #.. significa "retroceder una carpeta", puede ser algo malicioso
        return None
    normalizado = "/".join(partes) #("xl", "worksheets", "sheet1.xml") → "xl/worksheets/sheet1.xml"
    # Solo nos interesan hojas de cálculo reales (`xl/worksheets/...`), ignorando gráficos o enlaces externos.
    if not normalizado.lower().startswith("xl/worksheets/"): #Pasa todo a minúsculas y ve que inicie con "xl/worksheets/"
        return None
    return normalizado


def _mapear_hojas_xml(zf: zipfile.ZipFile) -> dict[str, str]:
    """Asocia cada nombre de hoja en workbook.xml a su miembro xl/worksheets/*.xml.
    Recalcar antes otra función abrió el .xlsx como un .zip y guardo en una variable ZipFile"""
    # ==============================================================================
# EJEMPLO MAESTRO DE `_mapear_hojas_xml(zf)`
# ==============================================================================
# Excel separa el nombre de la pestaña y su archivo XML usando un código puente (`rId`).
# Esta función cruza ambos archivos internos del `.xlsx` (ZIP):
#
# 1. EN `xl/workbook.xml` (Nombres visibles de las pestañas -> código puente `rId`):
#    <sheet name="Guayas"    r:id="rId1" />
#    <sheet name="Pichincha" r:id="rId2" />
#
# 2. EN `xl/_rels/workbook.xml.rels` (Código puente `rId` -> ruta del archivo interno):
#    <Relationship Id="rId1" Target="worksheets/sheet1.xml" />           -> Válida (hoja real)
#    <Relationship Id="rId2" Target="/xl/worksheets/sheet2.xml" />       -> Válida (se normaliza)
#    <Relationship Id="rId3" Target="styles.xml" />                      -> Ignorada (no es hoja)
#    <Relationship Id="rId4" Target="https://..." TargetMode="External"/>-> Ignorada (enlace externo)
#
# 3. RESULTADO QUE DEVUELVE LA FUNCIÓN (`dict[str, str]`):
#    {
#        "Guayas":    "xl/worksheets/sheet1.xml",
#        "Pichincha": "xl/worksheets/sheet2.xml",
#    }
# ==============================================================================
    # Índice de todos los archivos dentro del zip en minúsculas → nombre exacto (evita líos de mayúsculas).
    miembros = {info.filename.lower(): info.filename for info in zf.infolist()} #diccionario, hago un for "dicotomico" para cuardar los nombres de archivos xml, clave (minusculas) - valor (original)
    wb_path = miembros.get("xl/workbook.xml") #workbook = libro de trabajo, obtengo el valor original
    rels_path = miembros.get("xl/_rels/workbook.xml.rels") # elationships = relaciones, obtengo el calro original
    if not wb_path or not rels_path:
        return {}

    # Paso 1: En `workbook.xml.rels` cada hoja tiene un ID de relación (`rId1`) apuntando a un XML (`worksheets/sheet1.xml`).
    rid_a_target: dict[str, str] = {} #Relationship ID= ID de relación
    with zf.open(rels_path) as fh: #with zf.open(rels_path) abre una puerta hacia el archivo y te da la llave (fh)
        #En cuanto sales de ese bloque (incluso si ocurre un error en medio), with cierra la puerta automáticamente 
        #(fh.close()) para que el sistema operativo libere ese recurso y no quede "abierto" consumiendo memoria.
        tree_rels = ET.parse(fh) #tree (árbol) + rels (relaciones) #ET: Element = elemento + Tree = árbol
        for elem in tree_rels.getroot(): #tree_rels.getroot() es la carpeta principal (<Relationships>). y obtengo cada archibo.
            if _local_name(elem.tag) != "Relationship":
                continue
            if elem.attrib.get("TargetMode", "").lower() == "external":#si TargetMode no existe, 
                #devuélveme un texto vacío "" en lugar de None. Así el .lower() nunca falla. Si sí existe y dice "External", 
                #el continue lo salta porque es un enlace web o archivo externo.
                continue
            rid = elem.attrib.get("Id") #Relationship ID
            target = elem.attrib.get("Target", "") #target (objetivo / blanco / destino) ejemplo "worksheets/sheet1.xml", todavia no "Guayas"
            norm = _normalizar_destino_ooxml(target) #normalizado
            if rid and norm and norm.lower() in miembros: #verifico que no sean none, y verifico si esta dentro de ("in") mienbros
                rid_a_target[rid] = miembros[norm.lower()] #clave "rId1" y valor "xl/worksheets/Sheet1.xml" , norm.lower() contendria "xl/worksheets/sheet1.xml"

    # Paso 2: En `workbook.xml` cruzamos el nombre visible de cada pestaña con su archivo XML.
    # - Usa `.iter()` porque `<sheet>` no está en la raíz, sino anidado dentro de `<sheets>`.
    #
    # ¿Por qué necesitamos el `for` para sacar `r:id`?
    # En `workbook.xml`, Excel define el apodo `r` en la línea 1 y luego lo usa en `<sheet>`:
    #   <workbook xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
    #       <sheets>
    #           <sheet name="Guayas" r:id="rId1" />
    #       </sheets>
    #   </workbook>
    #
    # Producto de `ET.parse()`, Python reemplaza el apodo `r:` por su URL completa en `elem.attrib`:
    #   {
    #       "name": "Guayas",
    #       "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id": "rId1"
    #   }
    #
    # Como `elem.attrib.get("r:id")` devolvería `None`, recorremos los atributos con un `for`,
    # limpiamos esa URL con `_local_name(k)` hasta hallar `"id"` y así extraemos el valor `"rId1"`.
    # Cruce final: `"Guayas"` + `"rId1"` -> busca en `rid_a_target` -> `"xl/worksheets/Sheet1.xml"`.
    hoja_a_miembro: dict[str, str] = {}
    with zf.open(wb_path) as fh:
        tree_wb = ET.parse(fh)
        for elem in tree_wb.getroot().iter():
            if _local_name(elem.tag) != "sheet":
                continue
            nombre = elem.attrib.get("name")
            rid = None
            for k, v in elem.attrib.items():
                if _local_name(k) == "id":
                    rid = v
                    break
            if nombre and rid and rid in rid_a_target:
                hoja_a_miembro[nombre] = rid_a_target[rid]

    return hoja_a_miembro


def _escanear_xml_hoja(zf: zipfile.ZipFile, miembro_xml: str) -> MetadatosXmlHoja:
    """Escanea el XML de una hoja en modo streaming (bajo consumo de RAM) para detectar
    celdas combinadas y fórmulas sin valor calculado ("cacheadas").
    ¿Por qué existe?
    1. Si una hoja tiene 500.000 filas, cargarla entera con `ET.parse()` saturaría la RAM.
    2. Si un sistema generó fórmulas sin guardar su resultado (`<v>`), `openpyxl(data_only=True)`
       leerá `None` (vacío) silenciosamente. Esta función levanta esa alerta antes de procesar.
    """

    # ==============================================================================
    # EJEMPLO MAESTRO DE `_escanear_xml_hoja(zf, "xl/worksheets/sheet1.xml")`
    # ==============================================================================
    # GLOSARIO DE VARIABLES CLAVE:
    # - `miembro_xml`: ("miembro" = archivo individual dentro del `.zip`) ruta de la hoja a leer.
    # - `num_merges`: (`num` = número + `merges` = fusiones/combinaciones) total de bloques combinados.
    # - `merges_head`: (`merges` = combinaciones + `head` = cabeza/encabezado) muestra de celdas
    #                  combinadas en las primeras filas, donde suelen romper los títulos de columnas.
    # - `formulas_sin_cache`: (`cache` = resultado precalculado guardado) fórmulas sin `<v>` que
    #                         aparecerían vacías (`None`) al leer solo valores.
    #
    # 1. LO QUE LEE DENTRO DEL XML DE LA HOJA (etiqueta por etiqueta, sin cargar todo en RAM):
    #    - Celda con fórmula Y resultado guardado (OK -> NO suma alerta):
    #        <c r="B2"><f>SUM(A1:A5)</f><v>150</v></c>
    #    - Celda con fórmula SIN resultado guardado (¡ALERTA! -> formulas_sin_cache += 1):
    #        <c r="B3"><f>SUM(A1:A5)</f></c>
    #    - Celda combinada en el encabezado (fila <= MAX_FILAS_HEAD -> se cuenta y se guarda muestra (Vienen ser los titulos con celdas convinadas de las filas)):
    #        <mergeCell ref="A1:D1"/>
    #    - Celda combinada muy abajo en la tabla (fila > MAX_FILAS_HEAD -> solo se cuenta, se ignora su coordenada (puede haver mas convinadas al final)):
    #        <mergeCell ref="A500:D500"/>
    #
    # 2. RESULTADO QUE DEVUELVE (`MetadatosXmlHoja`):
    #    MetadatosXmlHoja(
    #        num_merge_cells=2,          # Total de combinaciones encontradas en toda la hoja
    #        merges_en_head=("A1:D1",),  # Muestra de combinaciones en la cabecera (tupla inmutable)
    #        formulas_sin_cache=1,       # Cantidad de fórmulas en riesgo de leerse como `None`
    #    )
    #
    # NOTA DE CONFIGURACIÓN:
    # `MAX_FILAS_HEAD` y `MAX_MERGES_MUESTRA` son constantes estándar definidas al inicio del script.
    # Las celdas combinadas por debajo de `MAX_FILAS_HEAD` (ej. notas al pie en fila 500) simplemente
    # se ignoran para `merges_head` (no se guarda su coordenada), aunque sí suman al total `num_merges`.
    # ==============================================================================

    # `num_merges` (number + merges = número de combinaciones): contador total de celdas combinadas.
    num_merges = 0
    # `merges_head` (merges(fusionar) + head = combinaciones(en excel) en cabecera): lista de muestras en las primeras filas.
    merges_head: list[str] = []
    # `formulas_sin_cache` (cache = memoria/valor guardado): contador de fórmulas sin resultado `<v>`.
    formulas_sin_cache = 0

    root: ET.Element | None = None
    # `with zf.open(...) as fh:` es un administrador de contexto: garantiza que el archivo se cierre al terminar.
    with zf.open(miembro_xml) as fh:
        # `ET.iterparse(..., events=("start", "end"))` lee el XML en streaming (etiqueta por etiqueta)
        # sin cargar todo el árbol en RAM. Al cerrar cada celda (`</c>`) o fila (`</row>`), llamamos a
        # `.clear()` para liberar la memoria de lo ya leído y mantener el consumo casi plano.
        for evento, elem in ET.iterparse(fh, events=("start", "end")):
            if evento == "start":
                if root is None:
                    root = elem
                continue

            tag = _local_name(elem.tag)
            if tag == "c":  # `<c>` = una celda del Excel.
                tiene_formula = False
                tiene_valor_cacheado = False
                tipo_celda = elem.attrib.get("t", "")
                for hijo in elem:
                    h_tag = _local_name(hijo.tag)
                    if h_tag == "f":    # `<f>` = fórmula escrita en la celda (ej. `=SUM(A1:A5)`).
                        tiene_formula = True
                    elif h_tag == "v":  # `<v>` = resultado ya calculado ("cacheado") que Excel guardó junto a la fórmula.
                        if hijo.text is not None and hijo.text.strip() != "":
                            tiene_valor_cacheado = True
                # Si hay fórmula sin `<v>`, `openpyxl(..., data_only=True)` leerá `None` (vacío): ¡alerta importante!
                if tiene_formula and not tiene_valor_cacheado and tipo_celda != "str":
                    formulas_sin_cache += 1
                elem.clear()
            elif tag == "mergeCell":  # `<mergeCell ref="A1:D1"/>` = bloque de celdas combinadas.
                num_merges += 1
                ref = elem.attrib.get("ref", "")
                m = _RE_FILA_MERGE.match(ref)
                if m and int(m.group(1)) <= MAX_FILAS_HEAD and len(merges_head) < MAX_MERGES_MUESTRA:
                    merges_head.append(ref)
                elem.clear()
            elif tag == "row":  # Al cerrar cada fila completa, vaciamos la raíz para que la RAM no crezca.
                elem.clear()
                if root is not None:
                    root.clear()

    return MetadatosXmlHoja(
        num_merge_cells=num_merges,
        merges_en_head=tuple(merges_head),
        formulas_sin_cache=formulas_sin_cache,
    )


def inspeccionar_zip_ooxml(
    ruta_xlsx: Path,
) -> tuple[float, float, bool, dict[str, MetadatosXmlHoja]]:
    """Pre-inspecciona un .xlsx vía zipfile + ET.iterparse antes de abrirlo con openpyxl.

    ¿Por qué existe?
    1. Cortafuegos de RAM: Un `.xlsx` de 15 MB comprimido puede expandirse a 500 MB de XML al
       abrirse y colgar Python. Aquí medimos su peso real descomprimido SIN extraer nada.
    2. Si el peso es seguro, orquesta el mapeo de hojas y el escaneo en streaming de cada una.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `inspeccionar_zip_ooxml(Path("censo_2026.xlsx"))`
    # ==============================================================================
    # GLOSARIO DE VARIABLES CLAVE:
    # - `ruta_xlsx`: ruta en disco del archivo Excel (`Path` = objeto de ruta de `pathlib`).
    # - `infos`: lista de metadatos (`ZipInfo`) de cada archivo dentro del `.zip` (sin descomprimir).
    # - `xml_bytes`: suma del tamaño real (descomprimido) en bytes de todos los `.xml` y `.rels`.
    # - `shared_bytes` / `tamano_shared_mb` (2.º valor devuelto): peso de `xl/sharedStrings.xml`.
    #   NO es una hoja de datos, sino el diccionario central donde Excel guarda cada texto único
    #   una sola vez (ej. 0="Guayas") para que las hojas solo referencien su número.
    # - `tamano_xml_mb` / `tamano_shared_mb`: los mismos pesos convertidos a Megabytes (`MiB`).
    # - `excede_tope` (`bool`): `True` si supera los límites de seguridad (aborta el escaneo);
    #                           `False` si es seguro continuar.
    # - `meta_por_hoja`: diccionario final `{ "NombreHoja": MetadatosXmlHoja(...) }`.
    #
    # CASO A — Archivo normal (ej. XML total = 4.2 MB, sharedStrings = 0.8 MB):
    #   Devuelve -> (4.2, 0.8, False, {"Guayas": MetadatosXmlHoja(...), "Pichincha": ...})
    #
    # CASO B — Archivo monstruoso / "bomba zip" (ej. XML total = 350.0 MB > UMBRAL_MB_XML_MAX):
    #   Activa cortafuegos y devuelve -> (350.0, 12.5, True, {})  # Sin escanear ninguna hoja
    # 
    # En TABLA:
    #(tamano_xml_mb, tamano_shared_mb, excede_tope, meta_por_hoja)
    #     4.2              0.8             False         {...}
    #    350.0            12.5             True           {}
    #
    # NOTA DE CONFIGURACIÓN:
    # `UMBRAL_MB_XML_MAX` y `UMBRAL_MB_SHARED_STRINGS_MAX` son constantes definidas al inicio del script.
    # ==============================================================================
    
    # Abrimos el `.xlsx` en modo lectura (`"r"` = read) como un archivo `.zip`.
    with zipfile.ZipFile(ruta_xlsx, "r") as zf:
        # `zf.infolist()` lee solo el índice del `.zip` (instantáneo, sin descomprimir archivos).
        infos = zf.infolist()
        xml_bytes = sum(
            info.file_size
            for info in infos
            if info.filename.lower().endswith((".xml", ".rels"))
        )
        shared_bytes = sum(
            info.file_size
            for info in infos
            if info.filename.lower() == "xl/sharedstrings.xml"
        )
        # Dividimos entre `1024 * 1024` para convertir bytes a Megabytes (MiB).
        tamano_xml_mb = round(xml_bytes / (1024 * 1024), 2)
        tamano_shared_mb = round(shared_bytes / (1024 * 1024), 2)

        # Cortafuegos de seguridad: si el archivo descomprimido es descomunal, devolvemos `excede_tope=True`
        # antes de descomprimir ni una sola pestaña.
        if tamano_xml_mb > UMBRAL_MB_XML_MAX or tamano_shared_mb > UMBRAL_MB_SHARED_STRINGS_MAX:
            return tamano_xml_mb, tamano_shared_mb, True, {}

        mapa_hojas = _mapear_hojas_xml(zf)
        meta_por_hoja: dict[str, MetadatosXmlHoja] = {}
        for nombre_hoja, miembro_xml in mapa_hojas.items():
            meta_por_hoja[nombre_hoja] = _escanear_xml_hoja(zf, miembro_xml)

    return tamano_xml_mb, tamano_shared_mb, False, meta_por_hoja


# ── Etapa 1c y Etapa 2: Streaming openpyxl + acumulación y consolidación factual ──


def _agregar_evidencia(
    destino: list[EvidenciaCelda],
    limite: int,
    fila: int,
    col_idx: int,
    valor_literal: str,
    categoria: str,
) -> None:
    """Crea una ficha (`EvidenciaCelda`) cada vez que se detecta un dato raro o error en una celda
    y la guarda en la lista `destino` (la lista acumuladora de hallazgos que se pasa desde afuera).

    - Respeta un tope máximo (`limite`: cantidad máxima de ejemplos permitidos en esa lista para no
      saturar el reporte con cientos de errores repetidos).
    - Recorta el texto de la celda (`valor_literal`) si es demasiado largo (`MAX_CHARS_CELDA`) y
      traduce el número de columna a letra de Excel (ej. 4 -> "D").
    - No analiza ni clasifica por sí sola: simplemente registra la etiqueta `categoria` que ya viene
      decidida desde afuera (ej. "error_excel").
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_agregar_evidencia(...)`
    # ==============================================================================
    # GLOSARIO DE VARIABLES CLAVE:
    # - `destino`: lista donde se acumulan los hallazgos (se modifica directamente "in-place").
    # - `limite`: tope máximo de ejemplos a guardar (ej. 5 u 8) para no inflar el reporte.
    # - `col_idx`: (`col` = column + `idx` = index) número de columna (1=A, 4=D, 27=AA).
    # - `valor_literal`: texto exacto leído en la celda (se recorta a `MAX_CHARS_CELDA`).
    # - `categoria`: etiqueta del tipo de hallazgo (ej. "error_excel", "fecha_texto").
    #
    # EJEMPLO DE USO:
    #   evidencias = []
    #   _agregar_evidencia(evidencias, limite=5, fila=12, col_idx=4,
    #                      valor_literal="#DIV/0!", categoria="error_excel")
    #
    # RESULTADO EN `evidencias` (la función devuelve `None`, pero muta la lista):
    #   [EvidenciaCelda(fila=12, columna="D", valor_literal="#DIV/0!", categoria="error_excel")]
    # ==============================================================================
    # Cortocircuito: si ya alcanzamos el tope (`limite`), salimos sin agregar nada más.
    if len(destino) >= limite:
        return
    destino.append(
        EvidenciaCelda(
            fila=fila,
            columna=get_column_letter(col_idx),   # Ej: columna 4 → `"D"`.
            valor_literal=valor_literal[:MAX_CHARS_CELDA],
            categoria=categoria,
        )
    )


def _observar_celda_temporal(
    acum: AcumuladorPistasHoja,
    fila_excel: int,
    col_idx: int,
    valor: object,
    es_header: bool,
    es_col_etiqueta: bool,
) -> None:
    """Inspecciona una sola celda del Excel y extrae pistas temporales (años, meses, trimestres)
    para acumularlas en `acum` (objeto `AcumuladorPistasHoja` que guarda el resumen de toda la hoja).

    ¿Por qué existe?
    En Excels institucionales (como los del INEC), el tiempo viene mezclado en muchos formatos:
    fechas reales (`2023-01-01`), enteros sueltos (`2023`), textos combinados (`"2023-T1"`, `"I-2024"`)
    o encabezados en dos niveles (arriba el año `2024` y debajo `"Ene"`, `"Feb"`). Esta función
    unifica todo eso en códigos estándar (`M01..M12`, `Q1..Q4`) evitando falsos positivos (como
    confundir `2015` habitantes con el año 2015, o `"Anexo II"` con el 2.º trimestre).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_observar_celda_temporal(...)`
    # ==============================================================================
    # GLOSARIO DE VARIABLES Y PARÁMETROS (origen, porqué y traducción):
    # - `acum`: (abrev. de acumulador; tipo `AcumuladorPistasHoja`, viene de la función que recorre la hoja)
    #   Objeto mutable donde se van guardando todos los años, periodos y evidencias de la hoja.
    # - `fila_excel`: (entero, viene del bucle de filas) número real de fila en Excel (1, 2, 3...).
    # - `col_idx`: (`col` = column/columna + `idx` = index/índice) número de columna (1=A, 4=D...).
    # - `valor`: (`object` = cualquier tipo de Python) dato crudo de la celda (fecha, número, texto o None).
    # - `es_header`: (`header` = encabezado/cabecera; `bool` pasado desde afuera) True si la celda está
    #   en las primeras filas de títulos. Permite aceptar enteros como años y asociar años a sub-columnas.
    # - `es_col_etiqueta`: (`bool` pasado desde afuera) True si la celda está en las columnas izquierdas
    #   de etiquetas (ej. A..F), evitando confundir datos numéricos del cuerpo con años.
    # - `acum.anios`: conjunto (`set`) de años únicos detectados en la hoja (ej. `{2023, 2024}`).
    # - `acum.senales_periodicidad`: conjunto (`set`) de tipos de frecuencia vistos (`"FECHA_MES"`, `"TRIMESTRE"`, etc.).
    # - `acum.periodos_por_anio`: diccionario `{año: set_de_periodos}` (ej. `{2024: {"M01", "Q1"}}`).
    # - `acum._anios_por_col_header`: diccionario interno `{col_idx: año}` que recuerda qué año apareció
    #   en el encabezado de una columna para pegárselo a meses/trimestres que aparezcan en la fila de abajo.
    # - `acum.romano_ambiguo`: bandera (`bool`) que se activa si aparece un número romano (`I`, `II`)
    #   dentro de una frase larga (>15 caracteres, ej. `"Anexo II metodológico"`), avisando posible duda.
    # - `texto_limpio` / `texto_norm`: texto sin espacios invisibles (`\xa0`) y luego normalizado
    #   (minúsculas/sin tildes) vía `normalizar_texto()` para que las regex coincidan siempre.
    # - `match` / `mes_match` / `trim_match` / `rom_corto`: (`match` = coincidencia) objetos devueltos
    #   por expresiones regulares (`_RE_*`, constantes definidas arriba del script).
    # - `mes_clave` / `mes_cod`: código estándar de mes (`"M01"` a `"M12"`).
    # - `q_num`: (`Q` = Quarter/trimestre + `num` = número) número de trimestre (`1` a `4` -> `"Q1"`..`"Q4"`).
    # - Constantes globales (definidas al inicio del script): `ANIO_MIN_DETECCION`, `ANIO_MAX_DETECCION`,
    #   `MAX_EVIDENCIA_TEMPORAL`, `_MESES_MAP`, `_ROMANO_A_TRIM` y las regex `_RE_*`.
    #
    # EJEMPLO DE EJECUCIÓN (4 celdas de una misma hoja):
    #   1. Celda B2 (fecha real `date(2023, 1, 15)`) -> añade `2023` a `anios`, `"M01"` a `periodos_por_anio`
    #      y pega la etiqueta `"FECHA_MES"` en `senales_periodicidad`.
    #   2. Celda C1 (header, entero `2024`)          -> añade `2024` a `anios` y guarda `_anios_por_col_header[3] = 2024`
    #      (sin agregar señal: si al final no hay meses ni trimestres, se deduce que es anual).
    #   3. Celda C2 (header, texto `"T1"`)           -> mira arriba en la misma columna (C1 = 2024), guarda
    #      `{2024: {"Q1"}}` y pega la etiqueta `"TRIMESTRE"` en `senales_periodicidad`.
    #   4. Celda D50 (cuerpo, entero `2015`)         -> IGNORADA (`es_header=False` y `es_col_etiqueta=False`).
    #
    # NOTA SOBRE `senales_periodicidad` ("señales", escrito sin `ñ` por estándar de código):
    #   NO guarda números ni fechas; es solo una caja (`set` sin repetidos) de etiquetas fijas
    #   (`"FECHA_MES"`, `"MES_TEXTO_O_NUM"`, `"TRIMESTRE"`, `"TRIMESTRE_ROMANO"`) que agrupan
    #   qué tipo de frecuencia apareció en la hoja para clasificarla rápido al final.
    # ==============================================================================
    # ==============================================================================



    # valor puede ser cualquier dato en celda excel, isinstance: este valor es boleano?
    # descartar de golpe todo lo que nunca va a ser una fecha ni un año
    if isinstance(valor, bool) or valor is None:
        return

    # Caso 1: La celda es una fecha real de Excel (`datetime` o `date`).
    if isinstance(valor, (datetime, date)):
        anio = valor.year
        if ANIO_MIN_DETECCION <= anio <= ANIO_MAX_DETECCION:
            if anio not in acum.anios:
                acum.anios.add(anio)
                _agregar_evidencia(
                    acum.evidencia_anios,
                    MAX_EVIDENCIA_TEMPORAL,
                    fila_excel,
                    col_idx,
                    valor.strftime("%Y-%m-%d"),
                    "fecha",
                )
            # `{valor.month:02d}` formatea el mes con 2 dígitos (`1` → `"M01"`, `12` → `"M12"`).
            mes_clave = f"M{valor.month:02d}"
            acum.senales_periodicidad.add("FECHA_MES")
            acum.periodos_por_anio.setdefault(anio, set()).add(mes_clave)
            _agregar_evidencia(
                acum.evidencia_periodicidad,
                MAX_EVIDENCIA_TEMPORAL,
                fila_excel,
                col_idx,
                valor.strftime("%Y-%m-%d"),
                "fecha",
            )
            if es_header:
                acum._anios_por_col_header[col_idx] = anio
        return

    # Caso 2: La celda es un número (`int` o `float`) — ej. un encabezado con `2010`, `2011`...
    if isinstance(valor, (int, float)):
        # Si es decimal con parte fraccionaria (ej. `2023.45`), es un dato numérico, NO un año.
        if isinstance(valor, float) and not valor.is_integer():
            return
        entero = int(valor)
        # Solo aceptamos enteros como año si están en encabezados o columnas etiqueta (A..F),
        # para no confundir conteos o población (ej. `2015` habitantes) en el cuerpo de la tabla.
        if (es_header or es_col_etiqueta) and ANIO_MIN_DETECCION <= entero <= ANIO_MAX_DETECCION:
            if entero not in acum.anios:
                acum.anios.add(entero)
                _agregar_evidencia(
                    acum.evidencia_anios,
                    MAX_EVIDENCIA_TEMPORAL,
                    fila_excel,
                    col_idx,
                    str(entero),
                    "entero_etiqueta",
                )
            if es_header:
                acum._anios_por_col_header[col_idx] = entero
        return

    # Si no es fecha, número ni texto (`str`), salimos sin hacer nada.
    if not isinstance(valor, str):
        return

    # Caso 3: La celda es texto (`str`) — ej. `"Ene 2006"`, `"2023-T1"`, `"I-2024"`.
    texto_limpio = valor.replace("\xa0", " ").strip()
    if not texto_limpio or len(texto_limpio) > 80:
        return
    texto_norm = str(normalizar_texto(texto_limpio))

    # 1. Patrones combinados año + mes numérico (2023-01 / 01-2023)
    # `.finditer(...)` recorre todas las coincidencias de la regex en el texto sin parar en la primera.
    for match in _RE_ANIO_MES_NUM.finditer(texto_norm):
        anio, mes = int(match.group(1)), int(match.group(2))
        acum.anios.add(anio)
        acum.senales_periodicidad.add("MES_TEXTO_O_NUM")
        acum.periodos_por_anio.setdefault(anio, set()).add(f"M{mes:02d}")
        _agregar_evidencia(acum.evidencia_anios, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "anio_mes")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "anio_mes")

    for match in _RE_MES_ANIO_NUM.finditer(texto_norm):
        mes, anio = int(match.group(1)), int(match.group(2))
        acum.anios.add(anio)
        acum.senales_periodicidad.add("MES_TEXTO_O_NUM")
        acum.periodos_por_anio.setdefault(anio, set()).add(f"M{mes:02d}")
        _agregar_evidencia(acum.evidencia_anios, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "mes_anio")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "mes_anio")

    # 2. Patrones combinados año + trimestre (2023T1, T1-2023, I-2024, 2024-II)
    for match in _RE_ANIO_TRIM.finditer(texto_norm):
        anio, trim = int(match.group(1)), match.group(2)
        acum.anios.add(anio)
        acum.senales_periodicidad.add("TRIMESTRE")
        acum.periodos_por_anio.setdefault(anio, set()).add(f"Q{trim}")
        _agregar_evidencia(acum.evidencia_anios, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "anio_trim")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "anio_trim")

    for match in _RE_TRIM_ANIO.finditer(texto_norm):
        trim, anio = match.group(1), int(match.group(2))
        acum.anios.add(anio)
        acum.senales_periodicidad.add("TRIMESTRE")
        acum.periodos_por_anio.setdefault(anio, set()).add(f"Q{trim}")
        _agregar_evidencia(acum.evidencia_anios, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "trim_anio")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "trim_anio")

    for match in _RE_ROMANO_ANIO.finditer(texto_norm):
        rom, anio = match.group(1), int(match.group(2))
        acum.anios.add(anio)
        acum.senales_periodicidad.add("TRIMESTRE_ROMANO")
        acum.periodos_por_anio.setdefault(anio, set()).add(_ROMANO_A_TRIM[rom])
        _agregar_evidencia(acum.evidencia_anios, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "romano_anio")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "romano_anio")

    for match in _RE_ANIO_ROMANO.finditer(texto_norm):
        anio, rom = int(match.group(1)), match.group(2)
        acum.anios.add(anio)
        acum.senales_periodicidad.add("TRIMESTRE_ROMANO")
        acum.periodos_por_anio.setdefault(anio, set()).add(_ROMANO_A_TRIM[rom])
        _agregar_evidencia(acum.evidencia_anios, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "anio_romano")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "anio_romano")

    # 3. Nombres de mes (español / inglés)
    # Nota: `_RE_ANIO_EXPLICITO` exige 4 dígitos (`2000–2035`), así que textos como `"ene.-09"`
    # detectan el mes (`ENE`) pero NO el año de 2 dígitos (`09`), lo que explica las alertas
    # conservadoras en la hoja de empleo `1_1_8`.
    mes_match = _RE_MES_TOKEN.search(texto_norm)
    anios_en_celda = [int(m.group(1)) for m in _RE_ANIO_EXPLICITO.finditer(texto_norm)]
    if mes_match:
        mes_cod = _MESES_MAP[mes_match.group(1)]
        acum.senales_periodicidad.add("MES_TEXTO_O_NUM")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "mes")
        if anios_en_celda:
            for a in anios_en_celda:
                acum.periodos_por_anio.setdefault(a, set()).add(mes_cod)
        elif es_header and col_idx in acum._anios_por_col_header:
            # Si el año venía en una fila de arriba de la misma columna (celda combinada), lo asociamos aquí.
            acum.periodos_por_anio.setdefault(acum._anios_por_col_header[col_idx], set()).add(mes_cod)

    # 4. Trimestres sueltos y romanos cortos/ambiguos
    trim_match = _RE_TRIM_SOLO.search(texto_norm)
    if trim_match:
        q_num = trim_match.group(1) or trim_match.group(2)
        acum.senales_periodicidad.add("TRIMESTRE")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "trimestre")
        if es_header and col_idx in acum._anios_por_col_header:
            acum.periodos_por_anio.setdefault(acum._anios_por_col_header[col_idx], set()).add(f"Q{q_num}")
    else:
        rom_corto = _RE_ROMANO_CORTO.match(texto_norm)
        if rom_corto and len(texto_limpio) <= 15:
            acum.senales_periodicidad.add("TRIMESTRE_ROMANO")
            _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "romano")
            if es_header and col_idx in acum._anios_por_col_header:
                acum.periodos_por_anio.setdefault(acum._anios_por_col_header[col_idx], set()).add(
                    _ROMANO_A_TRIM[rom_corto.group(1)]
                )
        elif len(texto_limpio) > 15 and _RE_ROMANO_EN_TEXTO.search(texto_norm):
            # Si hay un `"I"` o `"II"` dentro de una frase larga (ej. `"Anexo II metodológico"`), marcamos ambigüedad.
            acum.romano_ambiguo = True

    # 5. Años explícitos en cadenas dentro de encabezados o columnas etiqueta
    if (es_header or es_col_etiqueta) and anios_en_celda:
        for anio in anios_en_celda:
            if anio not in acum.anios:
                acum.anios.add(anio)
                _agregar_evidencia(
                    acum.evidencia_anios,
                    MAX_EVIDENCIA_TEMPORAL,
                    fila_excel,
                    col_idx,
                    texto_limpio,
                    "texto_anio",
                )
            if es_header and len(anios_en_celda) == 1:
                acum._anios_por_col_header[col_idx] = anio


def _observar_fila_en_acumulador(
    acum: AcumuladorPistasHoja,
    fila_excel: int,
    num_fila_no_vacia: int,
    fila_valores: tuple[object, ...],
    catalogo: CatalogoTerritorialINEC,
    dpa_cantones_dict: dict[str, str],
    dpa_sin_cero_a_cod: dict[str, str],
) -> None:
    """Revisa UNA fila completa del Excel (celda por celda) y va llenando `acum` con dos cosas:
    1. Pistas de TIEMPO (años, meses o trimestres), llamando a `_observar_celda_temporal` y
       juntando pares que vengan en celdas vecinas de la misma fila (ej. Col A = `2024`, Col B = `"Ene"`).
    2. Pistas de LUGAR / GEOGRAFÍA de Ecuador (provincias, cantones, menciones a "Nacional" y
       códigos oficiales DPA de 4 dígitos, incluso si Excel les borró el cero inicial).

    ¿Por qué tiene tantos filtros?
    - Ignora filas de pie de página (`FUENTE:`, `NOTA:`) para que `"Fuente: INEC Quito"` no haga
      creer al script que una tabla nacional es solo de Quito.
    - Después de la fila 20 (encabezados), solo revisa las primeras columnas (A..F), columnas con
      título de código geográfico y fechas reales, para no perder tiempo leyendo miles de números.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_observar_fila_en_acumulador(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `acum`: (acumulador; objeto `AcumuladorPistasHoja` pasado desde afuera) la "caja" donde se
    #   guardan todos los hallazgos de la hoja entera.
    # - `fila_excel`: (entero, del bucle externo) número real de fila en Excel (ej. fila 25).
    # - `num_fila_no_vacia`: (entero, del bucle externo) contador solo de filas que SÍ tenían datos
    #   (si las filas 1..4 estaban en blanco, la fila 5 de Excel es `num_fila_no_vacia = 1`).
    # - `fila_valores`: (`tuple` de celdas, viene de `openpyxl`) todos los valores de esa fila.
    # - `catalogo`: (`CatalogoTerritorialINEC`, cargado antes) diccionario maestro con listas oficiales
    #   de provincias, cantones y ex zonas no delimitadas de Ecuador.
    # - `dpa_cantones_dict`: (`dpa` = División Político-Administrativa de Ecuador + `dict` = diccionario)
    #   mapa de códigos oficiales de 4 dígitos a nombre de cantón (ej. `{"0101": "CUENCA", "1701": "QUITO"}`).
    # - `dpa_sin_cero_a_cod`: mapa de rescate cuando Excel borra el cero inicial al guardar como número
    #   (ej. `{"101": "0101"}` para rescatar Cuenca).
    # - `es_header`: (`header` = encabezado; `bool`) `True` si estamos en las primeras 20 filas con datos.
    # - `es_fila_pie`: (`bool`) `True` si el primer texto de la fila empieza con `FUENTE:`, `NOTA:`, etc.
    # - `anio_en_fila` / `periodo_en_fila`: variables temporales que recuerdan si en esta misma fila
    #   apareció un año en una celda y un mes/trimestre en otra (para juntarlos al final de la fila).
    # - `col_idx`: (`col` = column + `idx` = index) número de columna empezando en 1 (1=A, 2=B, ...).
    # - `es_col_etiqueta`: (`bool`) `True` si la columna está en la zona izquierda de etiquetas (A..F).
    # - `es_col_dpa`: (`bool`) `True` si es columna A..F O si en el encabezado esa columna tuvo una
    #   palabra clave de código geográfico (ej. `"COD_CANTON"`, guardado en `acum.cols_dpa_header`).
    # - `ex_znd`: (`ex` + `ZND` = Zonas No Delimitadas, ej. Las Golondrinas, Manga del Cura). Códigos
    #   especiales históricos del INEC que ya no son zonas no delimitadas pero siguen en tablas viejas.
    # - `coincidencia_cat`: (`cat` = categoría) etiqueta temporal para saber qué encontró en esa celda
    #   (`"provincia"`, `"canton"`, `"homonimo_prov_canton"`, `"dpa_canton"`, `"dpa_sin_cero"`, `"ex_znd"`).
    # - `s_num`: (`s` = string/texto + `num` = número) el número de la celda convertido a texto (`101` -> `"101"`)
    #   para poder medir cuántos dígitos tiene con `len(s_num)`.
    # - Constantes globales (definidas arriba del script): `MAX_FILAS_HEADER_SCAN`, `MAX_COL_ETIQUETA_SCAN`,
    #   `PREFIJOS_PIE_PAGINA`, `PALABRAS_ENCABEZADO_DPA`, `ETIQUETAS_NACIONAL`, `MAX_EVIDENCIA_GEO`.
    #
    # EJEMPLO DE EJECUCIÓN (una fila de datos: Fila 25 de Excel):
    #   1. LO QUE ENTRA:
    #      - `fila_valores` (tupla de la fila) = (2024, "Ene", 101, "LOJA", 54321.5)
    #      - `acum` (entra vacío: sets vacíos `set()`, dicts vacíos `{}`, listas vacías `[]`, flags en `False`).
    #
    #   2. QUÉ HACE CELDA POR CELDA:
    #      - Col 1 (`2024`)    -> guarda `anio_en_fila = 2024` (y lo registra en `_observar_celda_temporal`).
    #      - Col 2 (`"Ene"`)   -> guarda `periodo_en_fila = "M01"`.
    #      - Col 3 (`101`)     -> entero de 3 dígitos en `dpa_sin_cero_a_cod` -> rescata `"0101"` (Cuenca)
    #                             y marca `acum.dpa_sin_cero_inicial = True`.
    #      - Col 4 (`"LOJA"`)  -> coincide como provincia Y como cantón -> etiqueta `"homonimo_prov_canton"`.
    #      - Col 5 (`54321.5`) -> decimal sin interés geográfico ni temporal -> se ignora.
    #      Al terminar la fila: junta `anio_en_fila` (2024) + `periodo_en_fila` ("M01") -> `{2024: {"M01"}}`.
    #
    #   3. LO QUE "DEVUELVE" (retorna `None`, pero modifica `acum` por dentro así):
    #      acum.anios                 = {2024}
    #      acum.periodos_por_anio     = {2024: {"M01"}}
    #      acum.senales_periodicidad  = {"MES_TEXTO_O_NUM"}
    #      acum.dpa_canton_match      = {"0101"}
    #      acum.dpa_sin_cero_inicial  = True
    #      acum.provincias_match      = {"LOJA"}
    #      acum.cantones_nombre_match = {"LOJA"}
    #      acum.evidencia_geo         = [
    #          EvidenciaCelda(fila=25, columna="C", valor_literal="101",  categoria="dpa_sin_cero"),
    #          EvidenciaCelda(fila=25, columna="D", valor_literal="LOJA", categoria="homonimo_prov_canton"),
    #      ]
    # ==============================================================================
    # ==============================================================================


    # Las primeras 20 filas no vacías se consideran zona de encabezados: ahí revisamos TODAS las columnas.
    es_header = num_fila_no_vacia <= MAX_FILAS_HEADER_SCAN

    # Detectar si la fila es un pie de página (FUENTE:, NOTA:, ELABORACION:, OBSERVACION:)
    # Así evitamos falsos positivos si una nota al pie dice "Fuente: INEC Quito" en una tabla nacional.
    es_fila_pie = False
    for val in fila_valores[:MAX_COL_ETIQUETA_SCAN]:
        if isinstance(val, str) and val.replace("\xa0", " ").strip():
            norm_inicio = str(normalizar_texto(val.replace("\xa0", " ").strip()))
            if norm_inicio.startswith(PREFIJOS_PIE_PAGINA):
                es_fila_pie = True
            break

    # Detectar pares (año, periodo) en columnas A..F cuando año y mes/trim están en celdas adyacentes
    anio_en_fila: int | None = None
    periodo_en_fila: str | None = None

    # `enumerate(..., start=1)` numera las columnas empezando en `1` (Excel) en lugar de `0` (Python).
    for col_idx, valor in enumerate(fila_valores, start=1):
        if not _celda_no_vacia(valor):
            continue

        es_col_etiqueta = col_idx <= MAX_COL_ETIQUETA_SCAN
        es_col_dpa = es_col_etiqueta or col_idx in acum.cols_dpa_header
        es_fecha = isinstance(valor, (datetime, date))

        # Para ir rápido en tablas gigantes, en el cuerpo (después de fila 20) solo inspeccionamos
        # columnas etiqueta (`A..F`), columnas con encabezado DPA o celdas que sean fechas reales.
        if not (es_header or es_col_dpa or es_fecha):
            continue

        # Registrar encabezados que sugieren códigos DPA (ej. si la columna H dice `"COD_CANTON"`, también la vigilamos).
        if es_header and isinstance(valor, str):
            norm_hdr = str(normalizar_texto(valor.replace("\xa0", " ").strip()))
            if any(p in norm_hdr for p in PALABRAS_ENCABEZADO_DPA):
                acum.cols_dpa_header.add(col_idx)
                es_col_dpa = True

        _observar_celda_temporal(acum, fila_excel, col_idx, valor, es_header, es_col_etiqueta)

        # Extraer par (año, periodo) de columnas A..F para detectar cadencia en tablas largas
        if es_col_etiqueta and not isinstance(valor, bool):
            if isinstance(valor, (int, float)) and (not isinstance(valor, float) or valor.is_integer()):
                ent = int(valor)
                if ANIO_MIN_DETECCION <= ent <= ANIO_MAX_DETECCION:
                    anio_en_fila = ent
            elif isinstance(valor, str):
                t_norm = str(normalizar_texto(valor.replace("\xa0", " ").strip()))
                if len(t_norm) <= 20:
                    m_mes = _RE_MES_TOKEN.search(t_norm)
                    if m_mes:
                        periodo_en_fila = _MESES_MAP[m_mes.group(1)]
                    else:
                        m_tr = _RE_TRIM_SOLO.search(t_norm)
                        if m_tr:
                            periodo_en_fila = f"Q{m_tr.group(1) or m_tr.group(2)}"
                        else:
                            m_rom = _RE_ROMANO_CORTO.match(t_norm)
                            if m_rom:
                                periodo_en_fila = _ROMANO_A_TRIM[m_rom.group(1)]

        # Coincidencias territoriales (excluyendo filas pie de página y textos > 60 chars)
        if es_fila_pie or not catalogo.disponible:
            continue

        if isinstance(valor, str):
            texto_crudo = valor.replace("\xa0", " ").strip()
            if len(texto_crudo) > 60:
                continue
            norm = str(normalizar_texto(texto_crudo))
            if norm in ETIQUETAS_NACIONAL:
                acum.mencion_nacional = True

            coincidencia_cat: str | None = None
            if norm in catalogo.provincias:
                acum.provincias_match.add(norm)
                coincidencia_cat = "provincia"
            if norm in catalogo.cantones_nombres_unicos:
                acum.cantones_nombre_match.add(norm)
                # Si coincidió como provincia Y también como cantón (ej. `"LOJA"`), lo etiquetamos como homónimo.
                coincidencia_cat = "homonimo_prov_canton" if coincidencia_cat else "canton"
            if es_col_dpa and _RE_SOLO_DIGITOS.match(norm):
                if len(norm) == 4 and norm in dpa_cantones_dict:
                    acum.dpa_canton_match.add(norm)
                    coincidencia_cat = "dpa_canton"
                elif len(norm) == 4 and norm in catalogo.ex_znd:
                    acum.ex_znd_match.add(norm)
                    coincidencia_cat = "ex_znd"
                elif len(norm) == 3 and norm in dpa_sin_cero_a_cod:
                    # Ej: `"101"` corresponde al código `"0101"` (Cuenca) al que Excel le borró el cero inicial.
                    acum.dpa_canton_match.add(dpa_sin_cero_a_cod[norm])
                    acum.dpa_sin_cero_inicial = True
                    coincidencia_cat = "dpa_sin_cero"

            if coincidencia_cat and texto_crudo not in acum._evidencia_geo_valores:
                acum._evidencia_geo_valores.add(texto_crudo)
                _agregar_evidencia(
                    acum.evidencia_geo,
                    MAX_EVIDENCIA_GEO,
                    fila_excel,
                    col_idx,
                    texto_crudo,
                    coincidencia_cat,
                )
        elif es_col_dpa and isinstance(valor, (int, float)) and not isinstance(valor, bool):
            # Misma revisión de códigos DPA cuando Excel los guardó como números enteros en vez de texto.
            if isinstance(valor, float) and not valor.is_integer():
                continue
            s_num = str(int(valor))
            if len(s_num) == 4 and s_num in dpa_cantones_dict:
                acum.dpa_canton_match.add(s_num)
                if s_num not in acum._evidencia_geo_valores:
                    acum._evidencia_geo_valores.add(s_num)
                    _agregar_evidencia(acum.evidencia_geo, MAX_EVIDENCIA_GEO, fila_excel, col_idx, s_num, "dpa_canton")
            elif len(s_num) == 4 and s_num in catalogo.ex_znd:
                acum.ex_znd_match.add(s_num)
                if s_num not in acum._evidencia_geo_valores:
                    acum._evidencia_geo_valores.add(s_num)
                    _agregar_evidencia(acum.evidencia_geo, MAX_EVIDENCIA_GEO, fila_excel, col_idx, s_num, "ex_znd")
            elif len(s_num) == 3 and s_num in dpa_sin_cero_a_cod:
                acum.dpa_canton_match.add(dpa_sin_cero_a_cod[s_num])
                acum.dpa_sin_cero_inicial = True
                if s_num not in acum._evidencia_geo_valores:
                    acum._evidencia_geo_valores.add(s_num)
                    _agregar_evidencia(acum.evidencia_geo, MAX_EVIDENCIA_GEO, fila_excel, col_idx, s_num, "dpa_sin_cero")

    if anio_en_fila is not None and periodo_en_fila is not None:
        acum.periodos_por_anio.setdefault(anio_en_fila, set()).add(periodo_en_fila)


def consolidar_pistas_hoja(
    sheet_id: str,
    nombre: str,
    sheet_state: str,
    dim_declarada: str,
    filas_no_vacias: int,
    ultima_fila_no_vacia: int,
    max_col_real: int,
    filas_escaneadas: int,
    meta_xml: MetadatosXmlHoja | None,
    head_rows: tuple[FilaPreview, ...],
    tail_rows: tuple[FilaPreview, ...],
    acumulador: AcumuladorPistasHoja,
    truncado_filas: bool,
    truncado_vacias: bool,
    catalogo: CatalogoTerritorialINEC,
) -> SheetAudit:
    """Toma todo lo recolectado durante el escaneo de UNA hoja de Excel (el carrito `acumulador`,
    los datos de tamaño, el escaneo XML y las filas de muestra) y construye el reporte final
    cerrado (`SheetAudit`) con conteos limpios y banderas de alerta (`banderas`).

    Es una "función pura": NO abre archivos ni modifica nada afuera; solo procesa lo que le pasas
    y devuelve un `SheetAudit` nuevo y congelado (tuplas inmutables).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `consolidar_pistas_hoja(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `sheet_id` / `nombre` / `sheet_state`: (`sheet` = hoja, `state` = estado) ID interno, nombre
    #   de la pestaña (ej. `"Empleo"`) y si está `"visible"`, `"hidden"` (oculta) o `"veryHidden"`.
    # - `dim_declarada`: (`dim` = dimensión) rango que Excel dice tener (ej. `"A1:M500"`).
    # - `filas_no_vacias`, `ultima_fila_no_vacia`, `max_col_real`, `filas_escaneadas`: conteos reales
    #   de cuántas filas con datos hubo, hasta qué fila/columna llegaron y cuántas se leyeron.
    # - `meta_xml`: (`MetadatosXmlHoja | None`) resultado previo de `_escanear_xml_hoja` (celdas combinadas
    #   y fórmulas sin caché). Puede ser `None` si el archivo excedió el tope de MB.
    # - `head_rows` / `tail_rows`: (`head` = cabeza, `tail` = cola, `rows` = filas) tuplas con las
    #   primeras y últimas filas de muestra para vista previa.
    # - `acumulador`: el carrito `AcumuladorPistasHoja` ya lleno por `_observar_fila_en_acumulador`.
    # - `truncado_filas` / `truncado_vacias`: (`bool`) `True` si el escaneo se detuvo antes de terminar
    #   por llegar al límite máximo de filas o por encontrar demasiadas filas vacías seguidas.
    # - `catalogo`: (`CatalogoTerritorialINEC`) listas oficiales de Ecuador (provincias, cantones,
    #   homónimos como `"LOJA"` y cantones que comparten nombre en varias provincias).
    # - `tipo_hoja`: `"HOJA_VACIA"` si `filas_no_vacias == 0`, si no `"HOJA_CON_DATOS"`.
    # - `anios_ord`: (`ord` = ordenados) tupla de años encontrados de menor a mayor, ej. `(2020, 2021)`.
    # - `faltantes_2010_2023`: años de `VENTANA_PLAN` (2010..2023) que NO aparecieron en la hoja.
    # - `cadencia_ord`: pares `(año, cuántos_periodos_distintos_tuvo)`, ej. `(2021, 12)` = 12 meses.
    # - `cadencias_plenas`: conjunto de cantidades de periodos por año, IGNORANDO el primer y último año
    #   si son parciales (<= 5 periodos mientras otros años tienen >= 10), para no disparar falsa alarma.
    # - `banderas`: lista de alertas en inglés (`"HIDDEN_SHEET"`, `"MIXED_CADENCE"`, `"DPA_LEADING_ZERO_LOST"`, etc.).
    # - Constantes globales (definidas arriba del script): `VENTANA_PLAN` (rango 2010..2023), `ANIO_MAXIMO` (2024).
    #
    # EJEMPLO DE EJECUCIÓN (Hoja `"Cuadro_1"`):
    #   1. LO QUE ENTRA:
    #      - `sheet_state = "hidden"`, `filas_no_vacias = 120`, `truncado_filas = False`, `truncado_vacias = False`
    #      - `meta_xml` tiene `merges_en_head = ("A1:D1",)` y `formulas_sin_cache = 0`
    #      - `acumulador.anios = {2021, 2022, 2023}` (falta 2010..2020 y falta 2024)
    #      - `acumulador.periodos_por_anio = {2021: {"M09","M10","M11","M12"}, 2022: {12 meses}, 2023: {4 trimestres}}`
    #      - `acumulador.provincias_match = {"LOJA"}` (homónimo de cantón) y `dpa_sin_cero_inicial = True`
    #
    #   2. QUÉ CALCULA PASO A PASO:
    #      - `tipo_hoja`           -> `"HOJA_CON_DATOS"` (porque `120 > 0`)
    #      - `anios_ord`           -> `(2021, 2022, 2023)`
    #      - `faltantes_2010_2023` -> `(2010, 2011, ..., 2020)`  -> dispara `"YEARS_MISSING_2010_2023"`
    #      - `tiene_2024`          -> `False`                    -> dispara `"YEAR_2024_MISSING"`
    #      - `cadencia_ord`        -> `((2021, 4), (2022, 12), (2023, 4))`
    #        * 2021 (4 periodos) es año frontera (el primero) y <= 5 con max >= 10 -> se excluye.
    #        * 2023 (4 periodos) también es año frontera (el último) y <= 5 -> se excluye.
    #        * `cadencias_plenas` queda solo `{12}` (1 solo valor) -> NO dispara `"MIXED_CADENCE"`.
    #      - Otras banderas activadas: `"HIDDEN_SHEET"`, `"MERGED_CELLS_IN_HEAD"`,
    #        `"HOMONYM_PROV_CANTON"` (por `"LOJA"`), `"DPA_LEADING_ZERO_LOST"`.
    #
    #   3. LO QUE DEVUELVE (`SheetAudit`):
    #      Un objeto `SheetAudit` con todos los conteos cerrados (`coincidencias_prov=1`, etc.),
    #      los años/cadencias en tuplas inmutables y:
    #      `banderas = ("HIDDEN_SHEET", "MERGED_CELLS_IN_HEAD", "YEARS_MISSING_2010_2023",
    #                   "YEAR_2024_MISSING", "HOMONYM_PROV_CANTON", "DPA_LEADING_ZERO_LOST")`
    # ==============================================================================



    tipo_hoja: SheetKind = "HOJA_VACIA" if filas_no_vacias == 0 else "HOJA_CON_DATOS"
    anios_ord = tuple(sorted(acumulador.anios))
    faltantes_2010_2023 = tuple(a for a in VENTANA_PLAN if a not in acumulador.anios) if anios_ord else ()
    tiene_2024 = ANIO_MAXIMO in acumulador.anios

    # `cadencia_ord`: pares `(año, cantidad_de_periodos_distintos)`, ej. `((2020, 12), (2021, 12))`.
    cadencia_ord = tuple(
        (anio, len(periodos))
        for anio, periodos in sorted(acumulador.periodos_por_anio.items())
        if len(periodos) > 0
    )

    banderas: list[AlertFlag] = []
    if sheet_state != "visible":
        banderas.append("HIDDEN_SHEET")
    if meta_xml is not None:
        if meta_xml.merges_en_head:
            banderas.append("MERGED_CELLS_IN_HEAD")
        if meta_xml.formulas_sin_cache > 0:
            banderas.append("FORMULA_NO_CACHE")
    if truncado_filas:
        banderas.append("SCAN_TRUNCATED_ROW_CAP")
    if truncado_vacias:
        banderas.append("SCAN_TRUNCATED_EMPTY_STREAK")
    if acumulador.romano_ambiguo:
        banderas.append("ROMAN_AMBIGUOUS")

    # Detección de cambio de cadencia entre años (excluyendo posibles años frontera parciales <= 5)
    # Ejemplo: si la serie arranca en sep-2006 (4 meses) y sigue con 12 meses/año, NO dispara falsa alarma.
    if len(cadencia_ord) >= 2:
        anio_min_c, anio_max_c = cadencia_ord[0][0], cadencia_ord[-1][0]
        max_cad = max(c for _, c in cadencia_ord)
        cadencias_plenas = {
            c
            for a, c in cadencia_ord
            if not ((a == anio_min_c or a == anio_max_c) and c <= 5 and max_cad >= 10)
        }
        if len(cadencias_plenas) >= 2:
            banderas.append("MIXED_CADENCE")

    if anios_ord:
        if faltantes_2010_2023:
            banderas.append("YEARS_MISSING_2010_2023")
        if not tiene_2024:
            banderas.append("YEAR_2024_MISSING")

    if catalogo.disponible:
        if (acumulador.provincias_match & catalogo.homonimos_prov_canton) or (
            acumulador.cantones_nombre_match & catalogo.homonimos_prov_canton
        ):
            banderas.append("HOMONYM_PROV_CANTON")
        if acumulador.cantones_nombre_match & catalogo.cantones_multiprovincia:
            banderas.append("MULTI_PROVINCE_CANTON")
        if (
            3 <= len(acumulador.cantones_nombre_match) <= 10
            and len(acumulador.provincias_match) < 10
            and len(acumulador.dpa_canton_match) <= 10
        ):
            banderas.append("SUBSET_CANTONAL_3_10")
        if acumulador.dpa_sin_cero_inicial:
            banderas.append("DPA_LEADING_ZERO_LOST")

    return SheetAudit(
        sheet_id=sheet_id,
        nombre=nombre,
        sheet_state=sheet_state,
        tipo_hoja=tipo_hoja,
        dim_declarada=dim_declarada,
        filas_no_vacias=filas_no_vacias,
        ultima_fila_no_vacia=ultima_fila_no_vacia,
        max_col_real=max_col_real,
        filas_escaneadas=filas_escaneadas,
        meta_xml=meta_xml,
        head_rows=head_rows,
        tail_rows=tail_rows,
        anios_detectados=anios_ord,
        faltantes_2010_2023=faltantes_2010_2023,
        tiene_2024=tiene_2024,
        evidencia_anios=tuple(acumulador.evidencia_anios),
        senales_periodicidad=tuple(sorted(acumulador.senales_periodicidad)),
        cadencia_por_anio=cadencia_ord,
        evidencia_periodicidad=tuple(acumulador.evidencia_periodicidad),
        coincidencias_prov=len(acumulador.provincias_match),
        coincidencias_canton_nombre=len(acumulador.cantones_nombre_match),
        coincidencias_dpa_canton=len(acumulador.dpa_canton_match),
        coincidencias_ex_znd=len(acumulador.ex_znd_match),
        mencion_nacional=acumulador.mencion_nacional,
        evidencia_geo=tuple(acumulador.evidencia_geo),
        banderas=tuple(banderas),
    )


def extraer_y_analizar_hoja(
    ws: object,
    sheet_id: str,
    nombre: str,
    meta_xml: MetadatosXmlHoja | None,
    catalogo: CatalogoTerritorialINEC,
    max_scan_rows: int = MAX_SCAN_ROWS,
    max_consecutive_empty: int = MAX_CONSECUTIVE_EMPTY_ROWS,
) -> SheetAudit:
    """Recorre UNA pestaña de Excel fila por fila (sin cargarla entera en RAM) y hace 3 cosas a la vez:
    1. Si la pestaña es solo una hoja de gráfico (`Chartsheet`), devuelve su ficha rápido sin leer celdas.
    2. Por cada fila con datos:
       - Se la pasa completa a `_observar_fila_en_acumulador` para detectar fechas y lugares de Ecuador.
       - Guarda una copia recortada (solo columnas A..L) en `head_rows` (primeras filas) y en
         `tail_rows` (últimas filas) para la vista previa del reporte.
    3. Aplica dos frenos de seguridad: corta si supera `max_scan_rows` filas o si encuentra
       `max_consecutive_empty` filas vacías seguidas. Al final entrega el `SheetAudit` consolidado.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `extraer_y_analizar_hoja(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `ws`: (`ws` = worksheet / hoja de cálculo, objeto de `openpyxl`) la pestaña abierta que vamos a leer.
    # - `sheet_id` / `nombre`: ID interno y nombre de la pestaña (ej. `"Cuadro_1"`), pasados desde afuera.
    # - `meta_xml`: (`MetadatosXmlHoja | None`) resultado previo de `_escanear_xml_hoja` (celdas combinadas
    #   y fórmulas sin caché).
    # - `catalogo`: (`CatalogoTerritorialINEC`) listas oficiales de provincias, cantones y códigos DPA.
    # - `max_scan_rows`: (`max` = máximo + `scan` = escaneo + `rows` = filas; por defecto `MAX_SCAN_ROWS`)
    #   tope de filas a leer para no colgarse con hojas gigantes.
    # - `max_consecutive_empty`: (`consecutive` = seguidas + `empty` = vacías; por defecto `MAX_CONSECUTIVE_EMPTY_ROWS`)
    #   si aparecen demasiadas filas en blanco seguidas después de haber visto datos, asume que la tabla terminó.
    # - `sheet_state`: (`state` = estado) `"visible"`, `"hidden"` o `"veryHidden"`.
    # - `dim_declarada`: (`dim` = dimensión) rango que Excel dice tener (ej. `"A1:O200"` o `"unsized"` si falta).
    # - `dpa_cantones_dict` / `dpa_sin_cero_a_cod`: diccionarios preparados UNA sola vez antes del bucle
    #   para no recrearlos en cada fila (el segundo mapea `"101"` -> `"0101"`).
    # - `acum`: carrito vacío (`AcumuladorPistasHoja()`) que se irá llenando fila por fila.
    # - `head_rows` / `tail_rows`: (`head` = cabeza, `tail` = cola) primeras N filas y últimas N filas de muestra.
    # - `fila_idx`: (`idx` = index/índice) número real de fila en Excel (1, 2, 3...).
    # - `ultima_col_fila`: número de la última columna con algún dato en ESA fila (ignora celdas vacías al final).
    # - `vacias_consecutivas`: contador de filas vacías seguidas (se reinicia a 0 en cuanto aparece una fila con datos).
    # - `truncado_filas` / `truncado_vacias`: banderas (`bool`) que avisan si se activó alguno de los dos frenos.
    # - `celdas_recortadas` / `cols_omitidas`: tupla recortada a `MAX_COLS_PREVIEW` (ej. 12 cols = A..L) y
    #   cuántas columnas se quedaron fuera del recorte visual.
    # - Constantes globales (definidas arriba del script): `MAX_SCAN_ROWS`, `MAX_CONSECUTIVE_EMPTY_ROWS`,
    #   `MAX_FILAS_HEAD`, `MAX_FILAS_TAIL`, `MAX_COLS_PREVIEW`.
    #
    # EJEMPLO DE EJECUCIÓN (una hoja normal `"Empleo"` con 15 columnas y 1.000 filas):
    #   1. LO QUE ENTRA:
    #      - `ws`: objeto de la hoja `"Empleo"` en `openpyxl` (no es `Chartsheet`).
    #      - `dim_declarada`: `"A1:O1000"`, `sheet_state`: `"visible"`.
    #
    #   2. QUÉ HACE DURANTE EL BUCLE (`ws.iter_rows(values_only=True)`):
    #      - Fila 1: tiene datos hasta la columna 15 (`ultima_col_fila = 15`).
    #        * Envía las 15 columnas completas a `_observar_fila_en_acumulador(...)`.
    #        * Recorta a las primeras 12 (`MAX_COLS_PREVIEW`) -> guarda `FilaPreview(..., cols_omitidas=3)`
    #          en `head_rows` y en `tail_rows`.
    #      - Filas 2..999: sigue llenando `acum`. `head_rows` ya se llenó y no guarda más; `tail_rows`
    #        va expulsando las viejas para quedarse siempre con las últimas `MAX_FILAS_TAIL` (ej. 5).
    #      - Si en la fila 1001..1500 solo hay filas vacías -> `vacias_consecutivas` llega a 500,
    #        marca `truncado_vacias = True` y hace `break` (deja de leer).
    #
    #   3. LO QUE DEVUELVE (`SheetAudit`):
    #      Llama a `consolidar_pistas_hoja(...)` y devuelve el `SheetAudit` completo con:
    #      - `filas_no_vacias = 1000`, `max_col_real = 15`, `truncado_vacias = True`
    #      - `head_rows` (primeras filas A..L) y `tail_rows` (últimas 5 filas A..L)
    #      - Todos los años, lugares y banderas ya consolidados desde `acum`.
    # ==============================================================================
    
    
    # `getattr(objeto, "atributo", valor_por_defecto)` lee un atributo de forma segura sin fallar si no existe.
    sheet_state = str(getattr(ws, "sheet_state", "visible"))

    # Si la pestaña es una hoja de gráfico (`Chartsheet`), no tiene celdas que recorrer: devolvemos su ficha directo.
    if isinstance(ws, Chartsheet) or not hasattr(ws, "iter_rows"):
        banderas_chart: list[AlertFlag] = ["CHARTSHEET"]
        if sheet_state != "visible":
            banderas_chart.append("HIDDEN_SHEET")
        return SheetAudit(
            sheet_id=sheet_id,
            nombre=nombre,
            sheet_state=sheet_state,
            tipo_hoja="HOJA_GRAFICO",
            dim_declarada="N/A",
            filas_no_vacias=0,
            ultima_fila_no_vacia=0,
            max_col_real=0,
            filas_escaneadas=0,
            meta_xml=meta_xml,
            head_rows=(),
            tail_rows=(),
            anios_detectados=(),
            faltantes_2010_2023=(),
            tiene_2024=False,
            evidencia_anios=(),
            senales_periodicidad=(),
            cadencia_por_anio=(),
            evidencia_periodicidad=(),
            coincidencias_prov=0,
            coincidencias_canton_nombre=0,
            coincidencias_dpa_canton=0,
            coincidencias_ex_znd=0,
            mencion_nacional=False,
            evidencia_geo=(),
            banderas=tuple(banderas_chart),
        )

    # Algunos libros del INEC/BCE no traen etiqueta `<dimension>` en el XML y `calculate_dimension()` lanza `ValueError`.
    try:
        dim_declarada = str(ws.calculate_dimension())
    except ValueError:
        dim_declarada = "unsized"

    # `reset_dimensions()` obliga a `openpyxl` a no fiarse de dimensiones rotas o truncadas en el XML.
    if hasattr(ws, "reset_dimensions"):
        ws.reset_dimensions()

    dpa_cantones_dict = dict(catalogo.dpa_cantones)
    # Mapa inverso para detectar códigos de 3 dígitos que perdieron el cero inicial (ej. `"101"` → `"0101"`).
    dpa_sin_cero_a_cod = {
        cod.lstrip("0"): cod
        for cod in dpa_cantones_dict
        if cod.startswith("0") and len(cod.lstrip("0")) == 3
    }

    acum = AcumuladorPistasHoja()
    head_rows: list[FilaPreview] = []
    # `deque(maxlen=5)`: cola con memoria máxima de 5 elementos. Al meter la fila 6, expulsa
    # automáticamente la fila 1, quedándose siempre con las ÚLTIMAS 5 filas sin guardar las miles del medio.
    tail_rows: deque[FilaPreview] = deque(maxlen=MAX_FILAS_TAIL)

    filas_no_vacias = 0
    ultima_fila_no_vacia = 0
    max_col_real = 0
    filas_escaneadas = 0
    vacias_consecutivas = 0
    truncado_filas = False
    truncado_vacias = False

    # `ws.iter_rows(values_only=True)` entrega una fila a la vez como tupla de valores (streaming).
    for fila_idx, fila in enumerate(ws.iter_rows(values_only=True), start=1):
        if fila_idx > max_scan_rows:
            truncado_filas = True
            break
        filas_escaneadas = fila_idx

        # Buscamos la última columna con dato real recorriendo de derecha a izquierda (`range(..., -1, -1)`).
        ultima_col_fila = 0
        for col_pos in range(len(fila) - 1, -1, -1):
            if _celda_no_vacia(fila[col_pos]):
                ultima_col_fila = col_pos + 1
                break

        # Si toda la fila está vacía, contamos racha vacía y cortamos si supera el límite (500 seguidas).
        if ultima_col_fila == 0:
            vacias_consecutivas += 1
            if filas_no_vacias > 0 and vacias_consecutivas >= max_consecutive_empty:
                truncado_vacias = True
                break
            continue

        vacias_consecutivas = 0
        filas_no_vacias += 1
        ultima_fila_no_vacia = fila_idx
        if ultima_col_fila > max_col_real:
            max_col_real = ultima_col_fila

        # 1. Acumulación factual sobre la fila completa antes del recorte visual
        _observar_fila_en_acumulador(
            acum=acum,
            fila_excel=fila_idx,
            num_fila_no_vacia=filas_no_vacias,
            fila_valores=fila[:ultima_col_fila],
            catalogo=catalogo,
            dpa_cantones_dict=dpa_cantones_dict,
            dpa_sin_cero_a_cod=dpa_sin_cero_a_cod,
        )

        # 2. Captura visual recortada a A..L antes de encolar
        celdas_recortadas = tuple(fila[: min(ultima_col_fila, MAX_COLS_PREVIEW)])
        cols_omitidas = max(0, ultima_col_fila - MAX_COLS_PREVIEW)
        preview = FilaPreview(
            fila_excel=fila_idx,
            celdas=celdas_recortadas,
            cols_omitidas=cols_omitidas,
        )
        if len(head_rows) < MAX_FILAS_HEAD:
            head_rows.append(preview)
        tail_rows.append(preview)

    return consolidar_pistas_hoja(
        sheet_id=sheet_id,
        nombre=nombre,
        sheet_state=sheet_state,
        dim_declarada=dim_declarada,
        filas_no_vacias=filas_no_vacias,
        ultima_fila_no_vacia=ultima_fila_no_vacia,
        max_col_real=max_col_real,
        filas_escaneadas=filas_escaneadas,
        meta_xml=meta_xml,
        head_rows=tuple(head_rows),
        tail_rows=tuple(tail_rows),
        acumulador=acum,
        truncado_filas=truncado_filas,
        truncado_vacias=truncado_vacias,
        catalogo=catalogo,
    )


def auditar_archivo(
    ruta: Path,
    file_id: str,
    input_dir: Path,
    catalogo: CatalogoTerritorialINEC,
    max_scan_rows: int = MAX_SCAN_ROWS,
    max_consecutive_empty: int = MAX_CONSECUTIVE_EMPTY_ROWS,
) -> FileAudit:
    """Audita UN archivo individual de principio a fin y devuelve su ficha completa (`FileAudit`),
    atrapando cualquier error (formato no soportado, archivo corrupto, abierto en Excel o muy pesado)
    para que un archivo dañado nunca detenga la auditoría del resto de la carpeta.

    Flujo por etapas:
    1. Mide cuánto pesa en disco y rechaza rápido formatos que `openpyxl` no lee (`.xls`, `.ods`, etc.).
    2. Llama a `inspeccionar_zip_ooxml` para medir su peso descomprimido y sacar metadatos XML.
       Si supera el límite de MB, lo omite (`SKIPPED_TOO_LARGE`) sin abrirlo.
    3. Abre el libro en modo lectura rápida (`openpyxl`) y recorre cada pestaña llamando a
       `extraer_y_analizar_hoja`. Si una pestaña falla, guarda el error de esa pestaña y sigue con las demás.
    4. Cierra el archivo obligatoriamente (`finally: wb.close()`) y devuelve el `FileAudit` con el tiempo total.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `auditar_archivo(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `ruta`: (`Path`, viene del bucle que recorre la carpeta) ruta completa del archivo en tu PC.
    # - `file_id`: (`file` = archivo + `id` = identificador, ej. `"F001"`) código único asignado al archivo.
    # - `input_dir`: (`input` = entrada + `dir` = directory/carpeta) carpeta raíz de entrada, usada solo
    #   para calcular la ruta relativa limpia (`ruta_rel`).
    # - `catalogo`: (`CatalogoTerritorialINEC`) listas oficiales de provincias, cantones y códigos DPA.
    # - `max_scan_rows` / `max_consecutive_empty`: topes de seguridad que se pasan tal cual a `extraer_y_analizar_hoja`.
    # - `t0`: (`t` = tiempo + `0` = inicio) marca del cronómetro al empezar; al final `perf_counter() - t0`
    #   da los segundos exactos que tardó este archivo (`tiempo_seg`).
    # - `ext`: (extensión del archivo en minúsculas, ej. `".xlsx"`, `".xls"`).
    # - `ruta_rel`: ruta relativa estilo POSIX con barras `/` (ej. `"2024/empleo.xlsx"`), independiente de Windows.
    # - `tamano_mb`: tamaño comprimido del archivo en disco en Megabytes (MiB).
    # - `banderas_archivo`: lista de alertas a nivel de archivo completo (`"SIZE_GT_30MB"`, `"XML_GT_150MB"`, `"XML_TOO_LARGE"`).
    # - `tam_xml_mb`, `tam_shared_mb`, `excede_tope`, `meta_por_hoja`: los 4 valores devueltos por `inspeccionar_zip_ooxml`.
    # - `wb`: (`workbook` = libro de Excel abierto por `openpyxl`). Empieza en `None` para que el `finally`
    #   sepa si se llegó a abrir antes de intentar cerrarlo.
    # - `ws`: (`worksheet` = pestaña/hoja individual dentro de `wb`).
    # - `idx_hoja` / `sheet_id`: número de pestaña (1, 2...) y su ID compuesto (ej. `"F001.S01"`, `"F001.S02"`).
    # - `hojas_auditadas`: lista donde se van acumulando los `SheetAudit` de cada pestaña.
    # - `hay_error_hoja`: (`bool`) se vuelve `True` si al menos una pestaña explotó con error al leerla.
    # - `estado_final`: `"OK"` si todas las pestañas se leyeron bien; `"READ_ERROR"` si alguna falló.
    # - Constantes globales (arriba del script): `UMBRAL_MB_COMPRIMIDO` (30 MB), `EXTENSIONES_NO_SOPORTADAS_OTRAS`,
    #   `UMBRAL_MB_XML_ALERTA` (150 MB), `UMBRAL_MB_XML_MAX`, `UMBRAL_MB_SHARED_STRINGS_MAX`.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   CASO A — Archivo sano `censo.xlsx` (2.5 MB en disco, 2 pestañas: `"Resumen"` y `"Datos"`):
    #     1. LO QUE ENTRA: `ruta=Path(".../censo.xlsx")`, `file_id="F001"`, `input_dir=Path("...")`.
    #     2. QUÉ HACE:
    #        - Mide `tamano_mb = 2.5` (no activa `"SIZE_GT_30MB"`), `ext = ".xlsx"`.
    #        - `inspeccionar_zip_ooxml` devuelve `(8.4, 1.1, False, {"Resumen": ..., "Datos": ...})`.
    #        - Abre `wb` con `openpyxl` en modo `read_only=True, data_only=True`.
    #        - Audita `"Resumen"` (`"F001.S01"`) y `"Datos"` (`"F001.S02"`), cierra `wb` en `finally`.
    #     3. LO QUE DEVUELVE (`FileAudit`):
    #        FileAudit(file_id="F001", nombre="censo.xlsx", estado="OK", tamano_mb=2.5,
    #                  tamano_xml_mb=8.4, tamano_shared_strings_mb=1.1, banderas=(),
    #                  nota_diagnostica="2 pestaña(s) inspeccionada(s).", tiempo_seg=0.412,
    #                  hojas=(SheetAudit("F001.S01", ...), SheetAudit("F001.S02", ...)))
    #
    #   CASO B — Archivo antiguo `tabla_2005.xls` (o uno corrupto / abierto en Excel):
    #     - Cortocircuita antes de abrir `openpyxl` y devuelve un `FileAudit` con `hojas=()` y
    #       `estado="UNSUPPORTED_XLS"` (o `"READ_ERROR"` con el mensaje exacto del fallo en `nota_diagnostica`).
    # ==============================================================================
    
    
    
    # `time.perf_counter()` arranca un cronómetro de alta precisión para medir cuánto tarda este archivo.
    t0 = time.perf_counter()
    # `.suffix.lower()` saca la extensión en minúsculas (ej. `".XLSX"` → `".xlsx"`).
    ext = ruta.suffix.lower()
    ruta_rel = _ruta_relativa_segura(ruta, input_dir)

    try:
        # `.stat().st_size` consulta al sistema operativo cuántos bytes pesa el archivo en disco.
        tamano_mb = round(ruta.stat().st_size / (1024 * 1024), 2)
    except OSError as exc:
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=0.0,
            tamano_xml_mb=None,
            tamano_shared_strings_mb=None,
            estado="READ_ERROR",
            banderas=(),
            nota_diagnostica=f"No se pudo leer metadatos del archivo ({type(exc).__name__}: {exc})",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )

    banderas_archivo: list[AlertFlag] = []
    if tamano_mb > UMBRAL_MB_COMPRIMIDO:
        banderas_archivo.append("SIZE_GT_30MB")

    # Cortocircuitos tempranos: si el archivo es `.xls` antiguo o `.ods`/`.xlsb`/`.xlsm`,
    # no intentamos abrirlo con `openpyxl` (que fallaría) y lo documentamos ordenadamente.
    if ext == ".xls":
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=None,
            tamano_shared_strings_mb=None,
            estado="UNSUPPORTED_XLS",
            banderas=tuple(banderas_archivo),
            nota_diagnostica="Formato .xls no soportado aún (requiere xlrd o conversión manual a .xlsx).",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )

    if ext in EXTENSIONES_NO_SOPORTADAS_OTRAS:
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=None,
            tamano_shared_strings_mb=None,
            estado="UNSUPPORTED_FORMAT",
            banderas=tuple(banderas_archivo),
            nota_diagnostica=f"Formato {ext} fuera de alcance (convertir a .xlsx para auditar).",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )

    # Sonda ZIP/OOXML previa (mide peso descomprimido y lee metadatos de celdas combinadas/fórmulas).
    try:
        tam_xml_mb, tam_shared_mb, excede_tope, meta_por_hoja = inspeccionar_zip_ooxml(ruta)
    except PermissionError as exc:
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=None,
            tamano_shared_strings_mb=None,
            estado="READ_ERROR",
            banderas=tuple(banderas_archivo),
            nota_diagnostica=f"PermissionError: archivo posiblemente abierto en Excel ({exc}).",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )
    except (zipfile.BadZipFile, ET.ParseError, KeyError, OSError) as exc:
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=None,
            tamano_shared_strings_mb=None,
            estado="READ_ERROR",
            banderas=tuple(banderas_archivo),
            nota_diagnostica=f"{type(exc).__name__} en inspección ZIP/OOXML (archivo corrupto o cifrado): {exc}",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )

    if tam_xml_mb > UMBRAL_MB_XML_ALERTA:
        banderas_archivo.append("XML_GT_150MB")
    if excede_tope:
        banderas_archivo.append("XML_TOO_LARGE")
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=tam_xml_mb,
            tamano_shared_strings_mb=tam_shared_mb,
            estado="SKIPPED_TOO_LARGE",
            banderas=tuple(banderas_archivo),
            nota_diagnostica=(
                f"Omitido por tope de seguridad XML ({tam_xml_mb:.2f} MB XML > {UMBRAL_MB_XML_MAX:.0f} MB "
                f"o sharedStrings {tam_shared_mb:.2f} MB > {UMBRAL_MB_SHARED_STRINGS_MAX:.0f} MB)."
            ),
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )

    # Streaming openpyxl con cierre garantizado
    # • `read_only=True`: lee en streaming sin cargar estilos ni objetos pesados en RAM.
    # • `data_only=True`: muestra el resultado numérico/texto de las fórmulas en vez de la cadena `"=SUM(...)"`.
    # • `try ... finally: wb.close()`: el bloque `finally` SIEMPRE se ejecuta (incluso si ocurre un error),
    #   garantizando que Windows no deje el archivo bloqueado en memoria.
    wb = None
    hojas_auditadas: list[SheetAudit] = []
    hay_error_hoja = False
    try:
        wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
        for idx_hoja, nombre_hoja in enumerate(wb.sheetnames, start=1):
            sheet_id = f"{file_id}.S{idx_hoja:02d}"
            meta_xml = meta_por_hoja.get(nombre_hoja)
            try:
                ws = wb[nombre_hoja]
                audit_hoja = extraer_y_analizar_hoja(
                    ws=ws,
                    sheet_id=sheet_id,
                    nombre=nombre_hoja,
                    meta_xml=meta_xml,
                    catalogo=catalogo,
                    max_scan_rows=max_scan_rows,
                    max_consecutive_empty=max_consecutive_empty,
                )
            except Exception as exc:  # noqa: BLE001
                # Aislamiento de fallos por pestaña: si una pestaña falla, anotamos su error pero seguimos con las demás.
                hay_error_hoja = True
                audit_hoja = SheetAudit(
                    sheet_id=sheet_id,
                    nombre=nombre_hoja,
                    sheet_state="unknown",
                    tipo_hoja="HOJA_VACIA",
                    dim_declarada="N/A",
                    filas_no_vacias=0,
                    ultima_fila_no_vacia=0,
                    max_col_real=0,
                    filas_escaneadas=0,
                    meta_xml=meta_xml,
                    head_rows=(),
                    tail_rows=(),
                    anios_detectados=(),
                    faltantes_2010_2023=(),
                    tiene_2024=False,
                    evidencia_anios=(),
                    senales_periodicidad=(),
                    cadencia_por_anio=(),
                    evidencia_periodicidad=(),
                    coincidencias_prov=0,
                    coincidencias_canton_nombre=0,
                    coincidencias_dpa_canton=0,
                    coincidencias_ex_znd=0,
                    mencion_nacional=False,
                    evidencia_geo=(),
                    banderas=(),
                    error_hoja=f"{type(exc).__name__}: {exc}",
                )
            hojas_auditadas.append(audit_hoja)
    except PermissionError as exc:
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=tam_xml_mb,
            tamano_shared_strings_mb=tam_shared_mb,
            estado="READ_ERROR",
            banderas=tuple(banderas_archivo),
            nota_diagnostica=f"PermissionError al abrir con openpyxl ({exc}).",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )
    except (
        InvalidFileException,
        zipfile.BadZipFile,
        ET.ParseError,
        KeyError,
        OSError,
        AttributeError,
        ValueError,
    ) as exc:
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=tam_xml_mb,
            tamano_shared_strings_mb=tam_shared_mb,
            estado="READ_ERROR",
            banderas=tuple(banderas_archivo),
            nota_diagnostica=f"{type(exc).__name__} al abrir libro con openpyxl: {exc}",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )
    finally:
        if wb is not None:
            wb.close()

    estado_final: FileStatus = "READ_ERROR" if hay_error_hoja else "OK"
    nota = (
        "Completado con error(es) en una o más pestañas."
        if hay_error_hoja
        else f"{len(hojas_auditadas)} pestaña(s) inspeccionada(s)."
    )

    return FileAudit(
        file_id=file_id,
        nombre=ruta.name,
        ruta_relativa_posix=ruta_rel,
        extension=ext,
        tamano_mb=tamano_mb,
        tamano_xml_mb=tam_xml_mb,
        tamano_shared_strings_mb=tam_shared_mb,
        estado=estado_final,
        banderas=tuple(banderas_archivo),
        nota_diagnostica=nota,
        tiempo_seg=round(time.perf_counter() - t0, 3),
        hojas=tuple(hojas_auditadas),
    )


def ejecutar_auditoria(
    input_dir: Path = DEFAULT_INPUT_DIR,
    output_md: Path = DEFAULT_OUTPUT_MD,
    patron_glob: str | None = None,
    max_scan_rows: int = MAX_SCAN_ROWS,
    max_consecutive_empty: int = MAX_CONSECUTIVE_EMPTY_ROWS,
    catalogo: CatalogoTerritorialINEC | None = None,
) -> AuditReport:
    """Recorre una carpeta completa (y todas sus subcarpetas) en orden alfabético fijo,
    filtra los archivos de Excel válidos, audita cada uno llamando a `auditar_archivo`
    y devuelve el reporte maestro de toda la ejecución (`AuditReport`) solo en memoria RAM.

    IMPORTANTE — Todavía NO guarda ningún archivo en disco:
    - Aunque recibe `output_md`, aquí solo anota esa ruta como dato informativo dentro del
      `AuditReport`. El guardado real del archivo `.md` con el reporte final ocurre después,
      en la función que toma este `AuditReport` y lo escribe en la carpeta de salida.

    ¿Por qué hace tantos filtros antes de auditar?
    - Orden determinista: ordena las rutas alfabéticamente para que, sin importar en qué PC
      corras el script, el reporte siempre salga en el mismo orden (`F01`, `F02`, ...).
    - Ignora archivos temporales de Office (`~$archivo.xlsx`) que aparecen cuando alguien tiene
      un Excel abierto, y cuenta aparte los archivos que no son Excel (PDF, Word, imágenes, etc.).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `ejecutar_auditoria(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `input_dir`: (`input` = entrada + `dir` = directory/carpeta; por defecto `DEFAULT_INPUT_DIR`)
    #   carpeta raíz donde están los Excels a auditar.
    # - `output_md`: (`output` = salida + `md` = Markdown; por defecto `DEFAULT_OUTPUT_MD`) ruta donde
    #   se guardará el reporte final (aquí solo se anota su ruta en los metadatos del `AuditReport`).
    # - `patron_glob`: (`glob` = patrón con comodines como `*Empleo*`; opcional, por defecto `None`)
    #   si se pasa, audita solo los archivos cuyo nombre o ruta coincidan con ese patrón.
    # - `max_scan_rows` / `max_consecutive_empty`: topes de seguridad que se pasan hacia abajo a `auditar_archivo`.
    # - `catalogo` / `cat`: (`CatalogoTerritorialINEC`) si ya viene cargado desde afuera lo reutiliza;
    #   si es `None`, lo carga llamando a `cargar_catalogo_territorial_inec()`.
    # - `candidatos_raw`: (`raw` = en crudo) lista sin ordenar de TODOS los archivos encontrados en la carpeta.
    # - `candidatos_ord`: (`ord` = ordenados) la misma lista ordenada alfabéticamente (y filtrada por `patron_glob` si existe).
    # - `temporales_office`: contador de archivos fantasma que empiezan con `~$` (Excel abierto).
    # - `otros_no_excel`: contador de archivos que no son hojas de cálculo (ej. `.pdf`, `.txt`, `.csv`).
    # - `excel_exts`: (`exts` = extensiones) conjunto de todas las extensiones que sí entran a `auditar_archivo`
    #   (`.xlsx`, `.xls`, `.xlsb`, `.ods`, `.xlsm`).
    # - `archivos_auditados`: lista donde se acumula el `FileAudit` devuelto por cada archivo Excel.
    # - `file_id`: código correlativo de 2 dígitos asignado a cada Excel (`"F01"`, `"F02"`, `"F03"`...).
    # - `fecha_utc`: fecha y hora exacta de la auditoría en horario universal (`UTC`, formato ISO `"2026-12-17T23:53:00Z"`).
    # - `python_version` / `openpyxl_version`: versiones de Python y `openpyxl` usadas (para trazabilidad del reporte).
    #
    # EJEMPLO DE EJECUCIÓN (una carpeta `datos_inec/` con 4 archivos adentro):
    #   1. LO QUE ENTRA:
    #      - `input_dir = Path("datos_inec")` con estos archivos:
    #          1) `~$empleo.xlsx`   (archivo temporal de Office)
    #          2) `leeme.pdf`       (no es Excel)
    #          3) `censo_2024.xlsx` (Excel válido)
    #          4) `sub/empleo.xlsx` (Excel válido en subcarpeta)
    #      - `patron_glob = None` (sin filtro).
    #
    #   2. QUÉ HACE PASO A PASO:
    #      - `rglob("*")` encuentra los 4 archivos y `sorted(...)` los ordena alfabéticamente.
    #      - `~$empleo.xlsx`   -> empieza con `"~$"`, suma `temporales_office = 1` y se salta.
    #      - `leeme.pdf`       -> `.pdf` no está en `excel_exts`, suma `otros_no_excel = 1` y se salta.
    #      - `censo_2024.xlsx` -> recibe `file_id = "F01"` -> llama a `auditar_archivo(...)` -> guarda `FileAudit`.
    #      - `sub/empleo.xlsx` -> recibe `file_id = "F02"` -> llama a `auditar_archivo(...)` -> guarda `FileAudit`.
    #
    #   3. LO QUE DEVUELVE (`AuditReport`):
    #      AuditReport(
    #          fecha_utc="2026-12-17T23:53:00Z", python_version="3.12.x", openpyxl_version="3.1.x",
    #          total_descubiertos=4, temporales_office=1, otros_no_excel=1,
    #          archivos=(FileAudit(file_id="F01", nombre="censo_2024.xlsx", ...),
    #                    FileAudit(file_id="F02", nombre="empleo.xlsx", ...))
    #      )
    # ==============================================================================

    
    if not input_dir.exists() or not input_dir.is_dir():
        raise FileNotFoundError(f"El directorio de entrada no existe o no es válido: {input_dir}")

    cat = catalogo if catalogo is not None else cargar_catalogo_territorial_inec()

    # `.rglob("*")` busca recursivamente archivos dentro de la carpeta y sus subcarpetas.
    # Luego los ordenamos alfabéticamente (`sorted`) para que el reporte salga siempre en el mismo orden.
    candidatos_raw = [p for p in input_dir.rglob("*") if p.is_file()]
    candidatos_ord = sorted(
        candidatos_raw,
        key=lambda p: p.relative_to(input_dir).as_posix().lower(),
    )

    # Si el usuario pasó `--glob "*Empleo*"`, filtramos solo los archivos que cumplan ese patrón.
    if patron_glob:
        candidatos_ord = [
            p
            for p in candidatos_ord
            if fnmatch.fnmatch(p.relative_to(input_dir).as_posix(), patron_glob)
            or fnmatch.fnmatch(p.name, patron_glob)
        ]

    temporales_office = 0
    otros_no_excel = 0
    archivos_auditados: list[FileAudit] = []
    # `|` entre conjuntos (`set`) hace la UNIÓN: junta `{".xlsx", ".xls"}` con `.xlsb`, `.ods`, `.xlsm`.
    excel_exts = {".xlsx", ".xls"} | EXTENSIONES_NO_SOPORTADAS_OTRAS

    for ruta in candidatos_ord:
        # Cuando alguien tiene un Excel abierto, Office crea un archivo fantasma `~$nombre.xlsx`.
        # Lo contamos y lo saltamos para no intentar leerlo como libro real.
        if ruta.name.startswith("~$"):
            temporales_office += 1
            continue
        if ruta.suffix.lower() not in excel_exts:
            otros_no_excel += 1
            continue
        # `{...:02d}` formatea con dos dígitos (`1` → `"F01"`, `2` → `"F02"`).
        file_id = f"F{len(archivos_auditados) + 1:02d}"
        archivos_auditados.append(
            auditar_archivo(
                ruta=ruta,
                file_id=file_id,
                input_dir=input_dir,
                catalogo=cat,
                max_scan_rows=max_scan_rows,
                max_consecutive_empty=max_consecutive_empty,
            )
        )

    return AuditReport(
        fecha_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        python_version=platform.python_version(),
        # `__version__` es otro "dunder" estándar: casi todas las librerías guardan ahí su versión instalada.
        openpyxl_version=getattr(openpyxl, "__version__", "unknown"),
        input_dir_posix=_ruta_relativa_segura(input_dir, input_dir),
        output_md_posix=_ruta_relativa_segura(output_md, output_md.parent),
        catalogo_disponible=cat.disponible,
        catalogo_nota=cat.nota,
        total_descubiertos=len(candidatos_ord),
        temporales_office=temporales_office,
        otros_no_excel=otros_no_excel,
        archivos=tuple(archivos_auditados),
    )


# ── Etapa 3: Renderizadores Markdown y consola ──
# "Renderizar" = transformar nuestra estructura de datos (`AuditReport`) en texto legible:
#   • `renderizar_markdown()` -> archivo `.md` detallado con tablas y desplegables `<details>`.
#   • `renderizar_resumen_consola()` -> tabla compacta segura para la terminal de Windows.


def sanitizar_celda_markdown(valor: object, max_chars: int = MAX_CHARS_CELDA) -> str:
    """Limpia, recorta y protege el valor de UNA celda de Excel para poder imprimirlo dentro de
    una tabla de Markdown (formato de texto plano `.md` que usa símbolos como `|` para dibujar
    tablas) y bloques de HTML (lenguaje de etiquetas como `<details>` que permiten crear secciones
    plegables/desplegables dentro del reporte).

    ¿Por qué hace falta?
    En una tabla de Markdown, un salto de línea rompe la fila, una barra vertical `|` crea una
    columna falsa y un texto del Excel que tenga `</details>` puede cerrar por error el bloque
    desplegable. Esta función neutraliza ("escapa", es decir, disfraza con códigos seguros) esos
    caracteres peligrosos y deja las fechas y números con un formato limpio.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `sanitizar_celda_markdown(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `valor`: (`object` = cualquier tipo de dato; viene de las filas guardadas en `head_rows` / `tail_rows`)
    #   el dato crudo de la celda (puede ser `None`/vacío, fecha, número decimal `float`, entero o texto).
    # - `max_chars`: (`max` = máximo + `chars` = characters/caracteres; por defecto `MAX_CHARS_CELDA`)
    #   largo máximo de letras permitido; si el texto se pasa, se corta y se le pone `"…"` al final.
    # - `texto`: variable local (`str` = cadena de texto) donde se va transformando y limpiando el dato paso a paso.
    # - `html.escape`: función de la librería estándar `html` de Python que "escapa" (reemplaza por códigos
    #   seguros) los símbolos `<`, `>` y `&` -> `&lt;`, `&gt;`, `&amp;` para que el visor del `.md` los muestre
    #   como texto normal y NO los confunda con etiquetas de código.
    # - Constante global (definida arriba del script): `MAX_CHARS_CELDA` (límite de caracteres por celda).
    #
    # EJEMPLO DE EJECUCIÓN (5 celdas distintas pasando por esta función con `max_chars = 30`):
    #   1. Celda vacía `None` o `""`           -> devuelve `"·"` (punto medio visual para indicar celda vacía).
    #   2. Fecha `datetime(2024, 1, 15, 0, 0)` -> como la hora es 00:00:00, la oculta y devuelve `"2024-01-15"`.
    #   3. Número `2010.0` (decimal sin resto) -> quita el `.0` innecesario y devuelve `"2010"`.
    #   4. Texto peligroso `"A | B\n<tag>"`    ->
    #        - Cambia el salto de línea `\n` por la flecha `" ↵ "` -> `"A | B ↵ <tag>"`
    #        - Protege `<` y `>` con `html.escape`                 -> `"A | B ↵ &lt;tag&gt;"`
    #        - Protege `|` poniéndole `\` delante (`\|`)           -> `"A \| B ↵ &lt;tag&gt;"`
    #   5. Texto muy largo (50 letras)         -> lo corta a 29 letras y pega `"…"` al final.
    #
    #   PERMITE DIBUJAR:
    #| Fila | A | B | C |
    #|---|---|---|---|
    #| 1 | 2024 | Ene | Quito |
    # ==============================================================================


    
    if not _celda_no_vacia(valor):
        return "·"

    # Si es fecha/hora con hora `00:00:00`, ocultamos la hora para dejar `"YYYY-MM-DD"` limpio.
    if isinstance(valor, datetime):
        if valor.hour == 0 and valor.minute == 0 and valor.second == 0:
            texto = valor.strftime("%Y-%m-%d")
        else:
            texto = valor.strftime("%Y-%m-%d %H:%M")
    elif isinstance(valor, date):
        texto = valor.strftime("%Y-%m-%d")
    elif isinstance(valor, float) and valor.is_integer():
        # Evita mostrar `"2010.0"` en años numéricos de Excel; lo imprime como `"2010"`.
        texto = str(int(valor))
    else:
        texto = str(valor)

    texto = texto.replace("\xa0", " ").replace("\r\n", "\n").replace("\r", "\n")
    # Reemplazamos saltos de línea por `↵` porque un salto real rompería la fila de la tabla Markdown.
    texto = texto.replace("\n", " ↵ ").strip()
    if len(texto) > max_chars:
        texto = texto[: max_chars - 1].rstrip() + "…"

    # Escapa `<` y `>` (evita que un texto del Excel cierre por error la etiqueta `</details>`),
    # y escapa `|`, `\` y `` ` `` que tienen significado especial en tablas Markdown.
    texto = html.escape(texto, quote=False)
    texto = texto.replace("\\", "\\\\").replace("|", "\\|").replace("`", "'")
    return texto


def _sanitizar_etiqueta(texto: str) -> str:
    """Protege ("escapa", es decir, disfraza con códigos seguros) un nombre de archivo o de pestaña
    para poder escribirlo en títulos de Markdown (texto `.md`) o etiquetas HTML (como `<summary>`
    de los bloques desplegables) sin que rompa el formato.

    ¿En qué se diferencia de `sanitizar_celda_markdown`?
    No recorta el texto ni formatea fechas/números; solo neutraliza `<`, `>`, `&`, `|` y `` ` ``.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_sanitizar_etiqueta(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS:
    # - `texto`: (`str`, nombre de un archivo o pestaña, ej. `hoja.nombre` o `archivo.nombre`).
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. LO QUE ENTRA:
    #      `texto = "Cuadro <2024> | `INEC`"`
    #   2. LO QUE DEVUELVE (`str`):
    #      `"Cuadro &lt;2024&gt; \\| 'INEC'"` #el visor entiende que es texto normal y en tu pantalla te muestra exactamente <2024>.
    #      (convirtió `<` y `>` en `&lt;`/`&gt;`, protegió `|` con `\|` y cambió `` ` `` por `'`).
    # ==============================================================================
    return html.escape(texto, quote=False).replace("|", "\\|").replace("`", "'")


def _renderizar_tabla_preview(filas: tuple[FilaPreview, ...], max_cols_tabla: int) -> list[str]:
    
    """Construye una tabla en formato GFM (GitHub Flavored Markdown: el estilo estándar de tablas
    con barras verticales `|` y guiones `---`) mostrando las coordenadas reales del Excel
    (`Fila | A | B | C ...`).

    Devuelve una lista de líneas de texto (`list[str]`), donde cada elemento es una fila ya
    dibujada, lista para escribirse en el archivo `.md`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_renderizar_tabla_preview(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `filas`: (`tuple[FilaPreview, ...]`, viene de `hoja.head_rows` o `hoja.tail_rows`) las filas
    #   de muestra que guardamos antes al leer la pestaña.
    # - `max_cols_tabla`: (`int`, viene de `hoja.max_col_real`) cuántas columnas reales tenía la hoja.
    # - `n_cols`: (`n` = número + `cols` = columnas) cuántas columnas vamos a dibujar realmente:
    #   mínimo 1 y máximo `MAX_COLS_PREVIEW` (ej. 12 = columnas A..L).
    # - `hay_omitidas`: (`bool`) `True` si al menos una fila tuvo columnas recortadas por pasar de A..L.
    # - `encabezados`: lista de textos de la primera fila de la tabla: `["Fila", "A", "B", ...]`
    #   (y agrega `"Extra"` al final si `hay_omitidas` es `True`).
    # - `lineas`: (`list[str]`) lista final que vamos llenando línea por línea con la tabla dibujada.
    # - `f`: cada objeto `FilaPreview` (una fila del Excel) dentro del bucle `for`.
    # - `celdas`: lista con los textos ya limpiados por `sanitizar_celda_markdown` de esa fila; si una
    #   fila era más corta que `n_cols`, rellena los huecos faltantes con `None` (que sale como `"·"`).
    # - `row_cells`: (`row` = fila + `cells` = celdas) lista completa lista para imprimir:
    #   `[número_de_fila, celda_A, celda_B, ..., extra_si_aplica]`.
    # - Constante global (arriba del script): `MAX_COLS_PREVIEW` (tope de columnas visibles, ej. 12).
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. LO QUE ENTRA:
    #      - `max_cols_tabla = 2`
    #      - `filas = (
    #            FilaPreview(fila_excel=1, celdas=("Año", "Ciudad"), cols_omitidas=0),
    #            FilaPreview(fila_excel=2, celdas=(2024,),           cols_omitidas=0),
    #        )`
    #        *(Nota: la fila 2 solo trajo 1 celda, le falta la columna B).*
    #
    #   2. QUÉ HACE PASO A PASO:
    #      - `n_cols = 2`, `hay_omitidas = False`.
    #      - `encabezados = ["Fila", "A", "B"]` (usando `get_column_letter(1) -> "A"`, `2 -> "B"`).
    #      - Arma la cabecera y la línea separadora `| --- | --- | --- |`.
    #      - Fila 1 -> limpia `"Año"` y `"Ciudad"` -> `"| 1 | Año | Ciudad |"`.
    #      - Fila 2 -> limpia `2024`; para la col B (`i=1`) no hay dato -> pasa `None` -> `"·"`
    #        -> `"| 2 | 2024 | · |"`.
    #
    #   3. LO QUE DEVUELVE (`list[str]`):
    #      [
    #          "| Fila | A | B |",
    #          "| --- | --- | --- |",
    #          "| 1 | Año | Ciudad |",
    #          "| 2 | 2024 | · |",
    #      ]
    # ==============================================================================

    if not filas:
        return ["*(Sin filas no vacías)*"]

    n_cols = max(1, min(max_cols_tabla, MAX_COLS_PREVIEW))
    hay_omitidas = any(f.cols_omitidas > 0 for f in filas)
    encabezados = ["Fila"] + [get_column_letter(i) for i in range(1, n_cols + 1)]
    if hay_omitidas:
        encabezados.append("Extra")

    lineas = [
        "| " + " | ".join(encabezados) + " |",
        "| " + " | ".join(["---"] * len(encabezados)) + " |",
    ]
    for f in filas:
        celdas = [sanitizar_celda_markdown(f.celdas[i] if i < len(f.celdas) else None) for i in range(n_cols)]
        row_cells = [str(f.fila_excel)] + celdas
        if hay_omitidas:
            row_cells.append(f"+{f.cols_omitidas} cols" if f.cols_omitidas > 0 else "")
        lineas.append("| " + " | ".join(row_cells) + " |")
    return lineas


def _formatear_evidencias(evidencias: tuple[EvidenciaCelda, ...]) -> str:
    """Convierte una tupla de hallazgos (`EvidenciaCelda`) en una sola línea de texto bonita
    para el reporte Markdown (`.md`), separando cada hallazgo con punto y coma (`; `).

    Si no hubo ningún hallazgo (tupla vacía), devuelve directamente `"Ninguna"`.
    Nota: las comillas invertidas (`` ` ``) en Markdown sirven para resaltar texto como código
    (caja gris con letra de máquina de escribir), así las coordenadas y valores saltan a la vista.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_formatear_evidencias(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `evidencias`: (`tuple[EvidenciaCelda, ...]`, viene de `hoja.evidencia_anios`,
    #   `hoja.evidencia_periodicidad` o `hoja.evidencia_geo`) las fichas de prueba guardadas antes.
    # - `partes`: (`list[str]`) lista temporal donde cada ficha ya quedó formateada como texto.
    # - `e`: cada objeto `EvidenciaCelda` individual dentro del bucle `for` (tiene `.columna`,
    #   `.fila`, `.valor_literal` y `.categoria`).
    # - `sanitizar_celda_markdown(e.valor_literal, 40)`: limpia el texto de la celda y lo recorta
    #   a máximo 40 caracteres para que una celda gigante no alargue demasiado la línea del reporte.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. LO QUE ENTRA:
    #      evidencias = (
    #          EvidenciaCelda(fila=25, columna="C", valor_literal="101",  categoria="dpa_sin_cero"),
    #          EvidenciaCelda(fila=25, columna="D", valor_literal="LOJA", categoria="homonimo_prov_canton"),
    #      )
    #
    #   2. QUÉ HACE:
    #      - Ficha 1 -> "`C25`: `101` (dpa_sin_cero)"
    #      - Ficha 2 -> "`D25`: `LOJA` (homonimo_prov_canton)"
    #      - Une ambas con `"; ".join(partes)`.
    #
    #   3. LO QUE DEVUELVE (`str`):
    #      "`C25`: `101` (dpa_sin_cero); `D25`: `LOJA` (homonimo_prov_canton)"
    #      *(Si entrara `()`, devolvería simplemente `"Ninguna"`).*
    # ==============================================================================

    if not evidencias:
        return "Ninguna"
    partes = [
        f"`{e.columna}{e.fila}`: `{sanitizar_celda_markdown(e.valor_literal, 40)}` ({e.categoria})"
        for e in evidencias
    ]
    return "; ".join(partes)


def _formatear_anios_resumen(hoja: SheetAudit) -> str:
    """Resume los años detectados en UNA hoja (`SheetAudit`) en un solo texto compacto
    (rango de años, cuántos son, estado de la ventana 2010–2023 y si incluye 2024) para
    mostrarlo en las tablas del reporte Markdown (`.md`).

    Si la hoja no tuvo ningún año detectado, devuelve directamente `"Ninguno"`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_formatear_anios_resumen(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `hoja`: (`SheetAudit`, ya consolidado por `consolidar_pistas_hoja`) la ficha completa
    #   de una pestaña, de donde leemos `.anios_detectados`, `.faltantes_2010_2023` y `.tiene_2024`.
    # - `hoja.anios_detectados[0]` y `[-1]`: como esa tupla ya viene ordenada de menor a mayor,
    #   el índice `[0]` es siempre el año más antiguo y `[-1]` es el año más reciente.
    # - `rango`: texto con el primer año, el último y cuántos años distintos hubo en total
    #   (ej. `"2018–2023 (6)"`).
    # - `est_2023`: (`est` = estado) dice `"OK"` si no faltó ningún año entre 2010 y 2023,
    #   o `"faltan X"` si faltaron años en esa ventana.
    # - `est_2024`: (`est` = estado) dice `"sí"` si apareció 2024 o `"no"` si falta.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. LO QUE ENTRA (`hoja`):
    #      - `hoja.anios_detectados    = (2018, 2019, 2020, 2021, 2022, 2023)`
    #      - `hoja.faltantes_2010_2023 = (2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017)` (8 faltantes)
    #      - `hoja.tiene_2024          = False`
    #
    #   2. QUÉ ARMA PASO A PASO:
    #      - `rango`    -> `"2018–2023 (6)"`
    #      - `est_2023` -> `"faltan 8"`
    #      - `est_2024` -> `"no"`
    #
    #   3. LO QUE DEVUELVE (`str`):
    #      `"2018–2023 (6) · 10-23:faltan 8 · 24:no"`
    #      *(Si `hoja.anios_detectados` estuviera vacío `()`, devolvería `"Ninguno"`).*
    # ==============================================================================


    if not hoja.anios_detectados:
        return "Ninguno"
    rango = f"{hoja.anios_detectados[0]}–{hoja.anios_detectados[-1]} ({len(hoja.anios_detectados)})"
    est_2023 = "OK" if not hoja.faltantes_2010_2023 else f"faltan {len(hoja.faltantes_2010_2023)}"
    est_2024 = "sí" if hoja.tiene_2024 else "no"
    return f"{rango} · 10-23:{est_2023} · 24:{est_2024}"


def _formatear_geo_resumen(hoja: SheetAudit) -> str:
    """Resume las coincidencias geográficas de Ecuador detectadas en UNA hoja (`SheetAudit`) en
    un solo texto compacto separado por comas, listo para mostrar en las tablas del reporte
    Markdown (`.md`).

    Solo incluye las categorías que tuvieron al menos 1 coincidencia; si no apareció ninguna pista
    geográfica en la hoja, devuelve `"Ninguna"`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_formatear_geo_resumen(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS, VARIABLES Y ABREVIATURAS (de dónde salen y qué significan):
    # - `hoja`: (`SheetAudit`, ya consolidado por `consolidar_pistas_hoja`) la ficha de una pestaña,
    #   de donde leemos sus conteos geográficos (`mencion_nacional`, `coincidencias_prov`, etc.).
    # - `partes`: (`list[str]`) lista temporal donde vamos agregando solo las etiquetas que sí aparecieron.
    # - Significado de cada etiqueta corta que genera:
    #     * `"Nac"`        = apareció mención a nivel Nacional (ej. `"TOTAL NACIONAL"`).
    #     * `"P:X/24"`     = `P` de Provincias; encontró `X` de las 24 provincias de Ecuador.
    #     * `"C(nom):X"`   = `C(nom)` de Cantones por nombre; encontró `X` nombres de cantones.
    #     * `"DPA:X/221"`  = códigos DPA (División Político-Administrativa); encontró `X` de los 221 cantones.
    #     * `"ZND:X/3"`    = ex Zonas No Delimitadas (Las Golondrinas, Manga del Cura, El Piedrero); `X` de 3.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. LO QUE ENTRA (`hoja`):
    #      - `hoja.mencion_nacional            = True`
    #      - `hoja.coincidencias_prov          = 24`
    #      - `hoja.coincidencias_canton_nombre = 0`   (no apareció ninguno -> se omite)
    #      - `hoja.coincidencias_dpa_canton    = 15`
    #      - `hoja.coincidencias_ex_znd        = 0`   (no apareció ninguno -> se omite)
    #
    #   2. QUÉ ARMA EN `partes`:
    #      `["Nac", "P:24/24", "DPA:15/221"]`
    #
    #   3. LO QUE DEVUELVE (`str`):
    #      `"Nac, P:24/24, DPA:15/221"`
    #      *(Si todos fueran `False` o `0`, `partes` quedaría vacío `[]` y devolvería `"Ninguna"`).*
    # ==============================================================================


    partes: list[str] = []
    if hoja.mencion_nacional:
        partes.append("Nac")
    if hoja.coincidencias_prov:
        partes.append(f"P:{hoja.coincidencias_prov}/24")
    if hoja.coincidencias_canton_nombre:
        partes.append(f"C(nom):{hoja.coincidencias_canton_nombre}")
    if hoja.coincidencias_dpa_canton:
        partes.append(f"DPA:{hoja.coincidencias_dpa_canton}/221")
    if hoja.coincidencias_ex_znd:
        partes.append(f"ZND:{hoja.coincidencias_ex_znd}/3")
    return ", ".join(partes) if partes else "Ninguna"


def renderizar_markdown(reporte: AuditReport) -> str:
    """Transforma el reporte completo (`AuditReport`) en UN solo texto largo en formato Markdown
    GFM (GitHub Flavored Markdown: texto plano `.md` con títulos `#`, tablas con `|` y enlaces)
    combinado con etiquetas HTML (como `<details>` para crear cajas desplegables que se abren al
    hacer clic y `<a id="...">` para crear anclas de salto interno).

    IMPORTANTE — Todavía NO guarda el archivo en disco:
    - Construye todo el contenido línea por línea en una lista (`lineas`) y al final devuelve
      un único `str` (texto) unido por saltos de línea `\n`. La escritura en disco ocurre después.

    Estructura del documento que genera:
    1. Encabezado general (fecha, versiones, carpeta auditada e inventario).
    2. Índice Ejecutivo de Triaje (tabla resumen con enlaces clicables a cada archivo/pestaña).
    3. Leyenda explicando qué significa cada estado y cada bandera de alerta.
    4. Fichas detalladas por archivo (`###`) y por pestaña (`####`), con su tabla de diagnóstico
       y una caja desplegable `<details>` con la vista previa de las filas del Excel.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `renderizar_markdown(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `reporte`: (`AuditReport`, devuelto por `ejecutar_auditoria`) toda la auditoría en memoria RAM.
    # - `lineas`: (`list[str]`) lista donde se van apilando todas las líneas del documento `.md` una
    #   debajo de otra; al final se unen con `"\n".join(lineas)`.
    # - `arch` / `hoja` / `h`: variables de bucle para cada archivo (`FileAudit`) y cada pestaña (`SheetAudit`).
    # - `xml_str` / `b_str` / `dims` / `per`: textos cortos ya formateados para las columnas del índice
    #   (peso XML, banderas unidas por coma, dimensiones `filas×cols` y señales de periodicidad).
    # - `todas_banderas`: lista que junta las banderas del archivo + las de la pestaña sin repetir.
    # - `m_cnt` / `f_cnt`: (`cnt` = count/conteo) número de celdas combinadas (`merges`) y de fórmulas sin caché.
    # - `merges_txt`, `f_sin_cache_txt`, `anios_txt`, `cadencia_txt`, `per_txt`, `geo_txt`: textos
    #   descriptivos armados para cada fila de la tabla de diagnóstico de la pestaña.
    # - `max_c`: número máximo de columnas a mostrar en la vista previa (entre 1 y `MAX_COLS_PREVIEW`).
    # - `vistas` / `unicas`: cuando una hoja es chiquita (<= `MAX_FILAS_HEAD + MAX_FILAS_TAIL`, ej. 20 filas),
    #   `head_rows` y `tail_rows` se traslapan; `vistas` es un diccionario por número de fila que las fusiona
    #   sin duplicar filas repetidas, y `unicas` las devuelve ordenadas.
    # - `_anchor_id(...)`: (`anchor` = ancla) función auxiliar que convierte `"F01.S01"` en un ID de enlace
    #   interno seguro (ej. `"f01-s01"`) para que al hacer clic en el índice saltes directo a esa ficha.
    # - Constantes globales (arriba del script): `MAX_COLS_PREVIEW`, `MAX_FILAS_HEAD`, `MAX_FILAS_TAIL`.
    #
    # EJEMPLO DE EJECUCIÓN (un `AuditReport` con 1 archivo `empleo.xlsx` y 1 pestaña `"Datos"` de 5 filas):
    #   1. LO QUE ENTRA:
    #      `reporte = AuditReport(total_descubiertos=1, archivos=(FileAudit(file_id="F01", nombre="empleo.xlsx",
    #                 hojas=(SheetAudit(sheet_id="F01.S01", nombre="Datos", filas_no_vacias=5, ...),)),))`
    #
    #   2. QUÉ VA CONSTRUYENDO EN `lineas`:
    #      - Encabezado `# Auditoría de Fuentes Exógenas Excel` + viñetas con fecha y conteos.
    #      - Tabla `## Índice Ejecutivo de Triaje` con 1 fila y enlace `[F01.S01](#f01-s01)`.
    #      - Sección `### Leyenda de Estados y Banderas`.
    #      - Ficha del archivo: `<a id="f01"></a>` + `### [F01] empleo.xlsx` + tabla de metadatos.
    #      - Ficha de la pestaña: `<a id="f01-s01"></a>` + `#### [F01.S01] Datos` + tabla de diagnóstico.
    #      - Como `5 <= 20` filas, fusiona `head_rows` + `tail_rows` sin duplicar y mete la mini-tabla
    #        dibujada por `_renderizar_tabla_preview` dentro de `<details><summary>...</summary>...</details>`.
    #
    #   3. LO QUE DEVUELVE (`str`):
    #      Un solo texto largo (el archivo `.md` completo en memoria) terminado en un único salto de línea `\n`.
    # ==============================================================================



    lineas: list[str] = [
        "# Auditoría de Fuentes Exógenas Excel (`auditoria_exogenas_raw`)",
        "",
        f"*   **Fecha UTC:** `{reporte.fecha_utc}`",
        f"*   **Entorno:** Python `{reporte.python_version}` · `openpyxl {reporte.openpyxl_version}` · Modo solo lectura",
        f"*   **Directorio auditado:** `{reporte.input_dir_posix}`",
        f"*   **Catálogo territorial INEC:** {reporte.catalogo_nota}",
        (
            f"*   **Inventario descubierto:** `{reporte.total_descubiertos}` archivos "
            f"(`{len(reporte.archivos)}` Excel registrados, `{reporte.temporales_office}` temporales `~$*`, "
            f"`{reporte.otros_no_excel}` otros no-Excel)"
        ),
        "",
        "## Índice Ejecutivo de Triaje",
        "",
        "| ID | Archivo / Pestaña | Estado | MB (XML) | Dims reales (filas×cols) | Años (2000–2035) | Periodicidad | Territorio | Banderas |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    if not reporte.archivos:
        lineas.append("| — | *(No se encontraron archivos Excel)* | — | — | — | — | — | — | — |")
    else:
        for arch in reporte.archivos:
            xml_str = f" ({arch.tamano_xml_mb:.2f})" if arch.tamano_xml_mb is not None else ""
            if not arch.hojas:
                b_str = ", ".join(arch.banderas) if arch.banderas else "—"
                lineas.append(
                    f"| [{arch.file_id}](#{_anchor_id(arch.file_id)}) | `{_sanitizar_etiqueta(arch.nombre)}` | "
                    f"`{arch.estado}` | {arch.tamano_mb:.2f}{xml_str} | — | — | — | — | {b_str} |"
                )
                continue
            for hoja in arch.hojas:
                # Une banderas del archivo + banderas de la pestaña sin duplicar las repetidas.
                todas_banderas = list(arch.banderas) + [b for b in hoja.banderas if b not in arch.banderas]
                b_str = ", ".join(todas_banderas) if todas_banderas else "—"
                dims = f"{hoja.filas_no_vacias}×{hoja.max_col_real}"
                per = ", ".join(hoja.senales_periodicidad) if hoja.senales_periodicidad else "—"
                lineas.append(
                    f"| [{hoja.sheet_id}](#{_anchor_id(hoja.sheet_id)}) | "
                    f"`{_sanitizar_etiqueta(arch.nombre)}` / `{_sanitizar_etiqueta(hoja.nombre)}` | "
                    f"`{hoja.tipo_hoja}` | {arch.tamano_mb:.2f}{xml_str} | {dims} | "
                    f"{_formatear_anios_resumen(hoja)} | {per} | {_formatear_geo_resumen(hoja)} | {b_str} |"
                )

    lineas.extend(
        [
            "",
            "### Leyenda de Estados y Banderas",
            "",
            "*   **Estados de archivo:** `OK`, `UNSUPPORTED_XLS`, `UNSUPPORTED_FORMAT`, `SKIPPED_TOO_LARGE` (`>300 MB` XML o `>100 MB` `sharedStrings.xml`), `READ_ERROR`.",
            "*   **Banderas clave:** `SIZE_GT_30MB` (alerta límite GitHub), `XML_GT_150MB`, `MERGED_CELLS_IN_HEAD` (combinadas en filas 1..15), `FORMULA_NO_CACHE` (`<f>` sin `<v>`), `HIDDEN_SHEET`, `CHARTSHEET`, `SCAN_TRUNCATED_ROW_CAP`, `SCAN_TRUNCATED_EMPTY_STREAK`, `MIXED_CADENCE` (cambio de frecuencia anual), `ROMAN_AMBIGUOUS`, `SUBSET_CANTONAL_3_10` (p. ej. 5 ciudades ENEMDU), `HOMONYM_PROV_CANTON`, `MULTI_PROVINCE_CANTON`, `DPA_LEADING_ZERO_LOST`.",
            "*   **Convenciones de vista previa:** `·` indica celda vacía o continuada por combinación; `↵` indica salto de línea original; las filas se numeran desde `1` según Excel.",
            "",
        ]
    )

    # Fichas por archivo (H3) y pestaña (H4)
    for arch in reporte.archivos:
        lineas.extend(
            [
                f'<a id="{_anchor_id(arch.file_id)}"></a>',
                f"### [{arch.file_id}] {_sanitizar_etiqueta(arch.nombre)}",
                "",
                "| Campo | Valor |",
                "| --- | --- |",
                f"| Ruta relativa (POSIX) | `{arch.ruta_relativa_posix}` |",
                f"| Formato / Estado | `{arch.extension}` · `{arch.estado}` |",
                f"| Tamaño comprimido | `{arch.tamano_mb:.2f} MB` |",
                f"| XML descomprimido / `sharedStrings.xml` | "
                + (
                    f"`{arch.tamano_xml_mb:.2f} MB` / `{arch.tamano_shared_strings_mb:.2f} MB`"
                    if arch.tamano_xml_mb is not None and arch.tamano_shared_strings_mb is not None
                    else "N/A"
                )
                + " |",
                f"| Banderas de archivo | `{', '.join(arch.banderas) if arch.banderas else 'Ninguna'}` |",
                f"| Pestañas | `{len(arch.hojas)}` |",
                f"| Tiempo de auditoría | `{arch.tiempo_seg:.2f} s` |",
                f"| Nota diagnóstica | {_sanitizar_etiqueta(arch.nota_diagnostica)} |",
                "",
            ]
        )

        if arch.hojas:
            lineas.extend(
                [
                    "| # | ID | Pestaña | Visibilidad | Tipo | Dim. declarada | Filas no vacías × Max col | Combinadas | Fórmulas sin caché |",
                    "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
                ]
            )
            for idx_h, h in enumerate(arch.hojas, start=1):
                m_cnt = h.meta_xml.num_merge_cells if h.meta_xml else 0
                f_cnt = h.meta_xml.formulas_sin_cache if h.meta_xml else 0
                lineas.append(
                    f"| {idx_h} | [{h.sheet_id}](#{_anchor_id(h.sheet_id)}) | "
                    f"`{_sanitizar_etiqueta(h.nombre)}` | `{h.sheet_state}` | `{h.tipo_hoja}` | "
                    f"`{h.dim_declarada}` | `{h.filas_no_vacias}×{h.max_col_real}` | `{m_cnt}` | `{f_cnt}` |"
                )
            lineas.append("")

        for h in arch.hojas:
            merges_txt = "0"
            f_sin_cache_txt = "0"
            if h.meta_xml is not None:
                if h.meta_xml.merges_en_head:
                    merges_txt = (
                        f"{h.meta_xml.num_merge_cells} (en filas 1–15: "
                        + ", ".join(f"`{r}`" for r in h.meta_xml.merges_en_head)
                        + ")"
                    )
                else:
                    merges_txt = str(h.meta_xml.num_merge_cells)
                f_sin_cache_txt = str(h.meta_xml.formulas_sin_cache)

            anios_txt = (
                f"`{h.anios_detectados[0]}–{h.anios_detectados[-1]}` "
                f"({len(h.anios_detectados)} años; faltantes 2010–2023: "
                + (", ".join(str(a) for a in h.faltantes_2010_2023) if h.faltantes_2010_2023 else "ninguno")
                + f"; 2024 presente: `{'sí' if h.tiene_2024 else 'no'}`)"
                if h.anios_detectados
                else "Ninguno"
            )
            cadencia_txt = (
                ", ".join(f"`{a}:{c}`" for a, c in h.cadencia_por_anio)
                if h.cadencia_por_anio
                else "No observada"
            )
            per_txt = (
                f"{', '.join(f'`{s}`' for s in h.senales_periodicidad)} · Cadencia/año: {cadencia_txt}"
                if h.senales_periodicidad
                else f"No detectada · Cadencia/año: {cadencia_txt}"
            )
            geo_txt = (
                f"Nacional=`{'sí' if h.mencion_nacional else 'no'}`, "
                f"Provincias=`{h.coincidencias_prov}/24`, "
                f"Cantones(nombre)=`{h.coincidencias_canton_nombre}`, "
                f"Códigos DPA cantón=`{h.coincidencias_dpa_canton}/221`, "
                f"Ex-ZND=`{h.coincidencias_ex_znd}/3`"
            )

            lineas.extend(
                [
                    f'<a id="{_anchor_id(h.sheet_id)}"></a>',
                    f"#### [{h.sheet_id}] {_sanitizar_etiqueta(h.nombre)}",
                    "",
                    "| Diagnóstico | Valor |",
                    "| --- | --- |",
                    f"| Tipo / Visibilidad | `{h.tipo_hoja}` · `{h.sheet_state}` |",
                    (
                        f"| Dimensiones | Declarada: `{h.dim_declarada}` · Reales: `{h.filas_no_vacias}` filas no vacías "
                        f"(última fila `{h.ultima_fila_no_vacia}`), `{h.max_col_real}` cols · Escaneadas: `{h.filas_escaneadas}` |"
                    ),
                    f"| Celdas combinadas / Fórmulas sin caché | Combinadas: {merges_txt} · Sin caché: `{f_sin_cache_txt}` |",
                    f"| Años (2000–2035) y cobertura | {anios_txt} |",
                    f"| Evidencia años | {_formatear_evidencias(h.evidencia_anios)} |",
                    f"| Señales de periodicidad | {per_txt} |",
                    f"| Evidencia periodicidad | {_formatear_evidencias(h.evidencia_periodicidad)} |",
                    f"| Coincidencias territoriales (INEC) | {geo_txt} |",
                    f"| Muestras territoriales (máx. 8) | {_formatear_evidencias(h.evidencia_geo)} |",
                    f"| Banderas | `{', '.join(h.banderas) if h.banderas else 'Ninguna'}` |",
                ]
            )
            if h.error_hoja:
                lineas.append(f"| Error de lectura en hoja | `{_sanitizar_etiqueta(h.error_hoja)}` |")
            lineas.append("")

            if h.head_rows or h.tail_rows:
                max_c = max(1, min(h.max_col_real, MAX_COLS_PREVIEW))
                if h.filas_no_vacias <= MAX_FILAS_HEAD + MAX_FILAS_TAIL:
                    # Unir sin duplicar filas cuando hay <= 20 filas no vacías
                    # Usamos un diccionario indexado por `fila_excel` para fusionar `head_rows` y `tail_rows` sin repetir filas.
                    vistas: dict[int, FilaPreview] = {f.fila_excel: f for f in h.head_rows}
                    for f in h.tail_rows:
                        vistas[f.fila_excel] = f
                    unicas = tuple(vistas[k] for k in sorted(vistas))
                    lineas.extend(
                        [
                            f"<details><summary>Vista previa completa ({len(unicas)} filas no vacías, cols A..{get_column_letter(max_c)})</summary>",
                            "",
                            # El asterisco `*` desempaqueta la lista devuelta para insertarla elemento a elemento aquí.
                            *_renderizar_tabla_preview(unicas, max_c),
                            "",
                            "</details>",
                            "",
                        ]
                    )
                else:
                    lineas.extend(
                        [
                            (
                                f"<details><summary>Vista previa: primeras {len(h.head_rows)} y últimas {len(h.tail_rows)} "
                                f"de {h.filas_no_vacias} filas no vacías (cols A..{get_column_letter(max_c)})</summary>"
                            ),
                            "",
                            f"**Primeras {len(h.head_rows)} filas no vacías**",
                            "",
                            *_renderizar_tabla_preview(h.head_rows, max_c),
                            "",
                            f"**Últimas {len(h.tail_rows)} filas no vacías**",
                            "",
                            *_renderizar_tabla_preview(h.tail_rows, max_c),
                            "",
                            "</details>",
                            "",
                        ]
                    )

    return "\n".join(lineas).rstrip() + "\n"


def escribir_reporte_markdown(reporte: AuditReport, ruta_salida: Path) -> Path:
    """Crea las carpetas necesarias si no existen y guarda físicamente en el disco duro el
    reporte final en formato Markdown (`.md`) usando codificación UTF-8 (el estándar universal
    de texto que soporta tildes, `ñ` y símbolos como `·` o `↵` sin dañarlos).

    Devuelve la misma ruta (`Path`) donde quedó guardado el archivo para confirmar dónde se escribió.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `escribir_reporte_markdown(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `reporte`: (`AuditReport`, devuelto por `ejecutar_auditoria`) toda la auditoría en memoria RAM.
    # - `ruta_salida`: (`Path`, viene de `DEFAULT_OUTPUT_MD` o del argumento que pasó el usuario)
    #   ruta completa donde queremos crear el archivo final (ej. `Path("docs/auditoria_exogenas.md")`).
    # - `ruta_salida.parent`: (`parent` = padre) la carpeta que contiene al archivo (ej. `Path("docs")`).
    # - `contenido`: (`str`) el texto gigante en formato Markdown devuelto por `renderizar_markdown(reporte)`.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. LO QUE ENTRA:
    #      - `reporte`     = AuditReport(total_descubiertos=1, archivos=(FileAudit("F01", ...),))
    #      - `ruta_salida` = Path("reportes/2026/auditoria.md")  *(supongamos que la carpeta `2026` no existe)*.
    #
    #   2. QUÉ HACE PASO A PASO:
    #      - `ruta_salida.parent.mkdir(parents=True, exist_ok=True)` -> crea automáticamente las carpetas
    #        `reportes/` y `reportes/2026/` sin dar error si alguna ya existía.
    #      - `contenido = renderizar_markdown(reporte)` -> arma todo el texto `.md` en memoria RAM.
    #      - `ruta_salida.write_text(...)` -> crea (o sobrescribe si ya existía) el archivo `auditoria.md`
    #        en disco con todo ese texto en formato UTF-8 y saltos de línea limpios (`\n`).
    #
    #   3. LO QUE DEVUELVE (`Path`) Y LOGRA EN DISCO:
    #      - En tu PC: aparece físicamente el archivo `reportes/2026/auditoria.md` listo para abrir.
    #      - En Python: devuelve `Path("reportes/2026/auditoria.md")`.
    # ==============================================================================



    # `parents=True` crea todas las carpetas intermedias si faltan; `exist_ok=True` no falla si ya existen.
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    contenido = renderizar_markdown(reporte)
    # `newline="\n"` fuerza saltos de línea UNIX uniformes incluso ejecutando desde Windows.
    ruta_salida.write_text(contenido, encoding="utf-8", newline="\n")
    return ruta_salida


def renderizar_resumen_consola(reporte: AuditReport) -> str:
    """Genera un resumen compacto y alineado en texto plano ASCII (el alfabeto básico de inglés
    sin tildes, sin `ñ` y sin símbolos raros) para imprimirlo de forma segura en la terminal de
    Windows (PowerShell / CMD) sin que se corte en líneas feas ni lance errores de codificación.

    ¿Por qué existe si ya tenemos el reporte `.md`?
    Porque al terminar de correr el script, quieres ver de un vistazo rápido en pantalla cuántos
    archivos salieron `OK`, cuáles fallaron y dónde quedó guardado el archivo `.md` completo.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `renderizar_resumen_consola(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `reporte`: (`AuditReport`, devuelto por `ejecutar_auditoria`) toda la auditoría en memoria RAM.
    # - `conteos`: (`dict[str, int]`) diccionario contador que agrupa cuántos archivos quedaron en cada
    #   estado (ej. `{"OK": 5, "READ_ERROR": 1}`).
    # - `sep`: (`sep` = separador) una línea de 96 signos igual (`====...====`) para enmarcar el cuadro.
    # - `lineas`: (`list[str]`) lista donde se van apilando todos los renglones de la tabla de consola.
    # - `triaje`: (`list[str]`) lista de incidencias críticas (archivos con error, bloqueados o con
    #   banderas de alerta) que se imprime al final como lista de "qué revisar primero" (máximo 20).
    # - `arch` / `h`: variables de bucle para cada archivo (`FileAudit`) y cada pestaña (`SheetAudit`).
    # - `nom`: nombre del archivo recortado a máximo 38 letras (si es más largo, corta a 35 y agrega `"..."`)
    #   para que las columnas verticales `|` de la tabla no se descuadren.
    # - `hojas_con_banderas`: cuántas pestañas dentro de ese archivo tuvieron alguna bandera o error.
    # - `alertas_arch` / `alerta_str`: lista y texto final de alertas de ese archivo para la última columna.
    # - `unidecode`: librería externa que convierte letras con tilde o `ñ` a su versión simple ASCII
    #   (ej. `"Año_Básico"` -> `"Ano_Basico"`).
    # - `texto`: el bloque final ya unido con saltos de línea `\n` y pasado por `unidecode`.
    #
    # EJEMPLO DE EJECUCIÓN (un `AuditReport` con 2 archivos: 1 sano y 1 `.xls` no soportado):
    #   1. LO QUE ENTRA (`reporte`):
    #      - `F01`: `"empleo_2024.xlsx"`, 1.50 MB, `estado="OK"`, 2 hojas (1 hoja con banderas).
    #      - `F02`: `"censo_añejo.xls"`,  0.80 MB, `estado="UNSUPPORTED_XLS"`, 0 hojas.
    #
    #   2. QUÉ HACE PASO A PASO:
    #      - Cuenta estados -> `conteos = {"OK": 1, "UNSUPPORTED_XLS": 1}`.
    #      - Dibuja el encabezado con el inventario total y la cabecera de columnas alineadas.
    #      - Fila F01 -> `"F01  | empleo_2024.xlsx                       |   1.50 | OK                |     2 | 1 hoja(s) con flags"`
    #      - Fila F02 -> `"F02  | censo_añejo.xls                        |   0.80 | UNSUPPORTED_XLS   |     0 | -"`
    #        * Como F02 no es `"OK"`, lo agrega a `triaje`.
    #      - Al final, `unidecode` cambia `"censo_añejo.xls"` -> `"censo_anejo.xls"` y cualquier símbolo
    #        raro que quede se reemplaza por `?`.
    #
    #   3. LO QUE DEVUELVE (`str`):
    #      Un solo texto de varias líneas, 100% ASCII y perfectamente alineado, listo para hacer `print(...)`.
    # ==============================================================================
    
    conteos: dict[str, int] = {}
    for arch in reporte.archivos:
        conteos[arch.estado] = conteos.get(arch.estado, 0) + 1

    sep = "=" * 96
    lineas = [
        sep,
        "AUDITORIA DE FUENTES EXOGENAS EXCEL (SOLO LECTURA)",
        sep,
        f"Directorio : {reporte.input_dir_posix}",
        f"Catalogo   : {reporte.catalogo_nota}",
        (
            f"Inventario : total={reporte.total_descubiertos} | "
            f"OK={conteos.get('OK', 0)} | UNSUPPORTED_XLS={conteos.get('UNSUPPORTED_XLS', 0)} | "
            f"UNSUPPORTED_FORMAT={conteos.get('UNSUPPORTED_FORMAT', 0)} | "
            f"SKIPPED_TOO_LARGE={conteos.get('SKIPPED_TOO_LARGE', 0)} | "
            f"READ_ERROR={conteos.get('READ_ERROR', 0)} | "
            f"temp={reporte.temporales_office} | otros={reporte.otros_no_excel}"
        ),
        "-" * 96,
        f"{'ID':<4} | {'Archivo':<38} | {'MB':>6} | {'Estado':<17} | {'Hojas':>5} | {'Alertas'}",
        "-" * 96,
    ]

    triaje: list[str] = []
    for arch in reporte.archivos:
        nom = arch.nombre if len(arch.nombre) <= 38 else arch.nombre[:35] + "..."
        alertas_arch = list(arch.banderas)
        hojas_con_banderas = sum(1 for h in arch.hojas if h.banderas or h.error_hoja)
        if hojas_con_banderas:
            alertas_arch.append(f"{hojas_con_banderas} hoja(s) con flags")
        alerta_str = ", ".join(alertas_arch) if alertas_arch else "-"
        lineas.append(
            f"{arch.file_id:<4} | {nom:<38} | {arch.tamano_mb:>6.2f} | "
            f"{arch.estado:<17} | {len(arch.hojas):>5} | {alerta_str}"
        )
        if arch.estado != "OK" or arch.banderas:
            triaje.append(f"- [{arch.file_id}] {arch.nombre}: {arch.estado} ({arch.nota_diagnostica})")
        for h in arch.hojas:
            if h.error_hoja:
                triaje.append(f"- [{h.sheet_id}] {h.nombre}: ERROR ({h.error_hoja})")

    lineas.append("-" * 96)
    if triaje:
        lineas.append("Triaje de incidencias:")
        lineas.extend(triaje[:20])
        if len(triaje) > 20:
            lineas.append(f"... (+{len(triaje) - 20} incidencias adicionales en el reporte Markdown)")
    else:
        lineas.append("[OK] Sin errores de lectura ni archivos bloqueados/no soportados.")

    lineas.append(f"Reporte MD : {reporte.output_md_posix}")
    lineas.append(sep)
    # Importación local: convierte tildes a ASCII y reemplaza caracteres raros por `?` para no
    # provocar `UnicodeEncodeError` en terminales Windows antiguas (codificación `cp1252`).
    from unidecode import unidecode

    texto = unidecode("\n".join(lineas))
    return texto.encode("ascii", errors="replace").decode("ascii")


# ── CLI y punto de entrada ──


def construir_parser_cli() -> argparse.ArgumentParser:
    """Construye el "menú de opciones" (parser de argumentos) para ejecutar este script desde
    la terminal (CLI = Command-Line Interface / Interfaz de Línea de Comandos).

    ¿Para qué sirve?
    Permite que, al correr el script desde PowerShell/CMD, puedas cambiar la carpeta de entrada,
    la ruta del reporte `.md` o filtrar archivos con un comodín sin tener que modificar el código.
    Además, crea automáticamente el comando de ayuda `--help`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `construir_parser_cli(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `argparse`: (`arg` = argumento + `parse` = analizar/interpretar) librería estándar de Python
    #   que lee las opciones que el usuario escribe en la terminal.
    # - `parser`: el objeto `ArgumentParser` que guarda las reglas de qué opciones existen, de qué
    #   tipo son y cuál es su valor por defecto si el usuario no escribe nada.
    # - `prog`: (`program` = programa) el nombre de comando que se muestra en la pantalla de ayuda `--help`.
    # - `--input-dir`: opción para elegir otra carpeta con Excels (si no la pones, usa `DEFAULT_INPUT_DIR`).
    # - `--output`: opción para elegir dónde guardar el `.md` (si no la pones, usa `DEFAULT_OUTPUT_MD`).
    # - `--glob`: opción para filtrar solo ciertos archivos (ej. `"*Empleo*.xlsx"`).
    # - `dest="patron_glob"`: (`dest` = destination/destino) le dice a Python que, aunque el usuario
    #   escriba `--glob` en la terminal, adentro del código ese valor se guarde en `args.patron_glob`.
    # - `type=Path`: convierte automáticamente el texto que escribió el usuario en un objeto `Path`.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. LO QUE ENTRA:
    #      Nada (no recibe parámetros).
    #
    #   2. LO QUE DEVUELVE (`argparse.ArgumentParser`):
    #      Un objeto `parser` ya configurado con esas 3 opciones, listo para que `main()` lo use así:
    #      - Si en la terminal escribes:
    #          `python -m src.eda_espaciotemporal.auditar_exogenas --glob "*Empleo*.xlsx"`
    #      - El `parser` te entregará:
    #          `args.input_dir   = DEFAULT_INPUT_DIR` (valor por defecto)
    #          `args.output      = DEFAULT_OUTPUT_MD` (valor por defecto)
    #          `args.patron_glob = "*Empleo*.xlsx"`   (lo que escribiste tú)
    # ==============================================================================


    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.auditar_exogenas",
        description=(
            "Audita en modo solo lectura libros .xlsx institucionales y genera un reporte "
            "factual en Markdown para diseñar los parsers de las Fases 6 y 7."
        ),
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=DEFAULT_INPUT_DIR,
        help=f"Carpeta con archivos Excel a auditar (defecto: {DEFAULT_INPUT_DIR.relative_to(PROJECT_ROOT).as_posix()}).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_MD,
        help=f"Ruta del reporte Markdown de salida (defecto: {DEFAULT_OUTPUT_MD.relative_to(PROJECT_ROOT).as_posix()}).",
    )
    parser.add_argument(
        "--glob",
        dest="patron_glob",
        type=str,
        default=None,
        help="Patrón fnmatch opcional sobre nombre o ruta relativa POSIX (ej. '*Empleo*.xlsx').",
    )
    return parser


# ¿Por qué `main` recibe `argv: list[str] | None = None`?
#   En uso normal desde consola viene en `None` y `argparse` lee los argumentos reales de la terminal.
#   Pero en los tests automatizados permite simular comandos (`main(["--glob", "*.xlsx"])`) sin tocar `sys.argv`.
def main(argv: list[str] | None = None) -> int:
    """Punto de entrada principal del script cuando se ejecuta desde la terminal (CLI = Interfaz
    de Línea de Comandos). Conecta todo el flujo de principio a fin:
    1. Lee las opciones que escribiste en la terminal (`construir_parser_cli`).
    2. Audita la carpeta en memoria (`ejecutar_auditoria`).
    3. Guarda el archivo `.md` en disco (`escribir_reporte_markdown`).
    4. Imprime el resumen corto en pantalla (`renderizar_resumen_consola`).
    5. Devuelve un "código de salida" numérico al sistema operativo (convención universal de
       programas de consola):
       - `0` = Todo terminó bien.
       - `1` = Error fatal (ej. la carpeta de entrada no existe o no se pudo escribir el `.md`).
       - `2` = Terminó y guardó el `.md`, pero al menos un Excel falló al leerse o era muy grande.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `main(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `argv`: (`arg` = argumentos + `v` = vector/lista; por defecto `None`) lista opcional de textos
    #   que simula lo que escribirías en la terminal. Si es `None`, lee los comandos reales de tu consola.
    # - `parser`: el menú de opciones devuelto por `construir_parser_cli()`.
    # - `args`: objeto con las opciones ya leídas (`args.input_dir`, `args.output`, `args.patron_glob`).
    # - `SystemExit`: excepción especial que lanza `argparse` para detener el programa cuando pides
    #   `--help` (código `0`) o cuando escribes una opción inventada que no existe (código `2`).
    # - `reporte`: el objeto `AuditReport` completo devuelto por `ejecutar_auditoria(...)`.
    # - `sys.stderr`: (`standard error` = canal estándar de errores) salida especial de la terminal
    #   separada del texto normal, usada para que los mensajes de error se distingan claramente.
    # - `tiene_degradados`: (`bool`) es `True` si algún archivo terminó en `"READ_ERROR"` o
    #   `"SKIPPED_TOO_LARGE"`, aunque el resto de archivos sí se haya auditado bien.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   CASO A — Ejecución normal exitosa:
    #     1. LO QUE ENTRA:
    #        `argv = ["--glob", "*Empleo*.xlsx"]` (o lo escribiste en PowerShell).
    #     2. QUÉ HACE PASO A PASO:
    #        - `parser.parse_args(argv)` -> lee `args.patron_glob = "*Empleo*.xlsx"` y usa los valores
    #          por defecto para `args.input_dir` y `args.output`.
    #        - `ejecutar_auditoria(...)` -> escanea los Excels que coincidan y arma `reporte` en RAM.
    #        - `escribir_reporte_markdown(reporte, args.output)` -> guarda el archivo `.md` en disco.
    #        - `print(renderizar_resumen_consola(reporte))` -> muestra la tabla resumen en la terminal.
    #        - Revisa `tiene_degradados`: todos los archivos salieron `"OK"` -> `False`.
    #     3. LO QUE DEVUELVE (`int`):
    #        `0` (avisa a Windows/PowerShell que todo salió perfecto).
    #
    #   CASO B — La carpeta que pasaste no existe:
    #     - `ejecutar_auditoria` lanza `FileNotFoundError` -> el `except` imprime `[ERROR] ...`
    #       en `sys.stderr` y devuelve `1` (error fatal).
    #
    #   CASO C — Se auditó la carpeta, pero 1 archivo estaba abierto en Excel (`READ_ERROR`):
    #     - Guarda el `.md` y muestra el resumen en consola igual, pero `tiene_degradados` es `True`
    #       -> devuelve `2` (avisa que hubo incidencias parciales).
    # ==============================================================================
    
    
    parser = construir_parser_cli()
    try:
        args = parser.parse_args(argv)
    # `argparse` lanza `SystemExit` tanto cuando el usuario pide `--help` (código 0) como si escribió mal un parámetro (código 2).
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 1

    try:
        reporte = ejecutar_auditoria(
            input_dir=args.input_dir,
            output_md=args.output,
            patron_glob=args.patron_glob,
        )
        escribir_reporte_markdown(reporte, args.output)
    except (FileNotFoundError, OSError) as exc:
        # `file=sys.stderr` envía el error al canal estándar de errores (buena práctica en herramientas CLI).
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print(renderizar_resumen_consola(reporte))

    tiene_degradados = any(
        arch.estado in ("READ_ERROR", "SKIPPED_TOO_LARGE") for arch in reporte.archivos
    )
    return 2 if tiene_degradados else 0


# -------------------------------------------------------------------------
# ¿QUÉ SIGNIFICA `if __name__ == "__main__":`?
#   • `__name__` es otra variable interna "dunder" de Python.
#   • Si otro módulo importa este archivo (`import auditar_exogenas`), Python
#     pone en `__name__` el nombre del módulo y este bloque NO se ejecuta.
#   • Si tú ejecutas este archivo directamente desde la terminal
#     (`python -m src.eda_espaciotemporal.auditar_exogenas`), Python pone
#     `"__main__"` en `__name__`, entra aquí, llama a `main()` y usa
#     `raise SystemExit(...)` para devolver el código de salida (0, 1 o 2) al sistema.
# -------------------------------------------------------------------------
if __name__ == "__main__":
    raise SystemExit(main())
