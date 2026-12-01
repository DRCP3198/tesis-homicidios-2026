# tesis-homicidios-2026 Blueprint

## System Overview
Repositorio de ingeniería y calidad de datos espaciales para el proyecto de tesis *«Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador»* (referencia arquitectónica maestra: `Guia estructurada/927e8113-f390-4fbd-a8da-ad75b1b28308/arquitectura_migracion_r_python.md`).

Este Blueprint cubre el **alcance implementado y verificado en código correspondiente a las Fases 1 a 5** (Bloque I: migración R → Python 3.13): ingesta defensiva de texto desde CSV crudo, normalización ASCII y homologación toponímica cantonal, filtrado temporal (`<= 2024`) y separación continental vs. insular (Galápagos), validación geoespacial topológica (`EPSG:4326`) con reparación decimal en 4 escenarios y flujo paralelo aislado de Galápagos, exportación multiformato (CSV, Parquet Snappy, OGC GeoPackage), auditoría contable integral (JSON/Markdown) y generación cartográfica diagnóstica a 300 DPI. Las Fases 6 a 9 descritas en la guía arquitectónica (`eda_espaciotemporal`, `modelado`, `evaluacion`, `app`) corresponden a etapas planificadas aún no presentes en el árbol de código.

```mermaid
flowchart TD
    RAW["data/raw/base_homi_2010_2025.csv (solo lectura)"] --> F1["Fase 1: src/ingesta"]
    SHP["data/raw/cartografia/nxcantones.shp (solo lectura)"] --> F4["Fase 4: src/validacion_geo"]
    F1 -->|"data/interim/homi_renombrado.parquet"| F2["Fase 2: src/limpieza + src/utils"]
    F2 -->|"auditar_caracteres_especiales"| R2["src/reportes"]
    F2 -->|"data/interim/homi_normalizado.parquet"| F3["Fase 3: src/limpieza"]
    F3 -->|"imprimir_conteos"| R2
    F3 -->|"data/interim/homi_filtrado_2024.parquet"| F4
    F3 -->|"data/interim/homi_insular_excluido.parquet"| INS["Flujo Insular: src/validacion_geo/insular.py"]
    F4 -->|"data/interim/geo_correctos.parquet + data/processed/homi_georreferenciado.parquet"| F5E["Fase 5: src/exportacion"]
    F5E -->|"CSV + Parquet + GPKG en data/processed/"| F5R["Fase 5: src/reportes/metricas_pipeline.py"]
    F5E --> F5V["Fase 5: src/visualizacion/mapa_diagnostico.py"]
    INS -->|"data/processed/homi_galapagos_referencia.parquet"| F5R
    INS --> F5V
    F5R --> REP["reports/auditoria_pipeline.json y .md"]
    F5V --> FIG["reports/figuras/mapa_diagnostico_continental.png y _galapagos.png"]
```

## Local Interface & Invariants

### Interface
- `[main.py:main]` Función principal sin parámetros que orquesta secuencialmente las Fases 1 a 5 del pipeline de preprocesamiento de homicidios y retorna `None`.
- `[main.py:ejecutar_exportacion_final]` Función pública que orquesta la Fase 5 (etiquetado final de 21 columnas, exportación multiformato, trazabilidad opcional de Galápagos, auditoría integral y mapas diagnósticos). Recibe 13 parámetros opcionales con valor por defecto `None` (`df_georreferenciado`, `mapa_cantones`, `df_insular`, `mapa_galapagos`, `n_brutos_iniciales`, `n_excluidos_temporal`, `n_excluidos_insular`, `n_universo_filtrado`, `n_geo_correctos`, `n_rescatados_algoritmo`, `n_limbo_retenidos`, `n_descartados_irreversibles`, `detalle_escenarios`) y retorna `tuple[pd.DataFrame, ResumenAuditoriaPipeline]`.
- `[main.py:__name__]` Punto de entrada CLI del script (`if __name__ == "__main__": main()`), ejecutable vía `python main.py` sin argumentos ni flags de línea de comandos.

