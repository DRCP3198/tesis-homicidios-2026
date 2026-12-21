# Diseño Técnico: Módulo 6B.1 — Análisis Temporal y Cambios de Régimen (`analisis_temporal.py`)

*   **Author**: Alulestad
*   **Status**: Proposed
*   **Date**: 2026-12-21

--------------------------------------------------------------------------------

## Overview

Este documento define el diseño técnico del módulo `6B.1` (`src/eda_espaciotemporal/analisis_temporal.py`, apoyado por dos auxiliares privados de Fase 6B y verificado por `tests/test_analisis_temporal.py`), primera etapa analítica de la Fase 6B de la tesis sobre homicidios intencionales en Ecuador continental (`2010–2024`).

El módulo accede en modo solo lectura a dos insumos verificados: `data/processed/homi_final.parquet` (Fase 5, `38,565` registros continentales) y `data/processed/fase6a/panel_nacional_mensual.parquet` (Fase 6A, `180 × 30`). Reutiliza constantes existentes de `src/ingesta/config.py`, `src/eda_espaciotemporal/unidades_espaciales.py` y `src/eda_espaciotemporal/series_exogenas.py` sin modificar ningún archivo, dato ni prueba de Fases 1–5 ni Fase 6A (`218` pruebas vigentes intactas).

Produce cuatro tablas Parquet de esquema cerrado en `data/processed/fase6b/`, seis figuras estáticas a `300 DPI` en `reports/figures/eda/` y un reporte Markdown determinista byte a byte en `reports/eda/analisis_temporal.md`, cuya sección analítica se compone en el reporte consolidado de `6B.4` (`reporte_eda_espaciotemporal_6b.md`) y cuyos artefactos alimentan a `6B.3` y Fase 7.

## The Problem

Las Fases 1–5 y 6A consolidaron los eventos individuales de homicidios (`38,565` casos continentales en `2010–2024`) y el panel mensual nacional (`180` meses con conteos, población continental, tasas mensuales no anualizadas y covariables exógenas de Índice de Precios al Consumidor [IPC] y Registro Estadístico de Empleo en la Seguridad Social [REESS] del Instituto Ecuatoriano de Seguridad Social [IESS]). Sin embargo, la serie anual continental no es estacionaria: bajó de `2,624` casos en `2010` a un mínimo de `953` en `2016`, y ascendió luego a `2,472` (`2021`), `4,769` (`2022`), un pico de `7,957` (`2023`, más de ocho veces el mínimo de `2016`) y `6,961` (`2024`).

Cinco vacíos impiden pasar de Fase 6A al análisis de correlaciones (`6B.3`) y al modelado predictivo (Fase 7) sin sesgos metodológicos ni errores de datos:

1.  **Fuga temporal (*data leakage*) en transformaciones bilaterales**: La descomposición `STL` usa suavizadores locales bilaterales y el detector `PELT` (en especial con núcleo `rbf`, que estima `gamma` sobre toda la serie de entrada) usa la ventana completa. Ejecutarlos solo sobre `2010–2024` contamina tendencia, estacionalidad y quiebres de entrenamiento (`<= 2023`, o `<= 2022` en la corrida de sensibilidad del Plan de Tesis) con datos del año reservado de prueba (`2024` o `2023`).
2.  **Inconsistencias de agregación y cambio de escala**: Pasar de eventos diarios (`fecha_hecho`) a frecuencias mensual (`MS`), trimestral (`QS`) y anual (`YS`) exige conciliar contra Fase 6A (`anio_hecho` y `mes_hecho`), evitar la suma repetida de la población anual al calcular tasas `QS`/`YS` y contrastar `STL` en niveles frente a `log1p(y)` ante un crecimiento de más de ocho veces en la escala entre `2016` y `2023`.
3.  **Ausencia de un catálogo auditado de hitos de seguridad**: El análisis de cambios de régimen y las regresiones posteriores requieren indicadores binarios reproducibles (`2010–2024`: confinamiento COVID-19, crisis carcelaria, estados de excepción por seguridad y conflicto armado interno) regidos por vigencia mensual `>= 10 días`, con documentación del relevo `2023-12 -> 2024-01` y auditoría de varianza cero y colinealidad bajo `anio <= anio_max`. Además, la bandera `alerta_quiebre_ssc_2010` del panel de Fase 6A marca un corte administrativo del Seguro Social Campesino (SSC) dentro del REESS/IESS en `2010`, no un quiebre en homicidios policiales, y debe mantenerse semánticamente separada.
4.  **Falta de series de composición delictiva y perfil horario auditado**: `6B.3` y la caracterización de tesis necesitan la evolución mensual y anual de `tipo_arma`, `zona_tipo`, `lugar_especifico` y `tipo_delito` con ceros explícitos y sin pérdida de nulos, así como la matriz descriptiva `dia_semana × hora_aproximada` sin imputar horas faltantes o fuera de rango desde `AUX_HORA_SISTEMA` (hora entera de auditoría interna del registro policial, `0–23`).
5.  **Reproducibilidad y composición directa en Fase 6B**: El módulo debe operar dentro de `8 GB` de RAM, validar todo en memoria antes de escribir en disco, mantener intactas Fases 1–6A y exponer una sección Markdown componible en `6B.4` sin colisiones de encabezados ni recálculo.

## Goals

*   **Aislamiento de Fases 1–6A**: Consumir los dos Parquets en solo lectura sin modificar `src/ingesta/config.py`, módulos o datos de Fases 1–5 y Fase 6A, ni las `218` pruebas vigentes.
*   **Paridad contable verificada en RAM**: Garantizar paridad exacta mes a mes (`diferencia máxima = 0` en `180` meses) entre `homi_final.parquet` y `panel_nacional_mensual.parquet`, constancia intra-anual exacta de `poblacion_continental` (`int64`) y cierre aditivo de tasas `QS`/`YS` dentro de `TOLERANCIA_ADITIVA_TASAS` (`1e-9`).
*   **Catálogo mensual de hitos (`catalogo_hitos_seguridad_mensual.parquet`)**: Publicar `180` filas con llave única `periodo` (cruce 1:1 con `panel_nacional_mensual.parquet` sin colisiones `_x`/`_y`), cuatro dummies binarias (`>= 2` meses activos en `completo`, con `2024-04 = 0` en estados de excepción por la regla `>= 10 días`), metadatos deterministas y auditoría de varianza cero y colinealidad con intercepto bajo `anio <= anio_max`.
*   **Series multirresolución y `STL` sin fuga (`series_temporales_eda_6b.parquet`)**: Publicar `MS` (`180`), `QS` (`60`) y `YS` (`15`) en `completo` (`255` filas) más `MS` en `entrenamiento` (`<= anio_max`, sumando `423` filas para `2023` y `411` para `2022`), aplicando `STL(period=12, seasonal=7, robust=True)` en niveles y `log1p(y)` (en espacio logarítmico, error de reconstrucción `<= 1e-9`) con invariancia bit a bit del subconjunto `entrenamiento`.
*   **Cambios de régimen `PELT` sin fuga (`quiebres_pelt_6b.parquet`)**: Ejecutar `PELT` (`jump=1`, `min_size=6`) sobre `24` configuraciones (`{completo, entrenamiento} × {log1p, tasa} × {l2, rbf} × {0.5, 1.0, 2.0}`), recortando la serie de entrada antes de ajustar `l2` (BIC con MAD centrada de primeras diferencias y guardas para `MAD == 0` / ruido nulo) y `rbf` (`ln(T)`), preservando las `24` configuraciones con fila centinela ante `0` quiebres, cruzando quiebres contra inicios de episodios (`±3 meses`, restringido a episodios previos a `T_sub` en `entrenamiento`), manteniendo el bloque `entrenamiento` 100% invariante bit a bit en todas sus columnas, y separando la advertencia exógena `alerta_quiebre_ssc_2010` junto con los puntos ciegos inicial y terminal.
*   **Composición temporal (`composicion_temporal_6b.parquet`)**: Publicar conteos y porcentajes mensuales (`MS`) y anuales (`YS`) en `2010–2024` con ceros explícitos y `100%` de categorías preservadas en Parquet para `tipo_arma`, `zona_tipo`, `lugar_especifico` y `tipo_delito`.
*   **Perfil semanal/circadiano (`7 × 24`) y diagnóstico `AUX_HORA_SISTEMA`**: Construir la matriz `LUNES..DOMINGO × 0..23` sobre `2010–2024` excluyendo registros inválidos sin imputar desde `AUX_HORA_SISTEMA`, con diagnóstico de solo lectura seguro frente a valores nulos y fuera de rango `[0, 23]`.
*   **Entregables deterministas y pruebas aisladas**: Generar `6` figuras PNG (`300 DPI`) mediante Matplotlib puro (`FigureCanvasAgg`), escribir `reports/eda/analisis_temporal.md` con `SHA-256` idéntico entre corridas consecutivas y función componible para `6B.4`, y cubrir todas las invariantes en `tests/test_analisis_temporal.py` ejecutado 100% en `tmp_path`.

## Non-Goals

*   Modificar `src/ingesta/config.py`, `src/eda_espaciotemporal/__init__.py`, módulos/datos de Fases 1–5 o Fase 6A (`unidades_espaciales.py`, `series_exogenas.py`, `auditar_exogenas.py`, `ejecutar_fase6a.py`), `main.py`, `README.md` o cualquiera de las `218` pruebas vigentes.
*   Calcular rezagos (`t-1..t-12`), `ACF`/`PACF`/`CCF`, correlaciones exógenas o `VIF` (corresponden a `6B.3`).
*   Ejecutar análisis espacial formal (`H3`, `KDE`, Ripley, `Gi*`, `I` de Moran o `LISA` — corresponden a `6B.2`).
*   Implementar el orquestador `ejecutar_fase6b.py`, el reporte consolidado `reporte_eda_espaciotemporal_6b.md` o `inspeccion_visual_fase6b.xlsx` (corresponden a `6B.4`).
*   Persistir un 5.º archivo JSON de resumen, un motor dinámico de intervalos calendario de decretos o gráficos interactivos HTML; imputar `hora_aproximada` desde `AUX_HORA_SISTEMA`; o incorporar `model="linear"` en `PELT`.

