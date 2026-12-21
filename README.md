# Preprocesamiento y Armonización Espacio-Temporal de Homicidios — Ecuador (2010–2024)

## Descripción

Pipeline reproducible en Python 3.13 para el análisis espacio-temporal de homicidios intencionales en Ecuador continental (2010–2024), migrado inicialmente desde R en colaboración con los docentes y extendido con fuentes institucionales exógenas (INEC y BCE):

- **Fases 1–5 (Preprocesamiento y Georreferenciación):** ingesta de datos crudos, limpieza y normalización textual, filtrado temporal (`<= 2024`) y geográfico (exclusión continental con trazabilidad separada de Galápagos), validación topológica punto-en-polígono, reparación de coordenadas corruptas (4 escenarios decimales), exportación multiformato (CSV, Parquet, GeoPackage), auditoría contable integral y mapas diagnósticos a 300 DPI.
- **Fase 6A (Unidades Espaciales, Tasas y Series Exógenas):** auditoría de solo lectura de libros Excel crudos, armonización de los 221 cantones INEC (218 continentales + 3 insulares, puente La Concordia `0808 -> 2302` y disolución de 3 ex-ZND), cálculo de tasas cantonales anuales y mensuales por cada 100,000 habitantes en `EPSG:32717`, y construcción verificada de los paneles mensuales de IPC (BCE) y empleo/remuneraciones REESS (INEC) sin pseudorreplicación.

## Requisitos

- Python 3.13 (usar `py -3.13` en Windows). Para instalarlo desde PowerShell:
  ```powershell
  winget install -e --id Python.Python.3.13 --scope user
  ```
- Entorno virtual aislado (`.venv`)
- Dependencias declaradas por fase en `requirements.txt`

## Instalación

```powershell
# Crear entorno virtual
py -3.13 -m venv .venv

# Permitir ejecución de scripts solo en la sesión actual de PowerShell
Set-ExecutionPolicy Unrestricted -Scope Process

# Activar entorno virtual
.\.venv\Scripts\Activate.ps1

# Instalar dependencias (Fases 1-5, Fase 6A y Testing)
python -m pip install -r requirements.txt
```

### Eliminación / reconstrucción del entorno virtual en caso de error

```powershell
# (Cerrar antes procesos de python en el Administrador de tareas si estuvieran bloqueando .venv)
Remove-Item -Recurse -Force .venv

# Forzar recreación copiando binarios en lugar de enlaces simbólicos
py -3.13 -m venv .venv --copies
```

## Uso Rápido (PowerShell)

Todas las rutas y constantes principales (Fases 1–5 y Fase 6A) están centralizadas en `src/ingesta/config.py`.

### A. Ejecutar todo desde 0 vía `main.py` (orquestador raíz)

```powershell
# Activar el entorno virtual (o invocar directamente .\.venv\Scripts\python.exe)
.\.venv\Scripts\Activate.ps1

# 1. Menú interactivo (permite elegir: TODO, solo Fases 1-5, solo Fase 6A,
#    Fase 6A con auditoría o un módulo individual de Fase 6A)
python main.py

# 2. Ver todas las banderas CLI disponibles en main.py
python main.py --help

# 3. Ejecutar TODO desde 0 en modo no interactivo (Fases 1-5 + Fase 6A)
python main.py --todo

# 4. Ejecutar TODO desde 0 incluyendo la auditoría previa de los Excel crudos
python main.py --todo --incluir-auditoria

# 5. Ejecutar bloques individuales o módulos específicos de Fase 6A
python main.py --fase 1-5
python main.py --fase 6a
python main.py --fase 6a --incluir-auditoria
python main.py --modulo-fase6a auditar_exogenas
python main.py --modulo-fase6a unidades_espaciales
python main.py --modulo-fase6a series_exogenas
```

### B. Ejecutar todo desde 0 vía comandos directos por módulo

```powershell
# Activar el entorno virtual
.\.venv\Scripts\Activate.ps1

# 1. Fases 1 a 5 (genera data/processed/homi_final.parquet y artefactos de Fase 5)
python main.py --fase 1-5

#    (Opcional) Re-ejecutar solo submódulos de Fase 5 leyendo homi_georreferenciado.parquet:
python -m src.exportacion.exportador          # CSV, Parquet y GeoPackage (.gpkg)
python -m src.reportes.metricas_pipeline      # Auditoría JSON + resumen Markdown
python -m src.visualizacion.mapa_diagnostico  # Mapas diagnósticos a 300 DPI

# 2. Fase 6A completa con el orquestador dedicado (unidades_espaciales -> series_exogenas)
python -m src.eda_espaciotemporal.ejecutar_fase6a

#    (Opcional) Fase 6A completa incluyendo Etapa 1 (auditar_exogenas):
python -m src.eda_espaciotemporal.ejecutar_fase6a --incluir-auditoria

# 3. O bien ejecutar los 3 módulos de Fase 6A uno por uno en orden:
python -m src.eda_espaciotemporal.auditar_exogenas
python -m src.eda_espaciotemporal.unidades_espaciales
python -m src.eda_espaciotemporal.series_exogenas

# 4. Ejecutar la batería completa de pruebas automatizadas (pytest)
python -m pytest tests/ -v
```

