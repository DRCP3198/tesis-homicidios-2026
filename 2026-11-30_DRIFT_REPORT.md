# EGM Drift Report (2026-11-30)

> Estado: **Resuelto** — Todos los hallazgos detectados en la auditoría inicial (`2` Blocker, `5` Major, `9` Nit) fueron corregidos directamente en los archivos `EGM.md` recién creados sin modificar ningún archivo preexistente del repositorio.

## EGM.md

No drift detected.

## src/EGM.md

No drift detected.

## src/ingesta/EGM.md

No drift detected.

## src/limpieza/EGM.md

No drift detected. *(Resueltos: excepciones `FileNotFoundError` y efectos de escritura/`stdout` en ambos `__main__`, referencia `[__init__.py]` sin símbolo inexistente y rango exacto de pasos `3.1, 3.2, 3.3, 3.4, 3.6` en `filtros.py:__main__`.)*

## src/validacion_geo/EGM.md

No drift detected. *(Resueltos: retorno `None` de `imprimir_reporte_geo`, entrada CLI `insular.py:__main__`, inclusión de `_estandarizar_tipos_insulares` y `_exportar_referencia_galapagos_parquet` en `Interface`, atribución exacta de defaults/guardas/`stdout` en `insular.py`, `FileNotFoundError` y cortocircuito en entradas vacías de `validar_registros_galapagos`, eliminación condicional de `limpia_lat` y trazas `stdout` de `guardar_artefactos_geo`.)*

## src/exportacion/EGM.md

No drift detected. *(Resuelto: precisión de `crs=f"EPSG:{crs_epsg}"` con `CRS_OBJETIVO = 4326` como valor por defecto en `construir_geodataframe_final`.)*

## src/reportes/EGM.md

No drift detected. *(Resueltos: firma completa con 13 parámetros y retorno `-> ResumenAuditoriaPipeline` en `generar_auditoria_pipeline`, más valores por defecto de los dataclasses `HallazgoColumna`, `ReporteAuditoria` y `ReporteControl`.)*

## src/visualizacion/EGM.md

No drift detected. *(Resueltos: comportamiento exacto de `generar_mapa_diagnostico` cuando `mapa_cantones.crs is None` sin invocar `set_crs`, y validación `~(np.isnan(lon) | np.isnan(lat))` en `_preparar_eventos_para_ploteo`.)*

## src/utils/EGM.md

No drift detected. *(Resueltos: referencia `[__init__.py]` sin símbolo inexistente y atribución correcta de importaciones a `[texto.py]`.)*