## Open Questions

*   Ninguna. Quedaron cerrados el catálogo de `6` figuras PNG con `Top-5` en visualización, el universo único `2010–2024` de `composicion_temporal_6b.parquet`, las cotas `2011 <= anio_max <= 2023`, la lectura de `algo.cost.gamma` en `ruptures 1.1.10`, la poda minimalista de esquemas/dataclasses y la extracción de dos auxiliares privados de Fase 6B.

## Critical User Journeys (CUJs)

### CUJ 1: Ejecución reproducible en corte base (`anio_max=2023`) y corrida espejo (`anio_max=2022`)

*   **Given**: El repositorio contiene `homi_final.parquet` y `panel_nacional_mensual.parquet` verificados y el entorno `.venv` con `statsmodels`, `ruptures` y `matplotlib`.
*   **When**: El investigador ejecuta `python -m src.eda_espaciotemporal.analisis_temporal` (defecto `--anio-max 2023`) dos veces consecutivas, o ejecuta `--anio-max 2022` indicando rutas separadas (`--output-dir`, `--figures-dir`, `--report-path`).
*   **Then**: El proceso valida todas las reglas en RAM, escribe los `4` Parquets, las `6` figuras PNG (`300 DPI`) y el reporte Markdown, retorna código `0`, produce `SHA-256` idéntico del reporte y tablas idénticas en corridas repetidas, y rechaza con `ValueError` (código `1`) cualquier intento de correr `--anio-max != 2023` apuntando a una ruta canónica por defecto.

### CUJ 2: Consumo verificado desde `6B.3`, `6B.4` y Fase 7 sin fuga temporal

*   **Given**: Los artefactos de `6B.1` están generados y `analisis_temporal.py` expone sus constantes de esquema y `renderizar_seccion_temporal(resultado, *, nivel_base=2)`.
*   **When**: `6B.3` une `panel_nacional_mensual.parquet` con `catalogo_hitos_seguridad_mensual.parquet` mediante `merge(..., on="periodo", validate="one_to_one")` y filtra `composicion_temporal_6b.parquet` por `anio <= anio_max`, o `6B.4` invoca el módulo en proceso para componer `reporte_eda_espaciotemporal_6b.md`.
*   **Then**: El cruce por `periodo` cubre los `180` meses sin duplicados ni colisiones `_x`/`_y`, el reporte identifica las dummies de varianza cero bajo `anio <= anio_max` (que `6B.3`/Fase 7 excluyen automáticamente recalculando `var == 0` sobre la ventana filtrada), las particiones `alcance == "entrenamiento"` de `series_temporales_eda_6b.parquet` y `quiebres_pelt_6b.parquet` permanecen 100% invariantes bit a bit en todas sus columnas ante mutaciones en `anio > anio_max`, y la sección Markdown encaja bajo `nivel_base`.

### CUJ 3: Fallo temprano en memoria ante insumos corruptos y manejo seguro de casos borde

*   **Given**: Un insumo sintético o actualizado introduce descuadres entre `homi_final` y `panel_nacional`, fechas fuera de rango, `--anio-max` inválido, horas corruptas (`NaN`, `< 0`, `>= 24`, `±inf`), `AUX_HORA_SISTEMA` con `pd.NA` o fuera de `[0, 23]`, o una serie con `MAD(diff) == 0` / ruido nulo.
*   **When**: Se ejecuta `ejecutar_pipeline(...)` o el CLI.
*   **Then**: Ante infracciones de contrato, el proceso lanza `ValueError` (código `1` en CLI) sin modificar archivos previos en disco; ante casos borde estadísticos u horarios válidos, completa sin errores numéricos registrando la condición en las columnas centinela/auditoría y en el reporte.

--------------------------------------------------------------------------------

## Technical Plan (Architecture)

### 1. Flujo de datos en 6 etapas y fronteras de módulos

Para mantener `analisis_temporal.py` legible y evitar duplicar por cuarta vez utilidades transversales de Fase 6A, la lógica se organiza en un entrypoint público y dos módulos auxiliares privados de Fase 6B (sin tocar Fases 1–6A):

*   `src/eda_espaciotemporal/analisis_temporal.py`: entrypoint CLI/API público, contratos de esquema, etapas analíticas, compuerta en RAM y renderizado Markdown componible.
*   `src/eda_espaciotemporal/_utilidades_fase6b.py`: utilidades compartidas para Fase 6B (`formatear_ruta_reporte`, `a_ascii_seguro`, staging y promoción atómica por archivo en dos fases).
*   `src/eda_espaciotemporal/_figuras_temporales.py`: generación de las `6` figuras PNG usando únicamente la API orientada a objetos de Matplotlib (`Figure` + `FigureCanvasAgg` + `rc_context`), sin `seaborn` ni estado global de `pyplot`.

```text
  [INSUMOS CONGELADOS — SOLO LECTURA]
  ├── data/processed/homi_final.parquet (10 columnas consumidas de 21, 2010–2024)
  └── data/processed/fase6a/panel_nacional_mensual.parquet (180 filas × 30 cols, 2010-01..2024-12)
            │
            ▼
  (Etapa 1) Verificación previa y carga en memoria
  ├── Validar `anio_max` (`2011..2023`) y guarda contra sobrescritura de rutas base si `anio_max != 2023`
  ├── Validar esquemas, orden exacto `PERIODOS_PANEL`, no-nulos, `poblacion > 0`, `homicidios >= 0`, `len(homi) > 0`
  └── Paridad temporal interna de `homi_final` y paridad mensual exacta contra `panel_nacional` (`diff == 0`)
            │
            ▼
  (Etapa 2) Catálogo mensual de hitos de seguridad (`180` filas, llave única `periodo`)
  ├── 4 dummies binarias (`2024-04 = 0` en estados de excepción) + metadatos concatenados con `" | "`
  └── Auditoría en RAM: meses activos, varianza (`ddof=1`), rango con intercepto `[1, X_activas]` (`k == 0` seguro)
            │
            ▼
  (Etapa 3) Series multirresolución (`MS`/`QS`/`YS`) y descomposición `STL`
  ├── Completo: `MS` (180) + `QS` (60) + `YS` (15) = 255 filas (`poblacion_continental: int64`, `nunique == 1`)
  ├── Entrenamiento: `MS` (`<= anio_max`, 168 filas en 2023 / 156 en 2022 -> 423 / 411 filas totales)
  └── `STL(period=12, seasonal=7, robust=True)` en niveles y `log1p(y)` sobre arreglo recortado por alcance
            │
            ▼
  (Etapa 4) Quiebres `PELT`, composición temporal y perfil semanal/circadiano
  ├── `PELT(jump=1, min_size=6)` en 24 configs (`completo`/`entrenamiento` × `log1p`/`tasa` × `l2`/`rbf` × `[0.5, 1, 2]`)
  │     ├── Recorte previo a `diff`/MAD/`fit`; `pen_base l2 = 2.0 * sigma_hat**2 * ln(T)`; `rbf = ln(T)`
  │     ├── Guardas `MAD == 0 -> std/sqrt(2)` y `ptp == 0 or sigma_hat == 0 -> centinela 0 quiebres`
  │     └── Cruce con 11 inicios de episodios (`±3 meses`, `indice_inicio_hito < T_sub` en `entrenamiento`)
  ├── Composición `MS` y `YS` (`2010–2024`, rejilla cartesiana con ceros explícitos, `100%` categorías)
  └── Matriz `7 × 24` (`LUNES..DOMINGO × 0..23`): exclusión por unión booleana, diagnóstico `AUX_HORA_SISTEMA` en `[0, 23]`
            │
            ▼
  (Etapa 5) Compuerta de validación integral en RAM (`ValueError` antes de crear archivos)
            │
            ▼
  (Etapa 6) Renderizado determinista y staging en dos fases (`escribir=True`)
  ├── 4 Parquets (`output_dir` plano) + 6 PNGs (`figures_dir`) + 1 Markdown (`report_path`)
  └── Todos los temporales `.<stem>.tmp.<pid><suffix>` se generan primero y luego se promueven con `os.replace()`
```

### 2. Reutilización de Fases 1–6A y contrato de insumos

*   **Congelamiento**: `src/ingesta/config.py` permanece sin cambios. Se importan únicamente constantes existentes: `ANIO_INICIO_ESTUDIO` (`2010`), `ANIO_MAXIMO` (`2024`), `ANIO_CORTE_ANALISIS` (`2023`), `DATA_PROCESSED_FASE6B_DIR`, `NOMBRE_CATALOGO_HITOS_FASE6B`, `NOMBRE_SERIES_TEMPORALES_FASE6B`, `PROJECT_ROOT`, `REPORTS_EDA_DIR`, `REPORTS_FIGURES_EDA_DIR`, `SALIDA_PANEL_NACIONAL_FASE6A` y `SALIDA_PARQUET_FINAL` (evitando acoplarse a `ANIO_MAX_CORRELACIONES_FASE6B` de `6B.3`).
*   **Reutilización de Fase 6A**: `MESES_ES_A_INT` y `TOLERANCIA_ADITIVA_TASAS` (`1e-9`) desde `unidades_espaciales.py`; `COLUMNAS_PANEL_NACIONAL`, `DTYPES_PANEL_NACIONAL`, `PERIODOS_PANEL` y `PERIODOS_PANEL_SET` desde `series_exogenas.py`.
*   **Columnas consumidas de `homi_final.parquet` (10 de las 21 documentadas en [`docs/diccionario_datos.md`](../diccionario_datos.md))**: `fecha_hecho` (`datetime64[ns]`), `anio_hecho` (`Int64`), `mes_hecho` (`category`/`string`), `dia_semana` (`category`/`string`), `hora_aproximada` (`float64`), `AUX_HORA_SISTEMA` (`Int64`, hora entera de auditoría interna del registro policial, `0–23`), `tipo_arma`, `zona_tipo`, `lugar_especifico` y `tipo_delito` (`category`/`string`).