### Local Invariants
- `[main.py:main]` Impone el orden secuencial estricto de dependencias entre fases: Fase 1 (`cargar_homicidios_raw`) → Fase 2 (`normalizar_todas_columnas`) → Fase 3 (`convertir_anio_a_entero` → `filtrar_anio` → `excluir_galapagos`) → Fase 4 (`crear_geodataframe_puntos` → `auditar_punto_en_poligono` → `separar_por_formato` → `reparar_coordenadas_corruptas` → `ensamblar_base_final`) → Fase 5 (`ejecutar_exportacion_final`).
- `[main.py:df_entrada_fase3]` Preserva instantáneas inmutables con `.copy()` (`df_entrada_fase3`, `df_post_conversion`, `df_post_filtro_anio`) antes de reasignar `df` en Fase 3 para garantizar la consistencia contable enviada a `imprimir_conteos` y a la auditoría de Fase 5.
- `[main.py:n_reparados_total]` Calcula el total rescatado exactamente como `sum(len(d) for d in [esc1, esc2, esc3, esc4])` y lo agrupa en `[main.py:detalle_escenarios]` bajo las cuatro claves fijas `escenario_1_positivo_entero`, `escenario_2_positivo_cero`, `escenario_3_negativo_entero` y `escenario_4_negativo_cero`.
- `[main.py:main]` Calcula las variables de balance transferidas a `ejecutar_exportacion_final` mediante fórmulas explícitas (`n_brutos_iniciales = len(df_entrada_fase3)`, `n_excluidos_temporal = len(df_entrada_fase3) - len(df_post_filtro_anio)`, `n_excluidos_insular = len(df_insular)`, `n_universo_filtrado = len(df_continental)`, `n_geo_correctos = len(geo_correctos)`, `n_rescatados_algoritmo = n_reparados_total`, `n_limbo_retenidos = len(limbo_formato_correcto)`, `n_descartados_irreversibles = len(df_continental) - len(df_georreferenciado)`).
- `[main.py:ejecutar_exportacion_final]` Implementa carga perezosa (*fallback*) determinista: si `df_georreferenciado is None`, lee `PROCESSED_GEORREFERENCIADO` vía `pd.read_parquet`; si `mapa_cantones is None`, carga la cartografía con `cargar_mapa_cantonal()`.
- `[main.py:ejecutar_exportacion_final]` Aísla la trazabilidad de Galápagos: `trazabilidad_galapagos` permanece en `None` salvo que `df_insular` esté provisto o exista `INTERIM_INSULAR_EXCLUIDO` en disco; si `df_insular is not None` y `mapa_galapagos is None`, invoca `cargar_mapa_galapagos()`; los registros insulares nunca se mezclan en `df_etiquetado`.

### Local Side Effects
- `[main.py:main]` Lee insumos en `data/raw/` (vía `cargar_homicidios_raw` y `cargar_mapa_cantonal`), escribe artefactos intermedios y procesados en `data/interim/` y `data/processed/` (vía `guardar_intermedio_renombrado`, `guardar_intermedio_normalizado`, `guardar_insular`, `guardar_intermedio_filtrado`, `guardar_artefactos_geo`) y emite reportes en `stdout`.
- `[main.py:ejecutar_exportacion_final]` Lee condicionalmente `[main.py:PROCESSED_GEORREFERENCIADO]` e `[main.py:INTERIM_INSULAR_EXCLUIDO]`, delega la escritura de exportaciones finales, reportes en `reports/` y mapas PNG en `reports/figuras/`, y condicionalmente escribe `[main.py:SALIDA_PARQUET_GALAPAGOS]` y `[main.py:SALIDA_MAPA_GALAPAGOS]`, además de imprimir encabezados y resultados en `stdout`.

## Subdirectories & System Boundaries
- `src`: [./src/EGM.md](./src/EGM.md) — Índice intermedio del código fuente modular de las Fases 1 a 5:
  - `src/ingesta`: [./src/ingesta/EGM.md](./src/ingesta/EGM.md) — Fase 1: configuración centralizada (`config.py`) e ingesta UTF-8 defensiva desde CSV (`cargar_datos.py`).
  - `src/limpieza`: [./src/limpieza/EGM.md](./src/limpieza/EGM.md) — Fases 2 y 3: normalización textual y homologación cantonal (`normalizar_texto.py`) más filtrado temporal e insular (`filtros.py`).
  - `src/validacion_geo`: [./src/validacion_geo/EGM.md](./src/validacion_geo/EGM.md) — Fase 4: cartografía WGS84 e integración ex-ZND (`cartografia.py`), auditoría Point-in-Polygon (`geometrias.py`), reparación en 4 escenarios (`reparacion.py`), ensamblaje Parquet (`ensamblaje.py`) y flujo paralelo de Galápagos (`insular.py`).
  - `src/exportacion`: [./src/exportacion/EGM.md](./src/exportacion/EGM.md) — Fase 5 (Pasos 5.1–5.4): estandarización de las 21 columnas con tipado estricto y exportación CSV, Parquet Snappy y OGC GeoPackage (`exportador.py`).
  - `src/reportes`: [./src/reportes/EGM.md](./src/reportes/EGM.md) — Fases 2, 3 y 5: auditoría regex de caracteres (`auditoria_caracteres.py`), control contable de Fase 3 (`reporte_control.py`) y métricas integrales JSON/Markdown (`metricas_pipeline.py`).
  - `src/visualizacion`: [./src/visualizacion/EGM.md](./src/visualizacion/EGM.md) — Fase 5 (Pasos 5.6 y 5.6b): generación cartográfica desatendida (`Agg`, 300 DPI) continental e insular (`mapa_diagnostico.py`).
  - `src/utils`: [./src/utils/EGM.md](./src/utils/EGM.md) — Utilidades puras transversales de normalización textual ASCII y detección regex (`texto.py`).

