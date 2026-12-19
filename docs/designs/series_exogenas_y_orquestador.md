# Diseño Técnico: Series Exógenas Mensuales y Orquestador CLI (Cierre de Fase 6A)

*   **Author**: Alulestad
*   **Status**: Approved
*   **Date**: 2026-12-18

--------------------------------------------------------------------------------

## Overview

Este diseño especifica el cierre de la Fase 6A (preparación de unidades espaciales y covariables exógenas) de la tesis sobre homicidios intencionales en Ecuador mediante dos módulos nuevos y aislados en `src/eda_espaciotemporal/`: `series_exogenas.py` y `ejecutar_fase6a.py`.

1.  **`src/eda_espaciotemporal/series_exogenas.py`** lee en solo lectura el Índice de Precios al Consumidor (IPC) mensual nacional del Banco Central del Ecuador (`data/raw/variables_adicionales/BCEData-4.2.1-202611302213.xlsx`, hoja `Cuadro`), 8 hojas seleccionadas del Registro Estadístico de Empleo en la Seguridad Social (REESS) del INEC (`data/raw/variables_adicionales/Indicadores Laborales_Empleo_05_2026.xlsx`: `1_1_5`, `2_0_3`, `2_4_3`, `4_2_3`, `5_1_3`, `1_1_8`, `2_1_4` y `2_2_4`) y las salidas verificadas de `unidades_espaciales.py` (`data/processed/fase6a/poblacion_cantonal_2010_2035.parquet` y `data/processed/fase6a/tasas_homicidios_cantonal_mensual.parquet`). Construye dos paneles mensuales balanceados sin pseudorreplicación para la ventana `2010-01` a `2024-12` (`panel_nacional_mensual.parquet` de `180` filas y `panel_provincial_mensual.parquet` de `23 × 180 = 4.140` filas) y un reporte de verificación determinista byte a byte (`reports/eda/verificacion_series_exogenas.md`).
2.  **`src/eda_espaciotemporal/ejecutar_fase6a.py`** proporciona un único punto de entrada CLI para ejecutar la Fase 6A completa de forma reproducible, encadenando `unidades_espaciales` y `series_exogenas` por defecto (y anteponiendo `auditar_exogenas` vía su API pública cuando se activa `--incluir-auditoria`), con validación previa de insumos y detención inmediata con código de salida `1` ante cualquier fallo.

Ningún archivo, constante, tabla o prueba de las Fases 1–5 (`124` pruebas), `src/eda_espaciotemporal/auditar_exogenas.py` (`8` pruebas) ni `src/eda_espaciotemporal/unidades_espaciales.py` se modifica.

## The Problem

Tras completar `unidades_espaciales.py`, la Fase 6A cuenta con tasas mensuales y anuales de homicidios por cada `100.000` habitantes a nivel cantonal (`218` cantones continentales, `38.565` eventos en `2010–2024`), pero las series económicas y laborales necesarias para el análisis temporal y correlacional de la Fase 6B y las covariables contextuales rezagadas de la Fase 7 permanecen en dos libros Excel institucionales heterogéneos y sin un comando único de reconstrucción de Fase 6A. Seis obstáculos concretos impiden consumir esas fuentes de forma directa sin introducir errores estadísticos o contables:

1.  **Riesgo de pseudorreplicación y asimetría de alcances territoriales**: el IPC del BCE existe solo a nivel nacional y el REESS cubre escala nacional (`1_1_5`, `2_0_3`, `2_4_3`, `4_2_3`, `5_1_3`) y provincial (`1_1_8`, `2_1_4`, `2_2_4`), pero no cantonal. Repetir valores nacionales o provinciales sobre los `218` cantones infla artificialmente los grados de libertad en el EDA correlacional. Además, los homicidios consolidados son estrictamente continentales (`218` cantones, sin Galápagos `20`), mientras que el IPC y el REESS nacional cubren los `221` cantones del país (Galápagos representa `~0,17%` de la población nacional: `25.434` en `2010` y `30.082` en `2024`), por lo que cruzar empleo nacional contra población continental mezcla universos geográficos.
2.  **Bloques horizontales desalineados, decimales con coma y base futura en el Excel del BCE (`Cuadro`)**: los valores numéricos vienen almacenados como texto con coma decimal (por ejemplo `"60,319874884508"`). El bloque de índices (fila `12`, `251` columnas desde `Ene 2006`) y el bloque de variaciones porcentuales (fila `29`, `262` columnas desde `Feb 2005`) están desplazados `11` columnas entre sí dentro de la misma pestaña. Además, el índice usa la base oficial `julio 2025 - junio 2026 = 100` (posterior a la ventana `2010–2024`), lo que hace que las series deflactadas superen a las nominales y exige documentar explícitamente la unidad en dólares constantes.
3.  **Quiebre administrativo del Seguro Social Campesino (SSC) en 2010 y su contaminación sobre el empleo juvenil**: la nota `(2)` del REESS advierte un cambio de sistema de registro anterior a `2011`. En `1_1_5`, `4_Seguro Social Campesino` salta de `75.004` (`2010-01`) y `75.511` (`2010-03`) a `200.666` (`2010-06`) y `223.010` (`2010-12`), distorsionando `Total Empleo registrado` ese año. El mismo salto contamina la hoja `2_0_3` (`18–29 años` total incluye SSC: `2_0_3 == 2_1_3 + 2_2_3 + 2_3_3 + 2_4_3`), provocando una caída artificial de `-1,31` puntos porcentuales (`30,70%` a `29,39%`) entre marzo y junio de `2010` en la participación juvenil si no se descuenta el SSC (`2_4_3`). Adicionalmente, `5_Semi contribuyente` está vacío en `69/180` meses (`2010-01` a `2015-09`) y solo forma parte de `Total afiliados IESS`, no de `Total Empleo registrado`.
4.  **Denominadores ocultos en salarios y cobertura restringida del REESS provincial**: en `4_2_3` y `5_1_3`, el SSC no registra salarios ni masa salarial; el denominador exacto de `Total sueldo corriente medio` es `Privado + Público + Doméstico` (`empleo_formal_sin_ssc`, error máximo `2,73e-12` USD), no `Total Empleo registrado` (que sesga hasta `$95,41/mes`). A escala provincial, las filas `01` a `24` de `1_1_8` equivalen exactamente a `2_1_4 (Privado) + 2_2_4 (Público)` (`diff = 0`), pues el empleo doméstico (`Z1_Doméstico`) y el SSC (`Z2_Campesino`) carecen de desagregación provincial, además de existir filas de Galápagos (`20`), Zonas No Delimitadas (`90`, vacío desde `2023-01`) y `Z0_Nocla_ubicacion`. Sumado al sesgo de domicilio fiscal matriz del SRI y a la exclusión de ISSFA, ISSPOL y empleo informal, un consumidor posterior podría malinterpretar la suma provincial como cobertura nacional completa.
5.  **Costo de lectura y fragilidad de layout del libro REESS**: `Indicadores Laborales_Empleo_05_2026.xlsx` contiene `70` hojas y `66,19 MB` de XML descomprimido (`20,38 s` en lectura completa). Las hojas nacionales y provinciales difieren en columnas iniciales (`C` vs. `D`, con `B6:C6` combinada en provinciales), encabezados de fecha con año de 2 dígitos (`ene.-09`), número total de filas (`46` en `1_1_8` vs. `45` en `2_1_4`/`2_2_4`) y filas intermedias adicionales (`4_Subtotal_Privado(1+3)` en `4_2_3`).
6.  **Ausencia de orquestación reproducible y desacoples CLI en Fase 6A**: hoy los módulos de Fase 6A se ejecutan manualmente por separado. Además, `auditar_exogenas.py` (congelado) tarda `~21 s`, escribe marcas de tiempo UTC no deterministas, no acepta `--shp-path` por CLI y devuelve código `2` si cualquier archivo ajeno en `data/raw/variables_adicionales/` resulta degradado, por lo que encadenarlo ingenuamente rompería reproducibilidad o aislaría mal las pruebas en `tmp_path`.

La solución construye `series_exogenas.py` con parseo streaming, anclaje semántico, conciliaciones contables completas en memoria y esquemas alineados en escala y nomenclatura con `unidades_espaciales.py`, y cierra la fase con `ejecutar_fase6a.py` como orquestador CLI fail-fast que integra la auditoría opcional vía API pública sin modificar ningún módulo congelado.

## Goals

*   **Aislamiento y no regresión**: cerrar la Fase 6A sin modificar ningún archivo, constante, dato ni prueba de las Fases 1–5 (`124` pruebas), `auditar_exogenas.py` (`8` pruebas) ni `unidades_espaciales.py`, añadiendo pruebas dedicadas en `tests/test_series_exogenas.py` y `tests/test_ejecutar_fase6a.py`.
*   **Panel nacional mensual balanceado (`data/processed/fase6a/panel_nacional_mensual.parquet`)**: exactamente `180` filas (`2010-01` a `2024-12`), ordenado por `["anio", "mes"]`, con `0` nulos y `0` duplicados:
    *   Homicidios y población agregados sin pseudorreplicación (`homicidios_continental`, `poblacion_continental`, `tasa_mensual_no_anualizada_100k`, `poblacion_nacional_221`).
    *   Precios BCE en base oficial `julio 2025 - junio 2026 = 100` (`ipc_general`, `ipc_alimentos` y sus variaciones mensual e interanual `_pct` recalculadas desde índices con rezagos `2009` y validadas `<= 1e-6 pp` contra los bloques publicados del BCE).
    *   Empleo y salarios REESS (`1_1_5`, `2_0_3`, `2_4_3`, `4_2_3`, `5_1_3`, excluyendo `5_Semi contribuyente`, `6_Voluntarios` y sin leer `4_1_1`): `empleo_privado`, `empleo_publico`, `empleo_domestico`, `empleo_ssc`, `empleo_registrado_total`, `empleo_formal_sin_ssc`, `razon_empleo_formal_sin_ssc_poblacion_nac` (`[0, 1]`), `empleo_joven_18_29`, `empleo_joven_18_29_sin_ssc`, `participacion_empleo_joven_sin_ssc_pct` (`0–100`), `salario_promedio_nominal`, `salario_promedio_real`, `masa_salarial_nominal`, `masa_salarial_real`, y banderas `tipo_serie_poblacion`, `ventana_tesis` y `alerta_quiebre_ssc_2010`.
*   **Panel provincial mensual balanceado (`data/processed/fase6a/panel_provincial_mensual.parquet`)**: exactamente `23 × 180 = 4.140` filas continentales (excluyendo Galápagos `20`), ordenado por `["dpa_provin", "anio", "mes"]`, con llave única `(dpa_provin, periodo)`, `0` nulos y `0` duplicados: `dpa_provin`, `provincia`, `provincia_etiqueta`, `anio`, `mes`, `periodo`, `homicidios`, `poblacion`, `tasa_mensual_no_anualizada_100k`, `empleo_formal_privado_publico` (`1_1_8`, validado exactamente `== empleo_privado + empleo_publico`), `empleo_privado` (`2_1_4`), `empleo_publico` (`2_2_4`), `razon_empleo_formal_priv_pub_poblacion` (`[0, 1]`), `participacion_empleo_privado_pct` (`0–100`), `tipo_serie_poblacion` y `ventana_tesis`.
*   **Validación completa en memoria antes de escritura atómica**: verificar todas las identidades contables, conciliaciones de residuos provinciales (`20`, `90`, `Z0`, `Z1`, `Z2`), tolerancias numéricas y consistencia con los Parquet de `unidades_espaciales.py` en RAM antes de escribir archivos temporales `.tmp.<pid>` y promoverlos mediante `os.replace()`.
*   **Reporte de verificación determinista byte a byte (`reports/eda/verificacion_series_exogenas.md`)**: estructura simétrica a `verificacion_poblacion_tasas.md`, sin marcas de tiempo UTC ni rutas absolutas, documentando la matriz PASS/FAIL, conciliación de 3 universos, pesos `%` de residuos provinciales, salto empírico del SSC en `2010`, limitaciones del REESS (domicilio fiscal SRI, exclusión de ISSFA/ISSPOL, informalidad, revisiones retroactivas) y notas metodológicas sobre base futura del IPC y escalón de enero.
*   **Orquestador CLI de Fase 6A (`src/eda_espaciotemporal/ejecutar_fase6a.py`)**: encadenamiento en proceso `unidades_espaciales -> series_exogenas` por defecto y `auditar_exogenas -> unidades_espaciales -> series_exogenas` con `--incluir-auditoria` (vía API pública de `auditar_exogenas`, propagando `--shp-path` y aplicando fail-fast código `1` solo ante ausencia o estado degradado en los 3 Excel de Fase 6A, con advertencia ASCII en `stderr` para archivos ajenos degradados), resolución en cascada de rutas desde `--raw-exogenas-dir` y pre-validación de insumos antes de tocar disco.

## Non-Goals

*   Modificar cualquier archivo, dato, constante o prueba de Fases 1–5 (`src/ingesta/config.py`, `src/utils/texto.py`, `data/processed/homi_final.*`, `124` pruebas), `src/eda_espaciotemporal/auditar_exogenas.py` (`8` pruebas) o `src/eda_espaciotemporal/unidades_espaciales.py`.
*   Interpolar mensualmente la población anual, anualizar (`×12`) las tasas mensuales de homicidios, rebasar el IPC fuera de la base oficial BCE (`julio 2025 - junio 2026 = 100`) o precalcular rezagos temporales (`t-k`), diferencias estacionales o modelos de Fase 7.
*   Leer la hoja `4_1_1` del REESS (descartada por redundante frente a `4_2_3 == 5_1_3 / empleo_formal_sin_ssc`) o incluir `5_Semi contribuyente`, `6_Voluntarios`, `participacion_empleo_joven_pct` (contaminada por SSC), desagregaciones por sexo/CIIU o fuentes externas adicionales (MDG, SNAI, ENEMDU).
*   Usar emparejamiento difuso (*fuzzy matching*), números de fila fijos sin ancla semántica verificada o `subprocess.run` para encadenar los módulos dentro de `ejecutar_fase6a.py`.
*   Hacer determinista byte a byte `reports/eda/auditoria_exogenas_raw.md` (pertenece a un módulo congelado que registra fecha UTC y tiempos de ejecución).

## Open Questions

*   Ninguna. Todas las decisiones abiertas identificadas durante la ideación y revisión de los 7 Goldfishes quedaron cerradas: incorporación de `2_4_3` para la serie juvenil sin SSC, eliminación de `participacion_empleo_joven_pct` y de la lectura de `4_1_1`, unificación de `tasa_mensual_no_anualizada_100k` y sufijos `_pct` (`0–100`) frente a razones (`0–1`), invocación vía API pública de `auditar_exogenas` con fail-fast acotado a los 3 Excel de Fase 6A, y resolución en cascada de rutas desde `--raw-exogenas-dir`.

