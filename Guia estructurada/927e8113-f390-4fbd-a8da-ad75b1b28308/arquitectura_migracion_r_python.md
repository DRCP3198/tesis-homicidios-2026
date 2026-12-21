# 🏗️ Arquitectura Maestra del Proyecto: Series de Tiempo Multivariables para la Localización Espacio-Temporal de Homicidios en Ecuador

> [!IMPORTANT]
> Este documento es la **guía maestra viva de arquitectura de software y ciencia de datos** del Trabajo de Titulación (Modalidad Proyecto Integrador — Universidad Central del Ecuador): ***«Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador»*** (**Autores:** Daniel Bernardo Llumiquinga Molina y Dillan Renato Coloma Pozo | **Tutor:** PhD. Luis Felipe Borja Borja). Refleja fielmente el estado verificado del código tras completar y auditar las **Fases 1 a 5** (`124` tests), la **Fase 6A** completa (`68` tests: auditoría, unidades espaciales/tasas, series exógenas y orquestador CLI) y el menú/CLI de `main.py` (`26` tests → **`218` tests aprobados en total**), y estructura la hoja de ruta integral de las **Fases 6B a 9** en alineación estricta con los **5 Objetivos Específicos** y las **5 Fases de Investigación** del Plan de Tesis aprobado.

---

## 0. Estado Actual y Matriz de Trazabilidad con el Plan de Tesis

### 0.1 Resumen Ejecutivo por Fases Técnicas (Fases 1 a 9)

| Fase Técnica | Paquete / Directorio | Equivalencia R / Plan de Tesis | Estado | Cobertura / Entregables Verificados o Comprometidos |
|---|---|---|---|---|
| **Fase 1** | `src/ingesta/` | Fases R 1–3 · Plan Fase Inv. 1 | ✅ Completada | `47,739` registros brutos cargados (`21` columnas renombradas) |
| **Fase 2** | `src/limpieza/`, `src/utils/` | Fase R 3 · Plan Fase Inv. 1–2 | ✅ Completada | `13` columnas normalizadas + `226` cantones homologados por `(provincia, canton)` |
| **Fase 3** | `src/limpieza/`, `src/reportes/` | Fases R 3–4 · Plan Fase Inv. 1–2 | ✅ Completada | `38,566` continentales `2010–2024` (`9,171` >2024; `2` Galápagos aislados) |
| **Fase 4** | `src/validacion_geo/` | Fases R 5–9 · Plan Fase Inv. 2 | ✅ Completada | `38,535` validados 1ra pasada (`99.92%`) + `30` limbo + `1` descartado `(0,0)` → `38,565` finales (`99.9974%`) + validación paralela Galápagos (`2/2`) |
| **Fase 5** | `src/exportacion/`, `src/visualizacion/` | Fases R 10–13 · Hito `H3` | ✅ Completada | CSV UTF-8, Parquet Snappy, GeoPackage `EPSG:4326`, Referencia Insular Galápagos, Auditoría JSON/MD, Mapas Continental e Insular 300 DPI y `124` tests aprobados |
| **Fase 6A** | `src/eda_espaciotemporal/` | Plan Fase Inv. 2 (Base Cantonal + Series Exógenas Mensuales) | ✅ Completada | 4 módulos (`auditar_exogenas.py`, `unidades_espaciales.py`, `series_exogenas.py`, `ejecutar_fase6a.py`), 6 artefactos en `data/processed/fase6a/` (población `5,746`, tasas anual `3,270` y mensual `39,240`, capa `EPSG:32717` `218` cantones, `panel_nacional_mensual` `180×30` y `panel_provincial_mensual` `4,140×16`), 3 reportes en `reports/eda/` y `68` tests (`218` totales con `test_main.py`) |
| **Fase 6B** | `src/eda_espaciotemporal/` | Plan Fase Inv. 2 · Hito `H4` | 🟣 Siguiente etapa (`6B.0` ✅) | Flujo estrictamente secuencial individual: `6B.0` Setup (`config.py`, `requirements.txt`, `.venv`) → `6B.1` Temporal (`analisis_temporal.py`: catálogo hitos, MS/QS/YS, STL, PELT, hora×día) → `6B.2` Espacial (`analisis_espacial.py`: H3 ~1 km + cuadrícula UTM 17S acotadas a 8 GB RAM, KDE, K/L Ripley, $G_i^*$, Moran/LISA) → `6B.3` Correlaciones (`correlaciones_exogenas.py`: ACF/PACF/CCF $k=1..12$, VIF por escala nativa, indicadores internos `homi_final.parquet`, filtro `anio <= ANIO_TEST - 1`) → `6B.4` Cierre (`ejecutar_fase6b.py`, tests, Excel multipestaña opcional, menú `main.py` y `README.md`) |
| **Fase 7** | `src/modelado/`, `models/` | Plan Fase Inv. 3 · Hito `H5` | 🔵 Planificada | Panel espacio-temporal + exógenas sin *leakage*, diagnósticos (ADF/KPSS, Granger, Johansen, VIF), 4 familias de modelos (Baselines, Econométricos, Procesos Puntuales Hawkes/LGCP, IA LSTM/GRU/Transformer/ML) + `MLflow` |
| **Fase 8** | `src/evaluacion/` | Plan Fase Inv. 4 · Hito `H6` | 🟠 Planificada | Validación `forward chaining` + `Spatial Block CV`, métricas continuas (`MAE/RMSE/MAPE/MASE`), probabilísticas (`CRPS/Log-score`) y de hotspots (`Precisión/Recall/F1/PAI/RRI`), Diebold-Mariano y tablas Cap. IV |
| **Fase 9** | `app/` (`backend/` + `frontend/`) | Plan Fase Inv. 5 · Hitos `H7–H8` | 🟢 Planificada | API REST en `FastAPI` + interfaz interactiva en `Streamlit` (mapas de calor dinámicos, series con intervalos, filtros y métricas) + `Dockerfile` y despliegue en **Hugging Face Spaces** |

### 0.2 Matriz de Trazabilidad: Objetivos Específicos (OE1–OE5) ↔ Fases Técnicas (1–9)

| Objetivo Específico del Plan de Tesis (Sección 5.2) | Fase de Investigación del Plan (Sección 9.2) | Fases Técnicas del Repositorio | Hitos y Capítulos de Tesis | Entregables Técnicos Verificables |
|---|---|---|---|---|
| **Insumo Transversal de Calidad de Datos** *(Base para OE1–OE5)* | **Fase Inv. 1:** Recolección y Preparación de Datos *(4 sem)* | **Fases 1, 2, 3, 4 y 5** ✅ | **Hito H3** (Sem. 12) · Cap. III (Secc. 3.1–3.4) | `homi_final.parquet` (`38,565` filas), `homi_final.gpkg`, `homi_galapagos_referencia.parquet`, `auditoria_pipeline.json/.md`, mapas diagnósticos a 300 DPI y `124` tests `pytest`. |
| **OE1:** *Caracterizar relaciones entre indicadores de seguridad y la ocurrencia de homicidios intencionales en el periodo 2010–2023 (extensible a 2024).* | **Fase Inv. 2:** Análisis Exploratorio Espacio-Temporal *(5 sem)* | **Fase 6A** ✅ + **Fase 6B** 🟣 (`src/eda_espaciotemporal/`) y **Fase 7.1–7.2** (`exogenas.py`, `diagnostico_previo.py`) | **Hito H4** (Sem. 15) · Cap. III / Inicio Cap. IV | **6A ✅:** 6 artefactos en `data/processed/fase6a/` (población `2010–2035`, tasas balanceadas, `218` cantones `EPSG:32717`, `panel_nacional_mensual`, `panel_provincial_mensual`) + 3 reportes en `reports/eda/` (`auditoria_exogenas_raw.md`, `verificacion_poblacion_tasas.md`, `verificacion_series_exogenas.md`). **6B 🟣:** `data/processed/fase6b/` (catálogo mensual de hitos de seguridad, `unidades_espaciales_h3.gpkg` en celdas activas/focos urbanos), mapas KDE, curvas K/L de Ripley, LISA/Getis-Ord $G_i^*$, matrices ACF/PACF/CCF sobre `anio <= ANIO_TEST - 1`, figuras en `reports/figures/eda/`, reporte `reporte_eda_espaciotemporal_6b.md` y Excel multipestaña opcional de inspección visual. |
| **OE2:** *Definir un procedimiento válido y confiable de estimación espacio-temporal para los homicidios con el tratamiento de series de tiempo multivariadas.* | **Fase Inv. 3:** Desarrollo y Entrenamiento de Modelos *(8 sem)* | **Fase 7** (`src/modelado/`) | **Hito H5** (Sem. 18: 5+ modelos documentados) · Cap. III | Pipeline reproducible sin *data leakage*, entrenamiento comparativo de Baselines, `SARIMAX/VAR/VECM`, `Hawkes/LGCP` y `LSTM/GRU/Transformer/LightGBM`, bitácora `MLflow` y pesos serializados en `models/`. |
| **OE3:** *Verificar el desempeño predictivo del método propuesto mediante técnicas y métricas adecuadas para series de tiempo multivariadas, documentando y analizando los resultados.* | **Fase Inv. 4:** Evaluación y Validación de Modelos *(4 sem)* | **Fase 8** (`src/evaluacion/`) | **Hito H6** (Sem. 21) · Cap. IV | Backtesting `forward chaining` + `Spatial Block CV`, matriz comparativa de las 3 familias de métricas (`MAE/RMSE/MAPE`, `CRPS/Log-score`, `Precisión/Recall/F1/PAI/RRI`), prueba Diebold-Mariano y análisis de residuos (`reports/evaluacion/`). |
| **OE4:** *Producir estimaciones espacio-temporales de la ocurrencia de homicidios intencionales con base en los resultados obtenidos, presentando sus alcances y limitaciones.* | **Fase Inv. 4** (cierre) y **Cap. V** | **Fase 8** (generación de pronósticos y mapas de riesgo) + **Fase 9** (exposición) | **Hito H6 / H8** · Cap. IV y Cap. V | Superficies de intensidad/probabilidad de hotspots e intervalos de predicción (`80%`/`95%`) sobre el periodo de estudio (`2010–2023` y extensión `2024`), documentando explícitamente supuestos, sesgos y límites de validez. |
| **OE5:** *Desarrollar un prototipo de backend e interfaz de usuario para la consulta y visualización de los datos y estimaciones espacio-temporales, con fines académicos y de evaluación del método.* | **Fase Inv. 5:** Desarrollo de Prototipo y Documentación *(5 sem)* | **Fase 9** (`app/backend/`, `app/frontend/`, `Dockerfile`) | **Hito H7** (Sem. 23) y **Hito H8** (Defensa Sem. 24) · Cap. III y V | Servicio API REST (`FastAPI`), dashboard interactivo (`Streamlit` + `Folium`/`Plotly`), manual técnico/de usuario y aplicación desplegada en **Hugging Face Spaces**. |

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

### 2.1 Estructura de Carpetas Verificada (Fases 1 a 5 y 6A) y Arquitectura Proyectada (Fases 6B a 9)