### 3. Esquemas cerrados de los cuatro artefactos Parquet

Todos los Parquets se escriben con `PyArrow`, compresión `Snappy`, `index=False`, normalizando `-0.0` a `0.0` y con ordenamiento determinista por su llave de ordenamiento.

#### 3.1 `catalogo_hitos_seguridad_mensual.parquet` (`180` filas, `10` cols, PK y orden: `['periodo']`, PyArrow Snappy)

Invariante respecto a `--anio-max`. Omite `anio` y `mes` para garantizar cruce 1:1 `merge(..., on="periodo", validate="one_to_one")` con `panel_nacional_mensual.parquet` sin colisiones `_x`/`_y`.

| Columna | Dtype | Semántica y reglas |
| :--- | :--- | :--- |
| `periodo` | `string` | Llave primaria `"YYYY-MM"` en orden exacto `PERIODOS_PANEL`. |
| `hito_covid_confinamiento` | `int8` | `1` en `2020-03..2020-09` (`7` meses); `0` en el resto. |
| `hito_crisis_carcelaria` | `int8` | `1` en `2021-02..2023-12` (`35` meses); `0` en el resto. |
| `hito_estado_excepcion_seguridad` | `int8` | `1` en `25` meses con vigencia `>= 10 días` (`2024-04 = 0`); `0` en el resto. |
| `hito_conflicto_armado_interno` | `int8` | `1` en `2024-01..2024-12` (`12` meses); `0` en el resto. |
| `hito_codigo` | `string` | Códigos activos concatenados con `" \| "` en orden canónico `(1..4)`, o `"NINGUNO"`. |
| `hito_nombre` | `string` | Nombres descriptivos concatenados con `" \| "` en orden canónico, o `"NINGUNO"`. |
| `marco_normativo` | `string` | Decretos Ejecutivos (D.E.) / respaldo concatenados con `" \| "`, o `"NINGUNO"`. |
| `cobertura_territorial` | `string` | Vocabulario cerrado `{"NACIONAL", "FOCALIZADO_PROVINCIAL", "SISTEMA_PENITENCIARIO", "MIXTO", "NINGUNO"}` (`"MIXTO"` si concurren coberturas distintas en el mismo mes). |
| `notas` | `string` | Notas de transición concatenadas con `" \| "`, o `""`. |

**Tabla normativa declarativa (`DEFINICION_HITOS_SEGURIDAD`, orden canónico `1..4`)**:

| Orden | Columna dummy / `hito_codigo` / `hito_nombre` | Episodios activos (`0 -> 1`: 11 inicios) | `marco_normativo` y `cobertura_territorial` |
| :--- | :--- | :--- | :--- |
| 1 | `hito_covid_confinamiento` / `COVID_CONFINAMIENTO` / `"Confinamiento sanitario COVID-19"` | `2020-03..2020-09` (`7` m) | `D.E. 1017 (16-mar-2020), D.E. 1047, D.E. 1074 y D.E. 1126 (hasta 13-sep-2020)` — `NACIONAL`. |
| 2 | `hito_crisis_carcelaria` / `CRISIS_CARCELARIA` / `"Crisis del sistema penitenciario"` | `2021-02..2023-12` (`35` m) | `Masacre penitenciaria 23-feb-2021; D.E. 210 (29-sep-2021) y D.E. 276 (28-nov-2021)` — `SISTEMA_PENITENCIARIO`. |
| 3 | `hito_estado_excepcion_seguridad` / `ESTADO_EXCEPCION_SEGURIDAD` / `"Estados de excepción por seguridad"` | 8 episodios (`25` m, `2024-04 = 0`): `2021-10..2021-12`; `2022-05..2022-06`; `2022-08..2022-09`; `2022-11..2022-12`; `2023-03..2023-05`; `2023-08..2023-09`; `2024-01..2024-03`; `2024-05..2024-12` | `2021-10..2021-12`: `D.E. 224 (18-oct-2021) y D.E. 257 (18-nov-2021)` (`NACIONAL` en `2021-10`; `FOCALIZADO_PROVINCIAL` en `2021-11..2021-12`). `2022-05..2022-06`: `D.E. 411 (29-abr-2022)` (`FOCALIZADO_PROVINCIAL`). `2022-08..2022-09`: `D.E. 527 (14-ago-2022) y D.E. 561 (12-sep-2022)` (`FOCALIZADO_PROVINCIAL`). `2022-11..2022-12`: `D.E. 588 (01-nov-2022)` (`FOCALIZADO_PROVINCIAL`). `2023-03..2023-05`: `D.E. 681 (03-mar-2023) y D.E. 706 (01-abr-2023)` (`FOCALIZADO_PROVINCIAL`). `2023-08..2023-09`: `D.E. 824 (24-jul-2023) y D.E. 841/843 (10-ago-2023)` (`NACIONAL`). `2024-01..2024-03`: `D.E. 110 (08-ene-2024) y D.E. 193 (07-mar-2024)` (`NACIONAL`). `2024-05..2024-12`: `D.E. 250, D.E. 275, D.E. 318/351, D.E. 377, D.E. 410 y D.E. 469` (`FOCALIZADO_PROVINCIAL`). |
| 4 | `hito_conflicto_armado_interno` / `CONFLICTO_ARMADO_INTERNO` / `"Declaratoria de conflicto armado interno"` | `2024-01..2024-12` (`12` m) | `D.E. 111 (09-ene-2024)` — `NACIONAL`. |

*   **Notas literales obligatorias**: `2023-12`: `"Cierre de régimen penitenciario (CRISIS_CARCELARIA) previo al relevo normativo de 2024-01."`; `2024-01`: `"Relevo normativo desde CRISIS_CARCELARIA (2023-12) hacia CONFLICTO_ARMADO_INTERNO (D.E. 111)."`; `2024-04`: `"hito_estado_excepcion_seguridad = 0 por regla >= 10 días: D.E. 193 expiró el 07-abr-2024 y D.E. 250 se emitió el 30-abr-2024 (8 días < 10)."`.
*   **Auditoría de varianza y colinealidad (resumen en memoria y reporte, NO columna del Parquet)**: Para `completo` y `entrenamiento` (`anio <= anio_max`), se calcula meses activos, varianza muestral (`ddof=1`), `elegible_entrenamiento = (varianza_entrenamiento > 0.0)` y colinealidad exacta con intercepto sobre las `k` dummies elegibles (`rank([1, X_elegibles]) < k + 1`; si `k == 0` para `anio_max <= 2019`, `rango = 0` y `colinealidad_exacta = False`). `6B.3` y Fase 7 deben recalcular `var(ddof=1) == 0.0` sobre su ventana filtrada y excluir automáticamente toda dummy constante registrándolo en log.

#### 3.2 `series_temporales_eda_6b.parquet` (`423` filas en `2023` / `411` en `2022`, `18` cols, PK y orden: `['alcance', 'frecuencia', 'periodo']`, PyArrow Snappy)

| Columna | Dtype | Semántica y reglas |
| :--- | :--- | :--- |
| `alcance` | `string` | `{"completo", "entrenamiento"}`. |
| `anio_max_alcance` | `int64` | `2024` en `completo`; `anio_max` en `entrenamiento`. |
| `frecuencia` | `string` | `{"MS", "QS", "YS"}` en `completo` (`180 + 60 + 15 = 255` filas); solo `"MS"` en `entrenamiento`. |
| `periodo` | `string` | `"YYYY-MM"` (`MS`), `"YYYY-Q1".."YYYY-Q4"` (`QS`), `"YYYY"` (`YS`). |
| `fecha_inicio` | `datetime64[ns]` | Primer día calendario del periodo. |
| `anio` | `int64` | Año calendario (`2010..2024`). |
| `mes` | `Int64` | `1..12` en `MS`; `pd.NA` en `QS`/`YS`. |
| `trimestre` | `Int64` | `1..4` en `MS`/`QS`; `pd.NA` en `YS`. |
| `homicidios_continental` | `int64` | Conteo agregado del periodo (en `completo`, `MS`, `QS` y `YS` conservan el total del insumo). |
| `poblacion_continental` | `int64` | Denominador anual continental exacto (validando `nunique() == 1` intra-anual, nunca sumando meses). |
| `tasa_periodo_100k` | `float64` | `100_000.0 * homicidios_continental / poblacion_continental`; cierre aditivo `QS`/`YS` vs. `MS` `<= 1e-9`. |
| `log1p_homicidios` | `float64` | `log1p(homicidios_continental)`. |
| `stl_nivel_tendencia` | `float64` | Tendencia de `STL(homicidios_continental, period=12, seasonal=7, robust=True)` (`NaN` en `QS`/`YS`). |
| `stl_nivel_estacional` | `float64` | Estacionalidad de `STL` en niveles (`NaN` en `QS`/`YS`). |
| `stl_nivel_residuo` | `float64` | Residuo de `STL` en niveles (`NaN` en `QS`/`YS`); `max(abs(tend + est + res - y)) <= 1e-9`. |
| `stl_log1p_tendencia` | `float64` | Tendencia de `STL(log1p_homicidios, period=12, seasonal=7, robust=True)` en espacio `log1p` (`NaN` en `QS`/`YS`). |
| `stl_log1p_estacional` | `float64` | Estacionalidad de `STL` en espacio `log1p` (`NaN` en `QS`/`YS`). |
| `stl_log1p_residuo` | `float64` | Residuo de `STL` en espacio `log1p` (`NaN` en `QS`/`YS`); `max(abs(tend + est + res - log1p_y)) <= 1e-9`. |

#### 3.3 `quiebres_pelt_6b.parquet` (`>= 24` filas, `17` cols, PK y orden: `['alcance', 'serie', 'modelo', 'multiplicador_pen', 'orden_quiebre']`, PyArrow Snappy)