## Estructura del Proyecto

```text
tesis-homicidios-2026/
├── data/
│   ├── raw/                             # Datos BRUTOS originales (inmutables, solo lectura)
│   │   ├── base_homi_2010_2025.csv
│   │   ├── cartografia/                 # Shapefile cantonal oficial INEC (nxcantones.shp)
│   │   └── variables_adicionales/       # 3 libros Excel institucionales de Fase 6A (INEC y BCE)
│   ├── interim/                         # Checkpoints intermedios por fase (Parquet)
│   └── processed/                       # Entregables FINALES verificados
│       ├── homi_Final_Continental_Etiquetado.csv
│       ├── homi_final.parquet
│       ├── homi_final.gpkg
│       ├── homi_galapagos_referencia.parquet
│       └── fase6a/                      # 6 artefactos de Fase 6A (5 Parquet + 1 GeoPackage EPSG:32717)
├── src/
│   ├── ingesta/                         # Carga inicial (Fase 1) y configuración centralizada (config.py)
│   ├── limpieza/                        # Normalización textual (Fase 2) y filtros temporal/insular (Fase 3)
│   ├── validacion_geo/                  # Cartografía, sjoin, reparación decimal, insular y ensamble (Fase 4)
│   ├── exportacion/                     # Selección de 21 columnas, tipado y exportación multiformato (Fase 5)
│   ├── reportes/                        # Auditorías de caracteres, conteos y métricas del pipeline
│   ├── visualizacion/                   # Mapas diagnósticos continental y Galápagos a 300 DPI (Fase 5)
│   ├── eda_espaciotemporal/             # Fase 6A: auditoría, unidades espaciales, exógenas y orquestador CLI
│   │   ├── auditar_exogenas.py
│   │   ├── unidades_espaciales.py
│   │   ├── series_exogenas.py
│   │   └── ejecutar_fase6a.py
│   └── utils/                           # Funciones transversales reutilizables (texto.py)
├── reports/
│   ├── auditoria_pipeline.json          # Auditoría estructurada (Fases 1-5)
│   ├── auditoria_pipeline.md            # Resumen ejecutivo Markdown (Fases 1-5)
│   ├── figuras/                         # Mapas diagnósticos continental y Galápagos (300 DPI)
│   └── eda/                             # Reportes Markdown deterministas de Fase 6A
├── notebooks/                           # Jupyter para exploración
├── tests/                               # Suite de pruebas unitarias e integración E2E (pytest)
├── R_legacy/                            # Código R original (referencia metodológica)
├── main.py                              # Orquestador raíz (menú interactivo + CLI Fases 1-5 y Fase 6A)
├── requirements.txt                     # Dependencias Python organizadas por fase
└── README.md                            # Documentación general y guía colaborativa de Git
```

## Fases del Pipeline

| Fase | Descripción | Estado |
|---|---|---|
| **1. Ingesta y Renombrado** | Lectura CSV (`base_homi_2010_2025.csv`) + renombrado de 21 columnas | ✅ |
| **2. Limpieza Textual** | `strip()` + `UPPER` + `unidecode` en 13 columnas + auditoría regex | ✅ |
| **3. Filtrado** | Ventana `anio_hecho <= 2024` y separación continental / Galápagos | ✅ |
| **4. Validación Geoespacial** | Homologación cantonal, `sjoin` punto-en-polígono, reparación decimal (4 escenarios) y ensamble | ✅ |
| **5. Exportación y Auditoría** | CSV, Parquet, GeoPackage, trazabilidad insular separada, auditoría contable y mapas 300 DPI | ✅ |
| **6A. Unidades Espaciales y Exógenas** | Auditoría Excel, población/tasas cantonales (`EPSG:32717`) y paneles mensuales IPC + REESS | ✅ |
| **6B. EDA Espacio-Temporal** | Análisis exploratorio estadístico, autocorrelación espacial y modelado (próxima fase) | ⬜ |

## Entregables Generados en las Fases 1–5

