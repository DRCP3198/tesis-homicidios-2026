"""
config.py — Configuración centralizada (Single Source of Truth) del proyecto.

Define todas las rutas, constantes y parámetros globales
que los demás módulos importan. Usar pathlib.Path para
garantizar compatibilidad cross-platform.

¿Por qué existe este archivo?
    En lugar de escribir rutas como "D:/Tesis/data/raw/..." repetidas en
    cada archivo, las definimos UNA sola vez aquí. Si mañana movemos la
    carpeta del proyecto, solo cambiamos este archivo y todo sigue funcionando.
    Es el equivalente a las variables `repositorio` y `repositorio_carto`
    del script R original (líneas 27-28).

Convención: en Python, las variables escritas TODO EN MAYÚSCULAS se
consideran "constantes" (valores que no deberían cambiar mientras el
programa corre). Python no lo obliga, pero es un acuerdo entre programadores.
"""
# `from ... import ...` trae solo la herramienta que necesitamos de una librería.
# `pathlib` es una librería estándar de Python (viene incluida, no se instala).
# `Path` es una clase que representa una ruta de archivo o carpeta como un
# OBJETO (no como un simple texto). Ventajas:
#   - Funciona igual en Windows (D:\Tesis) y en Linux/Mac (/home/tesis).
#   - Permite unir rutas con el operador "/" de forma limpia.
#   - Tiene métodos útiles como .exists(), .mkdir(), .parent, .stat(), etc.
from pathlib import Path

# =========================================================================
# RUTAS DEL PROYECTO
# =========================================================================
# Raíz del proyecto (D:\Tesis)
# Define la ruta raíz del proyecto, partiendo de la ubicación del archivo actual 
# y subiendo tres niveles de directorios usando el parent.
#
# Desglose paso a paso:
#   __file__        → variable especial de Python que contiene la ruta de ESTE
#                     archivo: "D:\Tesis\src\ingesta\config.py"
#   Path(__file__)  → convierte ese texto en un objeto Path.
#   .resolve()      → lo transforma en ruta absoluta y completa (sin atajos
#                     como "..", y con la letra de unidad incluida).
#   .parent         → sube UN nivel (la carpeta que contiene al archivo):
#                     1er .parent → D:\Tesis\src\ingesta
#                     2do .parent → D:\Tesis\src
#                     3er .parent → D:\Tesis   ← ¡la raíz del proyecto!
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


# Directorios de datos
# POO: sobrecarga de operadores: (operator overloading): redefinir qué hace un símbolo (+, -, *, /)
# Directorio principal donde se almacenarán los datos del proyecto.
# El operador "/" entre un Path y un texto UNE las rutas:
#   D:\Tesis  /  "data"   →   D:\Tesis\data
DATA_DIR = PROJECT_ROOT / "data"

# Directorio que contiene los datos originales sin modificaciones.
# REGLA DE ORO: lo que está en raw/ NUNCA se modifica, solo se lee.
RAW_DIR = DATA_DIR / "raw"

# Directorio para almacenar datos intermedios durante el procesamiento.
#interim	Almacena datos en etapas intermedias de limpieza y transformación.
# Aquí guardamos un archivo .parquet por cada fase terminada, así podemos
# retomar el trabajo desde cualquier fase sin repetir todo desde cero.
INTERIM_DIR = DATA_DIR / "interim"

# Directorio donde se guardarán los datos limpios y preparados para el análisis.
PROCESSED_DIR = DATA_DIR / "processed"

# Directorio destinado al almacenamiento de archivos cartográficos originales.
# (Los shapefiles del mapa de cantones del Ecuador).
CARTOGRAFIA_DIR = RAW_DIR / "cartografia"

# Directorios para reportes de auditoría y figuras cartográficas (Fase 5).
# Aquí se guardan los resúmenes estadísticos (.json / .md) y los mapas (.png)
# listos para incluir en el documento de tesis.
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURAS_DIR = REPORTS_DIR / "figuras"

