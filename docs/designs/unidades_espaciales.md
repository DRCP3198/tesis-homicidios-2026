# Diseño Técnico: Unidades Espaciales, Población Cantonal y Tasas de Homicidios (Fase 6A)

*   **Author**: Alulestad
*   **Status**: Approved
*   **Date**: 2026-12-17

--------------------------------------------------------------------------------

## Overview

Este diseño define el primer módulo analítico de la Fase 6A (preparación de unidades espaciales y exógenas) de la tesis sobre homicidios intencionales en Ecuador: `src/eda_espaciotemporal/unidades_espaciales.py`. El módulo construye la base tabular y cartográfica unificada a nivel cantonal que alimentará los mapas coropléticos, las pruebas de autocorrelación espacial (I de Moran y LISA), el análisis de series temporales y el modelado de la Fase 7.

El módulo lee sin modificar tres insumos congelados —el tabulado de población cantonal del Instituto Nacional de Estadística y Censos (INEC) 2010–2035 (`data/raw/variables_adicionales/Tabulado_cantonal_2010-2035_rev2024.xlsx`), el registro consolidado de homicidios continentales (`data/processed/homi_final.parquet`) y el shapefile oficial cantonal (`data/raw/cartografia/nxcantones.shp`, División Político-Administrativa [DPA] 2012)— sin alterar ningún archivo de las Fases 1–5 ni `src/eda_espaciotemporal/auditar_exogenas.py`. Publica cuatro artefactos de esquema fijo alineados por `dpa_canton` en `data/processed/fase6a/` (población cantonal 2010–2035, tasas anuales 2010–2024, tasas mensuales 2010–2024 y una capa GeoPackage liviana de 218 polígonos continentales) más un reporte de verificación determinista byte a byte en `reports/eda/verificacion_poblacion_tasas.md`.

## The Problem

Las Fases 1–5 produjeron un registro limpio a nivel de evento (`data/processed/homi_final.parquet`, 38.565 homicidios continentales en 2010–2024) y su contraparte puntual georreferenciada (`data/processed/homi_final.gpkg`, en `EPSG:4326`). Sin embargo, los análisis espaciales y temporales de las Fases 6 y 7 requieren tasas por cada 100.000 habitantes sobre paneles balanceados y polígonos continuos. Cinco obstáculos concretos entre las fuentes disponibles impiden calcular esas tasas sin errores de cruce ni omisiones:

1.  **Ausencia de códigos DPA y homónimos territoriales**: ni el Excel de población del INEC ni `homi_final.parquet` contienen códigos `DPA_CANTON` de 4 dígitos; ambos identifican el territorio únicamente por texto (`provincia` y `canton`). En el Excel, además, la fila 15 almacena el total provincial y las filas 16+ los cantones, repitiendo el mismo nombre en ambos niveles en varias provincias (`Loja`, `Cañar`, `Esmeraldas`, `Pastaza`, `Santa Elena` y `Sucumbíos`) y compartiendo nombres cantonales entre provincias distintas (`Bolívar` en Carchi y Manabí; `Olmedo` en Loja y Manabí).
2.  **Divergencia jurisdiccional y nominal entre DPA 2012 y 2024**: el shapefile `nxcantones.shp` corresponde a `DPA_ANIO = 2012`, donde **La Concordia** figura con código `0808` bajo Esmeraldas (`08`), mientras que tanto el Excel 2024 como `homi_final.parquet` (193 casos) la ubican en la provincia de Santo Domingo de los Tsáchilas (código DPA vigente `2302`, ausente en ambas fuentes). Además, existen exactamente 6 discrepancias nominales entre las etiquetas del Excel y el shapefile (`Quito`, `Orellana` y 4 cantones de Guayas).
3.  **Huecos topológicos por las 3 ex-Zonas No Delimitadas (`ex-ZND`)**: en `nxcantones.shp` y en `src/validacion_geo/cartografia.py`, los polígonos de Las Golondrinas (`9001`), Manga del Cura (`9003`) y El Piedrero (`9004`) no están disueltos en sus cantones legales (`Cotacachi`, `El Carmen` y `La Troncal`). Excluir código provincial `90` en un cruce tabular deja 3 huecos dentro del Ecuador continental que distorsionan matrices de contigüidad Queen/Rook para I de Moran y LISA; unir por nombre sin disolver duplica esos 3 cantones.
4.  **Ceros estructurales omitidos en la tabla de eventos**: `homi_final.parquet` solo registra combinaciones con al menos un homicidio (`213` pares `(provincia, canton)` de `218` cantones continentales —equivalentes a los `211` nombres únicos de cantón reportados en `reports/auditoria_pipeline.md` al distinguir los homónimos `BOLIVAR` y `OLMEDO`—; 5 cantones continentales registran `0` homicidios en todo 2010–2024, y miles de celdas cantón-mes tienen `0` casos). Sin paneles balanceados con ceros explícitos, los mapas y modelos espaciales pierden unidades o las tratan como `NaN`.
5.  **Riesgo de mezcla de alcances y unidades**: el tabulado INEC contiene estimaciones/proyecciones anuales al 30 de junio de cada año para 221 cantones (incluidos los 3 de Galápagos) en 26 años (`2010–2022` estimación y `2023–2035` proyección). En contraste, la serie continental de homicidios cubre 218 cantones en `2010–2024` (dividida entre la ventana original del plan de tesis `2010–2023` y la extensión `2024`). Sin un contrato único de columnas, unidades y validaciones, cada análisis posterior queda expuesto a mezclar Galápagos en denominadores continentales o malinterpretar tasas mensuales no anualizadas por un factor de 12.

La solución encapsula la homologación territorial, la disolución cartográfica de las 3 ex-ZND, la construcción de paneles balanceados y la verificación aritmética en un solo módulo reproducible de Fase 6A que publica artefactos independientes.

## Goals

*   **Aislamiento y no regresión**: ejecutar la Fase 6A sin tocar Fases 1–5 (124 pruebas existentes) ni `auditar_exogenas.py` (8 pruebas existentes), y cubrir el nuevo módulo con pruebas propias en `tests/test_unidades_espaciales.py`.
*   **Homologación territorial exacta**: mapear el 100% de los 221 cantones del Excel 2024 y el 100% de los homicidios de `homi_final.parquet` a códigos `dpa_canton` vigentes (`2302` / `dpa_provin = "23"` para La Concordia, conservando `dpa_canton_shp = "0808"` como trazabilidad) mediante reglas declarativas biyectivas.
*   **Cuatro artefactos deterministas alineados por `dpa_canton` en `data/processed/fase6a/`**:
    *   `poblacion_cantonal_2010_2035.parquet`: `221 × 26 = 5.746` filas (con `es_galapagos` y `tipo_serie_poblacion` `"estimacion"`/`"proyeccion"`).
    *   `tasas_homicidios_cantonal_anual.parquet`: `218 × 15 = 3.270` filas continentales balanceadas (`2010–2024`, ceros explícitos, `tasa_anual_100k`, `tipo_serie_poblacion`, `ventana_tesis`).
    *   `tasas_homicidios_cantonal_mensual.parquet`: `218 × 180 = 39.240` filas continentales balanceadas (`2010-01` a `2024-12`, ceros explícitos, `anio`, `mes`, `periodo`, denominador anual `poblacion`, `tasa_mensual_no_anualizada_100k`, `tipo_serie_poblacion`, `ventana_tesis`).
    *   `unidades_cantonales_continental.gpkg`: exactamente `218` polígonos continentales válidos en `EPSG:32717` con esquema liviano (`dpa_canton`, `dpa_canton_shp`, `geometry`), ex-ZND disueltas y La Concordia en `2302`, permitiendo cruces `1:N` directos por `dpa_canton` con los paneles de tasas sin colisiones `_x`/`_y`.
*   **Validación completa previa a la escritura**: hacer cumplir todos los invariantes aritméticos, temporales, territoriales y geométricos definidos en el Plan Técnico (§5) en memoria antes de escribir en disco.
*   **Trazabilidad e idempotencia**: generar `reports/eda/verificacion_poblacion_tasas.md` determinista byte a byte (sin marcas de tiempo UTC ni rutas locales absolutas), sobrescribir salidas limpiamente en corridas repetidas y exponer flags CLI de entrada y salida.

## Non-Goals

*   Modificar cualquier archivo, dato, constante o prueba de las Fases 1–5 (incluidos `src/ingesta/config.py`, `src/validacion_geo/cartografia.py`, `data/processed/homi_final.parquet`, `data/raw/cartografia/nxcantones.shp` y las 124 pruebas existentes) o de `src/eda_espaciotemporal/auditar_exogenas.py` y `tests/test_auditar_exogenas.py`.
*   Aplicar suavizado Bayesiano Empírico, interpolación mensual de población, ajuste por número de días del mes (28–31 días) o anualización (`×12`) de tasas mensuales; todos los ajustes estadísticos pertenecen a módulos analíticos posteriores que leerán `homicidios` y `poblacion`.
*   Integrar series exógenas adicionales —Índice de Precios al Consumidor del Banco Central del Ecuador (`BCE IPC`, serie nacional mensual), Registro Estadístico de Empleo en la Seguridad Social del INEC (`INEC REESS`, series nacional/provincial mensuales), Ministerio de Gobierno (`MDG`) o Servicio Nacional de Atención Integral (`SNAI`)—, producir mapas coropléticos o calcular I de Moran / LISA dentro de este módulo.
*   Usar emparejamiento difuso (*fuzzy matching*) o heurísticas probabilísticas para homologar nombres de provincias o cantones.