Al concluir la **Fase 5**, el pipeline consolida las **21 variables limpias** definidas en `docs/diccionario_datos.md` (sustituyendo las cadenas crudas `latitud`/`longitud` por las coordenadas numéricas reparadas `lat_num`/`lon_num`, descartando `ID_temp` y aplicando tipos óptimos `string`, `datetime64[ns]`, `Int64`, `float64` y `category`) y produce **8 artefactos verificables** (6 continentales + 2 de trazabilidad insular separada):

| Archivo Generado | Ruta | Propósito Técnico |
|---|---|---|
| **CSV Etiquetado** | `data/processed/homi_Final_Continental_Etiquetado.csv` | Tabla plana `UTF-8` (`index=False`, `38,565` filas × `21` columnas) para Excel, R, SPSS o Stata. |
| **Parquet Optimizado** | `data/processed/homi_final.parquet` | Almacenamiento columnar binario (`pyarrow` + `snappy`) con tipos preservados; insumo directo de Fase 6A. |
| **GeoPackage Espacial** | `data/processed/homi_final.gpkg` | Contenedor vectorial OGC en `EPSG:4326` (WGS84) listo para QGIS o ArcGIS. |
| **Auditoría JSON** | `reports/auditoria_pipeline.json` | Registro estructurado del ciclo de vida completo (`47,739` brutos → `38,566` continentales → `38,565` finales) y cuadre contable 100%. |
| **Resumen Ejecutivo MD** | `reports/auditoria_pipeline.md` | Ficha ejecutiva en Markdown lista para anexar al documento de tesis. |
| **Mapa Diagnóstico Continental** | `reports/figuras/mapa_diagnostico_continental.png` | Figura cartográfica desatendida (`Agg`) a `300 DPI` con cantones, bordes provinciales disueltos y eventos puntuales. |
| **Referencia Insular (Parquet)** | `data/processed/homi_galapagos_referencia.parquet` | Trazabilidad espacial separada de los `2` registros de Galápagos (no contaminan `homi_final.parquet`). |
| **Mapa Diagnóstico Galápagos** | `reports/figuras/mapa_diagnostico_galapagos.png` | Figura cartográfica dedicada del archipiélago (`ISABELA`, `SAN CRISTOBAL`, `SANTA CRUZ`) a `300 DPI`. |

---

## Fase 6A: Unidades Espaciales, Población, Tasas y Series Exógenas

La **Fase 6A** (`src/eda_espaciotemporal/`) construye la capa territorial métrica, las tasas de homicidios por cada 100,000 habitantes y los paneles mensuales de covariables macroeconómicas y laborales, validando todas las reglas de integridad en RAM antes de escribir archivos de forma atómica.

### Arquitectura de 3 etapas y orquestación en proceso

1. **Etapa 1 (opcional) — `auditar_exogenas.py`:** inspección de solo lectura (sonda ZIP/OOXML + streaming `openpyxl`) de `data/raw/variables_adicionales/` y generación de `reports/eda/auditoria_exogenas_raw.md`. En el orquestador aplica *fail-fast* selectivo (aborta si falla el catálogo INEC o alguno de los 3 Excel de Fase 6A; emite `[WARN]` no bloqueante si falla un archivo ajeno).
2. **Etapa 2 — `unidades_espaciales.py`:** cruza `Tabulado_cantonal_2010-2035_rev2024.xlsx`, `nxcantones.shp` y `data/processed/homi_final.parquet`; aplica las 6 homologaciones biyectivas de cantones del Excel, el puente La Concordia (`0808 -> 2302`), la disolución geométrica de las 3 ex-ZND (`9001`, `9003`, `9004`) y verifica 10 invariantes (incluyendo conservación exacta de `38,565` homicidios y cierre aditivo mensual vs. anual `<= 1e-9`).
3. **Etapa 3 — `series_exogenas.py`:** lee en streaming el IPC del BCE (`Cuadro`, base `JULIO 2025-JUNIO 2026=100`, con rezago desde `2009-01` para variaciones `2010-01`) y las 8 hojas requeridas del REESS INEC (`1_1_5`, `2_0_3`, `2_4_3`, `4_2_3`, `5_1_3`, `1_1_8`, `2_1_4`, `2_2_4`), construyendo paneles separados nacional (`180 × 30`) y provincial (`4,140 × 16`) para evitar pseudorreplicación.
4. **Orquestador — `ejecutar_fase6a.py`:** ejecuta las etapas en proceso con revisión *pre-flight*, propagación en cascada desde `--raw-exogenas-dir` y `--reports-dir`, *fail-fast* y liberación de RAM (`gc.collect()`) entre etapas.

### Insumos crudos requeridos (`data/raw/variables_adicionales/`)