## Critical User Journeys (CUJs)

### CUJ 1: Generación independiente y reproducible de paneles exógenos (`series_exogenas.py`)

*   **Given**: Existen en disco los dos Excel congelados (`BCEData-4.2.1-202611302213.xlsx` e `Indicadores Laborales_Empleo_05_2026.xlsx`) y los dos Parquet ya verificados de `unidades_espaciales.py` (`poblacion_cantonal_2010_2035.parquet` y `tasas_homicidios_cantonal_mensual.parquet`) con el entorno `.venv` activo.
*   **When**: El investigador ejecuta `python -m src.eda_espaciotemporal.series_exogenas` dos veces consecutivas (con rutas por defecto o redirigidas mediante flags CLI).
*   **Then**: El script valida el 100% de las reglas contables, de precios y territoriales en memoria, escribe `panel_nacional_mensual.parquet` (`180` filas), `panel_provincial_mensual.parquet` (`4.140` filas) y `reports/eda/verificacion_series_exogenas.md`, emite resumen ASCII en `stdout`, devuelve código `0`, y produce contenido tabular idéntico y un hash SHA-256 idéntico en `verificacion_series_exogenas.md` entre corridas.

### CUJ 2: Reconstrucción completa de Fase 6A en un comando (`ejecutar_fase6a.py`)

*   **Given**: Los insumos crudos de Fase 6A (`Tabulado_cantonal_2010-2035_rev2024.xlsx`, `BCEData-4.2.1-202611302213.xlsx`, `Indicadores Laborales_Empleo_05_2026.xlsx`, `homi_final.parquet` y `nxcantones.shp`) están presentes en disco.
*   **When**: El investigador ejecuta `python -m src.eda_espaciotemporal.ejecutar_fase6a` (flujo por defecto en 2 etapas) o `python -m src.eda_espaciotemporal.ejecutar_fase6a --incluir-auditoria` (flujo en 3 etapas), ya sea sobre el repositorio o redirigido hacia un directorio temporal con `--raw-exogenas-dir`, `--output-dir` y `--reports-dir`.
*   **Then**: El orquestador verifica primero la existencia de todos los insumos obligatorios, ejecuta en orden las etapas activas inyectando automáticamente los Parquet de `--output-dir` hacia `series_exogenas`, genera los 6 artefactos de datos en `--output-dir` y los 2 reportes deterministas (más `auditoria_exogenas_raw.md` si se pidió auditoría) en `--reports-dir`, imprime trazabilidad ASCII por etapa y devuelve código `0`.

### CUJ 3: Consumo directo en EDA temporal (Fase 6B) y modelado con covariables rezagadas (Fase 7)

*   **Given**: `panel_nacional_mensual.parquet` y `panel_provincial_mensual.parquet` están publicados y verificados en `data/processed/fase6a/`.
*   **When**: Un módulo de Fase 6B grafica y correlaciona inflación (`ipc_general_var_anual_pct`, `ipc_alimentos_var_anual_pct`), salario real (`salario_promedio_real`), empleo formal sin SSC (`empleo_formal_sin_ssc`) y empleo juvenil limpio (`participacion_empleo_joven_sin_ssc_pct`) frente a `tasa_mensual_no_anualizada_100k`, filtrando sensibilidad por `ventana_tesis` y `alerta_quiebre_ssc_2010`; o un módulo de Fase 7 construye covariables rezagadas y las une a la tabla cantonal mensual por `periodo` (`many_to_one`) y `(dpa_provin, periodo)` (`many_to_one`).
*   **Then**: Los cruces son exactos sin `NaN` ni duplicados, todas las participaciones comparten escala `0–100` (`_pct`), las tasas mensuales comparten la convención no anualizada de `unidades_espaciales.py`, y el reporte de verificación documenta sin ambigüedad la base monetaria, el escalón de enero y los sesgos del REESS.

### CUJ 4: Detección temprana y fail-fast selectivo ante insumos dañados o ajenos

*   **Given**: En una prueba unitaria o futura actualización de insumos, ocurre una falla en los datos de Fase 6A (falta un archivo obligatorio, cambia la base del IPC, una variación BCE difiere `> 1e-6 pp`, descuadra `1_1_8 != 2_1_4 + 2_2_4`, o uno de los 3 Excel de Fase 6A resulta `READ_ERROR` durante `--incluir-auditoria`), o bien existe un cuarto archivo Excel ajeno a Fase 6A dañado dentro de `--raw-exogenas-dir`.
*   **When**: Se invoca `series_exogenas.py` o `ejecutar_fase6a.py`.
*   **Then**: Ante cualquier fallo en insumos de Fase 6A, el proceso acumula las infracciones de la etapa, emite un diagnóstico ASCII en `stderr` indicando etapa y causa, devuelve código de salida `1` y no sobrescribe las salidas de la etapa fallida (ni toca disco si falla la pre-validación o la auditoría). Si el único archivo degradado en `--raw-exogenas-dir` es ajeno a los 3 Excel de Fase 6A, `ejecutar_fase6a.py --incluir-auditoria` emite una advertencia ASCII en `stderr` y continúa normalmente con `unidades_espaciales` y `series_exogenas`.

## Technical Plan (Architecture)

### 1. Arquitectura global y flujo de datos de Fase 6A

El cierre de la Fase 6A se divide en un módulo analítico independiente (`src/eda_espaciotemporal/series_exogenas.py`) y un orquestador CLI delgado (`src/eda_espaciotemporal/ejecutar_fase6a.py`) que encadena en proceso los módulos de Fase 6A sin duplicar lógica de negocio ni modificar archivos congelados:

```text
  [CLI: python -m src.eda_espaciotemporal.ejecutar_fase6a]
    │
    ▼ (Pre-flight: resolución en cascada desde --raw-exogenas-dir y verificación de existencia)
    │
    ├─► [Etapa 1 - Opcional: --incluir-auditoria]
    │     API pública de auditar_exogenas.py (cargar_catalogo_territorial_inec(--shp-path) ->
    │     ejecutar_auditoria(--raw-exogenas-dir) -> escribir_reporte_markdown(--reports-dir/auditoria_exogenas_raw.md))
    │     └── Fail-fast (exit 1) si falta o degrada cualquiera de los 3 Excel de Fase 6A;
    │         advertencia ASCII en stderr si el degradado es un archivo ajeno.
    │
    ├─► [Etapa 2] unidades_espaciales.main(argv)   ──► --output-dir/{poblacion, tasas_anual, tasas_mensual, gpkg}
    │     (gc.collect())                               --reports-dir/verificacion_poblacion_tasas.md
    │
    └─► [Etapa 3] series_exogenas.main(argv)       (recibe --poblacion-path y --tasas-mensual-path desde --output-dir)
          │
          ├── (3.1) Carga y validación de insumos en solo lectura:
          │     ├── poblacion_cantonal_2010_2035.parquet (5.746 filas) + tasas_homicidios_cantonal_mensual.parquet (39.240 filas)
          │     ├── BCEData-4.2.1-202611302213.xlsx / Cuadro (streaming, 2 bloques con mapas de fechas independientes)
          │     └── Indicadores Laborales_Empleo_05_2026.xlsx (apertura única streaming, 8 hojas: 1_1_5, 2_0_3, 2_4_3, 4_2_3, 5_1_3, 1_1_8, 2_1_4, 2_2_4)
          ├── (3.2) Construcción pura en RAM:
          │     ├── panel_nacional_mensual (180 filas, 30 cols)
          │     └── panel_provincial_mensual (4.140 filas, 16 cols; tras conciliación completa 24 prov + residuos)
          ├── (3.3) Compuerta cruzada de invariantes en RAM (acumula errores -> ValueError antes de escribir)
          └── (3.4) Render Markdown determinista + escritura temporal (.tmp.<pid>) y promoción os.replace():
                ├── --output-dir/panel_nacional_mensual.parquet
                ├── --output-dir/panel_provincial_mensual.parquet
                └── --reports-dir/verificacion_series_exogenas.md
```

### 2. Frontera de reutilización y congelamiento

*   **Importaciones permitidas (solo lectura sobre módulos congelados)**:
    *   Desde `src.ingesta.config`: `PROJECT_ROOT`, `RAW_DIR`, `PROCESSED_DIR`, `REPORTS_DIR`, `ANIO_MAXIMO`, `ARCHIVO_SHAPEFILE_CANTONES`, `SALIDA_PARQUET_FINAL`.
    *   Desde `src.utils.texto`: `normalizar_texto` (envuelta localmente con limpieza previa de `\xa0` y colapso de espacios múltiples `re.sub(r"\s+", " ", ...)`, ya que `texto.py` no colapsa espacios dobles internos).
    *   Desde `src.eda_espaciotemporal.unidades_espaciales` (solo símbolos públicos): `DEFAULT_EXCEL_PATH`, `DEFAULT_HOMI_PATH`, `DEFAULT_SHP_PATH`, `DEFAULT_OUTPUT_DIR`, `DEFAULT_REPORT_PATH`, `ARCHIVO_POBLACION`, `ARCHIVO_TASAS_MENSUAL`, `ANIO_INICIO_POBLACION`, `ANIO_FIN_POBLACION`, `ANIO_FIN_ESTIMACION`, `ANIO_FIN_VENTANA_PLAN`, `ANIO_FIN_TASAS`, `DPA_PROVIN_GALAPAGOS`, `DPA_PROVIN_ZND`, `NUM_PROVINCIAS_ESPERADAS`, `NUM_CANTONES_TOTALES`, `NUM_CANTONES_CONTINENTALES`, `NUM_CANTONES_GALAPAGOS`, `COLUMNAS_POBLACION`, `COLUMNAS_TASAS_MENSUAL`, `main`.
    *   Desde `src.eda_espaciotemporal.auditar_exogenas` (solo símbolos públicos, únicamente en `ejecutar_fase6a.py`): `DEFAULT_INPUT_DIR`, `DEFAULT_OUTPUT_MD`, `cargar_catalogo_territorial_inec`, `ejecutar_auditoria`, `escribir_reporte_markdown`, `renderizar_resumen_consola`.
*   **Dependencias excluidas**:
    *   No se modifica ningún archivo de Fases 1–5, `auditar_exogenas.py` ni `unidades_espaciales.py`.
    *   No se importan helpers privados (`_...`) de `auditar_exogenas.py` ni de `unidades_espaciales.py`; `series_exogenas.py` y `ejecutar_fase6a.py` mantienen sus propios helpers livianos de limpieza de texto, salida ASCII `cp1252`, formateo de rutas relativas POSIX (`<externo>/<nombre>`) y escritura atómica.
*   **Rutas por defecto locales de `series_exogenas.py`** (ancladas a `RAW_DIR`, `PROCESSED_DIR` y `REPORTS_DIR`, nunca relativas a `CWD`):
    *   `NOMBRE_EXCEL_IPC = "BCEData-4.2.1-202611302213.xlsx"` -> `DEFAULT_EXCEL_IPC_PATH = RAW_DIR / "variables_adicionales" / NOMBRE_EXCEL_IPC`
    *   `NOMBRE_EXCEL_REESS = "Indicadores Laborales_Empleo_05_2026.xlsx"` -> `DEFAULT_EXCEL_REESS_PATH = RAW_DIR / "variables_adicionales" / NOMBRE_EXCEL_REESS`
    *   `DEFAULT_POBLACION_PATH = DEFAULT_OUTPUT_DIR / ARCHIVO_POBLACION`
    *   `DEFAULT_TASAS_MENSUAL_PATH = DEFAULT_OUTPUT_DIR / ARCHIVO_TASAS_MENSUAL`
    *   `DEFAULT_OUTPUT_DIR` (reutilizado de `unidades_espaciales.py`: `PROCESSED_DIR / "fase6a"`)
    *   `ARCHIVO_PANEL_NACIONAL = "panel_nacional_mensual.parquet"`
    *   `ARCHIVO_PANEL_PROVINCIAL = "panel_provincial_mensual.parquet"`
    *   `DEFAULT_REPORT_PATH = REPORTS_DIR / "eda" / "verificacion_series_exogenas.md"`

### 3. Módulo 1 (`src/eda_espaciotemporal/series_exogenas.py`): reglas deterministas de ingesta, esquemas y validación

#### 3.1. Carga y agregación sin pseudorreplicación desde los Parquet de `unidades_espaciales.py`

1.  **Validación de insumos aguas arriba**: antes de agregar, comprobar existencia, esquema requerido, cardinalidades exactas (`5.746` filas en `poblacion_cantonal_2010_2035.parquet` y `39.240` en `tasas_homicidios_cantonal_mensual.parquet`), `0` nulos en llaves/métricas, `poblacion > 0`, `homicidios >= 0`, `221` cantones (`218` continentales + `3` Galápagos `es_galapagos == True`) y `180` periodos continuos `2010-01`..`2024-12`.
2.  **Consistencia cruzada entre Parquets**:
    *   Calcular `poblacion_nacional_221` agrupando los `221` cantones de `poblacion_cantonal_2010_2035.parquet` por `anio` en `2010..2024` (junto con `poblacion_galapagos` para el reporte de conciliación).
    *   Calcular `poblacion_continental` por `(dpa_provin, anio)` y por `anio` desde `poblacion_cantonal_2010_2035.parquet` (`~es_galapagos`) y verificar igualdad entera exacta (`diff == 0`) contra `tasas_homicidios_cantonal_mensual.parquet` en los `180` meses y `23 × 180 = 4.140` pares provincia-mes, así como unicidad de `tipo_serie_poblacion` por `anio` y de `ventana_tesis` por `anio`.
3.  **Agregaciones finales**:
    *   *Nacional (`180` filas)*: sumar `homicidios` -> `homicidios_continental` y `poblacion` -> `poblacion_continental` sobre los `218` cantones por `(anio, mes, periodo)`, unir `poblacion_nacional_221` por `anio`, y recalcular `tasa_mensual_no_anualizada_100k = (homicidios_continental / poblacion_continental) * 100_000.0` (nunca promediando tasas cantonales).
    *   *Provincial (`4.140` filas)*: sumar `homicidios` y `poblacion` por `(dpa_provin, provincia, provincia_etiqueta, anio, mes, periodo)` sobre las `23` provincias continentales y recalcular `tasa_mensual_no_anualizada_100k = (homicidios / poblacion) * 100_000.0`, extrayendo además el catálogo de `24` provincias (`dpa_provin -> provincia`) para validar las hojas provinciales del REESS.

