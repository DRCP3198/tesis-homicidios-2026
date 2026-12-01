# Auditoría de Solo Lectura de Fuentes Exógenas Excel (`auditar_exogenas.py`)

*   **Author:** Alulestad
*   **Status:** Approved
*   **Date:** 2026-11-30

--------------------------------------------------------------------------------

## Overview

Este documento define el diseño de `src/eda_espaciotemporal/auditar_exogenas.py`, una herramienta CLI de solo lectura y ejecución bajo demanda para inspeccionar libros Excel institucionales provenientes del Instituto Nacional de Estadística y Censos (INEC), el Banco Central del Ecuador (BCE), el Ministerio de Gobierno (MDG) y el Servicio Nacional de Atención Integral (SNAI) que alimentarán las Fases 6 y 7 del proyecto `tesis-homicidios-2026`. La herramienta escanea una carpeta parametrizada (por defecto `data/raw/variables_adicionales/`, reutilizable cuando los insumos pasen a `data/external/`) y genera un reporte factual para lectura humana en `reports/eda/auditoria_exogenas_raw.md` junto con un resumen compacto en consola, sin modificar los archivos fuente ni ningún código, dato o prueba de las Fases 1 a 5.

## The Problem

Las Fases 6 (`src/eda_espaciotemporal/`) y 7 (`src/modelado/exogenas.py`) deben integrar variables exógenas oficiales (proyecciones poblacionales cantonales del INEC, indicadores laborales de la Encuesta Nacional de Empleo, Desempleo y Subempleo —ENEMDU—, series macroeconómicas del BCE y futuras entregas del MDG y SNAI) alineadas temporal y territorialmente con la base depurada de homicidios (`2010–2023` según el Plan de Tesis y extensión `2010–2024`).

Los insumos actuales en `data/raw/variables_adicionales/` (`BCEData-4.2.1-202611302213.xlsx` de `0.90 MB`, `Indicadores Laborales_Empleo_05_2026.xlsx` de `11.74 MB` y `Tabulado_cantonal_2010-2035_rev2024.xlsx` de `0.43 MB`) llegan como libros `.xlsx` heterogéneos con múltiples pestañas (portadas, índices, notas metodológicas, hojas ocultas y gráficos), encabezados desplazados con celdas combinadas e imágenes incrustadas. Inspeccionarlos manualmente en Excel para localizar filas de encabezado (`skiprows`/`usecols`), verificar rangos de años, detectar cambios de frecuencia (como la transición trimestral a mensual en ENEMDU) y contrastar etiquetas territoriales contra la División Político-Administrativa (DPA) oficial es lento, difícil de reproducir con nuevas entregas y arriesga bloquear o alterar los archivos originales en Windows.

La solución propuesta entrega un auditor de solo lectura que extrae hechos estructurales verificables (coordenadas de Excel `A..L` y filas numeradas desde `1`, dimensiones reales, celdas combinadas, alertas de fórmulas sin valor guardado y vistas previas iniciales/finales sanitizadas) junto con conteos factuales y evidencias literales de celda sobre cobertura temporal, periodicidad y coincidencias territoriales, sirviendo como insumo directo para diseñar los parsers de las Fases 6 y 7.

## Goals

*   Inspeccionar en modo solo lectura los archivos `.xlsx` de un directorio parametrizado (`--input-dir`, por defecto `data/raw/variables_adicionales/`), emitiendo alertas explícitas cuando un archivo supere `30 MB` comprimidos o `150 MB` de XML descomprimido, y aplicando un tope duro de omisión si supera `300 MB` de XML descomprimido o `100 MB` en `xl/sharedStrings.xml`.
*   Generar en `reports/eda/auditoria_exogenas_raw.md` un reporte factual navegable con una tabla de triaje inicial y bloques desplegables `<details>` por pestaña, mostrando filas numeradas desde `1` y columnas `A..L` (indicando columnas omitidas) con sanitización Markdown y HTML.
*   Reportar por cada pestaña: estado de visibilidad (`visible`/`hidden`/`veryHidden`), tipo (`HOJA_CON_DATOS`, `HOJA_VACIA`, `HOJA_GRAFICO`), dimensiones reales sin confiar en `ws.max_row`, conteo de rangos combinados, conteo de fórmulas sin valor cacheado (`FORMULA_NO_CACHE`), primeras `15` y últimas `5` filas no vacías (sin duplicar filas cuando haya `<= 20` filas no vacías).
*   Acumular durante el recorrido completo de cada hoja (antes de recortar la vista previa) conteos factuales sobre: años (`2000–2035`) frente a las ventanas `2010–2023` y `2010–2024`, señales de periodicidad y cadencia anual, y coincidencias territoriales contra la tabla de atributos del shapefile oficial del INEC (`24` provincias y `221` cantones por código `DPA_CANTON`, separando las `3` antiguas Zonas No Delimitadas código `90`), respaldando cada hallazgo positivo con una muestra acotada de evidencias `(fila, col, valor_literal)` y banderas de ambigüedad (homónimos provincia/cantón, homónimos multiprovinciales y subconjuntos de `3` a `10` cantones como las 5 ciudades autorrepresentadas de ENEMDU: Quito, Guayaquil, Cuenca, Machala y Ambato).
*   Mantener continuidad operativa ante carpetas heterogéneas: registrar archivos `.xls` como `UNSUPPORTED_XLS` sin abortar, omitir bloqueos temporales de Office (`~$*`) contabilizándolos, aislar fallos de lectura por archivo o pestaña y devolver códigos de salida deterministas (`0`, `1`, `2`).
*   No modificar ningún archivo de código, dato ni las `124` pruebas de las Fases 1 a 5; la única edición a archivos existentes es añadir `openpyxl>=3.1,<4.0` en `requirements.txt`.

## Non-Goals

*   Parsear, limpiar, transformar o escribir datasets exógenos en `data/interim/` o `data/processed/` (alcance de Fases 6 y 7).
*   Construir clasificadores heurísticos complejos de tipo de hoja, periodicidad definitiva o nivel geográfico que infieran conclusiones sin respaldo directo en conteos factuales.
*   Instalar `xlrd`, leer archivos binarios `.xls` o ejecutar macros de archivos `.xlsm`.
*   Integrar el script en CI o modificar la batería de pruebas de las Fases 1 a 5.
*   Producir un contrato de salida pensado para consumo automático por otro software (el consumidor exclusivo es lectura humana del equipo de tesis).

## Open Questions

Ninguna — todas las decisiones abiertas quedaron cerradas antes del plan detallado de implementación (incluyendo el archivo aislado `tests/test_auditar_exogenas.py` para casos borde sintéticos).

## Critical User Journeys (CUJs)

### CUJ 1: Auditoría inicial del inventario actual en `data/raw/variables_adicionales/`

*   **Given**: Entorno virtual `.venv` (Python 3.13, con `geopandas`, `pytest` y las dependencias de `requirements.txt` instaladas incluyendo `openpyxl>=3.1,<4.0`), los 3 archivos `.xlsx` de INEC/BCE presentes en `data/raw/variables_adicionales/` y el shapefile `data/raw/cartografia/nxcantones.shp` disponible en el repositorio.
*   **When**: Un autor ejecuta `python -m src.eda_espaciotemporal.auditar_exogenas` desde la raíz del repositorio sin argumentos adicionales.
*   **Then**: El script recorre los 3 libros sin modificar archivos fuente, crea `reports/eda/` si no existe, escribe `reports/eda/auditoria_exogenas_raw.md` con tabla de triaje y bloques `<details>` por pestaña mostrando coordenadas reales de Excel (`A..L`, filas desde `1`) más conteos factuales y evidencias de años, periodicidad y catálogo INEC, imprime el resumen ASCII compacto en consola y termina con código de salida `0`.