# =========================================================================
# ARCHIVOS FUENTE
# =========================================================================
# Ruta completa al CSV original de homicidios (21 columnas, años 2010-2025).
ARCHIVO_HOMICIDIOS_CSV = RAW_DIR / "base_homi_2010_2025.csv"

# Ruta completa al shapefile (mapa digital) de cantones del Ecuador.
# Un "shapefile" es un formato de mapa que en realidad son varios archivos
# con el mismo nombre (.shp = formas, .dbf = tabla de datos, .prj = proyección,
# .shx = índice). Basta con apuntar al .shp y la librería encuentra los demás.
ARCHIVO_SHAPEFILE_CANTONES = CARTOGRAFIA_DIR / "nxcantones.shp"

# =========================================================================
# PARÁMETROS DEL PIPELINE
# =========================================================================
# Año máximo a incluir en el análisis (excluye 2025 en adelante)
# Se usa en la Fase 3 (filtros.py). Equivale a `filter(anio_hecho <= 2024)` en R.
ANIO_MAXIMO = 2024

# Cantones insulares a excluir del análisis continental
# Es una LISTA (se escribe con corchetes [ ]): una colección ordenada de valores.
# Equivale a c("GALAPAGOS", "ISABELA", "SANTA CRUZ", "SAN CRISTOBAL") en R.
CANTONES_GALAPAGOS = ["GALAPAGOS", "ISABELA", "SANTA CRUZ", "SAN CRISTOBAL"]

# Provincias a excluir del mapa base
# Se usa en la Fase 4 (cartografia.py) para quitar del mapa la región insular
# que no forma parte del análisis continental. Las antiguas "ZONA NO DELIMITADA"
# (Manga del Cura, Las Golondrinas y El Piedrero) ya NO se excluyen, sino que se
# homologan a su jurisdicción provincial y cantonal vigente (Opción A).
PROVINCIAS_EXCLUIR_MAPA = ["GALAPAGOS"]

# Nombre normalizado de la provincia insular para trazabilidad cartográfica dedicada.
PROVINCIA_INSULAR = "GALAPAGOS"

# Sistema de referencia de coordenadas objetivo (WGS84)
# Define el sistema de referencia de coordenadas WGS84 (EPSG:4326) 
# para representar ubicaciones geográficas mediante latitud y longitud.
# En palabras simples: es el "idioma" en que se expresan las coordenadas.
# 4326 es el código del sistema que usan los GPS y Google Maps
# (latitud entre -90 y 90, longitud entre -180 y 180).
CRS_OBJETIVO = 4326

# =========================================================================
# MAPEO DE COLUMNAS: nombre_original → nombre_descriptivo
# =========================================================================
# Correspondencia directa con el rename() de la Fase 3 del código R (líneas 53-77)
# Clave valor ***
# Es un DICCIONARIO (se escribe con llaves { }): una colección de pares
# "clave": "valor". Funciona como un traductor:
#   - La CLAVE (izquierda) es el nombre críptico original del CSV ("X2").
#   - El VALOR (derecha) es el nombre descriptivo que queremos ("codigo_caso").
# Para consultar un valor se usa: MAPEO_COLUMNAS["X2"]  →  "codigo_caso"
MAPEO_COLUMNAS = {
    "X2":         "codigo_caso",           # Identificador policial codificado
    "X4":         "tipo_delito",           # Tipificación legal (Homicidio, Asesinato)
    "X33":        "fecha_hecho",           # Fecha exacta (Año-Mes-Día)
    "anio":       "anio_hecho",            # Año de ocurrencia
    "mes":        "mes_hecho",             # Mes del suceso
    "dia":        "dia_semana",            # Día cronológico de la semana
    "rangoh":     "hora_aproximada",       # Hora promedio del evento
    "DPA_DESPRO": "provincia",             # Nombre oficial de la provincia
    "X133":       "canton",                # Nombre oficial del cantón
    "X23":        "zona_tipo",             # Clasificación territorial (Urbano/Rural)
    "X28":        "lugar_especifico",      # Espacio público o privado de la agresión
    "X35":        "tipo_arma",             # Instrumento del deceso
    "X39":        "motivacion_detalle",    # Causa hipotética de la agresión
    "X40":        "causa_especifica",      # Detalle fáctico del móvil
    "X45":        "edad_victima",          # Edad en años de la víctima
    "X47":        "sexo_victima",          # Género biológico
    "X53":        "nacionalidad_victima",  # País de origen
    "X21":        "latitud",               # Coordenada decimal Y (potencialmente corrupta)
    "X22":        "longitud",              # Coordenada decimal X (potencialmente corrupta)
    "X208":       "AUX_HORA_SISTEMA",      # Auditoría horaria interna
    "X209":       "AUX_MINUTO_SISTEMA",    # Auditoría de minutos interna
} 