#### 3.2. Parseo semántico de `BCEData-4.2.1-202611302213.xlsx` (hoja `Cuadro`)

1.  **Lectura streaming y validación de base**: abrir con `openpyxl.load_workbook(..., read_only=True, data_only=True)` en `try/finally: wb.close()`, exigir existencia de la pestaña `Cuadro` (`KeyError -> ValueError`) y verificar en las primeras `10` filas que la fila de unidad del cuadro (`Unidad del cuadro: ...`) contenga la cadena normalizada `JULIO 2025-JUNIO 2026=100`. Si el BCE cambia el año base en una entrega futura, el cargador aborta con `ValueError`.
2.  **Máquina de estados por bloque con mapas temporales independientes**: recorrer `Cuadro` secuencialmente detectando los bloques por sus encabezados textuales normalizados (sin acoplarse a números fijos de fila):
    *   *Bloque Índice*: encabezado `UNIDAD: INDICE`, seguido por su propia fila `SERIE` (en el archivo actual: fila `12`, `251` columnas `Ene 2006..Oct 2026`).
    *   *Bloque Porcentaje*: encabezado `UNIDAD: PORCENTAJE`, seguido por su propia fila `SERIE` (en el archivo actual: fila `29`, `262` columnas `Feb 2005..Oct 2026`), que gobierna los sub-bloques `VARIACION MENSUAL DEL INDICE DE PRECIOS AL CONSUMIDOR` y `VARIACION ANUAL DEL INDICE DE PRECIOS AL CONSUMIDOR` (ignorando `VARIACION ACUMULADA`).
    *   Cada fila `SERIE` construye su propio diccionario `{col_idx: "YYYY-MM"}` parseando estrictamente `<Mes_ES_3> <YYYY>` (sin duplicados de periodo); jamás se reutilizan índices de columna entre Bloque Índice y Bloque Porcentaje.
3.  **Extracción por etiqueta normalizada y parseo decimal estricto**: en cada uno de los 3 bloques (`INDICE`, `VAR_MENSUAL`, `VAR_ANUAL`), exigir exactamente `1` coincidencia para `INDICE GENERAL - IPC` y `1` coincidencia para `ALIMENTOS Y BEBIDAS NO ALCOHOLICAS`. Parsear cada celda mediante una función pura independiente de `locale` que acepte `int`/`float` finitos o `str` que cumpla `^[+-]?\d+(?:[.,]\d+)?$` (tras limpiar `\xa0` y espacios), convirtiendo `,` a `.` en `float64` y rechazando `bool`, `None`, `NaN`, `inf` o separadores de miles ambiguos.
4.  **Continuidad de rezagos `2009` y validación cruzada de variaciones**:
    *   Exigir los `192` meses continuos `2009-01`..`2024-12` presentes y estrictamente positivos (`> 0`) en el Bloque Índice para ambas series.
    *   Calcular para cada mes `t` en `2010-01`..`2024-12`:
        *   `var_mensual_pct(t) = (ipc(t) / ipc(t - 1 mes) - 1.0) * 100.0`
        *   `var_anual_pct(t) = (ipc(t) / ipc(t - 12 meses) - 1.0) * 100.0`
    *   Validar en memoria contra los bloques publicados `VAR_MENSUAL` y `VAR_ANUAL` del BCE exigiendo `abs(calculado - publicado) <= 1e-6` puntos porcentuales en los `180` meses de ambas series (error real verificado en disco: `<= 1,26e-12 pp`).

#### 3.3. Parseo streaming de `Indicadores Laborales_Empleo_05_2026.xlsx` (8 hojas REESS)

1.  **Presupuesto de memoria y apertura única**: abrir el libro de `11,74 MB` (`66,19 MB` XML, `70` pestañas) **una sola vez** con `openpyxl.load_workbook(..., read_only=True, data_only=True)` en `try/finally: wb.close()`. Validar que las `8` hojas requeridas (`1_1_5`, `2_0_3`, `2_4_3`, `4_2_3`, `5_1_3`, `1_1_8`, `2_1_4`, `2_2_4`) existan en `wb.sheetnames` y no iterar ninguna de las otras `62` pestañas.
2.  **Parser temporal REESS**: en cada hoja, localizar la fila de encabezados buscando la fila donde aparezcan fechas mensuales en columnas `C+` (nacionales) o `D+` (provinciales). Aceptar cadenas en español con año de 2 o 4 dígitos (`^(ene|feb|mar|abr|may|jun|jul|ago|sep|set|sept|oct|nov|dic)\.?-(\d{2}|\d{4})$`, mapeando `yy -> 2000 + yy`), así como `datetime`/`date` nativos para resiliencia en fixtures; rechazar encabezados no vacíos no reconocibles o duplicados y exigir cobertura completa de los `180` meses `2010-01`..`2024-12`. Detener la lectura de filas al encontrar `FUENTE:` o `NOTAS:` en columna `B`.
3.  **Hojas nacionales (`1_1_5`, `2_0_3`, `2_4_3`, `4_2_3`, `5_1_3`; etiquetas en col `B`, datos en col `C+`)**:
    *   `1_1_5` (*vocabulario cerrado*): exigir que las filas de datos observadas pertenezcan exactamente al conjunto cerrado `{"1_PRIVADO", "2_PUBLICO", "3_EMPLEO DOMESTICO", "4_SEGURO SOCIAL CAMPESINO", "TOTAL EMPLEO REGISTRADO", "5_SEMI CONTRIBUYENTE", "6_VOLUNTARIOS", "TOTAL AFILIADOS IESS"}`. Extraer los 4 sectores (`empleo_privado`, `empleo_publico`, `empleo_domestico`, `empleo_ssc`) y `empleo_registrado_total` como enteros finitos `> 0`, excluyendo `5_Semi contribuyente`, `6_Voluntarios` y `Total afiliados IESS`. Validar mes a mes igualdad entera exacta `empleo_privado + empleo_publico + empleo_domestico + empleo_ssc == empleo_registrado_total` y calcular `empleo_formal_sin_ssc = empleo_privado + empleo_publico + empleo_domestico`.
    *   `2_0_3` y `2_4_3` (*empleo juvenil con y sin SSC*): extraer en ambas hojas `2_ENTRE 18 Y 29 ANOS` y `TOTAL EMPLEO REGISTRADO` (tolerando `0_Menor a 15 años` vacía). Validar mes a mes igualdad entera exacta `2_0_3[Total] == 1_1_5[Total]`, `2_4_3[Total] == 1_1_5[4_Seguro Social Campesino]`, y `empleo_joven_18_29_sin_ssc = empleo_joven_18_29 - empleo_joven_18_29_ssc > 0` con `empleo_joven_18_29_sin_ssc <= empleo_formal_sin_ssc`.
    *   `4_2_3` y `5_1_3` (*salario y masa salarial*): extraer `TOTAL SUELDO CORRIENTE MEDIO` desde `4_2_3` (`salario_promedio_nominal`) y los 3 sectores más `TOTAL MASA SALARIAL` desde `5_1_3` (`masa_salarial_nominal`), tolerando filas vacías de `4_Seguro Social Campesino`, `5_Semi contribuyente` y `6_Voluntarios`. Validar mes a mes: (a) suma sectorial de masa salarial `math.isclose(priv + pub + dom, total, rel_tol=1e-9, abs_tol=0.0)` (error real `max_rel = 5,28e-15`), y (b) identidad salarial `abs(masa_salarial_nominal / empleo_formal_sin_ssc - salario_promedio_nominal) <= 1e-6` USD (error real `2,73e-12` USD).
4.  **Hojas provinciales (`1_1_8`, `2_1_4`, `2_2_4`; merge `B6:C6`, col `B` código DPA, col `C` provincia, datos en col `D+`)**:
    *   Clasificar todas las filas de datos en vocabulario cerrado: `24` códigos provinciales `^\d{2}$` (`01`..`24`, verificando coincidencia `100%` del nombre normalizado en col `C` contra el catálogo de `poblacion_cantonal_2010_2035.parquet`), filas residuales explícitas (`90`, `Z0_NOCLA_UBICACION`, `Z1_DOMESTICO`, `Z2_CAMPESINO`, `Z3_SEMICONTRIBUYENTE`, `Z4_VOLUNTARIO`) y totales (`TOTAL EMPLEO REGISTRADO`, `TOTAL AFILIADOS IESS`). Fallar con `ValueError` si aparece cualquier fila desconocida o si falta cualquiera de las `24` provincias.
    *   *Conciliación contable completa antes de filtrar a `23` provincias continentales*:
        *   Por cada `(dpa_provin, periodo)` de las `24` provincias: `1_1_8 == 2_1_4 + 2_2_4` (`diff == 0`).
        *   Por cada `periodo`: `sum(24 provs + 90 + Z0)` en `2_1_4` `== 1_1_5[1_Privado]` (`diff == 0`); `sum(24 provs + 90 + Z0)` en `2_2_4` `== 1_1_5[2_Publico]` (`diff == 0`); y `sum(24 provs + 90 + Z0 + Z1 + Z2)` en `1_1_8` `== 1_1_5[Total Empleo registrado]` (`diff == 0`).
        *   Registrar en el resumen de validación las proporciones `%` mínimas, medianas y máximas de Galápagos (`20`), `90` (ZND, tratando celdas vacías en `2023-01..2024-12` como `0` en la conciliación contable y documentándolo), `Z0_Nocla_ubicacion`, `Z1_Doméstico` y `Z2_Campesino` para el reporte Markdown.
    *   *Proyección continental*: excluir `dpa_provin == "20"` (Galápagos) y las filas residuales para construir las `23 × 180 = 4.140` filas de `panel_provincial_mensual.parquet`.

#### 3.4. Esquemas cerrados de salida

**Artefacto 1: `data/processed/fase6a/panel_nacional_mensual.parquet`** (`180` filas, `30` columnas, orden `["anio", "mes"]`, PyArrow Snappy, `index=False`):

| # | Columna | Dtype | Unidad / Escala | Definición / Fuente |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `anio` | `int64` | Año (`2010..2024`) | Año calendario |
| 2 | `mes` | `int64` | Mes (`1..12`) | Mes calendario |
| 3 | `periodo` | `string` | `"YYYY-MM"` | Llave textual única (`2010-01`..`2024-12`) |
| 4 | `homicidios_continental` | `int64` | Eventos (`>= 0`) | Suma continental (`218` cantones) desde `tasas_homicidios_cantonal_mensual.parquet` |
| 5 | `poblacion_continental` | `int64` | Habitantes (`> 0`) | Población anual al 30 de junio (`218` cantones continentales) |
| 6 | `tasa_mensual_no_anualizada_100k` | `float64` | Por `100.000` hab. | `(homicidios_continental / poblacion_continental) * 100_000.0` (sin factor `×12`) |
| 7 | `poblacion_nacional_221` | `int64` | Habitantes (`> 0`) | Población nacional (`221` cantones, incl. Galápagos) desde `poblacion_cantonal_2010_2035.parquet` |
| 8 | `ipc_general` | `float64` | Índice (`jul 25–jun 26 = 100`) | BCE `Cuadro` (`Índice General - IPC`) |
| 9 | `ipc_general_var_mensual_pct` | `float64` | `%` (`pp`) | `(ipc_general[t] / ipc_general[t-1] - 1) * 100` (validado `<= 1e-6 pp` vs. BCE) |
| 10 | `ipc_general_var_anual_pct` | `float64` | `%` (`pp`) | `(ipc_general[t] / ipc_general[t-12] - 1) * 100` (validado `<= 1e-6 pp` vs. BCE) |
| 11 | `ipc_alimentos` | `float64` | Índice (`jul 25–jun 26 = 100`) | BCE `Cuadro` (`Alimentos y bebidas no alcohólicas`) |
| 12 | `ipc_alimentos_var_mensual_pct` | `float64` | `%` (`pp`) | `(ipc_alimentos[t] / ipc_alimentos[t-1] - 1) * 100` (validado `<= 1e-6 pp` vs. BCE) |
| 13 | `ipc_alimentos_var_anual_pct` | `float64` | `%` (`pp`) | `(ipc_alimentos[t] / ipc_alimentos[t-12] - 1) * 100` (validado `<= 1e-6 pp` vs. BCE) |
| 14 | `empleo_privado` | `int64` | Trabajadores (`> 0`) | REESS `1_1_5` (`1_Privado`, nacional) |
| 15 | `empleo_publico` | `int64` | Trabajadores (`> 0`) | REESS `1_1_5` (`2_Público`, nacional) |
| 16 | `empleo_domestico` | `int64` | Trabajadores (`> 0`) | REESS `1_1_5` (`3_Empleo doméstico`, nacional) |
| 17 | `empleo_ssc` | `int64` | Jefes hogar (`> 0`) | REESS `1_1_5` (`4_Seguro Social Campesino`, sujeto a quiebre `2010`) |
| 18 | `empleo_registrado_total` | `int64` | Trabajadores (`> 0`) | REESS `1_1_5` (`Total Empleo registrado = sum(14..17)`) |
| 19 | `empleo_formal_sin_ssc` | `int64` | Trabajadores (`> 0`) | `empleo_privado + empleo_publico + empleo_domestico` (libre de quiebre `2010`) |
| 20 | `razon_empleo_formal_sin_ssc_poblacion_nac` | `float64` | Proporción `[0, 1]` | `empleo_formal_sin_ssc / poblacion_nacional_221` (proxy sobre población total) |
| 21 | `empleo_joven_18_29` | `int64` | Trabajadores (`> 0`) | REESS `2_0_3` (`2_Entre 18 y 29 años`, incluye SSC; base auditable) |
| 22 | `empleo_joven_18_29_sin_ssc` | `int64` | Trabajadores (`> 0`) | `2_0_3[18–29] - 2_4_3[18–29]` (libre de quiebre SSC `2010`) |
| 23 | `participacion_empleo_joven_sin_ssc_pct` | `float64` | `%` (`0–100`) | `(empleo_joven_18_29_sin_ssc / empleo_formal_sin_ssc) * 100.0` |
| 24 | `salario_promedio_nominal` | `float64` | USD corrientes / mes | REESS `4_2_3` (`Total sueldo corriente medio`, validado vs. `5_1_3 / empleo_formal_sin_ssc`) |
| 25 | `salario_promedio_real` | `float64` | USD constantes (`jul 25–jun 26`) | `salario_promedio_nominal / (ipc_general / 100.0)` |
| 26 | `masa_salarial_nominal` | `float64` | USD corrientes / mes | REESS `5_1_3` (`Total masa salarial`) |
| 27 | `masa_salarial_real` | `float64` | USD constantes (`jul 25–jun 26`) | `masa_salarial_nominal / (ipc_general / 100.0)` |
| 28 | `tipo_serie_poblacion` | `string` | `"estimacion"` / `"proyeccion"` | `"estimacion"` (`2010..2022`) / `"proyeccion"` (`2023..2024`) |
| 29 | `ventana_tesis` | `string` | `"plan_2010_2023"` / `"extension_2024"` | Ventana original vs. extensión `2024` |
| 30 | `alerta_quiebre_ssc_2010` | `bool` | `True` / `False` | `anio == 2010` (señaliza cambio de sistema de registro SSC) |

