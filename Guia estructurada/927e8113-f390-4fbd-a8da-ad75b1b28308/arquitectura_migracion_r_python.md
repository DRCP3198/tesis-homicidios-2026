# 🏗️ Arquitectura Maestra del Proyecto: Preprocesamiento Espacial y Series Temporales Multivariantes (Homicidios Ecuador 2010–2024)

> [!IMPORTANT]
> Este documento es la **guía maestra viva** del proyecto de tesis. Refleja fielmente el estado real verificado del código tras completar y auditar las **Fases 1 a 5** (migración completa desde R a Python 3.13 + mejoras metodológicas, jurídicas y topológicas), y define la hoja de ruta técnica y de buenas prácticas para la **Fase 6 (Series Temporales Multivariantes)**.

---

## 0. Estado Actual del Proyecto (Resumen Ejecutivo)

| Fase | Nombre | Equivalencia R Original | Estado | Cobertura / Resultado Verificado |
|---|---|---|---|---|
| **Fase 1** | Ingesta, Configuración y Renombrado | Fases R 1–3 (líneas 1–77) | ✅ Completada | `47,739` registros brutos cargados (`21` columnas renombradas) |
| **Fase 2** | Limpieza Textual y Homologación Toponímica | Fase R 3 (líneas 81–130, 153–186) | ✅ Completada | `13` columnas normalizadas + `226` cantones homologados por `(provincia, canton)` |
| **Fase 3** | Filtrado Temporal, Exclusión Insular y Auditoría | Fases R 3–4 (líneas 132–150, 190–203) | ✅ Completada | `38,566` continentales `2010–2024` (`9,171` >2024; `2` Galápagos) |
| **Fase 4** | Validación Geoespacial, Reparación y Ensamblaje | Fases R 5–9 (líneas 206–484) | ✅ Completada | `38,535` validados 1ra pasada (`99.92%`) + `30` limbo + `1` descartado `(0,0)` → `38,565` finales (`99.9974%`) |
| **Fase 5** | Etiquetado Final, Exportación, Auditoría y Mapa | Fases R 10–13 (líneas 486–627) | ✅ Completada | CSV UTF-8, Parquet Snappy, GeoPackage `EPSG:4326`, Auditoría JSON/MD, Mapa 300 DPI y `113` tests aprobados |
| **Fase 6** | **Series Temporales Multivariantes** | *(Etapa nueva de tesis)* | 🟣 Siguiente etapa | Diseño de panel multivariante, selección de exógenas, evaluación y modelado comparativo |

---

## 1. Análisis del Código R Original y Evolución en Python

### 1.1 Flujo Lógico Original en R (13 Fases migradas)

```mermaid
flowchart TD
    F1["FASE 1\nEntorno y Librerías"] --> F2["FASE 2\nConfiguración de Rutas"]
    F2 --> F3["FASE 3\nCarga RDS + Renombrado\n+ Normalización Texto"]
    F3 --> F4["FASE 4\nAuditoría: Conteos\n+ Filtro <=2024\n+ Exclusión Galápagos"]
    F4 --> F5["FASE 5\nCarga Shapefile Cantonal\n+ Homologación Mapa"]
    F5 --> F6["FASE 6\nConversión Coordenadas\na Puntos Espaciales SF"]
    F6 --> F7["FASE 7\n1ra Auditoría Topológica\n¿Punto dentro de Cantón?"]
    F7 --> F8["FASE 8\nAlgoritmo Reparador\nde Dígitos Decimales\n(4 escenarios)"]
    F8 --> F9["FASE 9\nEnsamblaje Base\nGeorreferenciada Final"]
    F9 --> F10["FASE 10\nExportación:\nCSV + SHP + RDS"]
    F10 --> F11["FASE 11\nReporte Estadístico\nde Control"]
    F11 --> F12["FASE 12\nVisualización\nCartográfica Diagnóstica"]
    F12 --> F13["FASE 13\nEtiquetado Final Maestro\n+ Exportación Definitiva"]

    style F3 fill:#fce4ec
    style F7 fill:#e8f5e9
    style F8 fill:#fff3e0
    style F13 fill:#e3f2fd
```

### 1.2 Tabla de Equivalencias Implementadas R → Python

| Concepto R | Función R | Implementación Real en Python | Librería / Módulo |
|---|---|---|---|
| **Pipe `%>%`** | `dplyr::pipe` | Encadenamiento de métodos y asignaciones explícitas por etapa | `pandas` nativo |
| **Lectura de fuente** | `readRDS()` / `read.csv()` | `pd.read_csv(dtype=str, encoding="utf-8", na_values=...)` | `pandas` (`cargar_datos.py`) |
| **Renombrar columnas** | `rename()` | `df.rename(columns=MAPEO_COLUMNAS)` | `pandas` (`cargar_datos.py`) |
| **Filtrar filas** | `filter()` | `df.query("anio_hecho <= @anio_limite")` y máscaras booleanas `~isin()` | `pandas` (`filtros.py`) |
| **Limpiar texto** | `iconv(str_to_upper(str_trim()))` | `strip()` → `upper()` → `unidecode()` encapsulado en `normalizar_columna()` | `unidecode` (`utils/texto.py`) |
| **Eliminar NA** | `drop_na()` | `df.dropna(subset=[...])` | `pandas` |
| **Seleccionar columnas** | `dplyr::select()` | `df[columnas_origen].rename(columns=MAPEO_COORDENADAS_FINALES)` | `pandas` (`exportador.py`) |
| **Concatenar filas** | `rbind()` | `pd.concat(partes_no_vacias, ignore_index=True)` | `pandas` (`ensamblaje.py`) |
| **Regex buscar / reemplazar** | `grepl()` / `gsub()` | `.str.contains(..., regex=True)` / `.str.replace(...)` / `re.compile()` | `pandas` / `re` |
| **Subcadenas** | `str_sub(x, start, end)` | Slicing vectorizado `.str[0]`, `.str[1:]` | `pandas` (`reparacion.py`) |
| **Conversión numérica** | `as.numeric()` | `pd.to_numeric(..., errors="coerce")` | `pandas` |
| **Lectura Shapefile** | `sf::read_sf()` | `gpd.read_file()` | `geopandas` (`cartografia.py`) |
| **Transformar CRS** | `st_transform(crs=4326)` | `mapa.to_crs(epsg=4326)` | `geopandas` / `pyproj` |
| **Reparar geometrías** | `st_make_valid()` | `mapa.geometry = mapa.make_valid()` | `geopandas` / `shapely` |
| **Crear puntos SF** | `st_as_sf(coords=c("x","y"))` | `gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(lon, lat), crs="EPSG:4326")` | `geopandas` (`geometrias.py`) |
| **Intersección espacial** | Bucle `for` + `st_intersects()` | Un único `gpd.sjoin(..., predicate="intersects")` con índice R-tree | `geopandas` (`geometrias.py`, `reparacion.py`) |
| **Disolver provincias** | `group_by(DPA_DESPRO) %>% summarize()` | `mapa.dissolve(by="DPA_DESPRO", as_index=False)` | `geopandas` (`mapa_diagnostico.py`) |
| **Persistencia binaria** | `saveRDS()` / `readRDS()` | `df.to_parquet(..., engine="pyarrow", compression="snappy")` | `pyarrow` (`exportador.py`) |
| **Exportación espacial** | `st_write(..., ".shp")` | `gdf.to_file(..., driver="GPKG", layer="homicidios_continental_2010_2024")` | `geopandas` (`exportador.py`) |
| **Mapa con jitter** | `ggplot() + geom_sf() + geom_jitter()` | `matplotlib.use("Agg")` + `GeoDataFrame.plot()` + `np.random.default_rng(42)` | `matplotlib` / `numpy` (`mapa_diagnostico.py`) |

