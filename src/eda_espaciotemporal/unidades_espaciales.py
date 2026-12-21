"""Construccion de unidades espaciales, poblacion cantonal y tasas de homicidios (Fase 6A).

¿Qué hace este archivo explicado en sencillo?
---------------------------------------------
Imagina que tienes 3 piezas de un rompecabezas que NO encajan solas:
  1. Un mapa digital de los cantones de Ecuador (`nxcantones.shp`, año 2012).
  2. Un Excel del INEC con cuántos habitantes tiene cada cantón desde 2010 hasta 2035.
  3. Nuestra tabla limpia de 38,565 homicidios continentales (2010-2024) de la Fase 5.

Este script actúa como un "ensamblador con control de calidad":
  - Empata los nombres y códigos oficiales de los 221 cantones del país (resolviendo
    nombres repetidos como Bolívar/Olmedo, las 6 diferencias de escritura del Excel y
    el cambio de provincia de La Concordia: antes Esmeraldas `0808`, hoy Santo Domingo `2302`).
  - Fusiona en el mapa las 3 antiguas Zonas No Delimitadas (`Las Golondrinas`,
    `Manga del Cura`, `El Piedrero`) dentro de sus cantones legales para tapar huecos.
  - Calcula las tasas por cada 100,000 habitantes año por año y mes por mes, poniendo
    ceros explícitos donde no hubo homicidios (para no dejar huecos en las gráficas).
  - Revisa 10 reglas matemáticas y geométricas estrictas en memoria RAM ANTES de guardar
    nada en disco: si algo descuadra por un solo número, detiene todo y no sobrescribe
    los archivos previos.
"""

# -------------------------------------------------------------------------
# IMPORTACIONES (las "cajas de herramientas" que traemos para no programar todo de cero)
# -------------------------------------------------------------------------
# `from __future__ import annotations`: los dobles guiones bajos `__` ("dunders",
# abreviatura de "double underscore") indican herramientas internas reservadas de Python.
# Esta línea hace que las pistas de tipos (ej. `-> ResultadoUnidadesEspaciales`) se lean
# como texto y no den error aunque una clase se defina más abajo en el archivo.
from __future__ import annotations

# ── Librería estándar de Python (ya viene instalada con Python, no requiere `pip install`) ──
import argparse  # `arg` (argumento) + `parse` (analizar): lee las opciones escritas en la terminal (CLI).
import math  # Funciones matemáticas básicas (aquí usamos `math.isnan` y `math.isfinite` para descartar valores infinitos/NaN).
import os  # `os` = Operating System (sistema operativo): lo usamos para `os.getpid()` (ID del proceso) y `os.replace()` (reemplazar archivos de forma segura).
import re  # `re` = Regular Expressions (expresiones regulares): buscador avanzado de patrones de texto (ej. "exactamente 4 dígitos").
import sys  # `sys` = System (sistema Python): sirve para escribir errores en `sys.stderr` (canal de errores) y cerrar el programa con `sys.exit(...)`.
from dataclasses import dataclass  # `@dataclass`: decorador (etiqueta mágica) para crear "cajas de datos" sin escribir código repetitivo.
from pathlib import Path  # `Path` (ruta): maneja rutas de carpetas/archivos de forma segura en Windows (`\`) y Linux (`/`).
from types import MappingProxyType  # Envoltorio que vuelve a un diccionario (`dict`) de SOLO LECTURA (nadie puede modificarlo por accidente mientras corre el script).
from zipfile import BadZipFile  # Error que lanza Python si un `.xlsx` (que por dentro es un `.zip` con XML) está corrupto o no es un ZIP válido.

# ── Librerías de terceros (instaladas en `.venv` desde `requirements.txt`) ──
import geopandas as gpd  # `geo` (mapas) + `pandas` (tablas): maneja tablas que además tienen una columna `geometry` con dibujos/polígonos de mapas (`GeoDataFrame`).
import openpyxl  # `open` + `py` (Python) + `xl` (Excel): lee archivos `.xlsx` fila por fila sin necesidad de tener Microsoft Excel abierto.
import pandas as pd  # La librería reina para trabajar con tablas de datos (`DataFrame`, parecidas a hojas de cálculo en memoria RAM).
import pyarrow as pa  # Motor rápido en C++ que guarda y lee archivos `.parquet` (formato comprimido que recuerda tipos de columnas como fechas y enteros).
from openpyxl.utils.exceptions import InvalidFileException  # Error de `openpyxl` cuando le pasas un archivo que no es un `.xlsx` válido.
from pyogrio.errors import DataSourceError  # `pyogrio` es el motor interno ultrarrápido que usa `geopandas` para leer shapefiles (`.shp`) y GeoPackages (`.gpkg`); este error salta si el archivo falla al abrirse.
from shapely.geometry.base import BaseGeometry  # `shapely` dibuja y opera formas geométricas (puntos, líneas, polígonos); `BaseGeometry` es el tipo genérico de cualquier figura geométrica.
from shapely.ops import unary_union  # `unary_union` (unión unaria): pega varios polígonos separados en una sola figura limpia (como fundir piezas de plastilina).
from shapely.validation import make_valid  # `make_valid` (hacer válido): repara automáticamente polígonos rotos (por ejemplo bordes que se cruzan formando un moño/"bowtie").

# ── Importaciones propias de nuestro proyecto (configuración centralizada) ──
# Traemos rutas y diccionarios ya probados de `src/ingesta/config.py` para no duplicarlos
# ni inventar nombres distintos. Nunca modificamos nada de Fases 1-5 desde aquí.
from src.ingesta.config import (
    ANIO_FIN_POBLACION_INEC,  # Último año del tabulado INEC (`2035`).
    ANIO_FIN_VENTANA_PLAN_FASE6A,  # Corte original del Plan de Tesis (`2023`).
    ANIO_INICIO_ESTUDIO,  # Primer año del análisis (`2010`).
    ANIO_MAXIMO,  # Último año de nuestra base limpia de homicidios (actualmente `2024`).
    ARCHIVO_EXCEL_POBLACION_FASE6A,  # Ruta al Excel de población cantonal INEC (`2010-2035`).
    ARCHIVO_SHAPEFILE_CANTONES,  # Ruta al shapefile oficial del INEC `data/raw/cartografia/nxcantones.shp`.
    CAPA_GPKG_CONTINENTAL_FASE6A,  # Nombre de la capa interna del GeoPackage continental.
    CRS_METRICO_FASE6A,  # Código EPSG métrico WGS84 / UTM Zona 17 Sur (`32717`).
    MAPEO_CARACTERES_CORRUPTOS_SHP,  # Diccionario `{"Ð": "N", "ð": "n"}` que arregla las Ñ dañadas del shapefile (ej. `RUMIÐAHUI` -> `RUMINAHUI`).
    MAPEO_ZONAS_NO_DELIMITADAS_SHP,  # Diccionario legal que dice a qué cantón pertenece cada ex-ZND (`LAS GOLONDRINAS`, `MANGA DEL CURA`, `EL PIEDRERO`).
    NOMBRE_GPKG_CONTINENTAL_FASE6A,  # Nombre de `unidades_cantonales_continental.gpkg`.
    NOMBRE_POBLACION_FASE6A,  # Nombre de `poblacion_cantonal_2010_2035.parquet`.
    NOMBRE_TASAS_ANUAL_FASE6A,  # Nombre de `tasas_homicidios_cantonal_anual.parquet`.
    NOMBRE_TASAS_MENSUAL_FASE6A,  # Nombre de `tasas_homicidios_cantonal_mensual.parquet`.
    PROCESSED_FASE6A_DIR,  # Carpeta `data/processed/fase6a/` donde se guardan los artefactos de Fase 6A.
    PROJECT_ROOT,  # Carpeta raíz del proyecto (`tesis-homicidios-2026/`), útil para no mostrar rutas personales como `C:\Users\...`.
    PROVINCIA_INSULAR,  # Texto constante `"GALAPAGOS"`, usado para separar el territorio insular del continental.
    SALIDA_PARQUET_FINAL,  # Ruta al archivo `data/processed/homi_final.parquet` (38,565 homicidios continentales).
    SALIDA_REPORTE_POBLACION_TASAS,  # Ruta `reports/eda/verificacion_poblacion_tasas.md`.
)
from src.utils.texto import normalizar_texto  # Función de Fase 2: quita tildes, pasa `Ñ` -> `N` y convierte texto a MAYÚSCULAS limpias.

# -------------------------------------------------------------------------
# CONSTANTES DE CONFIGURACIÓN (en MAYÚSCULAS por convención: valores fijos del módulo)
# -------------------------------------------------------------------------
# Rutas por defecto (DEFAULT = "valor por omisión", centralizadas en `src/ingesta/config.py`).
DEFAULT_EXCEL_PATH = ARCHIVO_EXCEL_POBLACION_FASE6A
DEFAULT_HOMI_PATH = SALIDA_PARQUET_FINAL  # `data/processed/homi_final.parquet`
DEFAULT_SHP_PATH = ARCHIVO_SHAPEFILE_CANTONES  # `data/raw/cartografia/nxcantones.shp`
DEFAULT_OUTPUT_DIR = PROCESSED_FASE6A_DIR  # Carpeta donde se guardarán los 4 artefactos de Fase 6A.
DEFAULT_REPORT_PATH = SALIDA_REPORTE_POBLACION_TASAS  # Reporte Markdown de verificación.

# Nombres exactos de los 4 archivos que crearemos dentro de `DEFAULT_OUTPUT_DIR`:
ARCHIVO_POBLACION = NOMBRE_POBLACION_FASE6A
ARCHIVO_TASAS_ANUAL = NOMBRE_TASAS_ANUAL_FASE6A
ARCHIVO_TASAS_MENSUAL = NOMBRE_TASAS_MENSUAL_FASE6A
ARCHIVO_GPKG_CONTINENTAL = NOMBRE_GPKG_CONTINENTAL_FASE6A  # `.gpkg` = GeoPackage (mapa moderno en un solo archivo SQLite).
CAPA_GPKG_CONTINENTAL = CAPA_GPKG_CONTINENTAL_FASE6A  # Nombre interno de la capa ("layer") dentro del archivo `.gpkg` (como el nombre de una pestaña en Excel).

# Fronteras temporales del estudio (años):
ANIO_INICIO_POBLACION = ANIO_INICIO_ESTUDIO  # Primer año del tabulado INEC y de la base de homicidios.
ANIO_FIN_POBLACION = ANIO_FIN_POBLACION_INEC  # Último año proyectado en el Excel del INEC (2010..2035 = 26 años).
ANIO_FIN_ESTIMACION = 2022  # Hasta 2022 el INEC llama a la población `"estimacion"`; desde 2023 en adelante la llama `"proyeccion"`.
ANIO_FIN_VENTANA_PLAN = ANIO_FIN_VENTANA_PLAN_FASE6A  # Corte original del Plan de Tesis (`2010–2023`); el año `2024` se etiqueta como `"extension_2024"`.
ANIO_FIN_TASAS = ANIO_MAXIMO  # Viene de `config.py` (`2024`): último año para calcular tasas de homicidios (`2010..2024` = 15 años).

# Códigos DPA (División Político-Administrativa oficial del INEC) y sistema de coordenadas:
DPA_PROVIN_GALAPAGOS = "20"  # Código oficial de 2 dígitos de la provincia insular de Galápagos.
DPA_PROVIN_ZND = "90"  # Código histórico usado en el shapefile 2012 para las 3 antiguas Zonas No Delimitadas (`ex-ZND`).
# `EPSG:32717` = Sistema de Referencia de Coordenadas (CRS) WGS84 / UTM Zona 17 Sur.
# A diferencia de `EPSG:4326` (grados de latitud/longitud), `32717` mide distancias y áreas
# en METROS reales sobre Ecuador continental, indispensable para mapas y estadística espacial exacta.
EPSG_SALIDA = CRS_METRICO_FASE6A

# Conteos oficiales de Ecuador (invariantes = "números sagrados" que SIEMPRE deben cuadrar):
NUM_PROVINCIAS_ESPERADAS = 24  # 23 provincias continentales + 1 insular (Galápagos).
NUM_CANTONES_TOTALES = 221  # Total oficial de cantones de Ecuador según INEC.
NUM_CANTONES_CONTINENTALES = 218  # Los 221 cantones menos los 3 de Galápagos.
NUM_CANTONES_GALAPAGOS = 3  # San Cristóbal, Isabela y Santa Cruz.
# `1e-9` en notación científica significa `0.000000001` (una milmillonésima).
# Al sumar 12 números decimales (`float64`) en computadora puede existir un error diminuto de
# redondeo binario (ej. `5.68e-14`); esta constante fija el margen máximo aceptable de diferencia
# entre la suma de las 12 tasas mensuales y la tasa anual.
TOLERANCIA_ADITIVA_TASAS = 1e-9

# Contratos cerrados de columnas (tuplas inmutables: fijan el orden y nombre exacto de cada tabla):
# El asterisco `*COLUMNAS_TERRITORIALES` "desempaqueta" (pega una por una) esas 7 columnas al inicio de las otras tuplas.
COLUMNAS_TERRITORIALES = (
    "dpa_provin",  # Código provincial oficial de 2 dígitos (ej. `"17"` para Pichincha).
    "dpa_canton",  # Código cantonal vigente de 4 dígitos (ej. `"1701"` para Quito; `"2302"` para La Concordia).
    "dpa_canton_shp",  # Código original tal como figura en `nxcantones.shp` 2012 (`"0808"` en La Concordia; igual a `dpa_canton` en el resto).
    "provincia",  # Nombre de provincia normalizado en MAYÚSCULAS sin tildes (para cruces exactos).
    "canton",  # Nombre de cantón normalizado en MAYÚSCULAS sin tildes (para cruces exactos).
    "provincia_etiqueta",  # Nombre bonito con tildes tal como viene en el Excel (ej. `"Manabí"`, para gráficas y mapas).
    "canton_etiqueta",  # Nombre bonito del cantón con tildes desde el Excel (ej. `"Cañar"`).
)
# El GeoPackage (`.gpkg`) lleva SOLO 3 columnas (esquema liviano) para que al cruzarlo con las tablas
# de tasas por `dpa_canton` no se dupliquen columnas con sufijos molestos como `provincia_x` / `provincia_y`.
COLUMNAS_GPKG = ("dpa_canton", "dpa_canton_shp", "geometry")
COLUMNAS_POBLACION = (
    *COLUMNAS_TERRITORIALES,
    "anio",
    "poblacion",
    "tipo_serie_poblacion",
    "es_galapagos",
)
COLUMNAS_TASAS_ANUAL = (
    *COLUMNAS_TERRITORIALES,
    "anio",
    "homicidios",
    "poblacion",
    "tasa_anual_100k",
    "tipo_serie_poblacion",
    "ventana_tesis",
)
COLUMNAS_TASAS_MENSUAL = (
    *COLUMNAS_TERRITORIALES,
    "anio",
    "mes",
    "periodo",
    "homicidios",
    "poblacion",
    "tasa_mensual_no_anualizada_100k",
    "tipo_serie_poblacion",
    "ventana_tesis",
)

# `MappingProxyType({...})` crea un diccionario "con candado" (solo lectura): traduce el nombre del mes
# en español (tal como viene en `homi_final.parquet`) al número de mes (`1` a `12`).
MESES_ES_A_INT: MappingProxyType[str, int] = MappingProxyType(
    {
        "ENERO": 1,
        "FEBRERO": 2,
        "MARZO": 3,
        "ABRIL": 4,
        "MAYO": 5,
        "JUNIO": 6,
        "JULIO": 7,
        "AGOSTO": 8,
        "SEPTIEMBRE": 9,
        "OCTUBRE": 10,
        "NOVIEMBRE": 11,
        "DICIEMBRE": 12,
    }
)

# Regla oficial de "puente" para el cantón La Concordia:
# En el shapefile de 2012 La Concordia aún tenía código `"0808"` (provincia Esmeraldas `"08"`),
# pero tras la consulta popular pasó a Santo Domingo de los Tsáchilas (`"23"`, cantón `"2302"`).
# Este puente actualiza el código y nombre vigentes sin perder el código antiguo (`dpa_canton_shp`).
PUENTE_LA_CONCORDIA: MappingProxyType[str, str] = MappingProxyType(
    {
        "dpa_canton_shp": "0808",
        "dpa_canton": "2302",
        "dpa_provin": "23",
        "provincia": "SANTO DOMINGO DE LOS TSACHILAS",
        "canton": "LA CONCORDIA",
    }
)

# Diccionario cerrado de las EXACTAMENTE 6 diferencias de escritura entre el Excel INEC 2024
# y nuestro catálogo canónico (`nxcantones.shp` / `homi_final.parquet`).
# La llave es una tupla `(provincia, nombre_en_excel)` para evitar ambigüedades; el valor es el nombre oficial canónico.
# No usamos "búsqueda aproximada" (fuzzy matching) para que ningún error de escritura pase silenciosamente.
ALIAS_CANTONES_EXCEL: MappingProxyType[tuple[str, str], str] = MappingProxyType(
    {
        ("GUAYAS", "ALFREDO BAQUERIZO MORENO (JUJAN)"): "ALFREDO BAQUERIZO MORENO",
        ("GUAYAS", "CORONEL MARCELINO MARIDUENA"): "CRNEL. MARCELINO MARIDUENA",
        ("GUAYAS", "EL EMPALME"): "EMPALME",
        ("GUAYAS", "GENERAL ANTONIO ELIZALDE"): "GNRAL. ANTONIO ELIZALDE",
        ("ORELLANA", "FRANCISCO DE ORELLANA"): "ORELLANA",
        ("PICHINCHA", "DISTRITO METROPOLITANO DE QUITO"): "QUITO",
    }
)

# Expresiones regulares (regex) precompiladas con `re.compile(...)` para mayor velocidad:
# - `r"\s+"`: encuentra uno o más espacios en blanco seguidos (espacios, tabulaciones, saltos de línea).
# - `r"^\d{2}$"`: `^` = inicio del texto, `\d{2}` = exactamente 2 dígitos (0-9), `$` = fin del texto (ej. `"09"` pasa, `"9"` o `"09A"` fallan).
# - `r"^\d{4}$"`: exactamente 4 dígitos de inicio a fin (ej. `"1701"` pasa, `"170"` falla).
_PATRON_ESPACIOS = re.compile(r"\s+")
_PATRON_DPA_PROVIN = re.compile(r"^\d{2}$")
_PATRON_DPA_CANTON = re.compile(r"^\d{4}$")


# -------------------------------------------------------------------------
# CLASES / "CAJAS DE DATOS" (`@dataclass(frozen=True)`)
# -------------------------------------------------------------------------
# Una `class` (clase) es como un plano de arquitectura o molde para construir objetos/instancias.
# `@dataclass` hace que Python escriba automáticamente el constructor (`__init__`) a partir de los campos.
# `frozen=True` ("congelado") pone un candado a la caja: una vez creada, nadie puede cambiar sus valores.


@dataclass(frozen=True)
class ResumenValidacion:
    """Caja inmutable (de solo lectura) que resume las pruebas de control de calidad
    aprobadas por la Etapa 3 (`_validar_invariantes_cruzados`).

    ¿Para qué sirve?
    En lugar de devolver 8 variables sueltas difíciles de recordar, empaqueta todas las cifras
    de auditoría en un solo objeto ordenado para que el generador del reporte Markdown y la
    consola puedan leerlas por nombre (ej. `validacion.total_homicidios`).
    """

    total_homicidios: int  # Total de homicidios verificados (38,565 en los datos reales).
    max_error_aditivo_tasas: float  # Mayor diferencia decimal observada entre suma de 12 meses y tasa anual (debe ser <= 1e-9).
    cantones_sin_homicidios: tuple[str, ...]  # Tupla ordenada de cantones continentales con 0 eventos en 2010-2024 (ej. `"0110 - AZUAY / ONA"`).
    reglas_excel_aplicadas: tuple[tuple[str, str, str], ...]  # Registro de las 6 reglas de `ALIAS_CANTONES_EXCEL` usadas: `(provincia, excel, canonico)`.
    ex_znd_disueltas: tuple[tuple[str, str, str], ...]  # Registro de las 3 ex-ZND fusionadas: `(codigo_90xx, nombre_znd, dpa_destino)`.
    geometrias_reparadas_entrada: int  # Cuántos polígonos inválidos traía el shapefile al entrar (1 en `nxcantones.shp`).
    geometrias_reparadas_post_dissolve: int  # Cuántos polígonos necesitaron reparación tras unir las ex-ZND (0 en los datos reales).
    homicidios_la_concordia: int  # Cuántos homicidios quedaron conciliados bajo el puente La Concordia (`2302`, 193 en datos reales).


@dataclass(frozen=True)
class ResultadoUnidadesEspaciales:
    """Caja inmutable que agrupa TODOS los productos finales generados en memoria RAM
    por `ejecutar_pipeline(...)` antes (y después) de guardarlos en disco.

    ¿Por qué empaquetarlo todo aquí?
    Permite que tanto el script de consola (`main`) como otros programas o tests en Python
    reciban las 4 tablas/mapas, el resumen de auditoría y el texto Markdown ya listos
    en una sola respuesta limpia.
    """

    df_poblacion: pd.DataFrame  # Tabla (`DataFrame`) de población oficial INEC 2010-2035 (221 cantones x 26 años = 5,746 filas).
    df_tasas_anual: pd.DataFrame  # Panel anual continental balanceado 2010-2024 (218 cantones x 15 años = 3,270 filas).
    df_tasas_mensual: pd.DataFrame  # Panel mensual continental balanceado 2010-2024 (218 cantones x 180 meses = 39,240 filas).
    gdf_continental: gpd.GeoDataFrame  # Mapa vectorial (`GeoDataFrame`) con los 218 polígonos continentales válidos en `EPSG:32717`.
    validacion: ResumenValidacion  # La caja anterior con las métricas de control de calidad.
    reporte_markdown: str  # El texto completo del reporte `.md` listo para escribir en `verificacion_poblacion_tasas.md`.


# -------------------------------------------------------------------------
# UTILIDADES INTERNAS (en Python, un `_` al inicio del nombre avisa que son
# herramientas privadas/auxiliares de apoyo interno de este archivo)
# -------------------------------------------------------------------------