```text
tesis-homicidios-2026/
├── data/                                    # ── DATOS (Inmutables vs. Intermedios vs. Finales)
│   ├── raw/                                 #    Insumos originales (solo lectura, inmutables)
│   │   ├── base_homi_2010_2025.csv          #    CSV fuente original (47,739 filas, 9.33 MB)
│   │   ├── cartografia/                     #    Shapefiles DPA del INEC
│   │   │   ├── nxcantones.*                 #    Polígonos cantonales (principal, 17.25 MB)
│   │   │   ├── nxprovincias.*               #    Polígonos provinciales
│   │   │   └── nxparroquias.*               #    Polígonos parroquiales
│   │   └── variables_adicionales/           #    ✅ [Fase 6A] 3 Excel oficiales (solo lectura, auditados)
│   │       ├── BCEData-4.2.1-202611302213.xlsx          # IPC mensual nacional BCE (0.90 MB)
│   │       ├── Indicadores Laborales_Empleo_05_2026.xlsx # Empleo registrado REESS/IESS (11.74 MB)
│   │       └── Tabulado_cantonal_2010-2035_rev2024.xlsx  # Población cantonal INEC 2010–2035 (0.43 MB)
│   ├── external/                            #    [Fase 6B–7] Futuras entregas externas (MDG, SNAI, feriados)
│   ├── interim/                             #    Checkpoints intermedios por fase (Apache Parquet)
│   │   ├── homi_renombrado.parquet          #    Salida Fase 1 (47,739 filas)
│   │   ├── homi_normalizado.parquet         #    Salida Fase 2 (47,739 filas)
│   │   ├── homi_filtrado_2024.parquet       #    Salida Fase 3 continental (38,566 filas)
│   │   ├── homi_insular_excluido.parquet    #    Trazabilidad Fase 3 Galápagos (2 filas)
│   │   └── geo_correctos.parquet            #    Salida Fase 4.4 — 1ra auditoría (38,535 filas)
│   └── processed/                           #    Entregables consolidados (Fases 4–6A + paneles Fases 6B–8)
│       ├── homi_georreferenciado.parquet    #    Salida Fase 4 ensamblada (38,565 filas × 24 cols)
│       ├── homi_Final_Continental_Etiquetado.csv  # Salida 5.2 — CSV UTF-8 (6.46 MB)
│       ├── homi_final.parquet               #    Salida 5.3 — Parquet Snappy tipado (1.25 MB) ← Entrada Fases 6–9
│       ├── homi_final.gpkg                  #    Salida 5.4 — GeoPackage OGC EPSG:4326 (10.10 MB)
│       ├── homi_galapagos_referencia.parquet #   Trazabilidad insular validada (2 filas, separada de base continental)
│       ├── fase6a/                          #    ✅ [Fase 6A] 6 artefactos verificados (base cantonal + paneles exógenos)
│       │   ├── poblacion_cantonal_2010_2035.parquet      # 5,746 filas (221 × 26)
│       │   ├── tasas_homicidios_cantonal_anual.parquet   # 3,270 filas (218 × 15)
│       │   ├── tasas_homicidios_cantonal_mensual.parquet # 39,240 filas (218 × 180)
│       │   ├── unidades_cantonales_continental.gpkg      # 218 polígonos válidos EPSG:32717
│       │   ├── panel_nacional_mensual.parquet            # 180 filas × 30 cols (IPC BCE + REESS + tasas)
│       │   └── panel_provincial_mensual.parquet          # 4,140 filas (23 × 180) × 16 cols (sin pseudorreplicación)
│       ├── fase6b/                          #    🟣 [PLANIFICADO — Fase 6B] Artefactos EDA espaciotemporal y OE1
│       │   ├── catalogo_hitos_seguridad_mensual.parquet  # Catálogo mensual de hitos de seguridad (arranque 6B)
│       │   ├── series_temporales_eda_6b.parquet          # Series MS/QS/YS, STL y quiebres estructurales
│       │   ├── unidades_espaciales_h3.gpkg               # Malla H3 (~1 km) acotada a celdas activas / focos urbanos
│       │   ├── estadisticos_espaciales_6b.parquet        # Moran global/LISA, Getis-Ord Gi*, K/L de Ripley y KDE
│       │   └── correlaciones_exogenas_oe1_6b.parquet     # ACF/PACF/CCF y matriz OE1 (filtro anio <= ANIO_TEST - 1)
│       ├── panel_espaciotemporal.parquet    #    [PLANIFICADO — Fase 7] Panel multivariante + exógenas alineadas
│       └── predicciones_espaciotemporales.parquet # [PLANIFICADO — Fase 8] Pronósticos, intervalos y score de hotspots
│
├── src/                                     # ── CÓDIGO FUENTE MODULAR DEL PIPELINE CIENTÍFICO
│   ├── __init__.py
│   ├── ingesta/                             #    ✅ Fase 1 + configuración centralizada de Fases 1–6B
│   │   ├── __init__.py
│   │   ├── config.py                        #    Rutas Path, mapeos, ZND, 21 cols, sección FASE 6A y sección FASE 6B (`# ========`)
│   │   └── cargar_datos.py                  #    Lectura CSV como str, renombrado y Parquet
│   ├── limpieza/                            #    ✅ Fases 2 y 3: Texto, homologación y filtros
│   │   ├── __init__.py
│   │   ├── normalizar_texto.py              #    Normalización 13 cols + homologación (prov, canton)
│   │   └── filtros.py                       #    Casteo año, <=2024 y separación Galápagos
│   ├── validacion_geo/                      #    ✅ Fase 4: Pipeline geoespacial completo + flujo insular
│   │   ├── __init__.py
│   │   ├── cartografia.py                   #    Lectura SHP, CRS 4326, Ð→N, ex-ZND y cargar_mapa_galapagos()
│   │   ├── geometrias.py                    #    Puntos, corrección Point-in-Polygon, sjoin y limbo
│   │   ├── insular.py                       #    Validación ligera Galápagos (sjoin) + referencia Parquet + resumen
│   │   ├── reparacion.py                    #    Algoritmo reparador 4 escenarios + auditoría descartes
│   │   └── ensamblaje.py                    #    Concatenación, limpieza auxiliares y reporte geo
│   ├── exportacion/                         #    ✅ Fase 5 (Pasos 5.1–5.4): Esquema y escritura
│   │   ├── __init__.py
│   │   └── exportador.py                    #    Selección 21 cols, dtypes y CSV/Parquet/GPKG
│   ├── reportes/                            #    ✅ Auditoría y trazabilidad (Fases 2, 3 y 5)
│   │   ├── __init__.py
│   │   ├── auditoria_caracteres.py          #    Verificación regex de tildes/eñes residuales
│   │   ├── reporte_control.py               #    Cuadre contable de Fase 3
│   │   └── metricas_pipeline.py             #    Auditoría integral Fases 1–5 + sección insular (JSON + MD + consola)
│   ├── visualizacion/                       #    ✅ Fase 5 (Paso 5.6): Cartografía diagnóstica
│   │   ├── __init__.py
│   │   └── mapa_diagnostico.py              #    Mapas continental e insular Galápagos 300 DPI (backend Agg)
│   ├── utils/                               #    ✅ Utilidades transversales
│   │   ├── __init__.py
│   │   └── texto.py                         #    normalizar_texto(), normalizar_columna(), regex
│   │
│   ├── eda_espaciotemporal/                 #    ✅ Fase 6A completada · 🟣 Fase 6B secuencial individual (OE1)
│   │   ├── __init__.py                      #    ✅ Marcador del paquete
│   │   ├── auditar_exogenas.py              #    ✅ [Fase 6A.1] Auditor CLI solo lectura de Excels exógenos (ZIP/XML + openpyxl)
│   │   ├── unidades_espaciales.py           #    ✅ [Fase 6A.2] Población 2010–2035, capa 218 cantones EPSG:32717 y tasas balanceadas
│   │   ├── series_exogenas.py               #    ✅ [Fase 6A.3] Paneles mensuales verificados IPC BCE + REESS (nacional y provincial)
│   │   ├── ejecutar_fase6a.py               #    ✅ [Fase 6A.4] Orquestador CLI reproducible con pre-flight y fail-fast selectivo
│   │   ├── analisis_temporal.py             #    🟣 [PLANIFICADO — 6B.1] Catálogo hitos seguridad, MS/QS/YS con ceros, STL, PELT y hora×día
│   │   ├── analisis_espacial.py             #    🟣 [PLANIFICADO — 6B.2] H3 ~1 km + cuadrícula UTM 17S (8 GB RAM), KDE, K/L Ripley, Gi* y Moran/LISA
│   │   ├── correlaciones_exogenas.py        #    🟣 [PLANIFICADO — 6B.3] ACF/PACF/CCF k=1..12, VIF por escala nativa, internos homi_final y `anio <= ANIO_TEST - 1`
│   │   └── ejecutar_fase6b.py               #    🟣 [PLANIFICADO — 6B.4] Orquestador CLI 6B, Excel multipestaña opcional e integración a `main.py`
│   │
│   ├── modelado/                            #    🔵 [PLANIFICADO — Fase 7] Modelado Multivariante y Espacio-Temporal (OE2)
│   │   ├── __init__.py
│   │   ├── panel_multivariante.py           #    Matriz endógena + tasas por 100k hab. + corte parametrizado ANIO_TEST
│   │   ├── exogenas.py                      #    Integración sin leakage (lags t-p, W·y_{t-1}, calendario, intervenciones)
│   │   ├── diagnostico_previo.py            #    Pruebas ADF/KPSS, causalidad de Granger, Johansen, AIC/BIC y VIF
│   │   ├── baselines.py                     #    Familia A: Seasonal Naive y SARIMA / ETS
│   │   ├── econometricos.py                 #    Familia B: SARIMAX, VAR/VARX (IRF, FEVD) y VECM
│   │   ├── procesos_puntuales.py            #    Familia C: Procesos auto-excitantes Hawkes/ETAS, Cox Log-Gaussiano (LGCP) y kriging
│   │   ├── ia_deep_learning.py              #    Familia D: LSTM, GRU, Transformer/TFT y retador LightGBM/XGBoost + SHAP
│   │   └── tracking_mlflow.py               #    Registro reproducible en MLflow (semillas, hiperparámetros, artefactos)
│   │
│   └── evaluacion/                          #    🟠 [PLANIFICADO — Fase 8] Validación Espaciotemporal y Métricas (OE3–OE4)
│       ├── __init__.py
│       ├── esquemas_validacion.py           #    Forward chaining (walk-forward) + Spatial Block CV con buffers
│       ├── metricas_continuas.py            #    MAE, RMSE, MAPE (con control de ceros), MASE y WAPE
│       ├── metricas_probabilisticas.py      #    CRPS, Log-score y cobertura empírica de intervalos (80% y 95%)
│       ├── metricas_hotspots.py             #    Precisión, Recall (Hit-rate), F1, PAI y RRI
│       └── comparador_estadistico.py        #    Test Diebold-Mariano, diagnóstico de residuos y tablas/figuras Cap. IV
│
├── app/                                     # ── 🟢 [PLANIFICADO — Fase 9] PROTOTIPO ACADÉMICO WEB (OE5)
│   ├── backend/                             #    API REST desacoplada con FastAPI + Pydantic
│   │   ├── __init__.py
│   │   ├── main.py                          #    Aplicación FastAPI, CORS, healthcheck y montaje de routers
│   │   ├── schemas.py                       #    Contratos tipados de petición/respuesta (histórico, métricas, hotspots)
│   │   ├── services.py                      #    Carga de Parquet/GPKG y artefactos de models/ con caché en memoria
│   │   └── routers/                         #    Endpoints: /historico (continental + Galápagos), /metricas, /predicciones
│   ├── frontend/                            #    Interfaz interactiva para usuarios y evaluación académica (Streamlit)
│   │   ├── Home.py                          #    Vista panorámica nacional, contexto metodológico y límites de validez
│   │   ├── pages/
│   │   │   ├── 1_Explorador_Historico.py    #    Filtros por provincia/cantón/delito/periodo + trazabilidad Galápagos
│   │   │   ├── 2_Mapas_Calor_y_Hotspots.py  #    Mapas dinámicos Folium/Plotly (KDE histórico y riesgo estimado)
│   │   │   ├── 3_Pronosticos_Temporales.py  #    Series multivariantes e intervalos de predicción (80%/95%)
│   │   │   └── 4_Comparativa_Modelos.py     #    Tablero de métricas continuas, probabilísticas y PAI/RRI
│   │   └── components/                      #    Clientes HTTP hacia FastAPI, paletas cartográficas y widgets comunes
│   ├── Dockerfile                           #    Imagen reproducible para despliegue en Hugging Face Spaces (Docker SDK)
│   └── docker-compose.yml                   #    Orquestación local simultánea (backend:8000 + frontend:8501)
│
├── models/                                  # ── [PLANIFICADO — Fase 7] Modelos serializados + metadatos de versión
├── reports/                                 # ── AUDITORÍAS, TABLAS Y FIGURAS DE TESIS
│   ├── auditoria_pipeline.json              #    ✅ Métricas estructuradas de ciclo de vida + trazabilidad insular
│   ├── auditoria_pipeline.md                #    ✅ Resumen ejecutivo listo para el informe de tesis
│   ├── fase5_zonas_no_delimitadas.md        #    ✅ Sustento jurídico, normativo y espacial de Fase 4–5
│   ├── figuras/
│   │   ├── mapa_diagnostico_continental.png #    ✅ Mapa diagnóstico continental a 300 DPI
│   │   └── mapa_diagnostico_galapagos.png   #    ✅ Mapa diagnóstico insular (Galápagos) a 300 DPI
│   ├── figures/
│   │   └── eda/                             #    🟣 [Fase 6B — REPORTS_FIGURES_EDA_DIR] Figuras PNG/HTML EDA (STL, KDE, Ripley, LISA, CCF)
│   ├── eda/                                 #    ✅ Fase 6A + 🟣 [PLANIFICADO — Fase 6B] Reportes EDA
│   │   ├── auditoria_exogenas_raw.md        #    ✅ [Fase 6A.1] Triaje factual de los 3 Excel oficiales (96 pestañas)
│   │   ├── verificacion_poblacion_tasas.md  #    ✅ [Fase 6A.2] Matriz 10/10 PASS de invariantes, homologación y tasas
│   │   ├── verificacion_series_exogenas.md  #    ✅ [Fase 6A.3] Matriz PASS determinista de IPC BCE y REESS
│   │   ├── reporte_eda_espaciotemporal_6b.md #   🟣 [PLANIFICADO — Fase 6B] Reporte integral EDA y correlaciones OE1
│   │   └── inspeccion_visual_fase6b.xlsx    #    🟣 [OPCIONAL — Cierre 6B] Excel multipestaña para inspección visual
│   └── evaluacion/                          #    [PLANIFICADO — Fase 8] Tablas comparativas y mapas de error Cap. IV
│
├── tests/                                   # ── BATERÍA AUTOMATIZADA (218 pruebas actuales + expansión Fases 6B–9)
│   ├── __init__.py
│   ├── test_ingesta.py                      #    ✅ Fase 1
│   ├── test_normalizar_texto.py             #    ✅ Fase 2
│   ├── test_filtros.py                      #    ✅ Fase 3
│   ├── test_reparar_coordenadas.py          #    ✅ Fase 4
│   ├── test_exportacion.py                  #    ✅ Fase 5
│   ├── test_galapagos.py                    #    ✅ Trazabilidad insular (Galápagos)
│   ├── test_auditar_exogenas.py             #    ✅ Fase 6A.1 (8 tests aislados en tmp_path)
│   ├── test_unidades_espaciales.py          #    ✅ Fase 6A.2 (22 tests unitarios + integración E2E)
│   ├── test_series_exogenas.py              #    ✅ Fase 6A.3 (22 tests unitarios + integración real SHA-256)
│   ├── test_ejecutar_fase6a.py              #    ✅ Fase 6A.4 (16 tests unitarios + E2E orquestador Fase 6A)
│   ├── test_main.py                         #    ✅ Orquestador raíz `main.py` (26 tests menú + CLI)
│   ├── test_eda_espaciotemporal.py          #    [PLANIFICADO — Fase 6B]
│   ├── test_modelado.py                     #    [PLANIFICADO — Fase 7]
│   ├── test_evaluacion.py                   #    [PLANIFICADO — Fase 8]
│   └── test_api_prototipo.py                #    [PLANIFICADO — Fase 9]
│
├── notebooks/                               # ── Cuadernos reproducibles de experimentación y prototipado
├── docs/
│   ├── diccionario_datos.md                 #    Diccionario de variables del proyecto
│   ├── auditoria_variables_exogenas.md      #    ✅ Guía explicativa de la auditoría de exógenas (Fase 6A.1)
│   ├── designs/                             #    ✅ Documentos de diseño técnico (auditar_exogenas.md, unidades_espaciales.md, series_exogenas_y_orquestador.md)
│   └── manual_prototipo.md                  #    [PLANIFICADO — Fase 9] Manual técnico y de usuario del sistema web
├── R_legacy/                                #    Script R original de referencia metodológica
├── Datos/                                   #    Respaldo del paquete original de RStudio/RDS
├── Guia estructurada/                       #    Plan de Tesis, guía maestra y resúmenes detallados por fase (Fases 3 a 6A)
├── main.py                                  #    Orquestador interactivo/CLI verificado (Fases 1–5 + Fase 6A)
├── requirements.txt                         #    Dependencias verificadas del entorno
├── .gitignore                               #    Reglas Git (incluye data/ ligero; ignora .venv/, mlruns/, __pycache__/)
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
    D --> D1["Python 3.13 (.venv)\n+ 218 tests pytest\n+ semillas fijas (seed=42)"]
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

