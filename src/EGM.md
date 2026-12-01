# src

## Overview
Directorio raíz del código fuente modular del pipeline científico de preprocesamiento de homicidios intencionales en Ecuador (`2010–2024`), implementando las **Fases 1 a 5** de la arquitectura de migración R → Python (Bloque I: Ingeniería y Calidad de Datos Espaciales). Agrupa siete subpaquetes cohesivos: configuración e ingesta, limpieza textual y filtrado, validación geoespacial continental e insular, exportación multiformato, reportes de auditoría, visualización cartográfica desatendida y utilidades puras transversales.

## Subdirectories & Boundaries
- `ingesta`: [./ingesta/EGM.md](./ingesta/EGM.md) — Fase 1: fuente única de verdad de rutas, parámetros y esquemas (`config.py`) e ingesta UTF-8 defensiva del CSV fuente con persistencia intermedia en Parquet (`cargar_datos.py`).
- `limpieza`: [./limpieza/EGM.md](./limpieza/EGM.md) — Fases 2 y 3: normalización textual de 13 columnas y homologación cantonal por `(provincia, canton)` (`normalizar_texto.py`), casteo/filtrado de `anio_hecho <= 2024` y separación continental vs. insular (`filtros.py`).
- `validacion_geo`: [./validacion_geo/EGM.md](./validacion_geo/EGM.md) — Fase 4 y trazabilidad insular paralela: cartografía WGS84 con reparación `Ð→N` e integración de ex-ZND (`cartografia.py`), auditoría Point-in-Polygon vectorizada (`geometrias.py`), reparación decimal en 4 escenarios (`reparacion.py`), ensamblaje Parquet (`ensamblaje.py`) y flujo aislado de Galápagos (`insular.py`).
- `exportacion`: [./exportacion/EGM.md](./exportacion/EGM.md) — Fase 5 (Pasos 5.1–5.4): selección de las 21 columnas definitivas con tipado estricto y exportación multiformato a CSV UTF-8, Parquet Snappy y OGC GeoPackage (`exportador.py`).
- `reportes`: [./reportes/EGM.md](./reportes/EGM.md) — Auditoría y trazabilidad (Fases 2, 3 y 5): verificación regex de caracteres especiales (`auditoria_caracteres.py`), cuadre contable de Fase 3 (`reporte_control.py`) y métricas integrales del pipeline en JSON/Markdown con sección insular (`metricas_pipeline.py`).
- `visualizacion`: [./visualizacion/EGM.md](./visualizacion/EGM.md) — Fase 5 (Pasos 5.6 y 5.6b): generación cartográfica estática desatendida (`Agg`, 300 DPI) de los mapas diagnósticos continental e insular de Galápagos (`mapa_diagnostico.py`).
- `utils`: [./utils/EGM.md](./utils/EGM.md) — Utilidades transversales puras de normalización ASCII y detección regex de caracteres especiales compartidas entre Fase 2 y Fase 4 (`texto.py`).