### 1.3 Decisión de Formato de Ingesta

> [!NOTE]
> Aunque el origen histórico fue `base_homi_2010_2025_original.rds`, el pipeline en Python ingesta `data/raw/base_homi_2010_2025.csv` (copia verificada por SHA-256 de `base_homi_2010_2025_excel_original.csv`), eliminando la dependencia de `pyreadr`. En la **Fase 1** se lee **todo como texto (`dtype=str`)** para evitar que Pandas altere silenciosamente coordenadas corruptas sin punto decimal (por ejemplo, convirtiendo `"214589"` en `214589.0` antes de la auditoría de formato). El tipado estricto se aplica de forma controlada en las Fases 3, 4 y 5.

### 1.4 Esquema Consolidado del Dataset Final (21 Variables — Verificado en Fase 5)

Orden exacto definido por `COLUMNAS_FINALES_21` en `src/ingesta/config.py` y verificado en `reports/auditoria_pipeline.json`:

| # | Columna Original | Nombre Final | `dtype` Final (Parquet) | Rol Analítico / Notas Técnicas |
|---:|---|---|---|---|
| 1 | `X2` | `codigo_caso` | `string` | Identificador policial único (alta cardinalidad; no categórica) |
| 2 | `X4` | `tipo_delito` | `category` | Tipificación legal (`HOMICIDIO`, `ASESINATO`, `SICARIATO`, `FEMICIDIO`, etc.) |
| 3 | `X33` | `fecha_hecho` | `datetime64[ns]` | Fecha exacta del evento (`2010-01-01` a `2024-12-31`), llave temporal base para Fase 6 |
| 4 | `anio` | `anio_hecho` | `Int64` | Entero nulable (`2010`–`2024`) |
| 5 | `mes` | `mes_hecho` | `category` | Mes normalizado (`ENERO`–`DICIEMBRE`) |
| 6 | `dia` | `dia_semana` | `category` | Día de la semana normalizado (`LUNES`–`DOMINGO`) |
| 7 | `rangoh` | `hora_aproximada` | `float64` | Hora decimal aproximada del hecho (ej. `19.5` = 19h30) |
| 8 | `DPA_DESPRO` | `provincia` | `category` | `23` provincias continentales homologadas (sin Galápagos; ex-ZND integradas) |
| 9 | `X133` | `canton` | `category` | `211` cantones oficiales INEC homologados y validados topológicamente |
| 10 | `X23` | `zona_tipo` | `category` | Clasificación territorial (`URBANO`, `RURAL`, `SD`) |
| 11 | `X28` | `lugar_especifico` | `category` | Escenario físico de la agresión (`VIA PUBLICA`, `HOGAR`, etc.) |
| 12 | `X35` | `tipo_arma` | `category` | Instrumento del deceso (`FUEGO`, `BLANCA`, `OTRAS`, etc.) |
| 13 | `X39` | `motivacion_detalle` | `category` | Motivación o contexto macro (`DELINCUENCIA COMUN`, `VIOLENCIA COMUNITARIA`, etc.) |
| 14 | `X40` | `causa_especifica` | `category` | Detalle fáctico del móvil (`RINAS`, `ROBO A PERSONAS`, etc.) |
| 15 | `X45` | `edad_victima` | `float64` | Edad en años (admite decimales en lactantes y `NaN`) |
| 16 | `X47` | `sexo_victima` | `category` | Sexo biológico registrado (`HOMBRE`, `MUJER`, `SD`) |
| 17 | `X53` | `nacionalidad_victima` | `category` | País de origen normalizado |
| 18 | `X21` → `lat_num` | `latitud` | `float64` | Coordenada Y validada/reparada en WGS84 (`EPSG:4326`) |
| 19 | `X22` → `lon_num` | `longitud` | `float64` | Coordenada X validada/reparada en WGS84 (`EPSG:4326`) |
| 20 | `X208` | `AUX_HORA_SISTEMA` | `Int64` | Campo de auditoría horaria (`0`–`23`) |
| 21 | `X209` | `AUX_MINUTO_SISTEMA` | `Int64` | Campo de auditoría de minutos (`0`–`59`) |

---

## 2. Arquitectura y Estructura Real del Proyecto

### 2.1 Estructura de Carpetas Verificada (Fases 1 a 5 + Proyección Fase 6)