## Open Questions

*   Ninguna (el CRS de `unidades_cantonales_continental.gpkg` quedó fijado en `EPSG:32717`, el esquema del `.gpkg` en `("dpa_canton", "dpa_canton_shp", "geometry")` y la estrategia de fixtures sintéticos en un esqueleto ligero de cardinalidad completa `24/221/218`).

## Critical User Journeys (CUJs)

### CUJ 1: Generación reproducible y verificación de la base cantonal de Fase 6A

*   **Given**: El repositorio contiene los insumos congelados (`Tabulado_cantonal_2010-2035_rev2024.xlsx`, `homi_final.parquet` con 38.565 registros y `nxcantones.shp`) y el entorno virtual `.venv` activo.
*   **When**: El investigador ejecuta `python -m src.eda_espaciotemporal.unidades_espaciales` (una o varias veces consecutivas, con o sin flags opcionales `--excel-path`, `--homi-path`, `--shp-path`, `--output-dir`, `--report-path`).
*   **Then**: El script valida todos los invariantes en memoria, escribe los 3 archivos Parquet y `unidades_cantonales_continental.gpkg` en `data/processed/fase6a/` más `reports/eda/verificacion_poblacion_tasas.md`, devuelve código de salida `0`, y produce exactamente los mismos bytes en `reports/eda/verificacion_poblacion_tasas.md` junto con contenido tabular y geométrico idéntico en los cuatro archivos de datos en ejecuciones repetidas.

### CUJ 2: Consumo directo en análisis espaciales y temporales de Fases 6 y 7

*   **Given**: Los cuatro artefactos de `data/processed/fase6a/` están generados y verificados.
*   **When**: Un cuaderno o módulo posterior de Fase 6/7 une `unidades_cantonales_continental.gpkg` (`218` polígonos) con `tasas_homicidios_cantonal_anual.parquet` (`3.270` filas) mediante `gdf.merge(df_anual, on="dpa_canton", validate="one_to_many")`, o consulta `tasas_homicidios_cantonal_mensual.parquet` y `poblacion_cantonal_2010_2035.parquet` filtrando por `ventana_tesis`, `tipo_serie_poblacion` o `es_galapagos`.
*   **Then**: El cruce espacial cubre exactamente los 218 cantones continentales (`15` filas/cantón en anual y `180` en mensual) sin huecos por ex-ZND, sin pérdida de La Concordia y sin colisiones de columnas `_x`/`_y` (salvo `dpa_canton_shp` solo si se selecciona de ambas tablas; se recomienda proyectar `gdf[["dpa_canton", "geometry"]]` si no se requiere `dpa_canton_shp` duplicado), todos los cantones-periodo sin eventos tienen `homicidios = 0` y tasa `0.0` (sin `NaN`), y tanto las tasas crudas como `homicidios`/`poblacion` quedan listos para mapas, pesos Queen/Rook, suavizado Bayesiano Empírico o modelos Poisson/Binomial Negativa.

### CUJ 3: Detección temprana y protección ante fallos de insumos

*   **Given**: Un archivo de entrada (en una prueba unitaria o ante una futura actualización del Excel/Parquet/shapefile) contiene un descuadre entre la fila 15 provincial y la suma cantonal, un cantón no reconocido, una población nula o `<= 0`, o inconsistencia temporal en `homi_final.parquet`.
*   **When**: Se invoca `unidades_espaciales.py`.
*   **Then**: El proceso recopila todas las infracciones de la etapa fallida en un único error legible (`ValueError` en la API Python / código de salida `1` con diagnóstico ASCII en `stderr` en el CLI) y aborta **antes** de modificar cualquier archivo existente en `data/processed/fase6a/` o `reports/eda/`.

## Technical Plan (Architecture)

### 1. Flujo de datos en 4 etapas

El módulo `src/eda_espaciotemporal/unidades_espaciales.py` separa la lectura/escritura de archivos y CLI de las transformaciones y validaciones en memoria, organizándose en cuatro etapas secuenciales:

```text
  [INSUMOS CONGELADOS - SOLO LECTURA]
  ├── data/raw/cartografia/nxcantones.shp (224 filas, 17.25 MB, EPSG:32717)
  ├── data/raw/variables_adicionales/Tabulado_cantonal_2010-2035_rev2024.xlsx (25 hojas, 0.43 MB)
  └── data/processed/homi_final.parquet (38.565 filas continentales, 2010–2024)
            │
            ▼
  (Etapa 1) Carga, normalización y homologación territorial
  ├── Catálogo DPA desde .dbf (reparando Ð->N en DPA_DESPRO y DPA_DESCAN; La Concordia 0808->2302/23)
  ├── Parseo streaming de 24 hojas Excel (B11/B15, anclas C13/P13, fila 14, cierre fila 15 == suma 16+)
  │     └── Produce df_poblacion (5.746 filas) + dimensión maestra dimension_221 (con *_etiqueta)
  └── Carga y auditoría temporal/territorial de homi_final.parquet contra dimension_221
            │
            ▼
  (Etapa 2) Construcción de paneles balanceados y capa espacial continental
  ├── Panel anual continental 2010–2024 (218 × 15 = 3.270 filas, ceros explícitos)
  ├── Panel mensual continental 2010–2024 (218 × 180 = 39.240 filas, ceros explícitos)
  └── Capa continental (218 polígonos en EPSG:32717): make_valid() -> ex-ZND -> excluir Galápagos ->
      La Concordia 0808->2302 -> dissolve(by="dpa_canton") -> esquema (dpa_canton, dpa_canton_shp, geometry)
            │
            ▼
  (Etapa 3) Compuerta de validación cruzada en memoria (falla con ValueError antes de escribir)
            │
            ▼
  (Etapa 4) Renderizado Markdown determinista + Escritura por etapas con reemplazo por archivo
  ├── data/processed/fase6a/unidades_cantonales_continental.gpkg
  ├── data/processed/fase6a/poblacion_cantonal_2010_2035.parquet
  ├── data/processed/fase6a/tasas_homicidios_cantonal_anual.parquet
  ├── data/processed/fase6a/tasas_homicidios_cantonal_mensual.parquet
  └── reports/eda/verificacion_poblacion_tasas.md
```

### 2. Frontera de reutilización y congelamiento

*   **Importaciones permitidas (solo lectura)**:
    *   Desde `src/ingesta/config.py`: `PROJECT_ROOT`, `RAW_DIR`, `PROCESSED_DIR`, `REPORTS_DIR`, `ARCHIVO_SHAPEFILE_CANTONES`, `SALIDA_PARQUET_FINAL`, `ANIO_MAXIMO`, `PROVINCIA_INSULAR`, `MAPEO_CARACTERES_CORRUPTOS_SHP`, `MAPEO_ZONAS_NO_DELIMITADAS_SHP`.
    *   Desde `src/utils/texto.py`: `normalizar_texto` (convierte a mayúsculas ASCII eliminando tildes y `Ñ->N` vía `unidecode`, preservando signos como `.` y `()`; el módulo limpia espacios no separables y espacios múltiples antes de invocarla).
*   **Dependencias excluidas deliberadamente**:
    *   Ningún archivo de Fases 1–5 ni `src/eda_espaciotemporal/auditar_exogenas.py` se modifica.
    *   No se importa `cargar_mapa_cantonal()` de `src/validacion_geo/cartografia.py` (reescribe ex-ZND sin disolver, dejando filas cantonales duplicadas, y solo repara `DPA_DESCAN`) ni `cargar_catalogo_territorial_inec()` de `auditar_exogenas.py` (continúa sin abortar con `disponible=False` ante errores y no modela el puente `2302`/`0808`).
*   **Rutas por defecto locales al módulo** (ancladas a `RAW_DIR`, `PROCESSED_DIR` y `REPORTS_DIR`, nunca relativas a `CWD`):
    *   Excel: `RAW_DIR / "variables_adicionales" / "Tabulado_cantonal_2010-2035_rev2024.xlsx"`
    *   Homicidios: `SALIDA_PARQUET_FINAL` (`data/processed/homi_final.parquet`)
    *   Shapefile: `ARCHIVO_SHAPEFILE_CANTONES` (`data/raw/cartografia/nxcantones.shp`)
    *   Directorio de salida: `PROCESSED_DIR / "fase6a"`
    *   Reporte Markdown: `REPORTS_DIR / "eda" / "verificacion_poblacion_tasas.md"`

### 3. Reglas declarativas de homologación territorial