| Fuente | Archivo Excel | Uso en Fase 6A |
|---|---|---|
| **INEC — Población cantonal** | `Tabulado_cantonal_2010-2035_rev2024.xlsx` | Denominadores poblacionales `2010–2035` (`221` cantones × `26` años). |
| **BCE — Inflación (IPC)** | `BCEData-4.2.1-202611302213.xlsx` | IPC general y de alimentos (`2009-01` a `2024-12`), variaciones y deflactor salarial. |
| **INEC — Empleo y Salarios (REESS)** | `Indicadores Laborales_Empleo_05_2026.xlsx` | Empleo registrado nacional/provincial, empleo juvenil (`18–29`), salarios y masa salarial. |

### Entregables generados en Fase 6A

| Artefacto | Ruta | Dimensiones / Esquema | Propósito Técnico |
|---|---|---|---|
| **Población cantonal** | `data/processed/fase6a/poblacion_cantonal_2010_2035.parquet` | `5,746` filas × `11` cols | Serie oficial `221` cantones × `26` años (`estimacion` `2010–2022`, `proyeccion` `2023–2035`). |
| **Tasas anuales cantonales** | `data/processed/fase6a/tasas_homicidios_cantonal_anual.parquet` | `3,270` filas × `13` cols | Panel continental balanceado `218` cantones × `15` años (`2010–2024`), llave `['dpa_canton', 'anio']`. |
| **Tasas mensuales cantonales** | `data/processed/fase6a/tasas_homicidios_cantonal_mensual.parquet` | `39,240` filas × `15` cols | Panel continental balanceado `218` cantones × `180` meses, tasa mensual no anualizada por 100k. |
| **Mapa cantonal continental** | `data/processed/fase6a/unidades_cantonales_continental.gpkg` | `218` polígonos × `3` cols | Capa `unidades_cantonales_continental` en `EPSG:32717` (ex-ZND disueltas, `100%` válidas). |
| **Panel nacional mensual** | `data/processed/fase6a/panel_nacional_mensual.parquet` | `180` filas × `30` cols | Homicidios, tasas, IPC general/alimentos, empleo sectorial/juvenil y salarios nominales/reales. |
| **Panel provincial mensual** | `data/processed/fase6a/panel_provincial_mensual.parquet` | `4,140` filas × `16` cols | `23` provincias continentales × `180` meses (homicidios, población, tasa y empleo privado/público). |
| **Reporte auditoría crudos** | `reports/eda/auditoria_exogenas_raw.md` | Markdown | Inventario estructural de libros `.xlsx` (se genera al activar `--incluir-auditoria` o `auditar_exogenas`). |
| **Reporte población y tasas** | `reports/eda/verificacion_poblacion_tasas.md` | Markdown determinista | Matriz `PASS/FAIL` de 10 invariantes, homologaciones, puente La Concordia y controles anuales. |
| **Reporte series exógenas** | `reports/eda/verificacion_series_exogenas.md` | Markdown determinista | Matriz `PASS/FAIL` de conciliaciones BCE/REESS, residuos provinciales y quiebre SSC 2010. |

### Tabla Completa de Banderas CLI (Orquestador Raíz y Fase 6A)

