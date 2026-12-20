# Diagnóstico Técnico y Estadístico Inicial — Fase 6B (Análisis Exploratorio Multivariable)

**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  
**Fecha de auditoría:** 2026-12-20  
**Tipo de actividad:** Diagnóstico de solo lectura (sin modificación de código, datos ni historial Git)  
**Alcance:** Inspección integral del repositorio, auditoría empírica de los artefactos de la Fase 6A, evaluación estadística preliminar y diseño de arquitectura/plan para la Fase 6B.

---

> [!CAUTION]
> **HALLAZGO CRÍTICO DE SINCRONIZACIÓN EN GIT (BLOQUEANTE ANTES DE PROGRAMAR LA FASE 6B):**  
> Aunque el árbol de trabajo local está limpio y en la rama llamada `feat/fase6a-series-exogenas`, **su `HEAD` local apunta al commit `ba1aeab`** (`docs: comentadio del caodigo general y a revisar fase 4`, idéntico a `docs/fase4_borrador`) y **no tiene configurado seguimiento (*upstream*) remoto**.  
> Mientras tanto, la referencia remota ya descargada localmente **`origin/feat/fase6a-series-exogenas` apunta al commit `7209985`** (`feat(fase6a): cerrar series exogenas mensuales y orquestador CLI`), **15 commits por delante**, donde residen realmente las Fases 5 y 6A (código fuente, pruebas, reportes y los archivos Parquet/GeoPackage en `data/processed/fase6a/`).  
> En cumplimiento estricto de las restricciones de esta auditoría (*no cambiar de rama, no modificar archivos existentes ni realizar commits*), este diagnóstico documenta el estado real del `HEAD` local y audita empíricamente los artefactos completos de la Fase 6A directamente desde el objeto Git `origin/feat/fase6a-series-exogenas` (`7209985`) en modo solo lectura. **Antes de iniciar la codificación de la Fase 6B deberá sincronizar su rama local** (véase Sección 1.2).

---

## 1. Estado actual del repositorio

### 1.1 Identificación de rama, historial y estado de Git

| Indicador Git | Valor verificado |
| :--- | :--- |
| **Rama activa local** | `feat/fase6a-series-exogenas` |
| **Commit `HEAD` local** | `ba1aeab` (`docs: comentadio del caodigo general y a revisar fase 4`) |
| **Estado del árbol de trabajo** | Limpio (`nothing to commit, working tree clean`) |
| **Tracking remoto (*upstream*)** | **No configurado** en la rama local |
| **Referencia remota de Fase 6A** | `origin/feat/fase6a-series-exogenas` en `7209985` (`feat(fase6a): cerrar series exogenas mensuales y orquestador CLI`) |
| **Desfase local vs. remoto** | **15 commits detrás** (`ba1aeab..7209985`), que incluyen toda la Fase 5 (`feat/fase5_1.0` a `feat/fase5_1.4`) y toda la Fase 6A (`feat/fase6-1-auditoria-exogenas`, `feat/fase6a-variables-exogenas`, `feat/fase6a-series-exogenas`) |
| **Ramas locales existentes** | `main`, `develop`, `act/comentarios_main_config`, `fase2`, `fase2.1`, `feature/fase3`, `docs/fase4_borrador`, `feat/fase6a-series-exogenas` |

### 1.2 Acción correctiva requerida antes de implementar la Fase 6B

Dado que el árbol de trabajo local está limpio y `ba1aeab` es ancestro directo de `7209985`, el usuario deberá ejecutar manualmente (una vez revisado este diagnóstico):

```powershell
# 1. Vincular la rama local con su contraparte remota de Fase 6A
git branch --set-upstream-to=origin/feat/fase6a-series-exogenas feat/fase6a-series-exogenas

# 2. Avanzar en fast-forward sin crear commits de merge (preserva este reporte)
git merge --ff-only origin/feat/fase6a-series-exogenas

# 3. Verificar sincronización (debe mostrar 7209985) y crear la rama de Fase 6B
git log -n 3 --oneline
git checkout -b feat/fase6b-eda-multivariable
```

### 1.3 Estructura de carpetas y módulos (comparativa local vs. `origin/feat/fase6a-series-exogenas`)

| Componente | Estado en `HEAD` local (`ba1aeab`) | Estado en `origin/feat/fase6a-series-exogenas` (`7209985`) |
| :--- | :--- | :--- |
| `src/ingesta/` | `config.py`, `cargar_datos.py` | Igual + constantes de Fases 5 y 6A (`REPORTS_DIR`, `FIGURAS_DIR`, rutas finales) |
| `src/limpieza/` | `normalizar_texto.py`, `filtros.py` | Completo + `EGM.md` |
| `src/validacion_geo/` | `cartografia.py`, `geometrias.py`, `reparacion.py`, `ensamblaje.py` | + `insular.py` (auditoría de referencia Galápagos) |
| `src/exportacion/` | Vacío (`__init__.py`) | `exportador.py` (selección 21 cols, tipado estricto, CSV/Parquet/GPKG) |
| `src/reportes/` | `auditoria_caracteres.py`, `reporte_control.py` | + `metricas_pipeline.py` (auditoría integral JSON + Markdown) |
| `src/visualizacion/` | No existe | `mapa_diagnostico.py` (mapas continentales e insulares a 300 DPI) |
| `src/eda_espaciotemporal/` | No existe | **`auditar_exogenas.py`**, **`unidades_espaciales.py`**, **`series_exogenas.py`**, **`ejecutar_fase6a.py`** |
| `src/utils/` | `texto.py` | `texto.py` + `EGM.md` |
| Orquestadores | `main.py` (Fases 1–4) | `main.py` (Fases 1–5) + `python -m src.eda_espaciotemporal.ejecutar_fase6a` (Fase 6A) |
| `tests/` | 4 archivos (`test_ingesta`, `test_normalizar_texto`, `test_filtros`, `test_reparar_coordenadas`) | **10 archivos / 178 funciones de prueba** (`+6` suites de Fases 5 y 6A) |
| `docs/` | `diccionario_datos.md` | + `auditoria_variables_exogenas.md` y 3 documentos en `docs/designs/` |
| `reports/` | No existe | `auditoria_pipeline.{json,md}`, `fase5_zonas_no_delimitadas.md`, 3 reportes en `reports/eda/`, 2 figuras en `reports/figuras/` |
| `data/processed/fase6a/` | No existe en disco local | **6 artefactos completos** (5 Parquet + 1 GeoPackage) |

### 1.4 Inventario de pruebas automatizadas en Fase 6A (`7209985`)

| Archivo de pruebas | Fase cubierta | Pruebas (`def test_`) |
| :--- | :--- | ---: |
| `tests/test_ingesta.py` | Fase 1 (Ingesta) | 8 |
| `tests/test_normalizar_texto.py` | Fase 2 (Limpieza textual) | 26 |
| `tests/test_filtros.py` | Fase 3 (Filtros) | 25 |
| `tests/test_reparar_coordenadas.py` | Fase 4 (Validación geoespacial) | 42 |
| `tests/test_exportacion.py` | Fase 5 (Exportación y auditoría) | 12 |
| `tests/test_galapagos.py` | Fase 5 (Referencia insular) | 11 |
| `tests/test_auditar_exogenas.py` | Fase 6A (Auditoría Excel raw) | 8 |
| `tests/test_unidades_espaciales.py` | Fase 6A (Población y tasas cantonales) | 16 |
| `tests/test_series_exogenas.py` | Fase 6A (IPC, REESS y paneles) | 17 |
| `tests/test_ejecutar_fase6a.py` | Fase 6A (Orquestador CLI) | 13 |
| **Total** | **Fases 1 a 6A** | **178** |

---

## 2. Resumen de las fases implementadas