### 3.2 Dependencias Actuales Instaladas (`requirements.txt` — Fases 1 a 5, 6A y Setup 6B)

```txt
# ======== FASES 1-5: INGESTA, LIMPIEZA, GEOESPACIAL Y EXPORTACIÓN ========
numpy>=2.0,<3.0
pandas>=2.2,<3.0
pyarrow>=18.0
geopandas>=1.0,<2.0
shapely>=2.0
pyproj>=3.7
pyogrio>=0.10
unidecode>=1.3
matplotlib>=3.9

# ======== FASE 6A: AUDITORÍA Y SERIES EXÓGENAS (EXCEL INEC / BCE) ========
openpyxl>=3.1,<4.0

# ======== FASE 6B ========
scipy==1.18.1
seaborn==0.13.2
libpysal==4.15.1
esda==2.10.0
pointpats==2.6.0
h3==4.5.1
ruptures==1.1.10
statsmodels==0.15.0
plotly==7.2.0
folium==1.0.0

# ======== TESTING: PRUEBAS UNITARIAS E INTEGRACIÓN ========
pytest>=8.0
```

### 3.3 Dependencias Planificadas por Etapa (Fases 7 a 9 — Alineadas a Sección 9.3 del Plan)

Las dependencias de **Fase 6B** (`scipy`, `seaborn`, `libpysal`, `esda`, `pointpats`, `h3`, `ruptures`, `statsmodels`, `plotly`, `folium`, más `scikit-learn` instalado como dependencia de `libpysal`) ya están instaladas y verificadas en `.venv`. Las librerías de **Fases 7 a 9** se incorporarán de forma incremental (o en archivos separados `requirements-modelado.txt` y `requirements-app.txt` para mantener liviano el contenedor de despliegue en la Fase 9):

```txt
# ── FASE 7: ECONOMETRÍA MULTIVARIANTE, PROCESOS PUNTUALES, IA Y TRACKING ──
# (statsmodels y scikit-learn ya instalados en Paso 0 de Fase 6B)
pykrige>=1.7              # Variogramas y Kriging ordinario/universal para tasas e intensidad espacial
torch>=2.5                # PyTorch: LSTM, GRU, Transformer temporal y verosimilitud de procesos de Hawkes
lightgbm>=4.5             # Retador tabular no lineal multivariante con rezagos espacio-temporales
xgboost>=2.1              # Contraste Gradient Boosting regularizado sobre paneles multiprovinciales
shap>=0.46                # Explicabilidad de contribución de covariables sobre predicciones no lineales
mlflow>=2.18              # Tracking reproducible de experimentos, hiperparámetros, semillas y artefactos
# Opcionales según profundidad de arquitectura de atención / procesos de Cox:
# pytorch-forecasting>=1.2  # Implementación nativa de Temporal Fusion Transformer (TFT)
# darts>=0.31               # Interfaz unificada para backtesting probabilístico multivariante

# ── FASE 8: EVALUACIÓN PROBABILÍSTICA Y VALIDACIÓN ESPACIOTEMPORAL ──
scoringrules>=0.7         # Cálculo vectorizado exacto de CRPS y Log-score sobre distribuciones/ensambles

# ── FASE 9: PROTOTIPO ACADÉMICO (BACKEND API + FRONTEND WEB + DESPLIEGUE) ──
fastapi>=0.115            # API REST asíncrona con validación de esquemas OpenAPI / Swagger automático
uvicorn[standard]>=0.32   # Servidor ASGI para ejecución local y contenedor Docker
pydantic>=2.10            # Tipado estricto de contratos de entrada/salida entre backend y frontend
httpx>=0.28               # Cliente HTTP para pruebas de integración de la API (TestClient) y consumo frontend
streamlit>=1.40           # Interfaz web académica interactiva de rápida iteración (alternativa: dash>=2.18)
streamlit-folium>=0.23    # Integración bidireccional de mapas dinámicos Folium dentro de Streamlit
```

### 3.4 Buenas Prácticas del Entorno y Git

| Práctica | Implementación Real en el Repositorio |
|---|---|
| **`.gitignore`** | Ignora `.venv/`, `__pycache__/`, `*.pyc`, `.ipynb_checkpoints/`, `.vscode/`, `.idea/`, `R_legacy/.RData`. Incluye `data/` para ejecución íntegra al clonar. |
| **Pruebas antes de fusionar** | Ejecutar `python -m pytest tests/ -v` (`218` tests unitarios y de integración) antes de hacer *merge* hacia `develop` o `main`. |
| **Ejecución modular** | `python main.py` orquesta Fases 1–5 y Fase 6A; los submódulos de Fase 5 y Fase 6A soportan ejecución independiente vía `python -m src.<paquete>.<modulo>`. |
| **Sin ventanas bloqueantes** | Las visualizaciones usan `matplotlib.use("Agg")` para ejecución desatendida y compatible con `pytest`. |

---

## 4. Hoja de Ruta Integral (Fases 1 a 9) y Registro de Implementación

### Vista General de la Arquitectura de 9 Fases