### CUJ 2: Reejecución futura sobre `data/external/` con archivos mixtos y bloqueos de Office

*   **Given**: Una carpeta `data/external/` con libros `.xlsx` nuevos (alguno mayor a `30 MB`), un archivo heredado `.xls`, un archivo temporal abierto por Excel (`~$encuesta.xlsx`) y un `.xlsx` dañado o cifrado.
*   **When**: Un autor ejecuta `python -m src.eda_espaciotemporal.auditar_exogenas --input-dir data/external --output reports/eda/auditoria_external.md`.
*   **Then**: El script omite `~$encuesta.xlsx` contabilizándolo, registra el `.xls` bajo `UNSUPPORTED_XLS` con nota de conversión, añade la bandera `SIZE_GT_30MB` al libro grande, aísla el libro dañado bajo `READ_ERROR` con el tipo de excepción sin interrumpir el resto, escribe el reporte completo en la ruta indicada y devuelve código de salida `2`.

### CUJ 3: Diagnóstico de anomalías estructurales en libros institucionales complejos

*   **Given**: Un libro `.xlsx` del INEC o BCE con una pestaña `Chartsheet`, hojas ocultas, encabezados con celdas combinadas, fórmulas sin valor cacheado, notas al pie con menciones a `"Quito"` y datos ENEMDU que cubren únicamente las 5 ciudades autorrepresentadas con cambio de frecuencia de trimestral a mensual entre años.
*   **When**: El autor ejecuta el auditor y revisa `reports/eda/auditoria_exogenas_raw.md`.
*   **Then**: El reporte registra la pestaña `Chartsheet` como `HOJA_GRAFICO` sin fallar, marca las hojas ocultas con `HIDDEN_SHEET`, reporta celdas combinadas y el conteo de fórmulas sin valor guardado (`FORMULA_NO_CACHE`), excluye los pies de página del conteo territorial, señala el subconjunto de 5 cantones con `SUBSET_CANTONAL_3_10` citando filas exactas y muestra la cadencia distinta por año (`MIXED_CADENCE`).

## Technical Plan (Architecture)

El auditor se estructura en **tres etapas desacopladas** respaldadas por `@dataclass(frozen=True)` con campos inmutables (`AuditReport` → `FileAudit` → `SheetAudit`), separando la lectura de disco y acumulación factual, la consolidación de banderas sin I/O y el renderizado dual (Markdown y consola).

```mermaid
flowchart TD
    CLI["CLI: python -m src.eda_espaciotemporal.auditar_exogenas"] --> E1A["1a. Descubrimiento ordenado y filtro de extensiones"]
    SHP["nxcantones.shp (ignore_geometry=True)"] --> CAT["CatalogoTerritorialINEC"]
    E1A -->|"~$*"| LOCK["Contador temporales_office"]
    E1A -->|".xls / otros"| UNSUP["FileAudit (UNSUPPORTED_XLS / UNSUPPORTED_FORMAT)"]
    E1A -->|".xlsx"| E1B["1b. Sonda ZIP/XML stdlib y tope de tamaño"]
    E1B -->|"XML > 300 MB o sharedStrings > 100 MB"| SKIP["FileAudit (SKIPPED_TOO_LARGE)"]
    E1B -->|"MB XML, mergeCells, f sin v"| E1C["1c. Streaming openpyxl + acumulador factual"]
    CAT --> E1C
    E1C -->|"Head 15, Tail 5 (A..L) + conteos acumulados"| E2["2. Consolidación factual y banderas (sin I/O)"]
    E2 --> IR["AuditReport (FileAudit / SheetAudit)"]
    LOCK --> IR
    UNSUP --> IR
    SKIP --> IR
    IR --> E3A["3a. MarkdownRenderer -> reports/eda/auditoria_exogenas_raw.md"]
    IR --> E3B["3b. ConsoleRenderer -> stdout (ASCII <= 110 cols)"]
```

### Etapa 0 (Arranque) — Reutilización de Fases 1–5 y catálogo territorial INEC

El módulo reutiliza constantes y utilidades existentes sin modificar archivos de las Fases 1 a 5 ni mutar estado compartido:

*   Desde `src/ingesta/config.py`: `PROJECT_ROOT`, `RAW_DIR`, `REPORTS_DIR`, `ARCHIVO_SHAPEFILE_CANTONES`, `ANIO_MAXIMO` (`2024`), `PROVINCIA_INSULAR` (`"GALAPAGOS"`) y `MAPEO_CARACTERES_CORRUPTOS_SHP` (`{"Ð": "N", "ð": "n"}`).
*   Desde `src/utils/texto.py`: `normalizar_texto` (aplica recorte de espacios extremos, mayúsculas y transliteración ASCII con `unidecode`; `MAPEO_CARACTERES_CORRUPTOS_SHP` debe ejecutarse antes para evitar que `"Ð"` en el shapefile se convierta en `"D"`).
*   Por congelación de Fases 1–5, `DEFAULT_INPUT_DIR = RAW_DIR / "variables_adicionales"` y `DEFAULT_OUTPUT_MD = REPORTS_DIR / "eda" / "auditoria_exogenas_raw.md"` se definen localmente y deberán trasladarse a `src/ingesta/config.py` cuando la Fase 6 incorpore `EXTERNAL_DIR` y `EDA_REPORTS_DIR`.

Para construir `CatalogoTerritorialINEC` al iniciar:

*   Se lee únicamente la tabla de atributos del shapefile mediante `gpd.read_file(ARCHIVO_SHAPEFILE_CANTONES, ignore_geometry=True)`, evitando cargar geometrías (`17.25 MB`), reproyectar o emitir salida a consola.
*   El shapefile contiene `224` registros (`221` cantones oficiales + `3` polígonos de antiguas Zonas No Delimitadas con `DPA_PROVIN == "90"`: `9001 LAS GOLONDRINAS`, `9003 MANGA DEL CURA`, `9004 EL PIEDRERO`, que producen `25` valores distintos en `DPA_DESPRO`). Se particiona explícitamente:
    *   `DPA_PROVIN == "90"` → conjunto `ex_znd` (excluido de los denominadores de provincias y cantones oficiales).
    *   `DPA_DESPRO` normalizado igual a `PROVINCIA_INSULAR` (`"GALAPAGOS"`, `DPA_PROVIN == "20"`) → `3` cantones insulares.
    *   Resto de filas → `23` provincias continentales y `218` cantones continentales.
*   Los `221` cantones oficiales (`218` continentales + `3` insulares) se indexan por su código de 4 dígitos `DPA_CANTON` (con ceros iniciales preservados) y las `24` provincias por `DPA_PROVIN` (2 dígitos). En paralelo se conservan los conjuntos de nombres únicos normalizados (`DPA_DESPRO` y `DPA_DESCAN`), documentando que el número de nombres únicos de cantón es menor a `221` por homónimos multiprovinciales (p. ej., `BOLIVAR` en Carchi `0402` y Manabí `1302`; `OLMEDO` en Loja `1116` y Manabí `1318`) y calculando dinámicamente `homonimos_prov_canton = provincias ∩ cantones`.
*   Si el shapefile no existe o falla su lectura, el catálogo se marca `disponible = False` y la auditoría continúa emitiendo el reporte sin cruce territorial.