def _limpiar_espacios(valor: object) -> str:
    """Convierte cualquier valor de celda a texto limpio sin espacios basura en los bordes,
    sin espacios invisibles de Excel (`\\xa0`) y sin espacios dobles/triples en medio.

    ¿Por qué hace falta?
    Los archivos de Excel y los shapefiles suelen traer trampas invisibles para el ojo humano:
    un valor nulo (`None` o `NaN`), un espacio "irrompible" copiado desde Word/web (`\\xa0`,
    non-breaking space) o dos espacios juntos (`"EL  ORO"` en vez de `"EL ORO"`). Si no se
    limpian primero, `"EL  ORO" == "EL ORO"` daría `False` y fallaría el cruce de cantones.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_limpiar_espacios(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `valor`: (`object` = cualquier dato de Python: texto, número, `None`, `NaN` de pandas).
    # - `math.isnan(valor)`: (`is` = es + `NaN` = Not a Number / "No es un Número") detecta celdas
    #   numéricas vacías de tipo `float` (decimal).
    # - `pd.isna(valor)`: versión universal de pandas para detectar cualquier vacío (`None`, `NaN`, `pd.NA`, `NaT`).
    # - `"\xa0"`: código hexadecimal del "espacio de no separación" (NBSP), muy común en Excels del INEC.
    # - `_PATRON_ESPACIOS`: constante global regex `re.compile(r"\s+")` definida arriba; `.sub(" ", texto)`
    #   reemplaza cualquier secuencia de espacios/saltos de línea por UN solo espacio normal.
    # - `.strip()`: (`strip` = pelar/recortar) borra espacios sobrantes al principio y al final.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. `_limpiar_espacios(None)`              -> `""` (cadena vacía)
    #   2. `_limpiar_espacios(float("nan"))`      -> `""`
    #   3. `_limpiar_espacios("  El\xa0\xa0Oro ")` -> `"El Oro"`
    #   4. `_limpiar_espacios(1701)`              -> `"1701"`
    # ==============================================================================
    if valor is None:
        return ""
    if isinstance(valor, float) and math.isnan(valor):
        return ""
    if not isinstance(valor, str):
        try:
            if pd.isna(valor):
                return ""
        except (TypeError, ValueError):
            # Algunos objetos complejos (como listas o geometrías) lanzan error en `pd.isna`;
            # si ocurre, lo ignoramos con `pass` y continuamos convirtiendo a texto con `str(...)`.
            pass
    texto = str(valor).replace("\xa0", " ")
    return _PATRON_ESPACIOS.sub(" ", texto).strip()


def _normalizar_clave(valor: object, *, reparar_shp: bool = False) -> str:
    """Transforma un nombre geográfico (provincia o cantón) en una "clave canónica" uniforme
    (MAYÚSCULAS, sin tildes, sin `Ñ`, sin espacios extra) para poder comparar dos fuentes
    distintas sin falsas diferencias ortográficas.

    ¿Qué hace el `*` suelto en los parámetros?
    En Python, poner `*` en la firma obliga a escribir el nombre del parámetro que va después
    (`reparar_shp=True`), evitando confusiones sobre qué significa un `True`/`False` suelto.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_normalizar_clave(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `valor`: dato crudo del nombre de provincia o cantón (viene del Excel, del shapefile o del Parquet).
    # - `reparar_shp`: (`shp` = shapefile; por defecto `False`) si es `True`, antes de normalizar
    #   arregla la corrupción de codificación del shapefile (`Ð` -> `N`).
    # - `MAPEO_CARACTERES_CORRUPTOS_SHP`: constante importada de `src/ingesta/config.py`
    #   (`{"Ð": "N", "ð": "n"}`). Debe aplicarse ANTES de `normalizar_texto()`, porque `unidecode("Ð")`
    #   convertiría la letra islandesa `Ð` en `"D"` (`"RUMIDAHUI"`) en vez de `"N"` (`"RUMINAHUI"`).
    # - `normalizar_texto`: función importada de `src/utils/texto.py` (Fase 2) que quita tildes y pasa a MAYÚSCULAS.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. `_normalizar_clave("  Cañar  ")`                          -> `"CANAR"`
    #   2. `_normalizar_clave("RUMIÐAHUI", reparar_shp=True)`        -> `"RUMINAHUI"`
    #   3. `_normalizar_clave("Santo  Domingo de los Tsáchilas")`    -> `"SANTO DOMINGO DE LOS TSACHILAS"`
    # ==============================================================================
    texto = _limpiar_espacios(valor)
    if not texto:
        return ""
    if reparar_shp:
        for origen, destino in MAPEO_CARACTERES_CORRUPTOS_SHP.items():
            texto = texto.replace(origen, destino)
    return str(normalizar_texto(texto))


def _formatear_ruta_reporte(ruta: Path, base_alterna: Path | None = None) -> str:
    """Convierte una ruta de disco en una ruta relativa limpia con barras `/` (estilo POSIX/Linux)
    para escribirla dentro del reporte Markdown SIN filtrar carpetas privadas de tu PC
    (como `C:\\Users\\usuario\\Documents\\...`).

    ¿Por qué importa esto?
    1. Privacidad y portabilidad: si otro compañero (o el tribunal) corre el script en su laptop,
       el reporte dirá `data/processed/fase6a` y no el nombre de usuario de Windows de quien lo corrió.
    2. Determinismo: las pruebas en `pytest` usan carpetas temporales externas (`tmp_path`);
       al mostrar `<externo>/archivo.xlsx` el reporte sale idéntico byte a byte en cualquier PC.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_formatear_ruta_reporte(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `ruta`: (`Path`) ruta original del archivo o carpeta (puede ser relativa o absoluta).
    # - `base_alterna`: carpeta base opcional; si es `None`, usa `PROJECT_ROOT` (importada de `config.py`).
    # - `.resolve()`: convierte cualquier ruta relativa o con `..` en su dirección física real completa.
    # - `.is_relative_to(base)`: pregunta booleana ("¿esta ruta vive dentro de la carpeta `base`?").
    # - `.as_posix()`: cambia las barras invertidas de Windows `\` por barras universales `/`.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. Dentro del proyecto: `Path("C:/.../tesis-homicidios-2026/data/processed/fase6a")`
    #      -> `"data/processed/fase6a"`
    #   2. Fuera del proyecto (ej. `tmp_path` en tests): `Path("C:/Temp/pytest-1/prueba.xlsx")`
    #      -> `"<externo>/prueba.xlsx"`
    # ==============================================================================
    resuelta = ruta.resolve()
    base = (base_alterna if base_alterna is not None else PROJECT_ROOT).resolve()
    if resuelta.is_relative_to(base):
        return resuelta.relative_to(base).as_posix()
    return f"<externo>/{ruta.name}"


def _extraer_poligonos(geom: BaseGeometry) -> list[BaseGeometry]:
    """Saca recursivamente únicamente las piezas de tipo polígono (`Polygon` o `MultiPolygon`)
    de dentro de una figura geométrica de `shapely`, ignorando puntos o líneas sueltas.

    ¿Por qué hace falta?
    Cuando `make_valid()` repara un polígono roto (con bordes que se cruzan), a veces devuelve
    una "bolsa mezclada" llamada `GeometryCollection` que contiene el polígono reparado MÁS
    un puntito o una rayita sobrante del cruce. Un mapa cantonal solo puede tener polígonos
    (superficies con área), así que esta función actúa como un colador que rescata solo los polígonos.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_extraer_poligonos(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `geom`: (`BaseGeometry` de `shapely`) figura geométrica a revisar.
    # - `geom.is_empty`: `True` si la figura está vacía (sin coordenadas).
    # - `geom.geom_type`: texto con el tipo geométrico (`"Polygon"`, `"MultiPolygon"`, `"LineString"`, `"Point"`, `"GeometryCollection"`).
    # - `geom.geoms`: sub-figuras guardadas dentro de una `GeometryCollection`.
    # - Recursión: la función se llama a sí misma (`_extraer_poligonos(sub)`) por si hay una bolsa dentro de otra bolsa.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   - Entra: `GeometryCollection([Polygon(...), LineString(...), Point(...)])`
    #   - Devuelve: `[Polygon(...)]` (descarta la línea y el punto).
    # ==============================================================================
    if geom.is_empty:
        return []
    if geom.geom_type in {"Polygon", "MultiPolygon"}:
        return [geom]
    if geom.geom_type == "GeometryCollection":
        partes: list[BaseGeometry] = []
        for sub in geom.geoms:
            partes.extend(_extraer_poligonos(sub))
        return partes
    return []


def _asegurar_poligono(geom: BaseGeometry) -> BaseGeometry:
    """Garantiza que una geometría del mapa salga 100% válida, no vacía y estrictamente
    poligonal (`Polygon` o `MultiPolygon`). Si está dañada la repara; si es irrecuperable,
    lanza un error (`ValueError`) para detener el pipeline.

    Analogía sencilla:
    Imagina un taller de revisión vehicular para cada cantón del mapa:
    1. Si no llega carro (`None` o vacío) -> rechaza con error.
    2. Si llega con un choque en el borde (`not geom.is_valid`, ej. auto-intersección) ->
       lo repara con `make_valid(geom)`.
    3. Si la reparación devolvió una bolsa mezclada (`GeometryCollection`) -> cuela solo
       los polígonos con `_extraer_poligonos` y los funde en uno con `unary_union`.
    4. Control final: verifica que salió válido y poligonal; si no, aborta con `ValueError`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_asegurar_poligono(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `geom`: figura original de una fila del shapefile (`gdf.geometry`).
    # - `geom.is_valid`: propiedad booleana de `shapely`/`GEOS`; es `False` si el borde del cantón
    #   se cruza sobre sí mismo (en `nxcantones.shp` existe 1 polígono así).
    # - `make_valid(geom)`: función de `shapely.validation` que corrige cruces topológicos.
    # - `unary_union(poligonos)`: función de `shapely.ops` que une una lista de polígonos en un solo `Polygon`/`MultiPolygon`.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. Entra un polígono válido normal -> lo devuelve tal cual sin tocarlo.
    #   2. Entra un polígono en forma de "moño" (`bowtie`, inválido) -> `make_valid` lo divide en
    #      dos triángulos válidos (`MultiPolygon`) -> devuelve ese `MultiPolygon` válido.
    #   3. Entra un `Point(0, 0)` (no es polígono) -> lanza `ValueError`.
    # ==============================================================================
    if geom is None or geom.is_empty:
        raise ValueError("Se encontro una geometria vacia o nula en la capa cantonal.")
    reparada = geom if geom.is_valid else make_valid(geom)
    if reparada.geom_type == "GeometryCollection":
        poligonos = _extraer_poligonos(reparada)
        if not poligonos:
            raise ValueError(
                "La reparacion geometrica no produjo poligonos validos en la capa cantonal."
            )
        reparada = unary_union(poligonos)
    if (
        reparada.is_empty
        or not reparada.is_valid
        or reparada.geom_type not in {"Polygon", "MultiPolygon"}
    ):
        raise ValueError(
            f"La geometria resultante no es un poligono valido (tipo={reparada.geom_type})."
        )
    return reparada


def _formatear_codigo_dpa(valor: object, longitud: int) -> str:
    """Formatea un código oficial DPA (División Político-Administrativa del INEC) como texto
    preservando los ceros a la izquierda (`zfill`).

    ¿Por qué hace falta?
    En tablas y hojas de cálculo, los códigos que empiezan con cero como `"01"` (Azuay) o
    `"0101"` (Cuenca) a veces llegan leídos como el número `1` o `101`. Rellenar con ceros
    a la izquierda garantiza que `"0101"` y `"101"` nunca se traten como cantones distintos.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_formatear_codigo_dpa(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `valor`: dato crudo del código (`"1"`, `101`, `"0901"`, etc.).
    # - `longitud`: cuántos dígitos debe tener (`2` para provincia `DPA_PROVIN`, `4` para cantón `DPA_CANTON`).
    # - `.isdigit()`: devuelve `True` solo si TODOS los caracteres del texto son dígitos `0-9`.
    # - `.zfill(longitud)`: (`z` = zero/cero + `fill` = rellenar) añade ceros a la izquierda hasta alcanzar `longitud`.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. `_formatear_codigo_dpa("1", 2)`    -> `"01"`
    #   2. `_formatear_codigo_dpa(101, 4)`    -> `"0101"`
    #   3. `_formatear_codigo_dpa("09A", 4)`  -> `"09A"` (no se rellena; luego la regex `_PATRON_DPA_CANTON` lo rechazará).
    # ==============================================================================
    limpio = _limpiar_espacios(valor)
    if not limpio:
        return ""
    if limpio.isdigit():
        return limpio.zfill(longitud)
    return limpio


def _parsear_entero_exacto(valor: object, *, permitir_cero: bool = False) -> int | None:
    """Valida y convierte un valor de celda de Excel (año o número de habitantes) a un número
    entero (`int`) exacto, devolviendo `None` si el valor es inválido o sospechoso.

    ¿Por qué tan estricto?
    En Python existen dos trampas clásicas:
    1. `bool` (`True`/`False`) es técnicamente un subtipo de `int` (`True == 1`, `False == 0`).
       Si una celda trajera `True` por error, `isinstance(True, int)` daría `True` si no lo bloqueamos antes.
    2. Excel suele guardar enteros grandes como decimales exactos (`12500.0`, tipo `float`).
       Aquí aceptamos `12500.0` (porque `.is_integer()` es `True`), pero rechazamos `12500.45`
       (no existe medio habitante!), `NaN`, `inf`, textos (`"12500"`) y números negativos o cero
       (salvo que `permitir_cero=True`).
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_parsear_entero_exacto(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `valor`: dato crudo leído desde una celda del Excel por `openpyxl`.
    # - `permitir_cero`: (`bool`, por defecto `False`) si es `False`, exige `> 0` (población nunca puede ser 0);
    #   si es `True`, acepta `>= 0`.
    # - `math.isfinite(valor)`: `True` si el decimal es un número real normal (descarta infinito `inf` y `NaN`).
    # - `valor.is_integer()`: `True` si el decimal no tiene parte fraccionaria (`12500.0` -> `True`; `12.5` -> `False`).
    #
    # EJEMPLO DE EJECUCIÓN:
    #   1. `_parsear_entero_exacto(12500)`      -> `12500`
    #   2. `_parsear_entero_exacto(12500.0)`    -> `12500` (aceptado y convertido a `int`)
    #   3. `_parsear_entero_exacto(123.45)`     -> `None` (rechazado por tener decimales)
    #   4. `_parsear_entero_exacto(True)`       -> `None` (rechazado: `bool` no es población)
    #   5. `_parsear_entero_exacto(0)`          -> `None` (rechazado porque `permitir_cero=False`)
    # ==============================================================================
    if valor is None or isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        entero = valor
    elif isinstance(valor, float):
        if not math.isfinite(valor) or not valor.is_integer():
            return None
        entero = int(valor)
    else:
        return None
    if permitir_cero:
        return entero if entero >= 0 else None
    return entero if entero > 0 else None


def _normalizar_serie_texto(serie: pd.Series) -> pd.Series:
    """Normaliza toda una columna (`pd.Series`) de texto de pandas de forma ultrarrápida
    usando el truco de "valores únicos + diccionario" en vez de limpiar fila por fila.

    Analogía sencilla:
    En `homi_final.parquet` hay 38,565 filas, pero solo existen 23 nombres de provincias
    distintos (repetidos miles de veces). En vez de limpiar `"Guayas"` 10,000 veces, esta
    función limpia solo los 23 nombres únicos una vez, arma una tabla de traducción (`mapa`)
    y la aplica de golpe a las 38,565 filas con `.map(mapa)`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_normalizar_serie_texto(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `serie`: (`pd.Series`) una columna suelta de un `DataFrame` (ej. `df_raw["provincia"]`).
    # - `as_str`: la misma columna convertida explícitamente al tipo `"string"` de pandas (maneja `pd.NA` limpiamente).
    # - `unicos`: lista con los valores distintos sin nulos (`dropna().unique().tolist()`).
    # - `mapa`: diccionario `{valor_original: valor_normalizado}` calculado con `_normalizar_clave`.
    #
    # EJEMPLO DE EJECUCIÓN:
    #   - Entra: `pd.Series(["  Guayas ", "Manabí", "  Guayas ", None])`
    #   - `mapa` calculado: `{"  Guayas ": "GUAYAS", "Manabí": "MANABI"}`
    #   - Devuelve: `pd.Series(["GUAYAS", "MANABI", "GUAYAS", <NA>], dtype="string")`
    # ==============================================================================
    as_str = serie.astype("string")
    unicos = as_str.dropna().unique().tolist()
    mapa = {val: _normalizar_clave(val) for val in unicos}
    return as_str.map(mapa).astype("string")


def _a_ascii_seguro(texto: str) -> str:
    """Convierte un texto para imprimirlo en consolas de Windows antiguas (codificación `cp1252`)
    sin que el programa explote con `UnicodeEncodeError`.

    ¿Qué es ASCII?
    Es el alfabeto básico internacional de 128 caracteres (letras inglesas A-Z sin tildes,
    números y símbolos simples). `.encode("ascii", errors="replace")` cambia cualquier símbolo
    especial o emoji que la terminal no entienda por `?`, y `.decode("ascii")` lo devuelve a `str`.
    """
    return texto.encode("ascii", errors="replace").decode("ascii")


# ── ETAPA 1: Carga, normalización y homologación territorial ──


def _cargar_catalogo_dpa_shapefile(
    shp_path: Path,
) -> tuple[pd.DataFrame, gpd.GeoDataFrame]:
    """Lee y revisa el archivo de mapa digital de cantones 
    (shapefile, archivo principal nxcantones.shp) para armar la tabla oficial 
    de la División Político-Administrativa (códigos y nombres de los 221 cantones del Ecuador).

    Resume la conciliación entre geometría y catálogo (224 polígonos en el mapa frente a
    221 cantones oficiales): aparta las 3 ex-Zonas No Delimitadas (`90`), repara `Ð -> N`
    en nombres, aplica `PUENTE_LA_CONCORDIA` (`0808` -> `2302` conservando el código histórico)
    y acumula todos los errores de validación en un único `ValueError`.

    ¿Qué resuelve esta función?
    1. Comprueba que el mapa esté en proyección métrica `EPSG:32717` (UTM 17S en metros).
    2. Repara las `Ñ` corruptas (`Ð -> N`, ej. `RUMIÐAHUI` -> `RUMINAHUI`) tanto en provincia
       como en cantón, y normaliza códigos a 2 y 4 dígitos con ceros a la izquierda.
    3. Aparta las 3 antiguas Zonas No Delimitadas (código `"90"`) verificando que coincidan
       exactamente con las 3 reglas legales de `MAPEO_ZONAS_NO_DELIMITADAS_SHP` (en el mapa
       crudo `gdf_raw` las deja intactas para que Etapa 2 las disuelva geométricamente).
    4. Aplica `PUENTE_LA_CONCORDIA` en el catálogo tabular: actualiza La Concordia de
       Esmeraldas (`0808`) a Santo Domingo de los Tsáchilas (`2302`), guardando `"0808"`
       en `dpa_canton_shp` como puente histórico.
    5. Acumula TODOS los errores que encuentre en una lista y, si hay al menos uno, lanza
       un único `ValueError` completo (fail-fast = fallar rápido y claro).
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_cargar_catalogo_dpa_shapefile(...)`
    # (El numeral `#` abre un comentario: la computadora lo ignora, es solo lectura.)
    # ==============================================================================
    #
    # A. GLOSARIO PRINCIPAL (parámetros, constantes externas y objetos clave)
    #    Formato por línea: origen | traducción o significado | por qué existe
    #
    # - `shp_path`:
    #     Origen      : parámetro de entrada; viene de `DEFAULT_SHP_PATH` (ruta fija
    #                   por defecto) o de `--shp-path` (opción escrita en la CLI,
    #                   Command-Line Interface = consola o línea de comandos).
    #     Significado : `Path` (objeto de ruta de archivo de Python) = "ruta del
    #                   shapefile" (archivo de mapa digital compuesto por varios
    #                   archivos; su archivo principal `.shp`, de "shape" = forma,
    #                   guarda los contornos geométricos).
    #     Por qué     : indicar y comprobar dónde está `nxcantones.shp` antes de leerlo.
    #
    # - `gdf_raw`:
    #     Origen      : variable local creada con `gpd.read_file(shp_path)` usando
    #                   `gpd` (alias de GeoPandas, librería de mapas para Python).
    #     Significado : `GeoDataFrame` (tabla espacial con columna de dibujos de mapa);
    #                   `raw` = "en crudo" (tal como viene del archivo, sin limpiar).
    #     Por qué     : conservar los 224 polígonos (figuras cerradas del mapa: 218
    #                   continentales + 3 de Galápagos + 3 antiguas Zonas No Delimitadas,
    #                   sigla ZND = territorios sin límite cantonal definitivo en el
    #                   mapa base, código provincial "90") sin alterarlos para la etapa 2.
    #
    # - `cols_requeridas`:
    #     Origen      : constante local escrita como `tuple` (tupla: secuencia fija
    #                   entre paréntesis que no se puede modificar).
    #     Significado : "columnas requeridas" de la División Político-Administrativa
    #                   (sigla DPA = sistema oficial de códigos y nombres de provincias
    #                   y cantones del Ecuador): `DPA_PROVIN` (código de provincia),
    #                   `DPA_DESPRO` (descripción/nombre de provincia), `DPA_CANTON`
    #                   (código de cantón) y `DPA_DESCAN` (descripción/nombre de cantón).
    #     Por qué     : evitar procesar un archivo de mapa al que le falten columnas base.
    #
    # - `EPSG_SALIDA`:
    #     Origen      : constante global definida arriba del archivo (valor entero `32717`).
    #     Significado : código EPSG (European Petroleum Survey Group = catálogo estándar
    #                   de sistemas de coordenadas) de salida; `32717` corresponde a
    #                   WGS 84 (World Geodetic System 1984 = modelo global de la Tierra)
    #                   / UTM 17S (Universal Transverse Mercator, zona 17 sur, medido en metros).
    #     Por qué     : exigir un CRS (Coordinate Reference System = sistema de referencia
    #                   de coordenadas) plano en metros y rechazar grados (como `EPSG:4326`)
    #                   o archivos sin proyección definida.
    #
    # - `DPA_PROVIN_ZND` / `DPA_PROVIN_GALAPAGOS`:
    #     Origen      : constantes globales de texto (`"90"` y `"20"`).
    #     Significado : código de provincia para Zonas No Delimitadas (`"90"`) y para
    #                   Galápagos (`"20"`).
    #     Por qué     : identificar sin escribir números mágicos las 3 zonas que se apartan
    #                   y los 3 cantones insulares que se marcan aparte.
    #
    # - `PUENTE_LA_CONCORDIA`:
    #     Origen      : constante global tipo `dict` (diccionario: pares clave -> valor).
    #     Significado : tabla de equivalencia ("puente") que cambia el registro histórico
    #                   de La Concordia desde `"0808"` (Esmeraldas) hacia `"2302"`
    #                   (Santo Domingo de los Tsáchilas).
    #     Por qué     : alinear el código antiguo del mapa con la provincia actual sin
    #                   perder `"0808"` como referencia histórica.
    #
    # - `NUM_CANTONES_TOTALES` / `NUM_CANTONES_CONTINENTALES` / `NUM_CANTONES_GALAPAGOS`:
    #     Origen      : constantes globales enteras (`int`: `221`, `218` y `3`).
    #     Significado : conteo oficial esperado de cantones totales, continentales e insulares.
    #     Por qué     : frenar el proceso si faltan o sobran cantones tras limpiar el mapa.
    #
    # - `mask_lc`:
    #     Origen      : resultado local de comparar `catalogo["dpa_canton_shp"]` con `"0808"`.
    #     Significado : `mask` = máscara booleana (serie de valores `bool`, verdadero `True`
    #                   o falso `False`, uno por fila); `lc` = La Concordia.
    #     Por qué     : comprobar que exista exactamente 1 fila `"0808"` y reescribirla
    #                   a `"2302"` en un solo paso.
    #
    # - `catalogo`:
    #     Origen      : `DataFrame` (tabla de filas y columnas parecida a Excel, de la
    #                   librería `pandas`, alias `pd`) construido desde `registros` y
    #                   ordenado por `dpa_canton`.
    #     Significado : "catálogo" o tabla maestra limpia de 221 cantones (sin la columna
    #                   de geometría/dibujos). Sus 6 columnas son: `dpa_provin`,
    #                   `dpa_canton`, `dpa_canton_shp` (código original del `.shp`),
    #                   `provincia`, `canton` y `es_galapagos` (marca `True`/`False`).
    #     Por qué     : entregar la lista oficial validada lista para cruces tabulares.
    #
    # B. GLOSARIO COMPLEMENTARIO (variables internas y constantes de apoyo)
    #
    # - `faltantes` (`list`, lista mutable ordenada): columnas de `cols_requeridas` que
    #   no existen en `gdf_raw`; sirve para lanzar un `ValueError` (error de valor
    #   inválido) si el archivo no sirve.
    # - `errores` (`list` de `str`, cadenas de texto): acumulador de mensajes de fallo;
    #   permite reportar todos los problemas juntos en un solo `ValueError`.
    # - `registros` (`list` de `dict`): filas válidas (221) reunidas antes de armar `catalogo`.
    # - `znd_claves` (`list` de `str`): nombres de las antiguas zonas código `"90"` halladas
    #   en el archivo; se compara contra `esperadas_znd` (`set`, conjunto sin repetidos,
    #   sacado de `MAPEO_ZONAS_NO_DELIMITADAS_SHP`, diccionario legal de zonas y destinos).
    # - `idx` y `row`: índice numérico de fila (`0, 1, 2...`) y contenido de esa fila en el bucle.
    # - `PROVINCIA_INSULAR`: constante global esperada para el nombre de Galápagos.
    # - `desajuste_gal`: máscara `bool` que detecta filas donde código `"20"` y nombre no coinciden.
    # - `dups` (`list`) y `dups_par` (`DataFrame`): detectores de códigos o pares
    #   `(provincia, canton)` repetidos.
    # - `n_total`, `n_gal`, `n_cont` (`int`): conteos reales de filas totales, de Galápagos
    #   y continentales (`total - Galápagos`).
    # - `pares_continentales` (`set` de tuplas `(provincia, canton)`): nombres continentales
    #   válidos (usando `~`, operador "NO" que invierte `True`/`False` en `pandas`) para
    #   verificar que los cantones destino de las 3 antiguas zonas existan de verdad.
    #
    # C. EJEMPLO MAESTRO COMPLETO (con valores concretos de entrada y salida)
    #    Nota: el orden de fila y las coordenadas `(x1 y1, ...)` son ficticios porque no
    #    se tiene tu archivo real; los códigos territoriales sí corresponden a Ecuador.
    #
    #    1. LO QUE ENTRA (lectura desde disco; muestra de 9 filas de las 224 reales):
    #       shp_path = Path("data/raw/cartografia/nxcantones.shp")  |  CRS: EPSG:32717
    #       +------+------------+------------------------+------------+-------------------+----------------------+
    #       | fila | DPA_PROVIN | DPA_DESPRO             | DPA_CANTON | DPA_DESCAN        | geometry             |
    #       +------+------------+------------------------+------------+-------------------+----------------------+
    #       |    0 | "1"        | "AZUAY"                | "101"      | "CUENCA"          | POLYGON((x1 y1,...)) |
    #       |   44 | "08"       | "ESMERALDAS"           | "0808"     | "LA CONCORDIA"    | POLYGON((x1 y1,...)) |
    #       |  112 | "17"       | "PICHINCHA"            | "1705"     | "RUMIÐAHUI"       | POLYGON((x1 y1,...)) |
    #       |  218 | "20"       | "GALAPAGOS"            | "2001"     | "SAN CRISTOBAL"   | POLYGON((x1 y1,...)) |
    #       |  219 | "20"       | "GALAPAGOS"            | "2002"     | "ISABELA"         | POLYGON((x1 y1,...)) |
    #       |  220 | "20"       | "GALAPAGOS"            | "2003"     | "SANTA CRUZ"      | POLYGON((x1 y1,...)) |
    #       |  221 | "90"       | "ZONAS NO DELIMITADAS" | "9001"     | "LAS GOLONDRINAS" | POLYGON((x1 y1,...)) |
    #       |  222 | "90"       | "ZONAS NO DELIMITADAS" | "9003"     | "MANGA DEL CURA"  | POLYGON((x1 y1,...)) |
    #       |  223 | "90"       | "ZONAS NO DELIMITADAS" | "9004"     | "EL PIEDRERO"     | POLYGON((x1 y1,...)) |
    #       +------+------------+------------------------+------------+-------------------+----------------------+
    #       (`POLYGON((x1 y1,...))` = contorno cerrado descrito por puntos x, y.)
    #
    #    2. QUÉ PASA PASO A PASO (en RAM = memoria temporal de trabajo):
    #       - Fila 0          : "1" -> "01", "101" -> "0101" (rellena ceros a la izquierda).
    #       - Fila 44         : entra como "0808" (Esmeraldas), pero `mask_lc` la actualiza
    #                           a provincia "23" ("SANTO DOMINGO DE LOS TSACHILAS") y cantón
    #                           "2302", conservando "0808" en `dpa_canton_shp`.
    #       - Fila 112        : repara la Ñ dañada "Ð" -> "N": "RUMIÐAHUI" -> "RUMINAHUI".
    #       - Filas 218 a 220 : provincia "20" -> `es_galapagos = True` (el resto `False`).
    #       - Filas 221 a 223 : provincia "90" -> valida que estén en el diccionario legal,
    #                           las guarda en `znd_claves` y ejecuta `continue` (salta el resto
    #                           de la vuelta para NO meterlas en `registros`).
    #       - Auditoría final : comprueba 0 duplicados, `221 = 218 + 3`, existencia de los
    #                           cantones destino y ordena `catalogo` por `dpa_canton` (por eso
    #                           "2302" baja después de "2003"). Si hay fallos, lanza `ValueError`.
    #
    #    3. QUÉ DEVUELVE (una `tuple` en RAM; NO crea ni edita `.shp`, `.xlsx` de Excel
    #       ni archivos `.md` de texto Markdown en el disco duro):
    #
    #       A) `catalogo` (221 filas, SIN dibujos/columna `geometry`, 5 columnas `string`
    #          de texto y `es_galapagos` como `bool`; `..` = filas omitidas en la muestra):
    #       +-----+------------+------------+----------------+----------------------------------+-----------------+--------------+
    #       | idx | dpa_provin | dpa_canton | dpa_canton_shp | provincia                        | canton          | es_galapagos |
    #       +-----+------------+------------+----------------+----------------------------------+-----------------+--------------+
    #       |   0 | "01"       | "0101"     | "0101"         | "AZUAY"                          | "CUENCA"        | False        |
    #       |  .. | "17"       | "1705"     | "1705"         | "PICHINCHA"                      | "RUMINAHUI"     | False        |
    #       |  .. | "20"       | "2001"     | "2001"         | "GALAPAGOS"                      | "SAN CRISTOBAL" | True         |
    #       |  .. | "20"       | "2002"     | "2002"         | "GALAPAGOS"                      | "ISABELA"       | True         |
    #       |  .. | "20"       | "2003"     | "2003"         | "GALAPAGOS"                      | "SANTA CRUZ"    | True         |
    #       |  .. | "23"       | "2302"     | "0808"         | "SANTO DOMINGO DE LOS TSACHILAS" | "LA CONCORDIA"  | False        |
    #       +-----+------------+------------+----------------+----------------------------------+-----------------+--------------+
    #
    #       B) APROXIMADO VISUAL DE LO QUE DEVUELVE (EJEMPLO SIMPLIFICADO)
    #       Nota: esto es solo un aproximado para imaginar la salida; la estructura
    #       real dentro de Python es más completa (más filas, índices propios, tipos
    #       de dato internos, metadatos y el resto de columnas originales del mapa).
    #
    #       Entra la ruta al `.shp` (224 contornos) -> limpia y aparta 3 zonas ->
    #       devuelve 1 `tuple` (pareja fija entre paréntesis) en RAM (memoria temporal
    #       de trabajo). NO crea ni edita archivos `.shp`, Excel ni `.md` (texto Markdown)
    #       en el disco:
    #
    #       (
    #         catalogo,  # DataFrame (tabla tipo Excel): 221 filas x 6 columnas (sin mapa).
    #                    # Muestra aproximada (`...` = filas omitidas; False/True = falso/verdadero):
    #                    # [
    #                    #   (0,   '01', '0101', '0101', 'AZUAY', 'CUENCA', False),
    #                    #   (..., '17', '1705', '1705', 'PICHINCHA', 'RUMINAHUI', False),
    #                    #   (..., '20', '2001', '2001', 'GALAPAGOS', 'SAN CRISTOBAL', True),
    #                    #   (..., '23', '2302', '0808', 'SANTO DOMINGO DE LOS TSACHILAS', 'LA CONCORDIA', False),
    #                    # ]
    #
    #         gdf_raw,   # GeoDataFrame (tabla con mapas): 224 filas y todas sus columnas
    #                    # originales sin limpiar (`x, y` y `'1'/'101'` son ilustrativos;
    #                    # POLYGON = contorno cerrado del mapa):
    #                    # [
    #                    #   (0,   '1',  '101',  'CUENCA',          POLYGON((x y, ...))),
    #                    #   (..., '17', '1705', 'RUMIÐAHUI',       POLYGON((x y, ...))),
    #                    #   (..., '90', '9001', 'LAS GOLONDRINAS', POLYGON((x y, ...))),
    #                    # ]
    #       )
    #       # Para usarlos en Python (separa la pareja en dos variables):
    #       # catalogo, gdf_raw = _cargar_catalogo_dpa_shapefile(shp_path)
    if not shp_path.exists():
        raise FileNotFoundError(f"No existe el shapefile requerido: {shp_path}")

    gdf_raw = gpd.read_file(shp_path)
    cols_requeridas = ("DPA_PROVIN", "DPA_DESPRO", "DPA_CANTON", "DPA_DESCAN")
    faltantes = [col for col in cols_requeridas if col not in gdf_raw.columns]
    if faltantes:
        raise ValueError(
            f"El shapefile no contiene las columnas requeridas: {', '.join(faltantes)}."
        )

    errores: list[str] = []
    # Validamos que el archivo venga en `EPSG:32717` (metros) y no en grados (`4326`) ni sin CRS.
    if gdf_raw.crs is None or gdf_raw.crs.to_epsg() != EPSG_SALIDA:
        epsg_detectado = gdf_raw.crs.to_epsg() if gdf_raw.crs is not None else None
        errores.append(
            f"CRS invalido en shapefile: se esperaba EPSG:{EPSG_SALIDA}, se detecto {epsg_detectado}."
        )

    registros: list[dict[str, object]] = []
    znd_claves: list[str] = []
    # Recorremos solo las 4 columnas de texto (ignorando la columna pesada `geometry` en este bucle).
    for idx, row in gdf_raw[list(cols_requeridas)].iterrows():
        dpa_provin = _formatear_codigo_dpa(row["DPA_PROVIN"], 2)
        dpa_canton = _formatear_codigo_dpa(row["DPA_CANTON"], 4)
        provincia = _normalizar_clave(row["DPA_DESPRO"], reparar_shp=True)
        canton = _normalizar_clave(row["DPA_DESCAN"], reparar_shp=True)

        if not _PATRON_DPA_PROVIN.match(dpa_provin):
            errores.append(f"Fila {idx} del shapefile: DPA_PROVIN invalido ({row['DPA_PROVIN']!r}).")
        if not _PATRON_DPA_CANTON.match(dpa_canton):
            errores.append(f"Fila {idx} del shapefile: DPA_CANTON invalido ({row['DPA_CANTON']!r}).")
        if not provincia or not canton:
            errores.append(
                f"Fila {idx} del shapefile: DPA_DESPRO o DPA_DESCAN vacio ({dpa_canton!r})."
            )

        # Si el código provincial es `"90"`, es una ex-ZND: verificamos que esté en nuestro diccionario legal
        # y hacemos `continue` para NO agregarla como cantón adicional al catálogo de 221.
        if dpa_provin == DPA_PROVIN_ZND:
            if canton not in MAPEO_ZONAS_NO_DELIMITADAS_SHP:
                errores.append(
                    f"Fila {idx} del shapefile: ex-ZND no mapeada ({dpa_canton}, {canton!r})."
                )
            else:
                znd_claves.append(canton)
            continue

        registros.append(
            {
                "dpa_provin": dpa_provin,
                "dpa_canton": dpa_canton,
                "dpa_canton_shp": dpa_canton,
                "provincia": provincia,
                "canton": canton,
            }
        )

    # Comprobamos que aparezcan exactamente las 3 ex-ZND esperadas (ni una más, ni una menos).
    esperadas_znd = set(MAPEO_ZONAS_NO_DELIMITADAS_SHP.keys())
    if len(znd_claves) != len(esperadas_znd) or set(znd_claves) != esperadas_znd:
        errores.append(
            "El shapefile debe contener exactamente las 3 ex-ZND mapeadas "
            f"({sorted(esperadas_znd)}); se detectaron {sorted(znd_claves)}."
        )

    catalogo = pd.DataFrame(
        registros,
        columns=["dpa_provin", "dpa_canton", "dpa_canton_shp", "provincia", "canton"],
    )

    # Aplicamos el puente jurisdiccional de La Concordia: en el shapefile era `"0808"` (Esmeraldas),
    # pero en el catálogo actual pasa a `"2302"` (Santo Domingo), conservando `"0808"` en `dpa_canton_shp`.
    mask_lc = catalogo["dpa_canton_shp"] == PUENTE_LA_CONCORDIA["dpa_canton_shp"]
    if int(mask_lc.sum()) != 1:
        errores.append(
            "Se esperaba exactamente 1 fila para La Concordia "
            f"(dpa_canton_shp={PUENTE_LA_CONCORDIA['dpa_canton_shp']}); se hallaron {int(mask_lc.sum())}."
        )
    else:
        catalogo.loc[mask_lc, "dpa_provin"] = PUENTE_LA_CONCORDIA["dpa_provin"]
        catalogo.loc[mask_lc, "dpa_canton"] = PUENTE_LA_CONCORDIA["dpa_canton"]
        catalogo.loc[mask_lc, "provincia"] = PUENTE_LA_CONCORDIA["provincia"]
        catalogo.loc[mask_lc, "canton"] = PUENTE_LA_CONCORDIA["canton"]

    # Bandera booleana `es_galapagos`: `True` solo si el código de provincia es `"20"`.
    catalogo["es_galapagos"] = (catalogo["dpa_provin"] == DPA_PROVIN_GALAPAGOS).astype(bool)

    # Doble chequeo: el código `"20"` debe coincidir 100% con el nombre `"GALAPAGOS"`.
    desajuste_gal = catalogo["es_galapagos"] != (catalogo["provincia"] == PROVINCIA_INSULAR)
    if bool(desajuste_gal.any()):
        errores.append(
            "Inconsistencia entre dpa_provin == '20' y provincia == PROVINCIA_INSULAR en shapefile."
        )

    # Verificamos unicidad: ningún código ni ningún par `(provincia, canton)` puede estar repetido.
    for col in ("dpa_canton", "dpa_canton_shp"):
        dups = catalogo.loc[catalogo.duplicated(subset=[col], keep=False), col].tolist()
        if dups:
            errores.append(f"Duplicados en {col} del catalogo shapefile: {sorted(set(dups))}.")

    dups_par = catalogo.loc[catalogo.duplicated(subset=["provincia", "canton"], keep=False)]
    if not dups_par.empty:
        pares = sorted(set(zip(dups_par["provincia"], dups_par["canton"])))
        errores.append(f"Duplicados en (provincia, canton) del catalogo shapefile: {pares}.")

    # Verificamos cardinalidad exacta: 221 cantones totales = 218 continentales + 3 de Galápagos.
    n_total = len(catalogo)
    n_gal = int(catalogo["es_galapagos"].sum())
    n_cont = n_total - n_gal
    if n_total != NUM_CANTONES_TOTALES:
        errores.append(
            f"Catalogo shapefile esperado de {NUM_CANTONES_TOTALES} cantones; se obtuvieron {n_total}."
        )
    if n_gal != NUM_CANTONES_GALAPAGOS or n_cont != NUM_CANTONES_CONTINENTALES:
        errores.append(
            f"Distribucion territorial invalida: {n_cont} continentales y {n_gal} Galapagos "
            f"(esperado {NUM_CANTONES_CONTINENTALES}/{NUM_CANTONES_GALAPAGOS})."
        )

    # Verificamos que los cantones destino de las 3 ex-ZND (Cotacachi, El Carmen, La Troncal)
    # existan de verdad entre los cantones continentales del catálogo.
    pares_continentales = set(
        zip(
            catalogo.loc[~catalogo["es_galapagos"], "provincia"],
            catalogo.loc[~catalogo["es_galapagos"], "canton"],
        )
    )
    for clave_znd, (prov_dest, canton_dest, _sustento) in MAPEO_ZONAS_NO_DELIMITADAS_SHP.items():
        if (prov_dest, canton_dest) not in pares_continentales:
            errores.append(
                f"Destino continental inexistente para ex-ZND {clave_znd!r}: ({prov_dest}, {canton_dest})."
            )

    if errores:
        raise ValueError("Errores al validar shapefile cantonal:\n- " + "\n- ".join(errores))

    for col in ("dpa_provin", "dpa_canton", "dpa_canton_shp", "provincia", "canton"):
        catalogo[col] = catalogo[col].astype("string")
    catalogo = catalogo.sort_values("dpa_canton").reset_index(drop=True)
    return catalogo, gdf_raw


def _leer_poblacion_excel(
    excel_path: Path,
    catalogo_dpa_shp: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, tuple[tuple[str, str, str], ...]]:
    """
    Lee y valida las 24 hojas provinciales del libro oficial de población 
    en Excel (.xlsx) del INEC (Instituto Nacional de Estadística y Censos, 
    archivo Tabulado_cantonal_2010-2035_rev2024.xlsx) y convierte sus años (estan 1 en cada columna)
    de columnas a filas (de 26 columnas C..AB a 5,746 filas: 221 cantones por 26 años).
    
    Estructura exigida en cada hoja provincial (descartando la pestaña Indice):
    - Celda B11: nombre de la provincia con tildes (ejemplo: "Manabí").
    - Fila 13 (C13:O13 y P13:AB13): celdas combinadas con "Estimación" (2010-2022) y
      "Proyección" (2023-2035); al leer en modo solo lectura de openpyxl (librería para
      Excel), solo C13 y P13 traen texto y el resto llega como None (vacío), así que se
      propaga la etiqueta hacia la derecha (técnica forward-fill = relleno hacia adelante).
    - Fila 14 (C14:AB14): los 26 años exactos de 2010 a 2035.
    - Fila 15 (B15 y C15:AB15): nombre de provincia y total provincial de control (la suma
      de sus cantones debe coincidir exactamente en las 24 x 26 = 624 celdas).
    - Filas 16 en adelante: cada cantón en la columna B y su población en C..AB hasta la
      primera fila con B vacía. También verifica que no haya datos escondidos debajo ni en
      la columna AC (columna 29). Acumula todos los errores en un solo ValueError (error
      de valor inválido).
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_leer_poblacion_excel(...)`
    # (`#` abre un comentario: la computadora lo ignora, es solo lectura humana.)
    # ==============================================================================
    #
    # A. GLOSARIO COMPACTO (origen, significado/traducción y para qué existe):
    #
    # - `excel_path`: parámetro de entrada tipo `Path` (objeto de ruta de archivo en
    #   Python) con la "ruta del Excel" oficial de población; indica qué archivo abrir.
    # - `catalogo_dpa_shp`: parámetro de entrada tipo `pd.DataFrame` (tabla de filas y
    #   columnas de la librería `pandas`, alias `pd`) que devuelve la función anterior
    #   con los 221 cantones de la DPA (División Político-Administrativa: códigos y
    #   nombres oficiales de Ecuador) tomados del shapefile (mapa digital `.shp`,
    #   archivo de formas); sirve como referencia oficial para validar cada fila del Excel.
    # - `anios_esperados`: `list` (lista mutable entre corchetes `[...]`) generada con
    #   `range` desde `ANIO_INICIO_POBLACION` (2010) hasta `ANIO_FIN_POBLACION` (2035),
    #   es decir `[2010, 2011, ..., 2035]` (26 años); valida la fila 14 y guía los bucles.
    # - `catalogo_por_par`: `dict` (diccionario de pares clave -> valor entre llaves)
    #   armado desde `catalogo_dpa_shp` usando `itertuples(index=False)` (recorrido por
    #   filas sin incluir el índice); su clave es una `tuple` (pareja fija entre
    #   paréntesis) `(provincia, canton)` para búsquedas en tiempo O(1) (acceso directo,
    #   sin recorrer toda la tabla) y evita confundir homónimos como BOLIVAR en Carchi
    #   (0402) frente a BOLIVAR en Manabí (1302).
    # - `ALIAS_CANTONES_EXCEL`: constante global tipo `dict` con 6 equivalencias exactas
    #   ("alias" = apodo o nombre alterno) del texto del Excel hacia el nombre canónico
    #   (forma estándar oficial, ejemplo: "EL EMPALME" -> "EMPALME").
    # - `reglas_usadas_conteo` y `reglas_aplicadas`: `dict` y `list` locales que cuentan
    #   cuántas veces se activa cada una de las 6 reglas y guardan la tupla
    #   `(provincia, nombre_excel, nombre_canonico)`; aseguran correspondencia biyectiva
    #   (uno a uno exacto: cada regla debe usarse 1 sola vez, ni 0 ni 2).
    # - `errores`, `provincias_vistas`, `cantones_vistos`: acumulador `list` de textos
    #   (`str`) y dos `set` (conjuntos que no admiten repetidos); permiten juntar todos
    #   los fallos, impedir provincias/cantones duplicados y restar conjuntos al final
    #   para comprobar que estén exactamente los 221 cantones.
    # - `wb` y `ws`: abreviaturas de `WorkBook` (libro completo de Excel abierto con
    #   `openpyxl`) y `WorkSheet` (hoja o pestaña individual dentro del libro); permiten
    #   recorrer las 24 pestañas provinciales en modo `read_only=True` (solo lectura).
    # - `_pad(fila)`: función interna auxiliar (`pad` = rellenar o acolchar) que agrega
    #   valores `None` (vacíos) al final de cualquier fila más corta hasta llegar a 29
    #   celdas (`A..AC`), evitando un `IndexError` (error por pedir una posición inexistente).
    # - `tipos_por_offset` y `offset`: `list` de etiquetas (`"estimacion"`/`"proyeccion"`)
    #   y número de desplazamiento `0..25` (`offset` = distancia desde el inicio); como
    #   la columna `C` es índice `2` en Python (A=0, B=1, C=2), el año `offset` vive en
    #   `fila[2 + offset]`, y se compara contra `ANIO_FIN_ESTIMACION` (2022 según el
    #   encabezado) para validar el tipo de serie.
    # - `totales_prov`, `sumas_cantones`, `fin_tabla`: listas de 26 elementos (totales
    #   oficiales de la fila 15 y acumuladores iniciados en cero) más un `bool` (booleano:
    #   `True` verdadero o `False` falso) que avisa cuando aparece la primera fila vacía
    #   en `B`; sirven para cuadrar la suma exacta y detectar datos escondidos debajo.
    # - `info_cat` y `registro_dim`: `dict` devuelto por `.get(...)` con los datos DPA del
    #   cantón (o `None` si no existe) y fila enriquecida que alimenta `filas_dimension`.
    # - `dimension_221` y `df_poblacion`: los dos `DataFrame` finales ordenados con
    #   `sort_values` y renumerados con `reset_index(drop=True)` (`drop=True` descarta el
    #   índice viejo), usando `COLUMNAS_TERRITORIALES` y `COLUMNAS_POBLACION` (constantes
    #   globales con el orden de columnas) y tipos estrictos: `string` (texto de pandas),
    #   `int64` (número entero grande de 64 bits) y `bool`. `dimension_221` guarda 221
    #   cantones con nombres con tildes (`_etiqueta`); `df_poblacion` guarda la tabla
    #   larga de 5,746 filas (una por cantón y año).
    #
    # B. EJEMPLO MAESTRO (mini-hoja ilustrativa de Guayas; cifras de población FICTICIAS
    #    solo para demostrar la suma exacta, códigos 0901/0908 sí corresponden a Ecuador):
    #
    #    1. LO QUE ENTRA (lectura desde disco; `.xlsx` con 24 hojas provinciales + Indice):
    #       excel_path = Path("data/raw/Tabulado_cantonal_2010-2035_rev2024.xlsx")
    #       Muestra de la pestaña "Guayas" (columnas `...` = años intermedios omitidos):
    #       +------+---------------+--------------+-----+--------------+-----+----+
    #       | fila | Col B         | Col C (2010) | ... | Col P (2023) | ... | AC |
    #       +------+---------------+--------------+-----+--------------+-----+----+
    #       |   11 | "Guayas"      | None         | ... | None         | ... |    |
    #       |   13 | None          | "Estimación" | ... | "Proyección" | ... |    |
    #       |   14 | None          | 2010         | ... | 2023         | ... |    |
    #       |   15 | "Guayas"      | 2424000      | ... | 2825000      | ... |    |
    #       |   16 | "Guayaquil"   | 2350000      | ... | 2740000      | ... |    |
    #       |   17 | "El Empalme"  | 74000        | ... | 85000        | ... |    |
    #       |   18 | None          | None         | ... | None         | ... |    |
    #       +------+---------------+--------------+-----+--------------+-----+----+
    #       (En `Col D..O` de fila 13 llega `None` por ser celda combinada con `C13`.)
    #
    #    2. QUÉ PASA PASO A PASO (todo en RAM = memoria temporal de trabajo):
    #       - Verifica columna AC vacía (`fila[28]`), `B11 == B15` ("GUAYAS"), y rellena
    #         fila 13 hacia la derecha: cols C..O -> "estimacion", cols P..AB -> "proyeccion".
    #       - Lee fila 14 (`2010..2035`) y guarda fila 15 como control (`2424000`, `2825000`).
    #       - Fila 16 ("Guayaquil"): no usa alias -> halla `0901` en `catalogo_por_par`.
    #       - Fila 17 ("El Empalme"): clave `("GUAYAS", "EL EMPALME")` activa alias ->
    #         `"EMPALME"`, suma 1 a `reglas_usadas_conteo` y halla `0908`.
    #       - Fila 18 (B vacía): activa `fin_tabla = True` y revisa que C..AC sigan vacías.
    #       - Cuadre exacto:
    #           * 2010: 2350000 + 74000 = 2424000 (coincide con fila 15)
    #           * 2023: 2740000 + 85000 = 2825000 (coincide con fila 15)
    #       - "Desenrolla" cada cantón en 26 filas (una por año) para `filas_poblacion` y
    #         guarda 1 sola fila en `filas_dimension`. Al salir (`finally`), cierra `wb`,
    #         exige 1 uso por cada una de las 6 reglas y los 221 cantones exactos.
    #
    #    3. APROXIMADO VISUAL DE LO QUE DEVUELVE (1 `tuple` con 3 objetos en RAM):
    #       Nota: esto es solo un aproximado para imaginar la salida; los DataFrame reales
    #       en Python tienen más filas, columnas adicionales (`dpa_canton_shp`, etc.),
    #       índices propios y tipos de dato internos. NO crea ni edita archivos `.xlsx`
    #       ni `.md` (texto Markdown) en el disco: solo lee el Excel.
    #
#       (
    #         df_poblacion,     # DataFrame (tabla en memoria): 5,746 filas (221 x 26), formato largo.
    #                           # El primer número de cada `(...)` es el índice de fila (0 = primera fila,
    #                           # NO es una columna del Excel); luego van dpa_provin (2 dígitos = provincia)
    #                           # y dpa_canton (4 dígitos = provincia + cantón). `...` resume filas/columnas.
    #                           # [ (0,   '01', '0101', ..., 'Cuenca',     2010, ..., 'estimacion', False),
    #                           #   (..., '09', '0901', ..., 'Guayaquil',  2010, 2350000, 'estimacion', False),
    #                           #   (..., '09', '0901', ..., 'Guayaquil',  2023, 2740000, 'proyeccion', False),
    #                           #   (..., '09', '0908', ..., 'El Empalme', 2010, 74000,   'estimacion', False), ... ]
    #
    #         dimension_221,    # DataFrame: 221 filas con nombres con tildes (`_etiqueta`): evitando repetir en cantones
    #                           # [ (0,   '01', '0101', ..., 'Azuay',  'Cuenca',     False),
    #                           #   (..., '09', '0901', ..., 'Guayas', 'Guayaquil',  False),
    #                           #   (..., '09', '0908', ..., 'Guayas', 'El Empalme', False), ... ]
    #
#         reglas_aplicadas,  # Tupla fija (no se puede modificar) con 6 filas:
    #                            # 1 por cada cantón con nombre corregido entre
    #                            # el Excel (.xlsx) y el mapa digital (.shp).
    #                            #
    #                            # Cada fila trae 3 textos del MISMO cantón:
    #                            #   (provincia, nombre_en_excel, nombre_en_mapa)
    #                            #   6 filas x 3 textos = 18 datos (NO 18 provincias)
    #                            #
    #                            # Ejemplo visual de las 6 filas ordenadas A-Z
    #                            # (la única real visible en tu código es GUAYAS;
    #                            #  las otras 5 son FICTICIAS, solo ilustrativas):
    #                            #   (
    #                            #     ('GUAYAS',    'EL EMPALME',       'EMPALME'),      # real
    #                            #     ('PROV_EJ_B', 'LA VILLA NUEVA',   'VILLA NUEVA'),  # ficticia
    #                            #     ('PROV_EJ_C', 'SAN JOSE DE SUR',  'SAN JOSE'),     # ficticia
    #                            #     ('PROV_EJ_D', 'EL PUEBLO NORTE',  'PUEBLO NORTE'), # ficticia
    #                            #     ('PROV_EJ_E', 'SANTA ANA VIEJA',  'SANTA ANA'),    # ficticia
    #                            #     ('PROV_EJ_F', 'PUERTO DEL VALLE', 'PUERTO VALLE'), # ficticia
    #                            #   )
    #                            #
    #                            # Consultas rápidas en Python (cuenta desde 0):
    #                            #   len(reglas_aplicadas)   -> 6  (filas, no 18)
    #                            #   reglas_aplicadas[0]     -> ('GUAYAS', 'EL EMPALME', 'EMPALME')
    #                            #   reglas_aplicadas[0][1]  -> 'EL EMPALME'
    #                            #   (con tus 5 reglas reales, [0] será la provincia
    #                            #    que vaya primero en orden alfabético A-Z)
    #                            #
    #                            # Solo vive en RAM (memoria temporal); no toca disco.
    #       )
    #
    #       Ejemplo de uso (desempaquetado: reparte los 3 objetos en 3 variables):
    #         df_pob, dim_221, reglas = _leer_poblacion_excel(excel_path, catalogo)
    #
    #         # Qué queda en cada variable (cifras de población ficticias; `...` = omitido):
    #         # len(df_pob)   -> 5746  (221 cantones x 26 años; fila 0 = Cuenca, '0101', 2010)
    #         # len(dim_221)  -> 221   (1 fila por cantón con tildes, ej. 'Azuay', 'Cuenca')
    #         # len(reglas)   -> 6     (tupla con las 6 correcciones ordenadas A-Z)
    #         # reglas[0]     -> ('GUAYAS', 'EL EMPALME', 'EMPALME')  # según muestra de arriba
    #
    #  IMPORTANTE:
    # Solo 6 de los 221 cantones necesitan regla especial en `ALIAS_CANTONES_EXCEL`.
    # Los otros 215 ya coinciden directo tras quitar tildes y pasar a mayúsculas:
    # caen en el `else` y NO se anotan en `reglas_aplicadas`.
    #

    # Notas de Python usadas en el cuerpo de la función:
    # - `*COLUMNAS_TERRITORIALES` (asterisco de desempaquetado): inserta todos los
    #   nombres de esa lista/tupla dentro de otra lista nueva sin anidar listas.
    # - `{k: 0 for k in ALIAS_CANTONES_EXCEL}` (comprensión de diccionario): crea en una
    #   sola línea un diccionario con todas las reglas inicializadas en `0`.
    # - `!=` significa "distinto de"; `<=` significa "menor o igual"; `f"...{var!r}"` es
    #   un texto formateado (f-string) donde `!r` muestra comillas y caracteres ocultos.
    # - `enumerate(..., start=1)`: recorre una lista entregando a la vez el contador y
    #   el dato (empezando en `1` para mostrar números de fila humanos de Excel).
    # ==============================================================================
    if not excel_path.exists():
        raise FileNotFoundError(f"No existe el archivo Excel requerido: {excel_path}")

    anios_esperados = list(range(ANIO_INICIO_POBLACION, ANIO_FIN_POBLACION + 1))
    # Armamos un diccionario indexado por `(provincia, canton)` para búsquedas instantáneas O(1).
    catalogo_por_par: dict[tuple[str, str], dict[str, object]] = {
        (str(row.provincia), str(row.canton)): {
            "dpa_provin": str(row.dpa_provin),
            "dpa_canton": str(row.dpa_canton),
            "dpa_canton_shp": str(row.dpa_canton_shp),
            "provincia": str(row.provincia),
            "canton": str(row.canton),
            "es_galapagos": bool(row.es_galapagos),
        }
        for row in catalogo_dpa_shp.itertuples(index=False)
    }

    errores: list[str] = []
    provincias_vistas: set[str] = set()
    cantones_vistos: set[str] = set()
    reglas_usadas_conteo: dict[tuple[str, str], int] = {k: 0 for k in ALIAS_CANTONES_EXCEL}
    reglas_aplicadas: list[tuple[str, str, str]] = []
    filas_poblacion: list[dict[str, object]] = []
    filas_dimension: list[dict[str, object]] = []

    # Abrimos en modo solo lectura (`read_only=True`) y leyendo valores calculados (`data_only=True`).
    # El bloque `try ... finally: wb.close()` garantiza que Windows cierre el archivo incluso si hay error.
    wb = openpyxl.load_workbook(excel_path, read_only=True, data_only=True)
    try:
        # Omitimos la pestaña de índice (`Indice`) y verificamos que queden exactamente 24 pestañas provinciales.
        hojas_provinciales = [
            nombre for nombre in wb.sheetnames if _normalizar_clave(nombre) != "INDICE"
        ]
        if len(hojas_provinciales) != NUM_PROVINCIAS_ESPERADAS:
            errores.append(
                f"Se esperaban {NUM_PROVINCIAS_ESPERADAS} hojas provinciales (sin Indice); "
                f"se encontraron {len(hojas_provinciales)}."
            )

        for nombre_hoja in hojas_provinciales:
            ws = wb[nombre_hoja]
            # `reset_dimensions()` evita que `openpyxl` confíe en metadatos de tamaño rotos/truncados del XML.
            ws.reset_dimensions()
            # Leemos hasta la columna 29 (`AC`) a propósito: columnas 3..28 (`C..AB`) son los 26 años,
            # y la columna 29 (`AC`) nos sirve de "sensor" para comprobar que no haya datos escondidos más allá de `AB`.
            filas = list(ws.iter_rows(min_row=1, min_col=1, max_col=29, values_only=True))
            if len(filas) < 16:
                errores.append(f"Hoja '{nombre_hoja}': contiene menos de 16 filas ({len(filas)}).")
                continue

            # Función interna auxiliar que rellena filas cortas con `None` hasta completar 29 celdas (`A..AC`).
            def _pad(fila: tuple[object, ...]) -> tuple[object, ...]:
                if len(fila) >= 29:
                    return fila
                return fila + (None,) * (29 - len(fila))

            filas_pad = [_pad(f) for f in filas]

            # Índice 28 (contando desde 0) = columna 29 (`AC`). Debe estar 100% vacía en todas las filas.
            for idx_fila, fila in enumerate(filas_pad, start=1):
                if _limpiar_espacios(fila[28]) != "":
                    errores.append(
                        f"Hoja '{nombre_hoja}', fila {idx_fila}: valor inesperado en columna AC ({fila[28]!r})."
                    )

            # En Python se cuenta desde 0: fila 11 = índice `10`, columna B = índice `1` -> `filas_pad[10][1]` es `B11`.
            # Fila 15 = índice `14`, columna B = índice `1` -> `filas_pad[14][1]` es `B15`.
            provincia_etiqueta = _limpiar_espacios(filas_pad[10][1])
            provincia_norm = _normalizar_clave(provincia_etiqueta)
            provincia_b15_norm = _normalizar_clave(filas_pad[14][1])
            if not provincia_norm:
                errores.append(f"Hoja '{nombre_hoja}': celda B11 vacia.")
            elif provincia_norm != provincia_b15_norm:
                errores.append(
                    f"Hoja '{nombre_hoja}': B11 ({provincia_norm!r}) != B15 ({provincia_b15_norm!r})."
                )
            elif provincia_norm in provincias_vistas:
                errores.append(f"Hoja '{nombre_hoja}': provincia duplicada ({provincia_norm!r}).")
            else:
                provincias_vistas.add(provincia_norm)

            # Validación de la fila 13 (índice 12): anclas `C13` (índice 2 = Estimación) y `P13` (índice 15 = Proyección),
            # con todas las celdas combinadas intermedias vacías (`None`).
            fila13 = filas_pad[12]
            c13_norm = _normalizar_clave(fila13[2])
            p13_norm = _normalizar_clave(fila13[15])
            if c13_norm != "ESTIMACION":
                errores.append(
                    f"Hoja '{nombre_hoja}': ancla C13 invalida ({fila13[2]!r}, esperado 'Estimacion')."
                )
            if p13_norm != "PROYECCION":
                errores.append(
                    f"Hoja '{nombre_hoja}': ancla P13 invalida ({fila13[15]!r}, esperado 'Proyeccion')."
                )
            for col_idx in range(3, 15):
                if _limpiar_espacios(fila13[col_idx]) != "":
                    errores.append(
                        f"Hoja '{nombre_hoja}': celda intermedia no vacia en fila 13, columna {col_idx + 1}."
                    )
            for col_idx in range(16, 28):
                if _limpiar_espacios(fila13[col_idx]) != "":
                    errores.append(
                        f"Hoja '{nombre_hoja}': celda intermedia no vacia en fila 13, columna {col_idx + 1}."
                    )

            # Propagación hacia la derecha (forward-fill) de `"estimacion"` (cols C..O) y `"proyeccion"` (cols P..AB).
            tipos_por_offset: list[str] = []
            ultimo_tipo = ""
            for col_idx in range(2, 28):
                norm_celda = _normalizar_clave(fila13[col_idx])
                if norm_celda == "ESTIMACION":
                    ultimo_tipo = "estimacion"
                elif norm_celda == "PROYECCION":
                    ultimo_tipo = "proyeccion"
                tipos_por_offset.append(ultimo_tipo)

            # Validación de la fila 14 (índice 13): debe contener exactamente los años `2010..2035`.
            fila14 = filas_pad[13]
            anios_hoja = [_parsear_entero_exacto(fila14[col_idx]) for col_idx in range(2, 28)]
            if anios_hoja != anios_esperados:
                errores.append(
                    f"Hoja '{nombre_hoja}': fila 14 no coincide con los anios {ANIO_INICIO_POBLACION}..{ANIO_FIN_POBLACION}."
                )

            # Validación de la fila 15 (índice 14): total provincial oficial de control por cada año.
            fila15 = filas_pad[14]
            totales_prov: list[int | None] = [
                _parsear_entero_exacto(fila15[col_idx]) for col_idx in range(2, 28)
            ]
            totales_validos = True
            for offset, total_val in enumerate(totales_prov):
                if total_val is None:
                    totales_validos = False
                    errores.append(
                        f"Hoja '{nombre_hoja}', fila 15, anio {anios_esperados[offset]}: "
                        f"total provincial invalido ({fila15[2 + offset]!r})."
                    )

            # Lectura de las filas cantonales desde la fila 16 (índice `15`) hasta el final de la hoja.
            fin_tabla = False
            cantones_en_hoja = 0
            sumas_cantones = [0] * len(anios_esperados)  # Acumulador de 26 ceros para cuadrar contra la fila 15.
            cantones_numericos_validos = True

            for idx_cero in range(15, len(filas_pad)):
                num_fila = idx_cero + 1  # Número real de fila como la ve un humano en Excel (empieza en 16).
                fila = filas_pad[idx_cero]
                b_limpio = _limpiar_espacios(fila[1])

                if not fin_tabla:
                    # La primera fila con columna `B` vacía marca el final de la tabla cantonal.
                    # Exigimos que las columnas `C..AC` de esa fila también estén vacías.
                    if b_limpio == "":
                        fin_tabla = True
                        for col_idx in range(2, 29):
                            if _limpiar_espacios(fila[col_idx]) != "":
                                errores.append(
                                    f"Hoja '{nombre_hoja}', fila {num_fila}, col {col_idx + 1}: "
                                    "celda no vacia en primera fila vacia de la tabla."
                                )
                        continue

                    cantones_en_hoja += 1
                    canton_etiqueta = b_limpio
                    canton_excel_norm = _normalizar_clave(canton_etiqueta)
                    clave_alias = (provincia_norm, canton_excel_norm)
                    if clave_alias in ALIAS_CANTONES_EXCEL:
                        canton_canonico = ALIAS_CANTONES_EXCEL[clave_alias]
                        reglas_usadas_conteo[clave_alias] += 1
                        reglas_aplicadas.append((provincia_norm, canton_excel_norm, canton_canonico))
                    else:
                        canton_canonico = canton_excel_norm

                    info_cat = catalogo_por_par.get((provincia_norm, canton_canonico))
                    if info_cat is None:
                        errores.append(
                            f"Hoja '{nombre_hoja}', fila {num_fila}: canton no reconocido "
                            f"({provincia_norm!r}, {canton_excel_norm!r})."
                        )
                    else:
                        dpa_canton = str(info_cat["dpa_canton"])
                        if dpa_canton in cantones_vistos:
                            errores.append(
                                f"Hoja '{nombre_hoja}', fila {num_fila}: dpa_canton duplicado ({dpa_canton})."
                            )
                        else:
                            cantones_vistos.add(dpa_canton)

                    # Leemos los 26 valores de población del cantón y los vamos sumando al total provincial.
                    valores_fila: list[int] = []
                    fila_ok = True
                    for offset, anio in enumerate(anios_esperados):
                        val_int = _parsear_entero_exacto(fila[2 + offset])
                        if val_int is None:
                            fila_ok = False
                            cantones_numericos_validos = False
                            errores.append(
                                f"Hoja '{nombre_hoja}', fila {num_fila}, anio {anio}: "
                                f"poblacion invalida ({fila[2 + offset]!r})."
                            )
                        else:
                            sumas_cantones[offset] += val_int
                            valores_fila.append(val_int)

                    if info_cat is not None and fila_ok:
                        registro_dim = {
                            "dpa_provin": info_cat["dpa_provin"],
                            "dpa_canton": info_cat["dpa_canton"],
                            "dpa_canton_shp": info_cat["dpa_canton_shp"],
                            "provincia": info_cat["provincia"],
                            "canton": info_cat["canton"],
                            "provincia_etiqueta": provincia_etiqueta,
                            "canton_etiqueta": canton_etiqueta,
                            "es_galapagos": info_cat["es_galapagos"],
                        }
                        filas_dimension.append(registro_dim)
                        for offset, anio in enumerate(anios_esperados):
                            tipo_esperado = (
                                "estimacion" if anio <= ANIO_FIN_ESTIMACION else "proyeccion"
                            )
                            tipo_serie = tipos_por_offset[offset]
                            if tipo_serie != tipo_esperado:
                                errores.append(
                                    f"Hoja '{nombre_hoja}', anio {anio}: tipo_serie_poblacion "
                                    f"({tipo_serie!r}) != esperado ({tipo_esperado!r})."
                                )
                            filas_poblacion.append(
                                {
                                    "dpa_provin": info_cat["dpa_provin"],
                                    "dpa_canton": info_cat["dpa_canton"],
                                    "dpa_canton_shp": info_cat["dpa_canton_shp"],
                                    "provincia": info_cat["provincia"],
                                    "canton": info_cat["canton"],
                                    "provincia_etiqueta": provincia_etiqueta,
                                    "canton_etiqueta": canton_etiqueta,
                                    "anio": anio,
                                    "poblacion": valores_fila[offset],
                                    "tipo_serie_poblacion": tipo_serie,
                                    "es_galapagos": info_cat["es_galapagos"],
                                }
                            )
                else:
                    # Una vez cerrada la tabla (`fin_tabla=True`), ninguna fila debajo puede traer datos ocultos.
                    for col_idx in range(1, 29):
                        if _limpiar_espacios(fila[col_idx]) != "":
                            errores.append(
                                f"Hoja '{nombre_hoja}', fila {num_fila}, col {col_idx + 1}: "
                                "celda no vacia posterior al fin de la tabla cantonal."
                            )

            # Cuadre aritmético de cierre: la suma de todos los cantones de la provincia debe ser
            # EXACTAMENTE igual al número de la fila 15 en cada uno de los 26 años.
            if cantones_en_hoja < 1:
                errores.append(
                    f"Hoja '{nombre_hoja}': no se encontraron filas cantonales desde la fila 16."
                )
            elif totales_validos and cantones_numericos_validos:
                for offset, anio in enumerate(anios_esperados):
                    esperado_prov = totales_prov[offset]
                    if esperado_prov is not None and sumas_cantones[offset] != esperado_prov:
                        errores.append(
                            f"Hoja '{nombre_hoja}', anio {anio}: descuadre fila 15 "
                            f"({esperado_prov}) != suma cantones ({sumas_cantones[offset]})."
                        )
    finally:
        wb.close()

    # Cobertura biyectiva 6/6: ninguna regla en `ALIAS_CANTONES_EXCEL` puede quedar sin usar ni aplicarse 2 veces.
    for regla, usos in sorted(reglas_usadas_conteo.items()):
        if usos != 1:
            errores.append(
                f"Cobertura biyectiva incumplida para ALIAS_CANTONES_EXCEL {regla}: usos={usos} (esperado 1)."
            )

    # Verificamos mediante resta de conjuntos (`set`) que el Excel cubra los 221 cantones exactos del shapefile.
    esperados_dpa = set(catalogo_dpa_shp["dpa_canton"].astype(str))
    faltantes_dpa = sorted(esperados_dpa - cantones_vistos)
    extras_dpa = sorted(cantones_vistos - esperados_dpa)
    if faltantes_dpa:
        errores.append(f"Cantones faltantes en Excel respecto al catalogo DPA: {faltantes_dpa}.")
    if extras_dpa:
        errores.append(f"Cantones extras en Excel respecto al catalogo DPA: {extras_dpa}.")

    if errores:
        raise ValueError("Errores al leer/validar Excel de poblacion:\n- " + "\n- ".join(errores))

    # Construimos los dos DataFrames finales con tipos estrictos (`string`, `int64`, `bool`) y orden determinista.
    dimension_221 = pd.DataFrame(filas_dimension, columns=[*COLUMNAS_TERRITORIALES, "es_galapagos"])
    for col in COLUMNAS_TERRITORIALES:
        dimension_221[col] = dimension_221[col].astype("string")
    dimension_221["es_galapagos"] = dimension_221["es_galapagos"].astype(bool)
    dimension_221 = dimension_221.sort_values("dpa_canton").reset_index(drop=True)

    df_poblacion = pd.DataFrame(filas_poblacion, columns=list(COLUMNAS_POBLACION))
    for col in (*COLUMNAS_TERRITORIALES, "tipo_serie_poblacion"):
        df_poblacion[col] = df_poblacion[col].astype("string")
    df_poblacion["anio"] = df_poblacion["anio"].astype("int64")
    df_poblacion["poblacion"] = df_poblacion["poblacion"].astype("int64")
    df_poblacion["es_galapagos"] = df_poblacion["es_galapagos"].astype(bool)
    df_poblacion = df_poblacion.sort_values(["dpa_canton", "anio"]).reset_index(drop=True)

    return df_poblacion, dimension_221, tuple(sorted(reglas_aplicadas))


def _conciliar_homicidios(
    homi_path: Path,
    dimension_221: pd.DataFrame,
) -> tuple[pd.DataFrame, int]:
    """Lee y revisa el archivo de homicidios (formato Parquet, homi_final.parquet) 
    para confirmar que sus fechas, años y meses coincidan, y le asigna a cada registro 
    su código oficial de cantón de la División Político-Administrativa (4 dígitos).

    Qué comprueba antes de aceptar los datos:
    1. Que existan las 5 columnas clave (fecha_hecho, anio_hecho, mes_hecho, provincia y
       canton) y ninguna tenga valores vacíos (NaN = no es un número, NaT = no es una
       fecha) ni textos en blanco.
    2. Que fecha_hecho sea una fecha real (tipo datetime64, fecha y hora de 64 bits) y que
       su año y su mes coincidan con anio_hecho y mes_hecho (por ejemplo, atrapa una fecha
       de marzo etiquetada como abril).
    3. Que todos los años estén dentro del rango permitido (2010 a 2024 según tu código).
    4. Que todos los registros coincidan con un cantón válido de dimension_221 y ninguno
       caiga en Galápagos (porque esas islas se procesan en otro flujo).
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_conciliar_homicidios(...)`
    # ==============================================================================
    #
    # A. GLOSARIO COMPACTO (origen, traducción/significado y por qué existe):
    #
    # - `homi_path`: parámetro tipo `Path` (objeto de ruta de archivo en Python) con
    #   la "ruta del archivo de homicidios" en formato Parquet (`.parquet`, archivo
    #   tabular binario optimizado para grandes tablas y lectura rápida); dice qué
    #   archivo abrir desde el disco (almacenamiento permanente).
    # - `dimension_221`: parámetro tipo `pd.DataFrame` (tabla de filas y columnas de
    #   la librería `pandas`, alias `pd`) que devuelve `_leer_poblacion_excel` con la
    #   ficha única de los 221 cantones; sirve como tabla maestra oficial para cruzar
    #   cada evento y pegarle su código cantonal.
    # - `df_raw`: `DataFrame` local leído con `pd.read_parquet(homi_path)`; `raw`
    #   significa "en crudo" (tal como viene del archivo), y existe para validar las
    #   columnas y fechas sin modificar el archivo original.
    # - `cols_requeridas` y `faltantes`: `tuple` (tupla = lista fija entre paréntesis
    #   que no se puede cambiar) con las 5 columnas obligatorias y `list` (lista
    #   modificable entre corchetes) con las que no existan en `df_raw`; detienen el
    #   proceso al inicio si al archivo le falta alguna columna base.
    # - `es_fecha_dt` y `datetime64`: variable `bool` (`True` verdadero / `False`
    #   falso) que confirma si `fecha_hecho` tiene un `dtype` (tipo de dato de la
    #   columna) `datetime64` (formato real de fecha/hora en pandas); garantiza poder
    #   extraer el año (`.dt.year`) y el mes (`.dt.month`) sin fallar.
    # - `NaN`, `NaT`, `pd.NA` y `errores`: tres marcadores de dato vacío (`NaN` = Not a
    #   Number, para números/texto; `NaT` = Not a Time, para fechas; `pd.NA` = vacío
    #   moderno de pandas) y una `list` de textos (`str`, cadenas de texto) donde se
    #   acumulan todos los fallos para lanzarlos juntos en un único `ValueError`.
    # - `MESES_ES_A_INT` y `mes_int`: constante global tipo `dict` (diccionario de
    #   pares clave -> valor) que traduce meses en español a entero (`"ENERO"` -> `1`
    #   hasta `"DICIEMBRE"` -> `12`), y columna resultante `mes_int` creada con
    #   `.map(...)` (sustituir cada texto usando ese diccionario); permite comparar el
    #   mes escrito en texto contra el mes numérico de `fecha_hecho`.
    # - `Int64` vs. `int64`: tipos de dato entero de 64 bits en pandas; `Int64` (con
    #   `I` mayúscula) es "nulable" (admite mezclar enteros con `pd.NA` mientras se
    #   valida sin romperse), e `int64` (con `i` minúscula) es entero puro y rápido,
    #   usado al final cuando ya se comprobó que no queda ningún vacío.
    # - `anio_num`, `anio_int` y `% 1`: `anio_num` intenta convertir `anio_hecho` a
    #   número con `pd.to_numeric(..., errors="coerce")` (lo no numérico pasa a `NaN`);
    #   `%` (operador módulo = residuo de una división) revisa si `anio_num % 1 != 0`
    #   (`!=` significa "distinto de") para cazar decimales como `2023.5`, y `anio_int`
    #   conserva solo enteros válidos o vacíos (`pd.NA`) usando `.where(...)` (deja el
    #   valor si se cumple la condición; si no, lo vuelve vacío).
    # - `mask_mes_invalido`, `mask_anio`, `mask_mes`: máscaras booleanas (series de
    #   `True`/`False`, una por fila) creadas con `.notna()` (no vacío), `.isna()` (sí
    #   vacío) y `&` (operador lógico "Y": ambas condiciones a la vez); filtran solo
    #   las filas válidas antes de comparar años y meses para no chocar con `pd.NA`.
    # - `ANIO_INICIO_POBLACION`, `ANIO_FIN_TASAS` y `fuera_rango`: constantes globales
    #   de límite inferior y superior (`2010` y `2024` según tu docstring) y filas que
    #   se salen usando `|` (operador lógico "O": se cumple una o la otra); detectan
    #   fechas imposibles o fuera del periodo del estudio.
    # - `trabajo`, `dim_cruce`, `cruzado` y `.merge(...)`: dos tablas ligeras (`.copy()`
    #   crea una copia para no alterar `dimension_221`) que se unen con `.merge` (cruzar
    #   tablas como un BUSCARV de Excel), `how="left"` (unión izquierda: conserva todos
    #   los homicidios aunque no hallen cantón) y `validate="many_to_one"` (candado:
    #   muchos homicidios pueden ir a 1 cantón, pero ese cantón no puede estar repetido
    #   en `dimension_221`, evitando duplicar eventos falsos).
    # - `sin_emparejar`, `pares_no_map` y `en_galapagos`: detectores booleanos de filas
    #   sin código `dpa_canton` (juntando pares únicos sin repetir con `set`, `zip` =
    #   emparejar dos columnas y `sorted` = ordenar de la A a la Z, usando `"<NA>"` para
    #   evitar errores al ordenar vacíos) y de filas que hayan caído en Galápagos.
    # - `PUENTE_LA_CONCORDIA` y `homicidios_la_concordia`: constante global externa de
    #   la que se toma `"dpa_canton"` (`"2302"`) y contador entero (`int`) de cuántas
    #   filas cayeron en ese código (`193` según tu comentario original).
    # - `df_homologado`: `DataFrame` final limpio con 3 columnas (`dpa_canton` como
    #   `string` = texto de pandas, `anio` como `int64` y `mes` como `int64`).
    #
    # B. EJEMPLO MAESTRO (filas y orden FICTICIOS porque no se lee el archivo real;
    #    los conteos 38,565 y 193 provienen de tus comentarios, no del disco):
    #
    #    1. LO QUE ENTRA (lectura desde disco; muestra de 3 filas válidas + 1 mala):
    #       homi_path = Path("data/processed/homi_final.parquet")
    #       dimension_221 (ya en RAM = memoria temporal de trabajo) trae '0101', '0901' y '2302'.
    #       +------+------------+------------+-----------+---------------------+---------------+
    #       | fila | fecha_hecho| anio_hecho | mes_hecho | provincia           | canton        |
    #       +------+------------+------------+-----------+---------------------+---------------+
    #       |    0 | 2023-05-14 | 2023       | "MAYO"    | "Santo Domingo..."  | "La Concordia"|
    #       |    1 | 2019-11-02 | 2019       | "NOVIEMBRE"| "GUAYAS"            | "GUAYAQUIL"   |
    #       |    2 | 2024-01-20 | 2024       | "ENERO"   | "Azuay"             | "Cuenca"      |
    #       | (ej) | 2023-03-10 | 2023.5     | "ABRIL"   | "AZUAY"             | "CUENCA"      |
    #       +------+------------+------------+-----------+---------------------+---------------+
    #       (La última fila `(ej)` solo ilustra qué atrapa la validación.)
    #
    #    2. QUÉ PASA PASO A PASO (todo en RAM, sin modificar `homi_final.parquet`):
    #       - Normaliza texto (mayúsculas/sin tildes) y convierte meses: "MAYO" -> 5,
    #         "NOVIEMBRE" -> 11, "ENERO" -> 1.
    #       - En filas 0, 1 y 2: años enteros (`% 1 == 0`), en rango `2010..2024`, y
    #         `fecha_hecho` coincide con año y mes (`2023-05` == `2023` y `5`).
    #       - Si entrara `(ej)`: `2023.5 % 1 != 0` guarda error de no entero, y si fuera
    #         `2023` marcaría descuadre de mes (`3 != 4`); todo iría junto a `ValueError`.
    #       - Cruza `(provincia, canton)` contra `dimension_221` y pega `dpa_canton`:
    #         fila 0 -> `'2302'`, fila 1 -> `'0901'`, fila 2 -> `'0101'`.
    #       - Verifica 0 filas sin emparejar y 0 filas en Galápagos; cuenta `'2302'`.
    #
    #    3. APROXIMADO VISUAL DE LO QUE DEVUELVE (1 `tuple` con 2 objetos en RAM):
    #       Nota: esto es solo un aproximado para imaginar la salida; el `DataFrame`
    #       real dentro de Python es más completo (38,565 filas, índice propio y tipos
    #       internos). NO crea ni edita archivos `.parquet`, Excel ni `.md` (Markdown)
    #       en el disco: solo lee el Parquet.
    #
    #       (
    #         df_homologado,          # DataFrame: 38,565 filas x 3 cols (dpa_canton, anio, mes).
    #                                 # El primer número es el índice de fila (desde 0, NO es columna):
    #                                 # [ (0,   '2302', 2023, 5), #5 es el mes
    #                                 #   (1,   '0901', 2019, 11),
    #                                 #   (2,   '0101', 2024, 1), ... ]
    #
    #         homicidios_la_concordia # int (número entero simple): 193  (cifra de tus comentarios)
    #       ) 
    # IMPORTANTE: 5 de febrero de 2012, el 64,92% de electores votó para que La Concordia pasara de Esmeraldas a Santo Domingo de los Tsáchilas
    #       
    #       # Uso en Python (desempaquetado: reparte los 2 resultados en 2 variables):
    #       # df_homi, n_la_concordia = _conciliar_homicidios(homi_path, dim_221)
    #
    # Trucos de Python/pandas usados aquí:
    # - `f"...{var!r}"` (f-string): inserta la variable entre llaves; `!r` añade comillas
    #   para ver espacios o caracteres ocultos.
    # - `.unique().tolist()`: saca valores distintos sin repetir y los pasa a lista simple.
    # - `"\n- ".join(errores)`: une todos los textos de la lista en un solo mensaje con
    #   saltos de línea (`\n`) y viñetas `- `.
    # ==============================================================================
    if not homi_path.exists():
        raise FileNotFoundError(f"No existe el archivo de homicidios requerido: {homi_path}")

    df_raw = pd.read_parquet(homi_path)
    cols_requeridas = ("fecha_hecho", "anio_hecho", "mes_hecho", "provincia", "canton")
    faltantes = [col for col in cols_requeridas if col not in df_raw.columns]
    if faltantes:
        raise ValueError(
            f"El archivo de homicidios no contiene las columnas requeridas: {', '.join(faltantes)}."
        )

    errores: list[str] = []
    es_fecha_dt = pd.api.types.is_datetime64_any_dtype(df_raw["fecha_hecho"])
    if not es_fecha_dt:
        errores.append(
            f"La columna fecha_hecho debe ser datetime64; se detecto {df_raw['fecha_hecho'].dtype}."
        )

    for col in cols_requeridas:
        nulos = int(df_raw[col].isna().sum())
        if nulos > 0:
            errores.append(f"La columna {col} contiene {nulos} valores nulos/NaT.")

    # Normalizamos primero texto y meses (antes de mapear `"ENERO".."DICIEMBRE"` -> `1..12`).
    mes_norm = _normalizar_serie_texto(df_raw["mes_hecho"])
    prov_norm = _normalizar_serie_texto(df_raw["provincia"])
    canton_norm = _normalizar_serie_texto(df_raw["canton"])

    for nombre, serie in (("mes_hecho", mes_norm), ("provincia", prov_norm), ("canton", canton_norm)):
        vacios = int((serie.notna() & (serie == "")).sum())
        if vacios > 0:
            errores.append(f"La columna {nombre} contiene {vacios} cadenas vacias.")

    mes_int = mes_norm.map(MESES_ES_A_INT).astype("Int64")
    mask_mes_invalido = mes_norm.notna() & (mes_norm != "") & mes_int.isna()
    if bool(mask_mes_invalido.any()):
        valores_inv = sorted(mes_norm.loc[mask_mes_invalido].unique().tolist())
        errores.append(f"Valores de mes_hecho fuera del dominio espanol: {valores_inv}.")

    # Verificamos que `anio_hecho` sea numérico y sin decimales (`(anio_num % 1) != 0` detecta fracciones).
    anio_num = pd.to_numeric(df_raw["anio_hecho"], errors="coerce")
    no_numericos = int((df_raw["anio_hecho"].notna() & anio_num.isna()).sum())
    if no_numericos > 0:
        errores.append(f"La columna anio_hecho contiene {no_numericos} valores no numericos.")
    no_enteros = int((anio_num.notna() & ((anio_num % 1) != 0)).sum())
    if no_enteros > 0:
        errores.append(f"La columna anio_hecho contiene {no_enteros} valores no enteros.")
    anio_int = anio_num.where(anio_num.isna() | ((anio_num % 1) == 0)).astype("Int64")

    # Comparamos `fecha_hecho` contra `anio_hecho` y `mes_hecho` únicamente en las filas válidas (`notna()`),
    # evitando que pandas lance error al evaluar máscaras con `pd.NA`.
    if es_fecha_dt:
        mask_anio = df_raw["fecha_hecho"].notna() & anio_int.notna()
        if bool(mask_anio.any()):
            descuadre_anio = int(
                (
                    df_raw.loc[mask_anio, "fecha_hecho"].dt.year
                    != anio_int.loc[mask_anio].astype("int64")
                ).sum()
            )
            if descuadre_anio > 0:
                errores.append(
                    f"Inconsistencia temporal: {descuadre_anio} filas con fecha_hecho.dt.year != anio_hecho."
                )

        mask_mes = df_raw["fecha_hecho"].notna() & mes_int.notna()
        if bool(mask_mes.any()):
            descuadre_mes = int(
                (
                    df_raw.loc[mask_mes, "fecha_hecho"].dt.month
                    != mes_int.loc[mask_mes].astype("int64")
                ).sum()
            )
            if descuadre_mes > 0:
                errores.append(
                    f"Inconsistencia temporal: {descuadre_mes} filas con fecha_hecho.dt.month != mes_hecho."
                )

    anios_validos = anio_int.dropna()
    if not anios_validos.empty:
        fuera_rango = anios_validos[
            (anios_validos < ANIO_INICIO_POBLACION) | (anios_validos > ANIO_FIN_TASAS)
        ]
        if not fuera_rango.empty:
            errores.append(
                f"Anios de homicidios fuera del rango {ANIO_INICIO_POBLACION}..{ANIO_FIN_TASAS}: "
                f"{sorted(fuera_rango.astype(int).unique().tolist())}."
            )

    # Cruce relacional 1:1 (estricto) por `(provincia, canton)` contra `dimension_221`.
    trabajo = pd.DataFrame(
        {
            "provincia": prov_norm,
            "canton": canton_norm,
            "anio": anio_int,
            "mes": mes_int,
        }
    )
    dim_cruce = dimension_221[["provincia", "canton", "dpa_canton", "es_galapagos"]].copy()
    cruzado = trabajo.merge(
        dim_cruce,
        on=["provincia", "canton"],
        how="left",
        validate="many_to_one",
    )

    sin_emparejar = cruzado["dpa_canton"].isna()
    if bool(sin_emparejar.any()):
        pares_no_map = sorted(
            set(
                zip(
                    cruzado.loc[sin_emparejar, "provincia"].fillna("<NA>").astype(str),
                    cruzado.loc[sin_emparejar, "canton"].fillna("<NA>").astype(str),
                )
            )
        )
        errores.append(
            f"{int(sin_emparejar.sum())} registros de homicidios sin emparejar contra dimension_221: "
            f"{pares_no_map}."
        )

    # Si algún registro continental cayó por error en Galápagos, abortamos de inmediato.
    en_galapagos = cruzado["es_galapagos"].astype("boolean").fillna(False).astype(bool)
    if bool(en_galapagos.any()):
        cantones_gal = sorted(cruzado.loc[en_galapagos, "dpa_canton"].astype(str).unique().tolist())
        errores.append(
            f"{int(en_galapagos.sum())} registros de homicidios mapeados a Galapagos: {cantones_gal}."
        )

    if errores:
        raise ValueError("Errores al conciliar homicidios:\n- " + "\n- ".join(errores))

    homicidios_la_concordia = int(
        (cruzado["dpa_canton"] == PUENTE_LA_CONCORDIA["dpa_canton"]).sum()
    )
    df_homologado = cruzado[["dpa_canton", "anio", "mes"]].copy()
    df_homologado["dpa_canton"] = df_homologado["dpa_canton"].astype("string")
    df_homologado["anio"] = df_homologado["anio"].astype("int64")
    df_homologado["mes"] = df_homologado["mes"].astype("int64")
    return df_homologado, homicidios_la_concordia


# ── ETAPA 2: Construcción de paneles balanceados y capa espacial continental ──


def _construir_paneles_tasas(
    df_poblacion: pd.DataFrame,
    df_homi_homologado: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Arma dos tablas completas (paneles balanceados) 
    de tasas de homicidios por cada 100,000 habitantes para los 218 cantones 
    continentales del Ecuador entre 2010 y 2024:
    1. Tabla anual: 218 cantones x 15 años = 3,270 filas.
    2. Tabla mensual: 218 cantones x 180 meses = 39,240 filas.

    Qué significa panel balanceado con ceros explícitos:
    En el archivo de homicidios solo existen filas cuando sí hubo al menos un caso (si un
    cantón tuvo 0 homicidios en un mes, esa fila no existe). Aquí se fuerza que los 218
    cantones aparezcan en todos los años y meses, rellenando los huecos con homicidios = 0
    y tasa = 0.0 (nunca vacíos NaN).

    Nota sobre la tasa mensual (no anualizada):
    tasa_mensual_no_anualizada_100k = (homicidios_del_mes / poblacion_del_anio) * 100_000.
    No se multiplica por 12 para que sumar los 12 meses de un cantón coincida con su tasa
    anual (salvo diferencias mínimas de redondeo binario en decimales, del orden de 1e-16).
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_construir_paneles_tasas(...)`
    # ==============================================================================
    #
    # A. GLOSARIO COMPACTO (origen, traducción/significado y por qué existe):
    #
    # - `df_poblacion`: parámetro de entrada tipo `pd.DataFrame` (tabla de filas y
    #   columnas en memoria de `pandas`, alias `pd`) que devuelve `_leer_poblacion_excel`
    #   con 5,746 filas (221 cantones x 26 años, 2010-2035); aporta la plantilla de
    #   cantones, códigos DPA (División Político-Administrativa: códigos oficiales del
    #   Ecuador) y población anual usada como denominador.
    # - `df_homi_homologado`: parámetro tipo `DataFrame` devuelto por `_conciliar_homicidios`
    #   con 38,565 filas y 3 columnas (`dpa_canton`, `anio`, `mes`); aporta los eventos
    #   que se contarán por cantón, año y mes.
    # - `pob_cont`: tabla local (`pob` = población, `cont` = continental) creada con
    #   `.loc[...]` (filtro de filas), `~` (operador "NO": invierte verdadero/falso para
    #   excluir Galápagos), `&` (operador "Y": exige ambas condiciones), `.between(...)`
    #   (entre dos valores inclusive, usando las constantes globales `ANIO_INICIO_POBLACION`
    #   2010 y `ANIO_FIN_TASAS` 2024), `.drop(columns=...)` (borra `es_galapagos` porque
    #   ya todas son continentales) y `.copy()` (copia aparte para no tocar el original);
    #   sirve como molde base exacto de 3,270 filas (218 x 15).
    # - `ventana_tesis`: columna nueva de texto (`string`) creada con `pd.Series(...)`
    #   (una sola columna) y `.where(condición, valor_si_falso)` (conserva `"plan_2010_2023"`
    #   si `anio <= ANIO_FIN_VENTANA_PLAN`, es decir menor o igual a 2023; si es falso,
    #   pone `"extension_2024"`); permite separar rápido el periodo original del ampliado.
    # - `conteo_anual` y `conteo_mensual`: tablas resumen creadas con `.groupby(...)`
    #   (agrupar filas que comparten el mismo cantón y fecha), `observed=True` (en datos
    #   categóricos solo muestra valores presentes; sobre texto/entero no afecta), `.size()`
    #   (cuenta cuántas filas/homicidios cayó en cada grupo), `.rename("homicidios")`
    #   (nombra esa columna de conteo) y `.reset_index()` (convierte cantón/año/mes de
    #   vuelta en columnas normales); condensan los 38,565 eventos en conteos exactos.
    # - `df_meses` y `base_mensual`: `df_meses` es una tablita de 12 filas (`range(1, 13)`
    #   genera del 1 al 12, excluyendo el 13), y `base_mensual` nace de `.merge(..., how="cross")`
    #   ("producto cartesiano": combina cada una de las 3,270 filas de `pob_cont` con los
    #   12 meses, creando 39,240 filas exactas); arma el molde mensual completo.
    # - `.merge(..., how="left", validate="one_to_one")` y `.fillna(0)`: cruce parecido
    #   a BUSCARV de Excel; `how="left"` (unión izquierda) conserva todas las filas del
    #   molde base aunque no haya homicidios, `validate="one_to_one"` ("uno a uno") frena
    #   con error si algún lado repite claves (evita duplicar casos), y `.fillna(0)`
    #   cambia los vacíos `NaN` ("no es un número") por `0` (ceros explícitos).
    # - `tasa_anual_100k` y `tasa_mensual_no_anualizada_100k`: columnas numéricas con
    #   decimales (`float64`, 64 bits) calculadas como `(homicidios / poblacion) * 100_000.0`
    #   (el guion bajo `_` en `100_000.0` solo facilita leer "cien mil", Python lo ignora);
    #   permiten comparar cantones grandes y pequeños sobre una misma base poblacional.
    # - `periodo`: columna de texto en formato `"AAAA-MM"` (ejemplo `"2023-01"`) armada
    #   uniendo año + guion + mes con `.str.zfill(2)` (`zero fill` = rellena con cero a
    #   la izquierda hasta 2 dígitos: `"1"` -> `"01"`, `"12"` -> `"12"`); facilita ordenar
    #   cronológicamente y rotular gráficos o mapas.
    # - `COLUMNAS_TERRITORIALES`, `COLUMNAS_TASAS_ANUAL`, `COLUMNAS_TASAS_MENSUAL`:
    #   constantes globales (no visibles en este fragmento) con las listas de columnas
    #   finales; el asterisco `*` en `(*COLUMNAS_TERRITORIALES, ...)` desempaqueta sus
    #   nombres dentro de una tupla (lista fija) para no anidar listas.
    # - `df_anual` y `df_mensual`: los dos `DataFrame` finales con tipos estrictos
    #   (`string` texto, `int64` entero de 64 bits, `float64` decimal), ordenados con
    #   `.sort_values(...)` y renumerados desde `0` con `.reset_index(drop=True)`
    #   (`drop=True` descarta el índice viejo); son el producto listo de la función.
    #
    # B. EJEMPLO MAESTRO (cifras de población y homicidios HIPOTÉTICAS tomadas del
    #    ejemplo de tus comentarios; códigos `0110` Oña y `1701` Quito sí son reales):
    #
    #    1. LO QUE ENTRA (ya en RAM = memoria temporal; NO lee nada del disco):
    #       - `df_poblacion` (5,746 filas; muestra de 2 cantones continentales + 1 Galápagos):
    #           '0110' (Oña),   2023, pob = 3,500,     es_galapagos = False
    #           '1701' (Quito), 2023, pob = 2,800,000, es_galapagos = False
    #           '2001' (S. Cristóbal), 2023,           es_galapagos = True  (se descarta)
    #       - `df_homi_homologado` (38,565 filas; muestra en 2023):
    #           '0110' (Oña)   -> 0 filas en todo 2023
    #           '1701' (Quito) -> 280 filas en 2023 (28 de ellas en mes 1 = enero)
    #
    #    2. QUÉ PASA PASO A PASO (todo en RAM):
    #       - Filtra `pob_cont`: saca Galápagos ('2001') y deja años 2010..2024 (3,270 filas).
    #       - Etiqueta `ventana_tesis`: 2023 -> "plan_2010_2023"; 2024 -> "extension_2024".
    #       - Panel anual: agrupa homicidios -> '0110' no aparece; '1701' da 280.
    #         Al cruzar con `how="left"` + `.fillna(0)`:
    #           * '0110' (2023): homicidios = 0,   tasa = (0 / 3500) * 100000 = 0.0
    #           * '1701' (2023): homicidios = 280, tasa = (280 / 2800000) * 100000 = 10.0
    #       - Panel mensual: multiplica `pob_cont` x 12 meses (`how="cross"` -> 39,240 filas).
    #         Agrupa por `(cantón, año, mes)`, rellena ausentes con 0 y arma `periodo`:
    #           * '0110' (2023, mes 1): periodo="2023-01", homicidios=0,  tasa=0.0
    #           * '1701' (2023, mes 1): periodo="2023-01", homicidios=28, tasa=(28/2800000)*100000 = 1.0
    #         (Quito genera 12 filas: "2023-01" .. "2023-12"; Oña también 12 filas con 0.0.)
    #       - Ordena por código de cantón y fecha, y renumera índices desde 0.
    #
    #    3. APROXIMADO VISUAL DE LO QUE DEVUELVE (1 `tuple` con 2 tablas en RAM):
    #       Nota: esto es solo un aproximado; las tablas reales tienen todas las columnas
    #       de `COLUMNAS_TASAS_ANUAL`/`MENSUAL` (no visibles en este fragmento), tipos
    #       internos e índice propio. NO crea ni edita archivos `.parquet`, Excel ni `.md`
    #       (texto Markdown) en el disco. (`...` = filas/columnas omitidas; el primer
    #       número es el índice de fila de pandas desde 0, NO es una columna.)
    #       (
    #         df_anual,   # 3,270 filas (218 cantones x 15 años). Cifras hipotéticas:
    #                     # (..., '0110', 2023, 3500,    0,   0.0,  'plan_2010_2023')
    #                     # (..., '1701', 2023, 2800000, 280, 10.0, 'plan_2010_2023')
    #                     #        |       |      |       |    |     └── ventana_tesis (o 'extension_2024') (2010..2023 vs 'extension_2024')
    #                     #        |       |      |       |    └────── tasa_anual_100k = (homicidios/poblacion)*100000
    #                     #        |       |      |       └─────────── homicidios del año
    #                     #        |       |      └──────────────────── poblacion del año (NO homicidios)
    #                     #        |       └─────────────────────────── anio
    #                     #        └─────────────────────────────────── dpa_canton (código oficial)
    #
    #         df_mensual, # 39,240 filas (218 cantones x 180 meses). Misma lógica + mes:
    #                     # (..., '0110', 2023, 1, '2023-01', 3500,    0,  0.0, 'plan_2010_2023')
    #                     # (..., '1701', 2023, 1, '2023-01', 2800000, 28, 1.0, 'plan_2010_2023')
    #                     #        |       |    |    |         |       |   |    └── ventana_tesis
    #                     #        |       |    |    |         |       |   └─────── tasa mensual no anualizada
    #                     #        |       |    |    |         |       └─────────── homicidios SOLO de ese mes
    #                     #        |       |    |    |         └─────────────────── poblacion del año
    #                     #        |       |    |    └───────────────────────────── periodo ('AAAA-MM')
    #                     #        |       |    └────────────────────────────────── mes (1=enero .. 12=diciembre)
    #                     #        |       └─────────────────────────────────────── anio
    #                     #        └─────────────────────────────────────────────── dpa_canton
    #       )
    #       # Uso en Python (desempaquetado: reparte los 2 resultados en 2 variables):
    #       # anual, mensual = _construir_paneles_tasas(df_pob, df_homi)
    # ==============================================================================
    # 1. Filtramos solo Ecuador continental (`~es_galapagos`) y años `2010..2024` (218 x 15 = 3,270 filas).
    pob_cont = (
        df_poblacion.loc[
            (~df_poblacion["es_galapagos"])
            & (df_poblacion["anio"].between(ANIO_INICIO_POBLACION, ANIO_FIN_TASAS))
        ]
        .drop(columns=["es_galapagos"])
        .copy()
    )
    # `.where(condicion, valor_si_falso)`: deja `"plan_2010_2023"` donde `anio <= 2023` y pone `"extension_2024"` en 2024.
    pob_cont["ventana_tesis"] = pd.Series(
        "plan_2010_2023", index=pob_cont.index, dtype="string"
    ).where(pob_cont["anio"] <= ANIO_FIN_VENTANA_PLAN, "extension_2024").astype("string")

    # 2. Panel ANUAL: contamos homicidios por `(dpa_canton, anio)` y los pegamos a la plantilla balanceada `pob_cont`.
    conteo_anual = (
        df_homi_homologado.groupby(["dpa_canton", "anio"], observed=True)
        .size()
        .rename("homicidios")
        .reset_index()
    )
    df_anual = pob_cont.merge(
        conteo_anual,
        on=["dpa_canton", "anio"],
        how="left",
        validate="one_to_one",
    )
    df_anual["homicidios"] = df_anual["homicidios"].fillna(0).astype("int64")
    df_anual["tasa_anual_100k"] = (
        (df_anual["homicidios"] / df_anual["poblacion"]) * 100_000.0
    ).astype("float64")
    for col in (*COLUMNAS_TERRITORIALES, "tipo_serie_poblacion", "ventana_tesis"):
        df_anual[col] = df_anual[col].astype("string")
    df_anual["anio"] = df_anual["anio"].astype("int64")
    df_anual["poblacion"] = df_anual["poblacion"].astype("int64")
    df_anual = (
        df_anual[list(COLUMNAS_TASAS_ANUAL)]
        .sort_values(["dpa_canton", "anio"])
        .reset_index(drop=True)
    )

    # 3. Panel MENSUAL: expandimos cada cantón-año a 12 meses (`how="cross"`) -> 3,270 x 12 = 39,240 filas.
    df_meses = pd.DataFrame({"mes": pd.Series(range(1, 13), dtype="int64")})
    base_mensual = pob_cont.merge(df_meses, how="cross")
    conteo_mensual = (
        df_homi_homologado.groupby(["dpa_canton", "anio", "mes"], observed=True)
        .size()
        .rename("homicidios")
        .reset_index()
    )
    df_mensual = base_mensual.merge(
        conteo_mensual,
        on=["dpa_canton", "anio", "mes"],
        how="left",
        validate="one_to_one",
    )
    df_mensual["homicidios"] = df_mensual["homicidios"].fillna(0).astype("int64")
    df_mensual["tasa_mensual_no_anualizada_100k"] = (
        (df_mensual["homicidios"] / df_mensual["poblacion"]) * 100_000.0
    ).astype("float64")
    df_mensual["periodo"] = (
        df_mensual["anio"].astype("string")
        + "-"
        + df_mensual["mes"].astype("string").str.zfill(2)
    ).astype("string")
    for col in (*COLUMNAS_TERRITORIALES, "periodo", "tipo_serie_poblacion", "ventana_tesis"):
        df_mensual[col] = df_mensual[col].astype("string")
    df_mensual["anio"] = df_mensual["anio"].astype("int64")
    df_mensual["mes"] = df_mensual["mes"].astype("int64")
    df_mensual["poblacion"] = df_mensual["poblacion"].astype("int64")
    df_mensual = (
        df_mensual[list(COLUMNAS_TASAS_MENSUAL)]
        .sort_values(["dpa_canton", "anio", "mes"])
        .reset_index(drop=True)
    )

    return df_anual, df_mensual


def _construir_capa_continental_gpkg(
    gdf_raw: gpd.GeoDataFrame,
    dimension_221: pd.DataFrame,
) -> tuple[gpd.GeoDataFrame, tuple[tuple[str, str, str], ...], int, int]:
    """Toma los 224 polígonos (figuras cerradas del mapa) 
    sin limpiar de gdf_raw (en metros, proyección EPSG:32717) y 
    arma la capa continental de 218 polígonos actuales lista para 
    exportarse después a GeoPackage (.gpkg, formato moderno de mapa 
    en un solo archivo) y cruzarse 1:N (1 cantón por varias filas de años o meses) 
    con las tablas de tasas. Para finalmente obtener y devolver unas asociacioens 
    limpias sin duplicados.

    Qué pasos geométricos aplica (en este orden):
    1. Revisa y repara cada figura de entrada con _asegurar_poligono() (incluidas las de
       Galápagos antes de descartarlas).
    2. Descarta los 3 polígonos de Galápagos (código provincial "20").
    3. Reasigna las 3 antiguas Zonas No Delimitadas (código provincial "90", territorios
       sin límite definitivo en el mapa base) al código de su cantón destino según tus
       comentarios: Las Golondrinas (9001) -> 1003, Manga del Cura (9003) -> 1304 y
       El Piedrero (9004) -> 0304.
    4. Recodifica La Concordia de "0808" a "2302" (PUENTE_LA_CONCORDIA).
    5. Aplica dissolve(by="dpa_canton") ("disolver": funde en una sola figura los
       polígonos que comparten el mismo código, borrando el borde interno entre el cantón
       y su antigua zona sin límite, como pegar dos piezas de rompecabezas).
    6. Vuelve a revisar la validez geométrica tras fundir y deja solo las 3 columnas de
       COLUMNAS_GPKG ("dpa_canton", "dpa_canton_shp", "geometry") en EPSG:32717.
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_construir_capa_continental_gpkg(...)`
    # ==============================================================================
    #
    # A. GLOSARIO COMPACTO (origen, traducción/significado y por qué existe):
    #
    # - `gdf_raw`: parámetro de entrada tipo `gpd.GeoDataFrame` (tabla espacial con
    #   columna de dibujos de mapa de la librería `GeoPandas`, alias `gpd`); `raw` =
    #   "en crudo" (los 224 polígonos originales devueltos por `_cargar_catalogo_dpa_shapefile`,
    #   en proyección `EPSG:32717` = código estándar del catálogo EPSG, European Petroleum
    #   Survey Group, en metros para UTM zona 17 sur —Universal Transverse Mercator—);
    #   aporta las geometrías intactas que aquí se limpian y fusionan.
    # - `dimension_221`: parámetro tipo `pd.DataFrame` (tabla de filas y columnas de
    #   `pandas`, alias `pd`) devuelto por `_leer_poblacion_excel` con los 221 cantones;
    #   aporta el código oficial y el rastro histórico `dpa_canton_shp` de cada cantón.
    # - `CRS` (`gdf_raw.crs`) y `EPSG_SALIDA`: `CRS` = Coordinate Reference System
    #   (sistema de referencia de coordenadas); `EPSG_SALIDA` es la constante global
    #   esperada (`32717`); si el mapa llega sin CRS o en otro sistema (`!=`, distinto
    #   de), detiene la función con `ValueError` (error de valor inválido).
    # - `geometrias_reparadas_entrada` y `geometrias_reparadas_post_dissolve`: dos
    #   contadores enteros (`int`) que cuentan cuántas figuras cumplieron
    #   `necesita_reparar` (`is None` = vacía/inexistente, `is_empty` = sin dibujo,
    #   `not is_valid` = borde roto o cruzado, o `geom_type not in {"Polygon", "MultiPolygon"}`,
    #   donde `Polygon` es un contorno cerrado y `MultiPolygon` agrupa varios contornos
    #   del mismo cantón, `not in` = no está dentro de, `{...}` = conjunto `set` sin
    #   repetidos) antes y después de disolver; sirven para documentar reparaciones.
    # - `geoms_limpias`, `geoms_post` y `BaseGeometry`: listas (`list` entre corchetes)
    #   con las figuras devueltas por `_asegurar_poligono(geom)` (`BaseGeometry` es el
    #   tipo general de la librería geométrica `Shapely` para cualquier figura de mapa);
    #   se cargan de vuelta en el mapa con `.set_geometry(..., crs=gdf_raw.crs)`.
    # - `dim_cont` y `lookup_cont`: `dim_cont` filtra `dimension_221` quitando Galápagos
    #   con `~` (operador "NO" que invierte verdadero/falso) y `.copy()` (copia aparte);
    #   `lookup_cont` (`lookup` = tabla de consulta rápida, `cont` = continental) es un
    #   `dict` (diccionario clave -> valor) `(provincia, canton) -> dpa_canton` armado
    #   con `.itertuples(index=False)` (recorre filas sin el número de fila); sirve para
    #   encontrar al instante el código destino de cada antigua zona no delimitada.
    # - `dpa_provin_lista`, `dpa_canton_lista`, `canton_norm_lista`: tres `list` locales
    #   que formatean códigos a 2 y 4 dígitos con ceros a la izquierda y reparan nombres
    #   sucios (`reparar_shp=True` corrige la Ñ dañada `Ð -> N` en `DPA_DESCAN`, columna
    #   del shapefile = mapa digital `.shp`, de *shape* = "forma"); `DPA` = División
    #   Político-Administrativa (códigos oficiales de provincias y cantones del Ecuador).
    # - `ex_znd_disueltas`, `dpa_asignado`, `conservar_fila` y `zip(...)`: tres listas
    #   construidas al recorrer en paralelo las 3 listas anteriores usando `zip` (las
    #   empareja elemento a elemento, como cerrar una cremallera); `ex_znd_disueltas`
    #   guarda tríos `(codigo_90xx, nombre_znd, dpa_canton_destino)` (`ZND` = Zona No
    #   Delimitada), `dpa_asignado` guarda el código final para disolver y `conservar_fila`
    #   guarda `bool` (`True` verdadero / `False` falso: `False` solo en las 3 filas de
    #   Galápagos). `continue` salta el resto de la vuelta del ciclo para ir a la siguiente.
    # - `_sustento` y `MAPEO_ZONAS_NO_DELIMITADAS_SHP`: constante global con 3 datos por
    #   antigua zona `(provincia, canton, texto_legal)`; el guion bajo `_` delante de
    #   `_sustento` es una convención de Python para avisar que ese tercer dato se
    #   recibe pero no se usa en esta función.
    # - `gdf_filtrado` y `gdf_disuelto` (`.dissolve(by="dpa_canton", as_index=False)`):
    #   primero se dejan solo `["dpa_canton", "geometry"]` para no mezclar columnas
    #   viejas `DPA_*`; luego `.dissolve` (`by` = "por", `as_index=False` = deja
    #   `dpa_canton` como columna normal y no como etiqueta de fila) fusiona las figuras
    #   que comparten código, bajando de 221 a 218 polígonos.
    # - `puente_shp` y `.merge(..., how="left", validate="one_to_one")`: cruce (parecido
    #   a BUSCARV de Excel) que pega `dpa_canton_shp` (`"0808"` en La Concordia, igual
    #   al código actual en los otros 217); `how="left"` (unión izquierda: conserva los
    #   218 polígonos) y `validate="one_to_one"` (candado "uno a uno": frena si algún
    #   lado repite códigos).
    # - `COLUMNAS_GPKG` y `gdf_final`: constante global `("dpa_canton", "dpa_canton_shp",
    #   "geometry")` (tipo `tuple` = lista fija); `gdf_final` es el `GeoDataFrame` limpio
    #   de 218 polígonos convertido a `string` (texto), ordenado con `.sort_values(...)`,
    #   renumerado desde 0 con `.reset_index(drop=True)` (`drop=True` descarta el índice
    #   viejo) y reenvuelto con `gpd.GeoDataFrame(..., geometry="geometry", crs=gdf_raw.crs)`
    #   para garantizar qué columna es el mapa y cuál es su proyección.
    #
    # B. EJEMPLO MAESTRO (muestra ilustrativa; coordenadas `(x y, ...)` y orden de filas
    #    ficticios porque no se lee el archivo real; los códigos `9001->1003`, `9003->1304`,
    #    `9004->0304`, `0808->2302` y los conteos `224 -> 218`, `1`, `0` vienen de tus notas):
    #
    #    1. LO QUE ENTRA (ya en RAM = memoria temporal de trabajo; NO lee del disco):
    #       - `gdf_raw` (224 polígonos en EPSG:32717):
    #           * 218 cantones continentales (incluye La Concordia con código `'0808'`
    #             y los cantones destino `'0304'`, `'1003'`, `'1304'`).
    #           * 3 cantones de Galápagos (provincia `'20'`, ej. `'2001'`).
    #           * 3 antiguas Zonas No Delimitadas: `'9001'` (Las Golondrinas),
    #             `'9003'` (Manga del Cura) y `'9004'` (El Piedrero).
    #       - `dimension_221` (221 filas en RAM, donde `'2302'` trae `dpa_canton_shp='0808'`).
    #
    #    2. QUÉ PASA PASO A PASO (todo en RAM):
    #       - Paso 1: revisa las 224 figuras; repara 1 inválida (sube contador a `1`).
    #       - Paso 2: recorre las 224 filas y etiqueta `dpa_asignado` y `conservar_fila`:
    #           * `'2001'` (Galápagos)       -> `conservar_fila = False` (se descarta)
    #           * `'9001'` (Las Golondrinas) -> `dpa_asignado = '1003'`, `True`
    #           * `'9003'` (Manga del Cura)  -> `dpa_asignado = '1304'`, `True`
    #           * `'9004'` (El Piedrero)     -> `dpa_asignado = '0304'`, `True`
    #           * `'0808'` (La Concordia)    -> `dpa_asignado = '2302'`, `True`
    #           * Resto (217 cantones)       -> conserva su código, `True`
    #       - Paso 3: filtra los 3 de Galápagos (quedan 221) y ejecuta `dissolve(by="dpa_canton")`:
    #           * `'0304'` + `'9004'` -> 1 solo polígono `'0304'`
    #           * `'1003'` + `'9001'` -> 1 solo polígono `'1003'`
    #           * `'1304'` + `'9003'` -> 1 solo polígono `'1304'`
    #           Total: `221 - 3 = 218` polígonos continentales.
    #       - Paso 4: vuelve a revisar validez geométrica tras fundir (0 reparaciones aquí),
    #         pega `dpa_canton_shp` (`'0808'` para `'2302'`, igual al código en los otros 217),
    #         ordena por `dpa_canton` y renumera índices desde 0.
    #
    #    3. APROXIMADO VISUAL DE LO QUE DEVUELVE (1 `tuple` con 4 objetos en RAM):
    #       Nota: esto es solo un aproximado para imaginar la salida; el `GeoDataFrame`
    #       real dentro de Python es más completo (218 filas, vértices exactos, índices
    #       propios y CRS EPSG:32717). NO guarda ni edita archivos `.gpkg`, `.shp`, Excel
    #       ni `.md` (texto Markdown) en el disco. (`...` = filas omitidas; el primer
    #       número es el índice de fila desde 0, NO es una columna.)
    #       (
    #         gdf_final,       # GeoDataFrame: 218 filas x 3 cols (EPSG:32717):
    #                          # [ (0,   '0101', '0101', POLYGON((x y, ...))),
    #                          #   (..., '1003', '1003', POLYGON((x y, ...))), # ya con 9001 fundida
    #                          #   (..., '2302', '0808', POLYGON((x y, ...))), ... ]
    #
    #         ex_znd_disueltas,# tuple fija de 3 tuplas (codigo_90xx, nombre, destino):
    #                          # ( ('9001', 'LAS GOLONDRINAS', '1003'), #'9001' ('LAS GOLONDRINAS') → se integra en '1003' (Cotacachi, Imbabura).
    #                          #   ('9003', 'MANGA DEL CURA',  '1304'),
    #                          #   ('9004', 'EL PIEDRERO',     '0304') )
    #
    #         1,               # int: geometrias_reparadas_entrada (cifra de tus comentarios)
    #         0,               # int: geometrias_reparadas_post_dissolve
    #       )
    #       # Uso en Python (desempaquetado: reparte los 4 objetos en 4 variables):
    #       # gdf_cont, znd_ok, rep_in, rep_post = _construir_capa_continental_gpkg(gdf_raw, dim_221)
    # ==============================================================================
    if gdf_raw.crs is None or gdf_raw.crs.to_epsg() != EPSG_SALIDA:
        epsg_detectado = gdf_raw.crs.to_epsg() if gdf_raw.crs is not None else None
        raise ValueError(
            f"CRS invalido en gdf_raw: se esperaba EPSG:{EPSG_SALIDA}, se detecto {epsg_detectado}."
        )

    gdf = gdf_raw.copy()
    # Paso 1: Revisamos y reparamos cada geometría de entrada ANTES de disolver.
    geometrias_reparadas_entrada = 0
    geoms_limpias: list[BaseGeometry] = []
    for geom in gdf.geometry:
        necesita_reparar = (
            geom is None
            or geom.is_empty
            or not geom.is_valid
            or geom.geom_type not in {"Polygon", "MultiPolygon"}
        )
        if necesita_reparar:
            geometrias_reparadas_entrada += 1
        geoms_limpias.append(_asegurar_poligono(geom))
    gdf = gdf.set_geometry(geoms_limpias, crs=gdf_raw.crs)

    dim_cont = dimension_221.loc[~dimension_221["es_galapagos"]].copy()
    lookup_cont: dict[tuple[str, str], str] = {
        (str(row.provincia), str(row.canton)): str(row.dpa_canton)
        for row in dim_cont.itertuples(index=False)
    }

    dpa_provin_lista = [_formatear_codigo_dpa(v, 2) for v in gdf["DPA_PROVIN"]]
    dpa_canton_lista = [_formatear_codigo_dpa(v, 4) for v in gdf["DPA_CANTON"]]
    canton_norm_lista = [_normalizar_clave(v, reparar_shp=True) for v in gdf["DPA_DESCAN"]]

    ex_znd_disueltas: list[tuple[str, str, str]] = []
    dpa_asignado: list[str] = []
    conservar_fila: list[bool] = []

    for dpa_prov, dpa_cant, cant_norm in zip(dpa_provin_lista, dpa_canton_lista, canton_norm_lista):
        if dpa_prov == DPA_PROVIN_GALAPAGOS:
            dpa_asignado.append(dpa_cant)
            conservar_fila.append(False)
            continue

        if dpa_prov == DPA_PROVIN_ZND:
            if cant_norm not in MAPEO_ZONAS_NO_DELIMITADAS_SHP:
                raise ValueError(
                    f"Poligono ex-ZND no mapeado en MAPEO_ZONAS_NO_DELIMITADAS_SHP: ({dpa_cant}, {cant_norm!r})."
                )
            # `MAPEO_ZONAS_NO_DELIMITADAS_SHP` guarda 3 datos: `(provincia, canton, texto_de_ley)`.
            # El guion bajo en `_sustento` avisa que aquí solo usamos provincia y cantón (la ley no se usa aquí).
            prov_dest, canton_dest, _sustento = MAPEO_ZONAS_NO_DELIMITADAS_SHP[cant_norm]
            dpa_dest = lookup_cont.get((prov_dest, canton_dest))
            if dpa_dest is None:
                raise ValueError(
                    f"Destino continental inexistente para ex-ZND {cant_norm!r}: ({prov_dest}, {canton_dest})."
                )
            ex_znd_disueltas.append((dpa_cant, cant_norm, dpa_dest))
            dpa_asignado.append(dpa_dest)
            conservar_fila.append(True)
            continue

        if dpa_cant == PUENTE_LA_CONCORDIA["dpa_canton_shp"]:
            dpa_asignado.append(PUENTE_LA_CONCORDIA["dpa_canton"])
        else:
            dpa_asignado.append(dpa_cant)
        conservar_fila.append(True)

    # Paso 3: Filtramos Galápagos y fundimos (`dissolve`) los polígonos que comparten `dpa_canton`.
    gdf["dpa_canton"] = pd.Series(dpa_asignado, index=gdf.index, dtype="string")
    gdf_filtrado = gdf.loc[conservar_fila, ["dpa_canton", "geometry"]].copy()
    gdf_disuelto = gdf_filtrado.dissolve(by="dpa_canton", as_index=False)

    # Paso 4: Volvemos a verificar/reparar validez topológica tras el `dissolve`.
    geometrias_reparadas_post_dissolve = 0
    geoms_post: list[BaseGeometry] = []
    for geom in gdf_disuelto.geometry:
        necesita_reparar = (
            geom is None
            or geom.is_empty
            or not geom.is_valid
            or geom.geom_type not in {"Polygon", "MultiPolygon"}
        )
        if necesita_reparar:
            geometrias_reparadas_post_dissolve += 1
        geoms_post.append(_asegurar_poligono(geom))
    gdf_disuelto = gdf_disuelto.set_geometry(geoms_post, crs=gdf_raw.crs)

    puente_shp = dim_cont[["dpa_canton", "dpa_canton_shp"]].copy()
    gdf_final = gdf_disuelto.merge(
        puente_shp,
        on="dpa_canton",
        how="left",
        validate="one_to_one",
    )
    gdf_final["dpa_canton"] = gdf_final["dpa_canton"].astype("string")
    gdf_final["dpa_canton_shp"] = gdf_final["dpa_canton_shp"].astype("string")
    gdf_final = gdf_final[list(COLUMNAS_GPKG)].sort_values("dpa_canton").reset_index(drop=True)
    gdf_final = gpd.GeoDataFrame(gdf_final, geometry="geometry", crs=gdf_raw.crs)

    return (
        gdf_final,
        tuple(sorted(ex_znd_disueltas)),
        geometrias_reparadas_entrada,
        geometrias_reparadas_post_dissolve,
    )


# ── ETAPA 3: Compuerta de validación cruzada en memoria (ANTES de escribir en disco) ──


def _validar_invariantes_cruzados(
    df_poblacion: pd.DataFrame,
    df_tasas_anual: pd.DataFrame,
    df_tasas_mensual: pd.DataFrame,
    gdf_continental: gpd.GeoDataFrame,
    df_homi_homologado: pd.DataFrame,
    catalogo_dpa_shp: pd.DataFrame,
    *,
    reglas_excel_aplicadas: tuple[tuple[str, str, str], ...],
    ex_znd_disueltas: tuple[tuple[str, str, str], ...],
    geometrias_reparadas_entrada: int,
    geometrias_reparadas_post_dissolve: int,
    homicidios_la_concordia: int,
) -> ResumenValidacion:
    """Compuerta final de control de calidad en memoria RAM: verifica que los 4 artefactos
    encajen entre sí al 100% ANTES de tocar el disco duro. Si falla una sola regla, lanza un
    `ValueError` con la lista completa de fallos y evita que se guarden archivos corruptos.

    ¿Por qué NO usa `assert` sino `if ...: errores.append(...)`?
    1. Si alguien ejecuta Python con optimización (`python -O`), Python desactiva los `assert`,
       mientras que los `if` + `ValueError` SIEMPRE protegen los datos.
    2. Un `assert` se detiene en el primer error; acumular en `errores` te muestra TODOS los
       problemas encontrados de una sola vez.

    ¿Qué 10 invariantes revisa?
    1. Cardinalidades exactas (`5,746`, `3,270`, `39,240`, `218`).
    2. Esquemas exactos de columnas y `0` nulos en los 4 artefactos.
    3. `0` duplicados en las llaves primarias de cada artefacto.
    4. Toda `poblacion > 0`, `homicidios >= 0` y tasas `>= 0`.
    5. Conservación exacta de homicidios (`sum(anual) == sum(mensual) == 38,565`).
    6. Cierre aditivo mensual vs. anual (`max(|suma_12_meses - tasa_anual|) <= 1e-9`).
    7. Exactamente los mismos `218` códigos `dpa_canton` en población continental, anual, mensual y `.gpkg`.
    8. Todos los `218` códigos puente `dpa_canton_shp` presentes en el shapefile original.
    9. CRS del `.gpkg` igual a `EPSG:32717`.
    10. 100% de geometrías válidas, no vacías y estrictamente `Polygon`/`MultiPolygon`.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO DE `_validar_invariantes_cruzados(...)`
    # ==============================================================================
    # GLOSARIO DE PARÁMETROS Y VARIABLES (de dónde salen, por qué existen y traducción):
    # - `df_poblacion`, `df_tasas_anual`, `df_tasas_mensual`, `gdf_continental`: los 4 productos recién
    #   construidos en Etapas 1 y 2 (aún viven solo en memoria RAM, nada se ha guardado en disco).
    # - `df_homi_homologado` / `catalogo_dpa_shp`: entradas de referencia de Etapa 1 para auditar
    #   que no se perdió ni un homicidio ni un código del shapefile por el camino.
    # - `TOLERANCIA_ADITIVA_TASAS`: constante global `1e-9` definida arriba (margen máximo de error
    #   decimal permitido al comparar la suma de los 12 meses contra la tasa anual).
    # - `max_error_aditivo`: el error máximo real observado entre las 3,270 parejas `(cantón, año)`
    #   (en los datos reales vale `5.684e-14`, 17 millones de veces menor que `1e-9`!).
    # - `how="outer"` (en `comparacion`): ("unión externa completa") si faltara una pareja `(dpa_canton, anio)`
    #   en alguno de los dos paneles, aparecería un `NaN` y lo pillaríamos de inmediato.
    # - `cantones_sin_homicidios`: calcula qué cantones continentales sumaron `0` homicidios en los 15 años
    #   (5 cantones en los datos reales: Oña, San Pedro de Huaca, Penipe, Marcabelí y Quero).
    #
    # EJEMPLO DE EJECUCIÓN:
    #   - Si todo cuadra -> devuelve `ResumenValidacion(total_homicidios=38565, max_error_aditivo_tasas=5.684e-14, ...)`.
    #   - Si faltara 1 fila en `df_tasas_anual` o sobrara 1 homicidio -> lanza `ValueError` detallando cada fallo.
    # ==============================================================================
    errores: list[str] = []

    # 1. Cardinalidades (número exacto de filas esperado en cada artefacto).
    n_anios_pob = ANIO_FIN_POBLACION - ANIO_INICIO_POBLACION + 1
    n_anios_tasas = ANIO_FIN_TASAS - ANIO_INICIO_POBLACION + 1
    esperado_pob = NUM_CANTONES_TOTALES * n_anios_pob
    esperado_anual = NUM_CANTONES_CONTINENTALES * n_anios_tasas
    esperado_mensual = NUM_CANTONES_CONTINENTALES * n_anios_tasas * 12

    if len(df_poblacion) != esperado_pob:
        errores.append(f"Cardinalidad df_poblacion invalida: {len(df_poblacion)} != {esperado_pob}.")
    if len(df_tasas_anual) != esperado_anual:
        errores.append(
            f"Cardinalidad df_tasas_anual invalida: {len(df_tasas_anual)} != {esperado_anual}."
        )
    if len(df_tasas_mensual) != esperado_mensual:
        errores.append(
            f"Cardinalidad df_tasas_mensual invalida: {len(df_tasas_mensual)} != {esperado_mensual}."
        )
    if len(gdf_continental) != NUM_CANTONES_CONTINENTALES:
        errores.append(
            f"Cardinalidad gdf_continental invalida: {len(gdf_continental)} != {NUM_CANTONES_CONTINENTALES}."
        )

    for nombre, df_obj, cols_esp in (
        ("df_poblacion", df_poblacion, COLUMNAS_POBLACION),
        ("df_tasas_anual", df_tasas_anual, COLUMNAS_TASAS_ANUAL),
        ("df_tasas_mensual", df_tasas_mensual, COLUMNAS_TASAS_MENSUAL),
        ("gdf_continental", gdf_continental, COLUMNAS_GPKG),
    ):
        if tuple(df_obj.columns) != cols_esp:
            errores.append(
                f"Esquema de columnas invalido en {nombre}: {tuple(df_obj.columns)} != {cols_esp}."
            )
        nulos_total = int(df_obj.isna().sum().sum())
        if nulos_total > 0:
            errores.append(f"Se detectaron {nulos_total} valores nulos en {nombre}.")

    for nombre, df_obj, llave in (
        ("df_poblacion", df_poblacion, ["dpa_canton", "anio"]),
        ("df_tasas_anual", df_tasas_anual, ["dpa_canton", "anio"]),
        ("df_tasas_mensual", df_tasas_mensual, ["dpa_canton", "anio", "mes"]),
        ("gdf_continental", gdf_continental, ["dpa_canton"]),
    ):
        dups = int(df_obj.duplicated(subset=llave).sum())
        if dups > 0:
            errores.append(f"Se detectaron {dups} llaves duplicadas en {nombre} ({llave}).")

    for nombre, df_obj in (
        ("df_poblacion", df_poblacion),
        ("df_tasas_anual", df_tasas_anual),
        ("df_tasas_mensual", df_tasas_mensual),
    ):
        if bool((df_obj["poblacion"] <= 0).any()):
            errores.append(f"Se detectaron poblaciones <= 0 en {nombre}.")

    for nombre, df_obj, col_tasa in (
        ("df_tasas_anual", df_tasas_anual, "tasa_anual_100k"),
        ("df_tasas_mensual", df_tasas_mensual, "tasa_mensual_no_anualizada_100k"),
    ):
        if bool((df_obj["homicidios"] < 0).any()):
            errores.append(f"Se detectaron homicidios negativos en {nombre}.")
        if bool((df_obj[col_tasa] < 0).any()):
            errores.append(f"Se detectaron tasas negativas en {nombre}.{col_tasa}.")

    total_homi_raw = int(len(df_homi_homologado))
    total_homi_anual = int(df_tasas_anual["homicidios"].sum())
    total_homi_mensual = int(df_tasas_mensual["homicidios"].sum())
    if total_homi_anual != total_homi_raw:
        errores.append(
            f"Conservacion anual rota: sum(anual)={total_homi_anual} != homicidios={total_homi_raw}."
        )
    if total_homi_mensual != total_homi_raw:
        errores.append(
            f"Conservacion mensual rota: sum(mensual)={total_homi_mensual} != homicidios={total_homi_raw}."
        )

    # 6. Cierre aditivo mensual vs. anual: por cada cantón y año, sumar los 12 meses debe dar el anual.
    cierre_mensual = (
        df_tasas_mensual.groupby(["dpa_canton", "anio"], observed=True)
        .agg(
            homicidios_mes=("homicidios", "sum"),
            tasa_mes_sum=("tasa_mensual_no_anualizada_100k", "sum"),
        )
        .reset_index()
    )
    comparacion = df_tasas_anual[["dpa_canton", "anio", "homicidios", "tasa_anual_100k"]].merge(
        cierre_mensual,
        on=["dpa_canton", "anio"],
        how="outer",
        validate="one_to_one",
    )
    if bool(comparacion.isna().any().any()):
        errores.append("Desalineacion de llaves (dpa_canton, anio) entre panel anual y mensual.")
        max_error_aditivo = float("inf")
    else:
        if bool((comparacion["homicidios"] != comparacion["homicidios_mes"]).any()):
            errores.append("Descuadre de homicidios por (dpa_canton, anio) entre anual y mensual.")
        max_error_aditivo = float(
            (comparacion["tasa_mes_sum"] - comparacion["tasa_anual_100k"]).abs().max()
        )
        if max_error_aditivo > TOLERANCIA_ADITIVA_TASAS:
            errores.append(
                f"Cierre aditivo mensual-anual excede tolerancia: "
                f"{max_error_aditivo:.3e} > {TOLERANCIA_ADITIVA_TASAS:.1e}."
            )

    set_pob_cont = set(
        df_poblacion.loc[~df_poblacion["es_galapagos"], "dpa_canton"].astype(str).unique()
    )
    set_anual = set(df_tasas_anual["dpa_canton"].astype(str).unique())
    set_mensual = set(df_tasas_mensual["dpa_canton"].astype(str).unique())
    set_gpkg = set(gdf_continental["dpa_canton"].astype(str).unique())
    if not (
        len(set_pob_cont) == NUM_CANTONES_CONTINENTALES
        and set_pob_cont == set_anual == set_mensual == set_gpkg
    ):
        errores.append(
            "Los conjuntos de 218 dpa_canton continentales no coinciden exactamente entre "
            "poblacion, panel anual, panel mensual y GeoPackage."
        )

    catalogo_shp_set = set(catalogo_dpa_shp["dpa_canton_shp"].astype(str).unique())
    for nombre, df_obj in (
        ("df_tasas_anual", df_tasas_anual),
        ("df_tasas_mensual", df_tasas_mensual),
        ("gdf_continental", gdf_continental),
    ):
        codigos_shp = set(df_obj["dpa_canton_shp"].dropna().astype(str).unique())
        faltantes_shp = sorted(codigos_shp - catalogo_shp_set)
        if faltantes_shp or len(codigos_shp) != NUM_CANTONES_CONTINENTALES:
            errores.append(
                f"Integridad dpa_canton_shp invalida en {nombre}: "
                f"unicos={len(codigos_shp)}, faltantes={faltantes_shp}."
            )

    if gdf_continental.crs is None or gdf_continental.crs.to_epsg() != EPSG_SALIDA:
        epsg_gpkg = gdf_continental.crs.to_epsg() if gdf_continental.crs is not None else None
        errores.append(
            f"CRS invalido en gdf_continental: esperado EPSG:{EPSG_SALIDA}, detectado {epsg_gpkg}."
        )
    if not bool(gdf_continental.geometry.is_valid.all()):
        errores.append("Existen geometrias invalidas en gdf_continental.")
    if not bool((~gdf_continental.geometry.is_empty).all()):
        errores.append("Existen geometrias vacias en gdf_continental.")
    if not bool(gdf_continental.geometry.geom_type.isin({"Polygon", "MultiPolygon"}).all()):
        tipos = sorted(gdf_continental.geometry.geom_type.unique().tolist())
        errores.append(f"Tipos de geometria no poligonales en gdf_continental: {tipos}.")

    if errores:
        raise ValueError("Errores en validacion cruzada:\n- " + "\n- ".join(errores))

    totales_canton = (
        df_tasas_anual.groupby(["dpa_canton", "provincia", "canton"], observed=True)["homicidios"]
        .sum()
        .reset_index()
    )
    sin_homi_df = totales_canton.loc[totales_canton["homicidios"] == 0].sort_values("dpa_canton")
    cantones_sin_homicidios = tuple(
        f"{row.dpa_canton} - {row.provincia} / {row.canton}"
        for row in sin_homi_df.itertuples(index=False)
    )

    return ResumenValidacion(
        total_homicidios=total_homi_raw,
        max_error_aditivo_tasas=max_error_aditivo,
        cantones_sin_homicidios=cantones_sin_homicidios,
        reglas_excel_aplicadas=reglas_excel_aplicadas,
        ex_znd_disueltas=ex_znd_disueltas,
        geometrias_reparadas_entrada=geometrias_reparadas_entrada,
        geometrias_reparadas_post_dissolve=geometrias_reparadas_post_dissolve,
        homicidios_la_concordia=homicidios_la_concordia,
    )


# ── ETAPA 4: Renderizado determinista, escritura segura en disco e interfaz CLI ──


def _renderizar_reporte_verificacion(
    df_poblacion: pd.DataFrame,
    df_tasas_anual: pd.DataFrame,
    df_tasas_mensual: pd.DataFrame,
    gdf_continental: gpd.GeoDataFrame,
    validacion: ResumenValidacion,
    *,
    excel_path: Path,
    homi_path: Path,
    shp_path: Path,
    output_dir: Path,
    report_path: Path,
) -> str:
    """Compuerta final de control de calidad en memoria RAM 
    (memoria temporal de trabajo): comprueba que las 4 tablas construidas 
    encajen entre sí antes de guardar ningún archivo en el disco duro. 
    Si falla al menos una regla, lanza un ValueError (error de valor inválido) 
    con la lista de fallos detectados y frena el proceso para no guardar archivos dañados.

    Por qué NO usa `assert` sino `if ...: errores.append(...)`:
    1. En Python, al ejecutar en modo optimizado (`python -O`), el compilador omite las
       instrucciones `assert`, mientras que `if` + `ValueError` siempre permanecen activos.
    2. Un `assert` se detiene en el primer fallo; acumular mensajes en la lista `errores`
       permite ver varios problemas juntos (salvo si falta una columna o hay llaves
       duplicadas en el panel anual, casos que interrumpen antes con KeyError o MergeError).

    Qué 10 reglas (invariantes: condiciones que nunca deben romperse) comprueba:
    1. Cantidades exactas de filas (cardinalidades: 5,746; 3,270; 39,240 y 218).
    2. Nombres y orden exacto de columnas, y 0 valores vacíos en las 4 tablas.
    3. 0 filas duplicadas en la llave primaria (combinación única identificadora) de cada tabla.
    4. Toda población > 0, homicidios >= 0 y tasas >= 0.
    5. Conservación exacta de homicidios: sum(anual) == sum(mensual) == len(df_homi_homologado)
       (38,565 según las notas de tus comentarios).
    6. Cierre aditivo mensual vs. anual: para cada cantón y año, la diferencia máxima entre
       sumar las 12 tasas mensuales y la tasa anual no supera TOLERANCIA_ADITIVA_TASAS (1e-9).
    7. Exactamente los mismos 218 códigos dpa_canton en población continental, anual,
       mensual y capa espacial.
    8. Los 218 códigos puente dpa_canton_shp existen dentro del catálogo del shapefile original.
    9. Proyección cartográfica (CRS) de gdf_continental igual a EPSG:32717.
    10. Todas las geometrías son válidas, no vacías y de tipo Polygon o MultiPolygon.
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_validar_invariantes_cruzados(...)`
    # ==============================================================================
    #
    # A. GLOSARIO COMPACTO (origen, traducción/significado y por qué existe):
    #
    # - `df_poblacion`, `df_tasas_anual`, `df_tasas_mensual`, `gdf_continental`: los 4
    #   productos recién armados en las Etapas 1 y 2 (3 `pd.DataFrame`, tablas de pandas,
    #   y 1 `gpd.GeoDataFrame`, tabla con dibujos de mapa de GeoPandas); todavía viven
    #   solo en RAM, y aquí se auditan antes de escribirse al disco.
    # - `df_homi_homologado` y `catalogo_dpa_shp`: tablas de referencia de la Etapa 1;
    #   sirven como "testigo" para comprobar que no se perdió ningún homicidio ni se
    #   inventó ningún código histórico del shapefile (mapa digital `.shp`).
    # - `*` (asterisco solo en la firma de la función): separador de Python que obliga a
    #   pasar por nombre (no por posición) los 5 parámetros que vienen después; evita
    #   confundir números enteros parecidos como `geometrias_reparadas_entrada` y
    #   `homicidios_la_concordia`. Esos 5 datos no se validan aquí: solo se reenvían.
    # - `ResumenValidacion`: clase/estructura de salida (definida fuera de este bloque)
    #   que empaqueta en un solo objeto con campos nombrados todas las métricas y listas
    #   de auditoría devueltas cuando las 10 reglas pasan.
    # - `errores`: lista local (`list[str]`, textos entre corchetes) que empieza vacía
    #   y recoge cada fallo con `.append(...)` (añadir al final); al terminar las 10
    #   reglas, `if errores: raise ValueError(...)` une todos los textos con saltos de
    #   línea (`"\n- ".join(errores)`) y detiene el script.
    # - `cardinalidad` (`n_anios_pob`, `n_anios_tasas`, `esperado_*`): cantidad exacta de
    #   filas esperada (`+ 1` incluye ambos extremos: 2035 - 2010 + 1 = 26 años;
    #   2024 - 2010 + 1 = 15 años); `len(...)` cuenta filas y `!=` significa "distinto de".
    # - `tuple(df_obj.columns) != cols_esp` y `.isna().sum().sum()`: `tuple(...)`
    #   congela los nombres de columnas en orden para verificar que coincidan exactamente
    #   (tanto nombres como posición); el primer `.sum()` suma vacíos por columna y el
    #   segundo suma todas las columnas en un único entero total.
    # - `.duplicated(subset=llave).sum()`: marca como verdadero toda fila cuya combinación
    #   de columnas clave (`llave`, ej. `["dpa_canton", "anio"]`) ya apareció antes, y
    #   cuenta cuántas repeticiones hubo (debe ser 0).
    # - `bool((...).any())`: `.any()` pregunta si "al menos una" fila cumple una condición
    #   de error (como población `<= 0` o tasa `< 0`); `bool(...)` fuerza el resultado a
    #   un `True` (verdadero) o `False` (falso) simple de Python.
    # - `total_homi_raw`, `total_homi_anual`, `total_homi_mensual`: tres enteros (`int`)
    #   que comparan el total original de filas (`raw` = crudo ya homologado) contra la
    #   suma de homicidios en el panel anual y en el panel mensual.
    # - `cierre_mensual` y `.agg(...)`: tabla agrupada por `(dpa_canton, anio)` usando
    #   `.groupby(..., observed=True)` y `.agg(...)` (`aggregate` = resumir varias
    #   columnas a la vez: suma `homicidios` y suma `tasa_mensual_no_anualizada_100k`).
    # - `comparacion` con `how="outer"` y `validate="one_to_one"`: unión externa completa
    #   (`outer` = conserva claves de ambos lados aunque falten en uno, dejando `NaN` para
    #   atraparlo con `.isna().any().any()`) y candado `one_to_one` ("uno a uno": verifica
    #   que no haya claves duplicadas en ninguno de los dos lados).
    # - `max_error_aditivo` y `TOLERANCIA_ADITIVA_TASAS`: mayor diferencia absoluta
    #   (`.abs()` quita el signo negativo; `.max()` toma el máximo) entre la suma de las
    #   12 tasas mensuales y la tasa anual en las 3,270 parejas `(cantón, año)`, frente al
    #   límite permitido (`1e-9` = `0.0000000010`, es decir `10` elevado a `-9`). En tu
    #   comentario real figura `5.684e-14`, unas 17,593 veces menor que `1e-9`.
    # - `set(...)`, `==` encadenado y `codigos_shp - catalogo_shp_set`: un `set` es un
    #   conjunto sin repetidos ni orden; `a == b == c == d` comprueba que los 4 conjuntos
    #   tengan exactamente los mismos 218 códigos `dpa_canton` (`DPA` = División
    #   Político-Administrativa), y la resta de conjuntos `-` devuelve los códigos que
    #   estén en `codigos_shp` pero falten en `catalogo_shp_set`.
    # - `CRS`, `EPSG_SALIDA`, `.is_valid.all()`, `.is_empty`, `.geom_type.isin(...)`:
    #   `CRS` = sistema de referencia de coordenadas (proyección esperada `EPSG:32717` en
    #   metros); `.all()` exige que *todas* las filas cumplan (sin excepción) que el borde
    #   sea válido, no vacío y sea `Polygon` (contorno) o `MultiPolygon` (varios contornos
    #   del mismo cantón). `~` invierte verdadero/falso (no vacío).
    # - `totales_canton`, `sin_homi_df`, `cantones_sin_homicidios`: solo se calculan si
    #   `errores` quedó vacío; suman los 15 años por cantón, filtran donde `homicidios == 0`,
    #   ordenan por `dpa_canton` y recorren filas con `.itertuples(index=False)` para armar
    #   una `tuple` (tupla fija) de textos `"CODIGO - PROVINCIA / CANTON"`.
    #
    # B. EJEMPLO MAESTRO (cifras `38,565`, `5.684e-14` y los 5 nombres de cantones
    #    provienen de tus comentarios; `193`, `1`, `0` provienen de tus bloques anteriores;
    #    el resto es solo ilustrativo porque no se leen tus archivos reales):
    #
    #    1. LO QUE ENTRA (todo ya en RAM; NO lee ningún archivo del disco):
    #       - Tablas: `df_poblacion` (5,746 filas), `df_tasas_anual` (3,270 filas),
    #         `df_tasas_mensual` (39,240 filas), `gdf_continental` (218 polígonos).
    #       - Referencias: `df_homi_homologado` (38,565 filas) y `catalogo_dpa_shp`.
    #       - Por nombre (después de `*`): `reglas_excel_aplicadas` (6 tuplas),
    #         `ex_znd_disueltas` (3 tuplas), `geometrias_reparadas_entrada=1`,
    #         `geometrias_reparadas_post_dissolve=0`, `homicidios_la_concordia=193`.
    #
    #    2. QUÉ PASA PASO A PASO (dos caminos posibles, todo en RAM):
    #       - Camino A (todo cuadra):
    #         * Reglas 1-4: 5,746 / 3,270 / 39,240 / 218 filas, columnas exactas, 0 nulos,
    #           0 duplicados, poblaciones > 0, homicidios y tasas >= 0.
    #         * Regla 5: 38,565 == 38,565 == 38,565.
    #         * Regla 6: mayor diferencia |suma_12_meses - tasa_anual| = 5.684e-14 <= 1e-9.
    #         * Reglas 7-10: mismos 218 códigos `dpa_canton`, los 218 `dpa_canton_shp`
    #           presentes en el catálogo, CRS EPSG:32717 y 218 polígonos válidos.
    #         * Calcula `cantones_sin_homicidios` (5 cantones según tu comentario).
    #       - Camino B (ejemplo si fallan 2 reglas: faltan 1 fila anual y sobra 1 homicidio):
    #         * Regla 1 añade: "Cardinalidad df_tasas_anual invalida: 3269 != 3270."
    #         * Regla 5 añade: "Conservacion anual rota: sum(anual)=38566 != homicidios=38565."
    #         * Al llegar a `if errores:`, lanza ValueError con ambos mensajes juntos y
    #           frena el programa antes de que otra etapa guarde archivos en el disco.
    #
    #    3. APROXIMADO VISUAL DE LO QUE DEVUELVE (Camino A, solo en RAM):
    #       Nota: esto es solo un aproximado; `ResumenValidacion` real incluye completos
    #       todos los campos que le pasa el `return`. NO crea, edita ni borra archivos
    #       `.parquet`, `.gpkg`, Excel ni `.md` (Markdown) en el disco. (`...` = omitido.)
    #
    #       ResumenValidacion(
    #         total_homicidios=38565,
    #         max_error_aditivo_tasas=5.684e-14,          # ~17,593 veces menor que 1e-9
    #         cantones_sin_homicidios=(
    #           '0110 - AZUAY / ONA',                     # sin tilde si viene normalizado
    #           # ... (los otros 4 cantones de tu comentario: San Pedro de Huaca,
    #           #      Penipe, Marcabelí y Quero, con su código real DPA)
    #         ),
    #         reglas_excel_aplicadas=(...),               # tupla de 6 tríos (reenviada)
    #         ex_znd_disueltas=(...),                     # tupla de 3 tríos (reenviada)
    #         geometrias_reparadas_entrada=1,             # int (reenviado)
    #         geometrias_reparadas_post_dissolve=0,       # int (reenviado)
    #         homicidios_la_concordia=193,                # int (reenviado)
    #       )
    #       # Uso en Python:
    #       # resumen = _validar_invariantes_cruzados(df_pob, df_anual, df_mensual, gdf_cont,
    #       #                                         df_homi, cat_shp,
    #       #                                         reglas_excel_aplicadas=reglas, ...)

    anios_control = (2010, 2022, 2023, 2024, 2035)
    pob_control_filas: list[str] = []
    for anio in anios_control:
        sub = df_poblacion.loc[df_poblacion["anio"] == anio]
        tot_nac = int(sub["poblacion"].sum())
        tot_cont = int(sub.loc[~sub["es_galapagos"], "poblacion"].sum())
        tot_gal = int(sub.loc[sub["es_galapagos"], "poblacion"].sum())
        tipo_serie = str(sub["tipo_serie_poblacion"].iloc[0])
        pob_control_filas.append(
            f"| {anio} | `{tipo_serie}` | {tot_nac:,} | {tot_cont:,} | {tot_gal:,} |"
        )

    resumen_anual = (
        df_tasas_anual.groupby(["anio", "ventana_tesis", "tipo_serie_poblacion"], observed=True)
        .agg(homicidios=("homicidios", "sum"), poblacion=("poblacion", "sum"))
        .reset_index()
        .sort_values("anio")
    )
    anual_filas: list[str] = []
    for row in resumen_anual.itertuples(index=False):
        tasa_nac = (row.homicidios / row.poblacion) * 100_000.0
        anual_filas.append(
            f"| {row.anio} | `{row.ventana_tesis}` | `{row.tipo_serie_poblacion}` | "
            f"{row.homicidios:,} | {row.poblacion:,} | {tasa_nac:.2f} |"
        )

    reglas_filas = [
        f"| {prov} | `{orig}` | `{dest}` |"
        for prov, orig, dest in validacion.reglas_excel_aplicadas
    ]
    znd_filas = [
        f"| `{dpa_znd}` | {nombre_znd} | `{dpa_dest}` |"
        for dpa_znd, nombre_znd, dpa_dest in validacion.ex_znd_disueltas
    ]

    n_con_homi = NUM_CANTONES_CONTINENTALES - len(validacion.cantones_sin_homicidios)
    if validacion.cantones_sin_homicidios:
        sin_homi_md = "\n".join(f"- `{item}`" for item in validacion.cantones_sin_homicidios)
    else:
        sin_homi_md = "- Ninguno."

    lineas = [
        "# Verificacion de Unidades Espaciales, Poblacion Cantonal y Tasas de Homicidios (Fase 6A)",
        "",
        "## 1. Fuentes y artefactos",
        "",
        f"- **Excel INEC poblacion**: `{_formatear_ruta_reporte(excel_path)}`",
        f"- **Homicidios continentales**: `{_formatear_ruta_reporte(homi_path)}`",
        f"- **Shapefile cantonal**: `{_formatear_ruta_reporte(shp_path)}`",
        f"- **Directorio de salida**: `{_formatear_ruta_reporte(output_dir)}`",
        f"- **Reporte de verificacion**: `{_formatear_ruta_reporte(report_path)}`",
        "",
        "## 2. Matriz de invariantes (PASS/FAIL)",
        "",
        "| Invariante | Estado | Detalle verificado |",
        "| :--- | :--- | :--- |",
        f"| Cardinalidad poblacion (`221 x 26`) | PASS | {len(df_poblacion):,} filas exactas |",
        f"| Cardinalidad tasas anuales (`218 x 15`) | PASS | {len(df_tasas_anual):,} filas continentales balanceadas |",
        f"| Cardinalidad tasas mensuales (`218 x 180`) | PASS | {len(df_tasas_mensual):,} filas continentales balanceadas |",
        f"| Cardinalidad GeoPackage continental | PASS | {len(gdf_continental):,} poligonos validos en `EPSG:{EPSG_SALIDA}` |",
        "| Cierre fila 15 provincial vs. suma cantones Excel | PASS | 0 descuadres en 24 provincias x 26 anios (624 celdas) |",
        f"| Conservacion exacta de homicidios | PASS | {validacion.total_homicidios:,} eventos en entrada, panel anual y panel mensual (0 sin emparejar) |",
        f"| Cierre aditivo mensual vs. anual (`<= 1e-9`) | PASS | Error absoluto maximo = `{validacion.max_error_aditivo_tasas:.3e}` |",
        "| Llaves primarias sin duplicados ni nulos | PASS | 0 duplicados y 0 nulos en los 4 artefactos; toda `poblacion > 0` |",
        "| Integridad `dpa_canton` y puente `dpa_canton_shp` | PASS | 218/218 codigos continentales alineados entre `.gpkg`, paneles y shapefile |",
        "| Validez geometrica y tipo poligonal | PASS | `is_valid.all() == True`, `~is_empty.all() == True`, solo `Polygon`/`MultiPolygon` |",
        "",
        "## 3. Resumen de esquemas publicados",
        "",
        "| Artefacto | Filas | Columnas | Llave / CRS |",
        "| :--- | ---: | ---: | :--- |",
        f"| `{ARCHIVO_POBLACION}` | {len(df_poblacion):,} | {len(df_poblacion.columns)} | `['dpa_canton', 'anio']` |",
        f"| `{ARCHIVO_TASAS_ANUAL}` | {len(df_tasas_anual):,} | {len(df_tasas_anual.columns)} | `['dpa_canton', 'anio']` |",
        f"| `{ARCHIVO_TASAS_MENSUAL}` | {len(df_tasas_mensual):,} | {len(df_tasas_mensual.columns)} | `['dpa_canton', 'anio', 'mes']` |",
        f"| `{ARCHIVO_GPKG_CONTINENTAL}` | {len(gdf_continental):,} | {len(gdf_continental.columns)} | `['dpa_canton']` / `EPSG:{EPSG_SALIDA}` |",
        "",
        "## 4. Registro de homologacion territorial y cartografica",
        "",
        f"- **La Concordia**: `dpa_canton_shp = '{PUENTE_LA_CONCORDIA['dpa_canton_shp']}'` -> "
        f"`dpa_canton = '{PUENTE_LA_CONCORDIA['dpa_canton']}'`, `dpa_provin = '{PUENTE_LA_CONCORDIA['dpa_provin']}'` "
        f"(`{PUENTE_LA_CONCORDIA['provincia']}` / `{PUENTE_LA_CONCORDIA['canton']}`); "
        f"homicidios conciliados = **{validacion.homicidios_la_concordia:,}**.",
        f"- **Reparacion geometrica**: {validacion.geometrias_reparadas_entrada} geometria(s) reparada(s) en entrada "
        f"y {validacion.geometrias_reparadas_post_dissolve} post-disolucion.",
        "",
        "### 4.1 Discrepancias nominales Excel -> catalogo canonico (6/6 biyectivas)",
        "",
        "| Provincia | Nombre en Excel | Nombre canonico |",
        "| :--- | :--- | :--- |",
        *reglas_filas,
        "",
        "### 4.2 Ex-Zonas No Delimitadas disueltas en la capa continental",
        "",
        "| Codigo original (`90xx`) | Zona No Delimitada | `dpa_canton` destino |",
        "| :--- | :--- | :--- |",
        *znd_filas,
        "",
        "## 5. Totales poblacionales de control",
        "",
        "| Anio | Serie | Total Nacional (221) | Continental (218) | Galapagos (3) |",
        "| ---: | :--- | ---: | ---: | ---: |",
        *pob_control_filas,
        "",
        f"## 6. Cantones continentales sin homicidios ({ANIO_INICIO_POBLACION}-{ANIO_FIN_TASAS})",
        "",
        f"Se registran **{len(validacion.cantones_sin_homicidios)}** cantones continentales con `0` homicidios "
        f"en todo el periodo ({n_con_homi} pares `(provincia, canton)` con al menos un homicidio de "
        f"{NUM_CANTONES_CONTINENTALES} cantones continentales; conciliado frente a los `211` nombres unicos de "
        "canton reportados en `reports/auditoria_pipeline.md` al distinguir los 2 homonimos interprovinciales "
        "`BOLIVAR` [Carchi/Manabi] y `OLMEDO` [Loja/Manabi]):",
        "",
        sin_homi_md,
        "",
        f"## 7. Resumen anual continental ({ANIO_INICIO_POBLACION}-{ANIO_FIN_TASAS})",
        "",
        "| Anio | Ventana tesis | Serie poblacion | Homicidios | Poblacion continental | Tasa continental por 100k |",
        "| ---: | :--- | :--- | ---: | ---: | ---: |",
        *anual_filas,
        "",
        "## 8. Notas metodologicas para consumidores de Fases 6 y 7",
        "",
        "- **Tasa mensual cruda no anualizada**: `tasa_mensual_no_anualizada_100k` corresponde a `(homicidios_mes / poblacion_anual) * 100_000` sin multiplicar por 12, sin suavizado Bayesiano Empirico, sin interpolacion mensual de poblacion y sin ajuste por dias del mes. La suma de los 12 meses coincide exactamente con `tasa_anual_100k`.",
        "- **Salto de enero y volatilidad en cantones pequenos**: mantener constante el denominador poblacional anual al 30 de junio introduce un escalon entre diciembre del anio `t` y enero del anio `t+1`; ademas, cantones con baja poblacion presentan picos de tasa cruda ante pocos eventos. Por ello siempre se persisten `homicidios` y `poblacion` junto a las tasas.",
        "- **Alcance territorial (221 vs. 218)**: `poblacion_cantonal_2010_2035.parquet` conserva los 221 cantones oficiales (con bandera `es_galapagos`), mientras que los paneles de tasas y `unidades_cantonales_continental.gpkg` cubren exclusivamente los 218 cantones continentales.",
        f"- **Sistema de referencia espacial**: `unidades_cantonales_continental.gpkg` usa `EPSG:{EPSG_SALIDA}` (UTM 17S en metros) con esquema liviano `('dpa_canton', 'dpa_canton_shp', 'geometry')`. Al superponer puntos de `data/processed/homi_final.gpkg` (`EPSG:4326`), reproyectar explicitamente mediante `.to_crs(...)`.",
        "",
    ]
    return "\n".join(lineas)


def _ruta_temporal(dest: Path) -> Path:
    """Construye y devuelve una ruta temporal en la misma carpeta que `dest`
    (no crea ni modifica ningún archivo en disco), conservando la extensión final
    (`.gpkg`, `.parquet` o `.md`).

    Piezas que arma la ruta:
    - `dest.parent`: carpeta contenedora (literal: "padre"); deja el temporal como
      archivo "hermano" junto al destino final.
    - `dest.stem`: nombre del archivo sin la última extensión (literal: "tallo");
      en `mapa.gpkg` vale `"mapa"` (en `archivo.tar.gz` valdría `"archivo.tar"`).
    - `tmp`: abreviatura de "temporal".
    - `os.getpid()`: número entero del proceso actual asignado por el sistema
      operativo (`get` = obtener, `pid` = Process ID); evita colisiones entre dos
      ejecuciones distintas corriendo al mismo tiempo (no entre hilos del mismo
      proceso, y el sistema operativo puede reutilizarlo cuando el proceso termina).
    - `dest.suffix`: última extensión con su punto (literal: "sufijo"); en
      `mapa.gpkg` vale `".gpkg"`. Conservarla permite que `pyogrio` infiera el
      driver `GPKG` y evita el `RuntimeWarning` de GDAL sobre la extensión.

    Nota: el punto inicial (`.`) oculta el archivo en Linux/Unix; en Windows no
    lo oculta por sí solo (requiere el atributo Hidden), solo sirve para marcarlo
    visualmente. Solo devuelve un objeto `Path` en RAM.
    """
    # ==============================================================================
    # EJEMPLO MAESTRO (ruta y PID inventados para entender rápido)
    # ==============================================================================
    # 1. ENTRA (en RAM):
    #    dest = Path("data/processed/mapa.gpkg")  # Path ("camino"): objeto de ruta
    #    os.getpid() -> 12345                     # PID inventado de esta corrida
    #
    # 2. QUÉ PASA (desarma la ruta y arma el nombre temporal):
    #    dest.parent  -> Path("data/processed")   # parent ("padre"): misma carpeta
    #    dest.stem    -> "mapa"                   # stem ("tallo"): nombre sin extensión
    #    "tmp"                                    # temporary ("temporal"): archivo de paso
    #    os.getpid()  -> "12345"                  # get (obtener) + pid (Process ID = id del proceso)
    #    dest.suffix  -> ".gpkg"                  # suffix ("sufijo"): misma extensión final
    #
    #    Nombre armado: ".mapa.tmp.12345.gpkg"
    #    (si corre otro script a la vez con PID 98765, saldría ".mapa.tmp.98765.gpkg")
    #
    # 3. QUÉ DEVUELVE (RAM vs. disco):
    #    - RAM:   Path("data/processed/.mapa.tmp.12345.gpkg")
    #             (en Windows se imprime con `\`: data\processed\.mapa.tmp.12345.gpkg)
    #    - Disco: NADA. Solo inventa el nombre; no crea, edita ni borra archivos.
    #
    # Uso rápido:
    #   tmp = _ruta_temporal(Path("data/processed/mapa.gpkg"))
    #   # Con otras extensiones hace lo mismo:
    #   #   datos.parquet -> .datos.tmp.12345.parquet
    #   #   reporte.md    -> .reporte.tmp.12345.md
    # ==============================================================================
    return dest.parent / f".{dest.stem}.tmp.{os.getpid()}{dest.suffix}"


def _escribir_artefactos(
    resultado: ResultadoUnidadesEspaciales,
    output_dir: Path,
    report_path: Path,
) -> None:
    """Crea las carpetas si faltan y guarda en disco los 5 archivos finales
    (1 GeoPackage + 3 Parquet + 1 Markdown) usando "borrador temporal + reemplazo seguro".
    No modifica las variables de entrada en memoria RAM y devuelve `None` ("nada").

    Por qué no escribe directo sobre los archivos reales:
    Si se va la luz o falla una escritura a la mitad, perderías o dañarías el archivo
    anterior. Por eso primero guarda los 5 archivos completos en borradores temporales
    (`.archivo.tmp.12345.ext`, junto a cada destino). Solo cuando los 5 borradores
    terminan bien, reemplaza cada archivo definitivo con `os.replace(...)`, empezando
    por el `.gpkg` (`pares[0]`): si está abierto en QGIS y Windows lo bloquea, aborta
    antes de tocar los otros 4. (Ojo: si el bloqueo ocurre en el archivo 2..4, los
    anteriores ya se habrán actualizado.) En `finally`, borra cualquier borrador
    sobrante con `.unlink()`.
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_escribir_artefactos(...)`
    # ==============================================================================
    #
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    #
    # - `-> None`: ("ninguno/nada"); indica que la función no devuelve un resultado
    #   por `return`, sino que su trabajo es escribir en disco (efecto secundario).
    # - `resultado`: objeto `ResultadoUnidadesEspaciales` ya validado en la Etapa 3;
    #   solo se LEE (no se altera en RAM) para extraer las 4 tablas y el texto Markdown.
    # - `output_dir` y `report_path`: objetos `Path` (ruta de carpeta/archivo);
    #   `output` + `dir` = "carpeta de salida", `report` + `path` = "ruta del reporte".
    # - `.mkdir(parents=True, exist_ok=True)`: `mkdir` (make directory = "crear
    #   carpeta"); `parents=True` ("padres = verdadero", crea carpetas intermedias
    #   que falten) y `exist_ok=True` ("si existe, bien", no falla si ya es una carpeta;
    #   si fuera un archivo normal con ese nombre, sí lanza FileExistsError).
    # - `pares` y `temporales`: `pares` es una lista de 5 tuplas `(ruta_temporal,
    #   ruta_definitiva)` con el `.gpkg` en `pares[0]`; `temporales` extrae solo las
    #   5 rutas temporales (el guion bajo `_` descarta el segundo valor de cada tupla).
    # - `try` / `except` / `finally`: bloque de manejo de errores ("intenta" / "excepto
    #   si falla" / "finalmente"). Todo lo que esté en `finally` se ejecuta SIEMPRE,
    #   haya funcionado bien o haya saltado un error.
    # - `.to_file(..., layer=..., driver="GPKG", index=False)`: ("a archivo"); escribe
    #   el GeoDataFrame en disco (usa `pyogrio` por defecto si está instalado). `layer`
    #   = "capa", `driver="GPKG"` = controlador de formato GeoPackage, `index=False` =
    #   no guarda la numeración 0, 1, 2... de filas como columna extra.
    # - `.to_parquet(..., engine="pyarrow", compression="snappy", index=False)`:
    #   ("a Parquet"); `engine` ("motor" = librería que escribe el archivo binario),
    #   `compression="snappy"` (literal: "rápido/ágil", compresor creado por Google
    #   que prioriza velocidad de lectura/escritura sobre el menor tamaño posible).
    # - `.write_text(..., encoding="utf-8", newline="\n")`: ("escribir texto");
    #   `encoding="utf-8"` (codificación estándar para conservar tildes y ñ),
    #   `newline="\n"` (salto de línea uniforme tipo Unix, sin `\r\n` de Windows).
    # - `os.replace(tmp_path, dest_path)`: ("reemplazar"); mueve `tmp_path` sobre
    #   `dest_path` de forma atómica (todo o nada para ESE archivo, al estar en la
    #   misma carpeta/disco), sobrescribiendo el archivo anterior si existía.
    # - `PermissionError as exc` y `raise ... from exc`: ("error de permiso como
    #   excepción"); relanza el fallo indicando la ruta exacta bloqueada y `from exc`
    #   ("desde exc") conserva la causa técnica original del sistema operativo.
    # - `.exists()`, `.unlink()`, `OSError`, `pass`: `exists` ("existe"), `unlink`
    #   ("desvincular", borra el archivo de verdad sin mandarlo a la Papelera),
    #   `OSError` (error general del sistema operativo) y `pass` ("pasar", no hace nada
    #   para que un fallo menor al limpiar no tape el error principal).
    #
    # B. EJEMPLO MAESTRO (todo el producto final en disco; nombres de archivo `.gpkg`/
    #    `.parquet` y PID 12345 INVENTADOS para entender rápido; rutas de carpetas
    #    tomadas de tus comentarios):
    #
    #    0. LO QUE ENTRA (solo se LEE en RAM; queda intacto después de ejecutar):
    #       output_dir  = Path("data/processed/fase6a")
    #       report_path = Path("reports/eda/verificacion_poblacion_tasas.md")
    #       resultado   = 1 GeoDataFrame (218 políg.) + 3 DataFrames + 1 texto Markdown
    #
    #    1. ANTES EN EL DISCO DURO (supongamos corrida previa vieja, o carpeta vacía):
    #       data/processed/fase6a/
    #         ├── cantones.gpkg              (versión vieja)
    #         ├── poblacion.parquet          (versión vieja)
    #         ├── tasas_anual.parquet        (versión vieja)
    #         └── tasas_mensual.parquet      (versión vieja)
    #       reports/eda/
    #         └── verificacion_poblacion_tasas.md  (versión vieja)
    #
    #    2. DURANTE (paso `try`: escribe 5 borradores completos; los viejos siguen sanos):
    #       data/processed/fase6a/
    #         ├── cantones.gpkg              (viejo, intacto)
    #         ├── .cantones.tmp.12345.gpkg   (NUEVO borrador completo)
    #         ├── .poblacion.tmp.12345.parquet
    #         ├── .tasas_anual.tmp.12345.parquet
    #         └── .tasas_mensual.tmp.12345.parquet
    #       reports/eda/
    #         └── .verificacion_poblacion_tasas.tmp.12345.md
    #       *(En Linux el punto `.` oculta estos borradores; en Windows NO los oculta.)*
    #
    #    3A. DESPUÉS — SI TODO SALE BIEN (`os.replace` mueve los 5 borradores a su lugar):
    #        data/processed/fase6a/
    #          ├── cantones.gpkg             (ACTUALIZADO — 218 polígonos nuevos)
    #          ├── poblacion.parquet         (ACTUALIZADO — 5,746 filas nuevas)
    #          ├── tasas_anual.parquet       (ACTUALIZADO — 3,270 filas nuevas)
    #          └── tasas_mensual.parquet     (ACTUALIZADO — 39,240 filas nuevas)
    #        reports/eda/
    #          └── verificacion_poblacion_tasas.md  (ACTUALIZADO — texto UTF-8 con `\n`)
    #        *(0 archivos `.tmp.` restantes: ya fueron movidos a sus nombres finales.)*
    #
    #    3B. DESPUÉS — SI QGIS BLOQUEA `cantones.gpkg` (`pares[0]`):
    #        - `os.replace` lanza PermissionError indicando la ruta `cantones.gpkg`.
    #        - `finally` ejecuta `.unlink()` en los 5 borradores `.tmp.12345.*` y los borra.
    #        - Los 5 archivos viejos quedan INTACTOS en el disco, sin basura temporal.
    #
    #    4. VALOR DEVUELTO (`return`) Y ESTADO EN RAM:
    #       - Devuelve: `None` (no se guarda en ninguna variable; `x = _escribir_artefactos(...)`
    #         deja `x = None`).
    #       - Variables `resultado`, `output_dir`, `report_path`: sin cambios en RAM.
    # ==============================================================================
    # ==============================================================================
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    dest_gpkg = output_dir / ARCHIVO_GPKG_CONTINENTAL
    dest_pob = output_dir / ARCHIVO_POBLACION
    dest_anual = output_dir / ARCHIVO_TASAS_ANUAL
    dest_mensual = output_dir / ARCHIVO_TASAS_MENSUAL
    dest_report = report_path

    # El GeoPackage va PRIMERO (`pares[0]`) porque suele ser el archivo que alguien abre en QGIS.
    pares = [
        (_ruta_temporal(dest_gpkg), dest_gpkg),
        (_ruta_temporal(dest_pob), dest_pob),
        (_ruta_temporal(dest_anual), dest_anual),
        (_ruta_temporal(dest_mensual), dest_mensual),
        (_ruta_temporal(dest_report), dest_report),
    ]
    temporales = [tmp for tmp, _ in pares]

    try:
        resultado.gdf_continental.to_file(
            pares[0][0],
            layer=CAPA_GPKG_CONTINENTAL,
            driver="GPKG",
            index=False,
        )
        resultado.df_poblacion.to_parquet(
            pares[1][0], engine="pyarrow", compression="snappy", index=False
        )
        resultado.df_tasas_anual.to_parquet(
            pares[2][0], engine="pyarrow", compression="snappy", index=False
        )
        resultado.df_tasas_mensual.to_parquet(
            pares[3][0], engine="pyarrow", compression="snappy", index=False
        )
        pares[4][0].write_text(resultado.reporte_markdown, encoding="utf-8", newline="\n")

        # Promoción a destino definitivo: si falla alguno por bloqueo de archivo, se avisa cuál exactamente.
        for tmp_path, dest_path in pares:
            try:
                os.replace(tmp_path, dest_path)
            except PermissionError as exc:
                raise PermissionError(
                    f"No se pudo reemplazar el archivo bloqueado: {dest_path} ({exc})"
                ) from exc
    finally:
        # Limpieza garantizada: si ocurrió cualquier error a mitad de camino, borramos temporales sobrantes.
        for tmp_path in temporales:
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass


def ejecutar_pipeline(
    *,
    excel_path: Path = DEFAULT_EXCEL_PATH,
    homi_path: Path = DEFAULT_HOMI_PATH,
    shp_path: Path = DEFAULT_SHP_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    report_path: Path = DEFAULT_REPORT_PATH,
    escribir: bool = True,
) -> ResultadoUnidadesEspaciales:
    """Función principal pública (pensada para llamarse desde otros scripts, 
    notebooks o pruebas automáticas) que ejecuta en orden las 4 etapas del proceso:
    1. Carga y limpia las 3 fuentes originales (mapa .shp, población .xlsx 
        y homicidios .parquet).
    2. Construye las tablas de tasas (anual y mensual) y el mapa continental limpio.
    3. Audita los 4 resultados juntos en RAM (si algo falla, lanza ValueError antes 
        de escribir nada).
    4. Redacta el reporte Markdown en memoria, empaqueta todo en ResultadoUnidadesEspaciales 
        y, solo si escribir=True, guarda los 5 archivos finales en disco.

    Esta función no tiene print(...) propios para devolver los datos limpios sin llenar la
    consola de mensajes. (No modifica tus 3 archivos de entrada; solo los lee.)
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `ejecutar_pipeline(...)`
    # ==============================================================================
    #
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    #
    # - `pipeline`: literalmente "tubería / conducto"; en contexto, cadena ordenada de
    #   pasos donde la salida de una función alimenta a la siguiente.
    # - `API` (Application Programming Interface): literalmente "interfaz de programación
    #   de aplicaciones"; en contexto, esta función pública (sin guion bajo `_` delante)
    #   que otros programas llaman para usar todo el proceso sin conocer los pasos internos.
    # - `notebook` y `pytest`: `notebook` (literal: "cuaderno") = archivo interactivo de
    #   Python por celdas; `pytest` (Python + *test* = "prueba") = herramienta para correr
    #   pruebas automáticas del código.
    # - `*` (asterisco solo en la firma): separador de Python que obliga a escribir el
    #   nombre de cada parámetro (`excel_path=...`) al llamar la función; evita confundir
    #   el orden de las 5 rutas.
    # - `DEFAULT_*` (`DEFAULT_EXCEL_PATH`, `DEFAULT_HOMI_PATH`, `DEFAULT_SHP_PATH`,
    #   `DEFAULT_OUTPUT_DIR`, `DEFAULT_REPORT_PATH`): *default* (literal: "predeterminado
    #   / por defecto") + *path* ("ruta") o *dir* (*directory* = "carpeta"); valores que
    #   se usan solos cuando no pasas una ruta distinta.
    # - `output_dir` y `report_path`: `output` ("salida") + `dir` ("carpeta") para los
    #   4 archivos de datos (`data/processed/fase6a` según notas); `report` ("informe")
    #   + `path` ("ruta") para el `.md` (`reports/eda/verificacion_poblacion_tasas.md`).
    # - `escribir: bool = True`: `bool` (de *boolean* = "booleano", solo `True` verdadero
    #   o `False` falso). Si es `True` (por defecto), guarda los 5 archivos en disco;
    #   si es `False`, solo trabaja y valida en memoria RAM sin escribir nada.
    # - `tmp_path`: *tmp* (abreviatura de *temporary* = "temporal") + *path* ("ruta");
    #   carpeta temporal que suele usarse en pruebas (`pytest`) para no tocar carpetas reales.
    # - `ResultadoUnidadesEspaciales`: paquete/objeto final que reúne en RAM las 4 tablas/
    #   capas, el resumen `validacion` y el texto `reporte_markdown`.
    #
    # B. EJEMPLO MAESTRO (rutas de entrada/prueba INVENTADAS para entender rápido;
    #    carpetas de salida tomadas de tus comentarios):
    #
    #    1. ENTRA (3 archivos reales que SOLO se leen; ejemplo inventado de rutas):
    #       excel_path = Path("data/raw/pob_inec.xlsx")
    #       homi_path  = Path("data/processed/homi_final.parquet")
    #       shp_path   = Path("data/raw/cantones.shp")
    #       (si no pasas nada, usa las rutas DEFAULT_* definidas arriba del archivo)
    #
    #    2. RECORRIDO EN CADENA (todo en RAM hasta el último paso):
    #       Etapa 1: shp   -> catalogo_dpa_shp + gdf_raw (224 polígonos)
    #                excel -> df_poblacion (5,746 filas) + dimension_221 + reglas_aplicadas
    #                homi  -> df_homi_homologado (38,565 filas) + homicidios_la_concordia
    #       Etapa 2: df_poblacion + df_homi -> df_tasas_anual (3,270) + df_tasas_mensual (39,240)
    #                gdf_raw + dim_221      -> gdf_continental (218 políg.) + ex_znd + reparaciones
    #       Etapa 3: valida 10 reglas cruzadas en RAM -> `validacion` (si falla, frena TODO)
    #       Etapa 4: arma `reporte_markdown` -> empaqueta todo en `resultado`
    #
    #    3. QUÉ PRODUCE (dos modos; devuelve `resultado` en RAM SIEMPRE):
    #
    #       Modo A — `res = ejecutar_pipeline()` (usa `escribir=True` por defecto):
    #         - RAM:   `res` es `ResultadoUnidadesEspaciales` con:
    #                    res.df_poblacion      (5,746 filas)
    #                    res.df_tasas_anual    (3,270 filas)
    #                    res.df_tasas_mensual  (39,240 filas)
    #                    res.gdf_continental   (218 polígonos)
    #                    res.validacion        (ResumenValidacion)
    #                    res.reporte_markdown  (texto Markdown completo)
    #         - Disco: crea/reemplaza los 5 archivos finales (vía borradores temporales):
    #                    data/processed/fase6a/ (1 .gpkg + 3 .parquet)
    #                    reports/eda/verificacion_poblacion_tasas.md
    #
    #       Modo B — `res = ejecutar_pipeline(escribir=False)` (solo prueba en memoria):
    #         - RAM:   devuelve exactamente el mismo objeto `res` (ya validado y con texto).
    #         - Disco: CERO cambios (no crea carpetas ni escribe/reemplaza ningún archivo).
    #
    #       Modo C — prueba aislada (ej. en `pytest`):
    #         res = ejecutar_pipeline(output_dir=tmp_path, report_path=tmp_path / "rep.md")
    #         -> guarda los 5 archivos dentro de `tmp_path` sin tocar las carpetas reales.
    # ==============================================================================
    # ==============================================================================
    # Etapa 1: Carga, limpieza y homologación de las 3 fuentes congeladas.
    catalogo_dpa_shp, gdf_raw = _cargar_catalogo_dpa_shapefile(shp_path)
    df_poblacion, dimension_221, reglas_aplicadas = _leer_poblacion_excel(
        excel_path, catalogo_dpa_shp
    )
    df_homi_homologado, homicidios_la_concordia = _conciliar_homicidios(
        homi_path, dimension_221
    )

    df_tasas_anual, df_tasas_mensual = _construir_paneles_tasas(
        df_poblacion, df_homi_homologado
    )
    (
        gdf_continental,
        ex_znd_disueltas,
        geometrias_reparadas_entrada,
        geometrias_reparadas_post_dissolve,
    ) = _construir_capa_continental_gpkg(gdf_raw, dimension_221)

    validacion = _validar_invariantes_cruzados(
        df_poblacion,
        df_tasas_anual,
        df_tasas_mensual,
        gdf_continental,
        df_homi_homologado,
        catalogo_dpa_shp,
        reglas_excel_aplicadas=reglas_aplicadas,
        ex_znd_disueltas=ex_znd_disueltas,
        geometrias_reparadas_entrada=geometrias_reparadas_entrada,
        geometrias_reparadas_post_dissolve=geometrias_reparadas_post_dissolve,
        homicidios_la_concordia=homicidios_la_concordia,
    )

    reporte_markdown = _renderizar_reporte_verificacion(
        df_poblacion,
        df_tasas_anual,
        df_tasas_mensual,
        gdf_continental,
        validacion,
        excel_path=excel_path,
        homi_path=homi_path,
        shp_path=shp_path,
        output_dir=output_dir,
        report_path=report_path,
    )

    resultado = ResultadoUnidadesEspaciales(
        df_poblacion=df_poblacion,
        df_tasas_anual=df_tasas_anual,
        df_tasas_mensual=df_tasas_mensual,
        gdf_continental=gdf_continental,
        validacion=validacion,
        reporte_markdown=reporte_markdown,
    )

    if escribir:
        _escribir_artefactos(resultado, output_dir, report_path)

    return resultado


def _construir_parser_cli() -> argparse.ArgumentParser:
    """Construye y devuelve el menú de opciones de consola (CLI) para ejecutar este
    módulo desde PowerShell o CMD cambiando cualquiera de las 5 rutas sin editar el
    código fuente, y genera automáticamente la ayuda `-h` / `--help`.

    Solo arma el objeto `ArgumentParser` en RAM: NO lee todavía los argumentos de la
    consola, NO valida si las rutas existen y NO crea ni modifica archivos en disco.
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_construir_parser_cli()`
    # ==============================================================================
    #
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    #
    # - `CLI` (Command-Line Interface): literalmente "interfaz de línea de comandos"
    #   (Command = orden, Line = línea, Interface = interfaz); en contexto, ventana de
    #   texto como PowerShell o CMD donde corres programas escribiendo comandos.
    # - `argparse` y `parser`: `arg` (argument = "dato de entrada") + `parse`
    #   ("analizar/desarmar texto"); `parser` ("analizador") es el objeto de la
    #   librería estándar de Python que lee las opciones escritas en consola y las
    #   ordena en variables.
    # - `ArgumentParser`: literalmente "analizador de argumentos"; clase (molde) que
    #   guarda las 5 reglas de entrada y el texto de ayuda.
    # - `prog`: abreviatura de `program` ("programa"); nombre de comando que se imprime
    #   en la primera línea de `--help` (solo informativo, no cambia qué archivo corre).
    # - `description`: literalmente "descripción"; párrafo breve al inicio de `--help`
    #   que resume qué hace el script.
    # - `formatter_class` y `ArgumentDefaultsHelpFormatter`: `formatter` ("formateador")
    #   + `class` ("clase"), y `Argument` ("argumento") + `Defaults` ("valores por
    #   defecto") + `Help` ("ayuda") + `Formatter` ("formateador"); agrega solo el texto
    #   `(default: ...)` al final de cada explicación en `--help`.
    # - `add_argument(...)` y `flags`: `add` ("agregar") + `argument` ("argumento");
    #   cada `flag` (literal: "bandera") empieza con `--` (ej. `--excel-path`). Al
    #   leerla, `argparse` cambia los guiones `-` por guiones bajos `_` (`args.excel_path`).
    # - `type=Path`, `default`, `help`: `type` ("tipo") + `Path` ("ruta/camino") convierte
    #   el texto escrito en consola en un objeto ruta sin comprobar si existe; `default`
    #   ("por defecto") es la constante `DEFAULT_*` usada si omites esa bandera; `help`
    #   ("ayuda") es el texto explicativo mostrado con `-h` o `--help`.
    # - `Namespace`: literalmente "espacio de nombres" (`Name` = nombre, `space` =
    #   espacio); cajita de atributos que devuelve `parser.parse_args()` después, donde
    #   puedes consultar `args.excel_path`, `args.homi_path`, etc.
    #
    # B. EJEMPLO MAESTRO (rutas DEFAULT_* inventadas para entender rápido; los nombres
    #    de opciones y salida de `--help` reflejan exactamente `argparse`):
    #
    #    1. ENTRA (al llamar `_construir_parser_cli()` no se pasa nada):
    #       No recibe parámetros; solo lee las 5 constantes globales `DEFAULT_*`.
    #
    #    2. QUÉ DEVUELVE EN RAM (vs. DISCO):
    #       - RAM:   un objeto `ArgumentParser` ya configurado con 5 banderas + `-h/--help`.
    #       - Disco: NADA (no lee Excel/Parquet/SHP ni crea/edita carpetas o archivos).
    #
    #    3. CÓMO SE VE CUANDO ALGUIEN LO USA EN CONSOLA (PowerShell/CMD):
    #
    #       Caso A — Pedir ayuda (`python -m src.eda_espaciotemporal.unidades_espaciales --help`):
    #         usage: python -m src.eda_espaciotemporal.unidades_espaciales
    #                [-h] [--excel-path EXCEL_PATH] [--homi-path HOMI_PATH]
    #                [--shp-path SHP_PATH] [--output-dir OUTPUT_DIR]
    #                [--report-path REPORT_PATH]
    #         options:
    #           -h, --help            show this help message and exit
    #           --excel-path EXCEL_PATH
    #                                 Ruta al Excel oficial INEC de poblacion cantonal
    #                                 2010-2035. (default: data/raw/pob_inec.xlsx)
    #           ... (igual para las otras 4 banderas)
    #
    #       Caso B — Correr cambiando solo el Excel (`... --excel-path otro/pob.xlsx`):
    #         Al ejecutar `args = parser.parse_args(["--excel-path", "otro/pob.xlsx"])`:
    #         args = Namespace(
    #             excel_path  = Path('otro/pob.xlsx'),             # <- CAMBIÓ
    #             homi_path   = Path('data/processed/homi_final.parquet'),
    #             shp_path    = Path('data/raw/nxcantones.shp'),
    #             output_dir  = Path('data/processed/fase6a'),
    #             report_path = Path('reports/eda/verificacion_poblacion_tasas.md'),
    #         )
    #         *(En Windows se muestra como `WindowsPath(...)`; en Linux/macOS, `PosixPath(...)`.)*
    # ==============================================================================
    # ==============================================================================
    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.unidades_espaciales",
        description=(
            "Genera los paneles cantonales de poblacion y tasas de homicidios "
            "y la capa GeoPackage continental armonizada (Fase 6A)."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--excel-path",
        type=Path,
        default=DEFAULT_EXCEL_PATH,
        help="Ruta al Excel oficial INEC de poblacion cantonal 2010-2035.",
    )
    parser.add_argument(
        "--homi-path",
        type=Path,
        default=DEFAULT_HOMI_PATH,
        help="Ruta al Parquet consolidado de homicidios continentales.",
    )
    parser.add_argument(
        "--shp-path",
        type=Path,
        default=DEFAULT_SHP_PATH,
        help="Ruta al shapefile cantonal oficial nxcantones.shp.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directorio de salida para los 3 Parquet y el GeoPackage.",
    )
    parser.add_argument(
        "--report-path",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help="Ruta de salida para el reporte Markdown de verificacion.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada al ejecutar este módulo desde la terminal:
    `python -m src.eda_espaciotemporal.unidades_espaciales`.

    Pasos que realiza:
    1. Construye el menú de consola y lee los argumentos (`argv`; si es `None`, lee los
       argumentos reales escritos en la terminal; si es una lista, usa esos valores en pruebas).
    2. Ejecuta `ejecutar_pipeline(...)` con `escribir=True` (si todo pasa la validación,
       guarda/reemplaza los 5 archivos finales en disco).
    3. Si ocurre alguno de los errores previstos (archivo faltante, regla rota, bloqueo,
       fallo de disco o Excel/Parquet/Shapefile dañado), imprime `[ERROR] ...` en el canal
       de errores (`sys.stderr`) y devuelve `1` (fallo).
    4. Si todo termina bien, imprime la línea `[OK] ...` en pantalla y devuelve `0` (éxito).
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `main(...)`
    # ==============================================================================
    #
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    #
    # - `argv: list[str] | None = None`: `arg` (argument = "dato de entrada") + `v`
    #   (vector = "lista/arreglo"); `list[str]` = lista de textos, `|` = "o", `None` =
    #   "ninguno/nada". Permite pasar opciones simuladas en pruebas (`["--excel-path",
    #   "prueba.xlsx"]`); si queda en `None`, `parse_args` lee automáticamente la línea
    #   real de la terminal (`sys.argv`).
    # - `-> int`: `int` (integer = "número entero"); indica que `main` devuelve un código
    #   numérico de salida (`0` = sin errores, `1` = fallo).
    # - `try` / `except (...) as exc:`: `try` ("intentar"), `except` ("excepto si falla"),
    #   `as` ("como"), `exc` (exception = "excepción/error"). Atrapa solo estos fallos
    #   esperados en lugar de colapsar con un mensaje gigante:
    #     * `FileNotFoundError`: literalmente "error de archivo no encontrado" (subtipo de OSError).
    #     * `ValueError`: "error de valor" (aquí lo lanzan las validaciones de datos/reglas).
    #     * `PermissionError`: "error de permiso" (ej. archivo abierto/bloqueado; subtipo de OSError).
    #     * `OSError`: "error del sistema operativo" (fallos de disco, rutas o permisos).
    #     * `BadZipFile`: "archivo zip dañado" (los Excel `.xlsx` por dentro son paquetes ZIP).
    #     * `InvalidFileException`: "excepción de archivo inválido" (de `openpyxl`, para Excel no válido).
    #     * `pa.ArrowInvalid`: "error de dato inválido en Arrow" (de `PyArrow`, para Parquet corrupto).
    #     * `DataSourceError`: "error de fuente de datos" (de `pyogrio`, si el shapefile no abre o falta driver).
    # - `sys.stderr` y `sys.stdout`: `sys` (system = "sistema"); `std` (standard = "estándar")
    #   + `err` (error) es el canal separado de errores en la terminal, y `out` (output =
    #   "salida") es el canal normal que usa `print(...)` cuando no le indicas `file=`.
    # - `_a_ascii_seguro`: función auxiliar (no visible aquí); `ASCII` es el juego básico de
    #   caracteres en inglés (sin tildes ni ñ), usada para evitar letras dañadas en consola.
    # - `:.2e`: especificador de formato científico dentro de un f-string (`f"..."`); deja
    #   un número muy pequeño con 2 decimales y exponente (ej. `5.684e-14` -> `5.68e-14`).
    # - `return 0` vs. `return 1`: convención general de sistemas operativos: `0` significa
    #   terminación exitosa (0 errores) y cualquier número distinto de cero (`1`, `2`, ...)
    #   avisa a scripts o terminales que algo falló (`2` lo usa `argparse` si escribes mal una bandera).
    # - `sys.exit(main())`: `exit` ("salir"); lanza `SystemExit` con el entero que devolvió
    #   `main()` (`0` o `1`) para entregarle ese estado al sistema operativo (sin imprimir rastreo).
    # - `if __name__ == "__main__":`: `__name__` ("nombre"); variable automática de Python.
    #   Si otro archivo importa este script, `__name__` vale el nombre del módulo y NO corre
    #   `main()`. Si lo ejecutas directo con `python -m ...`, vale `"__main__"` y sí arranca.
    #
    # B. EJEMPLO MAESTRO (todo el efecto final: consola, código de salida y disco duro;
    #    cifras de tus comentarios anteriores y ruta de error inventada para entender rápido):
    #
    #    Caso 1 — Éxito (`python -m src.eda_espaciotemporal.unidades_espaciales`):
    #      - Entra:   `argv=None` -> `argparse` toma las 5 rutas `DEFAULT_*`.
    #      - Disco:   crea/reemplaza los 5 archivos finales (1 .gpkg + 3 .parquet + 1 .md)
    #                 vía borradores temporales. (Solo lee los 3 archivos de entrada.)
    #      - Pantalla (`sys.stdout`):
    #          [OK] Fase 6A unidades_espaciales completada -> poblacion=5746 filas, anual=3270 filas, mensual=39240 filas, gpkg=218 poligonos, homicidios=38565, max_err_aditivo=5.68e-14
    #      - Retorno / sistema operativo: `main()` devuelve `0` -> `sys.exit(0)` (éxito).
    #
    #    Caso 2 — Falta un archivo (`main(["--excel-path", "no_existe.xlsx"])`):
    #      - Entra:   lista simulada en `argv` -> `args.excel_path = Path("no_existe.xlsx")`.
    #      - Disco:   NO escribe ni modifica ningún archivo (falla en Etapa 1 antes de guardar).
    #      - Pantalla (`sys.stderr`, canal de errores):
    #          [ERROR] No existe el archivo Excel requerido: no_existe.xlsx   (mensaje ilustrativo)
    #      - Retorno / sistema operativo: `main()` devuelve `1` -> `sys.exit(1)` (fallo).
    #
    #    Caso 3 — Bandera mal escrita (`main(["--exel-path", "pob.xlsx"])`):
    #      - Entra:   error detectado en `parser.parse_args(argv)`, ANTES del bloque `try`.
    #      - Disco:   NO toca nada.
    #      - Pantalla (`sys.stderr`):
    #          usage: python -m src.eda_espaciotemporal.unidades_espaciales ...
    #          ...: error: unrecognized arguments: --exel-path pob.xlsx
    #      - Salida:  `argparse` lanza `SystemExit(2)` (código `2`, no pasa por tu `except`).
    # ==============================================================================
    # ==============================================================================
    parser = _construir_parser_cli()
    args = parser.parse_args(argv)
    try:
        resultado = ejecutar_pipeline(
            excel_path=args.excel_path,
            homi_path=args.homi_path,
            shp_path=args.shp_path,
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
        pa.ArrowInvalid,
        DataSourceError,
    ) as exc:
        print(_a_ascii_seguro(f"[ERROR] {exc}"), file=sys.stderr)
        return 1

    resumen = (
        "[OK] Fase 6A unidades_espaciales completada -> "
        f"poblacion={len(resultado.df_poblacion)} filas, "
        f"anual={len(resultado.df_tasas_anual)} filas, "
        f"mensual={len(resultado.df_tasas_mensual)} filas, "
        f"gpkg={len(resultado.gdf_continental)} poligonos, "
        f"homicidios={resultado.validacion.total_homicidios}, "
        f"max_err_aditivo={resultado.validacion.max_error_aditivo_tasas:.2e}"
    )
    print(_a_ascii_seguro(resumen))
    return 0


# -------------------------------------------------------------------------
# ¿QUÉ SIGNIFICA `if __name__ == "__main__":`?
#   • Si otro script o `pytest` importa este archivo (`import unidades_espaciales`),
#     Python asigna el nombre del módulo a `__name__` y NO ejecuta `main()` solo.
#   • Si ejecutas directamente `python -m src.eda_espaciotemporal.unidades_espaciales`,
#     Python asigna `"__main__"` a `__name__`, entra aquí, corre `main()` y pasa su
#     código de salida (`0` o `1`) a Windows mediante `sys.exit(...)`.
# -------------------------------------------------------------------------
if __name__ == "__main__":
    sys.exit(main())