Preserva exactamente las `24` configuraciones `(alcance, serie, modelo, multiplicador_pen)` emitiendo una fila centinela (`n_quiebres_config=0`, `orden_quiebre=0`, `indice_quiebre=pd.NA`, `periodo_quiebre="SIN_QUIEBRE"`, `en_hito_activo=False`, `hito_inicio_mas_cercano="NINGUNO"`, `distancia_meses=pd.NA`) cuando una configuración arroja `0` quiebres. **Contrato obligatorio para consumidores**: filtrar `orden_quiebre > 0` al contar o graficar eventos de quiebre. Ninguna columna de `entrenamiento` consulta `completo`; el consenso (`±1 mes`) y la comparación entre alcances se calculan exclusivamente en memoria al renderizar el reporte y la Figura 4.

| Columna | Dtype | Semántica y reglas |
| :--- | :--- | :--- |
| `alcance` | `string` | `{"completo", "entrenamiento"}`. |
| `anio_max_alcance` | `int64` | `2024` en `completo`; `anio_max` en `entrenamiento`. |
| `serie` | `string` | `{"log1p_homicidios", "tasa_mensual_no_anualizada_100k"}`. |
| `modelo` | `string` | `{"l2", "rbf"}`. |
| `multiplicador_pen` | `float64` | `{0.5, 1.0, 2.0}`. |
| `sigma_hat` | `float64` | En `l2`: MAD centrada de primeras diferencias `median(abs(diff - median(diff))) / (0.6744897501960817 * sqrt(2))`; si `MAD == 0`, respaldo `std(diff, ddof=1) / sqrt(2)`; `0.0` si serie constante o con primera diferencia constante. `NaN` en `rbf`. |
| `sigma_hat_fallback_std` | `bool` | `True` si en `l2` se activó el respaldo `std` (incluido ruido nulo); `False` en caso normal o `rbf`. |
| `gamma_rbf` | `float64` | Ancho de banda leído de `algo.cost.gamma` tras `Pelt(model="rbf", min_size=6, jump=1).fit(y_sub)`; `NaN` en `l2`. |
| `pen_base` | `float64` | `2.0 * (sigma_hat ** 2) * ln(T_sub)` en `l2` (`0.0` si `ptp == 0` o `sigma_hat == 0.0`, cubriendo `[1.0, 2.0, 4.0] * sigma_hat**2 * ln(T_sub)` al multiplicar); `ln(T_sub)` en `rbf`. |
| `pen_efectiva` | `float64` | `multiplicador_pen * pen_base`. |
| `n_quiebres_config` | `int64` | Número de quiebres tras retirar el centinela terminal `T_sub` (`0` en fila centinela). |
| `orden_quiebre` | `int64` | `1..n_quiebres_config` en eventos de quiebre; `0` en fila centinela. |
| `indice_quiebre` | `Int64` | Índice 0-based `k` del primer mes del nuevo régimen (`6 <= k <= T_sub - 6`); `pd.NA` en fila centinela. |
| `periodo_quiebre` | `string` | `periodos[k]` o `"SIN_QUIEBRE"`. |
| `en_hito_activo` | `bool` | `True` si alguna dummy del catálogo vale `1` en `periodo_quiebre`. |
| `hito_inicio_mas_cercano` | `string` | `hito_codigo` de la transición `0 -> 1` (de las `11` definidas en §3.1; en `entrenamiento`, restringidas a `indice_inicio_hito < T_sub`) dentro de `±3 meses` que minimiza `(abs(distancia_meses), orden_canonico_hito, indice_inicio_hito)`, o `"NINGUNO"`. |
| `distancia_meses` | `Int64` | `indice_quiebre - indice_inicio_hito` con signo cuando `abs <= 3`; `pd.NA` en otro caso. |

#### 3.4 `composicion_temporal_6b.parquet` (`9` cols, PK y orden: `['frecuencia', 'periodo', 'variable', 'categoria']`, PyArrow Snappy)

Cubre el universo único `2010–2024` (sin columna `alcance`; `6B.3` filtra `anio <= anio_max`). Persiste `MS` (`180` periodos) y `YS` (`15` periodos, pre-agregada para la Figura 5 y el libro Excel de `6B.4`) sobre rejilla cartesiana completa `(periodos × categorias_observadas)` con ceros explícitos y `100%` de categorías en Parquet. Los valores vacíos o de solo espacios se mapean a `"SIN_DATO"`, preservando intactos códigos registrados como `"SD"`.

| Columna | Dtype | Semántica y reglas |
| :--- | :--- | :--- |
| `frecuencia` | `string` | `{"MS", "YS"}`. |
| `periodo` | `string` | `"YYYY-MM"` (`MS`) o `"YYYY"` (`YS`). |
| `anio` | `int64` | `2010..2024`. |
| `mes` | `Int64` | `1..12` en `MS`; `pd.NA` en `YS`. |
| `variable` | `string` | `{"tipo_arma", "zona_tipo", "lugar_especifico", "tipo_delito"}`. |
| `categoria` | `string` | Categoría observada (nulos/blancos -> `"SIN_DATO"`; `"SD"` preservado). |
| `homicidios` | `int64` | Conteo `>= 0` (cada par `(frecuencia, variable)` conserva el total del insumo). |
| `total_periodo` | `int64` | Total de homicidios del periodo para esa variable. |
| `porcentaje` | `float64` | `100.0 * homicidios / total_periodo` (`0.0` si `total_periodo == 0`; suma `100.0 ± 1e-9` si `total_periodo > 0`). |

### 4. Mecánica anti-fuga, límites metodológicos y auditoría horaria

*   **Aislamiento de `entrenamiento`**: Antes de `STL` y `PELT`, se extrae una copia recortada de los primeros `T_train = (anio_max - 2010 + 1) * 12` meses; ningún estadístico ni cruce de hitos observa índices `>= T_train`. En `PELT (l2)`, la guarda unificada `ptp(y_sub) == 0.0 or sigma_hat == 0.0` emite fila centinela con `0` quiebres (cubre tanto serie constante como serie con primera diferencia constante sin ruido).
*   **Límites documentados en reporte y Figura 4**: (a) efecto escalera de modelos constantes por tramos frente a la rampa `2021–2023`; (b) **ambos puntos ciegos** impuestos por `min_size=6`: inicial (`2010-01..2010-06`) y terminal (últimos `5` meses: `k <= T_sub - 6`, es decir `2024-08..2024-12` en `completo` y `2023-08..2023-12` en `entrenamiento` con `anio_max=2023`); y (c) separación semántica de `alerta_quiebre_ssc_2010` como advertencia de covariable exógena REESS/IESS (`2010`) para `6B.3`/Fase 7.
*   **Perfil semanal/circadiano (`7 × 24`) y diagnóstico `AUX_HORA_SISTEMA`**: Sobre `2010–2024`, `dia_semana` (limpiando espacios extremos) se contrasta contra `("LUNES".."DOMINGO")` y `hora_aproximada` se filtra a valores finitos en `[0, 24)` antes de truncar al entero de hora (`0..23`), sin imputar desde `AUX_HORA_SISTEMA`. `n_excluidos_heatmap` se calcula por unión booleana `(~dia_valido | ~hora_valida)`, garantizando `n_incluidos_heatmap + n_excluidos_heatmap == n_total_homi`. Sobre los registros con `hora_aproximada` válida (`n_hora_valida`), `AUX_HORA_SISTEMA` se particiona en `n_aux_nulo`, `n_aux_fuera_rango` (`< 0` o `>= 24`) y `n_aux_en_rango` (`0 <= aux < 24`, verificando `n_aux_en_rango + n_aux_fuera_rango + n_aux_nulo == n_hora_valida`); `n_discrepancias_exactas` y `n_discrepancias_circulares_gt_1h` (distancia circular `min(|d|, 24 - |d|) > 1`, donde `23 vs 0 -> 1`) se calculan **exclusivamente sobre `n_aux_en_rango`**.

### 5. Compuerta de validación integral en RAM

Antes de crear archivos temporales, `validar_resultados_en_memoria(...)` acumula en un único `ValueError` todas las infracciones sobre `6` familias de reglas: (1) paridad mensual exacta y conservación relacional `total_homicidios = len(df_homi) == int(panel["homicidios_continental"].sum())`; (2) integridad de `catalogo_hitos` (`180` filas, PK única, `>= 2` meses activos por dummy en `completo`, `2024-04 == 0`, vocabulario cerrado); (3) integridad de `series_temporales` (`255 + T_train` filas, PK única, conservación de `total_homicidios` en `MS`/`QS`/`YS` de `completo`, `poblacion_continental` entero con `nunique == 1` intra-anual, cierre aditivo de tasas `<= 1e-9`, reconstrucción `STL <= 1e-9`, `NaN` solo en `QS`/`YS` y valores finitos en `MS`); (4) integridad de `quiebres_pelt` (`24` configuraciones, PK única, `6 <= indice_quiebre <= T_sub - 6` cuando `orden_quiebre > 0`, `gamma_rbf` finito en `rbf`, `abs(distancia_meses) <= 3` o `pd.NA`, `indice_inicio_hito < T_sub` en `entrenamiento`); (5) integridad de `composicion_temporal` (rejilla completa, conservación de `total_homicidios`, suma porcentual `100.0 ± 1e-9` o `0.0`); y (6) cierres exactos de `AuditoriaHoraria`.

### 6. Catálogo de 6 figuras estáticas (`300 DPI`)

Todas se renderizan mediante `matplotlib.figure.Figure` + `FigureCanvasAgg` dentro de `matplotlib.rc_context(...)` (sin `seaborn` ni `pyplot`), guardadas a `300 DPI` con `metadata={"Software": None}`:

1.  `eda_6b_series_multirresolucion.png`: 3 paneles verticales (`MS`, `QS`, `YS`) con doble eje Y (`homicidios_continental` izquierdo, `tasa_periodo_100k` derecho vía `twinx()`), sombreado de los 4 hitos y línea vertical en `anio_max`.
2.  `eda_6b_stl_comparativo.png`: grilla `4 × 2` (Observada, Tendencia, Estacionalidad, Residuo × Niveles vs. `log1p(y)`) superponiendo `completo` y `entrenamiento` hasta `anio_max`.
3.  `eda_6b_quiebres_pelt_principal.png`: 2 paneles (`log1p(y)` y `tasa_mensual_no_anualizada_100k`) con líneas verticales de quiebres a `1.0x` (`l2` y `rbf`, filtrando `orden_quiebre > 0`) en `completo`, hitos y corte `anio_max`.
4.  `eda_6b_pelt_sensibilidad_alcance.png`: gráfico temporal de bandas (*strip plot*) con las `24` configuraciones en eje Y (filtrando `orden_quiebre > 0`, anotando `"SIN_QUIEBRE"` cuando aplique), bandas `±3 meses` en los `11` inicios de episodio (`0 -> 1`), marcación de ambos puntos ciegos (`2010-01..2010-06` y últimos `5` meses) y resaltado en memoria de consenso/concordancia entre alcances.
5.  `eda_6b_composicion_temporal.png`: grilla `2 × 2` anual (`YS`) apilada al `100%` para las `4` variables; si alguna supera `5` categorías, conserva el Top-5 por homicidios acumulados `2010–2024` descendente (desempate alfabético ascendente) y agrupa el resto bajo `"OTRAS_CATEGORIAS"` (evitando colisión con una categoría literal `"OTROS"`).
6.  `eda_6b_heatmap_dia_hora.png`: mapa de calor `7 × 24` (`LUNES..DOMINGO × 00..23`) con `ax.imshow` y `colorbar`, indicando en subtítulo total incluido y exclusiones auditadas.

### 7. Reporte componible (`6B.4`), CLI plano y escritura en dos fases

*   **Composición sin dependencia circular**: El helper interno `_renderizar_seccion_temporal(df_catalogo_hitos, df_series_temporales, df_quiebres_pelt, df_composicion_temporal, matriz_dia_hora, validacion, *, nivel_base: int = 2) -> str` construye las `6` subsecciones analíticas (1. Multirresolución y `STL`, 2. Quiebres `PELT` y consenso/comparación entre alcances en memoria, 3. Hitos y auditoría de colinealidad, 4. Advertencia exógena REESS/IESS 2010, 5. Composición delictiva, 6. Perfil `7 × 24` y diagnóstico `AUX_HORA_SISTEMA`) validando `1 <= nivel_base <= 4` (entero no booleano). `renderizar_reporte_analisis_temporal(...)` invoca ese helper antes de instanciar el `ResultadoAnalisisTemporal` inmutable; la fachada pública `renderizar_seccion_temporal(resultado: ResultadoAnalisisTemporal, *, nivel_base: int = 2) -> str` delega al mismo helper para `6B.4`.
*   **Determinismo byte a byte**: `UTF-8`, `newline="\n"`, sin marcas de tiempo ni `locale` del SO, rutas POSIX relativas a `PROJECT_ROOT` (o `<externo>/<nombre>`), escape de `|` y saltos de línea en celdas Markdown, y salida consola ASCII (`cp1252`).
*   **Interfaz CLI plana (`python -m src.eda_espaciotemporal.analisis_temporal`, `main(argv: list[str] | None = None) -> int`, códigos `0`/`1`)**:

| Flag | Valor por defecto | Regla de validación |
| :--- | :--- | :--- |
| `--homi-path` | `SALIDA_PARQUET_FINAL` | Archivo Parquet existente (`FileNotFoundError` -> código `1`). |
| `--panel-nacional-path` | `SALIDA_PANEL_NACIONAL_FASE6A` | Archivo Parquet existente (`180` meses exactos). |
| `--output-dir` | `DATA_PROCESSED_FASE6B_DIR` | Directorio plano (sin subcarpetas ocultas). |
| `--figures-dir` | `REPORTS_FIGURES_EDA_DIR` | Directorio plano para los `6` PNG. |
| `--report-path` | `REPORTS_EDA_DIR / "analisis_temporal.md"` | Archivo Markdown de salida. |
| `--anio-max` | `ANIO_CORTE_ANALISIS` (`2023`) | Entero `2011 <= anio_max <= 2023`; si `!= 2023` y `escribir=True`, rechaza con `ValueError` cualquier coincidencia con rutas canónicas por defecto. |

*   **Staging en dos fases y `escribir=False`**: Cuando `escribir=False`, `ejecutar_pipeline(...)` no crea directorios ni renderiza figuras PNG. Cuando `escribir=True`, se escriben primero los `11` archivos temporales hermanos (`f".{dest.stem}.tmp.{os.getpid()}{dest.suffix}"`) y solo al concluir los `11` se promueven uno a uno mediante `os.replace()` (escritura atómica **por archivo**), limpiando todo temporal remanente en `finally`.

--------------------------------------------------------------------------------

## Alternatives Considered

### Alternative A: Reducir salidas a 2 Parquets eliminando `quiebres_pelt_6b.parquet` y `composicion_temporal_6b.parquet`
*   **Pros**: Menos archivos y esquemas en `data/processed/fase6b/`.
*   **Cons**: Mezclaría quiebres y composición categórica en tablas polimórficas con nulos masivos u obligaría a `6B.3` a recalcular agregaciones desde `homi_final.parquet`.
*   **Reason for Rejection**: Mantener cuatro Parquets de granularidad única y llave primaria sin nulos entrega insumos directamente consumibles por `6B.3` y `6B.4`.

### Alternative B: Eliminar `STL` en niveles y calcular `QS`/`YS` solo en memoria
*   **Pros**: Reduce seis columnas y `75` filas en `series_temporales_eda_6b.parquet`.
*   **Cons**: Pierde el contraste empírico niveles vs. `log1p(y)` necesario para evidenciar la heterocedasticidad `2021–2023` y deja sin persistir series regulares `QS`/`YS` verificadas.
*   **Reason for Rejection**: La tesis requiere contrastar explícitamente ambas escalas y conservar series `MS`/`QS`/`YS` con cierre contable verificado.

### Alternative C: Añadir nuevas constantes de `6B.1` en `src/ingesta/config.py`
*   **Pros**: Centraliza todos los nombres de `6B.1` en un único archivo de configuración.
*   **Cons**: Rompe el congelamiento de `src/ingesta/config.py` y abre riesgo de regresión sobre Fases 1–5 y Fase 6A (`218` pruebas vigentes).
*   **Reason for Rejection**: `config.py` permanece congelado durante `6B.1`; las rutas hermanas se derivan desde `DATA_PROCESSED_FASE6B_DIR` y `REPORTS_EDA_DIR` y se exportan desde `analisis_temporal.py` (consolidables en `config.py` en `6B.4`).

### Alternative D: Mantener `hito_estado_excepcion_seguridad = 1` en `2024-04`
*   **Pros**: Evita un mes en `0` dentro de `2024`.
*   **Cons**: Contraviene la regla objetiva `>= 10 días` (D.E. 193 expiró el `07-abr-2024` y D.E. 250 se emitió el `30-abr-2024`: `8 días < 10`) y produce colinealidad perfecta con `hito_conflicto_armado_interno` durante todo `2024`.
*   **Reason for Rejection**: Aplicar estrictamente `>= 10 días` preserva el criterio objetivo y el rango completo de la matriz en `completo`.

### Alternative E: Persistir `QS` y `YS` dentro del alcance `entrenamiento`
*   **Pros**: Simetría de frecuencias en ambos alcances.
*   **Cons**: `STL` solo aplica en `MS`, y `QS`/`YS` son agregaciones puntuales sin fuga bilateral derivables filtrando `anio <= anio_max` sobre `completo`.
*   **Reason for Rejection**: Limitar `entrenamiento` a `MS` evita duplicación redundante (`423` filas en `2023`; `411` en `2022`).

### Alternative F: Subcarpetas automáticas en `--output-dir` o 7.º flag `--permitir-sobrescritura-base`
*   **Pros**: Las subcarpetas automáticas evitan colisión de rutas; el 7.º flag permitiría sobrescribir voluntariamente `2023` con `2022`.
*   **Cons**: Las subcarpetas ocultas rompen el contrato plano de Fase 6A; un 7.º flag añade complejidad especulativa para un caso no deseado (sobrescribir el corte base productivo).
*   **Reason for Rejection**: Se conserva `--output-dir` plano con `6` flags y una guarda preventiva de 4 líneas que rechaza escribir sobre rutas canónicas por defecto cuando `anio_max != 2023`.

### Alternative G: Fijar `STL(..., seasonal=13)` en lugar de `seasonal=7`
*   **Pros**: Estacionalidad más suavizada.
*   **Cons**: Se aparta del estándar de `statsmodels` (`7`) y atenúa cambios estacionales recientes en una serie de `15` años con cambio abrupto de nivel.
*   **Reason for Rejection**: Fijar explícitamente `seasonal=7` alinea el comportamiento con `statsmodels` y protege contra cambios futuros de defecto.

### Alternative H: Imputar `hora_aproximada` inválida desde `AUX_HORA_SISTEMA`
*   **Pros**: Aumenta cobertura ante horas faltantes o fuera de rango.
*   **Cons**: Oculta defectos de origen y mezcla la variable primaria con la columna auxiliar de auditoría.
*   **Reason for Rejection**: Los registros inválidos se excluyen y auditan explícitamente; `AUX_HORA_SISTEMA` permanece solo como diagnóstico de lectura.

### Alternative I: Incorporar `model="linear"` en `PELT`
*   **Pros**: Capturaría pendientes cambiantes durante la rampa `2021–2023`.
*   **Cons**: Duplica parámetros por segmento (intercepto + pendiente), reduce estabilidad de estimación en ventanas cortas (`156–180` meses con `min_size=6`) y añade un tercer eje de modelos al contraste `l2` vs. `rbf`.
*   **Reason for Rejection**: El contraste `l2` vs. `rbf` con documentación explícita del efecto escalera mantiene parsimonia y estabilidad estadística en `6B.1`.

### Alternative J: Catálogos de 5 o 7 figuras PNG, 5.º archivo JSON o motor de intervalos calendario
*   **Pros**: `5` figuras reducen archivos; `7` figuras separan cada curva; un JSON desacoplaría lectura sin re-ejecución; un motor de fechas derivaría `>= 10 días` en ejecución.
*   **Cons**: `5` figuras omiten visualmente la sensibilidad de las `24` configuraciones; `7` figuras duplican lienzos; un 5.º JSON añade serialización/carga/paridad innecesaria porque `6B.4` encadena módulos en proceso; y los hitos `2020–2024` son hechos históricos cerrados que no justifican un motor de calendario.
*   **Reason for Rejection**: El conjunto de `6` figuras con `4` Parquets, tabla normativa declarativa y composición en memoria cubre todo el análisis sin introducir artefactos ni motores especulativos.