Todas las llaves textuales se normalizan limpiando espacios internos/bordes, reparando caracteres corruptos del shapefile (`Ð->N`, `ð->n`) cuando corresponda y aplicando `normalizar_texto()`. Las etiquetas de presentación (`provincia_etiqueta`, `canton_etiqueta`) conservan tildes y solo normalizan espacios.

1.  **Puente jurisdiccional de La Concordia**:
    *   En `nxcantones.shp` (`DPA_ANIO = 2012`): `("ESMERALDAS", "LA CONCORDIA")` con `DPA_PROVIN = "08"`, `DPA_CANTON = "0808"`.
    *   En el catálogo canónico de Fase 6A: `dpa_provin = "23"`, `dpa_canton = "2302"`, `dpa_canton_shp = "0808"`, `provincia = "SANTO DOMINGO DE LOS TSACHILAS"`, `canton = "LA CONCORDIA"`. En los otros 220 cantones, `dpa_canton_shp == dpa_canton`.
    *   En `homi_final.parquet`, los 193 casos de La Concordia ya pertenecen a `SANTO DOMINGO DE LOS TSACHILAS` y se emparejan estrictamente 1:1 contra la dimensión maestra (sin alias silenciosos; cualquier desvío inesperado en insumos futuros aborta con `ValueError`).
2.  **Diccionario cerrado de las 6 discrepancias nominales Excel -> catálogo canónico** (clave `(provincia_norm, canton_excel_norm)`):
    *   `("GUAYAS", "ALFREDO BAQUERIZO MORENO (JUJAN)") -> "ALFREDO BAQUERIZO MORENO"`
    *   `("GUAYAS", "CORONEL MARCELINO MARIDUENA") -> "CRNEL. MARCELINO MARIDUENA"`
    *   `("GUAYAS", "EL EMPALME") -> "EMPALME"`
    *   `("GUAYAS", "GENERAL ANTONIO ELIZALDE") -> "GNRAL. ANTONIO ELIZALDE"`
    *   `("ORELLANA", "FRANCISCO DE ORELLANA") -> "ORELLANA"`
    *   `("PICHINCHA", "DISTRITO METROPOLITANO DE QUITO") -> "QUITO"`
    *   **Cobertura biyectiva**: cada una de las 6 entradas debe activarse exactamente una vez al procesar el libro nacional (si una regla queda sin uso o aparece un cantón no reconocido, el validador aborta).
3.  **Reglas de lectura del Excel INEC (`Tabulado_cantonal_2010-2035_rev2024.xlsx`)**:
    *   Se omite la hoja `Indice` (por nombre normalizado) y se exigen exactamente 24 hojas provinciales con provincias únicas.
    *   `provincia_etiqueta` se lee desde la celda de título `B11` (verificando normalizado `B11 == B15`), nunca desde los nombres abreviados de pestaña (`Morona`, `Zamora`, `Santo Domingo`) ni desde `Indice` (cuya celda `J18` contiene una errata tipográfica).
    *   La fila 13 contiene encabezados combinados (`C13:O13 = "Estimación"`, `P13:AB13 = "Proyección"`); en modo solo lectura de `openpyxl`, solo las celdas ancla `C13` y `P13` conservan texto y las intermedias devuelven `None`. Se valida `C13` normalizado `== "ESTIMACION"`, `P13` normalizado `== "PROYECCION"`, celdas intermedias vacías y propagación hacia la derecha (forward-fill) sobre los años `2010..2022` y `2023..2035`.
    *   La fila 15 actúa únicamente como total de control provincial; los cantones se leen desde la fila 16 hasta la primera fila vacía en columna `B` (el libro declara rangos acolchados `B6:AB42`), exigiendo que dicha fila y todas las posteriores carezcan de celdas no vacías en `B..AB` y que no existan valores en columnas posteriores a `AB`.
    *   Todo emparejamiento territorial usa el par compuesto `(provincia_norm, canton_norm)`, desambiguando `BOLIVAR` (`0402` Carchi vs. `1302` Manabí) y `OLMEDO` (`1116` Loja vs. `1318` Manabí).
4.  **Ex-ZND (`9001`, `9003`, `9004`), Galápagos (`20`) y armonización espacial (`EPSG:32717`)**:
    *   En la tabla de atributos del catálogo de 221 cantones se excluyen las 3 filas con `DPA_PROVIN == "90"`. `es_galapagos` se calcula como `dpa_provin == "20"` (validando coincidencia con `provincia == PROVINCIA_INSULAR` y conteo exacto de 3 cantones).
    *   Para `unidades_cantonales_continental.gpkg`, el flujo geométrico único sobre `nxcantones.shp` es:
        1.  Verificar CRS proyectado UTM 17S (`crs.to_epsg() == 32717`) y reparar validez geométrica con `make_valid()` asegurando extracción poligonal válida (por la geometría inválida presente en `nxcantones.shp`).
        2.  Reasignar las 3 ex-ZND (`9001` Las Golondrinas -> `COTACACHI`, `9003` Manga del Cura -> `EL CARMEN`, `9004` El Piedrero -> `LA TRONCAL`) usando la 3-tupla `(provincia_oficial, canton_oficial, sustento_normativo)` de `MAPEO_ZONAS_NO_DELIMITADAS_SHP` (abortando ante cualquier código `90` no mapeado).
        3.  Excluir `DPA_PROVIN == "20"` (Galápagos) y recodificar La Concordia (`0808 -> 2302`).
        4.  Ejecutar `dissolve(by="dpa_canton")` proyectando **únicamente** `["dpa_canton", "geometry"]` (evitando sobreescritura de atributos por agregación `first` o fuga de columnas `DPA_*`), verificar/reparar validez poligonal post-disolución, adjuntar `dpa_canton_shp` desde la dimensión continental y ordenar por `["dpa_canton"]` conservando `EPSG:32717`.

### 4. Esquemas cerrados de salida

Los tres archivos Parquet comparten un **bloque territorial común** de 7 columnas iniciales (`dtype = string`), derivadas de la dimensión maestra de 221 cantones:

| # | Columna | Dtype | Regla / Dominio |
| :--- | :--- | :--- | :--- |
| 1 | `dpa_provin` | `string` | Código INEC provincial de 2 dígitos (`^\d{2}$`; `"23"` en La Concordia) |
| 2 | `dpa_canton` | `string` | Código INEC cantonal vigente de 4 dígitos (`^\d{4}$`; `"2302"` en La Concordia) |
| 3 | `dpa_canton_shp` | `string` | Código `DPA_CANTON` en `nxcantones.shp` (`"0808"` en La Concordia; igual a `dpa_canton` en los demás) |
| 4 | `provincia` | `string` | Nombre normalizado en MAYÚSCULAS sin tildes (`homi_final.parquet` / `nxcantones.shp`; `"SANTO DOMINGO DE LOS TSACHILAS"` en La Concordia) |
| 5 | `canton` | `string` | Nombre normalizado en MAYÚSCULAS sin tildes (`homi_final.parquet` / `nxcantones.shp`) |
| 6 | `provincia_etiqueta` | `string` | Etiqueta con tildes desde celda `B11` del Excel INEC |
| 7 | `canton_etiqueta` | `string` | Etiqueta con tildes desde columna `B` (filas `16+`) del Excel INEC |

Resumen de artefactos generados:

| Artefacto | Filas (real) | Orden / Llave | Columnas adicionales y contrato |
| :--- | :--- | :--- | :--- |
| `data/processed/fase6a/poblacion_cantonal_2010_2035.parquet` | `5.746` (`221 × 26`) | `["dpa_canton", "anio"]` | Bloque común (7 cols) + `anio` (`int64`, `2010..2035`), `poblacion` (`int64`, `> 0`), `tipo_serie_poblacion` (`string`: `"estimacion"` `2010..2022` / `"proyeccion"` `2023..2035`), `es_galapagos` (`bool`). PyArrow Snappy, `index=False`. |
| `data/processed/fase6a/tasas_homicidios_cantonal_anual.parquet` | `3.270` (`218 × 15`) | `["dpa_canton", "anio"]` | Bloque común (7 cols) + `anio` (`int64`, `2010..2024`), `homicidios` (`int64`, `>= 0`, ceros explícitos), `poblacion` (`int64`, `> 0`), `tasa_anual_100k` (`float64`, `(homicidios / poblacion) * 100_000.0`), `tipo_serie_poblacion` (`string`), `ventana_tesis` (`string`: `"plan_2010_2023"` / `"extension_2024"`). PyArrow Snappy, `index=False`. |
| `data/processed/fase6a/tasas_homicidios_cantonal_mensual.parquet` | `39.240` (`218 × 180`) | `["dpa_canton", "anio", "mes"]` | Bloque común (7 cols) + `anio` (`int64`), `mes` (`int64`, `1..12`), `periodo` (`string`, `"YYYY-MM"`), `homicidios` (`int64`, `>= 0`), `poblacion` (`int64`, `> 0`, denominador anual al 30 de junio), `tasa_mensual_no_anualizada_100k` (`float64`, sin factor 12), `tipo_serie_poblacion` (`string`), `ventana_tesis` (`string`). PyArrow Snappy, `index=False`. |
| `data/processed/fase6a/unidades_cantonales_continental.gpkg` | `218` | `["dpa_canton"]` | Esquema liviano sin colisiones de cruce: `dpa_canton` (`string`), `dpa_canton_shp` (`string`), `geometry` (polígonos/multipolígonos válidos sin huecos ex-ZND). Capa `"unidades_cantonales_continental"`, CRS `EPSG:32717`, `index=False`. |
| `reports/eda/verificacion_poblacion_tasas.md` | N/A | Determinista byte a byte | Rutas relativas POSIX (o `<externo>/<nombre>` fuera de `PROJECT_ROOT`), matriz PASS/FAIL de invariantes, resumen de esquemas, registro de homologación (6 discrepancias + La Concordia + 3 ex-ZND), totales poblacionales de control (`2010, 2022, 2023, 2024, 2035`), listado de cantones continentales sin homicidios (`5` en el insumo real, conciliado frente a `211` nombres únicos en `auditoria_pipeline.md`), resumen anual continental `2010–2024` y notas breves sobre tasa mensual no anualizada, salto de enero (cambio escalonado del denominador anual entre diciembre y enero), alcance 221 vs. 218 y CRS `EPSG:32717` vs. `homi_final.gpkg` (`EPSG:4326`). |