### Etapa 1 — Descubrimiento, sonda ZIP/XML y streaming `openpyxl` con acumulación factual

*   **Descubrimiento y enrutamiento de archivos:** Recorrido recursivo en orden lexicográfico ascendente por ruta relativa POSIX sobre archivos regulares, con filtro opcional `--glob` aplicado sobre la ruta relativa POSIX antes de clasificar. Las extensiones se evalúan en minúsculas:
    *   Temporales de Office (`nombre.startswith("~$")`) se omiten y se suman a `temporales_office`.
    *   `.xlsx` pasa a la sonda ZIP/XML y al streaming `openpyxl`.
    *   `.xls` se registra como `UNSUPPORTED_XLS` con nota de acción sin abortar.
    *   Otros formatos de hoja de cálculo (`.xlsb`, `.ods`, `.xlsm`) se registran como `UNSUPPORTED_FORMAT`.
    *   Otros archivos (`.csv`, `.pdf`, etc.) se contabilizan en `otros_no_excel`.
    *   Una carpeta vacía (`0` archivos) produce un reporte válido con código de salida `0`.
*   **Sonda liviana ZIP/XML (librería estándar):** Antes de abrir `openpyxl`, `zipfile.ZipFile.infolist()` mide el tamaño comprimido (MB), el tamaño total XML descomprimido (MB) y el tamaño descomprimido de `xl/sharedStrings.xml` (MB). Si el XML total supera `300 MB` o `sharedStrings.xml` supera `100 MB`, el archivo se clasifica como `SKIPPED_TOO_LARGE` sin descomprimirlo. Por debajo de ese tope, se mapean los miembros `xl/worksheets/*.xml` desde `xl/workbook.xml` y `xl/_rels/workbook.xml.rels` (normalizando rutas relativas o con `/` inicial, ignorando destinos externos, `..` y `chartsheets/`) y se recorren con `ET.iterparse` en memoria acotada por streaming para contar rangos `<mergeCell>` (con muestra acotada de hasta `10` rangos que inicien en filas `1..15`) y celdas con fórmula `<f>` sin valor cacheado `<v>` no vacío (excluyendo fórmulas con `t="str"`).
*   **Streaming `openpyxl` y acumulación separada de la vista previa:** Cada `.xlsx` se abre con `openpyxl.load_workbook(..., read_only=True, data_only=True)` bajo cierre garantizado (`try ... finally: wb.close()`). Por cada pestaña en orden nativo (`S01..Snn`):
    *   Se registra `ws.sheet_state` (`visible`, `hidden`, `veryHidden`). Si es `Chartsheet`, se clasifica como `HOJA_GRAFICO` sin iterar filas.
    *   La dimensión declarada se consulta protegiendo hojas sin etiqueta `<dimension>` mediante `try/except ValueError` antes de invocar `ws.reset_dimensions()`.
    *   Durante una única pasada de streaming sobre todas las filas escaneadas (con topes internos de seguridad `MAX_SCAN_ROWS = 100_000` y `MAX_CONSECUTIVE_EMPTY_ROWS = 500`, marcados con banderas si se alcanzan) se ejecutan en paralelo dos tareas separadas:
        1. **Captura visual acotada:** guarda las primeras `15` y últimas `5` filas no vacías (donde `0` y `False` cuentan como no vacías y espacios/`\xa0` como vacías), recortadas a columnas `A..L` (usando `openpyxl.utils.get_column_letter`) más el conteo de columnas omitidas por fila.
        2. **Acumulación factual sobre todo el rango escaneado:** actualiza conjuntos y contadores de tamaño acotado antes de recortar columnas o descartar filas intermedias: todas las columnas en las primeras `20` filas no vacías (para encabezados anchos de años/periodos/territorios) y las columnas etiqueta `A..F` (ya que los libros INEC/BCE suelen dejar la columna `A` como margen y desplazar provincia/cantón hacia `D..F`) más celdas de fecha en todas las filas escaneadas.
*   **Aislamiento de fallos:** Excepciones de archivo o pestaña (p. ej., `PermissionError`, `BadZipFile`, `InvalidFileException`, `ET.ParseError`, `KeyError`, `OSError`) se capturan de forma aislada registrando el error y acción sugerida. Si una o más pestañas de un libro presentan `error_hoja`, el `FileAudit.estado` se promueve a `READ_ERROR` para reflejar la degradación en el código de salida `2`.

### Etapa 2 — Consolidación factual y banderas con evidencia (sin I/O)

Una función pura transforma los datos acumulados de cada hoja en un `SheetAudit` sin heurísticas complejas ni inferencias ocultas:

*   **Tipo factual de hoja:** `HOJA_GRAFICO`, `HOJA_VACIA` (`0` filas no vacías) o `HOJA_CON_DATOS`, acompañado de sus dimensiones declaradas vs. reales (`filas_no_vacias`, `ultima_fila_no_vacia`, `max_col_real`).
*   **Años (`2000–2035`) y cobertura (`2010–2023`, `2010–2024`):** Extraídos de objetos `date`/`datetime`, tokens temporales explícitos (`2023-01`, `ene-2023`, `2023T1`, `I-2024`, `2010-2024`) y enteros o flotantes enteros (excluyendo `bool`) en las primeras `20` filas no vacías o columnas `A..F`. Reporta rango `min–max`, años faltantes en `2010–2023`, presencia de `2024` (`ANIO_MAXIMO`) y hasta `5` evidencias `(fila, col, valor_literal)`.
*   **Señales de periodicidad y cadencia anual:** Registra apariciones de meses (español/inglés), trimestres (`T1–T4`, `Q1–Q4`, y romanos `I–IV` en celdas `<= 15` caracteres o acompañados de año/trimestre, marcando `ROMAN_AMBIGUOUS` ante menciones ambiguas) y el conteo de periodos distintos observados por año (`cadencia_por_anio`). Si existen al menos dos años completos (excluyendo años parciales de frontera con `<= 5` meses al inicio/fin de serie) con distinta cadencia (p. ej., `4` vs. `12`), activa `MIXED_CADENCE` con hasta `5` evidencias.
*   **Coincidencias territoriales INEC:** Evalúa coincidencias exactas normalizadas sobre celdas `<= 60` caracteres excluyendo filas que inicien por `FUENTE:`, `NOTA:`, `ELABORACION:` u `OBSERVACION:` (tras `normalizar_texto()`). La detección de códigos DPA y `DPA_LEADING_ZERO_LOST` (p. ej., entero `101` frente a `"0101"`) se restringe estrictamente a columnas `A..F` o columnas cuyo encabezado contenga `DPA`, `COD`, `CANTON` o `PROV`. Reporta:
    *   Conteos exactos: `provincias_encontradas` (sobre `24`), `cantones_por_nombre` (con nota de nombres únicos), `codigos_dpa_canton` (sobre `221`), `coincidencias_ex_znd` (sobre `3`) y menciones explícitas de `"NACIONAL"`/`"TOTAL NACIONAL"`.
    *   Hasta `8` muestras literales únicas en orden de aparición con su coordenada `(fila, col, valor_literal)`.
    *   Banderas explícitas sin forzar una clasificación única: `HOMONYM_PROV_CANTON`, `MULTI_PROVINCE_CANTON`, `SUBSET_CANTONAL_3_10` (cuando coinciden entre `3` y `10` cantones sin cobertura amplia de provincias/cantones, visibilizando casos como las 5 ciudades de ENEMDU) y `DPA_LEADING_ZERO_LOST`.