--------------------------------------------------------------------------------

## Risks & Mitigations

*   **Bloqueo parcial de archivos en Windows (`PermissionError`)**: `os.replace()` es atómico por archivo, no transaccional sobre los `11` artefactos. *Mitigación*: validar todo en RAM, generar los `11` temporales completos antes de promover ninguno, limpiar temporales en `finally` y reportar la ruta bloqueada para reejecución idempotente.
*   **Sobrescritura accidental del corte base `2023` en corridas espejo (`--anio-max 2022`)**: Usar `--output-dir` plano permite sobrescribir artefactos si se olvida cambiar una de las tres rutas. *Mitigación*: guarda preventiva en Etapa 1 que lanza `ValueError` cuando `escribir=True` y `anio_max != 2023` si alguna ruta destino coincide con su ruta canónica por defecto.
*   **Acoplamiento al atributo `algo.cost.gamma` de `ruptures 1.1.10`**: Una actualización futura de `ruptures` podría renombrar o cambiar el tipo del atributo. *Mitigación*: validar explícitamente `hasattr(algo.cost, "gamma")`, tipo `float` y finitud (`math.isfinite`) tras `.fit()`, lanzando `ValueError` claro si falla.
*   **Puntos ciegos inicial/terminal y efecto escalera en `PELT`**: `min_size=6` impide detectar quiebres en `2010-01..2010-06` y en los últimos `5` meses (`k <= T_sub - 6`), y modelos constantes por tramos escalonan la rampa `2021–2023`. *Mitigación*: sombrear ambos puntos ciegos en la Figura 4 y documentar las dos limitaciones en `analisis_temporal.md`.
*   **Fuga de rutas locales y ruptura de tablas Markdown**: Rutas en `tmp_path` exponen `C:\Users\...` y categorías con `|` o saltos de línea rompen tablas GFM. *Mitigación*: formatear rutas externas como `<externo>/<nombre>` y escapar `|` y saltos de línea en todo texto tabular del reporte.

--------------------------------------------------------------------------------

## Non-Functional Requirements

*   **Presupuesto de memoria y ejecución (`8 GB RAM`)**: Los insumos ocupan `< 3 MB` y la matriz Gram máxima de `rbf` es `180 × 180` (`< 0.3 MB`). Presupuesto objetivo previo a implementación: pico de RAM estimado `< 400 MB` y ejecución completa estimada `< 10 s` en entorno tibio usando `FigureCanvasAgg` sin estado global de `pyplot`.
*   **Determinismo byte a byte y compatibilidad Windows**: Reporte `UTF-8` con `newline="\n"`, sin marcas de tiempo ni `locale` del SO, rutas POSIX relativas o `<externo>/<nombre>`, y mensajes CLI exclusivamente en ASCII (`cp1252`).
*   **Reversión (*Rollback*)**: Eliminar `src/eda_espaciotemporal/analisis_temporal.py`, `_utilidades_fase6b.py`, `_figuras_temporales.py`, `tests/test_analisis_temporal.py`, los `4` Parquets en `data/processed/fase6b/`, las `6` figuras en `reports/figures/eda/` y `reports/eda/analisis_temporal.md`, sin impacto sobre Fases 1–6A.

--------------------------------------------------------------------------------

## Additional Resources

*   Diccionario de datos de Fase 5 (`homi_final.parquet`): [`docs/diccionario_datos.md`](../diccionario_datos.md).
*   Configuración congelada del proyecto: [`src/ingesta/config.py`](../../src/ingesta/config.py).
*   Módulos hermanos de Fase 6A (solo lectura): [`src/eda_espaciotemporal/unidades_espaciales.py`](../../src/eda_espaciotemporal/unidades_espaciales.py) y [`src/eda_espaciotemporal/series_exogenas.py`](../../src/eda_espaciotemporal/series_exogenas.py) (junto a los módulos congelados `auditar_exogenas.py` y `ejecutar_fase6a.py`).
*   Diseños técnicos aprobados de Fase 6A: [`docs/designs/unidades_espaciales.md`](./unidades_espaciales.md) y [`docs/designs/series_exogenas_y_orquestador.md`](./series_exogenas_y_orquestador.md).

## Future Improvements

*   **Consolidación de Fase 6B en `6B.4`**: Centralizar las rutas nuevas de Fase 6B en `src/ingesta/config.py` durante `6B.4`, e integrar `catalogo_hitos_seguridad_mensual.parquet`, `composicion_temporal_6b.parquet` y `renderizar_seccion_temporal(..., nivel_base=2)` en `6B.3`, `reporte_eda_espaciotemporal_6b.md` y `inspeccion_visual_fase6b.xlsx`.
*   **Contraste `model="linear"` en Fase 7**: Evaluar quiebres con pendiente lineal por tramos sobre `2021–2024` como sensibilidad metodológica de modelado.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

Todos los cambios de código se limitan a `4` archivos nuevos (`3` módulos en `src/eda_espaciotemporal/` y `1` suite en `tests/`). No se modifica ni elimina ningún archivo de Fases 1–5, Fase 6A, `src/ingesta/config.py`, `src/eda_espaciotemporal/__init__.py`, `main.py`, `README.md` ni las `218` pruebas existentes.

### Target Files to Create/Modify

#### 1. `src/eda_espaciotemporal/_utilidades_fase6b.py` (Create)

*   **Type / Scope**: Módulo auxiliar privado compartido para Fase 6B.
*   **Rationale**: Evita copiar por cuarta vez las utilidades de rutas, ASCII `cp1252` y escritura atómica en dos fases de Fase 6A, dejándolas reutilizables para `6B.1..6B.4` sin tocar código congelado.
*   **Proposed Changes**:
    *   `formatear_ruta_reporte(ruta: Path, *, project_root: Path = PROJECT_ROOT) -> str`: devuelve ruta POSIX relativa a `project_root` o `f"<externo>/{ruta.name}"`.
    *   `a_ascii_seguro(texto: str) -> str`: translitera/reemplaza caracteres fuera de ASCII para `stdout`/`stderr` en Windows `cp1252`.
    *   `escapar_celda_markdown(texto: str) -> str`: escapa `|` y normaliza saltos de línea para celdas GFM seguras.
    *   `ruta_temporal_hermana(destino: Path) -> Path`: devuelve `destino.with_name(f".{destino.stem}.tmp.{os.getpid()}{destino.suffix}")`.
    *   `promover_temporales_en_dos_fases(pares: Sequence[tuple[Path, Path]]) -> None`: promueve cada `(temporal, destino)` con `os.replace()`, limpiando todo temporal pendiente en `finally` y propagando `PermissionError` con la ruta exacta bloqueada.

#### 2. `src/eda_espaciotemporal/_figuras_temporales.py` (Create)

*   **Type / Scope**: Módulo auxiliar privado de generación de figuras estáticas para `6B.1`.
*   **Rationale**: Aísla el código de visualización de las `6` figuras multipanel para mantener `analisis_temporal.py` enfocado y elimina `seaborn`, `pyplot` y mutaciones globales de backend.
*   **Proposed Changes**:
    *   `generar_figuras_temporales(df_catalogo_hitos: pd.DataFrame, df_series_temporales: pd.DataFrame, df_quiebres_pelt: pd.DataFrame, df_composicion_temporal: pd.DataFrame, matriz_dia_hora: pd.DataFrame, validacion: ResumenValidacionTemporal, figures_dir: Path, *, top_k: int = 5) -> tuple[tuple[Path, Path], ...]`: crea cada figura usando `matplotlib.figure.Figure` + `FigureCanvasAgg` dentro de `matplotlib.rc_context(...)`, guarda cada PNG en su temporal hermano (`ruta_temporal_hermana`, `dpi=300`, `metadata={"Software": None}`) y devuelve los `6` pares `(temporal, destino)` en orden `FIGURAS_TEMPORALES_6B`.
    *   Implementa las `6` figuras de §6: doble eje `twinx()` en Figura 1, superposición `completo`/`entrenamiento` en Figura 2, filtro `orden_quiebre > 0` en Figuras 3–4, consenso/comparación en memoria y sombreado de ambos puntos ciegos en Figura 4, ranking `Top-5` (`homicidios` desc., `categoria` asc., residuo `"OTRAS_CATEGORIAS"`) en Figura 5, y `ax.imshow` + `colorbar` en Figura 6.

#### 3. `src/eda_espaciotemporal/analisis_temporal.py` (Create)