| Módulo / Comando | Bandera CLI | Tipo / Valores | Valor por defecto | Descripción |
|---|---|---|---|---|
| **`python main.py`** | *(sin argumentos)* | Interactivo | Menú `[0-5]` | Abre el menú interactivo para ejecutar TODO, Fases 1–5, Fase 6A o un módulo individual. |
| `main.py` | `--todo` | Flag booleano | `False` | Ejecuta el pipeline completo desde 0 (Fases 1–5 + Fase 6A). Mutuamente excluyente con `--fase` y `--modulo-fase6a`. |
| `main.py` | `--fase` | `{1-5, 6a}` | `None` | Ejecuta únicamente Fases 1–5 (`1-5`) o únicamente Fase 6A (`6a`). |
| `main.py` | `--modulo-fase6a` | `{auditar_exogenas, unidades_espaciales, series_exogenas}` | `None` | Ejecuta en proceso un módulo individual de Fase 6A con sus rutas por defecto. |
| `main.py` | `--incluir-auditoria` | Flag booleano | `False` | Incluye Etapa 1 (`auditar_exogenas`) antes de Fase 6A (solo válido con `--todo` o `--fase 6a`). |
| **`python -m src.eda_espaciotemporal.ejecutar_fase6a`** | `--incluir-auditoria` | Flag booleano | `False` | Activa Etapa 1 (`auditar_exogenas`) vía API pública antes de `unidades_espaciales` y `series_exogenas`. |
| `ejecutar_fase6a` | `--raw-exogenas-dir` | `Path` | `data/raw/variables_adicionales` | Carpeta base desde la cual se deducen en cascada los 3 libros Excel de Fase 6A. |
| `ejecutar_fase6a` | `--excel-poblacion-path` | `Path` | Derivado de `--raw-exogenas-dir` | Sobrescribe la ruta al Excel de población cantonal INEC (`Tabulado_cantonal_2010-2035_rev2024.xlsx`). |
| `ejecutar_fase6a` | `--excel-ipc-path` | `Path` | Derivado de `--raw-exogenas-dir` | Sobrescribe la ruta al Excel del IPC del BCE (`BCEData-4.2.1-202611302213.xlsx`). |
| `ejecutar_fase6a` | `--excel-reess-path` | `Path` | Derivado de `--raw-exogenas-dir` | Sobrescribe la ruta al Excel REESS del INEC (`Indicadores Laborales_Empleo_05_2026.xlsx`). |
| `ejecutar_fase6a` | `--homi-path` | `Path` | `data/processed/homi_final.parquet` | Ruta al Parquet consolidado de homicidios continentales (salida de Fase 5). |
| `ejecutar_fase6a` | `--shp-path` | `Path` | `data/raw/cartografia/nxcantones.shp` | Ruta al shapefile cantonal oficial INEC. |
| `ejecutar_fase6a` | `--output-dir` | `Path` | `data/processed/fase6a` | Directorio de salida para los 6 artefactos de datos de Fase 6A (encadena Etapa 2 → Etapa 3). |
| `ejecutar_fase6a` | `--reports-dir` | `Path` | `reports/eda` | Directorio de salida donde se escriben los reportes Markdown de Fase 6A. |
| **`python -m src.eda_espaciotemporal.auditar_exogenas`** | `--input-dir` | `Path` | `data/raw/variables_adicionales` | Carpeta con archivos Excel a inspeccionar en modo solo lectura. |
| `auditar_exogenas` | `--output` | `Path` | `reports/eda/auditoria_exogenas_raw.md` | Ruta del archivo Markdown de auditoría generado. |
| `auditar_exogenas` | `--glob` | `str` | `None` | Patrón `fnmatch` opcional sobre nombre o ruta relativa POSIX (ej. `'*Empleo*.xlsx'`). |
| **`python -m src.eda_espaciotemporal.unidades_espaciales`** | `--excel-path` | `Path` | `data/raw/variables_adicionales/Tabulado_cantonal_2010-2035_rev2024.xlsx` | Ruta al Excel oficial INEC de población cantonal `2010–2035`. |
| `unidades_espaciales` | `--homi-path` | `Path` | `data/processed/homi_final.parquet` | Ruta al Parquet de homicidios continentales de Fase 5. |
| `unidades_espaciales` | `--shp-path` | `Path` | `data/raw/cartografia/nxcantones.shp` | Ruta al shapefile cantonal oficial INEC (`nxcantones.shp`). |
| `unidades_espaciales` | `--output-dir` | `Path` | `data/processed/fase6a` | Directorio de salida para los 3 Parquet y el GeoPackage continental. |
| `unidades_espaciales` | `--report-path` | `Path` | `reports/eda/verificacion_poblacion_tasas.md` | Ruta del reporte Markdown determinista de verificación. |
| **`python -m src.eda_espaciotemporal.series_exogenas`** | `--excel-ipc-path` | `Path` | `data/raw/variables_adicionales/BCEData-4.2.1-202611302213.xlsx` | Ruta al Excel del BCE con el IPC mensual (hoja `Cuadro`). |
| `series_exogenas` | `--excel-reess-path` | `Path` | `data/raw/variables_adicionales/Indicadores Laborales_Empleo_05_2026.xlsx` | Ruta al Excel REESS del INEC (indicadores laborales y salariales). |
| `series_exogenas` | `--poblacion-path` | `Path` | `data/processed/fase6a/poblacion_cantonal_2010_2035.parquet` | Ruta al Parquet de población cantonal generado por `unidades_espaciales`. |
| `series_exogenas` | `--tasas-mensual-path` | `Path` | `data/processed/fase6a/tasas_homicidios_cantonal_mensual.parquet` | Ruta al Parquet de tasas mensuales cantonales generado por `unidades_espaciales`. |
| `series_exogenas` | `--output-dir` | `Path` | `data/processed/fase6a` | Directorio de salida para `panel_nacional_mensual.parquet` y `panel_provincial_mensual.parquet`. |
| `series_exogenas` | `--report-path` | `Path` | `reports/eda/verificacion_series_exogenas.md` | Ruta del reporte Markdown determinista de verificación de exógenas. |

### Ejemplos avanzados en PowerShell para Fase 6A

```powershell
# Corrida aislada en carpetas temporales sin sobrescribir data/processed/fase6a ni reports/eda
.\.venv\Scripts\python.exe -m src.eda_espaciotemporal.ejecutar_fase6a `
    --incluir-auditoria `
    --output-dir tmp_out_fase6a `
    --reports-dir tmp_reports_fase6a