**Artefacto 2: `data/processed/fase6a/panel_provincial_mensual.parquet`** (`4.140` filas = `23 × 180`, `16` columnas, orden `["dpa_provin", "anio", "mes"]`, llave única `(dpa_provin, periodo)`, PyArrow Snappy, `index=False`):

| # | Columna | Dtype | Unidad / Escala | Definición / Fuente |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `dpa_provin` | `string` | Código INEC (`^\d{2}$`, excl. `"20"`) | `23` provincias continentales (`01`..`19`, `21`..`24`) |
| 2 | `provincia` | `string` | MAYÚSCULAS ASCII | Clave normalizada desde `tasas_homicidios_cantonal_mensual.parquet` |
| 3 | `provincia_etiqueta` | `string` | Etiqueta con tildes | Etiqueta de presentación desde `tasas_homicidios_cantonal_mensual.parquet` |
| 4 | `anio` | `int64` | Año (`2010..2024`) | Año calendario |
| 5 | `mes` | `int64` | Mes (`1..12`) | Mes calendario |
| 6 | `periodo` | `string` | `"YYYY-MM"` | Periodo mensual (`2010-01`..`2024-12`) |
| 7 | `homicidios` | `int64` | Eventos (`>= 0`) | Suma provincial de cantones continentales |
| 8 | `poblacion` | `int64` | Habitantes (`> 0`) | Suma provincial de población anual al 30 de junio |
| 9 | `tasa_mensual_no_anualizada_100k` | `float64` | Por `100.000` hab. | `(homicidios / poblacion) * 100_000.0` (sin factor `×12`) |
| 10 | `empleo_formal_privado_publico` | `int64` | Trabajadores (`> 0`) | REESS `1_1_8` por provincia (validado `== empleo_privado + empleo_publico`) |
| 11 | `empleo_privado` | `int64` | Trabajadores (`> 0`) | REESS `2_1_4` por provincia |
| 12 | `empleo_publico` | `int64` | Trabajadores (`> 0`) | REESS `2_2_4` por provincia |
| 13 | `razon_empleo_formal_priv_pub_poblacion` | `float64` | Proporción `[0, 1]` | `empleo_formal_privado_publico / poblacion` (domicilio fiscal SRI sobre población total) |
| 14 | `participacion_empleo_privado_pct` | `float64` | `%` (`0–100`) | `(empleo_privado / empleo_formal_privado_publico) * 100.0` |
| 15 | `tipo_serie_poblacion` | `string` | `"estimacion"` / `"proyeccion"` | Serie demográfica INEC |
| 16 | `ventana_tesis` | `string` | `"plan_2010_2023"` / `"extension_2024"` | Ventana original vs. extensión `2024` |

**Artefacto 3: `reports/eda/verificacion_series_exogenas.md`** (determinista byte a byte, `UTF-8`, `newline="\n"`, sin marcas de tiempo UTC ni rutas locales absolutas, simétrico a `verificacion_poblacion_tasas.md`):
1.  `1. Fuentes y artefactos` (rutas relativas POSIX o `<externo>/<nombre>`).
2.  `2. Matriz de invariantes (PASS/FAIL)` (cardinalidades, `0` nulos/duplicados, conservación de `38.565` homicidios, error máx. IPC `<= 1e-6 pp`, cierre `1_1_5`, `2_0_3`, `2_4_3`, `5_1_3` `rel_tol=1e-9`, identidad salarial `<= 1e-6` USD, cierre `1_1_8 == 2_1_4 + 2_2_4` y conciliación provincial vs. nacional).
3.  `3. Resumen de esquemas publicados` (filas, columnas, llaves y escalas).
4.  `4. Conciliacion de universos territoriales y cobertura provincial REESS` (tabla de 3 capas: homicidios 218 continentales vs. población/REESS nacional 221 vs. REESS provincial `Privado + Público`, más tabla mín/mediana/máx en `%` de Galápagos `20`, ZND `90`, `Z0_Nocla_ubicacion`, `Z1_Doméstico` y `Z2_Campesino`).
5.  `5. Verificacion del IPC BCE y deflactor salarial` (base `julio 2025 - junio 2026 = 100`, valores de referencia `2010-01` y `2024-12`, error máximo de variaciones mensual y anual frente a los bloques publicados).
6.  `6. Evidencia del quiebre administrativo del SSC en 2010 y serie juvenil` (tabla comparativa `2010-01`, `2010-03`, `2010-06`, `2010-12`, `2011-01`, `2024-12` de `empleo_ssc`, `empleo_formal_sin_ssc`, `empleo_joven_18_29_sin_ssc` y `participacion_empleo_joven_sin_ssc_pct`).
7.  `7. Resumen anual de series nacionales (2010-2024)` (homicidios continentales, tasa anual agregada, inflación dic-dic, empleo formal sin SSC promedio y salario real promedio).
8.  `8. Limitaciones del REESS y notas metodologicas para Fases 6B y 7` (domicilio fiscal matriz SRI en Pichincha/Guayas, exclusión de ISSFA/ISSPOL e informalidad, revisiones retroactivas de planillas y riesgo de *look-ahead bias* en rezagos cortos, base futura del IPC y valores reales `> nominales`, escalón de enero en razones sobre población anual y uso de `alerta_quiebre_ssc_2010`).

#### 3.5. Validación, escritura segura e interfaz de `series_exogenas.py`

*   **Validación sin `assert`**: cada cargador y la compuerta cruzada acumulan todas las infracciones en `errores: list[str]` (incluyendo `periodo`, hoja/serie, valor calculado, valor de referencia y `abs_diff`) y lanzan un único `ValueError` antes de tocar disco.
*   **Escritura atómica por archivo**: crear directorios padre, escribir los 3 temporales hermanos `f".{dest.stem}.tmp.{os.getpid()}{dest.suffix}"`, y solo tras terminar los 3 promoverlos con `os.replace()`. Limpiar temporales remanentes en `finally` e informar la ruta exacta ante `PermissionError`.
*   **CLI y API Python**:
    *   CLI: `python -m src.eda_espaciotemporal.series_exogenas [--excel-ipc-path PATH] [--excel-reess-path PATH] [--poblacion-path PATH] [--tasas-mensual-path PATH] [--output-dir DIR] [--report-path PATH]`. Captura `FileNotFoundError`, `ValueError`, `PermissionError`, `OSError`, `BadZipFile`, `InvalidFileException`, `KeyError`, `ET.ParseError` y `pa.ArrowInvalid`, imprimiendo diagnóstico ASCII en `stderr` (`return 1`) o resumen ASCII en `stdout` (`return 0`).
    *   API Python: `ejecutar_pipeline(*, excel_ipc_path=..., excel_reess_path=..., poblacion_path=..., tasas_mensual_path=..., output_dir=..., report_path=..., escribir: bool = True) -> ResultadoSeriesExogenas` (sin imprimir a `stdout`) y `main(argv: list[str] | None = None) -> int`.

### 4. Módulo 2 (`src/eda_espaciotemporal/ejecutar_fase6a.py`): orquestador CLI de Fase 6A

#### 4.1. Flags CLI, resolución en cascada y propagación exacta

| Flag CLI | Defecto | Regla de resolución y destino |
| :--- | :--- | :--- |
| `--incluir-auditoria` | `False` (`action="store_true"`) | Activa Etapa 1 (`auditar_exogenas` vía API pública). Omitida por defecto (`~21 s`, reporte con fecha UTC). |
| `--raw-exogenas-dir` | `RAW_DIR / "variables_adicionales"` | Directorio base de los 3 Excel crudos y `--input-dir` de Etapa 1. |
| `--excel-poblacion-path` | `None` | Si es `None`, resuelve a `raw_exogenas_dir / "Tabulado_cantonal_2010-2035_rev2024.xlsx"`. Pasa como `--excel-path` a Etapa 2. |
| `--excel-ipc-path` | `None` | Si es `None`, resuelve a `raw_exogenas_dir / NOMBRE_EXCEL_IPC`. Pasa como `--excel-ipc-path` a Etapa 3. |
| `--excel-reess-path` | `None` | Si es `None`, resuelve a `raw_exogenas_dir / NOMBRE_EXCEL_REESS`. Pasa como `--excel-reess-path` a Etapa 3. |
| `--homi-path` | `SALIDA_PARQUET_FINAL` | Pasa como `--homi-path` a Etapa 2 (`unidades_espaciales`). |
| `--shp-path` | `ARCHIVO_SHAPEFILE_CANTONES` | Pasa a `cargar_catalogo_territorial_inec(ruta_shp=...)` en Etapa 1 (si activa) y como `--shp-path` a Etapa 2. |
| `--output-dir` | `PROCESSED_DIR / "fase6a"` | Pasa como `--output-dir` a Etapas 2 y 3; deriva obligatoriamente `--poblacion-path = output_dir / ARCHIVO_POBLACION` y `--tasas-mensual-path = output_dir / ARCHIVO_TASAS_MENSUAL` hacia Etapa 3. |
| `--reports-dir` | `REPORTS_DIR / "eda"` | Deriva `auditoria_exogenas_raw.md` (Etapa 1), `verificacion_poblacion_tasas.md` (Etapa 2) y `verificacion_series_exogenas.md` (Etapa 3). |

#### 4.2. Pre-validación (*pre-flight*) y aislamiento de Etapa 1 (`auditar_exogenas` vía API pública)

1.  **Verificación *pre-flight* (antes de ejecutar cualquier etapa)**: comprobar existencia de `raw_exogenas_dir` (como directorio si `--incluir-auditoria` está activo o si algún `--excel-*-path` depende de ella), los 3 libros Excel resueltos, `homi_path` y `shp_path`. Si `--incluir-auditoria` está activo y cualquiera de los 3 Excel resueltos se encuentra fuera de `raw_exogenas_dir.resolve()`, abortar inmediatamente con diagnóstico claro en `stderr` y `return 1` (evita auditar un directorio distinto a los libros que luego se ingestan).
2.  **Etapa 1 — Auditoría selectiva vía API pública (cuando `--incluir-auditoria` es `True`)**:
    *   Ejecutar en secuencia estricta bajo `try/except Exception`:
        1. `catalogo = cargar_catalogo_territorial_inec(ruta_shp=shp_path)`: si `not catalogo.disponible`, imprimir `[ERROR] Etapa auditar_exogenas: catalogo territorial no disponible (...)\n` en ASCII por `stderr` y abortar de inmediato con `return 1` sin invocar `ejecutar_auditoria` ni tocar disco.
        2. `reporte = ejecutar_auditoria(input_dir=raw_exogenas_dir, output_md=report_auditoria_path, catalogo=catalogo)` en memoria.
        3. *Emparejamiento y fail-fast selectivo antes de escribir a disco*: calcular la clave relativa POSIX de los 3 libros requeridos de Fase 6A usando la misma regla de `auditar_exogenas` (relativa a `PROJECT_ROOT.resolve()` si pertenece al repositorio; de lo contrario relativa a `raw_exogenas_dir.resolve()`) y verificar que los 3 aparezcan en `reporte.archivos` con `estado == "OK"`. Si falta alguno o tiene `estado != "OK"` (en particular `READ_ERROR`, `SKIPPED_TOO_LARGE`, `UNSUPPORTED_XLS` o `UNSUPPORTED_FORMAT`), imprimir `[ERROR] Etapa auditar_exogenas fallo sobre insumos de Fase 6A: ...` en `stderr` y abortar de inmediato con `return 1` sin escribir `report_auditoria_path` ni ejecutar Etapas 2 y 3.
        4. Solo tras pasar los 3 libros de Fase 6A, escribir el reporte con `escribir_reporte_markdown(reporte, report_auditoria_path)`, imprimir `print(_a_ascii_seguro(renderizar_resumen_consola(reporte)))`, emitir `[WARN] Archivos ajenos a Fase 6A degradados en auditoria (no bloqueantes): ...` en `stderr` si existen otros archivos con `estado in ("READ_ERROR", "SKIPPED_TOO_LARGE")`, y continuar hacia Etapa 2.
3.  **Etapas 2 y 3 — Encadenamiento en proceso y manejo de fallos**:
    *   Ejecutar `unidades_espaciales.main(argv_etapa2)` y luego `series_exogenas.main(argv_etapa3)` mediante un ejecutor interno inyectable (facilita pruebas unitarias con `monkeypatch`) que mide duración con `time.perf_counter()`, imprime encabezado/cierre ASCII `[i/N] <etapa> ...` en `stdout`, llama `gc.collect()` entre etapas, captura `SystemExit` (ya que `unidades_espaciales.main` no lo captura) y cualquier excepción inesperada, y aborta inmediatamente con `return 1` si cualquier etapa devuelve código `!= 0`.
    *   **Nota de atomicidad**: cada etapa es atómica sobre sus propios artefactos (`.tmp.<pid>` + `os.replace`); el orquestador no es transaccional entre Etapa 2 y Etapa 3. Si falla Etapa 3 tras completarse Etapa 2, los archivos de Etapa 2 quedan válidos y re-ejecutar el orquestador tras corregir la falla es idempotente.

## Alternatives Considered

### Alternative A: Conservar `participacion_empleo_joven_pct` desde `2_0_3 / empleo_registrado_total` sin descontar SSC (`2_4_3`)

*   **Pros**: Evita leer una pestaña adicional (`2_4_3`) del libro REESS y mantiene una sola columna de empleo juvenil.
*   **Cons**: Como `2_0_3` incluye al Seguro Social Campesino (`2_0_3 == 2_1_3 + 2_2_3 + 2_3_3 + 2_4_3`), el salto administrativo del SSC en `2010` (`75.511` a `200.666` entre marzo y junio) introduce una caída artificial de `-1,31 pp` (`30,70%` a `29,39%`) en la participación juvenil, contradiciendo el propósito de aislar el quiebre mediante `empleo_formal_sin_ssc`.
*   **Reason for Rejection**: Rechazada por el autor: leer `2_4_3` (`21` filas) permite construir `empleo_joven_18_29_sin_ssc` y `participacion_empleo_joven_sin_ssc_pct` (`31,67%` a `31,68%` en el mismo tramo, libre del quiebre), conservando `empleo_joven_18_29` (`2_0_3`) como columna base auditable y eliminando la participación contaminada.