*   **Type / Scope**: Módulo Python ejecutable de Fase `6B.1` (`python -m src.eda_espaciotemporal.analisis_temporal`).
*   **Rationale**: Implementa de forma autocontenida las `6` etapas analíticas, la compuerta de validación en RAM, el reporte componible con `6B.4` y el CLI plano con congelamiento estricto de Fases 1–6A.
*   **Proposed Changes**:
    1.  **Constantes públicas**:
        *   Rutas y nombres: `DEFAULT_HOMI_PATH`, `DEFAULT_PANEL_NACIONAL_PATH`, `DEFAULT_OUTPUT_DIR`, `DEFAULT_FIGURES_DIR`, `DEFAULT_REPORT_PATH`, `DEFAULT_ANIO_MAX = ANIO_CORTE_ANALISIS` (`2023`), `ARCHIVO_CATALOGO_HITOS`, `ARCHIVO_SERIES_TEMPORALES`, `ARCHIVO_QUIEBRES_PELT`, `ARCHIVO_COMPOSICION_TEMPORAL`, `FIGURAS_TEMPORALES_6B`.
        *   Colecciones y mapeos inmutables (`tuple` / `MappingProxyType`): `COLUMNAS_HOMI_REQUERIDAS` (las `10` columnas de §2), `COLUMNAS_CATALOGO_HITOS`/`DTYPES_CATALOGO_HITOS`, `COLUMNAS_SERIES_TEMPORALES`/`DTYPES_SERIES_TEMPORALES`, `COLUMNAS_QUIEBRES_PELT`/`DTYPES_QUIEBRES_PELT`, `COLUMNAS_COMPOSICION_TEMPORAL`/`DTYPES_COMPOSICION_TEMPORAL`, `COLUMNAS_HITOS_DUMMIES` (en orden canónico `1..4`), `DEFINICION_HITOS_SEGURIDAD` (tabla normativa exacta de §3.1), `DIAS_SEMANA_ORDEN`, `COBERTURAS_TERRITORIALES_VALIDAS`, `VARIABLES_COMPOSICION`, `MULTIPLICADORES_PELT = (0.5, 1.0, 2.0)`.
        *   Parámetros escalares: `STL_PERIOD = 12`, `STL_SEASONAL = 7`, `STL_ROBUST = True`, `PELT_JUMP = 1`, `PELT_MIN_SIZE = 6`, `VENTANA_CRUCE_HITOS_MESES = 3`, `VENTANA_CONSENSO_PELT_MESES = 1`, `CONSTANTE_MAD_NORMAL = 0.6744897501960817`, `TOP_K_COMPOSICION_FIGURA = 5`, `ANIO_MAX_MINIMO = ANIO_INICIO_ESTUDIO + 1` (`2011`), `ANIO_MAX_LIMITE_SUPERIOR = ANIO_MAXIMO - 1` (`2023`).
    2.  **Estructuras inmutables (`3` `@dataclass(frozen=True)` con anotaciones completas)**:
        *   `AuditoriaHoraria`: `n_total_homi: int`, `n_incluidos_heatmap: int`, `n_excluidos_heatmap: int`, `n_hora_valida: int`, `n_aux_nulo: int`, `n_aux_en_rango: int`, `n_aux_fuera_rango: int`, `n_discrepancias_exactas: int`, `n_discrepancias_circulares_gt_1h: int`.
        *   `ResumenValidacionTemporal`: `anio_max: int`, `total_homicidios: int`, `max_abs_diff_mensual_homi_panel: int`, `max_error_aditivo_tasas_qs: float`, `max_error_aditivo_tasas_ys: float`, `max_error_stl_nivel: float`, `max_error_stl_log1p: float`, `n_configs_pelt: int`, `n_configs_pelt_fallback_std: int`, `n_configs_pelt_cero_quiebres: int`, `meses_alerta_ssc_2010: int`, `auditoria_dummies_hitos: tuple[dict[str, object], ...]`, `rango_matriz_hitos_completo: int`, `rango_matriz_hitos_entrenamiento: int`, `dummies_excluidas_entrenamiento: tuple[str, ...]`, `colinealidad_exacta_completo: bool`, `colinealidad_exacta_entrenamiento: bool`, `auditoria_horaria: AuditoriaHoraria`.
        *   `ResultadoAnalisisTemporal`: `df_catalogo_hitos: pd.DataFrame`, `df_series_temporales: pd.DataFrame`, `df_quiebres_pelt: pd.DataFrame`, `df_composicion_temporal: pd.DataFrame`, `matriz_dia_hora: pd.DataFrame`, `validacion: ResumenValidacionTemporal`, `reporte_markdown: str`.
    3.  **Funciones de pipeline por etapa**:
        *   `_validar_anio_max_y_rutas(anio_max: int, *, output_dir: Path, figures_dir: Path, report_path: Path, escribir: bool) -> int`: rechaza booleanos o valores fuera de `2011..2023`; si `escribir=True` y `anio_max != DEFAULT_ANIO_MAX`, lanza `ValueError` si alguna ruta resuelta coincide con `DEFAULT_OUTPUT_DIR`, `DEFAULT_FIGURES_DIR` o `DEFAULT_REPORT_PATH`.
        *   `_cargar_y_validar_insumos(homi_path: Path, panel_nacional_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]`: lee ambos Parquets con `pyarrow`, valida `COLUMNAS_HOMI_REQUERIDAS`, `COLUMNAS_PANEL_NACIONAL`/`DTYPES_PANEL_NACIONAL`, orden exacto `panel["periodo"].tolist() == list(PERIODOS_PANEL)`, `len(df_homi) > 0`, `poblacion_continental > 0`, `homicidios_continental >= 0`, `fecha_hecho`/`anio_hecho`/`mes_hecho` sin nulos, meses en `MESES_ES_A_INT`, pertenencia a `PERIODOS_PANEL_SET`, paridad interna de fechas y paridad mensual exacta contra `panel_nacional`.
        *   `construir_catalogo_hitos(anio_max: int) -> tuple[pd.DataFrame, dict[str, object]]`: construye las `180` filas (`10` columnas, orden `['periodo']`) desde `DEFINICION_HITOS_SEGURIDAD` y calcula auditoría de varianza (`ddof=1`), `elegible_entrenamiento = (var > 0.0)` y rango con intercepto `[1, X_elegibles]` contemplando `k == 0`.
        *   `construir_series_y_stl(df_panel: pd.DataFrame, anio_max: int) -> pd.DataFrame`: genera `completo` (`MS`/`QS`/`YS`) y `entrenamiento` (`MS`), valida `poblacion_continental` entero con `nunique() == 1`, aplica `STL(..., period=12, seasonal=7, robust=True)` sobre arreglos `np.asarray(..., dtype=np.float64)` 1D recortados por alcance, normaliza `-0.0` y ordena por `['alcance', 'frecuencia', 'periodo']` (`kind="mergesort"`).
        *   `detectar_quiebres_pelt(df_series: pd.DataFrame, df_catalogo_hitos: pd.DataFrame, anio_max: int) -> pd.DataFrame`: mapea `"log1p_homicidios" -> "log1p_homicidios"` y `"tasa_mensual_no_anualizada_100k" -> "tasa_periodo_100k"`, recorta `y_sub = np.asarray(y[:T_sub], dtype=np.float64).copy()`, aplica `l2` (`MAD` centrada `np.median(np.abs(diff - np.median(diff)))`, respaldo `std/sqrt(2)`, guarda `ptp == 0.0 or sigma_hat == 0.0`, `pen_base = 2.0 * (sigma_hat ** 2) * ln(T_sub)`) o `rbf` (`ln(T_sub)`, validando `hasattr(algo.cost, "gamma")` y finitud), reutiliza un `.fit(y_sub)` por `[0.5, 1.0, 2.0]`, elimina `T_sub`, emite fila centinela ante `0` quiebres, cruza contra los `11` inicios de episodio (`indice_inicio_hito < T_sub` en `entrenamiento`, desempate `(abs(dist), orden_canonico_hito, indice_inicio_hito)`), y ordena por `['alcance', 'serie', 'modelo', 'multiplicador_pen', 'orden_quiebre']`.
        *   `construir_composicion_temporal(df_homi: pd.DataFrame) -> pd.DataFrame`: normaliza las `4` variables con `.astype("string").str.strip().replace("", pd.NA).fillna("SIN_DATO")` (preservando `"SD"`), arma rejilla cartesiana `MS`/`YS` con ceros explícitos y protege `total_periodo == 0 -> 0.0`.
        *   `construir_perfil_dia_hora(df_homi: pd.DataFrame) -> tuple[pd.DataFrame, AuditoriaHoraria]`: limpia espacios en `dia_semana`, filtra `np.isfinite(h) & (h >= 0.0) & (h < 24.0)` previo a `np.floor(h)`, ensambla matriz `7 × 24`, calcula `n_excluidos_heatmap` por unión booleana y restringe `n_discrepancias_exactas` y `d_circ` a `n_aux_en_rango` (`0 <= aux_int < 24`).
        *   `validar_resultados_en_memoria(df_homi: pd.DataFrame, df_panel: pd.DataFrame, df_catalogo_hitos: pd.DataFrame, df_series_temporales: pd.DataFrame, df_quiebres_pelt: pd.DataFrame, df_composicion_temporal: pd.DataFrame, matriz_dia_hora: pd.DataFrame, auditoria_hitos: dict[str, object], auditoria_horaria: AuditoriaHoraria, *, anio_max: int) -> ResumenValidacionTemporal`: ejecuta las `6` familias de invariantes de §5 sin `assert`.
        *   `_renderizar_seccion_temporal(...) -> str`, `renderizar_seccion_temporal(resultado: ResultadoAnalisisTemporal, *, nivel_base: int = 2) -> str` y `renderizar_reporte_analisis_temporal(df_catalogo_hitos, df_series_temporales, df_quiebres_pelt, df_composicion_temporal, matriz_dia_hora, validacion, *, homi_path: Path, panel_nacional_path: Path, output_dir: Path, figures_dir: Path, report_path: Path) -> str`.
        *   `_escribir_artefactos(resultado: ResultadoAnalisisTemporal, *, output_dir: Path, figures_dir: Path, report_path: Path) -> None`: crea temporales de los `4` Parquets, invoca `generar_figuras_temporales(...)`, escribe el temporal Markdown (`UTF-8`, `\n`) y llama a `promover_temporales_en_dos_fases(...)`.
        *   `ejecutar_pipeline(*, homi_path: Path = DEFAULT_HOMI_PATH, panel_nacional_path: Path = DEFAULT_PANEL_NACIONAL_PATH, output_dir: Path = DEFAULT_OUTPUT_DIR, figures_dir: Path = DEFAULT_FIGURES_DIR, report_path: Path = DEFAULT_REPORT_PATH, anio_max: int = DEFAULT_ANIO_MAX, escribir: bool = True) -> ResultadoAnalisisTemporal`.
        *   `_construir_parser_cli() -> argparse.ArgumentParser` y `main(argv: list[str] | None = None) -> int`.

#### 4. `tests/test_analisis_temporal.py` (Create)