### Etapa 3 — Renderizadores sin estado y contrato CLI

*   **`MarkdownRenderer` (`reports/eda/auditoria_exogenas_raw.md`, `UTF-8`, `newline="\n"`):** Crea directorios padre automáticamente (`mkdir(parents=True, exist_ok=True)`). Emite una jerarquía fija de 4 niveles:
    *   `H1`: Título, fecha UTC, versiones de Python y `openpyxl`, directorio auditado (ruta POSIX relativa a `PROJECT_ROOT`, o nombre base si es externo), estado del catálogo INEC y conteos de inventario.
    *   `H2`: Tabla de triaje (una fila por pestaña/archivo con enlace HTML `<a id="f01-s01"></a>`, tamaño MB, estado, dimensiones reales, cobertura `2010–2023`/`2024`, señales de periodicidad, conteos territoriales y banderas) + leyenda del vocabulario cerrado.
    *   `H3`: Ficha uniforme `[F01] <archivo>` (ruta POSIX segura, MB comprimido y XML descomprimido, estado, banderas de archivo, nota diagnóstica y tabla numerada de pestañas).
    *   `H4`: Ficha `[F01.S01] <nombre escapado>` con tabla clave-valor fija (tipo, visibilidad, dimensiones declaradas vs. reales, `mergeCells`, `formulas_sin_cache`, años/cobertura + evidencia, señales de periodicidad/cadencia + evidencia, conteos y muestras territoriales + evidencia, banderas) y bloque `<details>` con la vista previa sanitizada (`Fila | A | B | ... | L`). Cuando `filas_no_vacias <= 20`, `renderizar_markdown` emite una sola tabla sin duplicar filas superpuestas.
    *   Sanitización determinista: aplica `html.escape()` sobre celdas y nombres de pestaña (evitando cierres `</details>` o HTML crudo), escapa `|`, `\` y `` ` ``, reemplaza `\r\n`/`\n`/`\r` por `↵`, formatea `datetime` sin hora como `YYYY-MM-DD`, muestra celdas vacías como `·` y trunca a `70` caracteres con `…`.
*   **`ConsoleRenderer` (`stdout`, ASCII seguro `<= 110` cols):** `ejecutar_auditoria` permanece sin escrituras a `stdout`; `main()` invoca `ConsoleRenderer` al finalizar para imprimir el resumen de inventario, tabla de una línea por archivo (`ID | Archivo | MB | Estado | Hojas | Banderas`), lista de triaje de alertas/errores y ruta del reporte generado, aplicando reemplazo seguro ante consolas Windows `cp1252`.
*   **Interfaz CLI y códigos de salida:**
    *   `python -m src.eda_espaciotemporal.auditar_exogenas [--input-dir RUTA] [--output RUTA] [--glob PATRON]`.
    *   Códigos de salida: `0` (todos los `.xlsx` procesables auditados sin `READ_ERROR`, aunque existan `.xls`, `~$*`, alertas `> 30 MB` o `0` archivos), `1` (error de argumentos CLI, `--input-dir` inexistente o ruta de salida no escribible), `2` (reporte generado con uno o más `.xlsx` en estado `READ_ERROR` o `SKIPPED_TOO_LARGE`).

## Alternatives Considered

### Alternative A: Instalar `xlrd` para leer archivos binarios `.xls` desde el inicio

*   **Pros**: Permitiría inspeccionar libros heredados en formato BIFF8 (`.xls`) sin conversión previa si una institución entrega ese formato en el futuro.
*   **Cons**: Agrega una dependencia adicional en `requirements.txt` que únicamente soporta `.xls` binario antiguo, no ejerce ningún archivo del inventario actual (los 3 libros son `.xlsx`) y falla igualmente en tablas HTML/XML renombradas como `.xls`.
*   **Reason for Rejection**: Ningún insumo actual requiere `.xls`; registrar `.xls` como `UNSUPPORTED_XLS` con nota de conversión mantiene mínimo el conjunto de dependencias hasta que exista demanda real.

### Alternative B: Construir un motor de clasificación heurística complejo

*   **Pros**: Generaría etiquetas de alto nivel cerradas para tipo de tabla, periodicidad definitiva y nivel geográfico con menos interpretación manual.
*   **Cons**: Introduce umbrales frágiles y falsos positivos sobre libros INEC/BCE (montos o población en `2000–2035` leídos como años, `"Quito"` en notas al pie, las 5 ciudades de ENEMDU confundidas con cobertura cantonal nacional, cambios de periodicidad ocultos) y exige más mantenimiento que los parsers definitivos de Fases 6 y 7.
*   **Reason for Rejection**: Contradice el propósito de diagnóstico factual; mantener conteos objetivos con muestras de evidencia literal y banderas de ambigüedad reduce código y elimina clasificaciones engañosas.

### Alternative C: Reutilizar `cargar_mapa_cantonal()` de `src/validacion_geo/cartografia.py` o leer solo `data/processed/homi_final.parquet`

*   **Pros**: Aprovecharía una función o artefacto ya existente de las Fases 4 y 5 sin escribir un lector de atributos separado.
*   **Cons**: `cargar_mapa_cantonal()` lee `17.25 MB` de polígonos, reproyecta `EPSG:32717 -> 4326`, ejecuta `make_valid()`, imprime banners de Fase 4 a `stdout`, mantiene tildes mezcladas en `DPA_DESPRO` y excluye los `3` cantones de Galápagos. Por otro lado, `homi_final.parquet` solo cubre `211` cantones continentales con homicidios (omite `7` cantones continentales sin eventos y los `3` cantones insulares que completan los `221` cantones oficiales) y exige haber corrido Fases 1–5.
*   **Reason for Rejection**: Leer solo la tabla de atributos con `gpd.read_file(ARCHIVO_SHAPEFILE_CANTONES, ignore_geometry=True)` evita el costo geométrico y la salida a `stdout`, cubre las `24` provincias y los `221` cantones oficiales por código `DPA_CANTON` y deja intacta la Fase 4.

### Alternative D: Omitir la sonda ZIP/XML y depender solo de `openpyxl(read_only=True, data_only=True)`

*   **Pros**: Menos código y una sola apertura del archivo ZIP por libro.
*   **Cons**: `ReadOnlyWorksheet` no expone `ws.merged_cells`, `data_only=True` devuelve `None` silenciosamente en fórmulas sin valor cacheado y no permite detectar expansión XML extrema o `sharedStrings.xml` masivo antes de abrir el libro.
*   **Reason for Rejection**: La sonda liviana basada únicamente en librería estándar (`zipfile` + `ET.iterparse`) protege la memoria antes de abrir `openpyxl` y expone celdas combinadas y fórmulas sin caché sin añadir dependencias externas.

### Alternative E: Usar `pandas.read_excel()` o `python-calamine` en lugar de `openpyxl`