### Alternative B: Leer la hoja `4_1_1` para un tercer cross-check de `salario_promedio_nominal`

*   **Pros**: Comprueba adicionalmente que el total salarial por sexo (`4_1_1`) coincide con el total por sector (`4_2_3`).
*   **Cons**: Añade superficie de parser y lectura extra sobre el libro de `66,19 MB` XML sin aportar columnas nuevas, cuando `4_2_3` ya queda verificada con exactitud contable contra `5_1_3 / empleo_formal_sin_ssc` (error real `2,73e-12` USD).
*   **Reason for Rejection**: Rechazada por el autor: la identidad económica directa entre `4_2_3` y `5_1_3 / empleo_formal_sin_ssc` es suficiente y evita código redundante.

### Alternative C: Podar `alerta_quiebre_ssc_2010` y columnas derivadas intra-fila de los archivos Parquet

*   **Pros**: Reduce el ancho de `panel_nacional_mensual.parquet` (de `30` columnas a solo series crudas y variaciones del IPC) y evita colinealidad exacta dentro del archivo de almacenamiento.
*   **Cons**: Obliga a cada notebook o script de Fase 6B y Fase 7 a recalcular `empleo_formal_sin_ssc`, salarios reales, masa salarial real, razones sobre población y participaciones `_pct`, abriendo margen a errores de fórmula, base o escala entre consumidores.
*   **Reason for Rejection**: Rechazada por el autor: los paneles son livianos (`180` y `4.140` filas, `< 0,5 MB` en Snappy) y mantener las derivadas analíticas y `alerta_quiebre_ssc_2010` verificadas en Fase 6A garantiza uniformidad en Fases 6B y 7.

### Alternative D: Invocar `auditar_exogenas.main(argv)` con fail-fast global en `ejecutar_fase6a.py`

*   **Pros**: Reduce unas decenas de líneas en `ejecutar_fase6a.py` al tratar los tres módulos de forma idéntica mediante su punto de entrada `main(argv)`.
*   **Cons**: `auditar_exogenas.py` (congelado) no expone `--shp-path` en su CLI (rompiendo el aislamiento en `tmp_path` si se pasa un shapefile sintético) y devuelve código `2` si cualquier archivo ajeno a Fase 6A guardado en `data/raw/variables_adicionales/` resulta degradado, bloqueando la ejecución de Fase 6A por insumos que no consume.
*   **Reason for Rejection**: Rechazada por el autor: invocar la API Python pública de `auditar_exogenas` (`cargar_catalogo_territorial_inec`, `ejecutar_auditoria`, `escribir_reporte_markdown`, `renderizar_resumen_consola`) respeta `--shp-path` sin tocar el módulo congelado y acota el fail-fast (código `1`) a los 3 Excel de Fase 6A, emitiendo advertencia en `stderr` para archivos ajenos degradados.

### Alternative E: Ejecutar `auditar_exogenas` por defecto en cada corrida de `ejecutar_fase6a.py`

*   **Pros**: Garantiza una inspección completa del directorio crudo en toda ejecución del orquestador sin pasar flags adicionales.
*   **Cons**: Añade `~21 s` por corrida (escaneo de `70` hojas REESS) y sobrescribe `reports/eda/auditoria_exogenas_raw.md` con una nueva `Fecha UTC` y tiempos de ejecución, generando cambios espurios en `git diff`.
*   **Reason for Rejection**: Rechazada por el autor: la auditoría es una etapa de diagnóstico que se activa explícitamente bajo `--incluir-auditoria` (defecto `False`), manteniendo el flujo por defecto (`unidades_espaciales -> series_exogenas`) rápido y determinista byte a byte en sus reportes.

### Alternative F: Encadenar las etapas de `ejecutar_fase6a.py` con `subprocess.run`

*   **Pros**: Aísla completamente memoria, estado de módulos y `sys.exit()` entre las etapas en procesos del sistema operativo separados.
*   **Cons**: Paga 3 arranques fríos de Python, `pandas`, `pyarrow`, `openpyxl` y `geopandas` en Windows en cada corrida y en cada test de orquestación, dificulta inyectar dobles unitarios y oculta diagnósticos estructurados detrás de códigos enteros.
*   **Reason for Rejection**: Rechazada por el autor: la invocación en proceso mediante ejecutores inyectables, captura explícita de `SystemExit` y `gc.collect()` entre etapas preserva el mismo comportamiento CLI con menor latencia y pruebas unitarias rápidas en Windows.

### Alternative G: Rebasar el IPC BCE o leer las variaciones publicadas sin recalcular

*   **Pros**: Rebasar a `2010-01 = 100` o `2024 = 100` evitaría que los salarios reales superen a los nominales; leer solo los bloques publicados evitaría exigir los `12` meses de `2009`.
*   **Cons**: Rebasar introduce una escala no publicada por el BCE que rompe la comparación directa con el cuadro fuente; leer variaciones sin recalcular deja sin detectar posibles desalineaciones horizontales entre el bloque de índices y el bloque de porcentajes en `Cuadro`.
*   **Reason for Rejection**: Rechazada por el autor: conservar la base oficial `julio 2025 - junio 2026 = 100` y recalcular las variaciones desde el índice validándolas contra los bloques publicados (`<= 1e-6 pp`) asegura trazabilidad exacta y detección temprana de corrupción.

### Alternative H: Incluir `5_Semi contribuyente`/`6_Voluntarios` en el panel nacional o replicar exógenas a nivel cantonal (`218` cantones)

*   **Pros**: Incluir todas las filas de `1_1_5` cubriría `Total afiliados IESS`; unir exógenas a la tabla cantonal produciría una sola tabla plana para todos los análisis.
*   **Cons**: `5_Semi contribuyente` está vacío en `69/180` meses (`2010-01` a `2015-09`) y ambos grupos no son empleo registrado; repetir valores nacionales o provinciales sobre `218` cantones introduce pseudorreplicación en el EDA correlacional de Fase 6B.
*   **Reason for Rejection**: Rechazada por el autor: las exógenas se publican estrictamente a su grano real (nacional y provincial), y los modelos de Fase 7 las unirán de forma explícita con rezagos por `periodo` y `(dpa_provin, periodo)`.

--------------------------------------------------------------------------------

## Risks & Mitigations

*   **Pico de memoria o bloqueos en Windows al leer el Excel REESS (`66,19 MB` XML, `70` hojas)**: abrir el libro sin `read_only=True`, abrirlo varias veces o no cerrar el manejador dispara la RAM y retiene locks de archivo en Windows. *Mitigación*: abrir `Indicadores Laborales_Empleo_05_2026.xlsx` una sola vez con `openpyxl.load_workbook(..., read_only=True, data_only=True)` en `try/finally: wb.close()`, leyendo únicamente las `8` hojas requeridas (`21–46` filas no vacías; `24–49` filas totales) y ejecutando `gc.collect()` entre etapas en `ejecutar_fase6a.py`.
*   **Desalineación de columnas entre bloques de BCE `Cuadro` o cambio futuro de año base**: `Cuadro` desplaza `11` columnas entre el Bloque Índice (`Ene 2006`) y el Bloque Porcentaje (`Feb 2005`), y futuras descargas del BCE pueden cambiar el año base o añadir filas de notas. *Mitigación*: máquina de estados que construye un mapa `{col_idx: "YYYY-MM"}` independiente por cada fila `SERIE`, anclaje por etiqueta normalizada con unicidad `== 1`, verificación literal de `JULIO 2025-JUNIO 2026=100` en cabecera y cruce de variaciones `<= 1e-6 pp`.
*   **Estado mixto en `data/processed/fase6a/` si falla Etapa 3 tras completarse Etapa 2**: el orquestador encadena módulos con atomicidad intra-etapa (no transaccional global). *Mitigación*: ejecutar pre-validación (*pre-flight*) de existencia de todos los insumos (y contención bajo `--raw-exogenas-dir` cuando `--incluir-auditoria` está activo) antes de tocar disco; si falla validación de contenido en Etapa 3, los artefactos de Etapa 2 quedan consistentes y re-ejecutar el orquestador es idempotente.
*   **Desacople silencioso de rutas (*split-brain*) en `ejecutar_fase6a.py`**: defaults fijos en `--excel-*-path` o rutas de entrada fijas en `series_exogenas.py` provocarían que corridas en `tmp_path` lean archivos reales del repositorio. *Mitigación*: `default=None` para `--excel-poblacion-path`, `--excel-ipc-path` y `--excel-reess-path` resueltos desde `--raw-exogenas-dir`; inyección obligatoria de `output_dir / ARCHIVO_POBLACION` y `output_dir / ARCHIVO_TASAS_MENSUAL` hacia `series_exogenas.py`.
*   **Mala interpretación metodológica en Fases 6B y 7 (base futura IPC, escalón de enero, domicilio fiscal SRI, revisiones REESS)**: valores reales mayores a los nominales, saltos de enero en `razon_empleo_*`, concentración de casas matrices en Pichincha/Guayas y revisiones retroactivas de planillas pueden sesgar regresiones o rezagos cortos (`t-1`). *Mitigación*: documentar explícitamente todas estas limitaciones en la sección 8 de `reports/eda/verificacion_series_exogenas.md`, conservar numeradores y denominadores crudos junto a los derivados y mantener `alerta_quiebre_ssc_2010` en el panel nacional.
*   **Errores de codificación en consola Windows (`cp1252`) o fuga de rutas absolutas en reportes**: caracteres Unicode en `stdout`/`stderr` fallan en consolas Windows heredadas y `Path.resolve()` expone directorios locales en `tmp_path`. *Mitigación*: sanitizar toda salida de consola a ASCII seguro y formatear toda ruta del reporte Markdown como POSIX relativa a `PROJECT_ROOT` o `<externo>/<nombre>`.

--------------------------------------------------------------------------------

## Non-Functional Requirements

*   **Rendimiento y memoria (equipos de 8 GB RAM)**: la lectura streaming de `Cuadro` (`0,90 MB`) y de solo `8` hojas de REESS (`21–46` filas no vacías; `24–49` filas totales), más dos Parquet ya agregados (`44.986` filas combinadas), apunta a `< 5 s` en ejecución tibia y `< 300 MB` de RAM pico para `series_exogenas.py`; el flujo por defecto de `ejecutar_fase6a.py` (`unidades_espaciales -> series_exogenas`) apunta a `< 10 s`, mientras `--incluir-auditoria` suma los `~21 s` propios del escaneo completo de `70` hojas en `auditar_exogenas.py`. Los dos Parquet nuevos ocupan `< 0,5 MB` en Snappy.
*   **Determinismo y portabilidad**: `reports/eda/verificacion_series_exogenas.md` se escribe en `UTF-8` con `newline="\n"`, sin marcas de tiempo UTC ni rutas absolutas, garantizando igualdad SHA-256 byte a byte entre corridas consecutivas. `reports/eda/auditoria_exogenas_raw.md` (solo con `--incluir-auditoria`) conserva su comportamiento congelado con `Fecha UTC` y tiempos.
*   **Reversión (Rollback)**: la reversión completa consiste en eliminar `src/eda_espaciotemporal/series_exogenas.py`, `src/eda_espaciotemporal/ejecutar_fase6a.py`, `tests/test_series_exogenas.py`, `tests/test_ejecutar_fase6a.py`, `data/processed/fase6a/panel_nacional_mensual.parquet`, `data/processed/fase6a/panel_provincial_mensual.parquet` y `reports/eda/verificacion_series_exogenas.md`, dejando intactos Fases 1–5, `auditar_exogenas.py` y `unidades_espaciales.py`.

--------------------------------------------------------------------------------

## Additional Resources

*   Auditoría de fuentes exógenas: [`reports/eda/auditoria_exogenas_raw.md`](../../reports/eda/auditoria_exogenas_raw.md) (secciones `[F01] BCEData-4.2.1-202611302213.xlsx` y `[F02] Indicadores Laborales_Empleo_05_2026.xlsx`)
*   Diseño hermano de unidades espaciales: [`docs/designs/unidades_espaciales.md`](./unidades_espaciales.md)
*   Diseño hermano de auditoría de exógenas: [`docs/designs/auditar_exogenas.md`](./auditar_exogenas.md)
*   Reporte hermano de verificación de población y tasas: [`reports/eda/verificacion_poblacion_tasas.md`](../../reports/eda/verificacion_poblacion_tasas.md)

## Future Improvements

*   **Pre-ventana `2009` para rezagos sin recorte en Fase 7**: tanto BCE `Cuadro` (`Ene 2006..`) como REESS (`ene.-09..`) contienen los `12` meses de `2009`; si Fase 7 requiere rezagos de hasta `12` meses sobre `2010` sin perder observaciones iniciales, un módulo auxiliar de Fase 7 puede extraer `2009` directamente desde las fuentes congeladas reutilizando los cargadores de `series_exogenas.py`.
*   **Integración de fuentes institucionales adicionales (MDG, SNAI, ENEMDU)**: cuando se incorporen indicadores penitenciarios, policiales o de mercado laboral informal, crear un módulo independiente en `src/eda_espaciotemporal/` respetando el mismo patrón de paneles por grano territorial sin pseudorreplicación.
*   **Centralización de configuración de Fase 6**: al iniciar la Fase 6B, evaluar un módulo `src/eda_espaciotemporal/config_fase6.py` que centralice rutas y constantes compartidas de Fase 6 sin modificar `src/ingesta/config.py`.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

Todos los cambios se limitan a archivos nuevos del cierre de Fase 6A. No se modifica ni elimina ningún archivo de las Fases 1–5 (`src/ingesta/config.py`, `src/utils/texto.py`, `data/processed/homi_final.*`, `data/raw/cartografia/nxcantones.shp`, `124` pruebas existentes), ni `src/eda_espaciotemporal/auditar_exogenas.py` (`8` pruebas), ni `src/eda_espaciotemporal/unidades_espaciales.py` (`22` pruebas).

### Target Files to Create/Modify

#### 1. `src/eda_espaciotemporal/series_exogenas.py` (Create)