| Fase | Estado | Módulos principales | Resultado técnico verificado |
| :--- | :---: | :--- | :--- |
| **Fase 1: Ingesta y Renombrado** | Completada | `src/ingesta/config.py`, `cargar_datos.py` | Carga de `47,739` registros crudos (`2010–2025`), renombrado a 21 columnas estandarizadas y respaldo en `homi_renombrado.parquet`. |
| **Fase 2: Limpieza Textual** | Completada | `src/utils/texto.py`, `src/limpieza/normalizar_texto.py`, `src/reportes/auditoria_caracteres.py` | Normalización (`strip` + `upper` + `unidecode`) en 13 columnas de texto; auditoría Regex `[áéíóúÁÉÍÓÚñÑüÜ]` con 0 hallazgos residuales. |
| **Fase 3: Filtrado Temporal y Geográfico** | Completada | `src/limpieza/filtros.py`, `src/reportes/reporte_control.py` | Exclusión de `9,171` registros con `anio_hecho > 2024` y `2` registros insulares (Galápagos); universo continental `2010–2024` = `38,566` registros. |
| **Fase 4: Validación Geoespacial** | Completada | `src/validacion_geo/{cartografia,geometrias,reparacion,ensamblaje,insular}.py` | `sjoin` vectorizado contra `nxcantones.shp` (`EPSG:4326`), homologación de 3 ex-Zonas No Delimitadas (`9001`, `9003`, `9004`) y La Concordia (`0808 -> 2302`). Efectividad: `38,535` exactos + `30` limbo retenidos + `0` rescatados + `1` descarte irreversible = **`38,565` eventos (99.9974%)**. |
| **Fase 5: Exportación, Auditoría y Mapas** | Completada | `src/exportacion/exportador.py`, `src/reportes/metricas_pipeline.py`, `src/visualizacion/mapa_diagnostico.py` | Consolidación de 21 columnas tipadas en `homi_final.parquet`, `homi_Final_Continental_Etiquetado.csv` y `homi_final.gpkg`, respaldo insular `homi_galapagos_referencia.parquet`, auditoría contable 100% cuadrada y mapas a 300 DPI. |
| **Fase 6A: Unidades Espaciales y Series Exógenas** | Completada (`7209985`) | `src/eda_espaciotemporal/{auditar_exogenas,unidades_espaciales,series_exogenas,ejecutar_fase6a}.py` | Integración verificada de población cantonal INEC (`2010–2035`), tasas cantonales mensuales/anuales (`218` cantones), geometría oficial (`EPSG:32717`), IPC nacional BCE (base `JUL 2025–JUN 2026 = 100`) y empleo/salarios REESS INEC (8 hojas) en dos paneles mensuales balanceados sin pseudorreplicación. |

---

## 3. Archivos de datos disponibles

Todos los artefactos siguientes fueron verificados directamente desde `origin/feat/fase6a-series-exogenas` (`7209985`):