### 5. Propiedad de invariantes, escritura segura e interfaz

*   **Validación en dos niveles (sin sentencias `assert`)**:
    1.  *Nivel de carga por etapa*: cada cargador acumula todas las infracciones de su fuente y lanza un único `ValueError` detallado:
        *   *Shapefile*: existencia de archivo, columnas requeridas, `crs.to_epsg() == 32717`, códigos `^\d{2}$`/`^\d{4}$`, 221 cantones (`218` continentales + `3` Galápagos) y 3 ex-ZND mapeadas.
        *   *Excel*: 24 hojas provinciales únicas, `B11 == B15` normalizado, anclas `C13` (`ESTIMACION`) y `P13` (`PROYECCION`) con intermedias vacías, `C14:AB14 == 2010..2035` y columnas `> AB` vacías, celdas poblacionales finitas enteras exactas (`int` o `float` con `is_integer()`, rechazando `bool`/`None`/`<= 0`), cuadre exacto `fila_15 == sum(filas_16+)` en las `24 × 26 = 624` celdas, 0 celdas no vacías desde la primera fila vacía en `B` hacia abajo, y cobertura biyectiva 1:1 de las 6 reglas nominales.
        *   *Homicidios*: columnas requeridas (`fecha_hecho`, `anio_hecho`, `mes_hecho`, `provincia`, `canton`), 0 nulos/NaT, `mes_hecho` perteneciente al dominio español `"ENERO".."DICIEMBRE"`, coincidencia 100% entre `fecha_hecho.dt.year == anio_hecho` y `fecha_hecho.dt.month == map(mes_hecho)`, años dentro de `2010..2024`, 0 registros sin emparejar y 0 registros mapeados a Galápagos.
    2.  *Nivel de validación cruzada en memoria*: verifica antes de escribir en disco las cardinalidades de los 4 artefactos (`5.746`, `3.270`, `39.240`, `218`), 0 duplicados en llaves primarias, 0 nulos en llaves y métricas, conservación relacional exacta `sum(anual["homicidios"]) == sum(mensual["homicidios"]) == len(df_homi)` (`38.565` en el insumo real), cierre aditivo `abs(sum_mes(tasa_mensual_no_anualizada_100k) - tasa_anual_100k) <= 1e-9`, conjunto exacto de `218` `dpa_canton` compartido entre `.gpkg` y paneles, todos los `218` `dpa_canton_shp` presentes en `nxcantones.shp`, CRS `EPSG:32717` y `is_valid.all()` + `~is_empty.all()` + `geom_type.isin({"Polygon", "MultiPolygon"}).all()`.
*   **Escritura por etapas y reemplazo por archivo**: solo después de superar toda la validación en memoria se escriben los 5 archivos en temporales hermanos preservando la extensión original (incluido `.gpkg` para evitar advertencias de GDAL), y luego se promueven mediante `os.replace()` comenzando por `unidades_cantonales_continental.gpkg` (el archivo más propenso a estar abierto en QGIS). Cualquier fallo limpia temporales sobrantes y reporta en `stderr` la ruta exacta bloqueada.
*   **Interfaz pública**:
    *   CLI: `python -m src.eda_espaciotemporal.unidades_espaciales [--excel-path PATH] [--homi-path PATH] [--shp-path PATH] [--output-dir DIR] [--report-path PATH]`, con resumen ASCII compatible con consolas `cp1252` y códigos de salida `0` (éxito) o `1` (error de archivo, formato, validación o permiso).
    *   API Python garantizada: `ejecutar_pipeline(...)` y `main(argv=None)`. Los cargadores y transformadores internos quedan como detalles de implementación modulares probados por la suite unitaria.

## Alternatives Considered

### Alternative A: Mantener el módulo estrictamente tabular (solo puente `dpa_canton_shp` sin capa GeoPackage)

*   **Pros**: Evita operaciones geométricas (`make_valid`, `dissolve`) y reduce las salidas de datos a 3 Parquet.
*   **Cons**: Deja sin resolver los 3 polígonos ex-ZND (`9001`, `9003`, `9004`) de `nxcantones.shp`, generando 3 huecos continentales en mapas y matrices Queen/Rook (Cotacachi, El Carmen y La Troncal) y desalineando La Concordia (`08` vs. `23`) al disolver provincias.
*   **Reason for Rejection**: Generar `unidades_cantonales_continental.gpkg` (218 polígonos válidos) una sola vez elimina los huecos topológicos y permite cruces directos `1:N` por `dpa_canton` en toda la Fase 6 y Fase 7.

### Alternative B: Reproyectar `unidades_cantonales_continental.gpkg` a `EPSG:4326` (WGS84)

*   **Pros**: Coincide directamente con el CRS de `data/processed/homi_final.gpkg` (`EPSG:4326`) y con coordenadas geográficas en grados para visores web.
*   **Cons**: Impide calcular áreas, densidades o matrices de pesos espaciales basadas en distancia (k-NN o banda de distancia en I de Moran / LISA) sin reproyectar de vuelta a un sistema métrico; operar distancias en grados introduce distorsión geométrica.
*   **Reason for Rejection**: Conservar `EPSG:32717` (UTM 17S en metros, nativo de `nxcantones.shp`) prioriza la exactitud métrica de los análisis espaciales, documentando la conversión puntual a `EPSG:4326` al superponer puntos de `homi_final.gpkg`.

### Alternative C: Incluir las 7 columnas territoriales completas dentro de `unidades_cantonales_continental.gpkg`

*   **Pros**: Mantiene idéntico el bloque inicial de columnas en los 4 archivos de datos.
*   **Cons**: Al ejecutar `gdf.merge(df_tasas, on="dpa_canton")` (CUJ 2), colisionan 6 columnas no llave y pandas genera 12 columnas duplicadas con sufijos `_x`/`_y`.
*   **Reason for Rejection**: Dejar `unidades_cantonales_continental.gpkg` liviano con `("dpa_canton", "dpa_canton_shp", "geometry")` elimina las colisiones de cruce con los paneles de tasas (que ya contienen las 7 columnas territoriales) y conserva la trazabilidad hacia `nxcantones.shp`.

### Alternative D: Omitir el Parquet anual o eliminar columnas de etiquetas y banderas

*   **Pros**: Reduce el volumen de disco y evita materializar una tabla anual derivable mediante `groupby(["dpa_canton", "anio"])` desde el panel mensual.
*   **Cons**: Obliga a cada cuaderno o script de mapas, LISA y modelado a recalcular agregaciones anuales, re-unir etiquetas con tildes y reconstruir manualmente las fronteras `Estimación`/`Proyección` (`2022`/`2023`) y `plan_2010_2023`/`extension_2024` (`2023`/`2024`).
*   **Reason for Rejection**: Mantener los 3 Parquet autocontenidos con bloque territorial común, `tipo_serie_poblacion` y `ventana_tesis` reduce errores silenciosos en consumidores posteriores con un costo de disco estimado `< 1 MB` en Snappy.

### Alternative E: Recortar la población a 2010–2024 o excluir Galápagos del Parquet de población

*   **Pros**: Iguala el universo geográfico (`218` cantones) y temporal (`2010–2024`) entre población y tasas.
*   **Cons**: Descarta las proyecciones oficiales INEC `2025–2035` útiles para escenarios en Fase 7 y recorta los 3 cantones de Galápagos del tabulado oficial.
*   **Reason for Rejection**: Conservar los 221 cantones en `2010–2035` con `es_galapagos` y `tipo_serie_poblacion` preserva íntegra la serie demográfica oficial, acotando a los 218 cantones continentales únicamente los paneles de tasas y la capa espacial.