```text
tesis-homicidios-2026/
├── data/                                    # ── DATOS (Inmutables vs. Intermedios vs. Finales)
│   ├── raw/                                 #    Insumos originales (solo lectura, inmutables)
│   │   ├── base_homi_2010_2025.csv          #    CSV fuente original (47,739 filas, 9.33 MB)
│   │   └── cartografia/                     #    Shapefiles DPA del INEC
│   │       ├── nxcantones.*                 #    Polígonos cantonales (principal, 17.25 MB)
│   │       ├── nxprovincias.*               #    Polígonos provinciales
│   │       └── nxparroquias.*               #    Polígonos parroquiales
│   ├── interim/                             #    Checkpoints intermedios por fase (Apache Parquet)
│   │   ├── homi_renombrado.parquet          #    Salida Fase 1 (47,739 filas)
│   │   ├── homi_normalizado.parquet         #    Salida Fase 2 (47,739 filas)
│   │   ├── homi_filtrado_2024.parquet       #    Salida Fase 3 continental (38,566 filas)
│   │   ├── homi_insular_excluido.parquet    #    Trazabilidad Fase 3 Galápagos (2 filas)
│   │   └── geo_correctos.parquet            #    Salida Fase 4.4 — 1ra auditoría (38,535 filas)
│   └── processed/                           #    Entregables consolidados (Fases 4 y 5)
│       ├── homi_georreferenciado.parquet    #    Salida Fase 4 ensamblada (38,565 filas × 24 cols)
│       ├── homi_Final_Continental_Etiquetado.csv  # Salida 5.2 — CSV UTF-8 (6.46 MB)
│       ├── homi_final.parquet               #    Salida 5.3 — Parquet Snappy tipado (1.25 MB) ← Entrada Fase 6
│       └── homi_final.gpkg                  #    Salida 5.4 — GeoPackage OGC EPSG:4326 (10.10 MB)
│
├── src/                                     # ── CÓDIGO FUENTE MODULAR
│   ├── __init__.py
│   ├── ingesta/                             #    Fase 1: Configuración centralizada e ingesta
│   │   ├── __init__.py
│   │   ├── config.py                        #    Rutas Path, mapeos, ZND, esquema 21 columnas
│   │   └── cargar_datos.py                  #    Lectura CSV como str, renombrado y Parquet
│   ├── limpieza/                            #    Fases 2 y 3: Texto, homologación y filtros
│   │   ├── __init__.py
│   │   ├── normalizar_texto.py              #    Normalización 13 cols + homologación (prov, canton)
│   │   └── filtros.py                       #    Casteo año, <=2024 y separación Galápagos
│   ├── validacion_geo/                      #    Fase 4: Pipeline geoespacial completo
│   │   ├── __init__.py
│   │   ├── cartografia.py                   #    Lectura SHP, CRS 4326, Ð→N y homologación ex-ZND
│   │   ├── geometrias.py                    #    Puntos, corrección Point-in-Polygon, sjoin y limbo
│   │   ├── reparacion.py                    #    Algoritmo reparador 4 escenarios + auditoría descartes
│   │   └── ensamblaje.py                    #    Concatenación, limpieza auxiliares y reporte geo
│   ├── exportacion/                         #    Fase 5 (Pasos 5.1–5.4): Esquema y escritura
│   │   ├── __init__.py
│   │   └── exportador.py                    #    Selección 21 cols, dtypes y CSV/Parquet/GPKG
│   ├── reportes/                            #    Auditoría y trazabilidad (Fases 2, 3 y 5)
│   │   ├── __init__.py
│   │   ├── auditoria_caracteres.py          #    Verificación regex de tildes/eñes residuales
│   │   ├── reporte_control.py               #    Cuadre contable de Fase 3
│   │   └── metricas_pipeline.py             #    Auditoría integral Fases 1–5 (JSON + MD + consola)
│   ├── visualizacion/                       #    Fase 5 (Paso 5.6): Cartografía diagnóstica
│   │   ├── __init__.py
│   │   └── mapa_diagnostico.py              #    Mapa continental 300 DPI (backend Agg, micro-jitter)
│   ├── utils/                               #    Utilidades transversales
│   │   ├── __init__.py
│   │   └── texto.py                         #    normalizar_texto(), normalizar_columna(), regex
│   └── series_temporales/                   #    [PLANIFICADO — Fase 6] Series Temporales Multivariantes
│       ├── __init__.py
│       ├── construccion_panel.py            #    Agregación temporal + matriz endógena/covariables
│       ├── exogenas.py                      #    Integración, alineación y validación de exógenas
│       ├── diagnostico_multivariante.py     #    ADF/KPSS, quiebres, CCF, Granger, Johansen, VIF
│       ├── modelos.py                       #    Baselines, VARX/VECM, SARIMAX, ML y Deep Learning
│       └── evaluacion.py                    #    Walk-forward CV, MASE/RMSE/WAPE, Diebold-Mariano
│
├── reports/                                 # ── AUDITORÍAS Y FIGURAS DE TESIS
│   ├── auditoria_pipeline.json              #    Métricas estructuradas de ciclo de vida
│   ├── auditoria_pipeline.md                #    Resumen ejecutivo listo para el informe de tesis
│   ├── fase5_zonas_no_delimitadas.md        #    Sustento jurídico, normativo y espacial de Fase 4–5
│   └── figuras/
│       └── mapa_diagnostico_continental.png #    Mapa diagnóstico a 300 DPI
│
├── tests/                                   # ── BATERÍA AUTOMATIZADA (113 pruebas con pytest)
│   ├── __init__.py
│   ├── test_ingesta.py
│   ├── test_normalizar_texto.py
│   ├── test_filtros.py
│   ├── test_reparar_coordenadas.py
│   └── test_exportacion.py
│
├── docs/
│   └── diccionario_datos.md                 #    Diccionario de variables del proyecto
├── R_legacy/                                #    Script R original de referencia metodológica
├── Datos/                                   #    Respaldo del paquete original de RStudio/RDS
├── Guia estructurada/                       #    Documentación maestra de diseño por sesiones
├── main.py                                  #    Orquestador extremo a extremo (Fases 1 a 5)
├── requirements.txt                         #    Dependencias verificadas del entorno
├── .gitignore                               #    Reglas Git (incluye data/ para clonado directo)
└── README.md                                #    Guía técnica, uso y flujo colaborativo Git
```

### 2.2 Principios Arquitectónicos Aplicados

```mermaid
flowchart LR
    subgraph Principios["Principios de Diseño"]
        A["Inmutabilidad\nde Datos Brutos"]
        B["Modularidad y\nEjecución Autónoma"]
        C["Trazabilidad Contable\ny Sustento Jurídico"]
        D["Reproducibilidad\nDeterminista"]
    end

    A --> A1["data/raw/ solo se lee\nSalidas en interim/ y processed/"]
    B --> B1["Cada submódulo de Fase 5\npuede correr independiente\ncon python -m"]
    C --> C1["3 invariantes contables\n+ auditoria_pipeline.json/md\n+ leyes R.O.S. ex-ZND"]
    D --> D1["Python 3.13 (.venv)\n+ 113 tests pytest\n+ semillas fijas (seed=42)"]
```

1. **Inmutabilidad de `data/raw/`**: Ningún módulo altera los insumos brutos; todas las salidas se materializan en `data/interim/`, `data/processed/` o `reports/`.
2. **Desacoplamiento con carga perezosa (*lazy fallback*)**: `main.py` pasa DataFrames en RAM entre fases, pero `exportador.py`, `metricas_pipeline.py`, `mapa_diagnostico.py` y `ejecutar_exportacion_final()` pueden invocarse solos leyendo directamente los `.parquet` en disco.
3. **Cero umbrales arbitrarios (*no ad-hoc buffers*)**: En la auditoría geoespacial se mantiene el predicado topológico estricto (`intersects` a $0.0\text{ m}$); las correcciones aplicadas responden exclusivamente a errores objetivos de codificación, homologación normativa oficial (CONALI / Registro Oficial / SENPLADES) o intersección `Point-in-Polygon` determinista.
4. **Conservación contable verificable**: Toda corrida comprueba automáticamente 3 ecuaciones de balance entre `47,739` brutos → `38,566` continentales → `38,565` finales.
5. **Reproducibilidad inmediata tras `git clone`**: Todos los archivos en `data/` pesan menos de `31 MB` individualmente (muy por debajo del límite de `100 MB` de GitHub), por lo que `.gitignore` permite versionar `data/` para evitar errores `FileNotFoundError` al clonar el repositorio en otra máquina.

---

## 3. Configuración del Entorno Aislado (Python 3.13)

### 3.1 Creación y Activación en Windows (PowerShell)

```powershell
# 1. Crear el entorno virtual con Python 3.13 exacto
py -3.13 -m venv .venv
# (Si hubiera restricciones de enlaces simbólicos en Windows: py -3.13 -m venv .venv --copies)

# 2. Permitir ejecución de scripts solo en la ventana actual de PowerShell
Set-ExecutionPolicy Unrestricted -Scope Process

# 3. Activar el entorno virtual
.\.venv\Scripts\Activate.ps1

# 4. Instalar dependencias verificadas
python -m pip install -r requirements.txt
```

### 3.2 Dependencias Actuales (`requirements.txt` — Fases 1 a 5)

```txt
# ── CORE: Manipulación de Datos ──
pandas>=2.2,<3.0
pyarrow>=18.0

# ── GEOESPACIAL ──
geopandas>=1.0,<2.0
shapely>=2.0
pyproj>=3.7
fiona>=1.10

# ── LIMPIEZA DE TEXTO ──
unidecode>=1.3

# ── VISUALIZACIÓN ──
matplotlib>=3.9

# ── DESARROLLO Y PRUEBAS ──
pytest>=8.0
```

### 3.3 Dependencias Planificadas para la Fase 6 (Series Temporales Multivariantes)

Se incorporarán gradualmente en `requirements.txt` conforme se definan los modelos finales de la Fase 6:

```txt
# ── ECONOMETRÍA Y SERIES TEMPORALES MULTIVARIANTES (Base recomendada) ──
statsmodels>=0.14         # VAR, VARX, VECM, SARIMAX, ADF, KPSS, Granger, Johansen, Ljung-Box
scipy>=1.14               # Pruebas estadísticas, correlaciones cruzadas, transformaciones Box-Cox
scikit-learn>=1.5         # TimeSeriesSplit, escaladores sin leakage, métricas, baselines ML
seaborn>=0.13             # Matrices de correlación, mapas de calor y diagnósticos gráficos

# ── MODELOS NO LINEALES Y EXPLICABILIDAD (Si se adopta familia ML) ──
lightgbm>=4.5             # Gradient Boosting tabular con rezagos multivariantes y exógenas
xgboost>=2.1              # Alternativa boosting para comparación controlada
shap>=0.46                # Explicabilidad de contribución de covariables en el tiempo

# ── DEEP LEARNING / FRAMEWORKS MULTIVARIANTES (Opcional — solo si se usa panel global) ──
# darts>=0.31             # Interfaz unificada (VARIMA, LightGBM, TFT, N-BEATS, LSTM)
# ruptures>=1.1           # Detección formal de quiebres estructurales (PELT, Binseg)
```

### 3.4 Buenas Prácticas del Entorno y Git

| Práctica | Implementación Real en el Repositorio |
|---|---|
| **`.gitignore`** | Ignora `.venv/`, `__pycache__/`, `*.pyc`, `.ipynb_checkpoints/`, `.vscode/`, `.idea/`, `R_legacy/.RData`. Incluye `data/` para ejecución íntegra al clonar. |
| **Pruebas antes de fusionar** | Ejecutar `python -m pytest tests/ -v` (`113` tests unitarios y de integración) antes de hacer *merge* hacia `develop` o `main`. |
| **Ejecución modular** | `python main.py` corre Fases 1–5; los submódulos de Fase 5 soportan ejecución independiente vía `python -m src.<paquete>.<modulo>`. |
| **Sin ventanas bloqueantes** | Las visualizaciones usan `matplotlib.use("Agg")` para ejecución desatendida y compatible con `pytest`. |

---

## 4. Hoja de Ruta (Roadmap) y Registro de Implementación

### Vista General de Fases

```mermaid
flowchart LR
    P1["FASE 1 ✅\nIngesta y\nRenombrado"]
    P2["FASE 2 ✅\nLimpieza Textual\ny Homologación"]
    P3["FASE 3 ✅\nFiltrado y\nAuditoría"]
    P4["FASE 4 ✅\nValidación\nGeoespacial"]
    P5["FASE 5 ✅\nExportación,\nAuditoría y Mapa"]
    P6["FASE 6 🟣\nSeries Temporales\nMultivariantes"]

    P1 --> P2 --> P3 --> P4 --> P5 --> P6

    style P1 fill:#c8e6c9
    style P2 fill:#c8e6c9
    style P3 fill:#c8e6c9
    style P4 fill:#c8e6c9
    style P5 fill:#c8e6c9
    style P6 fill:#e1bee7
```

---

### ✅ FASE 1 — Ingesta, Configuración y Renombrado
**Corresponde a:** Fases R 1–3 (líneas 1–77)  
**Módulos implementados:** `src/ingesta/config.py`, `src/ingesta/cargar_datos.py`  
**Entregable:** `data/interim/homi_renombrado.parquet` (`47,739` filas × `21` columnas)

| Paso | Implementación Verificada |
|---|---|
| 1.1 | Configuración centralizada con `pathlib.Path` (`PROJECT_ROOT`, `DATA_DIR`, `RAW_DIR`, `INTERIM_DIR`, `PROCESSED_DIR`, `REPORTS_DIR`, `FIGURAS_DIR`). |
| 1.2 | Lectura de `data/raw/base_homi_2010_2025.csv` con `dtype=str`, `encoding="utf-8"` y `na_values=["", "NA", "N/A", "null", "NULL"]`. |
| 1.3 | Validación defensiva de las 21 claves en `MAPEO_COLUMNAS` (`ValueError` si falta alguna), renombrado y reordenamiento explícito. |
| 1.4 | Persistencia intermedia en `data/interim/homi_renombrado.parquet` (`pyarrow`). |

---

### ✅ FASE 2 — Limpieza Textual, Homologación Toponímica y Auditoría de Caracteres
**Corresponde a:** Fase R 3 (líneas 81–130, 153–186) + **Mejora metodológica sobre R**  
**Módulos implementados:** `src/utils/texto.py`, `src/limpieza/normalizar_texto.py`, `src/reportes/auditoria_caracteres.py`  
**Entregable:** `data/interim/homi_normalizado.parquet` (`47,739` filas)

| Paso | Implementación Verificada |
|---|---|
| 2.1 | Funciones puras `normalizar_texto()` y `normalizar_columna()` (`strip` → `upper` → `unidecode`, preservando `NaN`). |
| 2.2 | Normalización aplicada a las `13` columnas en `COLUMNAS_TEXTO_NORMALIZAR`. |
| **2.3 (Mejora)** | **`homologar_cantones_por_provincia()`**: homologación determinista por tupla `(provincia, canton)` en `MAPEO_HOMOLOGACION_CANTONES` (`226` filas corregidas): unifica `PUEBLO VIEJO` → `PUEBLOVIEJO`, `PUERTO FRANCISCO DE ORELLANA` → `ORELLANA`, desambigua `SAN MIGUEL DE SALCEDO` en `COTOPAXI` → `SALCEDO` frente a `BOLIVAR` → `SAN MIGUEL`, y homologa las etiquetas de las 3 antiguas Zonas No Delimitadas (`MANGA DEL CURA` → `EL CARMEN`, `LAS GOLONDRINAS` → `COTACACHI`, `EL PIEDRERO` → `LA TRONCAL`). |
| 2.4 | Auditoría regex `[áéíóúÁÉÍÓÚñÑüÜ]` mediante `auditar_caracteres_especiales()` (`ReporteAuditoria` con `limpio=True`, 0 caracteres residuales). |
| 2.5 | Persistencia en `data/interim/homi_normalizado.parquet`. |

---

### ✅ FASE 3 — Filtrado Temporal, Exclusión Insular y Auditoría de Control
**Corresponde a:** Fases R 3–4 (líneas 132–150, 190–203)  
**Módulos implementados:** `src/limpieza/filtros.py`, `src/reportes/reporte_control.py`  
**Entregables:** `data/interim/homi_filtrado_2024.parquet` (`38,566` filas) y `data/interim/homi_insular_excluido.parquet` (`2` filas)

| Paso | Implementación Verificada | Resultado Real |
|---|---|---|
| 3.1 | `convertir_anio_a_entero()`: `pd.to_numeric(errors="coerce")` + `dropna` + casteo a `Int64`. | `0` nulos en `anio_hecho` |
| 3.2 | `filtrar_anio()`: `df.query("anio_hecho <= @anio_limite")` (`ANIO_MAXIMO = 2024`). | `9,171` registros de `2025` excluidos |
| 3.3–3.4 | `excluir_galapagos()` y `guardar_insular()`: separa `CANTONES_GALAPAGOS` y respalda `homi_insular_excluido.parquet`. | `2` registros insulares separados |
| 3.5 | `imprimir_conteos()` (`ReporteControl`): comprueba balance exacto `0 + 9,171 + 2 + 38,566 == 47,739`. | `[OK]` Retención: `80.79%` |
| 3.6 | `guardar_intermedio_filtrado()`: guarda `homi_filtrado_2024.parquet`. | `38,566` registros continentales |