## Global Invariants
- **Inmutabilidad de insumos brutos (`[config.py:RAW_DIR]`)**: ningún módulo escribe ni modifica archivos en `data/raw/`; todas las salidas se materializan en `data/interim/`, `data/processed/` o `reports/`.
- **Ingesta textual sin coerción temprana (`[cargar_datos.py:cargar_homicidios_raw]`)**: el CSV fuente se lee íntegramente con `dtype=str` para preservar cadenas de coordenadas corruptas sin punto decimal hasta la Fase 4.
- **Unicidad de rutas y esquemas (`[config.py:PROJECT_ROOT]`, `[config.py:COLUMNAS_FINALES_21]`)**: toda ruta y esquema de 21 columnas se centraliza en `src/ingesta/config.py`, asumiendo su posición fija a 3 niveles de la raíz.
- **Estándar geoespacial único (`[config.py:CRS_OBJETIVO]`, `[geometrias.py:crear_geodataframe_puntos]`, `[exportador.py:construir_geodataframe_final]`)**: toda geometría puntual y poligonal opera en `EPSG:4326` (WGS84) con orden cartesiano estricto `(X=longitud, Y=latitud)` y polígonos reparados mediante `make_valid()`.
- **Integridad de conservación contable (`[reporte_control.py:imprimir_conteos]`, `[metricas_pipeline.py:calcular_metricas_pipeline]`)**: se verifican simultáneamente las tres ecuaciones de balance entre registros brutos iniciales, universo continental filtrado (`anio_hecho <= 2024`, sin Galápagos), desglose geoespacial de Fase 4 y dataset final exportado.
- **Aislamiento estricto continental vs. insular (`[filtros.py:excluir_galapagos]`, `[cartografia.py:cargar_mapa_galapagos]`, `[insular.py:validar_registros_galapagos]`, `[insular.py:construir_resumen_galapagos]`)**: los registros de Galápagos se validan, exportan y mapean en un flujo paralelo (`incluido_en_base_continental = False`) sin mezclarse en `homi_final.parquet` ni alterar las 3 ecuaciones contables continentales.
- **Determinismo e inmutabilidad visual (`[mapa_diagnostico.py:matplotlib.use("Agg")]`, `[mapa_diagnostico.py:_preparar_eventos_para_ploteo]`)**: la visualización opera sin ventanas GUI bloqueantes (`Agg`), copia coordenadas antes de aplicar micro-jitter con semilla fija (`42`) y cierra cada figura con `plt.close(fig)`.

## Global Side Effects
- **Lecturas en disco (`data/raw/`)**: `base_homi_2010_2025.csv` y `cartografia/nxcantones.shp` (`[cargar_datos.py:cargar_homicidios_raw]`, `[cartografia.py:_leer_y_proyectar_shapefile]`).
- **Escrituras intermedias en disco (`data/interim/`)**: `homi_renombrado.parquet`, `homi_normalizado.parquet`, `homi_filtrado_2024.parquet`, `homi_insular_excluido.parquet` y `geo_correctos.parquet` (`[cargar_datos.py:guardar_intermedio_renombrado]`, `[normalizar_texto.py:guardar_intermedio_normalizado]`, `[filtros.py:guardar_intermedio_filtrado]`, `[filtros.py:guardar_insular]`, `[ensamblaje.py:guardar_artefactos_geo]`).
- **Escrituras finales en disco (`data/processed/`)**: `homi_georreferenciado.parquet`, `homi_Final_Continental_Etiquetado.csv`, `homi_final.parquet`, `homi_final.gpkg` y `homi_galapagos_referencia.parquet` (`[ensamblaje.py:guardar_artefactos_geo]`, `[exportador.py:exportar_todos_formatos]`, `[insular.py:_exportar_referencia_galapagos_parquet]`).
- **Escrituras de auditoría y cartografía (`reports/`)**: `auditoria_pipeline.json`, `auditoria_pipeline.md`, `figuras/mapa_diagnostico_continental.png` y `figuras/mapa_diagnostico_galapagos.png` (`[metricas_pipeline.py:exportar_reporte_json]`, `[metricas_pipeline.py:exportar_reporte_markdown]`, `[mapa_diagnostico.py:generar_mapa_diagnostico]`, `[mapa_diagnostico.py:generar_mapa_galapagos]`).
- **Estado global de proceso y consola**: importar `src.visualizacion.mapa_diagnostico` fija globalmente el backend de Matplotlib a `"Agg"` (`[mapa_diagnostico.py:matplotlib.use("Agg")]`); la ejecución del pipeline emite reportes estructurados por `stdout` y no realiza llamadas de red ni operaciones sobre bases de datos externas.

## System Verification
- Run: `python -m pytest tests/ -v`