| Archivo | Ruta en repositorio | Filas | Cols | Tamaño | Llave primaria | Frecuencia / Cobertura | Nivel geográfico | Uso recomendado en Fase 6B |
| :--- | :--- | ---: | ---: | ---: | :--- | :--- | :--- | :--- |
| **`panel_nacional_mensual.parquet`** | `data/processed/fase6a/` | 180 | 30 | 50.9 KB | `['periodo']` | Mensual (`2010-01` a `2024-12`) | Nacional (homicidios 218 cont.; macro 221) | Series temporales, tendencias, estacionalidad, estacionariedad, ACF/PACF, correlaciones macro, VIF, CCF/rezagos, normalización. |
| **`panel_provincial_mensual.parquet`** | `data/processed/fase6a/` | 4,140 | 16 | 181.9 KB | `['dpa_provin', 'periodo']` | Mensual (`2010-01` a `2024-12`) | Provincial (`23` provincias continentales) | Análisis de panel, descomposición *between/within*, correlaciones intra/interprovinciales, VIF provincial, rezagos laborales provinciales, dependencia espacial provincial (disolviendo geometrías). |
| **`poblacion_cantonal_2010_2035.parquet`** | `data/processed/fase6a/` | 5,746 | 11 | 49.2 KB | `['dpa_canton', 'anio']` | Anual (`2010` a `2035`, 26 años) | Cantonal (`221` = 218 cont. + 3 Galápagos) | Referencia demográfica, ponderación poblacional y tasas suavizadas (Bayesiano Empírico). No es tabla objetivo directa. |
| **`tasas_homicidios_cantonal_mensual.parquet`** | `data/processed/fase6a/` | 39,240 | 15 | 128.0 KB | `['dpa_canton', 'anio', 'mes']` | Mensual (`2010-01` a `2024-12`) | Cantonal (`218` cantones continentales) | Análisis espaciotemporal de alta granularidad, diagnóstico de ceros (`74.98%`), volatilidad de tasas crudas, hotspots locales y autocorrelación espacial mensual/por subperiodos. |
| **`tasas_homicidios_cantonal_anual.parquet`** *(adicional)* | `data/processed/fase6a/` | 3,270 | 13 | 60.0 KB | `['dpa_canton', 'anio']` | Anual (`2010` a `2024`, 15 años) | Cantonal (`218` cantones continentales) | Dependencia espacial cantonal (Moran's I / LISA por año), mapas coropléticos anuales y trayectorias cantonales con menor ruido de ceros (`32.72%`). |
| **`unidades_cantonales_continental.gpkg`** *(adicional)* | `data/processed/fase6a/` | 218 | 3 | 16.8 MB | `['dpa_canton']` | Estática (polígonos oficiales) | Cantonal (`218` `MultiPolygon`, `EPSG:32717`) | Matrices de pesos espaciales `W` (Queen/Rook/KNN/distancia en metros) para análisis de dependencia espacial cantonal y (disuelto por `dpa_provin`) provincial. |
| **`homi_final.parquet` / `homi_final.gpkg`** *(Fase 5)* | `data/processed/` | 38,565 | 21 | 1.3 MB / 10.3 MB | `['codigo_caso']` | Evento puntual (`2010-01-01` a `2024-12-31`) | Punto exacto (`EPSG:4326`) | EDA descriptivo complementario por perfil criminológico (arma, motivación, zona urbano/rural, sexo, edad, hora y día de semana) y análisis de patrones de puntos. |

> **Verificación de dimensiones documentadas vs. reales:** Se confirman **exactamente** las dimensiones reportadas en el enunciado: `180` observaciones mensuales nacionales, `23` provincias continentales, `4,140` observaciones provinciales (`23 × 180`), `218` cantones continentales y `38,565` homicidios exactamente conservados en `homi_final.parquet`, `panel_nacional_mensual.parquet`, `panel_provincial_mensual.parquet`, `tasas_homicidios_cantonal_mensual.parquet` y `tasas_homicidios_cantonal_anual.parquet`.

---

## 4. Diccionario de variables identificadas

### 4.1 `panel_nacional_mensual.parquet` (180 × 30)

| # | Columna | Tipo | Rol | Unidad / Escala | Rango observado (min – max) | Descripción verificada |
|---:| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `anio` | `int64` | Índice temporal | Año calendario | `2010` – `2024` | Año de la observación. |
| 2 | `mes` | `int64` | Índice temporal | Mes (`1..12`) | `1` – `12` | Mes calendario. |
| 3 | `periodo` | `string` | Llave primaria | `YYYY-MM` | `2010-01` – `2024-12` | Identificador mensual único. |
| 4 | `homicidios_continental` | `int64` | **Objetivo (conteo)** | Eventos / mes | `55` – `807` | Total mensual de homicidios en 218 cantones continentales (`Σ = 38,565`). |
| 5 | `poblacion_continental` | `int64` | Exposición / Control | Habitantes | `14,858,227` – `17,936,491` | Población anual al 30-jun de 218 cantones continentales (constante dentro del año). |
| 6 | `tasa_mensual_no_anualizada_100k` | `float64` | **Objetivo principal** | Eventos / 100k hab. (mes) | `0.3332` – `4.5324` | `(homicidios_continental / poblacion_continental) × 100,000` (sin ×12). |
| 7 | `poblacion_nacional_221` | `int64` | Control / Denominador | Habitantes | `14,883,661` – `17,966,573` | Población anual total Ecuador (221 cantones, incluye Galápagos `~0.17%`). |
| 8 | `ipc_general` | `float64` | Explicativa (macro) | Índice (Base Jul25–Jun26=100) | `73.0357` – `99.0919` | Índice de Precios al Consumidor general nacional (BCE). |
| 9 | `ipc_general_var_mensual_pct` | `float64` | Explicativa (macro) | Porcentaje (`0–100` pp) | `-0.9855` – `1.2731` | Inflación mensual general (%). |
| 10 | `ipc_general_var_anual_pct` | `float64` | Explicativa (macro) | Porcentaje (`0–100` pp) | `-1.6014` – `6.1184` | Inflación interanual general (12 meses, %). |
| 11 | `ipc_alimentos` | `float64` | Explicativa (macro) | Índice (Base Jul25–Jun26=100) | `67.6211` – `99.9049` | IPC nacional división Alimentos y bebidas no alcohólicas (BCE). |
| 12 | `ipc_alimentos_var_mensual_pct` | `float64` | Explicativa (macro) | Porcentaje (`0–100` pp) | `-1.5824` – `4.2678` | Inflación mensual de alimentos (%). |
| 13 | `ipc_alimentos_var_anual_pct` | `float64` | Explicativa (macro) | Porcentaje (`0–100` pp) | `-4.3545` – `8.5725` | Inflación interanual de alimentos (12 meses, %). |
| 14 | `empleo_privado` | `int64` | Explicativa (laboral) | Plazas afiliadas | `1,360,379` – `2,302,282` | Empleo registrado sector privado (REESS `1_1_5`). |
| 15 | `empleo_publico` | `int64` | Explicativa (laboral) | Plazas afiliadas | `417,809` – `670,114` | Empleo registrado sector público (REESS `1_1_5`). |
| 16 | `empleo_domestico` | `int64` | Explicativa (laboral) | Plazas afiliadas | `51,651` – `105,080` | Empleo registrado trabajo doméstico (REESS `1_1_5`). |
| 17 | `empleo_ssc` | `int64` | Explicativa (cautela) | Plazas afiliadas | `74,969` – `395,103` | Seguro Social Campesino (REESS `1_1_5`). **Sujeto a quiebre administrativo en 2010**. |
| 18 | `empleo_registrado_total` | `int64` | Agregado (colineal) | Plazas afiliadas | `1,912,294` – `3,393,510` | Suma exacta: `privado + publico + domestico + ssc`. |
| 19 | `empleo_formal_sin_ssc` | `int64` | Explicativa (laboral) | Plazas afiliadas | `1,837,290` – `3,028,953` | Suma exacta: `privado + publico + domestico` (libre del quiebre SSC 2010). |
| 20 | `razon_empleo_formal_sin_ssc_poblacion_nac` | `float64` | Explicativa (normalizada) | Proporción `[0, 1]` | `0.1234` – `0.1894` | `empleo_formal_sin_ssc / poblacion_nacional_221`. |
| 21 | `empleo_joven_18_29` | `int64` | Explicativa (cautela) | Plazas afiliadas | `587,566` – `945,586` | Empleo registrado 18–29 años incluyendo SSC (REESS `2_0_3`). |
| 22 | `empleo_joven_18_29_sin_ssc` | `int64` | Explicativa (laboral) | Plazas afiliadas | `582,539` – `915,976` | Empleo registrado 18–29 años excluyendo SSC (`2_0_3 - 2_4_3`). |
| 23 | `participacion_empleo_joven_sin_ssc_pct` | `float64` | Explicativa (normalizada) | Porcentaje (`0–100`) | `22.9294` – `31.7911` | `(empleo_joven_18_29_sin_ssc / empleo_formal_sin_ssc) × 100`. |
| 24 | `salario_promedio_nominal` | `float64` | Explicativa (nominal) | USD corrientes / mes | `511.32` – `838.38` | Salario promedio registrado (REESS `4_2_3`, sobre empleo sin SSC). |
| 25 | `salario_promedio_real` | `float64` | Explicativa (real) | USD constantes (base Jul25–Jun26) | `694.48` – `858.72` | `salario_promedio_nominal / (ipc_general / 100)`. |
| 26 | `masa_salarial_nominal` | `float64` | Explicativa (colineal) | USD corrientes / mes | `9.39e8` – `2.48e9` | Masa salarial mensual (REESS `5_1_3` = `salario_nominal × empleo_formal_sin_ssc`). |
| 27 | `masa_salarial_real` | `float64` | Explicativa (colineal) | USD constantes / mes | `1.29e9` – `2.54e9` | `masa_salarial_nominal / (ipc_general / 100)`. |
| 28 | `tipo_serie_poblacion` | `string` | Metadato / Bandera | Categórica (2 niveles) | `estimacion` (156), `proyeccion` (24) | Distingue población estimada (`2010–2022`) vs. proyectada (`2023–2024`). |
| 29 | `ventana_tesis` | `string` | Metadato / Bandera | Categórica (2 niveles) | `plan_2010_2023` (168), `extension_2024` (12) | Permite análisis de sensibilidad entre ventana original del plan y extensión 2024. |
| 30 | `alerta_quiebre_ssc_2010` | `bool` | Metadato / Bandera | Booleana | `True` (12 meses de 2010), `False` (168) | Marca el año 2010 afectado por el cambio administrativo del SSC. |

### 4.2 `panel_provincial_mensual.parquet` (4,140 × 16)

| # | Columna | Tipo | Rol | Unidad / Escala | Rango observado (min – max) | Descripción verificada |
|---:| :--- | :--- | :--- | :--- | :--- | :--- |
| 1–3 | `dpa_provin`, `provincia`, `provincia_etiqueta` | `string` | Identificador espacial | Código 2 dígitos / texto | 23 provincias continentales | Código DPA oficial (`01`–`24` excluyendo `20` Galápagos), nombre normalizado y etiqueta con tildes. |
| 4–6 | `anio`, `mes`, `periodo` | `int64`/`string` | Índice temporal | Año, mes, `YYYY-MM` | `2010-01` – `2024-12` | 180 periodos mensuales por provincia (`23 × 180 = 4,140`). |
| 7 | `homicidios` | `int64` | **Objetivo (conteo)** | Eventos / prov-mes | `0` – `390` | Homicidios mensuales provinciales (`Σ = 38,565`; `22.63%` ceros). |
| 8 | `poblacion` | `int64` | Exposición / Control | Habitantes | `84,980` – `4,739,771` | Población provincial anual continental al 30-jun. |
| 9 | `tasa_mensual_no_anualizada_100k` | `float64` | **Objetivo principal** | Eventos / 100k hab. (mes) | `0.0000` – `15.0030` | `(homicidios / poblacion) × 100,000` (no anualizada). |
| 10 | `empleo_formal_privado_publico` | `int64` | Agregado (colineal) | Plazas afiliadas | `7,031` – `1,075,803` | REESS `1_1_8`: suma exacta `empleo_privado + empleo_publico` (sin doméstico ni SSC). |
| 11 | `empleo_privado` | `int64` | Explicativa (laboral) | Plazas afiliadas | `1,870` – `880,897` | Empleo registrado privado provincial (REESS `2_1_4`). |
| 12 | `empleo_publico` | `int64` | Explicativa (laboral) | Plazas afiliadas | `4,720` – `198,557` | Empleo registrado público provincial (REESS `2_2_4`). |
| 13 | `razon_empleo_formal_priv_pub_poblacion` | `float64` | Explicativa (normalizada) | Proporción `[0, 1]` | `0.0409` – `0.3745` | `empleo_formal_privado_publico / poblacion`. |
| 14 | `participacion_empleo_privado_pct` | `float64` | Explicativa (normalizada) | Porcentaje (`0–100`) | `21.1493` – `88.8813` | `(empleo_privado / empleo_formal_privado_publico) × 100`. |
| 15–16 | `tipo_serie_poblacion`, `ventana_tesis` | `string` | Metadatos / Banderas | Categóricas (2 niveles) | `estimacion`/`proyeccion`; `plan_2010_2023`/`extension_2024` | Trazabilidad demográfica y de ventana temporal. |

### 4.3 `tasas_homicidios_cantonal_mensual.parquet` (39,240 × 15) y `tasas_homicidios_cantonal_anual.parquet` (3,270 × 13)

| Columnas | Tipo | Detalle |
| :--- | :--- | :--- |
| `dpa_provin`, `dpa_canton`, `dpa_canton_shp`, `provincia`, `canton`, `provincia_etiqueta`, `canton_etiqueta` | `string` | Identificadores territoriales de `218` cantones en `23` provincias (`216` nombres únicos por los 2 homónimos `BOLIVAR` y `OLMEDO`, resueltos por `dpa_canton`). |
| `anio`, `mes`, `periodo` *(mensual)* / `anio` *(anual)* | `int64` / `string` | `180` meses (`2010-01` a `2024-12`) en tabla mensual; `15` años (`2010`–`2024`) en tabla anual. |
| `homicidios` | `int64` | Mensual: `0`–`232` (`74.98%` ceros); Anual: `0`–`2,315` (`32.72%` ceros). Suma exacta = `38,565`. |
| `poblacion` | `int64` | Rango `1,802` – `2,957,527` habitantes (asimetría extrema: `skew = 9.18`). |
| `tasa_mensual_no_anualizada_100k` / `tasa_anual_100k` | `float64` | Mensual: `0.0000`–`81.5661` (`skew = 7.23`, `kurt = 95.29`); Anual: `0.0000`–`269.1760` (`skew = 4.34`). |
| `tipo_serie_poblacion`, `ventana_tesis` | `string` | Banderas de serie demográfica y corte temporal. |

### 4.4 `poblacion_cantonal_2010_2035.parquet` (5,746 × 11) y `homi_final.parquet` (38,565 × 21)

- **`poblacion_cantonal_2010_2035.parquet`**: 11 columnas (`dpa_provin`, `dpa_canton`, `dpa_canton_shp`, `provincia`, `canton`, `provincia_etiqueta`, `canton_etiqueta`, `anio` `[2010–2035]`, `poblacion` `[1,802–3,218,450]`, `tipo_serie_poblacion` `[2,873 estimacion / 2,873 proyeccion]`, `es_galapagos` `[False: 218 cantones / True: 3 cantones]`).
- **`homi_final.parquet`**: 21 columnas a nivel de evento individual (`codigo_caso`, `tipo_delito` [4], `fecha_hecho` `datetime64[ns]`, `anio_hecho`, `mes_hecho`, `dia_semana`, `hora_aproximada`, `provincia` [23], `canton` [211 con eventos], `zona_tipo` [3], `lugar_especifico` [5], `tipo_arma` [3], `motivacion_detalle` [4], `causa_especifica` [12], `edad_victima` [337 nulos = 0.87%], `sexo_victima` [4: `HOMBRE`, `MUJER`, `SD`, `SIN DATO`], `nacionalidad_victima` [5], `latitud`, `longitud`, `AUX_HORA_SISTEMA`, `AUX_MINUTO_SISTEMA`).

---

## 5. Diagnóstico de calidad de los datos

### 5.1 Integridad estructural de los artefactos de Fase 6A

| Artefacto | Nulos | `NaN`/`±inf` | Duplicados exactos | Duplicados en llave | Cuadre de homicidios | Balance de panel |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: |
| `panel_nacional_mensual.parquet` | 0 | 0 | 0 | 0 | `38,565` (exacto) | Balanceado (`180`) |
| `panel_provincial_mensual.parquet` | 0 | 0 | 0 | 0 | `38,565` (exacto) | Balanceado (`23 × 180`) |
| `poblacion_cantonal_2010_2035.parquet` | 0 | 0 | 0 | 0 | N/A | Balanceado (`221 × 26`) |
| `tasas_homicidios_cantonal_mensual.parquet` | 0 | 0 | 0 | 0 | `38,565` (exacto) | Balanceado (`218 × 180`) |
| `tasas_homicidios_cantonal_anual.parquet` | 0 | 0 | 0 | 0 | `38,565` (exacto) | Balanceado (`218 × 15`) |
| `unidades_cantonales_continental.gpkg` | 0 | 0 | 0 | 0 | N/A | `218` polígonos válidos (`EPSG:32717`) |

### 5.2 Diagnóstico estadístico de calidad, distribución y hallazgos críticos

1. **Calidad estructural sobresaliente en Fase 6A**: cero nulos, cero infinitos, cero duplicados, balanceo completo y conservación exacta de `38,565` homicidios en todas las escalas.
2. **Calidad topológica lista para estadística espacial**: `unidades_cantonales_continental.gpkg` (`EPSG:32717`, metros) presenta `0` geometrías inválidas, `0` geometrías vacías y **`0` islas topológicas bajo contigüidad Queen** (mínimo `1` vecino, mediana `5.0`, máximo `13`). Su disolución a 23 provincias genera `23` geometrías válidas sin errores.
3. **Asimetría extrema, concentración territorial e inflación de ceros**:
   - **Nivel nacional**: sin ceros (`0%`), pero con fuerte asimetría positiva (`skew = 1.555` en tasa, `1.652` en conteos) por la escalada 2021–2024: mínimo `55` homicidios (`0.3332/100k`) en `2016-10` frente a máximo `807` homicidios (`4.5324/100k`) en `2023-10` (**incremento de 13.6× en la tasa mensual**).
   - **Nivel provincial**: `22.63%` de observaciones son cero (`937 / 4,140`); fuerte asimetría (`skew = 3.193`, `kurt = 13.52` en tasa; `skew = 8.029` en conteos). **6 provincias concentran el 82.76% de los homicidios continentales**: Guayas (`15,324`; `39.74%`), Manabí (`4,177`; `10.83%`), Los Ríos (`4,018`; `10.42%`), Pichincha (`2,930`; `7.60%`), Esmeraldas (`2,839`; `7.36%`) y El Oro (`2,626`; `6.81%`).
   - **Nivel cantonal mensual**: **`74.98%` de ceros (`29,422 / 39,240`)** y 5 cantones con `0` homicidios en los 15 años completos (`Oña`, `San Pedro de Huaca`, `Penipe`, `Marcabelí`, `Quero`). Las tasas crudas sufren severamente del **problema de los números pequeños** (`skew = 7.234`, `kurt = 95.291`): el máximo nacional cantonal mensual (`81.57/100k` en Chilla, El Oro, `2019-08`) corresponde a apenas `2` homicidios sobre `2,452` habitantes; le siguen Cuyabeno (`73.43/100k`, `5` homicidios / `6,809` hab.) y Camilo Ponce Enríquez (`73.10/100k`, `18` / `24,624`).
4. **Disparidad severa de escalas entre variables**:
   - **Panel nacional**: la razón `max(std) / min(std)` alcanza **`2.76 × 10^10`** (`masa_salarial_nominal`, `std = 3.80e8` USD vs. `razon_empleo_formal_sin_ssc_poblacion_nac`, `std = 0.0138`).
   - **Panel provincial**: la razón `max(std) / min(std)` es **`1.78 × 10^7`** (`poblacion`, `std = 983,090` vs. `razon_empleo_formal_priv_pub_poblacion`, `std = 0.0552`).
5. **Descomposición de varianza territorial (*between*) vs. temporal (*within*)**:
   - En `panel_provincial_mensual`, la variable objetivo `tasa_mensual_no_anualizada_100k` es predominantemente **temporal (`73.36%` *within* vs. `26.64%` *between*)**, mientras que TODAS las variables laborales provinciales son **>93% estructurales/territoriales** (`empleo_formal_privado_publico`: `98.83%` *between* / `1.17%` *within*; `razon_empleo_formal_priv_pub_poblacion`: `93.98%` *between* / `6.02%` *within*; `participacion_empleo_privado_pct`: `94.92%` *between* / `5.08%` *within*).
   - En `tasas_homicidios_cantonal_mensual`, `tasa_mensual_no_anualizada_100k` presenta **`89.63%` de varianza *within*** (alta volatilidad mes a mes en cantones pequeños) frente a `10.37%` *between*.
6. **No estacionariedad y evidencia empírica de correlación espuria en niveles**:
   - **Prueba de raíz unitaria preliminar (nacional, `n = 180`)**: `tasa_mensual_no_anualizada_100k` es claramente **no estacionaria** (`ADF = 0.1814, p = 0.9712`; `KPSS = 0.8049, p = 0.01`), con ACF muy persistente (`lag 1 = 0.9519`, `lag 6 = 0.8282`, `lag 12 = 0.7196`). En primera diferencia (`Δ1`) se estacionariza (`ADF = -18.9383, p < 0.0001`; `KPSS = 0.4595, p = 0.0515`) con `ACF(1) = -0.3402` y `ACF(12) = 0.1654`.
   - También son no estacionarias (o tendenciales según KPSS `p = 0.01`) en niveles: `ipc_general`, `ipc_general_var_anual_pct`, `participacion_empleo_joven_sin_ssc_pct`, `salario_promedio_nominal` y `salario_promedio_real`.
   - **Alerta empírica de correlación espuria**: en niveles, `tasa_mensual_no_anualizada_100k` exhibe correlaciones aparentemente fuertes con `empleo_domestico` (`r = -0.7069`, Spearman `ρ = -0.8308`), `ipc_alimentos` (`r = 0.4488`), `empleo_joven_18_29_sin_ssc` (`r = -0.4305`), `salario_promedio_real` (`r = 0.3547`) y `razon_empleo_formal_sin_ssc_poblacion_nac` (`r = -0.3012`, `ρ = -0.5693`). Sin embargo, **al aplicar primeras diferencias (`Δ1`), todas las correlaciones contemporáneas con exógenas colapsan a `|r| ≤ 0.1175`**. En el panel provincial, al remover efectos fijos provinciales (*within*), las correlaciones contemporáneas de empleo caen a `|r| ≤ 0.0595`.
7. **Multicolinealidad estructural severa (VIF)**:
   - **Panel nacional (niveles)**: existen identidades contables exactas y tendencias compartidas (`r > 0.95` en más de 20 pares, ej. `ipc_general` vs `ipc_alimentos`: `0.9855`; `ipc_general` vs `salario_promedio_nominal`: `0.9838`; `poblacion` vs `participacion_empleo_joven_sin_ssc_pct`: `-0.9801`). Un bloque de 7 exógenas en niveles arroja **VIF extremos**: `salario_promedio_nominal = 12,554.6`, `masa_salarial_real = 4,807.2`, `ipc_general = 3,975.5`, `empleo_formal_sin_ssc = 2,638.2`, `salario_promedio_real = 884.7`, `ipc_alimentos = 99.8`, `empleo_joven_18_29_sin_ssc = 40.6`.
   - **Panel nacional (subconjunto compacto de tasas/razones)**: incluso reduciendo a 5 variables (`ipc_general_var_anual_pct`, `ipc_alimentos_var_anual_pct`, `razon_empleo_formal_sin_ssc_poblacion_nac`, `participacion_empleo_joven_sin_ssc_pct`, `salario_promedio_real`), persiste `VIF > 10` en `participacion_empleo_joven_sin_ssc_pct` (`14.93`) y `salario_promedio_real` (`13.05`) por su fuerte correlación tendencial (`r = -0.9229`), además de `ipc_general_var_anual_pct` (`8.30`) frente a `ipc_alimentos_var_anual_pct` (`r = 0.8704`).
   - **Panel provincial**: incluir simultáneamente `empleo_formal_privado_publico`, `empleo_privado` y `empleo_publico` produce **colinealidad perfecta (`VIF ≈ 10^15`)** por la identidad `total = privado + publico`. Al conservar solo las dos razones normalizadas (`razon_empleo_formal_priv_pub_poblacion` y `participacion_empleo_privado_pct`), el **VIF cae a `1.55`** (óptimo).
8. **Observaciones menores en `homi_final.parquet` (Fase 5)**: solo `edad_victima` tiene nulos (`337` = `0.87%`), y `sexo_victima` conserva dos etiquetas semánticamente equivalentes de dato faltante (`"SD"` y `"SIN DATO"`), aspecto a considerar únicamente si en Fase 6B se generan desgloses descriptivos por perfil de víctima.

---

## 6. Variables objetivo y explicativas candidatas (separadas por nivel geográfico)

> **Principio rector:** No se deben mezclar observaciones de distintos niveles geográficos en un mismo modelo o prueba correlacional sin jerarquización adecuada, evitando la pseudorreplicación y la falacia ecológica.

### 6.1 Nivel Nacional (`panel_nacional_mensual.parquet`, `n = 180`)

| Categoría | Variables | Notas metodológicas |
| :--- | :--- | :--- |
| **Objetivo principal** | `tasa_mensual_no_anualizada_100k` | Serie continua principal para análisis temporal y comparabilidad demográfica. |
| **Objetivo secundario (conteo)** | `homicidios_continental` | Útil junto a `log(poblacion_continental)` como *offset* en modelos de conteo (Poisson/Binomial Negativa) en Fase 7. |
| **Explicativas núcleo (no redundantes)** | `ipc_general_var_anual_pct` *(o `ipc_general_var_mensual_pct`)*, `ipc_alimentos_var_anual_pct` *(evaluar alternativa por colinealidad con IPC general)*, `razon_empleo_formal_sin_ssc_poblacion_nac`, `participacion_empleo_joven_sin_ssc_pct`, `salario_promedio_real` | Priorizar razones, tasas e indicadores en términos reales; contrastar VIF en niveles y en primeras diferencias (`Δ1`). |
| **Explicativas complementarias / sensibilidad** | `empleo_privado`, `empleo_publico`, `empleo_domestico`, `masa_salarial_real` | Evaluar de forma aislada o en variaciones porcentuales (`Δ%`), nunca junto a sus agregados exactos. |
| **Excluir de combinaciones simultáneas (colineales/quiebre)** | `empleo_registrado_total`, `empleo_ssc`, `empleo_joven_18_29`, `salario_promedio_nominal`, `masa_salarial_nominal`, `poblacion_nacional_221` | `empleo_ssc` y `empleo_joven_18_29` tienen quiebre administrativo en 2010; los nominales duplican los reales + IPC; los totales son sumas lineales exactas. |
| **Variables de control / segmentación** | `ventana_tesis`, `alerta_quiebre_ssc_2010`, `tipo_serie_poblacion`, `mes` | Para análisis de sensibilidad (`2010–2023` vs `2010–2024`; `2011–2024` sin quiebre SSC) y estacionalidad. |

### 6.2 Nivel Provincial (`panel_provincial_mensual.parquet`, `N = 23, T = 180, N×T = 4,140`)

| Categoría | Variables | Notas metodológicas |
| :--- | :--- | :--- |
| **Objetivo principal** | `tasa_mensual_no_anualizada_100k` | Permite comparabilidad interprovincial sin sesgo por tamaño demográfico. |
| **Objetivo secundario** | `homicidios` | Para diagnóstico de sobredispersión y conteos con exposición `poblacion`. |
| **Explicativas provinciales limpias (VIF = 1.55)** | `razon_empleo_formal_priv_pub_poblacion`, `participacion_empleo_privado_pct` | Únicas exógenas con variación espacio-temporal propia a nivel provincial sin colinealidad de tamaño. |
| **Explicativas de nivel (solo en tasas de crecimiento / log)** | `empleo_privado`, `empleo_publico` | No combinar con `empleo_formal_privado_publico` (VIF ≈ `10^15`); en niveles reflejan tamaño poblacional (`r = 0.927` con `poblacion`). |
| **Covariables macro contextuales (solo como choque común temporal)** | `ipc_general_var_anual_pct`, `salario_promedio_real` *(unidas `many_to_one` por `periodo` en memoria si se evalúan)* | **No tienen variación territorial**; solo aportan en especificaciones con efectos fijos provinciales (sin efectos fijos de tiempo) y cuidando grados de libertad efectivos (`T = 180`, no `4,140`). |

### 6.3 Nivel Cantonal (`tasas_homicidios_cantonal_mensual.parquet`, `39,240`; `tasas_homicidios_cantonal_anual.parquet`, `3,270`)

| Categoría | Variables | Notas metodológicas |
| :--- | :--- | :--- |
| **Objetivo principal** | `tasa_mensual_no_anualizada_100k` (mensual) y `tasa_anual_100k` (anual) | Requiere diagnóstico de inestabilidad de tasas crudas y consideración de suavizado Bayesiano Empírico (EB) como indicador descriptivo complementario en Fase 6B. |
| **Objetivo de conteo** | `homicidios` (con exposición `poblacion`) | Fundamental por el `74.98%` de ceros mensuales (`32.72%` anuales). |
| **Explicativas cantonales disponibles hoy** | **Solo demografía (`poblacion`) y estructura espacial (`unidades_cantonales_continental.gpkg`)** | **No existen variables exógenas socioeconómicas a nivel cantonal en Fase 6A.** Cualquier cruce con IPC/REESS es estrictamente contextual (jerárquico) y NO debe interpretarse como covariable cantonal independiente. |
| **Atributos criminológicos derivables desde `homi_final.parquet`** | Proporción de arma de fuego, zona urbana, motivación (delincuencia común/transnacional), franja horaria | Pueden agregarse opcionalmente en una fase exploratoria descriptiva complementaria para caracterizar la composición del delito, cuidando de no usarlas como predictores exógenos futuros (serían endógenas/contemporáneas). |

---

## 7. Análisis estadísticos viables (matriz metodológica)

| # | Análisis estadístico | Viabilidad | Niveles aplicables | Preparación adicional / Criterios técnicos |
|---:| :--- | :---: | :--- | :--- |
| **1** | **Estadística descriptiva** (media, mediana, IQR, DE, CV, asimetría, curtosis, % ceros, cuantiles) | **Viable directamente** | Nacional, Provincial, Cantonal (mensual y anual) | Reportar siempre medidas robustas (mediana, IQR) junto a media/DE por la asimetría extrema; incluir desglose por `ventana_tesis` y periodo pre/post 2021. |
| **2** | **Análisis univariable** (histogramas, KDE, boxplots, violin, Q-Q, detección de atípicos IQR/MAD) | **Viable directamente** | Nacional, Provincial, Cantonal | Aplicar también en escala `log1p(x)` para visualizar colas pesadas sin distorsión visual. |
| **3** | **Análisis de tendencias temporales** (medias móviles, regresión lineal/LOESS, descomposición STL, detección visual/estadística de quiebre estructural) | **Viable directamente** | Nacional (principal), Provincial (trayectorias por provincia / Top-6), Cantonal (agregado anual) | Incluir prueba de quiebre estructural o comparación de subperiodos (`2010–2017` descenso, `2018–2020` transición/COVID, `2021–2024` escalada) y sensibilidad `plan_2010_2023` vs `extension_2024`. |
| **4** | **Análisis de estacionalidad** (descomposición STL, subseries mensuales, Kruskal-Wallis sobre serie sin tendencia/diferenciada, periodograma) | **Viable con preparación menor** | Nacional y Provincial (Top provincias) | **Crítico:** remover tendencia primero (STL o `Δ1`), ya que en niveles la tendencia 2021–2024 enmascara el ciclo anual (`KW p = 0.9999` en niveles vs `0.1690` en `Δ1`). Evaluar ajuste por número de días del mes (`28/29/30/31`) y efecto del escalón de enero en `poblacion`. |
| **5** | **Pruebas de estacionariedad** (ADF, KPSS y Phillips-Perron / análisis conjunto `I(0)` vs `I(1)`) | **Viable directamente** | Nacional (todas las series continuas) y Provincial (por provincia individual) | Ejecutar obligatoriamente en niveles, `log1p` y primeras diferencias (`Δ1`, `Δ12`). Para pruebas de raíz unitaria **de panel** formales (LLC / IPS / CIPS con dependencia transversal), se requeriría evaluación adicional o librería especializada; en Fase 6B basta el diagnóstico serie por serie + resumen agregado. |
| **6** | **Autocorrelación ACF y PACF** (y prueba Ljung-Box de ruido blanco) | **Viable directamente** | Nacional y Provincial (series por provincia) | Evaluar hasta `lag = 24`–`36` tanto en niveles como en `Δ1` y `Δ1Δ12` para diagnosticar persistencia, componente AR/MA y rezagos estacionales (ya visible `ACF(1) = -0.34` y `ACF(12) = 0.17` en `Δ1`). |
| **7** | **Correlaciones Pearson y Spearman** | **Viable con rigor metodológico** | Nacional (180 obs.) y Provincial (separando *pooled*, *between* y *within*) | **Obligatorio:** calcular en niveles **y** en series estacionarizadas (`Δ1` / tasas de variación) para separar asociaciones reales de tendencias espurias; reportar `p-valor` ajustado por pruebas múltiples (FDR Benjamini-Hochberg). No aplicar sobre el panel cantonal con variables nacionales/provinciales repetidas. |
| **8** | **Análisis de multicolinealidad mediante VIF** | **Viable con selección previa** | Nacional y Provincial | Excluir primero identidades contables exactas (`total = suma de partes`) y ejecutar VIF iterativo sobre conjuntos candidatos tanto en niveles como en diferencias (`Δ1`). Documentar umbral `VIF < 5` (estricto) y `VIF < 10` (tolerable). |
| **9** | **Análisis de rezagos temporales** (Correlación Cruzada `CCF` para `k = 1..12` meses y pruebas de precedencia temporal / Granger exploratoria) | **Viable con preparación estadística** | Nacional y Provincial (intra-provincia) | **Preblanqueo o diferenciación obligatoria** antes de calcular `CCF` (calcular CCF sobre series `I(1)` produce falsos positivos masivos). Respetar estrictamente causalidad temporal (`t-k` con `k ≥ 1`, sin *data leakage*) y aclarar que precedencia temporal (Granger) no implica causalidad estructural. |
| **10** | **Análisis de dependencia espacial** (I de Moran Global, LISA Local, Getis-Ord Gi*, tasas suavizadas EB) | **Viable con preparación (y dependencia opcional)** | Cantonal (`218` polígonos, anual y subperiodos/mensual) y Provincial (`23` polígonos disueltos) | `unidades_cantonales_continental.gpkg` (`EPSG:32717`) ya es válido y sin islas Queen. **Requiere:** (a) decidir matriz `W` (Queen, KNN-k, distancia inversa en km) con estandarización por filas, (b) usar tasas anuales o acumuladas por subperiodos (y/o suavizado Bayesiano Empírico) para mitigar el `74.98%` de ceros mensuales, y (c) instalar `libpysal` + `esda` (recomendado por reproducibilidad académica) o implementar cálculo exacto con `scipy.sparse` + permutaciones Monte Carlo. |
| **11** | **Normalización Z-score y Min-Max** (y RobustScaler como contraste) | **Viable con alcance estrictamente exploratorio** | Nacional y Provincial (solo en memoria o artefacto derivado explícito en Fase 6B, sin alterar Fase 6A) | Necesaria para visualizaciones comparables (perfiles multivariables, heatmaps, comparativas de trayectoria). **Regla anti-fuga:** toda normalización para modelado predictivo (Fase 7) deberá reajustarse exclusivamente sobre el conjunto de entrenamiento (`train`), nunca sobre toda la serie `2010–2024`. |

---

## 8. Limitaciones y riesgos metodológicos

1. **Desincronización Git local vs. remoto (riesgo operativo inmediato)**: trabajar sobre el `HEAD` local (`ba1aeab`) impediría acceder a toda la Fase 5 y 6A y generaría conflictos de historial. Debe sincronizarse antes de iniciar Fase 6B.
2. **Riesgo elevado de correlaciones espurias por no estacionariedad y cambio estructural**: la violencia homicida en Ecuador cambia abruptamente de régimen a partir de 2021 (`5.8` a `44.7` por 100k anual en 2023). Correlacionar variables `I(1)` en niveles sobre `2010–2024` confunde tendencias seculares (inflación acumulada, crecimiento salarial nominal, caída estructural del empleo doméstico) con relaciones dinámicas reales.
3. **Asimetría de granularidad geográfica y riesgo de pseudorreplicación**: no existen variables exógenas socioeconómicas cantonales. Replicar IPC nacional o REESS provincial sobre 218 cantones invalida los errores estándar y `p-valores` de cualquier prueba inferencial clásica.
4. **Cobertura parcial del mercado laboral (sesgo de formalidad del REESS)**: el REESS solo mide afiliados a la seguridad social (excluye informalidad —mayoritaria en el empleo ecuatoriano—, fuerzas armadas/policía ISSFA/ISSPOL, y en el panel provincial excluye también empleo doméstico `Z1` y Seguro Social Campesino `Z2`). Sus hallazgos deben interpretarse estrictamente como **empleo formal registrado**, no como empleo total ni desempleo.
5. **Quiebre administrativo del SSC en 2010 (`alerta_quiebre_ssc_2010`)**: distorsiona `empleo_registrado_total`, `empleo_ssc` y `empleo_joven_18_29` durante 2010. Se debe priorizar `empleo_formal_sin_ssc` y `empleo_joven_18_29_sin_ssc`, y reportar análisis de sensibilidad excluyendo 2010 cuando se evalúe empleo total.
6. **Escalón artificial de enero por denominador poblacional anual**: mantener constante la población del 30 de junio durante los 12 meses del año produce un salto discreto entre diciembre del año `t` y enero del año `t+1`, además de no ajustar por la distinta duración de los meses (`28–31` días).
7. **Inestabilidad de tasas crudas e inflación de ceros a nivel cantonal (`74.98%`)**: cantones pequeños muestran tasas extremas con 1–5 eventos, lo que distorsiona promedios, correlaciones lineales y mapas coropléticos si no se acompaña de conteos, agregación anual/subperiodos o suavizado Bayesiano Empírico.
8. **Proyección demográfica en `2023–2024` y doble ventana de tesis**: los años `2023–2024` usan `proyeccion` poblacional (no `estimacion` intercensal) y `2024` corresponde a `extension_2024`. Todo resultado clave de Fase 6B debe verificar estabilidad entre `plan_2010_2023` y `2010–2024`.
9. **Frontera causal**: ninguna correlación (contemporánea, con rezagos o prueba de Granger) demuestra causalidad; el aumento de homicidios en Ecuador responde también a choques criminales/institucionales no observados en las covariables macroeconómicas disponibles (narcotráfico, disputas de bandas, crisis carcelaria, pandemia COVID-19 en 2020).
10. **Inconsistencia menor en `requirements.txt` vs. `.venv`**: el entorno actual tiene `pandas 3.1.1` mientras `requirements.txt` restringe `pandas>=2.2,<3.0`, y faltan declarar en `requirements.txt` las librerías estadísticas ya presentes en `.venv` (ver Sección 9).

---

## 9. Dependencias necesarias

### 9.1 Auditoría de paquetes actualmente instalados en `.venv` vs. `requirements.txt` (`7209985`)

| Librería | Instalada en `.venv` | Declarada en `requirements.txt` (`7209985`) | Estado y uso en Fase 6B |
| :--- | :---: | :---: | :--- |
| `pandas` | `3.1.1` | `>=2.2,<3.0` | Instalada (**discrepancia de cota superior** en `requirements.txt` a revisar). |
| `numpy` | `2.5.4` | transitiva | Instalada — cálculo numérico base. |
| `pyarrow` | `26.0.1` | `>=18.0` | Instalada — lectura eficiente de Parquet. |
| `geopandas` / `shapely` / `pyproj` / `pyogrio` | `1.2.0` / `2.2.0` / `3.8.0` / `0.13.0` | `geopandas`, `shapely`, `pyproj`, `fiona` | Instaladas — lectura de `unidades_cantonales_continental.gpkg` y mapas coropléticos. |
| `matplotlib` | `3.11.2` | `>=3.9` | Instalada — figuras diagnósticas a 300 DPI. |
| `seaborn` | `0.13.2` | **No declarada** | **Ya instalada en `.venv`** — heatmaps de correlación, boxplots, distribuciones. Declarar en `requirements.txt`. |
| `scipy` | `1.18.1` | **No declarada** | **Ya instalada en `.venv`** — Spearman, Pearson, Kruskal-Wallis, matrices dispersas `scipy.sparse`. Declarar en `requirements.txt`. |
| `statsmodels` | `0.15.0` | **No declarada** | **Ya instalada en `.venv`** — STL, ADF, KPSS, ACF/PACF, Ljung-Box, VIF, Granger, corrección FDR. Declarar en `requirements.txt`. |
| `scikit-learn` | `1.9.1` | **No declarada** | **Ya instalada en `.venv`** — `StandardScaler`, `MinMaxScaler`, `RobustScaler`. Declarar en `requirements.txt`. |
| `pytest` | `9.2.0` | `>=8.0` | Instalada — suite de pruebas automatizadas. |
| `openpyxl` | **NO instalada** | `>=3.1,<4.0` | **Requerida por Fase 6A** si se re-ejecuta `ejecutar_fase6a.py` (no obligatoria para leer los Parquet de Fase 6B, pero necesaria para ejecutar las pruebas de Fase 6A). |

### 9.2 Dependencias adicionales justificadas para Análisis de Dependencia Espacial (Etapa 5 de Fase 6B)

Para los análisis 1–9 y 11 **no se requiere instalar ningún paquete nuevo** (todo está cubierto por `pandas`, `numpy`, `scipy`, `statsmodels`, `scikit-learn`, `matplotlib`, `seaborn` ya instalados en `.venv`).

Únicamente para el **Análisis 10 (Dependencia Espacial: I de Moran Global, LISA Local, Getis-Ord Gi* y tasas suavizadas EB)** se presentan dos alternativas:

| Opción | Paquetes a instalar | Ventajas | Recomendación |
| :--- | :--- | :--- | :--- |
| **Opción A (Recomendada para rigor de tesis)** | `libpysal>=4.12`, `esda>=2.6` *(opcional: `mapclassify>=2.8`)* | Estándar de referencia académica (PySAL) para matrices `W` (Queen, Rook, KNN), `Moran`, `Moran_Local` (LISA con cuadrantes HH/LL/HL/LH y `p-sim` por permutaciones), `G_Local` (Getis-Ord Gi*) y `Moran_Rate` (ajustado por población, ideal para tasas de homicidios). | **Recomendada** si el entorno permite instalarlos; elimina riesgo de errores de implementación en estadísticos espaciales de tasas (`Moran_Rate`). |
| **Opción B (Cero instalaciones nuevas)** | Ninguno (`geopandas` + `shapely` + `scipy.sparse` + `numpy`) | Cero dependencias adicionales; permite implementar Queen/KNN, Moran Global y LISA local con permutaciones Monte Carlo. | Alternativa de respaldo si se prefiere congelar totalmente `.venv` (aunque más laborioso replicar `Moran_Rate` de Assunção-Reis). |

---

## 10. Propuesta de arquitectura para la Fase 6B

Siguiendo la arquitectura modular existente en `src/eda_espaciotemporal/` (establecida en Fase 6A), con separación estricta de responsabilidades, inmutabilidad de `data/processed/fase6a/`, trazabilidad reproducible y ejecución desatendida (`matplotlib` backend `Agg`):

```text
tesis-homicidios-2026/
├── data/processed/
│   ├── fase6a/                          # INMUTABLE (solo lectura desde Fase 6B)
│   └── fase6b/                          # OPCIONAL: únicamente tablas analíticas derivadas (ej. matrices normalizadas/diagnósticas) si se requieren en Fase 7
├── src/eda_espaciotemporal/
│   ├── auditar_exogenas.py              # [Congelado - Fase 6A]
│   ├── unidades_espaciales.py           # [Congelado - Fase 6A]
│   ├── series_exogenas.py               # [Congelado - Fase 6A]
│   ├── ejecutar_fase6a.py               # [Congelado - Fase 6A]
│   └── eda_multivariable/               # [NUEVO - Subpaquete Fase 6B]
│       ├── __init__.py
│       ├── contratos_eda.py             # Carga validada (read-only) de artefactos Fase 6A, filtros de sensibilidad y utilidades comunes
│       ├── descriptivo_univariable.py   # Etapas 1–2: descriptivos robustos, distribuciones, atípicos, concentración territorial y ceros
│       ├── dinamica_temporal.py         # Etapas 3–6: tendencias, STL, estacionalidad, ADF/KPSS, ACF/PACF, Ljung-Box y quiebres
│       ├── relaciones_multivariables.py # Etapas 7–9 y 11: Pearson/Spearman (niveles y Δ1), VIF, CCF/rezagos, normalización exploratoria
│       ├── dependencia_espacial.py      # Etapa 10: matriz W (EPSG:32717), Moran Global / Moran_Rate, LISA local (HH/LL/HL/LH), Getis-Ord Gi*
│       └── ejecutar_fase6b.py           # Orquestador CLI reproducible de Fase 6B (ejecuta etapas, genera tablas CSV/JSON, figuras y reporte maestro)
├── reports/
│   ├── eda/
│   │   ├── diagnostico_inicial_fase6b.md       # [ESTE DOCUMENTO]
│   │   ├── resumen_eda_multivariable_fase6b.md # [NUEVO] Reporte maestro consolidado de Fase 6B
│   │   └── tablas_fase6b/                      # [NUEVO] Tablas reproducibles (.csv/.json): descriptivos, ADF/KPSS, correlaciones, VIF, CCF, Moran/LISA
│   └── figuras/
│       └── fase6b/                             # [NUEVO] Figuras publicables (300 DPI) numeradas por módulo (01_... a 12_...)
└── tests/
    ├── test_eda_descriptivo_temporal.py        # [NUEVO] Pruebas unitarias y de invariantes (Etapas 1–6)
    ├── test_eda_multivariable_espacial.py      # [NUEVO] Pruebas de correlaciones, VIF, rezagos, normalización y Moran/LISA
    └── test_ejecutar_fase6b.py                 # [NUEVO] Prueba de integración CLI de extremo a extremo
```

### Principios de diseño de la Fase 6B
- **Solo lectura sobre Fase 6A**: ningún módulo de Fase 6B escribe ni altera archivos en `data/processed/fase6a/` ni en `data/processed/homi_final.*`.
- **Separación estricta por escala geográfica**: cada función exige explícitamente el nivel (`nacional`, `provincial` o `cantonal`) y jamás replica covariables macro sobre cantones.
- **Doble reporte (niveles vs. estacionarizado + sensibilidad de ventanas)**: toda correlación, VIF y rezago se reporta contrastando niveles y primeras diferencias (`Δ1`), así como `plan_2010_2023` vs. `2010–2024` (y `2011–2024` cuando aplique `alerta_quiebre_ssc_2010`).
- **Salidas duales**: cada análisis produce tablas estructuradas (`.csv`/`.json`) + figuras listas para tesis (`.png` a 300 DPI) + síntesis interpretativa en Markdown sin afirmar causalidad.

---

## 11. Plan de implementación ordenado por etapas

| Etapa | Nombre | Dependencias previas | Entregables principales | Criterio de validación (DoD) |
| :---: | :--- | :--- | :--- | :--- |
| **Etapa 0** | **Sincronización Git y verificación de entorno** | Ninguna | Rama `feat/fase6a-series-exogenas` sincronizada con `7209985`, nueva rama `feat/fase6b-eda-multivariable`, `pytest tests/ -q` en verde (178 pruebas), actualización controlada de `requirements.txt` (y decisión sobre `openpyxl`, `libpysal`, `esda`). | `178 passed`, presencia verificada en disco de los 6 artefactos de `data/processed/fase6a/`. |
| **Etapa 1** | **Capa de contratos y análisis descriptivo/univariable** | Etapa 0 | `contratos_eda.py`, `descriptivo_univariable.py`: tablas descriptivas robustas (nacional, provincial, cantonal mensual/anual), diagnóstico de ceros, concentración territorial (Pareto/Lorenz) y perfiles de `homi_final.parquet`; figuras de distribución y boxplots. | Cero mutaciones sobre Fase 6A; conservación exacta de `38,565` homicidios en todas las tablas; tests unitarios en verde. |
| **Etapa 2** | **Dinámica temporal: tendencias, estacionalidad, estacionariedad y ACF/PACF** | Etapa 1 | `dinamica_temporal.py`: descomposición STL (nacional y Top provincias), análisis de estacionalidad (con ajuste por días del mes y contraste pre/post 2021), batería ADF + KPSS (niveles, `log1p`, `Δ1`, `Δ12`), correlogramas ACF/PACF + Ljung-Box. | Tabla consolidada `I(0)/I(1)` por variable; diagnóstico explícito de orden de diferenciación `d`/`D` para Fase 7; tests en verde. |
| **Etapa 3** | **Análisis multivariable: correlaciones, multicolinealidad (VIF), rezagos (CCF) y normalización** | Etapa 2 | `relaciones_multivariables.py`: matrices Pearson y Spearman (niveles y `Δ1`, con FDR) a nivel nacional y provincial (*pooled*, *between*, *within*); VIF iterativo con propuesta de conjunto parsimonioso (`VIF < 5`); CCF preblanqueada/diferenciada (`lags 1..12`) y Granger exploratoria; evaluación comparativa Z-score / Min-Max / RobustScaler. | Matriz de selección de covariables no colineales y rezagos candidatos sin *data leakage*; advertencia explícita de no causalidad; tests en verde. |
| **Etapa 4** | **Análisis de dependencia espacial (cantonal y provincial)** | Etapa 1 (+ `libpysal`/`esda` si Opción A) | `dependencia_espacial.py`: construcción de matriz `W` (Queen y KNN sobre `EPSG:32717`), I de Moran Global y `Moran_Rate` (por año `2010–2024` y subperiodos), mapas de clústeres LISA (`HH`, `LL`, `HL`, `LH`) y Getis-Ord Gi* a nivel cantonal y provincial; evolución temporal del agrupamiento espacial del delito. | Validación de `0` islas, `p-valores` por permutaciones (`≥ 999` con semilla fija reproducible), mapas coropléticos LISA a 300 DPI y tests en verde. |
| **Etapa 5** | **Orquestación CLI, reporte maestro de tesis y cierre de Fase 6B** | Etapas 1–4 | `ejecutar_fase6b.py`, `reports/eda/resumen_eda_multivariable_fase6b.md`, suite completa `tests/test_ejecutar_fase6b.py` y especificación formal de insumos/decisiones hacia la Fase 7 (modelado). | Ejecución reproducible en un solo comando (`python -m src.eda_espaciotemporal.ejecutar_fase6b`), 100% de tests (Fases 1–6B) en verde y trazabilidad completa de tablas y figuras. |

