# src/validacion_geo

## Overview
Paquete responsable de la **Fase 4 (Validación Geoespacial)** del pipeline continental de homicidios intencionales y de la **trazabilidad espacial paralela y aislada de la región insular (Galápagos)**.

Su flujo continental ejecuta secuencialmente:
1. Carga, reproyección a WGS84 (`EPSG:4326`), reparación geométrica (`make_valid()`), corrección de bytes corruptos (`Ð` → `N`), integración legal de las 3 antiguas Zonas No Delimitadas (Código INEC 90) y exclusión de Galápagos (`cartografia.py`).
2. Construcción de geometrías puntuales `Point(lon, lat)`, corrección jurisdiccional determinista Point-in-Polygon pre-auditoría, auditoría topológica vectorizada (`gpd.sjoin`) y clasificación de limbo por formato decimal (`geometrias.py`).
3. Reparación secuencial de latitudes sin punto decimal mediante 4 escenarios ecuatoriales/hemisféricos validados con `sjoin` (`reparacion.py`).
4. Ensamblaje final libre de columnas auxiliares, exportación de artefactos Parquet en `data/interim/` y `data/processed/`, y reporte estadístico de efectividad (`ensamblaje.py`).

En paralelo y de forma estrictamente desacoplada del universo continental, `cartografia.py` (`cargar_mapa_galapagos`) e `insular.py` proveen carga cartográfica insular, validación punto-en-polígono sobre `SAN CRISTOBAL`, `SANTA CRUZ` e `ISABELA`, exportación de tabla de referencia limpia y resumen estructurado para auditoría sin alterar las ecuaciones de balance continental.