```mermaid
flowchart TD
    subgraph Bloque1["BLOQUE I — Ingeniería y Calidad de Datos Espaciales (Completado · Hito H3)"]
        direction LR
        P1["FASE 1 ✅\nIngesta y\nRenombrado"] --> P2["FASE 2 ✅\nLimpieza Textual\ny Homologación"]
        P2 --> P3["FASE 3 ✅\nFiltrado <=2024\ny Aislamiento Insular"]
        P3 --> P4["FASE 4 ✅\nValidación Geo,\nReparación y Ensamble"]
        P4 --> P5["FASE 5 ✅\nExportación, Auditoría\ny Mapas 300 DPI"]
    end

    subgraph Bloque2["BLOQUE II — Modelamiento y Evaluación Espacio-Temporal (Plan de Tesis · OE1 a OE4)"]
        direction LR
        P6["FASE 6 🟣\nEDA Espacio-Temporal\nKDE · Ripley · Moran · CCF\n(OE1 · Hito H4)"]
        P7["FASE 7 🔵\nModelado Multivariante\nClásicos · Puntuales · IA\n+ MLflow (OE2 · Hito H5)"]
        P8["FASE 8 🟠\nValidación Block/Forward\nMétricas Continuas, CRPS\ny PAI/RRI (OE3–OE4 · Hito H6)"]
        P6 --> P7 --> P8
    end

    subgraph Bloque3["BLOQUE III — Transferencia Académica (OE5)"]
        P9["FASE 9 🟢\nPrototipo Web: FastAPI + Streamlit\nDocker + Hugging Face Spaces\n(OE5 · Hitos H7–H8)"]
    end

    P5 --> P6
    P8 --> P9

    style P1 fill:#c8e6c9
    style P2 fill:#c8e6c9
    style P3 fill:#c8e6c9
    style P4 fill:#c8e6c9
    style P5 fill:#c8e6c9
    style P6 fill:#e1bee7
    style P7 fill:#bbdefb
    style P8 fill:#ffe0b2
    style P9 fill:#b2dfdb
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
**Corresponde a:** Fases R 5–9 (líneas 206–484) + **Mejoras cartográficas, jurídicas y trazabilidad insular documentadas en `reports/fase5_zonas_no_delimitadas.md`**  
**Módulos implementados:** `src/validacion_geo/cartografia.py`, `geometrias.py`, `reparacion.py`, `ensamblaje.py`, `insular.py`  
**Entregables:** `data/interim/geo_correctos.parquet` (`38,535` filas), `data/processed/homi_georreferenciado.parquet` (`38,565` filas) y *(flujo paralelo insular)* `data/processed/homi_galapagos_referencia.parquet` (`2` filas)

| Paso | Módulo / Función | Implementación Verificada y Mejoras respecto a R |
|---|---|---|
| **4.1** | `cartografia.py` → `cargar_mapa_cantonal()` y `cargar_mapa_galapagos()` | Lee `nxcantones.shp` (`EPSG:32717`), reproyecta a `EPSG:4326` (WGS84) y repara polígonos con `make_valid()`. `cargar_mapa_galapagos()` aísla los 3 polígonos insulares (`SAN CRISTOBAL`, `SANTA CRUZ`, `ISABELA`) para trazabilidad dedicada. |
| **4.2a (Mejora)** | `reparar_codificacion_shapefile()` | Corrige el byte corrupto `Ð` (`U+00D0`) → `N` en `DPA_DESCAN` antes de `unidecode()`, evitando `"RUMIDAHUI"`/`"LOGRODO"` y recuperando **71 casos** en `RUMINAHUI` y `LOGRONO`. |
| **4.2b (Mejora)** | `homologar_zonas_no_delimitadas_shp()` | En lugar de eliminar las Zonas No Delimitadas como en R (que dejaba 3 huecos cartográficos), integra legalmente los 3 polígonos Código `90` a su jurisdicción vigente: `9003 MANGA DEL CURA` → `MANABI / EL CARMEN` (Ley R.O.S. 994, 2017), `9001 LAS GOLONDRINAS` → `IMBABURA / COTACACHI` (Ley R.O.S. 999, 2017) y `9004 EL PIEDRERO` → `CANAR / LA TRONCAL` (Acuerdo SENPLADES 557-2012). Solo se excluye `GALAPAGOS`. |
| **4.3** | `geometrias.py` → `crear_geodataframe_puntos()` | Preserva `latitud_original`/`longitud_original`, castea `lat_num`/`lon_num`, asigna `ID_temp = 1..N` y construye `Point(lon_num, lat_num)` en `EPSG:4326`. |
| **4.3b (Mejora)** | `corregir_jurisdiccion_por_ubicacion()` | Dos reglas deterministas `Point-in-Polygon` sin buffers arbitrarios: **(Regla 1)** desambigua `22` casos donde el digitador repitió `canton == provincia` (ej. `GUAYAS/GUAYAS` → cantón físico real) y **(Regla 2)** asigna la jurisdicción legal a `10` casos dentro de polígonos ex-ZND `9001`/`9004` digitados con cabeceras lejanas (`> 50 km`). |
| **4.4** | `auditar_punto_en_poligono()` | Un único `gpd.sjoin(how="left", predicate="intersects")` vectorizado (R-tree $O(n \log m)$) reemplaza el bucle `for` de R. Separa `geo_correctos` (`38,535`, `99.92%`) vs. `geo_corregir` (`31`). |
| **4.5** | `separar_por_formato()` | Divide `geo_corregir` por presencia de punto decimal en `latitud_original`: `30` casos en `limbo_formato_correcto` (clasificados explícitamente en **18 en zona marítima/estuarina/fluvial** + **12 en linderos terrestres intercantonales**) y `1` candidato sin punto decimal (`geo_corregir_decimales`). |
| **4.6** | `reparacion.py` → `reparar_coordenadas_corruptas()` | Ejecuta los 4 escenarios puros (`X.XXX`, `0.XXX`, `-X.XXX`, `-0.XXX`) validando cada uno con `validar_reconstruccion_sjoin()`. Imprime auditoría explícita de exclusiones (`imprimir_detalle_no_reparados()`: `1` caso irrecuperable en origen `(0, 0)`, `codigo_caso = 96547`). |
| **4.7–4.8** | `ensamblaje.py` | Concatena correctos + rescatados + limbo, elimina 12 columnas auxiliares, valida `dropna(lat_num, lon_num)` y persiste `geo_correctos.parquet` y `homi_georreferenciado.parquet`. |
| **4.9 (Flujo paralelo insular)** | `insular.py` → `validar_registros_galapagos()` y `construir_resumen_galapagos()` | Validación geoespacial ligera y aislada de `data/interim/homi_insular_excluido.parquet`: convierte coordenadas a `float64`, crea puntos `EPSG:4326`, cruza con `sjoin(..., predicate="intersects")` contra los 3 polígonos de `cargar_mapa_galapagos()` (`2/2` validados en `SANTA CRUZ`) y exporta `data/processed/homi_galapagos_referencia.parquet` sin mezclar con la base continental. |

> [!TIP]
> **Impacto cuantificado de las mejoras metodológicas en Fases 2 y 4:** La precisión topológica en la primera auditoría pasó de `98.96%` (`38,166`) a **`99.92%` (`38,535`)**, reduciendo el limbo en un **`92.5%`** (de `399` a solo `30` casos físicamente explicados) y depurando los cantones de `220` etiquetas heterogéneas a **`211` cantones oficiales INEC** en `23` provincias continentales.

---

### ✅ FASE 5 — Etiquetado Final, Exportación Multiformato, Auditoría y Visualización
**Corresponde a:** Fases R 10–13 (líneas 486–627)  
**Módulos implementados:** `src/exportacion/exportador.py`, `src/reportes/metricas_pipeline.py`, `src/visualizacion/mapa_diagnostico.py`, `src/validacion_geo/insular.py`

| Paso | Módulo / Función | Artefacto Generado y Especificación |
|---|---|---|
| **5.1** | `exportador.py` → `seleccionar_y_estandarizar_columnas()` | Proyecta las 21 columnas en orden oficial, sustituye `latitud`/`longitud` crudas por `lat_num`/`lon_num`, descarta `ID_temp` y aplica tipado estricto (`string`, `datetime64[ns]`, `Int64`, `float64`, `category`). |
| **5.2** | `exportar_csv()` | `data/processed/homi_Final_Continental_Etiquetado.csv` (`UTF-8`, `index=False`, `6.46 MB`), con captura descriptiva de `PermissionError` si está abierto en Excel. |
| **5.3** | `exportar_parquet()` | `data/processed/homi_final.parquet` (`pyarrow` + `snappy`, `1.25 MB`, preserva todos los `dtypes` intactos para Fase 6). |
| **5.4** | `exportar_geopackage()` | `data/processed/homi_final.gpkg` (`OGC GeoPackage`, `10.10 MB`, capa `homicidios_continental_2010_2024`, `EPSG:4326`, sin truncamiento de 10 caracteres). |
| **5.5** | `metricas_pipeline.py` → `generar_auditoria_pipeline()` | Verifica las 3 invariantes contables continentales, registra la sección separada `trazabilidad_insular_galapagos` y persiste `reports/auditoria_pipeline.json` y `reports/auditoria_pipeline.md`. |
| **5.6a** | `mapa_diagnostico.py` → `generar_mapa_diagnostico()` | Renderizado desatendido (`Agg`) a `300 DPI`: polígonos cantonales (`#E0E0E0`), bordes provinciales disueltos (`#616161`), eventos con micro-jitter determinista (`±0.0035°`, `seed=42`) sin mutar datos → `reports/figuras/mapa_diagnostico_continental.png`. |
| **5.6b (Trazabilidad Insular)** | `insular.py` → `validar_registros_galapagos()` + `mapa_diagnostico.py` → `generar_mapa_galapagos()` | Validación geoespacial ligera (`float64`, `EPSG:4326`, `sjoin` contra los 3 polígonos de Galápagos) sobre `homi_insular_excluido.parquet` (`2/2` validados en `SANTA CRUZ`), exportando la tabla limpia de referencia `data/processed/homi_galapagos_referencia.parquet` (separada de `homi_final.parquet`) y el mapa archipelágico a `300 DPI` (3 cantones etiquetados, leyenda, escala en km, coordenadas y conteo explícito) → `reports/figuras/mapa_diagnostico_galapagos.png`. |

**Cuadre contable auditado (Fases 1 a 5):**
- `47,739` brutos iniciales − `9,171` (>2024) − `2` (Galápagos) = **`38,566`** universo continental `2010–2024` (`80.79%`).
- `38,535` (1ra auditoría) + `0` (rescatados 4 escenarios) + `30` (limbo decimal retenido) + `1` (descartado irreversible `0,0`) = **`38,566`**.
- **Dataset final continental exportado:** **`38,565` registros × `21` columnas** (`homi_final.parquet`) | Efectividad de georreferenciación: **`99.9974%`** | **Trazabilidad insular independiente:** `2/2` registros validados en `SANTA CRUZ` (`homi_galapagos_referencia.parquet` + `mapa_diagnostico_galapagos.png`) | **124/124 tests automatizados aprobados (`pytest`)**.

---

### ✅ FASE 6A — Auditoría de Exógenas, Unidades Espaciales, Series Mensuales y Orquestador CLI (`src/eda_espaciotemporal/`)
**Corresponde a:** Preparación de insumos externos, base cantonal y paneles exógenos mensuales (puente completado entre Fase 5 y **Fase 6B** · **OE1**)  
**Insumos base (congelados, solo lectura):** `data/raw/variables_adicionales/` (`3` libros `.xlsx`), `data/processed/homi_final.parquet` (`38,565` eventos) y `data/raw/cartografia/nxcantones.shp` (`EPSG:32717`)  
**Módulos implementados (4):** `auditar_exogenas.py`, `unidades_espaciales.py`, `series_exogenas.py`, `ejecutar_fase6a.py` *(configuración centralizada en `src/ingesta/config.py` e integración directa en `main.py`)*

| Subfase | Módulo / Pruebas | Qué resuelve y artefactos verificados |
|---|---|---|
| **6A.1 — Auditoría de Exógenas** | `auditar_exogenas.py` + `test_auditar_exogenas.py` (`8` tests) | Radiografía en modo solo lectura (catálogo `.dbf` INEC + sonda ZIP/OOXML + streaming `openpyxl`) sobre los 3 Excel oficiales: **IPC BCE** (`F01`, hoja `Cuadro`), **Empleo REESS/IESS** (`F02`, `70` hojas) y **Población INEC** (`F03`, `25` hojas). Genera `reports/eda/auditoria_exogenas_raw.md` (`3/3 OK`, `96` pestañas). |
| **6A.2 — Unidades Espaciales, Población y Tasas** | `unidades_espaciales.py` + `test_unidades_espaciales.py` (`22` tests) | Resuelve códigos DPA y homónimos (`BOLIVAR`, `OLMEDO`), aplica puente **La Concordia** (`0808 → 2302`, `193` homicidios) y `6/6` alias nominales Excel, disuelve las **3 ex-ZND** (`9001 → 1003`, `9003 → 1304`, `9004 → 0304`) en `EPSG:32717` (`1` geometría reparada) y publica 4 artefactos en `data/processed/fase6a/`: `poblacion_cantonal_2010_2035.parquet` (`5,746` filas), `tasas_homicidios_cantonal_anual.parquet` (`3,270` filas), `tasas_homicidios_cantonal_mensual.parquet` (`39,240` filas) y `unidades_cantonales_continental.gpkg` (`218` polígonos) + `reports/eda/verificacion_poblacion_tasas.md`. |
| **6A.3 — Series Exógenas Mensuales (IPC BCE + REESS)** | `series_exogenas.py` + `test_series_exogenas.py` (`22` tests) | Lee en streaming la hoja `Cuadro` del BCE (base `JULIO 2025-JUNIO 2026=100`, rezago `2009`, variaciones verificadas $\le 10^{-6}$ pp) y las 8 hojas seleccionadas del REESS (`1_1_5`, `2_0_3`, `2_4_3`, `4_2_3`, `5_1_3`, `1_1_8`, `2_1_4`, `2_2_4`), concilia cuentas contables, deflacta salarios y publica sin pseudorreplicación `data/processed/fase6a/panel_nacional_mensual.parquet` (`180 × 30`) y `data/processed/fase6a/panel_provincial_mensual.parquet` (`4,140 × 16`, 23 provincias) + `reports/eda/verificacion_series_exogenas.md` determinista byte a byte. |
| **6A.4 — Orquestador CLI Reproducible** | `ejecutar_fase6a.py` + `test_ejecutar_fase6a.py` (`16` tests) | Encadena en proceso Etapa 1 opcional (`--incluir-auditoria` con *fail-fast* selectivo solo sobre los 3 Excel de Fase 6A y shapefile), Etapa 2 (`unidades_espaciales`) y Etapa 3 (`series_exogenas`), con validación *pre-flight*, propagación en cascada de rutas y `gc.collect()` entre etapas para laptops de 8 GB RAM. Integrado además en `main.py` (`26` tests en `test_main.py`). |

**Verificación e invariantes cerrados (Fase 6A completa):**
- **6 artefactos verificados en `data/processed/fase6a/`** + **3 reportes Markdown deterministas en `reports/eda/`**, conservando exactamente los **`38,565` homicidios continentales** (`0` nulos, `0` descuadres en reconciliación provincial/nacional y `0` pseudorreplicación de variables nacionales sobre provincias o cantones).
- **No regresión verificada:** `0` alteraciones a los resultados de Fases 1–5; suite completa **`218/218` pruebas `pytest` aprobadas** (`124` Fases 1–5 + `68` Fase 6A + `26` `test_main.py`).

---

### 🟣 FASE 6B — Análisis Exploratorio Espacio-Temporal Formal (`src/eda_espaciotemporal/`)
**Corresponde a:** Plan de Tesis — Fase de Investigación 2 (Sección 9.2) · **Cumple:** **Objetivo Específico 1 (OE1)** · **Hito:** `H4`  
**Modalidad de ejecución:** **Trabajo individual estrictamente secuencial** (`6B.0 -> 6B.1 -> 6B.2 -> 6B.3 -> 6B.4`, sin división en paralelo Daniel/Dillan ni numeración cruzada)  
**Insumos base (solo lectura):** `data/processed/homi_final.parquet` (`38,565` eventos continentales), `data/processed/homi_final.gpkg`, **los 6 artefactos verificados de `data/processed/fase6a/`** (incluidos `panel_nacional_mensual.parquet`, `panel_provincial_mensual.parquet`, tasas cantonales y `unidades_cantonales_continental.gpkg`), y la referencia aislada `data/processed/homi_galapagos_referencia.parquet`  
**Configuración y salidas comprometidas:** constantes centralizadas en `src/ingesta/config.py` (sección `# ======== FASE 6B ========`), artefactos en `data/processed/fase6b/`, figuras en `reports/figures/eda/`, reporte `reports/eda/reporte_eda_espaciotemporal_6b.md` y opción de exportar `reports/eda/inspeccion_visual_fase6b.xlsx` (Excel multipestaña de inspección visual en `6B.4`).

```mermaid
flowchart LR
    B0["6B.0 Setup ✅\nconfig.py (FASE 6B)\nrequirements.txt + .venv"] --> B1["6B.1 Temporal 🟣\nanalisis_temporal.py\nCatálogo hitos · MS/QS/YS\nSTL · PELT · hora×día"]
    B1 --> B2["6B.2 Espacial 🟣\nanalisis_espacial.py\nH3 ~1 km + UTM 17S (8 GB)\nKDE · K/L Ripley · Gi* · Moran/LISA"]
    B2 --> B3["6B.3 Correlaciones (OE1) 🟣\ncorrelaciones_exogenas.py\nACF/PACF/CCF k=1..12 · VIF\nInternos + anio <= ANIO_TEST - 1"]
    B3 --> B4["6B.4 Cierre y Orquestación 🟣\nejecutar_fase6b.py · tests\nExcel multipestaña opcional\nMenú main.py + README.md"]
```