---

### ✅ FASE 4 — Validación Geoespacial Completa y Mejoras Topológicas
**Corresponde a:** Fases R 5–9 (líneas 206–484) + **Mejoras cartográficas y jurídicas documentadas en `reports/fase5_zonas_no_delimitadas.md`**  
**Módulos implementados:** `src/validacion_geo/cartografia.py`, `geometrias.py`, `reparacion.py`, `ensamblaje.py`  
**Entregables:** `data/interim/geo_correctos.parquet` (`38,535` filas) y `data/processed/homi_georreferenciado.parquet` (`38,565` filas)

| Paso | Módulo / Función | Implementación Verificada y Mejoras respecto a R |
|---|---|---|
| **4.1** | `cartografia.py` → `cargar_mapa_cantonal()` | Lee `nxcantones.shp` (`EPSG:32717`), reproyecta a `EPSG:4326` (WGS84) y repara polígonos con `make_valid()`. |
| **4.2a (Mejora)** | `reparar_codificacion_shapefile()` | Corrige el byte corrupto `Ð` (`U+00D0`) → `N` en `DPA_DESCAN` antes de `unidecode()`, evitando `"RUMIDAHUI"`/`"LOGRODO"` y recuperando **71 casos** en `RUMINAHUI` y `LOGRONO`. |
| **4.2b (Mejora)** | `homologar_zonas_no_delimitadas_shp()` | En lugar de eliminar las Zonas No Delimitadas como en R (que dejaba 3 huecos cartográficos), integra legalmente los 3 polígonos Código `90` a su jurisdicción vigente: `9003 MANGA DEL CURA` → `MANABI / EL CARMEN` (Ley R.O.S. 994, 2017), `9001 LAS GOLONDRINAS` → `IMBABURA / COTACACHI` (Ley R.O.S. 999, 2017) y `9004 EL PIEDRERO` → `CANAR / LA TRONCAL` (Acuerdo SENPLADES 557-2012). Solo se excluye `GALAPAGOS`. |
| **4.3** | `geometrias.py` → `crear_geodataframe_puntos()` | Preserva `latitud_original`/`longitud_original`, castea `lat_num`/`lon_num`, asigna `ID_temp = 1..N` y construye `Point(lon_num, lat_num)` en `EPSG:4326`. |
| **4.3b (Mejora)** | `corregir_jurisdiccion_por_ubicacion()` | Dos reglas deterministas `Point-in-Polygon` sin buffers arbitrarios: **(Regla 1)** desambigua `22` casos donde el digitador repitió `canton == provincia` (ej. `GUAYAS/GUAYAS` → cantón físico real) y **(Regla 2)** asigna la jurisdicción legal a `10` casos dentro de polígonos ex-ZND `9001`/`9004` digitados con cabeceras lejanas (`> 50 km`). |
| **4.4** | `auditar_punto_en_poligono()` | Un único `gpd.sjoin(how="left", predicate="intersects")` vectorizado (R-tree $O(n \log m)$) reemplaza el bucle `for` de R. Separa `geo_correctos` (`38,535`, `99.92%`) vs. `geo_corregir` (`31`). |
| **4.5** | `separar_por_formato()` | Divide `geo_corregir` por presencia de punto decimal en `latitud_original`: `30` casos en `limbo_formato_correcto` (clasificados explícitamente en **18 en zona marítima/estuarina/fluvial** + **12 en linderos terrestres intercantonales**) y `1` candidato sin punto decimal (`geo_corregir_decimales`). |
| **4.6** | `reparacion.py` → `reparar_coordenadas_corruptas()` | Ejecuta los 4 escenarios puros (`X.XXX`, `0.XXX`, `-X.XXX`, `-0.XXX`) validando cada uno con `validar_reconstruccion_sjoin()`. Imprime auditoría explícita de exclusiones (`imprimir_detalle_no_reparados()`: `1` caso irrecuperable en origen `(0, 0)`, `codigo_caso = 96547`). |
| **4.7–4.8** | `ensamblaje.py` | Concatena correctos + rescatados + limbo, elimina 12 columnas auxiliares, valida `dropna(lat_num, lon_num)` y persiste `geo_correctos.parquet` y `homi_georreferenciado.parquet`. |

> [!TIP]
> **Impacto cuantificado de las mejoras metodológicas en Fases 2 y 4:** La precisión topológica en la primera auditoría pasó de `98.96%` (`38,166`) a **`99.92%` (`38,535`)**, reduciendo el limbo en un **`92.5%`** (de `399` a solo `30` casos físicamente explicados) y depurando los cantones de `220` etiquetas heterogéneas a **`211` cantones oficiales INEC** en `23` provincias continentales.

---

### ✅ FASE 5 — Etiquetado Final, Exportación Multiformato, Auditoría y Visualización
**Corresponde a:** Fases R 10–13 (líneas 486–627)  
**Módulos implementados:** `src/exportacion/exportador.py`, `src/reportes/metricas_pipeline.py`, `src/visualizacion/mapa_diagnostico.py`

| Paso | Módulo / Función | Artefacto Generado y Especificación |
|---|---|---|
| **5.1** | `exportador.py` → `seleccionar_y_estandarizar_columnas()` | Proyecta las 21 columnas en orden oficial, sustituye `latitud`/`longitud` crudas por `lat_num`/`lon_num`, descarta `ID_temp` y aplica tipado estricto (`string`, `datetime64[ns]`, `Int64`, `float64`, `category`). |
| **5.2** | `exportar_csv()` | `data/processed/homi_Final_Continental_Etiquetado.csv` (`UTF-8`, `index=False`, `6.46 MB`), con captura descriptiva de `PermissionError` si está abierto en Excel. |
| **5.3** | `exportar_parquet()` | `data/processed/homi_final.parquet` (`pyarrow` + `snappy`, `1.25 MB`, preserva todos los `dtypes` intactos para Fase 6). |
| **5.4** | `exportar_geopackage()` | `data/processed/homi_final.gpkg` (`OGC GeoPackage`, `10.10 MB`, capa `homicidios_continental_2010_2024`, `EPSG:4326`, sin truncamiento de 10 caracteres). |
| **5.5** | `metricas_pipeline.py` → `generar_auditoria_pipeline()` | Verifica 3 invariantes contables y persiste `reports/auditoria_pipeline.json` y `reports/auditoria_pipeline.md`. |
| **5.6** | `mapa_diagnostico.py` → `generar_mapa_diagnostico()` | Renderizado desatendido (`Agg`) a `300 DPI`: polígonos cantonales (`#E0E0E0`), bordes provinciales disueltos (`#616161`), eventos con micro-jitter determinista (`±0.0035°`, `seed=42`) sin mutar datos → `reports/figuras/mapa_diagnostico_continental.png`. |

**Cuadre contable auditado (Fases 1 a 5):**
- `47,739` brutos iniciales − `9,171` (>2024) − `2` (Galápagos) = **`38,566`** universo continental `2010–2024` (`80.79%`).
- `38,535` (1ra auditoría) + `0` (rescatados 4 escenarios) + `30` (limbo decimal retenido) + `1` (descartado irreversible `0,0`) = **`38,566`**.
- **Dataset final exportado:** **`38,565` registros × `21` columnas** | Efectividad de georreferenciación: **`99.9974%`** | **113/113 tests automatizados aprobados (`pytest`)**.

---

### 🟣 FASE 6 — Modelado de Series Temporales Multivariantes *(Siguiente Etapa — En Diseño)*