## Interface
- `[__init__.py:module]` Marcador del paquete `src.validacion_geo` para la Fase 4 (sin re-exportaciones).
- `[cartografia.py:reparar_codificacion_shapefile]` Repara caracteres corruptos en `DPA_DESCAN` con `MAPEO_CARACTERES_CORRUPTOS_SHP` (`Ð`→`N`, `ð`→`n`) y retorna la serie normalizada `CANTON_MAPA` mediante `normalizar_texto()`.
- `[cartografia.py:homologar_zonas_no_delimitadas_shp]` Homologa `DPA_DESPRO` y `CANTON_MAPA` de los 3 polígonos Código 90 (`MANGA DEL CURA`, `LAS GOLONDRINAS`, `EL PIEDRERO`) usando `MAPEO_ZONAS_NO_DELIMITADAS_SHP`.
- `[cartografia.py:cargar_mapa_cantonal]` Ejecuta los pasos 4.1–4.2: lee `ARCHIVO_SHAPEFILE_CANTONES` (o `ruta_shp`), reproyecta a `EPSG:4326`, repara geometrías, normaliza cantones, integra ZND y excluye `PROVINCIAS_EXCLUIR_MAPA` (`GALAPAGOS`).
- `[cartografia.py:cargar_mapa_galapagos]` Carga y normaliza de forma aislada únicamente los polígonos cantonales de `PROVINCIA_INSULAR` (`GALAPAGOS`) en `EPSG:4326`.
- `[cartografia.py:_leer_y_proyectar_shapefile]` Auxiliar interno que centraliza lectura `.shp`, proyección a `CRS_OBJETIVO` (`EPSG:4326`), `make_valid()` y recolección de metadatos diagnósticos.
- `[geometrias.py:crear_geodataframe_puntos]` Paso 4.3: valida columnas `latitud`/`longitud`, respalda `latitud_original`/`longitud_original`, castea `lat_num`/`lon_num`, elimina NaN, asigna `ID_temp` (`1..N`) y construye puntos `EPSG:4326`.
- `[geometrias.py:corregir_jurisdiccion_por_ubicacion]` Paso 4.3b: aplica correcciones deterministas Point-in-Polygon (`sjoin` `inner`/`intersects`) para casos con `canton == provincia` (Regla 1) y puntos en polígonos ex-ZND `9001`, `9003`, `9004` (Regla 2).
- `[geometrias.py:auditar_punto_en_poligono]` Paso 4.4: ejecuta `corregir_jurisdiccion_por_ubicacion()`, realiza `gpd.sjoin(..., how='left', predicate='intersects')` contra `CANTON_MAPA` y devuelve DataFrames planos `(geo_correctos_df, geo_corregir_df)` (con `_POLIGONO_FISICO` temporal en `geo_corregir_df`).
- `[geometrias.py:separar_por_formato]` Paso 4.5: separa `geo_corregir` por presencia de punto decimal (`r"\."`) en `latitud_original` devolviendo `(limbo_formato_correcto, geo_corregir_decimales)` y limpiando `_POLIGONO_FISICO`.
- `[reparacion.py:reconstruir_escenario_1]` Función pura de reconstrucción decimal en formato `X.XXXXXX` (positivo Norte).
- `[reparacion.py:reconstruir_escenario_2]` Función pura de reconstrucción decimal en formato `0.XXXXXX` (positivo cercano al ecuador).
- `[reparacion.py:reconstruir_escenario_3]` Función pura de reconstrucción decimal en formato `-X.XXXXXX` (negativo Sur, escenario crítico para Ecuador).
- `[reparacion.py:reconstruir_escenario_4]` Función pura de reconstrucción decimal en formato `-0.XXXXXX` (negativo cercano al ecuador).
- `[reparacion.py:validar_reconstruccion_sjoin]` Crea puntos `EPSG:4326` con la latitud propuesta, ejecuta `gpd.sjoin(..., how='inner', predicate='intersects')` y devuelve el `set[int]` de `ID_temp` donde `canton == CANTON_MAPA`.
- `[reparacion.py:reparar_coordenadas_corruptas]` Paso 4.6: orquestador secuencial de los 4 escenarios sobre `geo_corregir_decimales`; retorna `(reparados_esc1, reparados_esc2, reparados_esc3, reparados_esc4, no_reparados)`.
- `[reparacion.py:imprimir_detalle_no_reparados]` Imprime el detalle tabular de auditoría de registros irrecuperables excluidos al final del Paso 4.6.
- `[reparacion.py:_limpiar_cadena_lat]` Auxiliar interno que remueve `.` y `-` para obtener dígitos puros antes de aplicar los 4 escenarios.
- `[ensamblaje.py:ensamblar_base_final]` Paso 4.7: concatena `geo_correctos`, `reparados_esc1..4` y `limbo_formato_correcto`, excluye `no_reparados`, elimina `_COLUMNAS_AUXILIARES`, castea `lat_num`/`lon_num` a numérico y descarta NaN.
- `[ensamblaje.py:guardar_artefactos_geo]` Paso 4.8: escribe `INTERIM_GEO_CORRECTOS` y `PROCESSED_DIR / 'homi_georreferenciado.parquet'` con `pyarrow`.
- `[ensamblaje.py:imprimir_reporte_geo]` Imprime el reporte estadístico de conteos y efectividad total de la Fase 4.
- `[insular.py:_estandarizar_tipos_insulares]` Auxiliar interno (apoyado en `_COLUMNAS_ENTERO_NULABLE` y `_COLUMNAS_FLOTANTES`) que tipifica columnas presentes en Galápagos (`codigo_caso` a `string`, `fecha_hecho` a `datetime64[ns]`, enteros nulables a `Int64`, flotantes a `float64` y `COLUMNAS_CATEGORICAS_FINALES` a `category`).
- `[insular.py:validar_registros_galapagos]` Validación geoespacial ligera aislada para Galápagos (estandariza tipos vía `_estandarizar_tipos_insulares`, construye puntos `EPSG:4326`, ejecuta `sjoin` contra los 3 polígonos insulares); agrega `canton_poligono_mapa`, `en_poligono_galapagos`, `coincide_canton_mapa` y exporta a `ruta_salida` (por defecto `SALIDA_PARQUET_GALAPAGOS`) cuando `ruta_salida is not None`.
- `[insular.py:_exportar_referencia_galapagos_parquet]` Auxiliar interno `(gdf_galapagos: gpd.GeoDataFrame, ruta_salida: Path) -> Path` que elimina `geometry` y persiste la tabla de referencia insular en Parquet (`pyarrow`, compresión `snappy`).
- `[insular.py:construir_resumen_galapagos]` Genera el diccionario estructurado de trazabilidad insular (`incluido_en_base_continental = False`) para `auditoria_pipeline.json` y `.md`.
- `[insular.py:__main__]` Punto de entrada CLI (`python -m src.validacion_geo.insular`) que invoca `validar_registros_galapagos()` con parámetros por defecto.