# Columnas de texto que requieren normalización (Fase 2)
# LISTA **
# Son las 13 columnas a las que se les aplicará: quitar espacios extremos,
# pasar a MAYÚSCULAS y eliminar tildes/eñes (ver src/utils/texto.py).
COLUMNAS_TEXTO_NORMALIZAR = [
    "codigo_caso",
    "tipo_delito",
    "zona_tipo",
    "lugar_especifico",
    "tipo_arma",
    "motivacion_detalle",
    "causa_especifica",
    "sexo_victima",
    "nacionalidad_victima",
    "canton",
    "mes_hecho",
    "dia_semana",
    "provincia",
]
# Los otros datos como fecha_hecho, anio_hecho, hora_aproximada, edad_victima, 
# latitud, longitud, AUX_HORA_SISTEMA y AUX_MINUTO_SISTEMA no se tratan por el momento


# =========================================================================
# HOMOLOGACIÓN TOPONÍMICA: SHAPEFILE Y VARIANTES DE CANTONES (Fases 2 y 4)
# =========================================================================
# 1. Corrección de codificación corrupta en el shapefile cartográfico (`nxcantones.shp`):
#    En la tabla de atributos original del INEC (`DPA_DESCAN`), la letra "Ñ" quedó grabada
#    con un byte corrupto "Ð" (letra islandesa Eth, código Unicode U+00D0) en dos cantones:
#      • "RUMIÐAHUI" (Pichincha)
#      • "LOGROÐO"   (Morona Santiago)
#    Si pasamos "RUMIÐAHUI" directamente por `unidecode()`, la librería translitera "Ð" → "D",
#    produciendo "RUMIDAHUI" y "LOGRODO", los cuales NO coinciden con "RUMINAHUI" ni "LOGRONO"
#    de la base de homicidios. Reemplazando "Ð" → "N" ANTES de normalizar, ambos quedan idénticos.
MAPEO_CARACTERES_CORRUPTOS_SHP: dict[str, str] = {
    "Ð": "N",
    "ð": "n",
}