*   **Pros**: `pandas.read_excel()` ya forma parte del ecosistema del proyecto; `python-calamine` lee `.xlsx`, `.xls`, `.xlsb` y `.ods` en Rust con menor tiempo de CPU.
*   **Cons**: `pandas.read_excel()` igual requiere instalar `openpyxl` como motor subyacente, infiere tipos prematuramente y oculta metadatos de pestañas (`sheet_state`, `Chartsheet`, dimensiones declaradas); `python-calamine` añadiría una dependencia binaria no contemplada en el stack de la arquitectura y tampoco expone `merged_cells` ni fórmulas sin caché.
*   **Reason for Rejection**: `openpyxl` provee acceso directo por fila en streaming, `sheet_state`, `Chartsheet`, `reset_dimensions()` y `get_column_letter`, además de quedar disponible para `pandas.read_excel()` en las Fases 6 y 7.

### Alternative F: Ubicar el script fuera de `src/eda_espaciotemporal/` o añadir librerías de formato (`tabulate`, `rich`)

*   **Pros**: Separar el script en `scripts/` mantendría `src/eda_espaciotemporal/` solo con los 4 módulos analíticos de la guía maestra; `tabulate`/`rich` automatizarían anchos de tabla.
*   **Cons**: Rompe la convención uniforme `python -m src.<paquete>.<modulo>` usada en todo el repositorio y amplía `requirements.txt` más allá de `openpyxl` con mayor riesgo de incompatibilidad en terminales Windows `cp1252`.
*   **Reason for Rejection**: Mantener `src/eda_espaciotemporal/auditar_exogenas.py` con renderizado en librería estándar (igual que `src/reportes/metricas_pipeline.py`) preserva la convención de invocación y limita los cambios de dependencias únicamente a `openpyxl`.

--------------------------------------------------------------------------------

## Risks & Mitigations

*   **Expansión XML / `sharedStrings.xml` en laptops de 8 GB RAM:** Un `.xlsx` comprimido pequeño puede expandir a cientos de megabytes de XML o contener un `xl/sharedStrings.xml` muy grande que `openpyxl` carga en RAM al abrir el libro. *Mitigación:* inspeccionar `ZipFile.infolist()` antes de parsear XML o invocar `openpyxl`; si el XML total descomprimido supera `300 MB` o `sharedStrings.xml` supera `100 MB`, omitir el libro como `SKIPPED_TOO_LARGE` (código de salida `2`).
*   **Fuga de memoria y pérdida de `<v>` en `ET.iterparse`:** Invocar `elem.clear()` en cada evento `"end"` borra el texto de `<v>` antes de que el elemento padre `<c>` evalúe si la fórmula tiene caché, y deja referencias colgadas en la raíz del árbol. *Mitigación:* usar `events=("start", "end")`, retener la referencia `root`, evaluar `<f>`/`<v>` al cerrar `<c>` y limpiar solo al cerrar `<c>`/`<row>` junto con `root.clear()`, restringiendo la sonda a hojas OOXML internas válidas (ignorando `TargetMode="External"`, `..` y `chartsheets/`).
*   **Hojas sin etiqueta `<dimension>` en `openpyxl(read_only=True)`:** Llamar a `ws.calculate_dimension()` sobre una `ReadOnlyWorksheet` sin `<dimension ref="..."/>` lanza `ValueError: Worksheet is unsized`. *Mitigación:* envolver `calculate_dimension()` en `try/except ValueError` (registrando `"unsized"`) antes de ejecutar `ws.reset_dimensions()`.
*   **Ruptura de bloques `<details>` o inyección HTML en Markdown:** Celdas o nombres de pestaña con `<`, `>`, `</details>`, `|` o saltos de línea pueden romper el renderizado Markdown. *Mitigación:* aplicar `html.escape()` a celdas y nombres de pestaña además del escape de `|`, `\` y `` ` ``, normalización de saltos de línea a `↵` y truncamiento a `70` caracteres.
*   **Privacidad y datos personales en carpetas futuras:** La herramienta copia muestras literales de las primeras `15` y últimas `5` filas al reporte Markdown y **no detecta ni anonimiza datos personales (PII)**. *Mitigación:* el operador debe verificar que cualquier directorio nuevo entregado a `--input-dir` (en especial futuras entregas de MDG o SNAI) contenga únicamente agregados institucionales públicos antes de ejecutar el auditor o versionar el reporte en Git.

--------------------------------------------------------------------------------

## Non-Functional Requirements

*   **Solo lectura y portabilidad de rutas:** El script nunca escribe en `data/raw/` ni en `data/external/`. Las rutas registradas en el Markdown usan formato POSIX relativo a `PROJECT_ROOT` cuando el archivo reside dentro del repositorio, o relativo a `input_dir` (y nombre base para el directorio raíz) cuando `--input-dir` es externo, evitando exponer rutas locales como `C:\Users\...`.
*   **Memoria y tiempo acotados (laptop de 8 GB RAM):** La lectura de atributos del shapefile evita cargar polígonos; el chequeo previo con `ZipFile.infolist()` bloquea libros sobredimensionados; el streaming `openpyxl` con `deque(maxlen=5)` truncado a 12 columnas y los topes `MAX_SCAN_ROWS = 100_000` y `MAX_CONSECUTIVE_EMPTY_ROWS = 500` acotan el tiempo de recorrido y el uso de memoria por hoja.
*   **Compatibilidad Windows:** Todos los manejadores de archivo se cierran en bloques `try ... finally: wb.close()` y `with ZipFile(...)`; el Markdown se escribe en `UTF-8` (`newline="\n"`) y `stdout` usa salida ASCII segura (`<= 110` columnas) con `errors="replace"`.
*   **Despliegue y reversión (*Rollback*):** La instalación requiere `python -m pip install -r requirements.txt` en `.venv`. La reversión completa consiste en revertir la línea de `openpyxl` en `requirements.txt` y eliminar `src/eda_espaciotemporal/`, `tests/test_auditar_exogenas.py`, `reports/eda/auditoria_exogenas_raw.md` y cualquier reporte adicional generado con `--output`; ningún archivo ni prueba de las Fases 1 a 5 resulta afectado.

--------------------------------------------------------------------------------

## Additional Resources

*   Arquitectura maestra del proyecto: [arquitectura_migracion_r_python.md](../../Guia%20estructurada/927e8113-f390-4fbd-a8da-ad75b1b28308/arquitectura_migracion_r_python.md)
*   Contratos EGM (Elephant-Goldfish Model) de las Fases 1 a 5: [EGM.md](../../EGM.md), [src/ingesta/EGM.md](../../src/ingesta/EGM.md), [src/utils/EGM.md](../../src/utils/EGM.md), [src/validacion_geo/EGM.md](../../src/validacion_geo/EGM.md)
*   Patrón de reportes Markdown en librería estándar: [src/reportes/metricas_pipeline.py](../../src/reportes/metricas_pipeline.py)

## Future Improvements

*   **Soporte opcional para `.xls` / `.xlsb`:** Si futuras entregas institucionales llegan únicamente en formato binario antiguo y no pueden convertirse a `.xlsx`, incorporar un lector opcional sin alterar `FileAudit`.
*   **Traslado de constantes por defecto a `src/ingesta/config.py`:** Cuando la Fase 6 incorpore formalmente `EXTERNAL_DIR` y `EDA_REPORTS_DIR`, migrar `DEFAULT_INPUT_DIR` y `DEFAULT_OUTPUT_MD` al archivo central de configuración.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