## Invariants
- `[cartografia.py:reparar_codificacion_shapefile]` El reemplazo de `MAPEO_CARACTERES_CORRUPTOS_SHP` precede siempre a `normalizar_texto()` para asegurar `RUMINAHUI` y `LOGRONO` en lugar de `RUMIDAHUI` y `LOGRODO`.
- `[cartografia.py:_leer_y_proyectar_shapefile]` Todo mapa cargado se entrega en `EPSG:{CRS_OBJETIVO}` (4326) con geometrías reparadas mediante `make_valid()`.
- `[cartografia.py:cargar_mapa_cantonal]` Incorpora las 3 ex-ZND (Código 90) y excluye `PROVINCIAS_EXCLUIR_MAPA` (`GALAPAGOS`); lanza `ValueError` si el resultado queda vacío.
- `[cartografia.py:cargar_mapa_galapagos]` Permanece desacoplada del mapa continental, devuelve exclusivamente polígonos de `PROVINCIA_INSULAR` (`SAN CRISTOBAL`, `SANTA CRUZ`, `ISABELA`) y lanza `ValueError` si no se encuentran.
- `[geometrias.py:crear_geodataframe_puntos]` Construye geometrías en orden estricto `(x=lon_num, y=lat_num)` en `EPSG:{CRS_OBJETIVO}`; lanza `KeyError` si falta `latitud` o `longitud`; guarda `latitud_original`/`longitud_original` antes de `pd.to_numeric()` y asigna `ID_temp` único secuencial `1..N` tras `dropna` y `reset_index(drop=True)`.
- `[geometrias.py:corregir_jurisdiccion_por_ubicacion]` Opera como no-op si faltan `provincia` en `gdf_puntos` o `DPA_DESPRO` en `mapa`, fuerza correspondencia 1:1 por `ID_temp` (`drop_duplicates(subset=["ID_temp"])`) y no muta el `GeoDataFrame` de entrada.
- `[geometrias.py:auditar_punto_en_poligono]` Garantiza conservación exacta de filas (`len(geo_correctos_df) + len(geo_corregir_df) == len(gdf_puntos)`) y disjunción total de `ID_temp` incluso cuando un punto toca límites compartidos entre polígonos; devuelve DataFrames planos sin columna `geometry`.
- `[geometrias.py:separar_por_formato]` Evalúa `latitud_original` (preservando la ausencia real de punto decimal), devuelve dos DataFrames vacíos ante entrada vacía y remueve `_POLIGONO_FISICO` de ambas salidas.
- `[reparacion.py:reconstruir_escenario_1]` `[reparacion.py:reconstruir_escenario_2]` `[reparacion.py:reconstruir_escenario_3]` `[reparacion.py:reconstruir_escenario_4]` Son transformaciones puras sobre `pd.Series` sin mutar estado externo.
- `[reparacion.py:reparar_coordenadas_corruptas]` Retira de `pendientes` cada `ID_temp` rescatado tras cada escenario garantizando ausencia de duplicados y conservación de filas (`esc1 + esc2 + esc3 + esc4 + no_reparados == entrada`); sobrescribe `lat_num` con el valor reparado, elimina `limpia_lat` en todo subconjunto no vacío (`len > 0`, manteniéndola en esquemas vacíos) y retorna 5 DataFrames vacíos si la entrada está vacía.
- `[reparacion.py:validar_reconstruccion_sjoin]` Solo rescata registros cuya coordenada reconstruida en `EPSG:{CRS_OBJETIVO}` cae dentro del polígono de su mismo `canton` declarado (`canton == CANTON_MAPA`).
- `[ensamblaje.py:ensamblar_base_final]` Excluye `no_reparados` de la concatenación, lanza `ValueError` si las 6 entradas válidas están vacías, elimina todas las columnas de `_COLUMNAS_AUXILIARES`, reinicia el índice (`ignore_index=True`) y garantiza `lat_num`/`lon_num` numéricos sin NaN.
- `[ensamblaje.py:imprimir_reporte_geo]` Retorna siempre `None`; evita división por cero fijando la variable local `efectividad = 0.0` e imprimiendo `0.00%` en `stdout` cuando `n_procesados == 0`.
- `[insular.py:validar_registros_galapagos]` Mantiene aislamiento estricto respecto del pipeline continental; lanza `FileNotFoundError` si `df_insular is None` y no existe `INTERIM_INSULAR_EXCLUIDO`, exige mapa no vacío (`ValueError`), presencia de `CANTON_MAPA`/`DPA_DESCAN` y (para entradas no vacías) `latitud`/`longitud` (`KeyError`); ante `len(df_insular) == 0` retorna temprano antes de validar `latitud`/`longitud` preservando las 3 columnas de auditoría (y escribiendo el Parquet vacío si `ruta_salida is not None`); resuelve empates de borde priorizando coincidencia con el `canton` declarado antes de deduplicar por `_idx_insular`.
- `[insular.py:_exportar_referencia_galapagos_parquet]` Descarta `geometry` y exporta Parquet estándar (`pyarrow`, compresión `snappy`) legible directamente con `pd.read_parquet()`.
- `[insular.py:construir_resumen_galapagos]` Mantiene `incluido_en_base_continental = False` para no alterar las 3 ecuaciones de balance continental y devuelve `{}` si no hay datos ni archivos de respaldo disponibles.