# 2. Homologación de variantes de escritura de cantones en la base de homicidios:
#    En los registros policiales existen variantes de tipeo o nombres históricos largos para
#    ciertos cantones que en el clasificador cartográfico oficial (DPA del INEC) tienen otro
#    nombre corto o unido.
#
#    ¿Por qué la CLAVE del diccionario es una TUPLA `(provincia, canton_erroneo)` y no solo el cantón?
#    Porque el nombre "SAN MIGUEL DE SALCEDO" aparece digitado en DOS provincias distintas con
#    significados geográficos diferentes:
#      • En COTOPAXI, "SAN MIGUEL DE SALCEDO" es el nombre completo del cantón cuyo nombre oficial
#        en el mapa del INEC es "SALCEDO" (coordenadas ~ -1.04, -78.59).
#      • En BOLIVAR, existe un registro digitado por error como "SAN MIGUEL DE SALCEDO", pero sus
#        coordenadas GPS (-1.7061, -79.11753) y su provincia pertenecen al cantón "SAN MIGUEL"
#        (San Miguel de Bolívar).
#    Usar la pareja `(provincia, canton)` evita mezclar ambos cantones y asigna a cada uno su
#    nombre oficial exacto según la jurisdicción provincial donde ocurrió el hecho.
MAPEO_HOMOLOGACION_CANTONES: dict[tuple[str, str], str] = {
    # Variantes ortográficas y de desambiguación interprovincial:
    ("LOS RIOS", "PUEBLO VIEJO"):                "PUEBLOVIEJO",
    ("ORELLANA", "PUERTO FRANCISCO DE ORELLANA"): "ORELLANA",
    ("COTOPAXI", "SAN MIGUEL DE SALCEDO"):        "SALCEDO",
    ("BOLIVAR",  "SAN MIGUEL DE SALCEDO"):        "SAN MIGUEL",
    # Antiguas "Zonas No Delimitadas" (Código INEC 90) homologadas según resoluciones
    # legales de fijación de límites territoriales internos (2015–2017):
    #   • MANGA DEL CURA → MANABI / EL CARMEN (Consulta Popular CNE 27-sep-2015, R.O. N.° 611;
    #     Ley Fijación de Límites promulgada en R.O. Suplemento N.° 994 del 28-abr-2017).
    #   • LAS GOLONDRINAS → IMBABURA / COTACACHI (Consulta Popular CNE 03-abr-2016;
    #     Ley Fijación de Límites promulgada en R.O. Suplemento N.° 999 del 08-may-2017).
    #   • EL PIEDRERO → CANAR / LA TRONCAL (Adscripción administrativa SENPLADES Acuerdo N.° 557-2012
    #     Distrito 03D03 La Troncal y Subzona Policial Cañar N.° 3 en el clasificador MDG/INEC).
    ("MANABI",   "MANGA DEL CURA"):               "EL CARMEN",
    ("IMBABURA", "LAS GOLONDRINAS"):              "COTACACHI",
    ("CANAR",    "EL PIEDRERO"):                  "LA TRONCAL",
}

# 3. Homologación cartográfica de los 3 polígonos `DPA_PROVIN == '90'` ("ZONA NO DELIMITADA")
#    en el shapefile `nxcantones.shp`:
#    Cada clave es el nombre `CANTON_MAPA` original del polígono en el shapefile y su valor es
#    una tupla `(provincia_oficial, canton_oficial, sustento_normativo)` para integrar el polígono
#    a su jurisdicción vigente sin dejar huecos cartográficos en el territorio continental.
MAPEO_ZONAS_NO_DELIMITADAS_SHP: dict[str, tuple[str, str, str]] = {
    "MANGA DEL CURA": (
        "MANABI",
        "EL CARMEN",
        "Consulta Popular CNE (R.O. 611, 2015) / Ley R.O.S. 994 (28-abr-2017)",
    ),
    "LAS GOLONDRINAS": (
        "IMBABURA",
        "COTACACHI",
        "Consulta Popular CNE (03-abr-2016) / Ley R.O.S. 999 (08-may-2017)",
    ),
    "EL PIEDRERO": (
        "CANAR",
        "LA TRONCAL",
        "SENPLADES Acuerdo 557-2012 (Distrito 03D03) / Subzona Policial Cañar N.° 3",
    ),
}



