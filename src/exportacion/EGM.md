# src/exportacion

## Overview
Paquete correspondiente a la **Fase 5 (Pasos 5.1 a 5.4)** del pipeline de homicidios intencionales del Ecuador (`2010–2024`). Recibe la tabla georreferenciada producida por la Fase 4, consolida exclusivamente las 21 columnas oficiales del diccionario de datos con tipado estricto de Pandas, construye la geometría puntual `Point(longitud, latitud)` en `EPSG:4326` y exporta los tres artefactos definitivos en `data/processed/`: CSV plano UTF-8, Apache Parquet comprimido con Snappy y capa vectorial OGC GeoPackage (`.gpkg`).

## Interface
- `[__init__.py]` Marcador de paquete Python para `src.exportacion` (sin reexportaciones públicas).
- `[exportador.py:seleccionar_y_estandarizar_columnas]` `seleccionar_y_estandarizar_columnas(df: pd.DataFrame) -> pd.DataFrame` (Paso 5.1): valida entrada no vacía, aplica mapeo de respaldo compatible con nombres heredados de R (`MAPEO_COLUMNAS`, `lat.new`, `lon.new`), selecciona las 21 columnas definitivas priorizando `lat_num`/`lon_num` sobre las cadenas crudas, aplica conversión explícita de tipos y descarta registros con coordenadas `NaN`.
- `[exportador.py:etiquetar_columnas_finales]` Alias funcional directo a `[exportador.py:seleccionar_y_estandarizar_columnas]`.
- `[exportador.py:exportar_csv]` `exportar_csv(df: pd.DataFrame, ruta_salida: Path = SALIDA_CSV_FINAL) -> Path` (Paso 5.2): exporta el DataFrame estandarizado a CSV UTF-8 sin índice.
- `[exportador.py:exportar_parquet]` `exportar_parquet(df: pd.DataFrame, ruta_salida: Path = SALIDA_PARQUET_FINAL, compresion: str = "snappy") -> Path` (Paso 5.3): exporta el DataFrame a formato columnar Apache Parquet vía `pyarrow` sin índice.
- `[exportador.py:construir_geodataframe_final]` `construir_geodataframe_final(df: pd.DataFrame, crs_epsg: int = CRS_OBJETIVO) -> gpd.GeoDataFrame` (Paso 5.4): convierte el DataFrame tabular en un `GeoDataFrame` con geometría `Point(longitud, latitud)` y CRS `EPSG:{crs_epsg}`.
- `[exportador.py:exportar_geopackage]` `exportar_geopackage(datos: pd.DataFrame | gpd.GeoDataFrame, ruta_salida: Path = SALIDA_GPKG_FINAL, nombre_capa: str = "homicidios_continental_2010_2024", crs_epsg: int = CRS_OBJETIVO) -> Path` (Paso 5.4): persiste la capa espacial en OGC GeoPackage (`.gpkg`).
- `[exportador.py:exportar_todos_formatos]` `exportar_todos_formatos(df_etiquetado: pd.DataFrame, ruta_csv: Path = SALIDA_CSV_FINAL, ruta_parquet: Path = SALIDA_PARQUET_FINAL, ruta_gpkg: Path = SALIDA_GPKG_FINAL) -> dict[str, Path]`: orquesta en secuencia `exportar_csv`, `exportar_parquet` y `exportar_geopackage`, retornando `{"csv": Path, "parquet": Path, "gpkg": Path}`.
- `[exportador.py:ejecutar_exportacion_autonoma]` `ejecutar_exportacion_autonoma(ruta_entrada: Path = PROCESSED_GEORREFERENCIADO) -> tuple[pd.DataFrame, dict[str, Path]]`: ejecuta la Fase 5 de forma independiente desde `homi_georreferenciado.parquet` (también invocable como CLI vía `python -m src.exportacion.exportador` en `[exportador.py:__main__]`).

