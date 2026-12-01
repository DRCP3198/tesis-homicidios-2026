# src/ingesta

## Overview
Paquete correspondiente a la **Fase 1** del pipeline de procesamiento de homicidios intencionales del Ecuador (`2010–2024`). Centraliza en `config.py` la fuente única de verdad (*Single Source of Truth*) para todas las rutas multiplataforma del proyecto, parámetros globales del pipeline, tablas de homologación toponímica y esquemas de columnas, y provee en `cargar_datos.py` la lectura defensiva del CSV crudo en UTF-8, el renombrado estandarizado de las 21 columnas y la persistencia/recarga del artefacto intermedio en formato Apache Parquet.

## Interface
- `[__init__.py]` Marcador de paquete Python para `src.ingesta` (sin reexportaciones públicas).
- `[config.py:PROJECT_ROOT]` Raíz absoluta del proyecto resuelta dinámicamente como `Path(__file__).resolve().parent.parent.parent`.
- `[config.py:DATA_DIR]` Directorios del proyecto: `DATA_DIR`, `RAW_DIR`, `INTERIM_DIR`, `PROCESSED_DIR`, `CARTOGRAFIA_DIR`, `REPORTS_DIR` y `FIGURAS_DIR`.
- `[config.py:ARCHIVO_HOMICIDIOS_CSV]` Rutas a insumos fuente: `ARCHIVO_HOMICIDIOS_CSV` (`data/raw/base_homi_2010_2025.csv`) y `[config.py:ARCHIVO_SHAPEFILE_CANTONES]` (`data/raw/cartografia/nxcantones.shp`).
- `[config.py:ANIO_MAXIMO]` Parámetros globales del pipeline: `ANIO_MAXIMO` (`2024`), `[config.py:CANTONES_GALAPAGOS]`, `[config.py:PROVINCIAS_EXCLUIR_MAPA]`, `[config.py:PROVINCIA_INSULAR]` (`"GALAPAGOS"`) y `[config.py:CRS_OBJETIVO]` (`4326`).
- `[config.py:MAPEO_COLUMNAS]` Diccionario de traducción de las 21 columnas originales del CSV (`"X2"`..`"X209"`) a nombres descriptivos del proyecto.
- `[config.py:COLUMNAS_TEXTO_NORMALIZAR]` Lista de las 13 columnas textuales destinadas a normalización en Fase 2.
- `[config.py:MAPEO_CARACTERES_CORRUPTOS_SHP]` Mapeo de reparación de caracteres corruptos del shapefile (`{"Ð": "N", "ð": "n"}`).
- `[config.py:MAPEO_HOMOLOGACION_CANTONES]` Diccionario de 7 tuplas `(provincia, canton_variante) -> canton_oficial` para desambiguación interprovincial y homologación de las 3 ex Zonas No Delimitadas.
- `[config.py:MAPEO_ZONAS_NO_DELIMITADAS_SHP]` Diccionario de 3 polígonos `DPA_PROVIN == '90'` (`"MANGA DEL CURA"`, `"LAS GOLONDRINAS"`, `"EL PIEDRERO"`) a `(provincia_oficial, canton_oficial, sustento_normativo)`.
- `[config.py:COLUMNAS_FINALES_21]` Esquema ordenado de las 21 columnas limpias de la Fase 5, junto con `[config.py:COLUMNAS_CATEGORICAS_FINALES]` (12 columnas categóricas) y `[config.py:MAPEO_COORDENADAS_FINALES]` (`{"lat_num": "latitud", "lon_num": "longitud"}`).
- `[config.py:INTERIM_RENOMBRADO]` Rutas de artefactos intermedios y finales: `INTERIM_RENOMBRADO`, `INTERIM_NORMALIZADO`, `INTERIM_FILTRADO`, `INTERIM_INSULAR_EXCLUIDO`, `INTERIM_GEO_CORRECTOS`, `PROCESSED_GEORREFERENCIADO`, `SALIDA_CSV_FINAL`, `SALIDA_PARQUET_FINAL`, `SALIDA_GPKG_FINAL`, `SALIDA_AUDITORIA_JSON`, `SALIDA_AUDITORIA_MD`, `SALIDA_MAPA_DIAGNOSTICO`, `SALIDA_PARQUET_GALAPAGOS` y `SALIDA_MAPA_GALAPAGOS`.
- `[cargar_datos.py:cargar_homicidios_raw]` `cargar_homicidios_raw(ruta_csv: str | None = None) -> pd.DataFrame`: lee el CSV fuente, valida presencia de las 21 columnas esperadas, renombra con `MAPEO_COLUMNAS` y selecciona únicamente las 21 columnas mapeadas.
- `[cargar_datos.py:guardar_intermedio_renombrado]` `guardar_intermedio_renombrado(df: pd.DataFrame) -> None`: guarda el DataFrame renombrado en `INTERIM_RENOMBRADO` en formato Parquet (`pyarrow`, sin índice).
- `[cargar_datos.py:cargar_intermedio_renombrado]` `cargar_intermedio_renombrado() -> pd.DataFrame`: recarga el Parquet intermedio desde `INTERIM_RENOMBRADO`.