*   **Type / Scope**: Módulo Python ejecutable de Fase 6A (`python -m src.eda_espaciotemporal.series_exogenas`).
*   **Rationale**: Concentra en un módulo independiente la ingesta streaming de `BCEData-4.2.1-202611302213.xlsx` (`Cuadro`) y `Indicadores Laborales_Empleo_05_2026.xlsx` (`8` hojas REESS), la agregación sin pseudorreplicación desde los archivos Parquet de `unidades_espaciales.py`, la compuerta de validación contable en memoria, el renderizado determinista del reporte y el reemplazo atómico por archivo de los tres artefactos.
*   **Proposed Changes**:
    1.  **Constantes y contratos cerrados (importando en solo lectura desde Fases 1–5 y `unidades_espaciales.py`)**:
        *   Importaciones públicas permitidas: desde `src.ingesta.config` (`PROJECT_ROOT`, `RAW_DIR`, `REPORTS_DIR`), desde `src.utils.texto` (`normalizar_texto`) y desde `src.eda_espaciotemporal.unidades_espaciales` (`DEFAULT_OUTPUT_DIR`, `ARCHIVO_POBLACION`, `ARCHIVO_TASAS_MENSUAL`, `ANIO_INICIO_POBLACION`, `ANIO_FIN_POBLACION`, `ANIO_FIN_ESTIMACION`, `ANIO_FIN_VENTANA_PLAN`, `ANIO_FIN_TASAS`, `DPA_PROVIN_GALAPAGOS`, `DPA_PROVIN_ZND`, `NUM_PROVINCIAS_ESPERADAS`, `NUM_CANTONES_TOTALES`, `NUM_CANTONES_CONTINENTALES`, `NUM_CANTONES_GALAPAGOS`, `COLUMNAS_POBLACION`, `COLUMNAS_TASAS_MENSUAL`). Sin importar helpers privados `_...`.
        *   Rutas por defecto locales: `NOMBRE_EXCEL_IPC = "BCEData-4.2.1-202611302213.xlsx"`, `NOMBRE_EXCEL_REESS = "Indicadores Laborales_Empleo_05_2026.xlsx"`, `DEFAULT_EXCEL_IPC_PATH = RAW_DIR / "variables_adicionales" / NOMBRE_EXCEL_IPC`, `DEFAULT_EXCEL_REESS_PATH = RAW_DIR / "variables_adicionales" / NOMBRE_EXCEL_REESS`, `DEFAULT_POBLACION_PATH = DEFAULT_OUTPUT_DIR / ARCHIVO_POBLACION`, `DEFAULT_TASAS_MENSUAL_PATH = DEFAULT_OUTPUT_DIR / ARCHIVO_TASAS_MENSUAL`, `DEFAULT_REPORT_PATH = REPORTS_DIR / "eda" / "verificacion_series_exogenas.md"`, `ARCHIVO_PANEL_NACIONAL = "panel_nacional_mensual.parquet"`, `ARCHIVO_PANEL_PROVINCIAL = "panel_provincial_mensual.parquet"`.
        *   Constantes temporales y de cardinalidad: `ANIO_REZAGO_IPC = 2009`, `ANIO_INICIO = ANIO_INICIO_POBLACION` (`2010`), `ANIO_FIN = ANIO_FIN_TASAS` (`2024`), `NUM_MESES_PANEL = 180`, `NUM_PROVINCIAS_CONTINENTALES = NUM_PROVINCIAS_ESPERADAS - 1` (`23`), `NUM_FILAS_PROVINCIAL = 4_140`, `HOJAS_REESS_REQUERIDAS = ("1_1_5", "2_0_3", "2_4_3", "4_2_3", "5_1_3", "1_1_8", "2_1_4", "2_2_4")`.
        *   Tolerancias y anclas de BCE `Cuadro`: `BASE_IPC_ESPERADA = "JULIO 2025-JUNIO 2026=100"`, `TOLERANCIA_VAR_IPC_PP = 1e-6`, `TOLERANCIA_REL_MASA_SALARIAL = 1e-9`, `TOLERANCIA_ABS_SALARIO_USD = 1e-6`, encabezados normalizados de sub-bloques `UNIDAD: INDICE`, `UNIDAD: PORCENTAJE`, `VARIACION MENSUAL DEL INDICE DE PRECIOS AL CONSUMIDOR`, `VARIACION ANUAL DEL INDICE DE PRECIOS AL CONSUMIDOR`, `VARIACION ACUMULADA DEL INDICE DE PRECIOS AL CONSUMIDOR` (ignorado) y series `INDICE GENERAL - IPC`, `ALIMENTOS Y BEBIDAS NO ALCOHOLICAS`.
        *   Tuplas de esquema y vocabularios cerrados (`MappingProxyType` / `frozenset`): `COLUMNAS_PANEL_NACIONAL` (`30` columnas exactas de Technical Plan §3.4), `COLUMNAS_PANEL_PROVINCIAL` (`16` columnas exactas de Technical Plan §3.4), mapa inmutable de meses abreviados en español (`ene..dic`, incluyendo `sep`/`set`/`sept`), y vocabularios cerrados normalizados por hoja REESS:
            *   `1_1_5`: `{"1_PRIVADO", "2_PUBLICO", "3_EMPLEO DOMESTICO", "4_SEGURO SOCIAL CAMPESINO", "TOTAL EMPLEO REGISTRADO", "5_SEMI CONTRIBUYENTE", "6_VOLUNTARIOS", "TOTAL AFILIADOS IESS"}`.
            *   `2_0_3` y `2_4_3`: `{"0_MENOR A 15 ANOS", "1_ENTRE 15 Y 17 ANOS", "2_ENTRE 18 Y 29 ANOS", "3_ENTRE 30 Y 44 ANOS", "4_ENTRE 45 Y 64 ANOS", "5_65 ANOS Y MAS", "TOTAL EMPLEO REGISTRADO"}`.
            *   `4_2_3`: `{"1_PRIVADO", "2_PUBLICO", "3_EMPLEO DOMESTICO", "4_SEGURO SOCIAL CAMPESINO", "4_SUBTOTAL_PRIVADO(1+3)", "5_SEMI CONTRIBUYENTE", "6_VOLUNTARIOS", "TOTAL SUELDO CORRIENTE MEDIO"}`.
            *   `5_1_3`: `{"1_PRIVADO", "2_PUBLICO", "3_EMPLEO DOMESTICO", "4_SEGURO SOCIAL CAMPESINO", "5_SEMI CONTRIBUYENTE", "6_VOLUNTARIOS", "TOTAL MASA SALARIAL"}`.
            *   Provinciales (`1_1_8`, `2_1_4`, `2_2_4`): códigos territoriales `01`..`24` y `90` (en col `B` con nombre en col `C`) más filas residuales/totales con etiqueta en col `B` y col `C` vacía (`None` bajo celdas combinadas `B:C` en `read_only=True`): `{"Z0_NOCLA_UBICACION", "Z1_DOMESTICO", "Z2_CAMPESINO", "Z3_SEMICONTRIBUYENTE", "Z4_VOLUNTARIO", "TOTAL EMPLEO REGISTRADO"}` en las tres hojas, más `"TOTAL AFILIADOS IESS"` exclusivamente en `1_1_8` (ausente en `2_1_4` y `2_2_4`).
    2.  **Estructuras inmutables (`@dataclass(frozen=True)`)**:
        *   `ResumenResiduoProvincial`: `categoria: str` (valores exactos: `"20_Galapagos"`, `"90_Zonas_no_delimitadas"`, `"Z0_Nocla_ubicacion"`, `"Z1_Domestico"`, `"Z2_Campesino"`), `meses_no_nulos: int`, `pct_min: float`, `pct_mediana: float`, `pct_max: float`, `valor_min: int`, `valor_max: int` — extraídos desde `1_1_8` con porcentajes `(valor / empleo_registrado_total) * 100.0` (denominador `1_1_8[Total Empleo registrado] == 1_1_5[Total Empleo registrado]`), calculando mínimo, mediana y máximo sobre los `180` meses tratando las celdas vacías de `90` (`2023-01..2024-12`) como `0` (`meses_no_nulos = 156` reportado explícitamente).
        *   `ResumenValidacionExogenas`: `total_homicidios: int`, `max_diff_ipc_var_mensual_pp: float`, `max_diff_ipc_var_anual_pp: float`, `max_rel_diff_masa_salarial: float`, `max_abs_diff_salario_usd: float`, `max_diff_provincial_priv_pub: int`, `max_diff_provincial_vs_nacional: int`, `residuos_provinciales: tuple[ResumenResiduoProvincial, ...]`, `galapagos_pct_pob_min: float`, `galapagos_pct_pob_max: float`.
        *   `ResultadoSeriesExogenas`: `df_nacional: pd.DataFrame`, `df_provincial: pd.DataFrame`, `validacion: ResumenValidacionExogenas`, `reporte_markdown: str`.
    3.  **Helpers locales privados**:
        *   `_limpiar_espacios(valor: object) -> str`: devuelve `""` si `valor is None`, `isinstance(valor, float) and math.isnan(valor)` o `pd.isna(valor)`; en caso contrario convierte con `str(valor)`, reemplaza `\xa0` por `" "`, colapsa `\s+` a un solo espacio y aplica `.strip()`.
        *   `_normalizar_clave(valor: object) -> str`: aplica `_limpiar_espacios(valor)` y delega en `normalizar_texto()`.
        *   `_a_ascii_seguro(texto: str) -> str`: convierte texto para salida `cp1252` sin `UnicodeEncodeError`.
        *   `_formatear_ruta_reporte(ruta: Path) -> str`: POSIX relativa a `PROJECT_ROOT` o `f"<externo>/{ruta.name}"`.
        *   `_parsear_decimal_bce(valor: object, *, contexto: str, solo_positivos: bool = False) -> float`: acepta `int`/`float` finitos (rechaza `bool`/`NaN`/`inf`) o `str` cumpliendo `^[+-]?\d+(?:[.,]\d+)?$`, convirtiendo `,` a `.` sin `locale`; exige `> 0` únicamente cuando `solo_positivos=True` (en `INDICE`), permitiendo valores negativos y cero en `VAR_MENSUAL` y `VAR_ANUAL`.
        *   `_parsear_entero_reess(valor: object, *, contexto: str, permitir_cero: bool = False) -> int`: acepta `int` o `float.is_integer()` finitos (rechaza `bool`/`str`/`None`/`NaN`/`inf`), exigiendo `> 0` o `>= 0` según `permitir_cero`.
        *   `_parsear_flotante_reess(valor: object, *, contexto: str) -> float`: para las hojas salariales `4_2_3` y `5_1_3`; acepta únicamente `int`/`float` finitos estrictamente `> 0`, rechazando `bool`, `str`, `None`, `NaN`, `inf` y `<= 0`.
        *   `_parsear_periodo_bce(valor: object) -> str | None` y `_parsear_periodo_reess(valor: object) -> str | None`: parsers estrictos de cabecera temporal devolviendo `"YYYY-MM"` (soportando `date`/`datetime` nativos en REESS).
    4.  **Cargadores de sub-etapa 3.1 (acumulación de errores en `errores: list[str]` -> único `ValueError` o `FileNotFoundError`)**:
        *   `_cargar_y_agregar_fase6a(poblacion_path: Path, tasas_mensual_path: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, str], tuple[float, float]]`: valida esquemas exactos contra `COLUMNAS_POBLACION` y `COLUMNAS_TASAS_MENSUAL`, cardinalidades derivadas de las constantes importadas (`NUM_CANTONES_TOTALES * (ANIO_FIN_POBLACION - ANIO_INICIO_POBLACION + 1) = 5.746` y `NUM_CANTONES_CONTINENTALES * NUM_MESES_PANEL = 39.240`, verificando `NUM_CANTONES_GALAPAGOS = 3` y `NUM_PROVINCIAS_ESPERADAS = 24`), `0` nulos, `poblacion > 0`, `homicidios >= 0`, correspondencia exacta de `tipo_serie_poblacion` con `ANIO_FIN_ESTIMACION` (`<= 2022` `"estimacion"`, `>= 2023` `"proyeccion"`) y de `ventana_tesis` con `ANIO_FIN_VENTANA_PLAN` (`<= 2023` `"plan_2010_2023"`, `== 2024` `"extension_2024"`), e igualdad entera exacta de `poblacion_continental` entre ambos archivos Parquet en los `180` meses y `4.140` pares provincia-mes; retorna `(df_homi_nacional, df_homi_provincial, catalogo_24_provincias, (galapagos_pct_min, galapagos_pct_max))`.
        *   `_cargar_ipc_bce(excel_ipc_path: Path) -> tuple[pd.DataFrame, float, float]`:
            *   *Apertura y base*: abre `Cuadro` en `read_only=True, data_only=True` con `try/finally: wb.close()` y verifica en las primeras `10` filas que `Unidad del cuadro: ...` contenga `BASE_IPC_ESPERADA`.
            *   *Máquina de estados y mapas temporales*: construye mapas `{col_idx: "YYYY-MM"}` independientes por cada fila `SERIE`; bajo `UNIDAD: PORCENTAJE`, cambia de estado a `VAR_MENSUAL` (`VARIACION MENSUAL DEL INDICE DE PRECIOS AL CONSUMIDOR`), `VAR_ANUAL` (`VARIACION ANUAL DEL INDICE DE PRECIOS AL CONSUMIDOR`) y `None` (ignorado, restableciendo el bloque activo al detectar `VARIACION ACUMULADA DEL INDICE DE PRECIOS AL CONSUMIDOR` o prefijo `VARIACION ACUMULADA`).
            *   *Ventana de parseo y validación cruzada*: acota el parseo de celdas estrictamente a `2009-01..2024-12` (`192` columnas, `solo_positivos=True`) en `INDICE` y a `2010-01..2024-12` (`180` columnas, `solo_positivos=False`, ignorando `2005` y columnas posteriores a `2024-12`) en `VAR_MENSUAL`/`VAR_ANUAL`; exige `1` coincidencia por serie en cada bloque activo; recalcula variaciones mensual y anual desde `INDICE` y valida `abs(calculado - publicado) <= TOLERANCIA_VAR_IPC_PP`; devuelve `(df_ipc_180, max_diff_vm, max_diff_va)`.
        *   `_cargar_reess(excel_reess_path: Path, catalogo_24_provincias: dict[str, str]) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, float | int], tuple[ResumenResiduoProvincial, ...]]`:
            *   *Apertura única y acotamiento temporal*: abre el libro una sola vez con `read_only=True, data_only=True` en `try/finally: wb.close()`, exige las `8` hojas requeridas, lee únicamente esas `8` hojas y acota el parseo de celdas de datos estrictamente a las `180` columnas de `2010-01..2024-12` (ignorando `2009` y `2025–2026`).
            *   *Vocabulario cerrado y filas omitidas*: valida el vocabulario cerrado por hoja antes de `FUENTE:`/`NOTAS:`, omitiendo filas separadoras completamente vacías (p. ej. fila `15` en `1_1_5`, fila `39` en `1_1_8`) y rechazando con `ValueError` filas con col `B` vacía pero datos no vacíos, etiquetas desconocidas o etiquetas duplicadas. Omite el parseo de celdas en filas no consumidas (`5_SEMI CONTRIBUYENTE`, `6_VOLUNTARIOS`, `TOTAL AFILIADOS IESS`, rangos de edad distintos de `2_ENTRE 18 Y 29 ANOS` en `2_0_3`/`2_4_3`, `4_SUBTOTAL_PRIVADO(1+3)` y filas salariales vacías en `4_2_3`/`5_1_3`, `Z1..Z4` vacías en `2_1_4`/`2_2_4`, y `Z3..Z4`/`TOTAL AFILIADOS IESS` en `1_1_8`).
            *   *Parsers numéricos*: usa `_parsear_entero_reess` en hojas de empleo (`1_1_5`, `2_0_3`, `2_4_3`, `1_1_8`, `2_1_4`, `2_2_4`) y `_parsear_flotante_reess` en `4_2_3` y `5_1_3`.
            *   *Hojas provinciales y conciliación*: acepta códigos `01`..`24` y `90` en col `B` como `str` `^\d{2}$` o `int` no booleano (`isinstance(v, int) and not isinstance(v, bool)`) normalizado vía `f"{v:02d}"` con nombre en col `C` (validando `01`..`24` contra `catalogo_24_provincias`); exige `180/180` enteros `> 0` en `01`..`24`, `TOTAL EMPLEO REGISTRADO` y en `Z1_DOMESTICO`/`Z2_CAMPESINO` de `1_1_8`; trata celdas vacías (`None`) como `0` (`permitir_cero=True`) en `90` y `Z0_NOCLA_UBICACION` en las 3 hojas (`90` tiene `156/180` no nulos en `1_1_8`/`2_1_4` y `0/180` en `2_2_4`; `Z0_NOCLA_UBICACION` tiene `180/180` en `1_1_8`/`2_1_4` y `0/180` en `2_2_4`). Concilia `24 provincias + 90 + Z0 (+ Z1 + Z2)` contra `1_1_5` con `diff == 0`, calcula `ResumenResiduoProvincial` sobre `1_1_8`, proyecta las `23` provincias continentales y devuelve `(df_reess_nacional_180, df_reess_provincial_4140, metricas_cierre, resumen_residuos)`.
    5.  **Sub-etapas 3.2, 3.3 y 3.4 (ensamblaje puro, compuerta cruzada, renderizado, reemplazo atómico por archivo y CLI)**:
        *   `_construir_paneles(df_homi_nacional, df_homi_provincial, df_ipc, df_reess_nacional, df_reess_provincial) -> tuple[pd.DataFrame, pd.DataFrame]`: une por `periodo` (`validate="one_to_one"`) y por `("dpa_provin", "periodo")` (`validate="one_to_one"`), calcula `empleo_formal_sin_ssc`, `razon_empleo_formal_sin_ssc_poblacion_nac`, `empleo_joven_18_29_sin_ssc`, `participacion_empleo_joven_sin_ssc_pct`, `salario_promedio_real`, `masa_salarial_real`, `alerta_quiebre_ssc_2010`, `razon_empleo_formal_priv_pub_poblacion` y `participacion_empleo_privado_pct`, aplica dtypes explícitos (`string`, `int64`, `float64`, `bool`), proyecta exactamente `COLUMNAS_PANEL_NACIONAL` (`30`) y `COLUMNAS_PANEL_PROVINCIAL` (`16`) y ordena por `["anio", "mes"]` y `["dpa_provin", "anio", "mes"]`.
        *   `_validar_invariantes_cruzados(...) -> ResumenValidacionExogenas`: verifica sin `assert` cardinalidades (`180` y `4.140`), columnas exactas y dtypes, `0` nulos, `0` valores no finitos (`np.isfinite`), `0` duplicados en llaves, conservación exacta de homicidios entre nacional, provincial y `tasas_homicidios_cantonal_mensual.parquet`, exclusión de `"20"` en provincial, rangos válidos (`0 < participacion_*_pct <= 100`, `0 < razon_* <= 1.0`), tolerancias IPC/salario/masa y cierre provincial; lanza único `ValueError` si existe alguna infracción.
        *   `_renderizar_reporte_verificacion(...) -> str`: genera el Markdown determinista de `8` secciones definido en Technical Plan §3.4 (sin marcas de tiempo UTC ni rutas absolutas). En la Sección 7 (`Resumen anual de series nacionales (2010-2024)`), calcula `empleo formal sin SSC promedio` y `salario real promedio` como promedios aritméticos simples de los `12` meses de cada año, e `inflacion dic-dic` como `ipc_general_var_anual_pct` en `mes == 12`.
        *   `_escribir_artefactos(resultado: ResultadoSeriesExogenas, output_dir: Path, report_path: Path) -> None`: crea directorios padre, escribe temporales hermanos `.tmp.<pid>` (`pyarrow` + `snappy`, `index=False`; Markdown `utf-8`, `newline="\n"`), promueve cada archivo con `os.replace()`, limpia temporales en `finally` y propaga `PermissionError` con la ruta bloqueada.
        *   `ejecutar_pipeline(..., escribir: bool = True) -> ResultadoSeriesExogenas`, `_construir_parser_cli() -> argparse.ArgumentParser` y `main(argv: list[str] | None = None) -> int` (capturando `(FileNotFoundError, ValueError, PermissionError, OSError, BadZipFile, InvalidFileException, KeyError, ET.ParseError, pa.ArrowInvalid)`, imprimiendo diagnóstico ASCII en `stderr` y devolviendo `1`).