# =========================================================================
# ESQUEMA CONSOLIDADO DE 21 COLUMNAS FINALES (Fase 5)
# =========================================================================
# Orden oficial de las 21 columnas limpias según docs/diccionario_datos.md
# y la arquitectura del proyecto (equivale al dplyr::select() de R Fase 13).
#
# Breve guía técnica de los tipos de datos (dtypes) de Pandas usados aquí:
#   • string        → Texto nativo de Pandas (admite valores faltantes `pd.NA` sin mezclarse con números).
#   • category      → Equivalente al `factor` de R. En vez de guardar 38,000 veces el texto
#                     "ECUATORIANA" en memoria, Pandas guarda una tabla pequeña de categorías únicas
#                     y un código numérico interno por fila (reduce drásticamente el peso en RAM y Parquet).
#   • datetime64[ns]→ Tipo temporal nativo con precisión de nanosegundos (permite extraer mes, trimestre,
#                     ordenar cronológicamente e indexar series temporales en la Fase 6).
#   • Int64         → Entero de 64 bits "nulable" (con "I" mayúscula). A diferencia del `int64` clásico,
#                     sí soporta celdas vacías (`pd.NA`) sin forzar toda la columna a decimal.
#   • float64       → Número real de doble precisión (admite decimales en coordenadas, horas y edades).
COLUMNAS_FINALES_21 = [
    "codigo_caso",           # 1.  str/string — Identificador policial codificado
    "tipo_delito",           # 2.  category   — Tipificación legal
    "fecha_hecho",           # 3.  datetime64 — Fecha exacta (YYYY-MM-DD)
    "anio_hecho",            # 4.  Int64      — Año de ocurrencia (2010-2024)
    "mes_hecho",             # 5.  category   — Mes del suceso
    "dia_semana",            # 6.  category   — Día de la semana
    "hora_aproximada",       # 7.  float64    — Hora decimal aproximada del evento
    "provincia",             # 8.  category   — Nombre oficial de la provincia
    "canton",                # 9.  category   — Nombre oficial del cantón
    "zona_tipo",             # 10. category   — Urbano / Rural / SD
    "lugar_especifico",      # 11. category   — Espacio de la agresión
    "tipo_arma",             # 12. category   — Instrumento del deceso
    "motivacion_detalle",    # 13. category   — Causa hipotética
    "causa_especifica",      # 14. category   — Detalle fáctico del móvil
    "edad_victima",          # 15. float64    — Edad en años (admite decimales en lactantes)
    "sexo_victima",          # 16. category   — Género biológico
    "nacionalidad_victima",  # 17. category   — País de origen
    "latitud",               # 18. float64    — Coordenada Y validada/reparada (desde lat_num)
    "longitud",              # 19. float64    — Coordenada X validada/reparada (desde lon_num)
    "AUX_HORA_SISTEMA",      # 20. Int64      — Auditoría horaria interna (0-23)
    "AUX_MINUTO_SISTEMA",    # 21. Int64      — Auditoría de minutos interna (0-59)
]

# Las 12 columnas de texto de "baja cardinalidad" (pocos valores distintos repetidos en miles de filas,
# ej. 24 provincias, 7 días, 12 meses) que se convierten a tipo `category` en la Fase 5.
# NOTA: `codigo_caso` NO se incluye aquí porque casi cada fila tiene un código único (alta cardinalidad).
COLUMNAS_CATEGORICAS_FINALES = [
    "tipo_delito",
    "mes_hecho",
    "dia_semana",
    "provincia",
    "canton",
    "zona_tipo",
    "lugar_especifico",
    "tipo_arma",
    "motivacion_detalle",
    "causa_especifica",
    "sexo_victima",
    "nacionalidad_victima",
]

# Mapeo que homologa las coordenadas numéricas validadas en la Fase 4
# (lat_num / lon_num) hacia los nombres definitivos del diccionario de datos.
# Se pasa a `df.rename(columns=MAPEO_COORDENADAS_FINALES)` en el Paso 5.1.
MAPEO_COORDENADAS_FINALES = {
    "lat_num": "latitud",
    "lon_num": "longitud",
}