Todas las rutas son relativas a `PROJECT_ROOT`. Ningún archivo de código, dato ni ninguno de los 6 archivos de pruebas de las Fases 1 a 5 (`main.py`, `src/ingesta/`, `src/limpieza/`, `src/validacion_geo/`, `src/exportacion/`, `src/reportes/`, `src/visualizacion/`, `src/utils/`, `tests/test_ingesta.py`..`test_galapagos.py`, `data/raw/`, `data/interim/`, `data/processed/`) será modificado.

### Execution Phases & Checkpoints

1.  **Fase A — Dependencia, paquete y catálogo INEC:** Actualizar `requirements.txt`, crear `src/eda_espaciotemporal/__init__.py` y definir en `auditar_exogenas.py` constantes, dataclasses tipados y `cargar_catalogo_territorial_inec()`. *Checkpoint:* `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` y verificación de importación del catálogo (`24` provincias, `221` códigos `DPA_CANTON`, `3` `ex_znd`).
2.  **Fase B — Sonda ZIP/XML, streaming `openpyxl` y acumulación factual:** Implementar `inspeccionar_zip_ooxml()`, `extraer_y_analizar_hoja()`, `consolidar_pistas_hoja()` y `auditar_archivo()`. *Checkpoint:* importación sin errores y prueba rápida de ejecución sobre un libro sintético.
3.  **Fase C — Renderizadores y CLI:** Implementar `sanitizar_celda_markdown()`, `renderizar_markdown()`, `escribir_reporte_markdown()`, `renderizar_resumen_consola()`, `ejecutar_auditoria()`, `construir_parser_cli()` y `main()`. *Checkpoint:* corrida completa sobre `data/raw/variables_adicionales/`.
4.  **Fase D — Pruebas unitarias borde y regresión:** Crear `tests/test_auditar_exogenas.py`, ejecutar pruebas aisladas, regresión de los `124` tests de Fases 1–5 y corrida E2E final.

### Target Files to Create/Modify

#### 1. `requirements.txt` (Modify)

*   **Type / Scope**: Configuración de dependencias Python (`.venv`).
*   **Proposed Changes**: Añadir al final del archivo la sección `# ── AUDITORÍA EXÓGENAS (FASE 6) ──` con `openpyxl>=3.1,<4.0` (sin agregar `xlrd`, `tabulate` ni `rich`).
*   **Rationale**: Alinear la versión compatible de `openpyxl` en `.venv` entre los autores siguiendo el acotamiento superior usado en `pandas` y `geopandas`, aislando el cambio a una sola línea para facilitar su reversión.

#### 2. `src/eda_espaciotemporal/__init__.py` (Create)

*   **Type / Scope**: Marcador de paquete Python (Fase 6).
*   **Proposed Changes**: Crear archivo `__init__.py` únicamente con el docstring del paquete `src.eda_espaciotemporal`, sin importaciones ni efectos secundarios.
*   **Rationale**: Habilitar `python -m src.eda_espaciotemporal.auditar_exogenas` desde la raíz del repositorio sin importar `openpyxl` ni `geopandas` al cargar el paquete.

#### 3. `src/eda_espaciotemporal/auditar_exogenas.py` (Create)