#### 6B.0 Setup de Fase 6B (`src/ingesta/config.py`, `requirements.txt` y `.venv`) ✅

- **Configuración centralizada (`src/ingesta/config.py`):** toda la parametrización de Fase 6B vive en su propia sección final delimitada por `# ============================================================================` (`FASE 6B: EDA ESPACIOTEMPORAL Y CORRELACIONES`), definiendo `ANIO_CORTE_ANALISIS = 2023`, `ANIO_TEST = 2024`, `ANIO_MAX_CORRELACIONES_FASE6B = ANIO_TEST - 1`, `DATA_PROCESSED_FASE6B_DIR = data/processed/fase6b`, `REPORTS_FIGURES_EDA_DIR = reports/figures/eda`, `H3_RESOLUCION_FASE6B = 8` y nombres de salida base sin alterar Fases 1–5 ni Fase 6A.
- **Entorno `.venv` y `requirements.txt`:** las 10 librerías de Fase 6B (`scipy`, `seaborn`, `libpysal`, `esda`, `pointpats`, `h3`, `ruptures`, `statsmodels`, `plotly`, `folium`) quedan instaladas en `.venv`, registradas con versiones exactas bajo `# ======== FASE 6B ========` en `requirements.txt` y verificadas sin regresiones contra la suite completa `pytest`.

#### 6B.1 Análisis Temporal (`src/eda_espaciotemporal/analisis_temporal.py`)

1. **Catálogo mensual de hitos de seguridad (`catalogo_hitos_seguridad_mensual.parquet`):** tabla mensual alineada (`2010-01` a `2024-12`) con intervenciones e hitos institucionales verificables (confinamiento COVID-19 `2020`, crisis carcelaria `2021–2023`, Estados de Excepción y declaratoria de Conflicto Armado Interno `2024`) incorporada en el arranque del módulo temporal.
2. **Agregación multirresolución con ceros explícitos:** construcción de series regulares **mensuales (`MS`)**, **trimestrales (`QS`)** y **anuales (`YS`)** garantizando completitud cronológica (`0` explícito en periodos sin eventos).
3. **Descomposición `STL` y quiebres `PELT`:** descomposición *Seasonal-Trend decomposition using Loess* (`STL`) y detección formal de cambios de régimen con `ruptures` (`PELT`), contrastando objetivamente los puntos de quiebre detectados frente al catálogo mensual de hitos de seguridad.
4. **Ritmos circadianos y semanales:** mapa de calor `dia_semana × hora_aproximada` (y cortes complementarios por `tipo_arma`, `zona_tipo` y `lugar_especifico`) exportados en `reports/figures/eda/`.

#### 6B.2 Mallas Finas y Análisis Espacial (`src/eda_espaciotemporal/analisis_espacial.py`)

> [!TIP]
> **Reproyección métrica (`EPSG:32717`) y presupuesto estricto de 8 GB RAM:** Todo cálculo métrico de mallas, anchos de banda Kernel (`KDE`), radios en metros de las funciones $K$/$L$ de Ripley y matrices de pesos espaciales se ejecuta sobre **`EPSG:32717` (WGS84 / UTM Zona 17S, metros)**, acotando **H3 (~1 km), cuadrícula UTM 17S, KDE y K/L de Ripley a celdas activas y focos urbanos principales** para evitar matrices $O(n^2)$ o grillas vacías sobre todo el país en laptops de 8 GB RAM.

| Nivel / Técnica Espacial | Formulación / Especificación | Librería en Python | Salida y Control de Memoria (8 GB RAM) |
|---|---|---|---|
| **Malla H3 (~1 km) + Cuadrícula UTM 17S** | Hexágonos Uber H3 resolución `8` ($\approx 0.74\text{ km}^2$, arista $\approx 460\text{ m}$) + contraste con cuadrícula regular métrica ($1\text{ km} \times 1\text{ km}$ en `EPSG:32717`). | `h3` + `geopandas` + `shapely` | `data/processed/fase6b/unidades_espaciales_h3.gpkg` acotado estrictamente a **celdas activas y focos urbanos principales** (ej. Guayaquil, Durán, Quito, Esmeraldas, Machala, Manta, Quevedo). |
| **Densidad Kernel (`KDE`)** | $\hat{f}_h(s) = \frac{1}{n h^2} \sum_{i=1}^{n} K\!\left(\frac{\|s - s_i\|}{h}\right)$ con selección objetiva de ancho de banda $h$ en `EPSG:32717`. | `scipy.stats` / `scikit-learn` + `geopandas` | Superficies continuas y zooms en focos urbanos principales (`reports/figures/eda/kde_*.png`). |
| **Agrupamiento Multi-distancia: $K$ y $L$ de Ripley** | $\hat{K}(r) = \hat{\lambda}^{-1} \frac{1}{n} \sum_{i \neq j} \mathbb{I}(\|s_i - s_j\| \le r)$ y $\hat{L}(r) = \sqrt{\hat{K}(r)/\pi} - r$ con envolventes Monte Carlo bajo *CSR*. | `pointpats` (`PySAL`) | Acotado a focos urbanos principales para demostrar *clustering* multi-escala frente al azar y fundamentar `Hawkes` / `LGCP`. |
| **Detección Estadística de Hotspots: Getis-Ord $G_i^*$** | $G_i^* = \frac{\sum_j w_{ij} x_j - \bar{X}\sum_j w_{ij}}{S \sqrt{[n\sum_j w_{ij}^2 - (\sum_j w_{ij})^2]/(n-1)}}$ con permutaciones condicionales (`seed=42`) y corrección FDR. | `esda.getisord.G_Local` (`PySAL`) | Clasifica los `218` cantones de Fase 6A y celdas H3 activas en *Hotspot* ($p < 0.01, 0.05$) o *Coldspot*. |
| **Autocorrelación Espacial: $I$ de Moran Global y LISA** | $I = \frac{n}{\sum_i \sum_j w_{ij}} \frac{\sum_i \sum_j w_{ij}(x_i - \bar{x})(x_j - \bar{x})}{\sum_i (x_i - \bar{x})^2}$ con matriz `Queen` ($W$ estandarizada por filas). | `libpysal` + `esda.moran` | Cuantifica el contagio territorial sobre los `218` cantones de Fase 6A y cuadrantes LISA (`Alto-Alto`, `Bajo-Bajo`, `Alto-Bajo`, `Bajo-Alto`), justificando $W \cdot y_{t-1}$ en Fase 7. |

#### 6B.3 Correlaciones y Covariables Exógenas (`src/eda_espaciotemporal/correlaciones_exogenas.py` — Cumple OE1)

> [!IMPORTANT]
> **Candado estricto anti-*data leakage* (`anio <= ANIO_TEST - 1`):** Todo cálculo de `ACF`, `PACF`, `CCF`, `VIF` y caracterización de covariables en `6B.3` aplica obligatoriamente el filtro **`anio <= ANIO_TEST - 1`** (`<= 2023` con `ANIO_TEST = 2024`, o `<= 2022` si se parametriza `--anio-test 2023`), evitando cualquier fuga de información del año de prueba hacia la selección exploratoria de variables y rezagos.

1. **Dependencia temporal y cruzada (`ACF`, `PACF`, `CCF k=1..12`):** calcula con `statsmodels.tsa.stattools` autocorrelaciones seriales (`ACF`/`PACF`) y correlaciones cruzadas rezagadas **`CCF` para $k = 1 \dots 12$ meses** entre los paneles verificados de Fase 6A (`panel_nacional_mensual.parquet`, `panel_provincial_mensual.parquet`), el catálogo de hitos y las tasas/conteos de homicidios.
2. **Control de multicolinealidad (`VIF`) por escala nativa:** evalúa `variance_inflation_factor` respetando estrictamente la escala natural de cada serie (escala nacional para IPC/REESS nacional y escala provincial para empleo privado/público de las `23` provincias, sin pseudorreplicación).
3. **Indicadores internos derivados de `homi_final.parquet`:** incorpora agregaciones mensuales de composición del fenómeno delictivo (proporción de arma de fuego `tipo_arma == "FUEGO"`, participación de `SICARIATO` y `ASESINATO`, proporción en `VIA PUBLICA`, franja nocturna y edad mediana de las víctimas), todas filtradas a `anio <= ANIO_TEST - 1`.

#### 6B.4 Cierre y Orquestación de Fase 6B (`ejecutar_fase6b.py`, pruebas, Excel opcional, `main.py` y `README.md`)

1. **Orquestador CLI reproducible (`src/eda_espaciotemporal/ejecutar_fase6b.py`):** encadena en proceso `6B.1 -> 6B.2 -> 6B.3`, consolida `reports/eda/reporte_eda_espaciotemporal_6b.md` y libera RAM con `gc.collect()` entre etapas.
2. **Opción de Excel multipestaña de inspección visual:** bandera opcional CLI (ej. `--exportar-excel`) que genera `reports/eda/inspeccion_visual_fase6b.xlsx` vía `openpyxl` con pestañas limpias (series, quiebres/hitos, estadísticos espaciales y matriz de correlaciones/VIF OE1) para revisión rápida del tutor sin reemplazar Parquet/GPKG/MD como fuentes canónicas.
3. **Pruebas e integración al proyecto:** suite automatizada dedicada en `tests/test_eda_espaciotemporal.py` (incluyendo verificación estricta del filtro `anio <= ANIO_TEST - 1` y determinismo), integración de Fase 6B al menú/CLI de `main.py` y actualización de `README.md`.

---

### 🔵 FASE 7 — Modelado Multivariante y Espacio-Temporal (`src/modelado/`)
**Corresponde a:** Plan de Tesis — Fase de Investigación 3 (Sección 9.2) y Marco Teórico (Secciones 8.3–8.4) · **Cumple:** **Objetivo Específico 2 (OE2)** · **Hito:** `H5` (`5+` modelos documentados)  
**Salidas comprometidas:** `data/processed/panel_espaciotemporal.parquet`, bitácora de experimentos en `MLflow` y modelos serializados en `models/`

```mermaid
flowchart TD
    P70["homi_final.parquet +\nunidades_espaciales_h3.gpkg +\ndata/external/"] --> P71["7.1 Panel Espacio-Temporal\ny Exógenas sin Data Leakage\n(lags t-p · W·y_{t-1} · tasas 100k)"]
    P71 --> P72["7.2 Diagnóstico Estadístico Previo\nADF / KPSS · Granger · Johansen\nSelección AIC/BIC · Control VIF"]
    P72 --> FA["7.3a Baselines\nSeasonal Naive · SARIMA"]
    P72 --> FB["7.3b Econométricos Clásicos\nSARIMAX · VAR/VARX · VECM"]
    P72 --> FC["7.3c Procesos Puntuales / Riesgo\nHawkes (ETAS) · Cox Log-Gaussiano (LGCP)"]
    P72 --> FD["7.3d IA / Deep Learning y ML\nLSTM · GRU · Transformer/TFT\n+ LightGBM/XGBoost (SHAP)"]
    FA --> MLF["7.4 Tracking Reproducible MLflow\nSemillas fijas (seed=42) · Artefactos en models/"]
    FB --> MLF
    FC --> MLF
    FD --> MLF
```

#### 7.1 Construcción del Panel Espacio-Temporal e Integración de Exógenas (`panel_multivariante.py`, `exogenas.py`)

Construye el tensor/panel unificado $Y_{i,t}$ (conteo de homicidios y tasa estandarizada por `100,000` habitantes según proyecciones INEC para cada unidad espacial $i$ e instante $t$) junto con la matriz de regresores $X_{i,t}$:

1. **Rezagos autorregresivos temporales:** $y_{i, t-1}, y_{i, t-2}, \dots, y_{i, t-p}$ y rezago estacional $y_{i, t-12}$.
2. **Rezagos espaciales de contagio territorial ($W \cdot y_{t-1}$):** promedio ponderado de la incidencia en unidades vecinas en $t-1$ usando la matriz $W$ de `libpysal` derivada de `nxcantones.shp` o de la vecindad hexagonal H3.
3. **Covariables internas estrictamente rezagadas ($t-1 \dots t-p$):** proporción de arma de fuego, proporción en vía pública, proporción de sicariato/asesinato y horario nocturno.
4. **Variables deterministas e intervenciones estructurales:** codificación cíclica de calendario ($\sin/\cos$), feriados nacionales, dummies de confinamiento COVID-19 (`2020`), crisis penitenciaria (`2021–2023`) y Estados de Excepción / Conflicto Armado Interno (`2024`).
5. **Indicadores socioeconómicos y de seguridad (`data/external/`):** alineados temporalmente sin interpolación que utilice datos futuros.