#### 2. `src/eda_espaciotemporal/ejecutar_fase6a.py` (Create)

*   **Type / Scope**: Orquestador CLI de Fase 6A (`python -m src.eda_espaciotemporal.ejecutar_fase6a`).
*   **Rationale**: Proporciona un único comando reproducible y fail-fast para ejecutar Fase 6A completa (en 2 o 3 etapas), respetando el congelamiento de `auditar_exogenas.py` y `unidades_espaciales.py`, evitando mezcla entre rutas redirigidas y valores por defecto del repositorio y aislando ejecuciones de prueba en `tmp_path`.
*   **Proposed Changes**:
    1.  **Constantes y estructuras inmutables**:
        *   Importaciones públicas: desde `src.ingesta.config` (`PROJECT_ROOT`, `REPORTS_DIR`), desde `src.eda_espaciotemporal.auditar_exogenas` (`DEFAULT_INPUT_DIR`, `DEFAULT_OUTPUT_MD`, `cargar_catalogo_territorial_inec`, `ejecutar_auditoria`, `escribir_reporte_markdown`, `renderizar_resumen_consola`), desde `src.eda_espaciotemporal.unidades_espaciales` (`DEFAULT_EXCEL_PATH`, `DEFAULT_HOMI_PATH`, `DEFAULT_SHP_PATH`, `DEFAULT_OUTPUT_DIR`, `DEFAULT_REPORT_PATH`, `ARCHIVO_POBLACION`, `ARCHIVO_TASAS_MENSUAL`, `main as unidades_main`) y desde `src.eda_espaciotemporal.series_exogenas` (`NOMBRE_EXCEL_IPC`, `NOMBRE_EXCEL_REESS`, `DEFAULT_REPORT_PATH as DEFAULT_REPORT_EXOGENAS_PATH`, `main as series_main`).
        *   `DEFAULT_REPORTS_DIR = REPORTS_DIR / "eda"`.
        *   `@dataclass(frozen=True)` `RutasResueltasFase6A` (las 11 rutas canónicas resueltas: `raw_exogenas_dir`, `excel_poblacion_path`, `excel_ipc_path`, `excel_reess_path`, `homi_path`, `shp_path`, `output_dir`, `reports_dir`, `report_auditoria_path`, `report_unidades_path`, `report_series_path`, más el indicador `usa_raw_dir_por_defecto: bool`), `ResultadoEtapa` (`nombre`, `codigo_salida`, `duracion_seg`, `advertencias: tuple[str, ...]`) y `ResultadoFase6A` (`exit_code`, `etapas: tuple[ResultadoEtapa, ...]`, `rutas: RutasResueltasFase6A`).
    2.  **Resolución en cascada y verificación *pre-flight***:
        *   `_resolver_rutas(...) -> RutasResueltasFase6A`: deriva `excel_poblacion_path = raw_exogenas_dir / DEFAULT_EXCEL_PATH.name` (si es `None`), `excel_ipc_path = raw_exogenas_dir / NOMBRE_EXCEL_IPC` (si es `None`), `excel_reess_path = raw_exogenas_dir / NOMBRE_EXCEL_REESS` (si es `None`), registra `usa_raw_dir_por_defecto = any(p is None for p in (excel_poblacion_path, excel_ipc_path, excel_reess_path))`, y deriva los 3 reportes `.md` dentro de `reports_dir`.
        *   `_validar_preflight(rutas: RutasResueltasFase6A, *, incluir_auditoria: bool) -> None`: acumula y lanza único `ValueError` si falta algún archivo obligatorio (`excel_poblacion_path`, `excel_ipc_path`, `excel_reess_path`, `homi_path`, `shp_path`), si `raw_exogenas_dir` no es directorio cuando `incluir_auditoria=True` o `rutas.usa_raw_dir_por_defecto=True`, o si con `incluir_auditoria=True` cualquiera de los 3 Excel resueltos queda fuera de `raw_exogenas_dir.resolve()`.
    3.  **Ejecución de Etapa 1 (auditoría selectiva vía API pública) y Etapas 2–3**:
        *   `_clave_relativa_auditoria(ruta: Path, input_dir: Path) -> str`: replica la regla de `auditar_exogenas` (`ruta.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()` con fallback a `input_dir.resolve()` y `ruta.name`) sin importar funciones privadas.
        *   `_ejecutar_etapa_auditoria(rutas: RutasResueltasFase6A) -> tuple[int, tuple[str, ...]]`: envuelve en `try/except Exception` la secuencia estricta de 4 pasos:
            1. Invoca `catalogo = cargar_catalogo_territorial_inec(ruta_shp=rutas.shp_path)`; si `not catalogo.disponible`, imprime `[ERROR] Etapa auditar_exogenas: catalogo territorial no disponible (...)\n` en ASCII por `stderr` y devuelve `(1, ())` sin ejecutar `ejecutar_auditoria` ni tocar disco.
            2. Invoca `reporte = ejecutar_auditoria(input_dir=rutas.raw_exogenas_dir, output_md=rutas.report_auditoria_path, catalogo=catalogo)` en memoria.
            3. Verifica que los 3 libros requeridos de Fase 6A aparezcan en `reporte.archivos` con `estado == "OK"`; si alguno falta o tiene `estado != "OK"`, imprime `[ERROR]` ASCII en `stderr` y devuelve `(1, ())` **antes** de escribir `rutas.report_auditoria_path` (cumpliendo CUJ 4 sin tocar disco en fallo).
            4. Solo tras pasar los 3 libros, llama `escribir_reporte_markdown(reporte, rutas.report_auditoria_path)`, imprime `renderizar_resumen_consola(reporte)` en ASCII, recopila cualquier archivo ajeno con `estado in ("READ_ERROR", "SKIPPED_TOO_LARGE")` como advertencias `[WARN]` en `stderr` sin abortar y devuelve `(0, advertencias)`. Ante cualquier excepción capturada imprime `[ERROR]` ASCII en `stderr` y devuelve `(1, ())`.
        *   `_invocar_cli_etapa(nombre: str, fn_main: Callable[[list[str]], int], argv: list[str]) -> int`: ejecuta `fn_main(argv)` atrapando `SystemExit` (`exc.code in (None, 0)` -> `0`; `isinstance(exc.code, int)` distinto de `0` -> `1`; `exc.code` no entero -> `1`) y cualquier excepción inesperada. Siempre que el resultado sea `!= 0`, emite `[ERROR] Etapa {nombre} fallo con codigo {rc}.` (o el detalle de la excepción/mensaje) en ASCII por `stderr` y devuelve `1`.
        *   `ejecutar_fase6a(...) -> ResultadoFase6A`:
            ```python
            def ejecutar_fase6a(
                *,
                incluir_auditoria: bool = False,
                raw_exogenas_dir: Path = DEFAULT_INPUT_DIR,
                excel_poblacion_path: Path | None = None,
                excel_ipc_path: Path | None = None,
                excel_reess_path: Path | None = None,
                homi_path: Path = DEFAULT_HOMI_PATH,
                shp_path: Path = DEFAULT_SHP_PATH,
                output_dir: Path = DEFAULT_OUTPUT_DIR,
                reports_dir: Path = DEFAULT_REPORTS_DIR,
                runner_auditoria: Callable[[RutasResueltasFase6A], tuple[int, tuple[str, ...]]] | None = None,
                runner_unidades: Callable[[list[str]], int] | None = None,
                runner_series: Callable[[list[str]], int] | None = None,
            ) -> ResultadoFase6A: ...
            ```
            *   Resuelve rutas y ejecuta `_validar_preflight`; si lanza `ValueError`, lo captura, imprime `[ERROR] Pre-flight Fase 6A: ...` en ASCII por `stderr` y devuelve `ResultadoFase6A(exit_code=1, etapas=(), rutas=rutas)`.
            *   Ejecuta secuencialmente las etapas activas (invocando `runner_unidades`/`runner_series` a través de `_invocar_cli_etapa`) con `time.perf_counter()` y `gc.collect()` entre ellas, emite trazabilidad ASCII `[i/N]` en `stdout` y detiene de inmediato ante primer código `!= 0` devolviendo `exit_code=1`.
        *   `_construir_parser_cli() -> argparse.ArgumentParser` (los 9 flags de Technical Plan §4.1) y `main(argv: list[str] | None = None) -> int`.

#### 3. `tests/test_series_exogenas.py` (Create)