# Auditar únicamente el archivo de empleo REESS
.\.venv\Scripts\python.exe -m src.eda_espaciotemporal.auditar_exogenas --glob "*Empleo*.xlsx"

# Consultar ayuda detallada de cualquier módulo
.\.venv\Scripts\python.exe -m src.eda_espaciotemporal.ejecutar_fase6a --help
.\.venv\Scripts\python.exe -m src.eda_espaciotemporal.unidades_espaciales --help
.\.venv\Scripts\python.exe -m src.eda_espaciotemporal.series_exogenas --help
```

---

## Guía Rápida de Trabajo Colaborativo con Git

Esta sección explica paso a paso —con vocabulario claro pero técnicamente preciso— cómo coordinar el desarrollo entre compañeros sobre este repositorio (`origin`).

### 1. Conceptos Técnicos Fundamentales (Para Entender Qué Hace Cada Comando)

Antes de ejecutar comandos de memoria, conviene tener claros seis conceptos de la arquitectura interna de Git:

- **Repositorio local vs. Repositorio remoto (`origin`):** Git es un sistema distribuido. Tu carpeta `D:\Tesis` contiene una copia completa del historial en `.git` (**repositorio local**). `origin` es el alias estándar que apunta a la URL del servidor en GitHub (**repositorio remoto**), donde el equipo sincroniza su trabajo.
- **Las tres áreas locales de Git:**
  1. **Directorio de trabajo (*Working Directory*):** Los archivos que ves y editas en VS Code.
  2. **Área de preparación (*Staging Area* o *Index*):** Zona intermedia donde seleccionas (con `git add`) qué archivos modificados formarán parte de la siguiente confirmación.
  3. **Historial de confirmaciones (*Repository / Commits*):** Cada `git commit` guarda una instantánea inmutable identificada por un código criptográfico único (hash SHA-1, ej. `a3f9c12`).
- **Rama (*Branch*) y puntero `HEAD`:** Técnicamente, una rama NO duplica carpetas; es simplemente un **puntero ligero y móvil** que apunta al último *commit* de una línea de desarrollo (por ejemplo, `main`, `develop`, `feat/fase5_1.0`). `HEAD` es el puntero especial que indica **en qué rama estás ubicado actualmente**.
- **Diferencia entre `git fetch` y `git pull`:**
  - `git fetch origin` consulta GitHub y descarga en segundo plano la información de ramas y *commits* nuevos (`origin/develop`, `origin/feat/...`), **pero NO modifica tus archivos abiertos**. Es 100% seguro ejecutarlo en cualquier momento.
  - `git pull` equivale internamente a ejecutar **`git fetch` + `git merge`**: descarga los cambios del servidor y los fusiona inmediatamente en la rama donde estés ubicado.

```mermaid
flowchart LR
    WD["1. Working Directory\n(Archivos editados en VS Code)"] -->|"git add"| ST["2. Staging Area\n(Cambios preparados)"]
    ST -->|"git commit -m '...'"| LC["3. Repositorio Local\n(Historial en tu PC)"]
    LC -->|"git push"| RM["4. Repositorio Remoto\n(origin en GitHub)"]
    RM -->|"git fetch + git merge\n(o git pull)"| LC
```

> **Nota sobre `git switch` vs. `git checkout`:** En versiones modernas de Git (2.23+), el antiguo comando sobrecargado `git checkout` se dividió para evitar confusiones: **`git switch`** se usa específicamente para cambiar o crear ramas, aunque `git checkout` sigue funcionando exactamente igual por compatibilidad. Abajo se muestran ambos cuando aplica.

---

### 2. Cómo Saber Dónde Estás y Ubicarte en la Rama `develop`

En nuestro flujo de trabajo (**Gitflow simplificado**), `main` contiene versiones estables cerradas y **`develop`** es la rama troncal de integración donde se unen los avances del equipo antes de pasar a producción.

```powershell
# 1. Revisar en qué rama estás actualmente y si tienes archivos modificados sin guardar
git status
# IMPORTANTE: Antes de cambiar de rama, asegúrate de no dejar cambios a medias sin confirmar
# (debe decir "working tree clean", o bien guárdalos primero con git commit).

# 2. Actualizar el catálogo de ramas remotas desde GitHub sin tocar tus archivos aún
git fetch origin

# 3. Listar todas las ramas locales y remotas (-a = --all)
#    La rama que tiene un asterisco (*) al inicio es donde apunta tu HEAD actual.
git branch -a

# 4. Ubicarte en la rama develop
git switch develop
# (Equivalente clásico: git checkout develop)