*   **Type / Scope**: Módulo CLI de diagnóstico (Python 3.13, stdlib + `openpyxl` + reutilización de `src/ingesta/config.py`, `src/utils/texto.py` y `geopandas` para atributos DBF).
*   **Proposed Changes**:
    1.  **Importaciones y constantes:**
        *   Desde `src.ingesta.config`: `PROJECT_ROOT`, `RAW_DIR`, `REPORTS_DIR`, `ARCHIVO_SHAPEFILE_CANTONES`, `ANIO_MAXIMO`, `PROVINCIA_INSULAR`, `MAPEO_CARACTERES_CORRUPTOS_SHP`.
        *   Desde `src.utils.texto`: `normalizar_texto`.
        *   Desde `openpyxl.utils`: `get_column_letter`; desde `openpyxl.utils.exceptions`: `InvalidFileException`.
        *   Rutas locales por defecto: `DEFAULT_INPUT_DIR = RAW_DIR / "variables_adicionales"`, `DEFAULT_OUTPUT_MD = REPORTS_DIR / "eda" / "auditoria_exogenas_raw.md"`.
        *   Umbrales internos: `UMBRAL_MB_COMPRIMIDO = 30.0`, `UMBRAL_MB_XML_ALERTA = 150.0`, `UMBRAL_MB_XML_MAX = 300.0`, `UMBRAL_MB_SHARED_STRINGS_MAX = 100.0`, `MAX_SCAN_ROWS = 100_000`, `MAX_CONSECUTIVE_EMPTY_ROWS = 500`, `MAX_FILAS_HEAD = 15`, `MAX_FILAS_TAIL = 5`, `MAX_FILAS_HEADER_SCAN = 20`, `MAX_COLS_PREVIEW = 12`, `MAX_CHARS_CELDA = 70`, `ANIO_MIN_DETECCION = 2000`, `ANIO_MAX_DETECCION = 2035`, `VENTANA_PLAN = tuple(range(2010, 2024))`, `VENTANA_AMPLIADA = tuple(range(2010, ANIO_MAXIMO + 1))`.
        *   Vocabularios cerrados (`Literal`):
            *   `FileStatus`: `"OK"`, `"UNSUPPORTED_XLS"`, `"UNSUPPORTED_FORMAT"`, `"SKIPPED_TOO_LARGE"`, `"READ_ERROR"`.
            *   `SheetKind`: `"HOJA_CON_DATOS"`, `"HOJA_VACIA"`, `"HOJA_GRAFICO"`.
            *   `AlertFlag`: `"SIZE_GT_30MB"`, `"XML_GT_150MB"`, `"XML_TOO_LARGE"`, `"MERGED_CELLS_IN_HEAD"`, `"FORMULA_NO_CACHE"`, `"HIDDEN_SHEET"`, `"CHARTSHEET"`, `"SCAN_TRUNCATED_ROW_CAP"`, `"SCAN_TRUNCATED_EMPTY_STREAK"`, `"ROMAN_AMBIGUOUS"`, `"MIXED_CADENCE"`, `"HOMONYM_PROV_CANTON"`, `"MULTI_PROVINCE_CANTON"`, `"SUBSET_CANTONAL_3_10"`, `"DPA_LEADING_ZERO_LOST"`, `"YEARS_MISSING_2010_2023"`, `"YEAR_2024_MISSING"`.
    2.  **Contratos de datos (`@dataclass(frozen=True)`, todos los campos con colecciones inmutables `tuple`/`frozenset`):**
        *   `CatalogoTerritorialINEC`: `disponible: bool`, `nota: str`, `provincias: frozenset[str]` (`24`), `provincias_continentales: frozenset[str]` (`23`), `cantones_nombres_unicos: frozenset[str]`, `cantones_galapagos: frozenset[str]` (`3`), `ex_znd: frozenset[str]` (`3`: `9001`, `9003`, `9004`), `dpa_provincias: tuple[tuple[str, str], ...]` (`24`), `dpa_cantones: tuple[tuple[str, str], ...]` (`221`: `218` continentales + `3` insulares), `homonimos_prov_canton: frozenset[str]`, `cantones_multiprovincia: frozenset[str]`.
        *   `EvidenciaCelda`: `fila: int`, `columna: str`, `valor_literal: str`, `categoria: str`.
        *   `FilaPreview`: `fila_excel: int`, `celdas: tuple[object, ...]`, `cols_omitidas: int`.
        *   `MetadatosXmlHoja`: `num_merge_cells: int`, `merges_en_head: tuple[str, ...]` (máx. `10` rangos con fila inicial `<= 15`), `formulas_sin_cache: int`.
        *   `AcumuladorPistasHoja` (mutable interno al streaming): guarda `set[int]` de años, `dict[int, set[str]]` de periodos por año, `set[str]` de señales de mes/trimestre/romano ambiguo, `set[str]` de provincias, cantones, códigos DPA y ex-ZND encontrados, menciones `"NACIONAL"`, y listas acotadas de `EvidenciaCelda` (máx. `5` para años/periodicidad, máx. `8` para geografía).
        *   `SheetAudit`: `sheet_id: str`, `nombre: str`, `sheet_state: str`, `tipo_hoja: SheetKind`, `dim_declarada: str`, `filas_no_vacias: int`, `ultima_fila_no_vacia: int`, `max_col_real: int`, `filas_escaneadas: int`, `meta_xml: MetadatosXmlHoja | None`, `head_rows: tuple[FilaPreview, ...]`, `tail_rows: tuple[FilaPreview, ...]`, `anios_detectados: tuple[int, ...]`, `faltantes_2010_2023: tuple[int, ...]`, `tiene_2024: bool`, `evidencia_anios: tuple[EvidenciaCelda, ...]`, `senales_periodicidad: tuple[str, ...]`, `cadencia_por_anio: tuple[tuple[int, int], ...]`, `evidencia_periodicidad: tuple[EvidenciaCelda, ...]`, `coincidencias_prov: int`, `coincidencias_canton_nombre: int`, `coincidencias_dpa_canton: int`, `coincidencias_ex_znd: int`, `mencion_nacional: bool`, `evidencia_geo: tuple[EvidenciaCelda, ...]`, `banderas: tuple[AlertFlag, ...]`, `error_hoja: str | None`.
        *   `FileAudit`: `file_id: str`, `nombre: str`, `ruta_relativa_posix: str`, `extension: str`, `tamano_mb: float`, `tamano_xml_mb: float | None`, `tamano_shared_strings_mb: float | None`, `estado: FileStatus`, `banderas: tuple[AlertFlag, ...]`, `nota_diagnostica: str`, `tiempo_seg: float`, `hojas: tuple[SheetAudit, ...]`.
        *   `AuditReport`: `fecha_utc: str`, `python_version: str`, `openpyxl_version: str`, `input_dir_posix: str`, `output_md_posix: str`, `catalogo_disponible: bool`, `catalogo_nota: str`, `total_descubiertos: int`, `temporales_office: int`, `otros_no_excel: int`, `archivos: tuple[FileAudit, ...]`.
    3.  **Funciones y firmas completas:**
        *   `cargar_catalogo_territorial_inec(ruta_shp: Path = ARCHIVO_SHAPEFILE_CANTONES) -> CatalogoTerritorialINEC`: lee atributos con `gpd.read_file(ruta_shp, ignore_geometry=True)`, aplica `MAPEO_CARACTERES_CORRUPTOS_SHP` antes de `normalizar_texto()`, separa `DPA_PROVIN == "90"` hacia `ex_znd`, separa `PROVINCIA_INSULAR` (`"GALAPAGOS"` / `DPA_PROVIN == "20"`) hacia `cantones_galapagos`, construye `dpa_provincias` (`24`) y `dpa_cantones` (`221`, `zfill(4)`), calcula `homonimos_prov_canton` y `cantones_multiprovincia`, y degrada a `disponible = False` ante archivo faltante o error de lectura.
        *   `_celda_no_vacia(valor: object) -> bool` y `_ruta_relativa_segura(ruta: Path, base_alterna: Path) -> str` (relativa a `PROJECT_ROOT` si pertenece al repositorio; si no, relativa a `base_alterna` o `ruta.name`).
        *   `inspeccionar_zip_ooxml(ruta_xlsx: Path) -> tuple[float, float, bool, dict[str, MetadatosXmlHoja]]`: devuelve `(tamano_xml_mb, tamano_shared_strings_mb, excede_tope_duro, meta_por_hoja)`; usa `ZipFile.infolist()` antes de descomprimir, dispara `excede_tope_duro = True` si `tamano_xml_mb > UMBRAL_MB_XML_MAX` o `tamano_shared_strings_mb > UMBRAL_MB_SHARED_STRINGS_MAX`, normaliza rutas `.rels` internas omitiendo externos/`..`/`chartsheets/`, y recorre cada XML con `ET.iterparse(..., events=("start", "end"))` limpiando `<c>`/`<row>` y `root.clear()` después de evaluar `<f>` sin `<v>` no vacío (`t != "str"`).
        *   `extraer_y_analizar_hoja(ws: object, sheet_id: str, nombre: str, meta_xml: MetadatosXmlHoja | None, catalogo: CatalogoTerritorialINEC, max_scan_rows: int = MAX_SCAN_ROWS, max_consecutive_empty: int = MAX_CONSECUTIVE_EMPTY_ROWS) -> SheetAudit`: separa `Chartsheet`, lee `dim_declarada` con `try/except ValueError` antes de `ws.reset_dimensions()`, alimenta `AcumuladorPistasHoja` sobre todas las filas escaneadas (todas las columnas en las primeras `20` filas no vacías; columnas `A..F` y fechas en el resto) mientras guarda `head_rows` (`15`) y `tail_rows` (`deque(maxlen=5)`) recortados a `A..L`, y delega el cierre a `consolidar_pistas_hoja()`.
        *   `consolidar_pistas_hoja(sheet_id: str, nombre: str, sheet_state: str, dim_declarada: str, filas_no_vacias: int, ultima_fila_no_vacia: int, max_col_real: int, filas_escaneadas: int, meta_xml: MetadatosXmlHoja | None, head_rows: tuple[FilaPreview, ...], tail_rows: tuple[FilaPreview, ...], acumulador: AcumuladorPistasHoja, truncado_filas: bool, truncado_vacias: bool, catalogo: CatalogoTerritorialINEC) -> SheetAudit`: función pura que construye `SheetAudit` con conteos factuales, cadencia anual, muestras con coordenadas `(fila, col, valor_literal)` y banderas (`FORMULA_NO_CACHE`, `MERGED_CELLS_IN_HEAD`, `SUBSET_CANTONAL_3_10`, `HOMONYM_PROV_CANTON`, `MULTI_PROVINCE_CANTON`, `DPA_LEADING_ZERO_LOST`, `MIXED_CADENCE`, `ROMAN_AMBIGUOUS`, `YEARS_MISSING_2010_2023`, `YEAR_2024_MISSING`). Excluye filas que inicien por `FUENTE:`, `NOTA:`, `ELABORACION:` u `OBSERVACION:` (tras `normalizar_texto()`) y restringe coincidencias DPA numéricas a columnas `A..F` o encabezados con `DPA`/`COD`/`CANTON`/`PROV`.
        *   `auditar_archivo(ruta: Path, file_id: str, input_dir: Path, catalogo: CatalogoTerritorialINEC, max_scan_rows: int = MAX_SCAN_ROWS, max_consecutive_empty: int = MAX_CONSECUTIVE_EMPTY_ROWS) -> FileAudit`: clasifica por `.suffix.lower()` (`.xlsx`, `.xls` → `UNSUPPORTED_XLS`, `.xlsb`/`.ods`/`.xlsm` → `UNSUPPORTED_FORMAT`), evalúa `inspeccionar_zip_ooxml`, abre `openpyxl` bajo `try ... finally: wb.close()`, aísla errores por archivo/pestaña (promoviendo `FileAudit.estado` a `READ_ERROR` si alguna hoja falla) y asigna `SIZE_GT_30MB` / `XML_GT_150MB` / `XML_TOO_LARGE` en `FileAudit.banderas`.
        *   `ejecutar_auditoria(input_dir: Path, output_md: Path, patron_glob: str | None = None, max_scan_rows: int = MAX_SCAN_ROWS, max_consecutive_empty: int = MAX_CONSECUTIVE_EMPTY_ROWS) -> AuditReport`: ordena archivos regulares (`p.is_file()`) en orden lexicográfico ascendente por ruta relativa POSIX, aplica `fnmatch` si `patron_glob` se indica, omite y cuenta `~$*`, contabiliza `otros_no_excel` y retorna `AuditReport` sin imprimir en `stdout`.
        *   `sanitizar_celda_markdown(valor: object, max_chars: int = MAX_CHARS_CELDA) -> str`, `renderizar_markdown(reporte: AuditReport) -> str` (incluye deduplicación de `head_rows`/`tail_rows` cuando `filas_no_vacias <= 20`, anclas `<a id="f01-s01"></a>` y `html.escape`), `escribir_reporte_markdown(reporte: AuditReport, ruta_salida: Path) -> Path` (`mkdir(parents=True, exist_ok=True)`, `encoding="utf-8"`, `newline="\n"`), `renderizar_resumen_consola(reporte: AuditReport) -> str` (ASCII seguro `<= 110` cols).
        *   `construir_parser_cli() -> argparse.ArgumentParser` y `main(argv: list[str] | None = None) -> int` (códigos `0`, `1`, `2`) + `if __name__ == "__main__": raise SystemExit(main())`.