> [!NOTE]
> Esta etapa constituye el núcleo analítico de la tesis y parte directamente del artefacto tipado `data/processed/homi_final.parquet` (`38,565` eventos, `2010-01-01` a `2024-12-31`). Como aún no están cerrados de forma definitiva los modelos específicos ni el catálogo final de variables exógenas, esta sección establece **el marco metodológico, los criterios de decisión y recomendaciones de buenas prácticas** para ir afinando cada elección en las próximas sesiones.

```mermaid
flowchart TD
    IN["homi_final.parquet\n(38,565 eventos · 21 cols)"] --> S61["6.1 Granularidad Temporal\ny Unidad Territorial"]
    S61 --> S62["6.2 Matriz Multivariante\nEndógenas + Covariables Internas"]
    S62 --> S63["6.3 Selección e Integración\nde Variables Exógenas"]
    S63 --> S64["6.4 Diagnóstico Multivariante\nSTL, Quiebres, ADF/KPSS,\nGranger, Johansen, VIF"]
    S64 --> S65["6.5 Selección y Entrenamiento\nde Familias de Modelos\n(Baselines → Econométricos → ML/DL)"]
    S65 --> S66["6.6 Validación Walk-Forward,\nMétricas, Residuos y Selección Final"]
```

#### 6.1 Definición de Granularidad Temporal y Unidad Espacial

Antes de elegir modelos o exógenas, debe fijarse la estructura del panel/matriz de series:

| Dimensión | Opciones | Recomendación Inicial (Buenas Prácticas) |
|---|---|---|
| **Frecuencia temporal** | Mensual (`MS`, $T = 180$ periodos), Semanal (`W`, $T \approx 782$), Trimestral (`QS`, $T = 60$) | **Mensual (`MS`) como eje principal**: ofrece 15 años completos (`180` pasos), estacionalidad anual limpia ($s = 12$), buena señal-ruido y compatibilidad directa con indicadores macroeconómicos mensuales (IPC, IDEAC, empleo). Usar **Semanal (`W`)** solo en provincias de alta incidencia (ej. Guayas, Manabí, Pichincha, Los Ríos, Esmeraldas) o en modelos globales de ML/DL. |
| **Unidad espacial** | Nacional, Provincial (`23`), Zonas SENPLADES (`7`–`9`), Cantonal (`211`) | **Evitar modelar los 211 cantones por separado de entrada** (alta proporción de ceros e intermitencia). Recomendación: **(a)** Serie multivariante por **regiones o provincias principales** (ej. Top provincias que concentran >75–80% de homicidios + resto agrupado), o **(b)** **Panel provincial/zonal** para capturar dinámicas territoriales y efecto contagio sin explosión de parámetros. |
| **Variable objetivo ($Y_t$)** | Conteo absoluto de homicidios vs. **Tasa por 100,000 habitantes** | Reportar conteos en el EDA, pero **evaluar modelar la tasa por 100,000 hab.** (usando proyecciones poblacionales del INEC) o incorporar la población como variable de exposición/*offset*, para que las comparaciones entre provincias sean estadísticamente justas. |

#### 6.2 Construcción de la Matriz Multivariante (Endógenas y Covariables Internas)

A partir de las 21 columnas limpias de `homi_final.parquet`, existen dos formas complementarias de construir un sistema **multivariante**:

1. **Sistema Endógeno Multivariante ($Y_t = [y_{1,t}, y_{2,t}, \dots, y_{k,t}]^\top$):**
   - Múltiples series de homicidios que coevolucionan y se retroalimentan en el tiempo: por ejemplo, homicidios por provincia/región (ej. Guayas, Manabí, Esmeraldas, Los Ríos, Pichincha, El Oro) o desagregados por naturaleza del delito (`tipo_delito` o `tipo_arma`: arma de fuego vs. otras armas).
2. **Covariables Dinámicas Derivadas del Propio Dataset *(siempre rezagadas $t-1, \dots, t-p$ para evitar data leakage)*:**
   - **Proporción de uso de arma de fuego** (`tipo_arma == "FUEGO"`): indicador temprano de escalada del crimen organizado.
   - **Proporción por tipificación/móvil** (`tipo_delito == "SICARIATO"` / `ASESINATO`, `motivacion_detalle`).
   - **Proporción urbana vs. rural** (`zona_tipo`) y **proporción en vía pública** (`lugar_especifico`).
   - **Perfil demográfico y horario**: mediana de `edad_victima`, proporción por `sexo_victima`, proporción de eventos en horario nocturno (`hora_aproximada`).
   - **Rezagos espaciales ($W y_{t-1}$)**: homicidios en provincias vecinas (matriz de contigüidad construida directamente desde `nxcantones.shp` disuelto a provincias) para capturar desplazamiento o contagio espacial del delito.

> [!WARNING]
> **Regla crítica contra fuga de información (*Data Leakage*):** Ninguna variable derivada de los homicidios ocurridos en el mes $t$ (como `% arma de fuego en el mes t`) puede usarse de forma **contemporánea** para predecir el total de homicidios del mismo mes $t$. Toda covariable derivada del propio fenómeno debe entrar estrictamente **rezagada** ($t-1, t-2, \dots, t-p$) o modelarse conjuntamente como variable **endógena** dentro de un sistema vectorial (`VAR`/`VECM`).

#### 6.3 Elección de Variables Exógenas ($X_t$): Criterios y Catálogo Recomendado

Aún por definir en detalle en la siguiente fase. Como buena práctica metodológica, toda variable exógena candidata debe pasar **5 filtros de selección** antes de entrar al modelo:

1. **Sustento teórico criminológico/econométrico**: relación causal plausible con la dinámica homicida (no correlación espuria).
2. **Alineación temporal 2010–2024**: misma frecuencia (mensual o desagregación metodológicamente justificada) y cobertura completa sin vacíos prolongados.
3. **Disponibilidad realista al momento del pronóstico**: en pronóstico multi-paso ($t+h$), las exógenas deben ser conocidas de antemano (ej. calendario) o entrar rezagadas ($X_{t-h}$), salvo escenarios contrafactuales.
4. **Control de multicolinealidad y parsimonia**: evaluar Factor de Inflación de la Varianza (**VIF < 5–10**) y reducir redundancia, especialmente crítico cuando $T = 180$ meses.
5. **Validación empírica fuera de muestra**: conservar únicamente exógenas que mejoren las métricas en validación *walk-forward* respecto al modelo sin exógenas.

**Catálogo recomendado de variables exógenas candidatas para Ecuador (2010–2024):**

| Categoría | Variables Candidatas | Fuente Oficial Sugerida | Prioridad Recomendada |
|---|---|---|---|
| **1. Calendario e Intervenciones Estructurales** | Componentes armónicos de estacionalidad ($\sin/\cos$), feriados largos, dummy pandemia/confinamiento COVID-19 (`2020–2021`), declaratorias de **Estados de Excepción** y **Conflicto Armado Interno (`ene-2024`)**, hitos de crisis carcelaria (`2021–2023`). | Registro Oficial / Calendario oficial Ecuador | **Alta (imprescindibles)** — explican cambios de régimen y son deterministas |
| **2. Macroeconómicas y Laborales** | Tasa de desempleo y empleo inadecuado, Índice de Actividad Económica Coyuntural (**IDEAC**), inflación mensual (**IPC**), pobreza por ingresos / pobreza multidimensional. | **BCE** (Banco Central del Ecuador) e **INEC** (ENEMDU) | **Alta / Media** — verificar frecuencia mensual vs. trimestral |
| **3. Demográficas y Territoriales** | Proyecciones poblacionales provinciales/cantonales (`2010–2024`), tasa de urbanización, densidad poblacional. | **INEC** (Proyecciones Censales) | **Alta** — clave para estandarizar tasas por 100,000 hab. |
| **4. Seguridad y Economías Ilícitas** | Incautaciones mensuales de drogas (toneladas), decomisos de armas de fuego, tasa de hacinamiento carcelario, operativos/pie de fuerza policial. | Ministerio del Interior / Policía Nacional / SNAI | **Alta (si existe serie pública continua 2010–2024)** |
| **5. Rezagos Espaciales (Endógena-Exógena territorial)** | Promedio ponderado de homicidios en provincias colindantes en $t-1$ ($W y_{t-1}$). | Generado internamente desde `nxcantones.shp` + `homi_final.parquet` | **Alta** — cero dependencia externa y alto valor espacial |

#### 6.4 Diagnóstico Estadístico Multivariante Obligatorio (Paso 6.4)

Antes de ajustar cualquier modelo, se debe construir un módulo diagnóstico (`src/series_temporales/diagnostico_multivariante.py`) que ejecute:

1. **Completitud del índice temporal**: `pd.date_range("2010-01-01", "2024-12-31", freq="MS")` imputando `0` explícito en combinaciones territorio-mes sin eventos registrados.
2. **Descomposición STL y análisis de quiebres estructurales**: documentar formalmente el cambio de régimen en Ecuador (estabilidad relativa `2010–2019`, choque COVID `2020`, escalada exponencial `2021–2023` y punto de inflexión `2024`) mediante tests de quiebre estructural (Chow / Bai-Perron / PELT).
3. **Estacionariedad y estabilización de varianza**: pruebas conjuntas **ADF** (hipótesis nula: raíz unitaria) y **KPSS** (hipótesis nula: estacionariedad) por cada serie; evaluar transformación $\log(1 + y_t)$ o Box-Cox ante heterocedasticidad marcada.
4. **Dependencia dinámica entre series**:
   - **CCF** (*Cross-Correlation Function*) entre series estacionarias para identificar rezagos líderes.
   - **Pruebas de Causalidad de Granger** para evaluar poder predictivo cruzado entre variables/provincias.
   - **Prueba de Cointegración de Johansen** para determinar si las series $I(1)$ comparten relaciones de equilibrio de largo plazo (define si corresponde `VECM` en niveles o `VAR` en diferencias).
   - **Selección del orden de rezagos ($p$)** mediante criterios de información (`AIC`, `BIC`/`SC`, `HQIC`) evitando sobreparametrización.

#### 6.5 Elección de Modelos Multivariantes: Matriz de Decisión y Recomendación de Tesis

Dado que los modelos finales se afinarán más adelante, la buena práctica en investigación cuantitativa es **diseñar un experimento comparativo escalonado** que enfrente familias distintas bajo la **misma partición temporal y las mismas métricas**:

| Nivel | Familia de Modelos | Candidatos Concretos | Fortalezas | Riesgos / Condiciones de Uso |
|---|---|---|---|---|
| **Nivel 0 (Obligatorio)** | **Baselines Univariantes** | `Seasonal Naive` ($y_{t-12}$), `SARIMA` / `ETS` | Demuestran rigurosamente si el enfoque multivariante realmente supera a un pronóstico simple. | No capturan interacciones entre variables ni choques exógenos. |
| **Nivel 1 (Recomendado — Interpretabilidad)** | **Econometría Multivariante** | **`VAR` / `VARX`**, **`VECM`** (si hay cointegración), **`SARIMAX`** | Máximo rigor estadístico para tesis; permiten inferencia, **Funciones de Impulso-Respuesta (IRF)** y **Descomposición de Varianza (FEVD)**. | Sensibles a quiebres estructurales y a demasiadas variables ($k$ grande con $T = 180$ genera sobreajuste → mantener $k$ acotado o usar regularización / BVAR). |
| **Nivel 2 (Recomendado — Precisión no lineal)** | **Machine Learning con Rezagos Multivariantes** | **`LightGBM`**, **`XGBoost`**, **`CatBoost`** (+ explicabilidad **SHAP**) | Capturan no linealidades, interacciones entre exógenas y quiebres de régimen; escalan muy bien en **paneles multiprovinciales** (un modelo global para todas las provincias). | No extrapolan tendencias lineales indefinidas sin diferenciación o *target encoding* temporal adecuado; requieren cuidado estricto con *lags* y validación. |
| **Nivel 3 (Condicional — Panel denso)** | **Deep Learning Multivariante** | **`LSTM` / `GRU` Multivariante**, **`TCN`**, **`TFT` (Temporal Fusion Transformer)** | Potentes en relaciones secuenciales complejas e intervalos probabilísticos (`TFT`). | Con solo `180` observaciones mensuales por serie tienden a sobreajustar; **solo recomendados si se entrenan en formato global (panel de muchas series) o con frecuencia semanal (`~782` pasos)** y regularización fuerte. |
| **Especializado (Conteos bajos)** | **Modelos de Conteo Dinámicos** | `GLM Binomial Negativa con rezagos`, `INGARCH` / `GLARMA` | Respetan la naturaleza discreta ($y_t \in \mathbb{N}_0$) y la sobredispersión en cantones/provincias con pocos casos. | Menor ecosistema estándar en Python frente a `statsmodels` o `LightGBM`. |

> [!TIP]
> **Recomendación concreta para estructurar tu tesis:**
> 1. **Baseline obligatorio**: `Seasonal Naive` + `SARIMA` univariante.
> 2. **Modelo econométrico multivariante principal**: **`VARX` / `VECM`** (si modelas varias provincias o tipos de delito interactuando entre sí) o **`SARIMAX`** (si priorizas una serie principal explicada por covariables y dummies de intervención).
> 3. **Modelo no lineal multivariante retador (*challenger*)**: **`LightGBM` / `XGBoost` multivariante con SHAP** (entrenado globalmente sobre el panel provincial con rezagos y exógenas), y opcionalmente un **`LSTM`/`TFT`** si decides trabajar en frecuencia semanal o panel extenso.
> Esta tríada te permite defender en la tesis tanto la **explicación causal/dinámica (econometría)** como la **capacidad predictiva no lineal (ML/DL)** con evidencia objetiva.

#### 6.6 Buenas Prácticas Obligatorias de Validación y Evaluación (Paso 6.6)

| Buena Práctica | Especificación Técnica |
|---|---|
| **Validación temporal estricta** | **Nunca usar `K-Fold` ni división aleatoria.** Aplicar **Walk-Forward Validation** (*Expanding Window* o *Rolling Window*, ej. horizontes $h = 1, 3, 6, 12$ meses) más un bloque final *hold-out* (ej. `2023–2024`) que evalúe desempeño en el régimen reciente. |
| **Cero Data Leakage en preprocesamiento** | Toda normalización (`StandardScaler`), diferenciación, imputación, selección de rezagos o cálculo de medias móviles debe ajustarse **exclusivamente dentro de cada ventana de entrenamiento**. |
| **Métricas apropiadas para conteos y series** | Reportar **`MAE`**, **`RMSE`**, **`MASE`** (escala-invariante y robusta frente a ceros) y **`WAPE`**. Evitar depender de `MAPE` puro si existen meses con `0` homicidios. |
| **Incertidumbre y significancia estadística** | Incluir **intervalos de predicción** (80% y 95%, evaluados con cobertura empírica y *Pinball Loss*) y aplicar la **prueba de Diebold-Mariano** para verificar si la diferencia de error entre dos modelos es estadísticamente significativa. |
| **Diagnóstico de residuos** | Verificar que los residuos del modelo elegido sean ruido blanco: **Ljung-Box** / **Portmanteau multivariante** (sin autocorrelación remanente), estabilidad de raíces (módulo < 1 en VAR) y análisis de heterocedasticidad (**ARCH-LM**). |
| **Reproducibilidad de experimentos** | Fijar semillas (`seed=42`), guardar hiperparámetros, matrices de métricas y gráficas diagnósticas en `reports/series_temporales/` y cubrir el pipeline de Fase 6 con tests en `tests/test_series_temporales.py`. |

---

## 5. `main.py` — Orquestador Real Implementado (Fases 1 a 5)

El orquestador real en `main.py` ejecuta secuencialmente las Fases 1 a 5, pasando los DataFrames en memoria y verificando el cuadre contable extremo a extremo, al tiempo que expone `ejecutar_exportacion_final()` con carga perezosa desde disco:

```python
def main():
    # ── FASE 1: Ingesta y Renombrado ──
    df = cargar_homicidios_raw()
    guardar_intermedio_renombrado(df)

    # ── FASE 2: Limpieza Textual + Homologación por (provincia, canton) ──
    df = normalizar_todas_columnas(df)
    auditar_caracteres_especiales(df)
    guardar_intermedio_normalizado(df)

    # ── FASE 3: Filtrado Temporal (<=2024) y Geográfico (sin Galápagos) ──
    df_entrada_fase3 = df.copy()
    df = convertir_anio_a_entero(df)
    df_post_conversion = df.copy()
    df = filtrar_anio(df)
    df_post_filtro_anio = df.copy()
    df_continental, df_insular = excluir_galapagos(df)
    guardar_insular(df_insular)
    imprimir_conteos(
        df_original=df_entrada_fase3,
        df_post_conversion=df_post_conversion,
        df_post_filtro_anio=df_post_filtro_anio,
        df_continental=df_continental,
        df_insular=df_insular,
    )
    guardar_intermedio_filtrado(df_continental)

    # ── FASE 4: Validación Geoespacial Completa ──
    mapa = cargar_mapa_cantonal()
    gdf_puntos = crear_geodataframe_puntos(df_continental)
    geo_correctos, geo_corregir = auditar_punto_en_poligono(gdf_puntos, mapa)
    limbo_formato_correcto, geo_corregir_decimales = separar_por_formato(geo_corregir)
    esc1, esc2, esc3, esc4, no_reparados = reparar_coordenadas_corruptas(
        geo_corregir_decimales, mapa
    )
    df_georreferenciado = ensamblar_base_final(
        geo_correctos=geo_correctos,
        reparados_esc1=esc1,
        reparados_esc2=esc2,
        reparados_esc3=esc3,
        reparados_esc4=esc4,
        limbo_formato_correcto=limbo_formato_correcto,
        no_reparados=no_reparados,
    )
    guardar_artefactos_geo(geo_correctos, df_georreferenciado)
    imprimir_reporte_geo(...)

    # ── FASE 5: Etiquetado Final, Exportación, Auditoría y Mapa Diagnóstico ──
    ejecutar_exportacion_final(
        df_georreferenciado=df_georreferenciado,
        mapa_cantones=mapa,
        n_brutos_iniciales=len(df_entrada_fase3),
        n_excluidos_temporal=len(df_entrada_fase3) - len(df_post_filtro_anio),
        n_excluidos_insular=len(df_insular),
        n_universo_filtrado=len(df_continental),
        n_geo_correctos=len(geo_correctos),
        n_rescatados_algoritmo=sum(len(d) for d in [esc1, esc2, esc3, esc4]),
        n_limbo_retenidos=len(limbo_formato_correcto),
        n_descartados_irreversibles=len(df_continental) - len(df_georreferenciado),
        detalle_escenarios=detalle_escenarios,
    )
```

### Comandos Oficiales de Ejecución y Verificación

```powershell
# Pipeline completo de extremo a extremo (Fases 1 a 5)
python main.py

# Ejecución autónoma de submódulos de Fase 5 (sin repetir Fases 1–4)
python -m src.exportacion.exportador
python -m src.reportes.metricas_pipeline
python -m src.visualizacion.mapa_diagnostico

# Suite completa de pruebas automatizadas (113 tests)
python -m pytest tests/ -v
```

---

## 6. Decisiones Técnicas y Notas de Diseño Consolidadas

### ¿Por qué Apache Parquet (Snappy) reemplaza a `.rds`?
- **Esquema embebido**: preserva `datetime64[ns]`, `Int64`, `float64`, `string` y diccionarios `category` exactos al recargar en la Fase 6.
- **Compresión y velocidad**: reduce el entregable final de `6.46 MB` (CSV) a `1.25 MB` (Parquet) con lectura columnar instantánea.
- **Interoperabilidad**: compatible con `pandas`, `polars`, `duckdb`, `spark` y `arrow` en R.

### ¿Por qué OGC GeoPackage (`.gpkg`) reemplaza a Shapefile (`.shp`)?
- Un único contenedor SQLite con índice espacial R-tree y soporte nativo UTF-8.
- Elimina el truncamiento de nombres de columna a 10 caracteres del formato `.dbf` (evitando recortes como `motivacion_detalle` → `motivacion`).
- Compatible nativamente con QGIS, ArcGIS Pro, GeoPandas y `sf` de R.

### ¿Por qué se integraron las Zonas No Delimitadas en vez de eliminarlas como hacía el script R?
- En R, excluir `DPA_DESPRO != "ZONA NO DELIMITADA"` abría tres vacíos geográficos internos en el Ecuador continental y enviaba `117` homicidios al limbo.
- Su integración legal conforme a las Leyes de Fijación de Límites Territoriales Internos (R.O.S. 994 y 999 de 2017) y el Acuerdo SENPLADES 557-2012 asegura continuidad territorial y coherencia histórica de `2010` a `2024` para el análisis de **series temporales multivariantes** por provincia y cantón (detalle completo en `reports/fase5_zonas_no_delimitadas.md`).

### ¿Por qué no se usan *buffers* artificiales sobre los 30 casos del limbo?
- Introducir un umbral métrico arbitrario (ej. `< 1 km`) distorsionaría el criterio estricto de validación espacial. Al conservar `intersects` exacto ($0.0\text{ m}$), los únicos `30` casos (`0.08%`) quedan clasificados transparentemente en consola (`18` en cuerpos de agua/puertos + `12` en linderos terrestres intercantonales) y retenidos sin alterar sus coordenadas ni atributos originales.

### Optimización del `sjoin` y equivalencia de `sf_use_s2(FALSE)`
- GeoPandas opera sobre **GEOS** (geometría planar) por defecto, replicando el comportamiento de `sf_use_s2(FALSE)` en R sin configuración extra.
- Reemplazar el bucle `for` cantón por cantón por un único `gpd.sjoin(..., predicate="intersects")` con índice espacial R-tree reduce la complejidad de $O(n \times m)$ a $O(n \log m)$, ejecutando todo el pipeline de Fases 1 a 5 en pocos segundos.