# =========================================================================
# ARCHIVOS DE SALIDA INTERMEDIA
# =========================================================================
# Cada fase guarda su resultado en un archivo .parquet dentro de data/interim/.
# Parquet es un formato binario, comprimido y que respeta los tipos de datos
# (reemplaza al .rds de R). Es mucho más rápido de leer que un CSV.
INTERIM_RENOMBRADO = INTERIM_DIR / "homi_renombrado.parquet"                  # Salida Fase 1 (ingesta)
INTERIM_NORMALIZADO = INTERIM_DIR / "homi_normalizado.parquet"                # Salida Fase 2 (texto limpio)
INTERIM_FILTRADO = INTERIM_DIR / "homi_filtrado_2024.parquet"                 # Salida Fase 3 (continental <=2024)
INTERIM_INSULAR_EXCLUIDO = INTERIM_DIR / "homi_insular_excluido.parquet"      # Trazabilidad Fase 3 (Galápagos)
INTERIM_GEO_CORRECTOS = INTERIM_DIR / "geo_correctos.parquet"                 # Salida Fase 4 (1ra auditoría sjoin)
PROCESSED_GEORREFERENCIADO = PROCESSED_DIR / "homi_georreferenciado.parquet"  # Salida Fase 4 (ensamble completo)

# =========================================================================
# ARCHIVOS DE SALIDA FINAL (Fase 5)
# =========================================================================
# Archivos definitivos que se generarán en la Fase 5 (exportación final):
#   1. CSV UTF-8    → texto plano separado por comas para Excel, R o cualquier software externo.
#   2. Parquet      → formato columnar binario con tipos preservados para Python (Fase 6).
#   3. GeoPackage   → contenedor espacial SQLite estándar OGC en un solo archivo `.gpkg`
#                     (reemplaza al `.shp` antiguo evitando truncar nombres de columnas a 10 letras).
SALIDA_CSV_FINAL = PROCESSED_DIR / "homi_Final_Continental_Etiquetado.csv"
SALIDA_PARQUET_FINAL = PROCESSED_DIR / "homi_final.parquet"
SALIDA_GPKG_FINAL = PROCESSED_DIR / "homi_final.gpkg"

# Reportes estructurados y visualizaciones diagnósticas (Pasos 5.5 y 5.6):
#   • .json → datos estructurados clave-valor legibles por código o dashboards.
#   • .md   → tabla ejecutiva en formato Markdown lista para copiar/anexar a la tesis.
#   • .png  → mapas diagnósticos renderizados a 300 DPI (calidad de impresión editorial).
SALIDA_AUDITORIA_JSON = REPORTS_DIR / "auditoria_pipeline.json"
SALIDA_AUDITORIA_MD = REPORTS_DIR / "auditoria_pipeline.md"
SALIDA_MAPA_DIAGNOSTICO = FIGURAS_DIR / "mapa_diagnostico_continental.png"

# Artefactos de trazabilidad insular (Galápagos — estrictamente separados de la base continental):
#   • homi_galapagos_referencia.parquet → tabla insular validada espacialmente (NO entra en homi_final.parquet).
#   • mapa_diagnostico_galapagos.png    → mapa diagnóstico del archipiélago a 300 DPI.
SALIDA_PARQUET_GALAPAGOS = PROCESSED_DIR / "homi_galapagos_referencia.parquet"
SALIDA_MAPA_GALAPAGOS = FIGURAS_DIR / "mapa_diagnostico_galapagos.png"


# ============================================================================
# FASE 6A: UNIDADES ESPACIALES, POBLACIÓN, TASAS Y SERIES EXÓGENAS
# ============================================================================
# Centraliza las rutas y constantes principales de los 4 módulos de Fase 6A
# (`src/eda_espaciotemporal/`), conservando intactas todas las constantes de Fases 1–5.

# ── Directorios de entrada y salida de Fase 6A ──
RAW_EXOGENAS_DIR = RAW_DIR / "variables_adicionales"     # Libros Excel crudos (solo lectura)
PROCESSED_FASE6A_DIR = PROCESSED_DIR / "fase6a"          # 6 artefactos verificados (Parquet + GPKG)
REPORTS_EDA_DIR = REPORTS_DIR / "eda"                    # 3 reportes Markdown de Fase 6A