*   **Type / Scope**: Suite de pruebas unitarias e integración en `pytest` (aislada en `tmp_path`, sin escribir en `data/processed/fase6a/` ni `reports/eda/`).
*   **Rationale**: Valida cada regla de parseo, tolerancia numérica, conciliación provincial y reemplazo atómico por archivo mediante fixtures sintéticos en disco temporal, y confirma integración y determinismo byte a byte sobre los insumos reales congelados.
*   **Proposed Changes**:
    *   **Generadores sintéticos reutilizables (`crear_excel_bce_sintetico`, `crear_excel_reess_sintetico` y helper de archivos Parquet Fase 6A en `tmp_path`)**: exporta funciones públicas importables por `tests/test_ejecutar_fase6a.py`:
        *   `crear_excel_bce_sintetico(...)`: crea `Cuadro` con fila `Unidad del cuadro: Índice, julio 2025-junio 2026=100; ...`, Bloque Índice (`Ene 2006..Dic 2024`, decimales con coma como `str`), Bloque Porcentaje desplazado (`Feb 2005..Dic 2024`) con sub-bloques `Variación Mensual...`, `Variación Anual...` y `Variación Acumulada del Índice de Precios al Consumidor` (con celdas vacías en `2005` y variaciones negativas válidas).
        *   `crear_excel_reess_sintetico(..., escala: float = 1.0)`: crea las `8` hojas exactas (`1_1_5`, `2_0_3`, `2_4_3`, `4_2_3` con `4_Subtotal_Privado(1+3)`, `5_1_3`, `1_1_8`, `2_1_4`, `2_2_4`) con fechas `ene.-09..dic.-24`, salto SSC en `2010`, los `24` nombres canónicos de provincias ecuatorianas (`01`..`24` coincidentes con `nxcantones.shp`/`Tabulado_cantonal`), filas vacías (`5_Semi contribuyente`, `0_Menor a 15 años`, `4_Seguro Social Campesino` en salariales, `90` vacío en `2023–2024` en `1_1_8`/`2_1_4`, `90`/`Z0` vacíos en `2_2_4`, `Z1..Z4` vacíos en `2_1_4`/`2_2_4`), `Total afiliados IESS` solo en `1_1_8`, celdas combinadas `B6:C6`, col `B`+col `C` en `01`..`24`/`90`, y col `B` con col `C = None` en `Z0`..`Z4` y totales; el parámetro `escala` permite mantener `0 < razon_* <= 1.0` tanto en pruebas unitarias como en E2E híbrido.
        *   Helper de archivos Parquet sintéticos: crea `poblacion_cantonal_2010_2035.parquet` (`221 × 26`) y `tasas_homicidios_cantonal_mensual.parquet` (`218 × 180`).
    *   **Casos de prueba unitarios (16 escenarios)**:
        1. Corrida sintética válida completa: valida `180 × 30` y `4.140 × 16`, dtypes exactos, `tasa_mensual_no_anualizada_100k`, `participacion_empleo_joven_sin_ssc_pct` (`0–100`), `participacion_empleo_privado_pct` (`0–100`), razones (`0–1`), `alerta_quiebre_ssc_2010`, exclusión de `5_Semi contribuyente` y `6_Voluntarios` en el panel nacional, exclusión de Galápagos `"20"` en el panel provincial y no consumo de la hoja `4_1_1`.
        2. Decimales BCE corruptos (`"abc"`, `"1.234,56"`, `None`, `bool`, y `<= 0` en Bloque Índice -> `ValueError`, verificando a la vez que variaciones negativas en `VAR_MENSUAL`/`VAR_ANUAL` se aceptan).
        3. Falta de un mes de rezago `2009` en BCE Bloque Índice -> `ValueError`.
        4. Cambio de año base en la fila de unidad del cuadro (`Unidad del cuadro: ...`) de BCE `Cuadro` -> `ValueError`.
        5. Discrepancia `> 1e-6 pp` entre variación calculada y bloque publicado BCE (incluyendo desalineación horizontal) -> `ValueError`.
        6. Hoja REESS faltante o categoría nueva inesperada en `1_1_5` (vocabulario cerrado) -> `ValueError`.
        7. Descuadre sectorial `priv + pub + dom + ssc != Total` en `1_1_5` -> `ValueError`.
        8. Descuadre `2_0_3[Total] != 1_1_5[Total]` o `2_4_3[Total] != 1_1_5[SSC]` -> `ValueError`.
        9. Descuadre de masa salarial `5_1_3` (`> rel_tol=1e-9`) o identidad salarial `|masa / empleo_formal_sin_ssc - salario| > 1e-6` -> `ValueError`.
        10. Descuadre provincial `1_1_8 != 2_1_4 + 2_2_4` o descuadre de conciliación `sum(24 provincias + residuos) != nacional (1_1_5)` -> `ValueError`.
        11. Provincia faltante, código DPA inválido o discrepancia nominal entre REESS col `C` y catálogo de `poblacion_cantonal` -> `ValueError`.
        12. Inconsistencia de `poblacion_continental` entre `poblacion_cantonal_2010_2035.parquet` y `tasas_homicidios_cantonal_mensual.parquet` -> `ValueError`.
        13. No sobrescritura de salidas previas en `tmp_path` cuando una corrida posterior falla validación.
        14. Limpieza de temporales `.tmp.` ante `PermissionError` simulado en `os.replace()`, verificando la ruta bloqueada en el mensaje.
        15. Determinismo e idempotencia CLI: dos corridas consecutivas devuelven `0` con DataFrames idénticos y `verificacion_series_exogenas.md` idéntico byte a byte (sin marcas de tiempo UTC ni rutas absolutas, usando `<externo>/...`).
        16. Manejo de errores CLI (`main(...) == 1` con diagnóstico ASCII en `stderr` ante archivo faltante o Excel corrupto).
    *   **Prueba de integración solo lectura sobre insumos reales (fixture `scope="module"` hacia `tmp_path`)**:
        *   Ejecuta dos veces `ejecutar_pipeline(...)` leyendo los insumos congelados reales y escribiendo en `tmp_path`.
        *   Verifica cardinalidades exactas (`180 × 30`, `4.140 × 16`), conservación de `38.565` homicidios en ambos paneles, `0` nulos/duplicados, `max_diff_ipc_var_mensual_pp <= 1e-6`, `max_diff_ipc_var_anual_pp <= 1e-6`, `max_abs_diff_salario_usd <= 1e-6`, estabilidad de `participacion_empleo_joven_sin_ssc_pct` entre `2010-03` y `2010-06` (`< 0,1 pp` de cambio frente a la caída de `-1,31 pp` si incluyera SSC), e igualdad SHA-256 byte a byte de `verificacion_series_exogenas.md` entre ambas corridas.

#### 4. `tests/test_ejecutar_fase6a.py` (Create)

*   **Type / Scope**: Suite de pruebas unitarias e integración E2E del orquestador en `pytest` (aislada en `tmp_path`).
*   **Rationale**: Verifica orden de etapas, propagación de los 9 flags sin mezcla entre rutas redirigidas y valores por defecto del repositorio, fail-fast selectivo de auditoría, captura de `SystemExit` y ejecución E2E sin penalizar el tiempo de `pytest` con el escaneo real de `70` hojas REESS.
*   **Proposed Changes**:
    *   **Casos de prueba unitarios con `monkeypatch` / runners inyectables (11 escenarios)**:
        1. Flujo por defecto (`--incluir-auditoria` ausente): ejecuta únicamente `unidades_espaciales` -> `series_exogenas` en orden y devuelve `0`.
        2. Flujo con `--incluir-auditoria`: ejecuta `auditar_exogenas` -> `unidades_espaciales` -> `series_exogenas` propagando `--shp-path` a `cargar_catalogo_territorial_inec` y `--raw-exogenas-dir` a `ejecutar_auditoria`.
        3. Resolución en cascada: pasar solo `--raw-exogenas-dir <tmp>` resuelve los 3 Excel desde `<tmp>` (sin fuga hacia `data/raw/`).
        4. Override explícito: `--excel-ipc-path` (sin `--incluir-auditoria`) sobrescribe solo ese libro conservando los otros 2 derivados de `--raw-exogenas-dir`.
        5. Verificación *pre-flight* por insumo faltante: devuelve `1` con mensaje ASCII en `stderr` sin invocar ninguna etapa.
        6. Verificación *pre-flight* con `--incluir-auditoria` y override de Excel fuera de `--raw-exogenas-dir`: devuelve `1` sin ejecutar Etapa 1.
        7. Fail-fast selectivo en Etapa 1: si cualquiera de los 3 Excel de Fase 6A falta en `reporte.archivos` o tiene estado `READ_ERROR` / `SKIPPED_TOO_LARGE` (o si `catalogo.disponible is False`), devuelve `1`, no escribe `auditoria_exogenas_raw.md` y no ejecuta Etapas 2 ni 3.
        8. Archivo ajeno degradado en Etapa 1: si los 3 Excel de Fase 6A están en `"OK"` y un cuarto archivo `otro.xlsx` tiene `READ_ERROR` o `SKIPPED_TOO_LARGE`, emite `[WARN]` ASCII en `stderr`, continúa con Etapas 2 y 3 y devuelve `0`.
        9. Fail-fast en Etapa 2: si `unidades_espaciales` devuelve `1` o lanza `SystemExit(2)`, el orquestador devuelve `1`, reporta la etapa en `stderr` y no ejecuta Etapa 3.
        10. Fail-fast en Etapa 3: si `series_exogenas` devuelve `1`, el orquestador devuelve `1` indicando la etapa fallida en `stderr`.
        11. Aislamiento de `--output-dir` y `--reports-dir`: verifica que Etapa 3 recibe `--poblacion-path = <output_dir>/poblacion_cantonal_2010_2035.parquet` y `--tasas-mensual-path = <output_dir>/tasas_homicidios_cantonal_mensual.parquet`, y que cada etapa dirige su reporte a `<reports_dir>`.
    *   **Pruebas de integración E2E en `tmp_path` (2 escenarios)**:
        1. *E2E real (flujo por defecto, 2 etapas)*: ejecuta `ejecutar_fase6a.main(["--output-dir", str(tmp_out), "--reports-dir", str(tmp_rep)])` sobre los insumos reales congelados; verifica código `0`, existencia y cardinalidad de los `6` artefactos de datos en `tmp_out` y los `2` reportes deterministas en `tmp_rep` (sin tocar `data/processed/fase6a/` ni `reports/eda/`).
        2. *E2E híbrido (`--incluir-auditoria`, 3 etapas con archivo ajeno corrupto)*:
            *   *Preparación en `tmp_raw`*: copia `Tabulado_cantonal_2010-2035_rev2024.xlsx` real (`0,43 MB`, `~0,20 s` en auditoría, evitando duplicar el generador sintético de población de `tests/test_unidades_espaciales.py`), genera los libros sintéticos BCE (`Cuadro`) y REESS de `8` hojas mediante `crear_excel_bce_sintetico` y `crear_excel_reess_sintetico` de `tests/test_series_exogenas.py` (escalados para satisfacer `0 < razon_* <= 1.0` contra la población real) y añade `corrupto_ajeno.xlsx`.
            *   *Ejecución y aserciones*: invoca el CLI real con `--incluir-auditoria --raw-exogenas-dir tmp_raw --shp-path <DEFAULT_SHP_PATH> --homi-path <DEFAULT_HOMI_PATH> --output-dir tmp_out --reports-dir tmp_rep`; verifica código `0`, presencia de `auditoria_exogenas_raw.md`, advertencia `[WARN]` en `stderr` y generación de los `6` artefactos en `tmp_out`.

#### 5. Artefactos generados en ejecución (Create at runtime)

*   `data/processed/fase6a/panel_nacional_mensual.parquet`: panel nacional mensual balanceado `2010-01` a `2024-12` (`180` filas × `30` columnas).
*   `data/processed/fase6a/panel_provincial_mensual.parquet`: panel provincial continental mensual balanceado `2010-01` a `2024-12` (`4.140` filas × `16` columnas).
*   `reports/eda/verificacion_series_exogenas.md`: reporte determinista byte a byte con matriz de invariantes, conciliaciones y limitaciones metodológicas del REESS/IPC.

### Execution Phases & Checkpoints

*   **Hito 1 — Implementación de `series_exogenas.py` y pruebas**: crear `src/eda_espaciotemporal/series_exogenas.py` y `tests/test_series_exogenas.py`. *Checkpoint*: `.venv\Scripts\python.exe -m src.eda_espaciotemporal.series_exogenas --help` devuelve `0` y `.venv\Scripts\python.exe -m pytest tests/test_series_exogenas.py -v` devuelve código de salida `0`.
*   **Hito 2 — Implementación de `ejecutar_fase6a.py` y pruebas**: crear `src/eda_espaciotemporal/ejecutar_fase6a.py` y `tests/test_ejecutar_fase6a.py`. *Checkpoint*: `.venv\Scripts\python.exe -m src.eda_espaciotemporal.ejecutar_fase6a --help` devuelve `0` listando los 9 flags y `.venv\Scripts\python.exe -m pytest tests/test_ejecutar_fase6a.py -v` devuelve código de salida `0`.
*   **Hito 3 — Regresión global, corrida productiva e idempotencia**: ejecutar la suite completa de pruebas, ejecutar `ejecutar_fase6a` dos veces consecutivas sobre el repositorio comprobando igualdad SHA-256 de ambos reportes de verificación (`verificacion_poblacion_tasas.md` y `verificacion_series_exogenas.md`) y confirmar congelamiento en `git status` / `git diff`.

### Verification Plan

*   **Pruebas unitarias e integración de los nuevos módulos**:
    *   `.venv\Scripts\python.exe -m pytest tests/test_series_exogenas.py tests/test_ejecutar_fase6a.py -v` -> código de salida `0`.
*   **Regresión de toda la suite del proyecto**:
    *   `.venv\Scripts\python.exe -m pytest tests/ -v` -> las `154` pruebas existentes (`124` Fases 1–5 + `8` `test_auditar_exogenas.py` + `22` `test_unidades_espaciales.py`) más todas las nuevas pruebas pasan con código de salida `0`.
*   **Ejecución productiva e idempotencia byte a byte**:
    *   Ejecutar `.venv\Scripts\python.exe -m src.eda_espaciotemporal.ejecutar_fase6a` dos veces consecutivas; verificar código `0`, presencia de los `6` archivos en `data/processed/fase6a/` (`poblacion_cantonal_2010_2035.parquet`, `tasas_homicidios_cantonal_anual.parquet`, `tasas_homicidios_cantonal_mensual.parquet`, `unidades_cantonales_continental.gpkg`, `panel_nacional_mensual.parquet`, `panel_provincial_mensual.parquet`) e igualdad de hash SHA-256 en `reports/eda/verificacion_poblacion_tasas.md` y `reports/eda/verificacion_series_exogenas.md` entre ambas corridas.
*   **Auditoría de congelamiento**:
    *   Ejecutar `git status --short` y `git diff --stat` para confirmar `0` modificaciones en archivos de Fases 1–5, `src/eda_espaciotemporal/auditar_exogenas.py`, `src/eda_espaciotemporal/unidades_espaciales.py`, `tests/test_auditar_exogenas.py` y `tests/test_unidades_espaciales.py`.

--------------------------------------------------------------------------------

*Drafted with EGM*