## Side Effects
- `[cartografia.py:_leer_y_proyectar_shapefile]` Lee el shapefile cantonal desde disco mediante `gpd.read_file()` (`ARCHIVO_SHAPEFILE_CANTONES` por defecto).
- `[cartografia.py:reparar_codificacion_shapefile]` `[cartografia.py:homologar_zonas_no_delimitadas_shp]` `[cartografia.py:cargar_mapa_cantonal]` `[cartografia.py:cargar_mapa_galapagos]` Escriben tablas de auditoría y diagnósticos cartográficos en `stdout`.
- `[geometrias.py:crear_geodataframe_puntos]` `[geometrias.py:corregir_jurisdiccion_por_ubicacion]` `[geometrias.py:auditar_punto_en_poligono]` `[geometrias.py:separar_por_formato]` Imprimen en `stdout` métricas de conversión, listados de correcciones Point-in-Polygon (Reglas 1 y 2) y desglose del limbo (cuerpos de agua vs. linderos intercantonales).
- `[reparacion.py:reparar_coordenadas_corruptas]` `[reparacion.py:imprimir_detalle_no_reparados]` Imprimen en `stdout` el progreso de rescate por escenario y la tabla de exclusión de registros irrecuperables.
- `[ensamblaje.py:guardar_artefactos_geo]` Crea directorios padre (`mkdir(parents=True, exist_ok=True)`), escribe en disco `data/interim/geo_correctos.parquet` (`INTERIM_GEO_CORRECTOS`) y `data/processed/homi_georreferenciado.parquet` (`PROCESSED_DIR`), inspecciona tamaños con `stat()` e imprime progreso, rutas, tamaños en KB y conteos en `stdout`.
- `[ensamblaje.py:ensamblar_base_final]` `[ensamblaje.py:imprimir_reporte_geo]` Imprimen en `stdout` el detalle por subconjunto ensamblado y el reporte final de efectividad de la Fase 4.
- `[insular.py:validar_registros_galapagos]` Lee `INTERIM_INSULAR_EXCLUIDO` (`pd.read_parquet`) y el shapefile (`cargar_mapa_galapagos()`) cuando los argumentos son `None`, delega la escritura a `_exportar_referencia_galapagos_parquet` cuando `ruta_salida is not None` (por defecto `SALIDA_PARQUET_GALAPAGOS` = `data/processed/homi_galapagos_referencia.parquet`) e imprime resumen de conteos en `stdout`.
- `[insular.py:_exportar_referencia_galapagos_parquet]` Crea directorios padre, escribe el Parquet en `ruta_salida` e imprime la ruta escrita y el tamaño en KB en `stdout`.
- `[insular.py:construir_resumen_galapagos]` Lee condicionalmente `ruta_referencia` o `ruta_interim` desde disco vía `pd.read_parquet()` cuando `datos_galapagos` es `None`.
- `[insular.py:__main__]` Ejecuta `validar_registros_galapagos()` con valores por defecto (lecturas de disco + escritura de `SALIDA_PARQUET_GALAPAGOS`) e imprime `[OK] Validación insular completada (...)` en `stdout`.

## Verification
- Run: `python -m pytest tests/ -v`
- Targeted tests: `python -m pytest tests/test_reparar_coordenadas.py tests/test_galapagos.py -v`