### Alternative F: Aplicar suavizado Bayesiano Empírico, interpolación mensual o anualización (`×12`) en este módulo

*   **Pros**: Atenúa picos de tasa cruda en cantones poco poblados (~1.800–3.500 hab.), suaviza el salto de enero y presenta la tasa mensual en escala anualizada.
*   **Cons**: Mezcla decisiones de modelado estadístico dentro de la capa base de ingestión y dificulta auditar el numerador y denominador crudos.
*   **Reason for Rejection**: Este módulo entrega únicamente datos base verificables (`homicidios`, `poblacion`, `tasa_anual_100k` y `tasa_mensual_no_anualizada_100k`); los ajustes estadísticos pertenecen a módulos posteriores.

### Alternative G: Reutilizar `cargar_mapa_cantonal()` (`cartografia.py`) o `cargar_catalogo_territorial_inec()` (`auditar_exogenas.py`)

*   **Pros**: Evita reescribir lectura del shapefile y reparación `Ð->N`.
*   **Cons**: `cargar_mapa_cantonal()` duplica cantones al reescribir ex-ZND sin disolverlas, excluye Galápagos y solo repara `DPA_DESCAN`; `cargar_catalogo_territorial_inec()` continúa sin abortar (`disponible=False`) ante fallos y no modela el puente `2302`/`0808`.
*   **Reason for Rejection**: Ambas funciones incumplen los requisitos de fallo rápido y unicidad cantonal de Fase 6 y están congeladas bajo la regla de no modificar Fases 1–5 ni `auditar_exogenas.py`.

### Alternative H: Añadir un parámetro de prueba (`validar_completitud_nacional`) o un contrato inyectable en producción

*   **Pros**: Permite escribir fixtures unitarios de 3–5 provincias sin generar 24 hojas sintéticas.
*   **Cons**: Introduce ramificaciones de prueba en el código productivo para un único país y un único libro congelado.
*   **Reason for Rejection**: Un generador sintético ligero de cardinalidad completa (`24` hojas, `221` cantones, `224` cajas poligonales) dentro de `tests/test_unidades_espaciales.py` ejercita el 100% del código productivo y del CLI sin flags de prueba en producción.

### Alternative I: Incluir marcas de tiempo UTC en `verificacion_poblacion_tasas.md` o parchear `gpkg_contents.last_change` en `.gpkg`

*   **Pros**: Los timestamps registran la hora de ejecución en el Markdown; parchear SQLite haría idénticos los bytes del `.gpkg`.
*   **Cons**: Los timestamps en el Markdown generan cambios espurios en `git diff`; modificar metadatos internos de SQLite en `.gpkg` acopla el script a tablas internas de GDAL sin beneficio analítico.
*   **Reason for Rejection**: Omitir timestamps en el Markdown garantiza determinismo byte a byte en control de versiones, mientras que para `.gpkg` basta con determinismo lógico de esquema, CRS, atributos y geometrías.

--------------------------------------------------------------------------------

## Risks & Mitigations

*   **Bloqueo parcial de archivos en Windows (QGIS / visores Parquet)**: `os.replace()` es atómico por archivo, no transaccional sobre los 5 artefactos. Si QGIS bloquea `unidades_cantonales_continental.gpkg` tras promover otros archivos, el directorio quedaría mixto. *Mitigación*: validar 100% en memoria antes de escribir, generar todos los temporales preservando su extensión antes de promover ninguno, y promover `unidades_cantonales_continental.gpkg` primero para abortar antes de tocar los Parquet y el Markdown, informando la ruta bloqueada para reejecución idempotente tras cerrar el visor.
*   **Celdas combinadas y truncamiento en `openpyxl(read_only=True)`**: `ws.reset_dimensions()` hace que `iter_rows` sin `max_col=28` recorte filas combinadas (`P13:AB13`) y devuelva `None` en celdas no ancla. *Mitigación*: iterar en una sola pasada con `min_col=1, max_col=28`, comprobar ausencia de datos en columnas `> 28`, validar únicamente las anclas `C13` y `P13` con intermedias vacías y propagar hacia la derecha.
*   **Colapso a `GeometryCollection` tras `make_valid()`**: reparar polígonos con autointersecciones (1 caso real en `nxcantones.shp`) puede devolver colecciones con líneas/puntos degenerados que pasan `is_valid` pero rompen capas poligonales y pesos espaciales. *Mitigación*: extraer explícitamente los miembros poligonales tras `make_valid()`, exigir `geom_type.isin({"Polygon", "MultiPolygon"}).all()` en la compuerta de validación y no depender de `aggfunc="first"` en `dissolve()`.
*   **Desalineación de CRS con `homi_final.gpkg` (`EPSG:32717` vs. `EPSG:4326`)**: un consumidor que superponga puntos de `homi_final.gpkg` sobre `unidades_cantonales_continental.gpkg` sin reproyectar obtendrá capas desalineadas. *Mitigación*: validar `crs.to_epsg() == 32717` al cargar/exportar y documentar el requisito de `.to_crs()` en el reporte de verificación.
*   **Fuga de rutas locales o fallo de `relative_to(PROJECT_ROOT)` en CLI externo / `tmp_path`**: pasar rutas fuera del repositorio (incluidas las pruebas en `tmp_path`) lanza `ValueError` en `relative_to()` o expone rutas `C:\Users\...`. *Mitigación*: formatear rutas externas con marcador sanitizado `<externo>/<nombre>` (siguiendo la convención de `auditar_exogenas.py`).
*   **Volatilidad de tasas crudas en cantones pequeños y salto de enero**: un solo homicidio en cantones de ~1.800–3.500 habitantes produce picos altos de tasa cruda, y mantener constante el denominador anual introduce un escalón entre diciembre y enero. *Mitigación*: persistir siempre `homicidios` y `poblacion` junto a las tasas crudas, nombrar explícitamente `tasa_mensual_no_anualizada_100k` y documentar ambas advertencias en el reporte para módulos posteriores.

--------------------------------------------------------------------------------

## Non-Functional Requirements

*   **Rendimiento y memoria (equipos de 8 GB RAM)**: los insumos ocupan `0.43 MB` (Excel), `38.565` filas (Parquet) y `17.25 MB` (`224` polígonos en `nxcantones.shp`); las salidas Parquet suman `48.256` filas (estimado `< 1 MB` en Snappy) más un GeoPackage de `218` polígonos. El procesamiento vectorizado en pandas/geopandas, cerrando `openpyxl` explícitamente, apunta a un presupuesto indicativo `< 5 s` en ejecución tibia (excluyendo arranque frío de librerías) y `< 300 MB` de RAM pico.
*   **Privacidad de rutas y compatibilidad Windows**: el reporte Markdown emite solo rutas relativas POSIX o `<externo>/<nombre>`, se escribe en `UTF-8` con `newline="\n"`, y la salida de consola (`stdout`/`stderr`) utiliza solo caracteres ASCII compatibles con consolas `cp1252` (`->`, `<=`).
*   **Reversión (Rollback)**: la reversión completa consiste en eliminar `src/eda_espaciotemporal/unidades_espaciales.py`, `tests/test_unidades_espaciales.py`, `data/processed/fase6a/` y `reports/eda/verificacion_poblacion_tasas.md`, dejando intactas las Fases 1–5 y `auditar_exogenas.py`.

--------------------------------------------------------------------------------

## Additional Resources

*   Auditoría de fuentes exógenas: [`reports/eda/auditoria_exogenas_raw.md`](../../reports/eda/auditoria_exogenas_raw.md) (sección `[F03] Tabulado_cantonal_2010-2035_rev2024.xlsx`)
*   Auditoría del pipeline de Fases 1–5: [`reports/auditoria_pipeline.md`](../../reports/auditoria_pipeline.md) y [`reports/auditoria_pipeline.json`](../../reports/auditoria_pipeline.json)
*   Diccionario de datos de Fases 1–5: [`docs/diccionario_datos.md`](../diccionario_datos.md)
*   Diseño hermano de Fase 6: [`docs/designs/auditar_exogenas.md`](./auditar_exogenas.md)

## Future Improvements

*   **Centralización de configuración de Fase 6**: cuando existan múltiples módulos de Fase 6, evaluar un módulo `src/eda_espaciotemporal/config_fase6.py` que agrupe rutas y constantes compartidas sin modificar `src/ingesta/config.py`.
*   **Tasas suavizadas y agregaciones para exógenas**: construir en módulos posteriores tasas suavizadas por Bayes Empírico espacial y paneles mensuales nacional/provincial que empaten con el grano de `BCE IPC` e `INEC REESS` sin pseudorreplicación (evitando repetir una serie nacional sobre 218 cantones).

--------------------------------------------------------------------------------

## Detailed Implementation Plan

Todos los cambios se limitan a archivos nuevos de Fase 6A. No se modifica ni elimina ningún archivo de las Fases 1–5 (`src/ingesta/config.py`, `src/validacion_geo/cartografia.py`, `data/processed/homi_final.parquet`, `data/raw/cartografia/nxcantones.shp`, pruebas de Fases 1–5) ni `src/eda_espaciotemporal/auditar_exogenas.py` o `tests/test_auditar_exogenas.py`.