# 5. Descargar e integrar los últimos commits que existan en GitHub sobre develop
git pull origin develop
```

---

### 3. Cómo Crear una Nueva Rama de Trabajo y Subirla a GitHub (`origin`)

Nunca conviene programar funcionalidades nuevas directamente sobre `main` ni sobre `develop`. La práctica profesional consiste en ubicarse primero en `develop` actualizado (sección anterior) y desde ahí abrir una rama temática (`feat/...` para código nuevo, `docs/...` para documentación, `fix/...` para correcciones):

```powershell
# 1. Partir siempre desde develop actualizado
git switch develop
git pull origin develop

# 2. Crear la nueva rama local y ubicarte en ella en un solo paso
#    La bandera -c (--create) crea el puntero de rama a partir del commit actual de develop
#    y mueve HEAD hacia esa nueva rama.
git switch -c feat/nueva-funcionalidad
# (Equivalente clásico: git checkout -b feat/nueva-funcionalidad)

# 3. Realizar tus cambios en el código y verificar qué archivos cambiaron
git status

# 4. Pasar los archivos modificados al Área de Preparación (Staging Area)
#    Puedes agregar archivos específicos o usar "." para incluir todos los cambios respetando .gitignore
git add src/ tests/ README.md
# (O para preparar todos los cambios del directorio actual: git add .)

# 5. Registrar el commit en tu historial local con un mensaje descriptivo
git commit -m "feat: implementa exportacion geoespacial y auditoria del pipeline"

# 6. Subir (publicar) por primera vez tu nueva rama al servidor remoto (origin)
#    ¿Qué hace la bandera -u (--set-upstream)?
#    Vincula tu rama local 'feat/nueva-funcionalidad' con su homóloga remota
#    'origin/feat/nueva-funcionalidad'. Gracias a esto, en los siguientes envíos
#    dentro de esta misma rama te bastará escribir únicamente: git push
git push -u origin feat/nueva-funcionalidad
```

---

### 4. Cómo Hacer `merge` (Fusión de Ramas)

Un **`merge`** toma el historial de *commits* de una **rama origen** y lo integra dentro de la **rama destino donde estás ubicado actualmente (`HEAD`)**. Regla técnica fundamental: **primero te ubicas en la rama que va a RECIBIR los cambios, y desde ella ejecutas `git merge <rama-que-trae-los-cambios>`**.

Existen dos escenarios cotidianos al trabajar con tu compañero:

#### Escenario A: Integrar en `develop` una rama terminada (tuya o de tu compañero)
Supongamos que tu compañero (o tú) ya subió la rama `feat/trabajo-companero` a GitHub y desean incorporarla oficialmente a `develop`:

```powershell
# 1. Traer de GitHub todas las referencias recientes de todas las ramas
git fetch origin

# 2. Ubicarse en la rama receptora (develop) y asegurarse de tenerla al día
git switch develop
git pull origin develop

# 3. Fusionar la rama de trabajo dentro de develop
#    --no-ff (opcional recomendado) conserva explícitamente en el historial gráfico
#    que esos commits provinieron de una rama de funcionalidad.
git merge origin/feat/trabajo-companero

# 4. Ejecutar las pruebas automatizadas para confirmar que la unión no rompió nada
python -m pytest tests/ -q

# 5. Subir la rama develop ya actualizada a GitHub para que quede disponible para todos
git push origin develop
```

> **Alternativa recomendada en GitHub (Pull Request):** También pueden hacer este mismo *merge* desde la interfaz web de GitHub abriendo un **Pull Request** con base `develop` ← compare `feat/trabajo-companero`. Permite revisar línea por línea los cambios antes de fusionar.

#### Escenario B: Actualizar TU rama en curso con lo nuevo que tu compañero ya subió a `develop` (u otra rama)
Supongamos que estás trabajando en tu rama `feat/mi-avance`, pero tu compañero acaba de actualizar `develop` (o subió avances en `origin/docs/comentarios`) y necesitas traer esos cambios hacia tu rama actual para no trabajar sobre código viejo:

```powershell
# 1. Confirmar (commit) tus propios cambios locales antes de fusionar nada
git status
git add .
git commit -m "wip: guarda avance local antes de sincronizar con develop"

# 2. Descargar las novedades del servidor remoto
git fetch origin

# 3. Asegurarte de estar ubicado en TU rama (la que va a recibir la actualización)
git switch feat/mi-avance

# 4. Fusionar los nuevos commits de develop remoto hacia tu rama actual
git merge origin/develop
# (Si quisieras traer cambios directamente desde otra rama específica de tu compañero,
#  usarías: git merge origin/nombre-rama-companero)