> [!WARNING]
> **Candado anti-*Data Leakage*:** Todo escalador (`StandardScaler` / `RobustScaler`), transformación Box-Cox/$\log(1+y)$, matriz de cointegración o imputación estadística se ajusta (`fit`) **únicamente sobre el subconjunto de entrenamiento** de cada pliegue temporal y solo se aplica (`transform`) sobre validación y prueba. Ninguna covariable observada en $t$ derivada de los propios homicidios puede ingresar sin rezago.

#### 7.2 Diagnóstico Estadístico Previo al Modelamiento (`diagnostico_previo.py`)

| Prueba / Criterio | Implementación Técnica | Decisión de Arquitectura que Gobierna |
|---|---|---|
| **Estacionariedad conjunta (`ADF` + `KPSS`)** | `statsmodels.tsa.stattools.adfuller` ($H_0$: raíz unitaria) + `kpss` ($H_0$: estacionariedad). | Determina el orden de integración $d \in \{0, 1\}$ para `SARIMAX` y si las series entran en niveles o diferencias en `VAR`. |
| **Causalidad de Granger** | `grangercausalitytests` bidireccional entre provincias/regiones e indicadores de seguridad. | Filtra qué series poseen poder predictivo antecedente real y sustenta las variables endógenas del sistema vectorial. |
| **Cointegración de Johansen** | `coint_johansen` (estadísticos de traza y valor propio máximo) sobre series $I(1)$. | Define objetivamente si corresponde ajustar un **`VECM`** (cuando existe rango de cointegración $r \ge 1$) o un **`VAR` en primeras diferencias** ($r = 0$). |
| **Orden de rezagos y parsimonia (`AIC`, `BIC`, `HQIC`, `VIF`)** | Selección del orden $p$ óptimo y cálculo de `variance_inflation_factor` ($\text{VIF} < 5\text{–}10$). | Previene sobreparametrización en sistemas multivariantes con muestras mensuales acotadas ($T = 168$ o $180$). |

#### 7.3 Arquitectura de Entrenamiento Comparativo por Familias (Secciones 8.3, 8.4 y 9.2 del Plan)

Para garantizar una comparación científica imparcial, las **4 familias de modelos** comparten exactamente las mismas particiones cronológicas (`80%` entrenamiento / `20%` validación en desarrollo + `forward chaining`) y generan salidas comparables (pronóstico puntual, distribución/intervalos probabilísticos y superficie espacial de riesgo):

| Familia | Modelos a Implementar | Rol Científico en la Tesis | Especificación Técnica de Implementación |
|---|---|---|---|
| **a) Baselines** (`baselines.py`) | `Seasonal Naive` ($y_{i,t-12}$), `SARIMA` / `ETS` | **Piso mínimo de referencia:** cuantifica la ganancia real aportada por las covariables multivariantes y la complejidad no lineal. | `statsmodels.tsa.statespace.SARIMAX` sin exógenas + distribución predictiva paramétrica gaussiana/Poisson para evaluar también `CRPS`. |
| **b) Econometría Multivariante Clásica** (`econometricos.py`) | **`ARIMAX` / `SARIMAX`**, **`VAR` / `VARX`**, **`VECM`** | **Interpretabilidad estructural y equilibrio dinámico:** permite auditar elasticidades, **Funciones de Impulso-Respuesta (IRF)** y **Descomposición de Varianza del Error (FEVD)** entre territorios e indicadores. | `statsmodels` (`SARIMAX`, `VAR`, `VECM`) con errores estándar robustos e intervalos analíticos/bootstrap al `80%` y `95%`. |
| **c) Procesos Puntuales Espacio-Temporales y Riesgo** (`procesos_puntuales.py`) | **Proceso Auto-Excitante tipo `Hawkes` / `ETAS`** y **Proceso de Cox Log-Gaussiano (`LGCP`)** (+ contraste geoestadístico con *Kriging* de tasas) | **Localización fina de hotspots dinámicos:** captura el fenómeno de *repetición cercana* / contagio espacio-temporal ($\lambda(s,t) = \mu(s) + \sum_{t_k < t} g(t - t_k, \|s - s_k\|)$, Mohler et al., 2011/2014) y la heterogeneidad espacial latente doblemente estocástica (González et al., 2020). | Estimación de intensidad condicional sobre malla H3 / coordenadas UTM (`EPSG:32717`) mediante máxima verosimilitud en `PyTorch`/`SciPy` para `Hawkes` y aproximación de campo aleatorio gaussiano latente Poisson log-lineal / `pykrige` para `LGCP`, produciendo mapas de probabilidad de ocurrencia por celda. |
| **d) Inteligencia Artificial: Deep Learning y ML** (`ia_deep_learning.py`) | **`LSTM`**, **`GRU`**, **Modelos con Atención (`Transformer` / `TFT`)** y retador tabular **`LightGBM` / `XGBoost` (+ `SHAP`)** | **Captura de no linealidades e interacciones de largo alcance:** modela dependencias complejas multi-horizonte y cambios abruptos de régimen en paneles multiprovinciales/multicelda. | Entrenamiento global sobre panel espacio-temporal en `PyTorch` (`LSTM`, `GRU`, `Transformer`/`TFT` con pérdida cuantílica o Binomial Negativa/Poisson para salidas probabilísticas) y contraste con `LightGBM`/`XGBoost` explicados mediante valores `SHAP` temporales. |

#### 7.4 Trazabilidad de Experimentos con `MLflow` y Registro de Modelos (`tracking_mlflow.py`, `models/`)

- Cada corrida registra automáticamente en **`MLflow`**: familia y arquitectura, hiperparámetros, ventana temporal (`ANIO_TEST = 2023` o `2024`), lista exacta de exógenas activas, hash del dataset de entrada, semilla global (`seed = 42`), tiempos de cómputo y métricas de validación.
- Los modelos campeones por familia se serializan de forma reproducible en `models/` (pesos `.pt` / `.pkl` / `.txt` + archivo `metadata_modelo.json` con esquema de entrada y escaladores asociados) para consumo directo en las Fases 8 y 9 sin reentrenamiento manual.

---

### 🟠 FASE 8 — Evaluación, Validación Espaciotemporal y Selección del Modelo (`src/evaluacion/`)
**Corresponde a:** Plan de Tesis — Fase de Investigación 4 (Sección 9.2) y Marco de Validación (Sección 8.5) · **Cumple:** **Objetivos Específicos 3 y 4 (OE3 y OE4)** · **Hito:** `H6`  
**Salidas comprometidas:** tablas comparativas, pruebas de hipótesis, mapas de aciertos/errores y pronósticos finales con límites de validez en `reports/evaluacion/` y `data/processed/predicciones_espaciotemporales.parquet`

```mermaid
flowchart LR
    M80["Modelos Entrenados\n(4 Familias en models/)"] --> V81["8.1 Doble Esquema de Validación\n• Temporal: Forward Chaining + Hold-out (ANIO_TEST)\n• Espacial: Spatial Block CV + Buffers"]
    V81 --> MC["8.2a Métricas Continuas\nMAE · RMSE · MAPE · MASE · WAPE"]
    V81 --> MP["8.2b Métricas Probabilísticas\nCRPS · Log-score · Cobertura 80%/95%"]
    V81 --> MH["8.2c Métricas de Hotspots\nPrecisión · Recall · F1 · PAI · RRI"]
    MC --> S83["8.3 Contraste Estadístico y Selección\nDiebold-Mariano · Diagnóstico Residuos\nTablas y Mapas Cap. IV + Alcances/Límites (OE4)"]
    MP --> S83
    MH --> S83
```

#### 8.1 Esquema Estricto de Validación sin Fuga de Información (`esquemas_validacion.py`)

Siguiendo a Hyndman & Athanasopoulos (2021) y Roberts et al. (2017) citados en la Sección 8.5.3 del Plan:

1. **Validación Temporal tipo `Forward Chaining` (*Rolling / Expanding Forecasting Origin*):**
   - El modelo se ajusta sobre una ventana histórica inicial $[t_1, t_k]$, pronostica los horizontes $h \in \{1, 3, 6, 12\}$ pasos hacia adelante, avanza cronológicamente el origen $t_k \leftarrow t_k + \Delta$ reestimando escaladores/parámetros solo con el pasado y promedia el error en múltiples cortes.
   - **Conjunto de prueba final (*Hold-out* intocable):** reservado íntegramente para la evaluación definitiva (`ANIO_TEST = 2023` según el Plan original, más corrida espejo en `ANIO_TEST = 2024`).
2. **Validación Espacial por Bloques Geográficos (`Spatial Block Cross-Validation`):**
   - Particiona el territorio en bloques regionales/zonales contiguos (o *leave-one-region-out* con **buffers de exclusión espacial** en las fronteras del bloque de prueba para neutralizar la autocorrelación espacial de corto alcance).
   - Evalúa la capacidad de los modelos espaciales y globales (`LGCP`, `Hawkes`, `LightGBM`, `LSTM`/`TFT` global) para estimar el riesgo en sectores no observados directamente o bajo combinación espacio-tiempo (*entrenar en pasado de bloques $A$, evaluar en futuro de bloque $B$*).

#### 8.2 Implementación Completa de las 3 Familias de Métricas del Plan de Tesis (`Sección 8.5.4`)

| Familia de Evaluación | Métrica | Expresión Matemática Implementada | Regla Técnica y Criterio de Interpretación |
|---|---|---|---|
| **a) Predicción Continua** (`metricas_continuas.py`) | **MAE** | $\frac{1}{n}\sum_{i=1}^{n} \lvert y_i - \hat{y}_i \rvert$ | Error absoluto medio en número de homicidios (o puntos de tasa); robusto frente a picos extremos. |
| | **RMSE** | $\sqrt{\frac{1}{n}\sum_{i=1}^{n} (y_i - \hat{y}_i)^2}$ | Penaliza cuadráticamente subestimaciones graves durante escaladas violentas ($\text{RMSE} \ge \text{MAE}$). |
| | **MAPE** *(seguro)* | $\frac{100}{\lvert \mathcal{I}_+ \rvert}\sum_{i \in \mathcal{I}_+} \left\lvert \frac{y_i - \hat{y}_i}{y_i} \right\rvert$, $\mathcal{I}_+ = \{i : y_i > 0\}$ | Evalúa error porcentual excluyendo explícitamente celdas con $y_i = 0$ (reportando `%` de ceros excluidos y `sMAPE` complementario). |
| | **MASE / WAPE** | $\text{MASE} = \frac{\text{MAE}}{\text{MAE}_{\text{Seasonal Naive}}}$; $\text{WAPE} = \frac{\sum \lvert y_i - \hat{y}_i \rvert}{\sum \lvert y_i \rvert}$ | Métricas adimensionales inmunes a divisiones por cero; $\text{MASE} < 1$ demuestra superioridad real sobre el baseline estacional. |
| **b) Predicción Probabilística** (`metricas_probabilisticas.py`) | **CRPS** | $\text{CRPS}(F, y) = \int_{-\infty}^{+\infty} \bigl(F(z) - \mathbb{I}\{z \ge y\}\bigr)^2 \, dz$ | *Scoring rule* estrictamente propia que mide simultáneamente calibración y agudeza de toda la distribución pronosticada (equivale a `MAE` si $F$ degenera en un punto). |
| | **Log-score** | $-\log P(Y = y_{\text{obs}})$ *(conteos)* o $-\log f_Y(y_{\text{obs}})$ *(continuo)* | Penaliza severamente asignar probabilidad casi nula a eventos extremos que sí ocurrieron (menor es mejor). |
| | **Cobertura Empírica** | $\frac{1}{n}\sum_{i=1}^{n} \mathbb{I}\{y_i \in [\hat{q}_{\alpha/2, i}, \hat{q}_{1-\alpha/2, i}]\}$ | Verifica que los intervalos al `80%` y `95%` capturen empíricamente ~80% y ~95% de las observaciones reales. |
| **c) Detección Espacial de Hotspots** (`metricas_hotspots.py`) | **Precisión, Recall (*Hit Rate*) y F1** | $\text{Prec} = \frac{TP}{TP+FP}$, $\text{Rec} = \frac{TP}{TP+FN}$, $F_1 = \frac{2 \cdot \text{Prec} \cdot \text{Rec}}{\text{Prec} + \text{Rec}}$ | Evalúa la clasificación binaria de celdas/cantones críticos (ej. top $k\%$ de riesgo pronosticado vs. top $k\%$ observado). |
| | **PAI** *(Predictive Accuracy Index)* | $\text{PAI} = \frac{n_{\text{capturados}} / N_{\text{totales}}}{a_{\text{cubierta}} / A_{\text{total}}} = \frac{\text{Hit Rate}}{\text{Coverage}}$ | Estándar criminológico de eficiencia espacial (Chainey et al. / Hart & Zandbergen): cuántas veces más concentrado es el delito en la zona priorizada respecto al área total ($\text{PAI} \gg 1$). |
| | **RRI** *(Recapture Rate Index)* | $\text{RRI} = \frac{\text{Hit Rate} - \text{Coverage}}{1 - \text{Coverage}}$ | Ganancia normalizada respecto a patrullaje aleatorio ($\text{RRI} = 0$: azar; $\text{RRI} = 1$: captura perfecta en área mínima). |