### Target Files to Create/Modify

#### 1. `src/eda_espaciotemporal/unidades_espaciales.py` (Create)

*   **Type / Scope**: Módulo Python ejecutable de Fase 6A (`python -m src.eda_espaciotemporal.unidades_espaciales`).
*   **Rationale**: Concentra en un módulo autocontenido la homologación territorial 221/218, la armonización cartográfica en `EPSG:32717`, la generación de paneles balanceados de tasas y la compuerta de validación previa a escritura, respetando el congelamiento de Fases 1–5 y del auditor.
*   **Proposed Changes**:
    1.  **Constantes y mapeos cerrados (solo lectura sobre Fases 1–5)**:
        *   Importar en solo lectura desde `src.ingesta.config`: `PROJECT_ROOT`, `RAW_DIR`, `PROCESSED_DIR`, `REPORTS_DIR`, `ARCHIVO_SHAPEFILE_CANTONES`, `SALIDA_PARQUET_FINAL`, `ANIO_MAXIMO`, `PROVINCIA_INSULAR`, `MAPEO_CARACTERES_CORRUPTOS_SHP`, `MAPEO_ZONAS_NO_DELIMITADAS_SHP`; y desde `src.utils.texto`: `normalizar_texto`.
        *   Rutas locales por defecto: `DEFAULT_EXCEL_PATH = RAW_DIR / "variables_adicionales" / "Tabulado_cantonal_2010-2035_rev2024.xlsx"`, `DEFAULT_HOMI_PATH = SALIDA_PARQUET_FINAL`, `DEFAULT_SHP_PATH = ARCHIVO_SHAPEFILE_CANTONES`, `DEFAULT_OUTPUT_DIR = PROCESSED_DIR / "fase6a"`, `DEFAULT_REPORT_PATH = REPORTS_DIR / "eda" / "verificacion_poblacion_tasas.md"`.
        *   Constantes de dominio: `ANIO_INICIO_POBLACION = 2010`, `ANIO_FIN_POBLACION = 2035`, `ANIO_FIN_ESTIMACION = 2022`, `ANIO_FIN_VENTANA_PLAN = 2023`, `ANIO_FIN_TASAS = ANIO_MAXIMO`, `DPA_PROVIN_GALAPAGOS = "20"`, `DPA_PROVIN_ZND = "90"`, `EPSG_SALIDA = 32717`, `COLUMNAS_TERRITORIALES = ("dpa_provin", "dpa_canton", "dpa_canton_shp", "provincia", "canton", "provincia_etiqueta", "canton_etiqueta")`, `COLUMNAS_GPKG = ("dpa_canton", "dpa_canton_shp", "geometry")`, y `MESES_ES_A_INT: MappingProxyType[str, int]` (`"ENERO": 1` .. `"DICIEMBRE": 12`).
        *   Mapeos declarativos inmutables (`MappingProxyType`):
            *   `PUENTE_LA_CONCORDIA`: `dpa_canton_shp="0808"`, `dpa_canton="2302"`, `dpa_provin="23"`, `provincia="SANTO DOMINGO DE LOS TSACHILAS"`, `canton="LA CONCORDIA"`.
            *   `ALIAS_CANTONES_EXCEL`: las 6 tuplas `(provincia_norm, canton_excel_norm) -> canton_canonico` definidas en Technical Plan §3.2.
    2.  **Estructuras de datos inmutables (`@dataclass(frozen=True)`)**:
        *   `ResumenValidacion`: métricas no tautológicas y colecciones inmutables con tipos explícitos: `total_homicidios: int`, `max_error_aditivo_tasas: float`, `cantones_sin_homicidios: tuple[str, ...]` (pares `"dpa_canton - provincia / canton"` ordenados), `reglas_excel_aplicadas: tuple[tuple[str, str, str], ...]` (`(provincia, origen_excel, destino_canonico)`), `ex_znd_disueltas: tuple[tuple[str, str, str], ...]` (`(dpa_znd, nombre_znd, dpa_destino)`), `geometrias_reparadas_entrada: int`, `geometrias_reparadas_post_dissolve: int`, `homicidios_la_concordia: int`.
        *   `ResultadoUnidadesEspaciales`: `df_poblacion: pd.DataFrame`, `df_tasas_anual: pd.DataFrame`, `df_tasas_mensual: pd.DataFrame`, `gdf_continental: gpd.GeoDataFrame`, `validacion: ResumenValidacion`, `reporte_markdown: str`.
    3.  **Componentes del módulo (lectura/carga, transformaciones puras, persistencia y CLI)**:
        *   *Normalización y formato de rutas (privados)*:
            *   `_limpiar_espacios(valor: object) -> str`: devuelve `""` si `valor is None` o `pd.isna(valor)`; reemplaza `\xa0` por `" "`, colapsa `\s+` y aplica `.strip()`.
            *   `_normalizar_clave(valor: object, *, reparar_shp: bool = False) -> str`: limpia espacios, aplica `MAPEO_CARACTERES_CORRUPTOS_SHP` si `reparar_shp=True`, y aplica `normalizar_texto()`.
            *   `_formatear_ruta_reporte(ruta: Path, base_alterna: Path | None = None) -> str`: si `ruta.resolve().is_relative_to(PROJECT_ROOT)`, devuelve `ruta.resolve().relative_to(PROJECT_ROOT).as_posix()`; en caso contrario devuelve `f"<externo>/{ruta.name}"` sin exponer letras de unidad ni directorios locales.
            *   `_asegurar_poligono(geom: BaseGeometry) -> BaseGeometry`: tras `make_valid()`, si `geom.geom_type == "GeometryCollection"`, extrae únicamente miembros `Polygon`/`MultiPolygon` y los une con `unary_union`; lanza `ValueError` si el resultado queda vacío, inválido o no poligonal.
        *   *Etapa 1 — Lectura y homologación (cada cargador acumula todas las infracciones de su fuente y lanza un único `ValueError` o `FileNotFoundError`)*:
            *   `_cargar_catalogo_dpa_shapefile(shp_path: Path) -> tuple[pd.DataFrame, gpd.GeoDataFrame]`: comprueba `shp_path.exists()` (lanzando `FileNotFoundError`), lee con `gpd.read_file(shp_path)`, valida columnas `DPA_PROVIN`, `DPA_DESPRO`, `DPA_CANTON`, `DPA_DESCAN` y `gdf.crs is not None and gdf.crs.to_epsg() == EPSG_SALIDA`; construye `catalogo_dpa_shp` (`221` filas excluyendo `DPA_PROVIN == "90"`, con `.zfill(2)`/`.zfill(4)` como `string`, `Ð->N` en `DPA_DESPRO` y `DPA_DESCAN`, `PUENTE_LA_CONCORDIA` aplicado y `es_galapagos = dpa_provin == "20"`); devuelve `(catalogo_dpa_shp, gdf_raw)` manteniendo `gdf_raw` sin mutar sus códigos originales (`0808`, `9001`/`9003`/`9004`, `20xx`).
            *   `_leer_poblacion_excel(excel_path: Path, catalogo_dpa_shp: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, tuple[tuple[str, str, str], ...]]`: comprueba `excel_path.exists()`, abre `openpyxl.load_workbook(excel_path, read_only=True, data_only=True)` en `try...finally: wb.close()`; omite `Indice` (por nombre normalizado) y exige exactamente `24` hojas provinciales con provincias únicas. Por hoja: llama `ws.reset_dimensions()`, lee en una sola pasada con `ws.iter_rows(min_row=1, min_col=1, max_col=29, values_only=True)` (29 cols para verificar col `AC` vacía y evitar truncamiento de la fila 13 en col 16), toma `provincia_etiqueta` desde `B11`, valida normalizado `B11 == B15`, valida anclas `C13` (`"ESTIMACION"`) y `P13` (`"PROYECCION"`) con `D13:O13` y `Q13:AB13` vacías, propaga fila 13 hacia la derecha (forward-fill), valida fila 14 entera exacta `2010..2035` y `>= 1` fila cantonal desde fila 16 hasta la primera fila vacía en `B` (considerando cadenas solo de espacios como vacías y exigiendo que `C..AC` de esa fila y todas las filas posteriores estén vacías). Valida que cada población no sea `None`/`bool`, sea finita, entera exacta (`int` o `float` con `is_integer()`) y `> 0`; acumula todo descuadre `fila_15 != sum(filas_16+)`; aplica `ALIAS_CANTONES_EXCEL` verificando cobertura biyectiva 1:1 y unicidad de los `221` `dpa_canton`. Construye y devuelve `(df_poblacion, dimension_221, reglas_aplicadas)`, donde `dimension_221` tiene `221` filas × `(*COLUMNAS_TERRITORIALES, "es_galapagos")` enriquecidas con `provincia_etiqueta` y `canton_etiqueta`, y `df_poblacion` (`5.746` filas en el insumo real) queda ordenado por `["dpa_canton", "anio"]`.
            *   `_conciliar_homicidios(homi_path: Path, dimension_221: pd.DataFrame) -> tuple[pd.DataFrame, int]`: comprueba `homi_path.exists()`, lee Parquet, valida presencia de las 5 columnas requeridas (`ValueError` si falta alguna) y tipo `datetime64` en `fecha_hecho`; convierte `mes_hecho`, `provincia`, `canton` a `"string"` aplicando `_normalizar_clave()` **antes** de mapear `mes_hecho` con `MESES_ES_A_INT`; valida `0` nulos/NaT, evalúa `fecha_hecho.dt.year == anio_hecho` y `fecha_hecho.dt.month == mes_int` únicamente sobre filas `notna()` (evitando errores de máscara con `pd.NA`), valida años dentro de `2010..2024`, empareja estrictamente 1:1 por `(provincia, canton)` contra `dimension_221`, exige `0` sin emparejar y `0` mapeados a `es_galapagos == True`, cuenta `homicidios_la_concordia` (`dpa_canton == "2302"`), y devuelve `(df_homi_homologado[["dpa_canton", "anio", "mes"]], homicidios_la_concordia)` con `anio` y `mes` en `int64`.
        *   *Etapa 2 — Construcción de paneles y capa espacial (puras en memoria)*:
            *   `_construir_paneles_tasas(df_poblacion: pd.DataFrame, df_homi_homologado: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]`: filtra población continental (`~es_galapagos`) y años `2010..2024`, descarta `es_galapagos`, construye producto cartesiano anual (`218 × 15 = 3.270` filas en el insumo real) y mensual (`218 × 180 = 39.240` filas), agrupa homicidios con `groupby(..., observed=True)`, realiza `left` merge con `.fillna(0).astype("int64")` en `homicidios`, calcula `tasa_anual_100k` y `tasa_mensual_no_anualizada_100k` (`float64`), asigna `periodo` (`"YYYY-MM"`) y `ventana_tesis` (`"plan_2010_2023"` / `"extension_2024"`) casteando explícitamente todas las columnas de texto a `"string"`, y ordena por `["dpa_canton", "anio"]` y `["dpa_canton", "anio", "mes"]`.
            *   `_construir_capa_continental_gpkg(gdf_raw: gpd.GeoDataFrame, dimension_221: pd.DataFrame) -> tuple[gpd.GeoDataFrame, tuple[tuple[str, str, str], ...], int, int]`: sobre copia de `gdf_raw` en `EPSG:32717`, cuenta y repara geometrías inválidas con `make_valid()` + `_asegurar_poligono()`, reasigna cada fila `DPA_PROVIN == "90"` desempaquetando la 3-tupla `prov_dest, canton_dest, _sustento = MAPEO_ZONAS_NO_DELIMITADAS_SHP[clave]` hacia el `dpa_canton` destino en `dimension_221` (lanzando `ValueError` si una fila `90` no existe en el diccionario), excluye `DPA_PROVIN == "20"`, recodifica La Concordia (`0808 -> 2302`), reduce estrictamente a `["dpa_canton", "geometry"]`, ejecuta `dissolve(by="dpa_canton", as_index=False)`, cuenta y repara cualquier geometría inválida post-disolución con `make_valid()` + `_asegurar_poligono()`, une únicamente `dpa_canton_shp` desde `dimension_221`, ordena por `["dpa_canton"]` proyectando `list(COLUMNAS_GPKG)` y conserva CRS `EPSG:32717`.
        *   *Etapa 3 — Compuerta cruzada en memoria*:
            *   `_validar_invariantes_cruzados(df_poblacion: pd.DataFrame, df_tasas_anual: pd.DataFrame, df_tasas_mensual: pd.DataFrame, gdf_continental: gpd.GeoDataFrame, df_homi_homologado: pd.DataFrame, catalogo_dpa_shp: pd.DataFrame, *, reglas_excel_aplicadas: tuple[tuple[str, str, str], ...], ex_znd_disueltas: tuple[tuple[str, str, str], ...], geometrias_reparadas_entrada: int, geometrias_reparadas_post_dissolve: int, homicidios_la_concordia: int) -> ResumenValidacion`: acumula sin sentencias `assert` todas las infracciones cruzadas (cardinalidades exactas `5.746`/`3.270`/`39.240`/`218`, `0` duplicados en llaves primarias, `0` nulos en llaves/métricas, `poblacion > 0`, conservación exacta `sum(anual) == sum(mensual) == len(df_homi_homologado)`, cierre aditivo mensual-anual `<= 1e-9`, conjunto exacto de `218` `dpa_canton` idéntico entre `.gpkg` y paneles, `218/218` `dpa_canton_shp` en `catalogo_dpa_shp`, `gdf.crs.to_epsg() == 32717`, `is_valid.all()`, `~is_empty.all()`, `geom_type.isin({"Polygon", "MultiPolygon"}).all()`). Lanza un único `ValueError` si existe cualquier infracción; en caso contrario retorna `ResumenValidacion`.
        *   *Etapa 4 — Renderizado, escritura y superficie pública*:
            *   `_renderizar_reporte_verificacion(df_poblacion: pd.DataFrame, df_tasas_anual: pd.DataFrame, df_tasas_mensual: pd.DataFrame, gdf_continental: gpd.GeoDataFrame, validacion: ResumenValidacion, *, excel_path: Path, homi_path: Path, shp_path: Path, output_dir: Path, report_path: Path) -> str`: construye el Markdown determinista en memoria (sin marcas de tiempo UTC ni rutas absolutas), con rutas vía `_formatear_ruta_reporte`, matriz PASS/FAIL, tabla compacta de esquemas, homologación aplicada (6 discrepancias + La Concordia + 3 ex-ZND), totales poblacionales (`2010, 2022, 2023, 2024, 2035`), listado de cantones continentales con `0` homicidios (reconciliado frente a `211` en `auditoria_pipeline.md`), resumen anual continental `2010–2024` (tasa ponderada `(sum(homicidios) / sum(poblacion)) * 100_000.0` formateada a 2 decimales) y notas metodológicas concisas.
            *   `_escribir_artefactos(resultado: ResultadoUnidadesEspaciales, output_dir: Path, report_path: Path) -> None`: crea directorios padre, escribe primero los 5 archivos temporales hermanos preservando sufijo (`f".{dest.stem}.tmp.{os.getpid()}{dest.suffix}"`: 3 Parquet con `engine="pyarrow", compression="snappy", index=False`; GeoPackage con `layer="unidades_cantonales_continental", driver="GPKG", index=False`; Markdown con `encoding="utf-8", newline="\n"`), y solo tras completar los 5 temporales los promueve vía `os.replace()` comenzando por `unidades_cantonales_continental.gpkg`. En `except`/`finally` elimina cualquier temporal remanente y, ante `PermissionError`, lanza la excepción indicando la ruta exacta del archivo bloqueado.
            *   `ejecutar_pipeline(*, excel_path: Path = DEFAULT_EXCEL_PATH, homi_path: Path = DEFAULT_HOMI_PATH, shp_path: Path = DEFAULT_SHP_PATH, output_dir: Path = DEFAULT_OUTPUT_DIR, report_path: Path = DEFAULT_REPORT_PATH, escribir: bool = True) -> ResultadoUnidadesEspaciales`: orquesta las 4 etapas sin imprimir en `stdout`; si `escribir=True`, llama a `_escribir_artefactos`.
            *   `_construir_parser_cli() -> argparse.ArgumentParser` y `main(argv: list[str] | None = None) -> int`: define los 5 flags opcionales (`--excel-path`, `--homi-path`, `--shp-path`, `--output-dir`, `--report-path`), invoca `ejecutar_pipeline(...)`, imprime resumen ASCII (`cp1252`) en `stdout` y devuelve `0`; ante `FileNotFoundError`, `ValueError`, `PermissionError`, `OSError`, `BadZipFile`, `InvalidFileException`, `ArrowInvalid` o `DataSourceError`, escribe diagnóstico ASCII en `stderr` y devuelve `1`.