# ── Nombres y rutas de los 3 libros Excel institucionales (INEC / BCE) ──
NOMBRE_EXCEL_POBLACION_FASE6A = "Tabulado_cantonal_2010-2035_rev2024.xlsx"
NOMBRE_EXCEL_IPC_FASE6A = "BCEData-4.2.1-202611302213.xlsx"
NOMBRE_EXCEL_REESS_FASE6A = "Indicadores Laborales_Empleo_05_2026.xlsx"

ARCHIVO_EXCEL_POBLACION_FASE6A = RAW_EXOGENAS_DIR / NOMBRE_EXCEL_POBLACION_FASE6A
ARCHIVO_EXCEL_IPC_FASE6A = RAW_EXOGENAS_DIR / NOMBRE_EXCEL_IPC_FASE6A
ARCHIVO_EXCEL_REESS_FASE6A = RAW_EXOGENAS_DIR / NOMBRE_EXCEL_REESS_FASE6A

# ── Nombres y rutas de los 6 artefactos de datos publicados en data/processed/fase6a/ ──
NOMBRE_POBLACION_FASE6A = "poblacion_cantonal_2010_2035.parquet"
NOMBRE_TASAS_ANUAL_FASE6A = "tasas_homicidios_cantonal_anual.parquet"
NOMBRE_TASAS_MENSUAL_FASE6A = "tasas_homicidios_cantonal_mensual.parquet"
NOMBRE_GPKG_CONTINENTAL_FASE6A = "unidades_cantonales_continental.gpkg"
CAPA_GPKG_CONTINENTAL_FASE6A = "unidades_cantonales_continental"
NOMBRE_PANEL_NACIONAL_FASE6A = "panel_nacional_mensual.parquet"
NOMBRE_PANEL_PROVINCIAL_FASE6A = "panel_provincial_mensual.parquet"

SALIDA_POBLACION_FASE6A = PROCESSED_FASE6A_DIR / NOMBRE_POBLACION_FASE6A
SALIDA_TASAS_ANUAL_FASE6A = PROCESSED_FASE6A_DIR / NOMBRE_TASAS_ANUAL_FASE6A
SALIDA_TASAS_MENSUAL_FASE6A = PROCESSED_FASE6A_DIR / NOMBRE_TASAS_MENSUAL_FASE6A
SALIDA_GPKG_CONTINENTAL_FASE6A = PROCESSED_FASE6A_DIR / NOMBRE_GPKG_CONTINENTAL_FASE6A
SALIDA_PANEL_NACIONAL_FASE6A = PROCESSED_FASE6A_DIR / NOMBRE_PANEL_NACIONAL_FASE6A
SALIDA_PANEL_PROVINCIAL_FASE6A = PROCESSED_FASE6A_DIR / NOMBRE_PANEL_PROVINCIAL_FASE6A

# ── Reportes Markdown generados por Fase 6A en reports/eda/ ──
SALIDA_REPORTE_AUDITORIA_EXOGENAS = REPORTS_EDA_DIR / "auditoria_exogenas_raw.md"
SALIDA_REPORTE_POBLACION_TASAS = REPORTS_EDA_DIR / "verificacion_poblacion_tasas.md"
SALIDA_REPORTE_SERIES_EXOGENAS = REPORTS_EDA_DIR / "verificacion_series_exogenas.md"

# ── Parámetros temporales y cartográficos de Fase 6A ──
ANIO_INICIO_ESTUDIO = 2010             # Primer año de análisis (homicidios, población y exógenas)
ANIO_FIN_VENTANA_PLAN_FASE6A = 2023    # Corte original del Plan de Tesis (2024 = extension_2024)
ANIO_FIN_POBLACION_INEC = 2035         # Último año del tabulado de proyecciones INEC (2010-2035)
CRS_METRICO_FASE6A = 32717             # WGS 84 / UTM Zona 17 Sur (metros, Ecuador continental)