#### 8.3 Contraste Estadístico, Diagnóstico de Residuos y Cierre de OE3–OE4 (`comparador_estadistico.py`)

- **Significancia estadística entre modelos:** aplicación de la prueba de **Diebold-Mariano** (con corrección de Harvey-Leybourne-Newbold para muestras finitas) sobre las pérdidas diferenciales fuera de muestra.
- **Auditoría de residuos espacio-temporales:** pruebas de **Ljung-Box / Portmanteau** (ausencia de autocorrelación serial remanente), **ARCH-LM** (heterocedasticidad condicional) e **$I$ de Moran sobre residuos** (comprobando que el modelo absorbió la dependencia espacial).
- **Entregables directos para el Capítulo IV y cumplimiento de OE4:** generación automatizada de tablas comparativas (`.csv` / `.md` / `.tex`), curvas de calibración, curvas `PAI` vs. `% área cubierta`, mapas finales de estimación espacio-temporal y documento explícito de **alcances, supuestos y limitaciones de validez** (no causalidad, sensibilidad a quiebres de régimen y subregistro) en `reports/evaluacion/`.

---

### 🟢 FASE 9 — Prototipo Académico: Backend API + Frontend Interactivo + Despliegue (`app/`)
**Corresponde a:** Plan de Tesis — Fase de Investigación 5 (Sección 9.2) y Arquitectura de Visualización (Sección 8.6) · **Cumple:** **Objetivo Específico 5 (OE5)** · **Hitos:** `H7` y `H8`  
**Stack oficial:** `FastAPI` (`app/backend/`) + `Streamlit` (`app/frontend/`) + `Folium` / `Plotly` + `Docker` → **Hugging Face Spaces**

```mermaid
flowchart LR
    subgraph CapaDatos["Artefactos Versionados (Solo Lectura)"]
        D1["homi_final.parquet / .gpkg\n(38,565 continentales)"]
        D2["homi_galapagos_referencia.parquet\n(2 insulares validados)"]
        D3["models/ + predicciones_espaciotemporales.parquet\n+ reports/evaluacion/"]
    end

    subgraph Backend["app/backend/ (FastAPI REST · Puerto 8000)"]
        API["Endpoints Tipados (Pydantic / OpenAPI)\n• GET /api/v1/health\n• GET /api/v1/historico/continental\n• GET /api/v1/historico/galapagos\n• GET /api/v1/modelos/metricas\n• GET /api/v1/predicciones/series\n• GET /api/v1/predicciones/hotspots"]
    end

    subgraph Frontend["app/frontend/ (Streamlit UI · Puerto 8501)"]
        UI1["Mapas de Calor Dinámicos y Hotspots\n(Folium / Plotly · Cantones y Malla H3)"]
        UI2["Series Temporales Interactivas\n+ Intervalos 80% / 95%"]
        UI3["Filtros Multicriterio\nUbicación · Periodo · Delito · Arma"]
        UI4["Tablero Comparativo de Modelos\nMAE · RMSE · CRPS · PAI · RRI"]
    end

    subgraph Cloud["Contenedorización y Cloud"]
        HF["Dockerfile Reproducible\nHugging Face Spaces (Docker SDK)"]
    end

    D1 --> API
    D2 --> API
    D3 --> API
    API <-->|"HTTP / JSON"| UI1
    API <-->|"HTTP / JSON"| UI2
    UI3 --> UI1
    UI3 --> UI2
    API <-->|"HTTP / JSON"| UI4
    Backend -.-> HF
    Frontend -.-> HF
```

#### 9.1 Arquitectura del Backend REST (`app/backend/` — FastAPI)

| Endpoint REST | Método y Parámetros Principales | Respuesta / Responsabilidad Técnica |
|---|---|---|
| `/api/v1/health` | `GET` | Estado del servicio, versión del modelo activo, corte temporal (`2023`/`2024`) y verificación de artefactos cargados. |
| `/api/v1/historico/continental` | `GET ?provincia=&canton=&anio_ini=&anio_fin=&tipo_delito=&tipo_arma=` | Devuelve agregaciones temporales y espaciales del universo continental (`38,565` registros) sin exponer datos personales sensibles. |
| `/api/v1/historico/galapagos` | `GET` | Expone de forma transparente pero aislada la referencia insular (`homi_galapagos_referencia.parquet`, `2` registros) y su nota metodológica. |
| `/api/v1/modelos/metricas` | `GET ?familia=&esquema_validacion=&anio_test=` | Entrega la tabla comparativa auditada de las 4 familias de modelos (`MAE`, `RMSE`, `MAPE`, `MASE`, `CRPS`, `Log-score`, `Precisión`, `Recall`, `F1`, `PAI`, `RRI`). |
| `/api/v1/predicciones/series` | `GET ?territorio=&modelo=&horizonte=` | Retorna la serie histórica observada junto con el pronóstico puntual y las bandas de predicción al `80%` y `95%`. |
| `/api/v1/predicciones/hotspots` | `GET ?periodo=&zona=&umbral_cobertura=` | Devuelve GeoJSON ligero de cantones o hexágonos H3 con intensidad/probabilidad estimada, clasificación de hotspot y `PAI`/`RRI` alcanzado. |

#### 9.2 Interfaz Interactiva de Usuario (`app/frontend/` — Streamlit)

1. **Mapas de calor dinámicos y visor de hotspots (`Folium` / `Plotly`):** conmutador entre densidad histórica `KDE`, clasificación `Getis-Ord Gi*` y riesgo predicho por los modelos espacio-temporales, incluyendo vista opcional dedicada del archipiélago de Galápagos.
2. **Explorador interactivo de series multivariantes:** curvas comparativas (observado vs. predicho por cada familia de modelos), sombreado de intervalos probabilísticos y marcadores verticales de hitos/quiebres estructurales.
3. **Barra lateral de filtros sincronizados:** provincia, cantón/zona H3, ventana temporal (`2010–2023` o `2010–2024`), modalidad delictiva (`tipo_delito`) y tipo de arma (`tipo_arma`).
4. **Panel comparativo de evaluación y ética académica:** ranking interactivo por métrica, aviso visible de **uso exclusivamente académico** (Sección 7 y 9.4 del Plan) y cumplimiento estricto de la **Ley Orgánica de Protección de Datos Personales (LOPDP, 2021)**: cero identificadores nominales, agregación espacial segura y presentación explícita de alcances y limitaciones.

#### 9.3 Estrategia de Contenedorización y Despliegue en Hugging Face Spaces (`Dockerfile`)