#### 2. `tests/test_unidades_espaciales.py` (Create)

*   **Type / Scope**: Suite de pruebas unitarias e integración en `pytest` (aislada en `tmp_path`, sin escribir en `data/processed/fase6a/` ni `reports/eda/`).
*   **Rationale**: Valida cada rama de fallo rápido con un esqueleto sintético ligero de cardinalidad completa (`24/221/218`) sin flags de prueba en producción, y verifica de extremo a extremo la integración solo lectura sobre los insumos reales.
*   **Proposed Changes**:
    *   **Generador sintético ligero de cardinalidad completa en `tmp_path`**: crea un libro Excel válido (`Indice` + 24 hojas provinciales con `B11`/`B15`, celdas combinadas en fila 13, años `2010..2035`, `221` cantones que incluyen explícitamente las 6 discrepancias de `ALIAS_CANTONES_EXCEL`, los homónimos `Bolívar`/`Olmedo`/`Loja`, La Concordia bajo Santo Domingo, 3 cantones en Galápagos `20xx`, cantones sintéticos livianos para completar 221 y filas vacías finales dentro del rango `B6:AB42`), un shapefile sintético en `EPSG:32717` (`224` polígonos rectangulares simples incluyendo `Ð` corrupto, `1` polígono *bowtie* inválido reparable, `3` ex-ZND `9001`/`9003`/`9004`, `3` Galápagos `20xx` y La Concordia `0808`), y un Parquet sintético de homicidios con columnas `category` y `Int64`.
    *   **Casos de prueba unitarios (14 escenarios)**:
        1. Descuadre entre fila 15 provincial y suma de cantones -> `ValueError` con hoja y año.
        2. Celda de población `0`, negativa, no entera, `None` (fórmula sin caché) o `bool` -> `ValueError`; población `float` entera exacta (`12500.0`) aceptada como `int64`.
        3. Filas vacías finales dentro de `B6:AB42` admitidas, pero celda no vacía en la primera fila vacía (`C..AB`) o posterior, o valor en columna `AC`, rechazados -> `ValueError`.
        4. Cantón no mapeado en Excel o regla de `ALIAS_CANTONES_EXCEL` sin usar -> `ValueError`.
        5. Par `(provincia, canton)` no mapeado en homicidios o registro mapeado a Galápagos -> `ValueError`.
        6. Inconsistencia temporal `fecha_hecho` vs. `anio_hecho` o `mes_hecho` (incluyendo `NaT`/`pd.NA` sin fallo de máscara booleana) -> `ValueError`.
        7. Desambiguación de homónimos (`BOLIVAR` Carchi/Manabí, `OLMEDO` Loja/Manabí, `LOJA` provincia/cantón) y puente La Concordia (`dpa_canton="2302"`, `dpa_provin="23"`, `dpa_canton_shp="0808"`).
        8. Disolución de las 3 ex-ZND (3-tupla), exclusión de `DPA_*` sobrantes, reparación del polígono inválido *bowtie* y extracción poligonal preservando `EPSG:32717`, `is_valid.all()` y `geom_type` poligonal; prueba de rechazo ante CRS erróneo (`EPSG:4326` -> `ValueError`) o ex-ZND no mapeada.
        9. Paneles balanceados con ceros explícitos, `tasa_mensual_no_anualizada_100k` sin factor 12, cierre aditivo mensual-anual `<= 1e-9`, valores exactos de `tipo_serie_poblacion` y `ventana_tesis`, y cruce `gdf.merge(df_anual, on="dpa_canton", validate="one_to_many")` sin colisiones `_x`/`_y` sobre las columnas territoriales de `df_anual` (al seleccionar `gdf[["dpa_canton", "geometry"]]` o comparando el esquema liviano de `.gpkg`).
        10. No sobrescritura ante error de validación: si ya existen archivos previos en `tmp_path` y una segunda corrida falla validación, los archivos previos permanecen intactos.
        11. Limpieza de temporales ante `PermissionError` simulado en `os.replace`: verifica que no quedan archivos `.tmp.` en `tmp_path` y que el mensaje de error incluye el archivo bloqueado.
        12. Idempotencia y determinismo: dos ejecuciones consecutivas del CLI devuelven código `0` con DataFrames idénticos, atributos/geometrías de `.gpkg` idénticos y `verificacion_poblacion_tasas.md` idéntico byte a byte (sin marcas de tiempo UTC ni rutas absolutas `C:\Users\...`, usando `<externo>/...`).
        13. Manejo de errores CLI (`main(...) == 1` con mensaje ASCII en `stderr` ante `--shp-path` faltante —capturando `FileNotFoundError`/`DataSourceError`—, archivo corrupto o infracción de invariante).
    *   **Prueba de integración solo lectura sobre insumos reales (salida dirigida a `tmp_path`)**:
        *   Ejecuta `ejecutar_pipeline(...)` leyendo los insumos reales del repositorio y escribiendo en `tmp_path`.
        *   Verifica cardinalidades exactas (`5.746`, `3.270`, `39.240`, `218` polígonos), conservación de `38.565` homicidios en anual y mensual, `0` nulos/duplicados, `5` cantones continentales con `0` homicidios (`218 - 213` pares `(provincia, canton)` frente a `211` nombres únicos en `auditoria_pipeline.json` por los 2 homónimos `BOLIVAR` y `OLMEDO`), `218/218` `dpa_canton_shp` presentes en `nxcantones.shp`, La Concordia (`2302`/`23`/`0808`), esquema liviano `("dpa_canton", "dpa_canton_shp", "geometry")` en `.gpkg` (teniendo en cuenta que `pyogrio` devuelve texto como `object` al releer), CRS `EPSG:32717` y `is_valid.all()`.