*   **Rationale**: Agrupa extracción/acumulación, consolidación factual y renderizado en un solo módulo fácil de mantener dentro de `src/eda_espaciotemporal/`.

#### 4. `tests/test_auditar_exogenas.py` (Create)

*   **Type / Scope**: Pruebas unitarias aisladas para casos borde (`pytest`, libros sintéticos en `tmp_path` y catálogo sintético en memoria para independencia del shapefile).
*   **Proposed Changes**: Implementar casos sintéticos sin leer ni modificar `data/`:
    1.  Libro `.xlsx` con encabezados desplazados, valores `0`, `False`, `"\xa0"`, `> 12` columnas (`+N cols omitidas`), deduplicación en `renderizar_markdown` para `<= 20` filas y separación head 15 + tail 5 para `> 20` filas.
    2.  Libro `.xlsx` con `<dimension ref="A1:A1"/>` y hoja sin `<dimension>` (verifica `try/except ValueError` en `calculate_dimension()` y recuperación tras `ws.reset_dimensions()`).
    3.  Libro `.xlsx` con `<mergeCells>` en primeras 15 filas y `<f>` sin `<v>` / `<v/>` (verifica `MERGED_CELLS_IN_HEAD`, `FORMULA_NO_CACHE` y que `ET.iterparse` no borre `<v>` antes de inspeccionar `<c>`).
    4.  Libro `.xlsx` con pestaña `Chartsheet` y pestaña `hidden` (`HOJA_GRAFICO`, `HIDDEN_SHEET`).
    5.  Carpeta mixta con `.xls` (`UNSUPPORTED_XLS`), `.ods`/`.xlsm` (`UNSUPPORTED_FORMAT`), `.csv` (`otros_no_excel`), bloqueo `~$borrador.xlsx` (`temporales_office`), `.xlsx` corrupto (`READ_ERROR`, código `2`), `--glob`, carpeta vacía (código `0`), `--input-dir` inexistente (código `1`), tope `SKIPPED_TOO_LARGE` y `SIZE_GT_30MB` (mediante monkeypatch de `UMBRAL_MB_COMPRIMIDO` y `UMBRAL_MB_XML_MAX`, nunca `Path.stat`).
    6.  Acumulación sobre hojas de `> 25` filas y `> 15` columnas (verifica que no se pierdan años en columnas `M+` ni cantones más allá de la fila 15), topes `max_scan_rows` (`SCAN_TRUNCATED_ROW_CAP`) y `max_consecutive_empty` (`SCAN_TRUNCATED_EMPTY_STREAK`).
    7.  Catálogo sintético y señales: `HOMONYM_PROV_CANTON` (`LOJA`), `MULTI_PROVINCE_CANTON` (`BOLIVAR`), `SUBSET_CANTONAL_3_10` (5 ciudades ENEMDU), exclusión de pie `"Fuente: INEC, Quito"`, `DPA_LEADING_ZERO_LOST` en columna `A` (y no en cuerpo numérico), `ROMAN_AMBIGUOUS`, `MIXED_CADENCE`, `html.escape()` contra `</details>` + escape de `|`/`\n`, y degradación con `catalogo_disponible == False`.
*   **Rationale**: Proporcionar verificación automatizada de los 7 bloques de casos borde definidos sin depender de que todos aparezcan en los 3 `.xlsx` actuales.

#### 5. `reports/eda/auditoria_exogenas_raw.md` (Generated Output)

*   **Type / Scope**: Reporte Markdown generado al ejecutar el CLI.
*   **Proposed Changes**: Se crea junto con el directorio `reports/eda/` al ejecutar `python -m src.eda_espaciotemporal.auditar_exogenas` sobre los 3 archivos `.xlsx` de `data/raw/variables_adicionales/`.
*   **Rationale**: Reporte de referencia para diseñar los parsers de las Fases 6 y 7.

### Verification Plan

*   **Instalación en `.venv`**:
    *   `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` (instala `openpyxl>=3.1,<4.0`) y `.\.venv\Scripts\python.exe -m pip show xlrd` (confirma que `xlrd` no está instalado).
*   **Unit Tests (casos borde del auditor)**:
    *   `.\.venv\Scripts\python.exe -m pytest tests/test_auditar_exogenas.py -v` (todos los casos aprobados, código de salida `0`).
*   **Regresión Fases 1 a 5 (sin modificaciones)**:
    *   `.\.venv\Scripts\python.exe -m pytest tests/test_ingesta.py tests/test_normalizar_texto.py tests/test_filtros.py tests/test_reparar_coordenadas.py tests/test_exportacion.py tests/test_galapagos.py -v` (`124/124` aprobados) y `.\.venv\Scripts\python.exe -m pytest tests/ -v`.
*   **Ejecución E2E sobre los 3 archivos `.xlsx` de `data/raw/variables_adicionales/`**:
    *   `.\.venv\Scripts\python.exe -m src.eda_espaciotemporal.auditar_exogenas` desde la raíz del repositorio.
    *   Verificar: código de salida `0`, creación y formato Markdown válido de `reports/eda/auditoria_exogenas_raw.md` (incluyendo bloques `<details>` y coordenadas `A..L`), salida legible en PowerShell y `git status` confirmando cero modificaciones en archivos de Fases 1 a 5 (único archivo existente editado: `requirements.txt`).

--------------------------------------------------------------------------------

<!-- Provenance: Indicates initial structural drafting via EGM. -->

*Drafted with EGM*