## Invariants
- `[config.py:PROJECT_ROOT]` La resolución de rutas asume que `config.py` permanece exactamente a tres niveles bajo la raíz del proyecto (`src/ingesta/config.py`); mover el archivo rompe todas las rutas derivadas.
- `[config.py:RAW_DIR]` Los datos originales bajo `data/raw/` son de solo lectura y nunca se modifican en sitio.
- `[cargar_datos.py:cargar_homicidios_raw]` Todas las columnas del CSV se leen con `dtype=str`, `encoding="utf-8"` y `na_values=["", "NA", "N/A", "null", "NULL"]` para evitar que Pandas infiera tipos numéricos sobre coordenadas corruptas antes de la reparación en Fase 4.
- `[cargar_datos.py:cargar_homicidios_raw]` Validación *fail-fast* de esquema: si falta cualquiera de las 21 claves de `[config.py:MAPEO_COLUMNAS]`, lanza `ValueError`; toda columna adicional no mapeada se descarta y se garantiza el orden exacto de `MAPEO_COLUMNAS.values()`.
- `[config.py:MAPEO_HOMOLOGACION_CANTONES]` Usa claves compuestas `(provincia, canton)` para desambiguar `"SAN MIGUEL DE SALCEDO"` entre `COTOPAXI` (`"SALCEDO"`) y `BOLIVAR` (`"SAN MIGUEL"`), además de asignar las 3 ex Zonas No Delimitadas a su cantón vigente.
- `[config.py:MAPEO_CARACTERES_CORRUPTOS_SHP]` Debe aplicarse antes de cualquier transliteración Unicode (`unidecode`) para evitar que `"Ð"`/`"ð"` se conviertan en `"D"`/`"d"` en `"RUMIÐAHUI"` y `"LOGROÐO"`.
- `[config.py:COLUMNAS_CATEGORICAS_FINALES]` Contiene exactamente 12 columnas nominales de baja cardinalidad y excluye `"codigo_caso"` por su alta cardinalidad.
- `[cargar_datos.py:cargar_intermedio_renombrado]` Exige que `INTERIM_RENOMBRADO` exista previamente en disco; de lo contrario lanza `FileNotFoundError`.

## Side Effects
- `[config.py:PROJECT_ROOT]` Resuelve rutas absolutas en tiempo de importación mediante `pathlib.Path.resolve()` (sin escrituras en disco ni acceso a red).
- `[cargar_datos.py:cargar_homicidios_raw]` Lee desde disco el CSV indicado en `ruta_csv` (o `[config.py:ARCHIVO_HOMICIDIOS_CSV]`) y emite trazas de progreso, conteo de registros, columnas y vista previa (`df.head(3)`) a `stdout`.
- `[cargar_datos.py:guardar_intermedio_renombrado]` Crea recursivamente `INTERIM_RENOMBRADO.parent` (`data/interim/`) si no existe, escribe/sobrescribe `data/interim/homi_renombrado.parquet` vía `pyarrow`, consulta `.stat().st_size` en disco e imprime ruta y tamaño en KB a `stdout`.
- `[cargar_datos.py:cargar_intermedio_renombrado]` Comprueba existencia en disco y lee `data/interim/homi_renombrado.parquet` mediante `pyarrow`.

## Verification
- Run: `python -m pytest tests/ -v`