## Invariants
- `[exportador.py:seleccionar_y_estandarizar_columnas]` No muta el `DataFrame` recibido (`df.copy()`), rechaza entradas vacías con `ValueError` y exige las 21 columnas definidas en `[config.py:COLUMNAS_FINALES_21]` (lanza `KeyError` ante cualquier faltante).
- `[exportador.py:seleccionar_y_estandarizar_columnas]` Cuando coexisten `lat_num` y `lon_num`, estas reemplazan obligatoriamente a `latitud`/`longitud` crudas mediante `[config.py:MAPEO_COORDENADAS_FINALES]`, eliminando `ID_temp` y cualquier columna auxiliar residual.
- `[exportador.py:seleccionar_y_estandarizar_columnas]` Contrato estricto de tipos: `codigo_caso` (`string`), `fecha_hecho` (`datetime64[ns]` vía `errors="coerce"`), `[exportador.py:_COLUMNAS_ENTERO_NULABLE]` (`anio_hecho`, `AUX_HORA_SISTEMA`, `AUX_MINUTO_SISTEMA` en `Int64` nulable), `[exportador.py:_COLUMNAS_FLOTANTES]` (`hora_aproximada`, `edad_victima`, `latitud`, `longitud` en `float64`) y `[config.py:COLUMNAS_CATEGORICAS_FINALES]` (12 columnas convertidas con `.astype("string").astype("category")` para preservar `pd.NA` sin crear la categoría literal `"None"`).
- `[exportador.py:seleccionar_y_estandarizar_columnas]` Ninguna fila exportada conserva `latitud` o `longitud` nulas (`dropna(subset=["latitud", "longitud"]).reset_index(drop=True)`); si el resultado queda vacío lanza `ValueError`.
- `[exportador.py:construir_geodataframe_final]` Exige presencia de `latitud` y `longitud` (`KeyError`) y ausencia absoluta de `NaN` en ambas (`ValueError`), construyendo siempre puntos en orden cartesiano `(X=longitud, Y=latitud)` con `crs=f"EPSG:{crs_epsg}"` (`CRS_OBJETIVO = 4326` por defecto).
- `[exportador.py:exportar_geopackage]` Garantiza que el `GeoDataFrame` exportado tenga CRS `EPSG:{crs_epsg}` (`set_crs` si `crs is None`, `to_crs` si difiere) y borra previamente cualquier `.gpkg` existente para escribir un contenedor SQLite limpio.
- `[exportador.py:ejecutar_exportacion_autonoma]` Requiere existencia previa de `ruta_entrada` (por defecto `[config.py:PROCESSED_GEORREFERENCIADO]`) o lanza `FileNotFoundError`.

## Side Effects
- `[exportador.py:seleccionar_y_estandarizar_columnas]` Imprime trazas de progreso, aviso cuando se descartan filas con `latitud`/`longitud` `NaN` y resumen dimensional en `stdout`.
- `[exportador.py:exportar_csv]` Crea directorios padre (`mkdir(parents=True, exist_ok=True)`), sobrescribe el CSV UTF-8 en `ruta_salida` (por defecto `data/processed/homi_Final_Continental_Etiquetado.csv`), consulta `.stat().st_size` e imprime tamaño en MB en `stdout`; captura y relanza `PermissionError` encadenado (`from exc`) si el archivo está bloqueado externamente (ej. Excel).
- `[exportador.py:exportar_parquet]` Crea directorios padre, sobrescribe el archivo Parquet en `ruta_salida` (por defecto `data/processed/homi_final.parquet`) con `pyarrow` y compresión (`snappy` por defecto), consulta `.stat().st_size` e imprime tamaño en MB en `stdout`.
- `[exportador.py:exportar_geopackage]` Crea directorios padre, elimina vía `.unlink()` cualquier `.gpkg` previo en `ruta_salida` (relanzando `PermissionError` encadenado si está abierto en QGIS/ArcGIS), escribe el archivo SQLite OGC GeoPackage mediante GDAL/pyogrio (por defecto `data/processed/homi_final.gpkg`), consulta `.stat().st_size` e imprime resumen en `stdout`.
- `[exportador.py:exportar_todos_formatos]` Ejecuta secuencialmente las tres escrituras en disco (CSV, Parquet y GeoPackage) junto con sus salidas en `stdout`.
- `[exportador.py:ejecutar_exportacion_autonoma]` Lee `ruta_entrada` desde disco (`pd.read_parquet`), ejecuta la estandarización y dispara las tres exportaciones en `data/processed/`; se ejecuta automáticamente al invocar el módulo como script (`[exportador.py:__main__]`).

## Verification
- Run: `python -m pytest tests/ -v`