#### 3. Artefactos generados en ejecución (Create at runtime)

*   `data/processed/fase6a/poblacion_cantonal_2010_2035.parquet`: serie poblacional oficial INEC 2010–2035 de 221 cantones (`5.746` filas).
*   `data/processed/fase6a/tasas_homicidios_cantonal_anual.parquet`: panel continental anual balanceado 2010–2024 (`3.270` filas, `38.565` homicidios).
*   `data/processed/fase6a/tasas_homicidios_cantonal_mensual.parquet`: panel continental mensual balanceado 2010–2024 (`39.240` filas, `38.565` homicidios).
*   `data/processed/fase6a/unidades_cantonales_continental.gpkg`: capa continental liviana de 218 polígonos válidos en `EPSG:32717` (`dpa_canton`, `dpa_canton_shp`, `geometry`).
*   `reports/eda/verificacion_poblacion_tasas.md`: reporte determinista de auditoría, esquemas y trazabilidad de homologación.

### Execution Phases & Checkpoints

*   **Fase 1 — Implementación del módulo**: crear `src/eda_espaciotemporal/unidades_espaciales.py`. *Checkpoint*: `.venv\Scripts\python.exe -m src.eda_espaciotemporal.unidades_espaciales --help` devuelve código `0` y lista los 5 flags opcionales con sus valores por defecto.
*   **Fase 2 — Suite de pruebas y regresión**: crear `tests/test_unidades_espaciales.py`. *Checkpoint*: `.venv\Scripts\python.exe -m pytest tests/ -v` pasa al 100% (`124` Fases 1–5 + `8` auditor + nuevas pruebas, `0` advertencias de `pyogrio`/GDAL o pandas `observed`).
*   **Fase 3 — Ejecución productiva, determinismo y auditoría de congelamiento**: ejecutar el CLI dos veces consecutivas sobre los insumos reales, comprobar igualdad del hash SHA-256 de `reports/eda/verificacion_poblacion_tasas.md`, ejecutar la lectura cruzada E2E y confirmar `0` archivos congelados modificados en `git status` / `git diff`.

### Verification Plan

*   **Pruebas unitarias e integración del nuevo módulo**:
    *   Ejecutar `.venv\Scripts\python.exe -m pytest tests/test_unidades_espaciales.py -v` y verificar código de salida `0`.
*   **Regresión íntegra de Fases 1–5 y auditoría Fase 6**:
    *   Ejecutar `.venv\Scripts\python.exe -m pytest tests/ -v` y confirmar que las `124` pruebas de Fases 1–5, las `8` pruebas de `tests/test_auditar_exogenas.py` y todas las nuevas pruebas pasan sin errores ni advertencias de agrupación categórica o de extensión `.gpkg`.
*   **Ejecución productiva e idempotencia determinista**:
    *   Ejecutar `.venv\Scripts\python.exe -m src.eda_espaciotemporal.unidades_espaciales` dos veces consecutivas; verificar código de salida `0`, presencia de los 4 archivos en `data/processed/fase6a/` y `reports/eda/verificacion_poblacion_tasas.md`, e igualdad del hash SHA-256 del reporte Markdown entre ambas corridas.
*   **Auditoría de congelamiento**:
    *   Ejecutar `git status --short` y `git diff --name-only` para verificar `0` archivos modificados en Fases 1–5 (incluidos `src/ingesta/config.py`, `src/validacion_geo/cartografia.py`, `data/processed/homi_*`) y `0` cambios en `src/eda_espaciotemporal/auditar_exogenas.py` y `tests/test_auditar_exogenas.py`.
*   **Verificación de lectura cruzada (E2E)**:
    *   Validar con `pandas` y `geopandas` que `unidades_cantonales_continental.gpkg` (`218` filas, `EPSG:32717`, `is_valid.all()`, columnas `dpa_canton`, `dpa_canton_shp`, `geometry`) coincide exactamente en el conjunto de los `218` códigos `dpa_canton` únicos (cruce `1:N` con `validate="one_to_many"`: `15` filas/cantón en `tasas_homicidios_cantonal_anual.parquet` [`3.270` filas] y `180` filas/cantón en `tasas_homicidios_cantonal_mensual.parquet` [`39.240` filas]), conservando `38.565` homicidios en ambas tablas.

--------------------------------------------------------------------------------

<!-- Provenance: Indicates initial structural drafting via EGM. -->

*Drafted with EGM*