*   **Type / Scope**: Suite de pruebas unitarias e integración en `pytest`, 100% aislada en `tmp_path`.
*   **Rationale**: Verifica invariantes matemáticas, invariancia anti-fuga bit a bit, casos borde y determinismo `SHA-256` sin alterar las `218` pruebas existentes ni escribir en carpetas productivas.
*   **Proposed Changes**:
    *   **Generador sintético en `tmp_path`**: Crea pares coherentes `homi_final.parquet` + `panel_nacional_mensual.parquet` (`180` meses, dtypes reales) para validar `STL` y `PELT` de forma aislada y determinista en memoria/`tmp_path`.
    *   **18 pruebas unitarias**:
        1. Validación de `--anio-max` y guarda de rutas base: rechaza `2010`, `2024`, `2025` y booleanos (`True`); rechaza `anio_max=2022` con `escribir=True` sobre cualquier ruta canónica por defecto; acepta `2011..2023` en rutas separadas y verifica igualdad de rutas por defecto contra `SALIDA_CATALOGO_HITOS_FASE6B` y `SALIDA_SERIES_TEMPORALES_FASE6B`.
        2. Verificación previa de insumos: rechaza descuadre de `1` evento, `panel` desordenado, `fecha_hecho`/`anio_hecho`/`mes_hecho` nulos o inconsistentes, `poblacion_continental <= 0`, `homicidios_continental < 0`, o `homi_final` vacío sin escribir en disco.
        3. Catálogo de hitos (`180 × 10`, llave `['periodo']`): `merge(..., on="periodo", validate="one_to_one")` con `panel_nacional` sin columnas `_x`/`_y`, ninguna dummy con solo `1` mes activo en `completo`, `2024-04 == 0`, vocabulario cerrado, notas literales (`2023-12`, `2024-01`, `2024-04`), rango con intercepto en `completo`, detección de `hito_conflicto_armado_interno` no elegible en `2023`/`2022`, y caso borde `anio_max=2015` (`k == 0 -> rango = 0, colinealidad = False`).
        4. Series `MS`/`QS`/`YS`: `423` filas en `2023` y `411` en `2022`, conservación del total observado, `poblacion_continental: int64` (rechazo si `nunique > 1` intra-anual), cierre aditivo `QS`/`YS <= 1e-9` y `NaN` solo en `QS`/`YS`.
        5. Reconstrucción `STL` niveles y `log1p`: `max(abs(tend + est + res - y)) <= 1e-9` en espacio original y logarítmico.
        6. **Invariancia anti-fuga bit a bit (`anio_max=2023` y `2022`)**: Mutar conteos/tasas en `anio > anio_max` en ambos insumos y comprobar igualdad bit a bit (`equals` / `np.array_equal`) sobre **todas las columnas** de `alcance == "entrenamiento"` en `series_temporales` y `quiebres_pelt`.
        7. `PELT (l2)` y casos borde: `pen_base == 2.0 * (sigma_hat ** 2) * ln(T_sub)`, `sigma_hat_fallback_std == True` con `MAD(diff) == 0`, y fila centinela de `0` quiebres ante serie constante y ante rampa lineal exacta (`std(diff) == 0`).
        8. `PELT (rbf)` y `24` configuraciones: `gamma_rbf` finito leído de `CostRbf`, ausencia del centinela terminal `T_sub` en `indice_quiebre` y preservación de las `24` configuraciones con centinela `orden_quiebre == 0`.
        9. Cruce `PELT × hitos` (`±3 meses`) y desempates: `en_hito_activo`, `hito_inicio_mas_cercano` (`hito_codigo` o `"NINGUNO"`), `abs(distancia_meses) <= 3` o `pd.NA`, desempate determinista ante equidistancia (`+2` vs `-2` y `2024-01`) y exclusión de episodios `>= T_sub` en `entrenamiento`.
        10. Reporte Markdown: presencia de separación semántica de `alerta_quiebre_ssc_2010`, efecto escalera y ambos puntos ciegos (`2010-01..2010-06` y últimos `5` meses), y escape seguro de `|` en categorías sintéticas.
        11. Composición temporal: `100%` de categorías en Parquet (incluso `> 5` sintéticas mientras Figura 5 agrupa en `"OTRAS_CATEGORIAS"` sin colisionar con `"OTROS"` literal), nulos/blancos -> `"SIN_DATO"`, `"SD"` preservado, ceros explícitos, `total_periodo == 0 -> 0.0` y suma `100.0 ± 1e-9`.
        12. Perfil `7 × 24`: orden `LUNES -> DOMINGO`, exclusión de `NaN`, `-0.1`, `24.0`, `25.5`, `±inf`, `dia_semana` inválido y fila con ambos inválidos (sin doble conteo), verificando `n_incluidos_heatmap + n_excluidos_heatmap == n_total_homi`.
        13. Diagnóstico `AUX_HORA_SISTEMA`: manejo de `pd.NA`, valores fuera de rango (`-1`, `24`, `99`) contabilizados solo en `n_aux_fuera_rango` (sin contaminar `d_circ`), `23 vs 0 -> d_circ == 1 (no > 1h)` y `23 vs 1 -> d_circ == 2 (> 1h)`, verificando `n_aux_en_rango + n_aux_fuera_rango + n_aux_nulo == n_hora_valida`.
        14. Composición `6B.4`: `renderizar_seccion_temporal(resultado, nivel_base=3)` inicia en `###` sin `H1`/`H2`, y rechaza `nivel_base` fuera de `1..4` o booleano.
        15. Staging en dos fases y no sobrescritura: fallo de validación deja intactos archivos previos; `PermissionError` simulado en `os.replace()` no deja temporales `.tmp.` huérfanos.
        16. Figuras `FigureCanvasAgg` y `escribir=False`: `escribir=False` no crea directorios ni PNGs; `escribir=True` genera los `6` PNG válidos (incluyendo serie constante sin error por filas centinela).
        17. Determinismo `SHA-256` y CLI plano: dos corridas consecutivas producen `SHA-256` idéntico de `analisis_temporal.md` sin marcas de tiempo ni rutas `C:\Users\...`, y una corrida espejo `--anio-max 2022` en rutas separadas no altera `2023`.
        18. Errores CLI: `main(...) == 1` con diagnóstico ASCII en `stderr` ante ruta inexistente o `--anio-max` inválido.
    *   **Integración solo lectura sobre insumos reales (salida en `tmp_path`)**: Ejecuta `ejecutar_pipeline(...)` sobre `homi_final.parquet` y `panel_nacional_mensual.parquet`, verificando `total_homicidios == 38_565` en `MS`/`QS`/`YS` y composición, `180` filas en hitos, `423` en series (`2023`), `24` configuraciones en `PELT`, cierre contable horario (`n_incluidos_heatmap + n_excluidos_heatmap == 38_565` y `n_aux_en_rango + n_aux_fuera_rango + n_aux_nulo == n_hora_valida`), `6` PNG válidos y determinismo `SHA-256`.

#### 5. Artefactos generados en ejecución productiva (Create at runtime)

*   `data/processed/fase6b/catalogo_hitos_seguridad_mensual.parquet`: `180 × 10` (`4` dummies, metadatos y notas de transición).
*   `data/processed/fase6b/series_temporales_eda_6b.parquet`: `423 × 18` (`anio_max=2023`, `MS`/`QS`/`YS` + `STL`).
*   `data/processed/fase6b/quiebres_pelt_6b.parquet`: `>= 24 × 17` (`24` configuraciones `PELT` + cruce con hitos).
*   `data/processed/fase6b/composicion_temporal_6b.parquet`: `MS` y `YS` (`9` cols, `100%` categorías).
*   `reports/figures/eda/`: `eda_6b_series_multirresolucion.png`, `eda_6b_stl_comparativo.png`, `eda_6b_quiebres_pelt_principal.png`, `eda_6b_pelt_sensibilidad_alcance.png`, `eda_6b_composicion_temporal.png`, `eda_6b_heatmap_dia_hora.png`.
*   `reports/eda/analisis_temporal.md`: reporte determinista byte a byte.

### Execution Phases & Checkpoints

*   **Fase 1 — Módulos de `6B.1`**: Crear `_utilidades_fase6b.py`, `_figuras_temporales.py` y `analisis_temporal.py`. *Checkpoint*: `.venv\Scripts\python.exe -m src.eda_espaciotemporal.analisis_temporal --help` retorna código `0` listando los `6` flags y la regla de rutas separadas.
*   **Fase 2 — Pruebas y no regresión**: Crear `tests/test_analisis_temporal.py`. *Checkpoint*: `.venv\Scripts\python.exe -m pytest tests/ -v` pasa con código `0` (`218` pruebas existentes + nueva suite, sin residuos productivos).
*   **Fase 3 — Corrida productiva, espejo y congelamiento**: Ejecutar el CLI dos veces consecutivas (`--anio-max 2023`) verificando `SHA-256` idéntico de `reports/eda/analisis_temporal.md`, validar corrida espejo `--anio-max 2022` en directorio temporal (`411` filas en `series_temporales`) y auditar `git status` / `git diff`.

### Verification Plan

*   **Suite nueva**: `.venv\Scripts\python.exe -m pytest tests/test_analisis_temporal.py -v` -> código `0`.
*   **Regresión total**: `.venv\Scripts\python.exe -m pytest tests/ -v` -> `218` pruebas existentes + suite `6B.1` pasan con código `0`.
*   **Idempotencia productiva (`2023`)**: Dos ejecuciones consecutivas de `.venv\Scripts\python.exe -m src.eda_espaciotemporal.analisis_temporal` -> `4` Parquets, `6` PNG y `SHA-256` idéntico en `reports/eda/analisis_temporal.md`.
*   **Corrida espejo (`2022`)**: Ejecutar con `--anio-max 2022` en rutas temporales separadas -> `411` filas en `series_temporales_eda_6b.parquet`, rechazo si se omiten rutas separadas, y cero alteración de artefactos `2023`.
*   **Auditoría de congelamiento**: `git status --short` y `git diff --name-only` -> `0` cambios en `src/ingesta/config.py`, `src/eda_espaciotemporal/__init__.py`, Fases 1–5, Fase 6A, `main.py`, `README.md` y pruebas existentes.

--------------------------------------------------------------------------------

<!-- Provenance: Indicates initial structural drafting via EGM. -->

*Drafted with EGM*