# ============================================================================
# FASE 6B: EDA ESPACIOTEMPORAL Y CORRELACIONES
# ============================================================================
# Configuración centralizada de Fase 6B (EDA temporal, espacial formal y
# correlaciones OE1). Conserva intactas las constantes de Fases 1–5 y Fase 6A.

# ── Cortes temporales y control estricto anti-data-leakage ──
ANIO_CORTE_ANALISIS = 2023             # Corte analítico principal (Plan de Tesis 2010-2023)
ANIO_TEST = 2024                       # Año reservado de prueba fuera de muestra (extensión 2024)
ANIO_MAX_CORRELACIONES_FASE6B = ANIO_TEST - 1  # Filtro estricto `anio <= ANIO_TEST - 1` (evita leakage)
SEMILLA_ALEATORIA_FASE6B = 42          # Semilla determinista para permutaciones (Moran, Gi*, Ripley)

# ── Directorios de salida de Fase 6B ──
DATA_PROCESSED_FASE6B_DIR = PROCESSED_DIR / "fase6b"
REPORTS_FIGURES_EDA_DIR = REPORTS_DIR / "figures" / "eda"

# ── Nombres base y rutas de artefactos de salida de Fase 6B ──
NOMBRE_CATALOGO_HITOS_FASE6B = "catalogo_hitos_seguridad_mensual.parquet"
NOMBRE_SERIES_TEMPORALES_FASE6B = "series_temporales_eda_6b.parquet"
NOMBRE_UNIDADES_H3_FASE6B = "unidades_espaciales_h3.gpkg"
CAPA_UNIDADES_H3_FASE6B = "unidades_espaciales_h3"
NOMBRE_ESTADISTICOS_ESPACIALES_FASE6B = "estadisticos_espaciales_6b.parquet"
NOMBRE_CORRELACIONES_OE1_FASE6B = "correlaciones_exogenas_oe1_6b.parquet"
NOMBRE_REPORTE_EDA_FASE6B = "reporte_eda_espaciotemporal_6b.md"
NOMBRE_EXCEL_INSPECCION_FASE6B = "inspeccion_visual_fase6b.xlsx"

SALIDA_CATALOGO_HITOS_FASE6B = DATA_PROCESSED_FASE6B_DIR / NOMBRE_CATALOGO_HITOS_FASE6B
SALIDA_SERIES_TEMPORALES_FASE6B = DATA_PROCESSED_FASE6B_DIR / NOMBRE_SERIES_TEMPORALES_FASE6B
SALIDA_UNIDADES_H3_FASE6B = DATA_PROCESSED_FASE6B_DIR / NOMBRE_UNIDADES_H3_FASE6B
SALIDA_ESTADISTICOS_ESPACIALES_FASE6B = DATA_PROCESSED_FASE6B_DIR / NOMBRE_ESTADISTICOS_ESPACIALES_FASE6B
SALIDA_CORRELACIONES_OE1_FASE6B = DATA_PROCESSED_FASE6B_DIR / NOMBRE_CORRELACIONES_OE1_FASE6B
SALIDA_REPORTE_EDA_FASE6B = REPORTS_EDA_DIR / NOMBRE_REPORTE_EDA_FASE6B
SALIDA_EXCEL_INSPECCION_FASE6B = REPORTS_EDA_DIR / NOMBRE_EXCEL_INSPECCION_FASE6B

# ── Parámetros de presupuesto RAM (8 GB) y escala micro-espacial ──
H3_RESOLUCION_FASE6B = 8               # Hexágonos Uber H3 (~0.74 km², arista ~460 m, escala ~1 km)
H3_SOLO_CELDAS_ACTIVAS_FASE6B = True   # Acota malla H3 / KDE / Ripley a celdas activas y focos urbanos