- **Desarrollo local desacoplado:** `docker-compose.yml` levanta `backend` (`uvicorn app.backend.main:app --port 8000`) y `frontend` (`streamlit run app/frontend/Home.py --server.port 8501`) comunicados por red interna, cubiertos por pruebas automatizadas con `fastapi.testclient.TestClient` en `tests/test_api_prototipo.py`.
- **Despliegue gratuito/académico en Hugging Face Spaces (Docker SDK, puerto `7860`):** un `Dockerfile` multi-etapa ligero (basado en `python:3.13-slim`, instalando solo dependencias de inferencia y sirviendo los artefactos precomputados/modelos livianos sin requerir GPU en producción) inicia `FastAPI` en segundo plano local (`127.0.0.1:8000`) y expone `Streamlit` en `0.0.0.0:7860` (o mediante proxy inverso), garantizando un enlace público reproducible para el tribunal evaluador (Hito `H7`).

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

    # ── FASE 5: Etiquetado Final, Exportación, Trazabilidad Insular, Auditoría y Mapas ──
    ejecutar_exportacion_final(
        df_georreferenciado=df_georreferenciado,
        mapa_cantones=mapa,
        df_insular=df_insular,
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
python -m src.visualizacion.mapa_diagnostico  # Genera mapas continental e insular (Galápagos)
python -m src.validacion_geo.insular          # Valida y exporta homi_galapagos_referencia.parquet

# Ejecución autónoma de submódulos y orquestador de Fase 6A
python -m src.eda_espaciotemporal.auditar_exogenas       # Genera reports/eda/auditoria_exogenas_raw.md
python -m src.eda_espaciotemporal.unidades_espaciales    # Genera población, tasas y capa 218 cantones
python -m src.eda_espaciotemporal.series_exogenas        # Genera panel_nacional_mensual y panel_provincial_mensual
python -m src.eda_espaciotemporal.ejecutar_fase6a        # Orquesta Etapas 2 y 3 (opcional --incluir-auditoria)

# Suite completa de pruebas automatizadas (218 tests: 124 Fases 1–5 + 68 Fase 6A + 26 main.py)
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

### ¿Por qué la región insular (Galápagos) se valida y mapea en un flujo paralelo de referencia?
- **Aislamiento espacial y econométrico frente al universo continental (`38,565` registros):** El archipiélago de Galápagos se ubica a ~1,000 km de la costa continental, carece de contigüidad terrestre con las `23` provincias continentales (crucial al construir matrices de pesos espaciales $W$ para rezagos $W y_{t-1}$ en la Fase 6) y registra únicamente `2` eventos en 15 años (`2017` y `2020`, ambos en `SANTA CRUZ`, es decir, >98% de meses en cero). Incorporarlo en `homi_final.parquet` distorsionaría tanto la escala cartográfica del mapa nacional como el modelado de series temporales multivariantes continentales.
- **Trazabilidad espacial y visual íntegra sin contaminar el balance contable:** En lugar de dejar invisibles esos `2` registros tras su respaldo en Fase 3 (`data/interim/homi_insular_excluido.parquet`), el flujo paralelo dedicado (`cargar_mapa_galapagos()`, `validar_registros_galapagos()` y `generar_mapa_galapagos()`) valida sus coordenadas en `EPSG:4326` contra los `3` polígonos cantonales insulares (`2/2` confirmados en `SANTA CRUZ`), exporta una tabla limpia independiente (`data/processed/homi_galapagos_referencia.parquet`), genera su propia figura diagnóstica a `300 DPI` (`reports/figuras/mapa_diagnostico_galapagos.png`) y registra la sección separada `trazabilidad_insular_galapagos` en `reports/auditoria_pipeline.json` y `reports/auditoria_pipeline.md` sin alterar las tres ecuaciones de balance continental.

### Optimización del `sjoin` y equivalencia de `sf_use_s2(FALSE)`
- GeoPandas opera sobre **GEOS** (geometría planar) por defecto, replicando el comportamiento de `sf_use_s2(FALSE)` en R sin configuración extra.
- Reemplazar el bucle `for` cantón por cantón por un único `gpd.sjoin(..., predicate="intersects")` con índice espacial R-tree reduce la complejidad de $O(n \times m)$ a $O(n \log m)$, ejecutando todo el pipeline de Fases 1 a 5 en pocos segundos.

### ¿Por qué la Fase 6A construye la capa continental en `EPSG:32717` y tasas mensuales crudas no anualizadas?
- **Continuidad topológica y métrica (`218` cantones sin huecos):** Disolver las 3 ex-ZND (`9001`, `9003`, `9004`) y recodificar La Concordia (`0808 → 2302`) directamente sobre `EPSG:32717` (UTM 17S en metros) garantiza áreas y matrices de contigüidad Queen/Rook exactas para **Fase 6B** sin distorsión angular; al superponer puntos de `homi_final.gpkg` (`EPSG:4326`), se reproyecta explícitamente con `.to_crs(...)`.
- **Separación de datos base frente a modelado estadístico:** `poblacion_cantonal_2010_2035.parquet` conserva los `221` cantones oficiales (`es_galapagos`), mientras que los paneles de tasas (`218` cantones) guardan `homicidios`, `poblacion` y `tasa_mensual_no_anualizada_100k` (sin factor `×12` ni suavizado Bayesiano) para preservar exactitud aditiva (`sum(meses) == tasa_anual_100k`) y dejar cualquier suavizado o ajuste estadístico a las Fases 6B y 7.

### ¿Por qué Fase 6B centraliza su configuración en `src/ingesta/config.py`, acota H3/KDE/Ripley y filtra `anio <= ANIO_TEST - 1`?
- **Configuración única (`Single Source of Truth`):** centralizar `ANIO_CORTE_ANALISIS = 2023`, `ANIO_TEST = 2024`, `DATA_PROCESSED_FASE6B_DIR`, `REPORTS_FIGURES_EDA_DIR` y nombres de salida en una sección propia (`# ======== FASE 6B ========`) al final de `src/ingesta/config.py` evita dispersar rutas mágicas entre scripts y conserva intactas las secciones de Fases 1–5 y Fase 6A.
- **Presupuesto real de 8 GB RAM:** materializar una malla hexagonal H3 (~1 km) sobre todo el Ecuador continental o evaluar distancias $O(n^2)$ de KDE y $K$/$L$ de Ripley sobre 38,565 puntos sin acotación satura fácilmente equipos de 8 GB RAM; acotarlos a **celdas activas y focos urbanos principales** mantiene rigor espacial sin desbordamiento de memoria.
- **Catálogo mensual de hitos de seguridad desde el arranque:** disponer de la tabla estructurada de hitos desde el inicio de 6B permite anotar y contrastar de forma objetiva tanto los quiebres temporales (`PELT`) como las correlaciones de **OE1**.
- **Blindaje anti-*data leakage* en correlaciones (`anio <= ANIO_TEST - 1`):** calcular correlaciones exploratorias (`ACF/PACF/CCF`) o seleccionar rezagos/variables usando observaciones de `ANIO_TEST` filtraría información del conjunto de prueba hacia el diseño de Fase 7.
- **Inspección visual en cierre 6B:** ofrecer una exportación opcional en **Excel multipestaña** (`inspeccion_visual_fase6b.xlsx`) facilita la auditoría manual del tutor sin reemplazar los Parquets/GPKG ni el reporte Markdown determinista como fuentes canónicas.

---

## 7. Planificación Operativa por Sprints — Scrum Dual (Daniel y Dillan)

En concordancia con las **Secciones 9, 10, 11 y 12 del Plan de Tesis**, el desarrollo post-Fase 5 se organiza bajo una **metodología ágil Scrum simplificada para dos desarrolladores**, con Sprints quincenales (2 semanas por Sprint), *stand-ups* breves de sincronización, tablero Kanban en GitHub Projects / Trello y revisiones de cierre de Sprint junto al tutor (**PhD. Luis Felipe Borja Borja**).

### 7.1 Asignación Estratégica de Roles, Especialización y Recursos Computacionales

| Integrante | Rol Técnico Principal (Sección 11.1–11.2 del Plan) | Infraestructura Asignada (Sección 12.2) | Gobernanza Scrum Dual |
|---|---|---|---|
| **Daniel Bernardo Llumiquinga Molina** *(Autor 1)* | • Integración de fuentes oficiales externas (`INEC`, `BCE`, `MDG`, `SNAI`)<br>• Análisis exploratorio **temporal**, quiebres y correlaciones (`Fase 6`)<br>• Modelos **clásicos multivariantes** (`SARIMAX`, `VAR`/`VARX`, `VECM`) y **procesos puntuales** (`Hawkes`, `LGCP`) (`Fase 7`)<br>• Desarrollo del **Backend API REST** en `FastAPI` (`Fase 9`) y documentación técnica | Laptop Intel Core i5 (8 GB RAM, 256 GB SSD) + soporte en nube (`Google Colab Pro`) para ajuste intensivo de procesos puntuales. | **Alternancia por Sprint:** actúa como *Product Owner* en Sprints impares (`S1, S3, S5, S7`) y como *Facilitador / Revisor Técnico* en Sprints pares (`S2, S4, S6, S8`). |
| **Dillan Renato Coloma Pozo** *(Autor 2)* | • Mantenimiento del pipeline geoespacial (`Fases 1–5`) y unidades espaciales **H3 / cuadrícula**<br>• Análisis **espacial formal** (`KDE`, `K de Ripley`, `Getis-Ord Gi*`, `I de Moran` LISA) (`Fase 6`)<br>• Modelos de **Deep Learning / IA** (`LSTM`, `GRU`, `Transformer`/`TFT`) y retadores `LightGBM`/`XGBoost` + `SHAP` (`Fase 7`)<br>• Desarrollo del **Frontend interactivo** en `Streamlit` + `Folium`/`Plotly` (`Fase 9`) | Laptop AMD Ryzen 7 (16 GB RAM, 512 GB SSD, **GPU NVIDIA GTX 1660**) + `Google Colab Pro` para entrenamiento acelerado por GPU. | **Alternancia por Sprint:** actúa como *Facilitador / Revisor Técnico* en Sprints impares (`S1, S3, S5, S7`) y como *Product Owner* en Sprints pares (`S2, S4, S6, S8`). |

### 7.2 Hoja de Ruta Operativa (Fase 6B Lineal Individual y Fases 7 a 9)

> [!NOTE]
> **Ejecución individual estrictamente secuencial para la Fase 6B:** A diferencia del esquema paralelo de Sprints proyectado para Fases 7–9, la **Fase 6B** se ejecuta en secuencia individual lineal (`6B.0 -> 6B.1 -> 6B.2 -> 6B.3 -> 6B.4`) sin división en paralelo Daniel/Dillan ni numeración cruzada, reduciendo conflictos de integración y asegurando coherencia estricta entre hitos, cortes temporales y artefactos antes de pasar a modelado.

```mermaid
flowchart LR
    S0["Base Completada ✅\nFases 1–5 + Fase 6A\n218 tests aprobados"] --> S6B["FASE 6B Secuencial Individual 🟣\n6B.0 -> 6B.1 -> 6B.2 ->\n6B.3 -> 6B.4 (Hito H4)"]
    S6B --> S3["Sprints 3–5 🔵\nFASE 7: Modelado Multivariante\n4 Familias + MLflow (Hito H5)"]
    S3 --> S6["Sprint 6 🟠\nFASE 8: Evaluación Block/Forward\n3 Familias Métricas (Hito H6)"]
    S6 --> S7["Sprints 7–8 🟢\nFASE 9: FastAPI + Streamlit\nHugging Face + Tesis (Hitos H7–H8)"]

    style S0 fill:#c8e6c9
    style S6B fill:#e1bee7
    style S3 fill:#bbdefb
    style S6 fill:#ffe0b2
    style S7 fill:#b2dfdb
```

#### Secuencia Individual de Fase 6B (Orden Estricto `6B.0` a `6B.4` — Rumbo a Hito `H4`)

| Paso 6B | Estado | Módulo(s) y Entregables (*Definition of Done*) |
|---|---|---|
| **6B.0 — Setup** | ✅ Completado | Sección `FASE 6B` en `src/ingesta/config.py` (`ANIO_CORTE_ANALISIS = 2023`, `ANIO_TEST = 2024`, `DATA_PROCESSED_FASE6B_DIR`, `REPORTS_FIGURES_EDA_DIR` y salidas base), 10 librerías instaladas en `.venv` y fijadas bajo `# ======== FASE 6B ========` en `requirements.txt`, arquitectura maestra sincronizada y `218` tests en verde. |
| **6B.1 — Análisis Temporal** | 🟣 Siguiente | `analisis_temporal.py`: catálogo mensual de hitos de seguridad, series `MS/QS/YS` con ceros explícitos, descomposición `STL`, quiebres `PELT` contrastados con hitos y mapa de calor `dia_semana × hora_aproximada` en `reports/figures/eda/`. |
| **6B.2 — Mallas Finas y Análisis Espacial** | 🟣 Pendiente | `analisis_espacial.py`: malla hexagonal **H3 ~1 km** (`data/processed/fase6b/unidades_espaciales_h3.gpkg`) + cuadrícula **UTM 17S (`EPSG:32717`)** acotadas a celdas activas / focos urbanos principales (8 GB RAM), **KDE**, **K/L de Ripley**, **Getis-Ord $G_i^*$** y **Moran / LISA**. |
| **6B.3 — Correlaciones y Covariables Exógenas (OE1)** | 🟣 Pendiente | `correlaciones_exogenas.py`: `ACF`, `PACF`, **`CCF` ($k = 1..12$)**, **`VIF` por escala nativa**, indicadores internos derivados de `homi_final.parquet` y filtro estricto **`anio <= ANIO_TEST - 1`** para garantizar cero *data leakage*. |
| **6B.4 — Cierre y Orquestación (`Hito H4`)** | 🟣 Pendiente | `ejecutar_fase6b.py`, suite `tests/test_eda_espaciotemporal.py`, reporte `reports/eda/reporte_eda_espaciotemporal_6b.md`, **Excel multipestaña opcional de inspección visual** (`inspeccion_visual_fase6b.xlsx`) e integración al menú de `main.py` y `README.md` (**OE1 completado**). |

#### Hoja de Ruta Proyectada de Sprints (Fases 7 a 9)

| Sprint (Duración) | Fase / Hito | Responsabilidades **Daniel (Autor 1)** | Responsabilidades **Dillan (Autor 2)** | Trabajo Conjunto y *Definition of Done (DoD)* |
|---|---|---|---|---|
| **Sprint 3** *(2 sem)* | **Fase 7 (Parte 1)** · Base `OE2` | Construcción de `exogenas.py` y `diagnostico_previo.py` (`ADF/KPSS`, causalidad de `Granger`, cointegración de `Johansen`, selección `AIC/BIC` y control `VIF`). Implementación de `baselines.py` (`Seasonal Naive`, `SARIMA`). | Construcción de `panel_multivariante.py` (tasas por `100k` hab., rezagos espaciales $W \cdot y_{t-1}$, ventanas sin *data leakage*) y configuración del servidor/bitácora local de **`MLflow`** (`tracking_mlflow.py`). | Contrato único de entrada/salida para todos los modelos, verificación de ausencia total de *leakage* en `tests/test_modelado.py` y registro de baselines en `MLflow`. |
| **Sprint 4** *(2 sem)* | **Fase 7 (Parte 2)** · Rumbo a `H5` | Implementación y ajuste en `econometricos.py` (**`ARIMAX`/`SARIMAX`**, **`VAR`/`VARX`** con `IRF`/`FEVD`, y **`VECM`**) + inicio de `procesos_puntuales.py` (proceso auto-excitante **`Hawkes` / `ETAS`**). | Implementación y entrenamiento en GPU de redes recurrentes en `ia_deep_learning.py` (**`LSTM`** y **`GRU`** multivariantes con salidas probabilísticas/cuantílicas) + retador tabular **`LightGBM`/`XGBoost`**. | Revisión cruzada de hiperparámetros, validación temporal `80/20` consistente y serialización de artefactos intermedios en `models/`. |
| **Sprint 5** *(2 sem)* | **Fase 7 (Cierre)** · **Hito H5** | Implementación y calibración del **Proceso de Cox Log-Gaussiano (`LGCP`)** / kriging de intensidad espacial en `procesos_puntuales.py` sobre zonas/malla H3. Documentación matemática en Cap. III. | Implementación de arquitectura basada en atención (**`Transformer` / `Temporal Fusion Transformer — TFT`**) y análisis de explicabilidad **`SHAP`** en `ia_deep_learning.py`. | Consolidación de **5+ modelos entrenados y auditados en `MLflow`** (**OE2 completado**), congelamiento de pesos candidatos en `models/` y suite `test_modelado.py` en verde. |
| **Sprint 6** *(2 sem)* | **Fase 8 (Completa)** · **Hito H6** | Implementación de `forward chaining` en `esquemas_validacion.py`, `metricas_continuas.py` (`MAE, RMSE, MAPE, MASE, WAPE`), `metricas_probabilisticas.py` (`CRPS, Log-score`, cobertura) y test de **Diebold-Mariano** + diagnóstico de residuos. | Implementación de `Spatial Block CV` con *buffers* en `esquemas_validacion.py` y `metricas_hotspots.py` (`Precisión, Recall, F1, PAI, RRI`), mapas comparativos de hotspots y superficies de error. | Ejecución del benchmark final en `ANIO_TEST = 2023` y escenario `2024`, selección empírica del modelo óptimo, redacción del **Capítulo IV** + alcances y limitaciones (**OE3 y OE4 completados**) en `reports/evaluacion/`. |
| **Sprint 7** *(2 sem)* | **Fase 9 (Parte 1)** · Rumbo a `H7` | Desarrollo completo de `app/backend/` en **`FastAPI`** (`schemas.py`, `services.py` y endpoints `/historico/continental`, `/historico/galapagos`, `/modelos/metricas`, `/predicciones/series`, `/predicciones/hotspots`) + `tests/test_api_prototipo.py`. | Desarrollo de `app/frontend/` en **`Streamlit`**: vistas interactivas de mapas de calor/hotspots (`Folium`/`Plotly`), gráficas de series con intervalos (`80%/95%`), filtros dinámicos y tablero de métricas. | Integración HTTP `Frontend ↔ Backend` vía `docker-compose.yml`, validación de anonimización (LOPDP) y tiempos de respuesta. |
| **Sprint 8** *(2 sem)* | **Fase 9 (Cierre) y Defensa** · **Hitos H7–H8** | Construcción y optimización del `Dockerfile`, despliegue reproducible en **Hugging Face Spaces**, elaboración del manual técnico de la API y co-redacción de Conclusiones/Recomendaciones (Cap. V). | Pruebas de usabilidad de la interfaz web desplegada, manual de usuario (`docs/manual_prototipo.md`), pulido editorial de figuras/mapas de toda la tesis y preparación de diapositivas de sustentación. | Verificación integral del repositorio público/académico (`pytest` 100% en verde, prototipo online operativo — **OE5 completado**), revisión final con el tutor y defensa del trabajo de titulación. |