# 5. Subir tu rama ya sincronizada a GitHub
git push
```

#### ¿Qué ocurre si aparece un Conflicto de Fusión (*Merge Conflict*)?
Si tú y tu compañero modificaron **exactamente las mismas líneas del mismo archivo**, Git no decide arbitrariamente cuál conservar; pausa el *merge* y marca el archivo con delimitadores estándar:
- Entre `<<<<<<< HEAD` y `=======` verás lo que tenías en tu rama actual.
- Entre `=======` y `>>>>>>> origin/develop` verás lo que viene de la otra rama.

**Cómo resolverlo limpiamente en VS Code:**
1. Abre el archivo marcado en conflicto; VS Code mostrará botones de ayuda (*Accept Current Change*, *Accept Incoming Change*, *Accept Both Changes*) o puedes editar el código manualmente dejando la versión correcta y borrando las líneas `<<<<<<<`, `=======`, `>>>>>>>`.
2. Marca el conflicto como resuelto agregando el archivo al *staging*: `git add ruta/del/archivo.py`.
3. Cierra la fusión ejecutando: `git commit` (Git propondrá automáticamente el mensaje de cierre del *merge*) y luego `git push`.
*(Si en algún momento te equivocas durante un conflicto y quieres cancelar la fusión para volver exactamente a como estabas un segundo antes, ejecuta: `git merge --abort`).*

---

### 5. Cómo Actualiza tu Compañero su Computadora para Tener Todo al Día

Cuando tú terminas de subir cambios a GitHub (`git push`), tu compañero NO los recibe automáticamente hasta que sincroniza su repositorio local. Tiene dos casos posibles:

#### Caso 1: Tú actualizaste `develop` (o una rama que él ya tenía descargada antes)
Tu compañero debe ejecutar en su terminal:

```powershell
# 1. Ubicarse en develop (cuidando no tener cambios sin confirmar que choquen)
git switch develop

# 2. Descargar y fusionar los nuevos commits desde GitHub
git pull origin develop

# 3. (Solo si se agregó alguna librería nueva en requirements.txt)
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

#### Caso 2: Tú creaste y subiste una rama NUEVA que él todavía NO tiene en su PC
Por ejemplo, tú acabas de hacer `git push -u origin feat/fase5_1.0`. Si tu compañero intenta hacer `git switch feat/fase5_1.0` de inmediato, Git le dirá que no la conoce porque su repositorio local aún no ha consultado al servidor. Debe hacer lo siguiente:

```powershell
# 1. Consultar a GitHub para descargar la lista e historial de ramas nuevas
git fetch origin

# 2. Verificar que ahora sí aparece como 'remotes/origin/feat/fase5_1.0'
git branch -a

# 3. Crear la rama local vinculada automáticamente a la remota y ubicarse en ella
git switch feat/fase5_1.0
# Explicación técnica: al no existir 'feat/fase5_1.0' localmente pero sí existir
# exactamente una rama remota 'origin/feat/fase5_1.0', `git switch` crea la rama
# local con seguimiento (tracking) automático hacia origin.
# (Equivalente explícito tradicional: git checkout -b feat/fase5_1.0 origin/feat/fase5_1.0)

# 4. De ahí en adelante, cada vez que tú subas más commits a esa misma rama,
#    a tu compañero le bastará estar en ella y ejecutar:
git pull
```

---

### 6. Tabla de Comandos Rápidos de Diagnóstico Diario

| Comando | Qué hace técnicamente |
|---|---|
| `git status` | Muestra la rama actual (`HEAD`), archivos modificados en el *Working Directory* y archivos preparados en *Staging*. |
| `git branch -vv` | Lista tus ramas locales indicando el último *commit* y a qué rama remota (`origin/...`) está vinculada cada una, incluyendo si estás adelantado (`ahead`) o atrasado (`behind`). |
| `git fetch origin --prune` | Descarga novedades de GitHub y limpia (`--prune`) referencias locales a ramas remotas que ya fueron borradas en GitHub. |
| `git diff` | Muestra línea por línea (`+` verde / `-` rojo) qué cambiaste en tus archivos antes de hacer `git add`. |
| `git log --oneline --graph --all -n 12` | Dibuja en consola el árbol compacto de los últimos 12 *commits* y fusiones de todas las ramas. |

---

## Origen de Datos

- **Fuente**: Base de datos proporcinadas por el docente de homicidios en Ecuador
- **Periodo**: 2010-2025 (filtrado a 2024 para análisis)
- **Formato original**: RDS/CSV con 21 columnas codificadas
- **Registros**: ~40,000 casos de homicidios en Ecuador


## Extenciones recomendadas
Vizualizacion de los archibos tipo parquet: Parquet Visualizer - lucien-martijin

Para la vizualizacion de archibos .md: Markdown Preview Mermaid Support - bierner. (Ctrl + Shift + V)


