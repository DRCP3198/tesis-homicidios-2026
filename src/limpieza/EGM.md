# src/limpieza

## Overview
Paquete responsable de las **Fases 2 y 3** del pipeline de procesamiento de homicidios (migración R → Python). En la Fase 2 (`normalizar_texto.py`) estandariza a mayúsculas ASCII sin espacios extremos las 13 columnas textuales configuradas en `src.ingesta.config` y homologa variantes toponímicas de cantones desambiguando por `(provincia, canton)` para empatar con la cartografía oficial del INEC. En la Fase 3 (`filtros.py`) convierte `anio_hecho` a entero nulable `Int64`, aplica el corte temporal hasta `ANIO_MAXIMO` (2024) y separa los registros continentales de los insulares (Galápagos) preservando estos últimos en un Parquet dedicado para trazabilidad.

## Interface
- `[__init__.py]` — Marcador de paquete (solo comentario) para las Fases 2 y 3, sin re-exportaciones.
- `[normalizar_texto.py:homologar_cantones_por_provincia]` — `homologar_cantones_por_provincia(df: pd.DataFrame) -> pd.DataFrame`: corrige variantes y errores de tipeo en `canton` según `MAPEO_HOMOLOGACION_CANTONES` indexado por `(provincia, canton)` y reporta muestras y conteos `Ñ→N` (`RUMINAHUI`, `LOGRONO`).
- `[normalizar_texto.py:normalizar_todas_columnas]` — `normalizar_todas_columnas(df: pd.DataFrame) -> pd.DataFrame`: aplica `src.utils.texto.normalizar_columna` sobre las 13 columnas de `COLUMNAS_TEXTO_NORMALIZAR` y ejecuta `homologar_cantones_por_provincia(df)`.
- `[normalizar_texto.py:guardar_intermedio_normalizado]` — `guardar_intermedio_normalizado(df: pd.DataFrame) -> None`: escribe `INTERIM_NORMALIZADO` (`data/interim/homi_normalizado.parquet`) con `index=False` y `engine="pyarrow"`.
- `[normalizar_texto.py:cargar_intermedio_normalizado]` — `cargar_intermedio_normalizado() -> pd.DataFrame`: lee el Parquet de Fase 2 desde `INTERIM_NORMALIZADO`.
- `[normalizar_texto.py:__main__]` — Ejecución directa (`python -m src.limpieza.normalizar_texto`) desde `INTERIM_RENOMBRADO` hacia `INTERIM_NORMALIZADO`.
- `[filtros.py:convertir_anio_a_entero]` — `convertir_anio_a_entero(df: pd.DataFrame) -> pd.DataFrame`: Paso 3.1; convierte `anio_hecho` mediante `pd.to_numeric(..., errors="coerce")`, elimina filas con `NaN` en `anio_hecho` y castea a `"Int64"`.
- `[filtros.py:filtrar_anio]` — `filtrar_anio(df: pd.DataFrame, hasta: int | None = None) -> pd.DataFrame`: Paso 3.2; filtra `anio_hecho <= anio_limite` (usando `ANIO_MAXIMO` si `hasta is None`).
- `[filtros.py:excluir_galapagos]` — `excluir_galapagos(df: pd.DataFrame, cantones_insular: list[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]`: Pasos 3.3 y 3.4; retorna `(df_continental, df_insular)` excluyendo `CANTONES_GALAPAGOS` por defecto.
- `[filtros.py:guardar_intermedio_filtrado]` — `guardar_intermedio_filtrado(df: pd.DataFrame) -> None`: Paso 3.6; persiste el DataFrame continental en `INTERIM_FILTRADO` (`data/interim/homi_filtrado_2024.parquet`).
- `[filtros.py:guardar_insular]` — `guardar_insular(df_insular: pd.DataFrame) -> None`: Paso 3.4; persiste el subconjunto insular en `data/interim/homi_insular_excluido.parquet`.
- `[filtros.py:cargar_intermedio_filtrado]` — `cargar_intermedio_filtrado() -> pd.DataFrame`: lee el Parquet de Fase 3 desde `INTERIM_FILTRADO`.
- `[filtros.py:__main__]` — Ejecución directa (`python -m src.limpieza.filtros`) desde `INTERIM_NORMALIZADO` ejecutando los Pasos 3.1, 3.2, 3.3, 3.4 y 3.6 (el Paso 3.5 reside en `src/reportes/reporte_control.py`).
- Dependencias de contratos hermanos: [src/utils](../utils/EGM.md) (`normalizar_columna`) y [src/ingesta](../ingesta/EGM.md) (`config.py`).

## Invariants
- `[normalizar_texto.py:normalizar_todas_columnas]` — Valida previamente que las 13 columnas de `COLUMNAS_TEXTO_NORMALIZAR` existan en `df.columns`; si falta alguna lanza `KeyError` antes de transformar.
- `[normalizar_texto.py:homologar_cantones_por_provincia]` — Requiere que `"provincia"` y `"canton"` estén previamente normalizadas en mayúsculas ASCII; si alguna de las dos columnas no existe retorna `df` sin cambios. Toda regla se evalúa por par `(provincia, canton)` para evitar colisiones interprovinciales (p. ej. `("COTOPAXI", "SAN MIGUEL DE SALCEDO") -> "SALCEDO"` frente a `("BOLIVAR", "SAN MIGUEL DE SALCEDO") -> "SAN MIGUEL"`).
- `[filtros.py:convertir_anio_a_entero]` — Exige la columna `"anio_hecho"` (`KeyError` si falta), opera sobre `df.copy()` para no mutar el DataFrame de entrada, descarta valores no numéricos convertidos a `NaN` y garantiza tipo de salida `"Int64"`.
- `[filtros.py:filtrar_anio]` — Exige `"anio_hecho"` (`KeyError`) y verifica `pd.api.types.is_numeric_dtype(df["anio_hecho"])` (`ValueError` en caso contrario); debe invocarse siempre después de `convertir_anio_a_entero()`.
- `[filtros.py:excluir_galapagos]` — Exige `"canton"` (`KeyError`), asume valores ya normalizados en mayúsculas compatibles con `CANTONES_GALAPAGOS` y devuelve dos copias disjuntas `(df_continental, df_insular)` tales que `len(df_continental) + len(df_insular) == len(df)`.
- `[normalizar_texto.py:cargar_intermedio_normalizado]`, `[normalizar_texto.py:__main__]`, `[filtros.py:cargar_intermedio_filtrado]` y `[filtros.py:__main__]` — Aplican fallo rápido lanzando `FileNotFoundError` si el Parquet intermedio requerido no existe (`INTERIM_NORMALIZADO`, `INTERIM_RENOMBRADO`, `INTERIM_FILTRADO` e `INTERIM_NORMALIZADO`, respectivamente).
- `[filtros.py:guardar_insular]` — Construye la ruta de salida como `INTERIM_FILTRADO.parent / "homi_insular_excluido.parquet"`, coincidente con `INTERIM_INSULAR_EXCLUIDO` en `src.ingesta.config`.

## Side Effects
- `[normalizar_texto.py:normalizar_todas_columnas]` — Muta in-place las 13 columnas listadas en `COLUMNAS_TEXTO_NORMALIZAR` del DataFrame recibido (`df[columna] = ...`).
- `[normalizar_texto.py:homologar_cantones_por_provincia]` — Muta in-place la columna `"canton"` en `df` mediante `df.loc[mascara, "canton"] = canton_oficial`.
- `[normalizar_texto.py:guardar_intermedio_normalizado]` — Crea el directorio padre (`mkdir(parents=True, exist_ok=True)`) y escribe `data/interim/homi_normalizado.parquet` en disco.
- `[filtros.py:guardar_intermedio_filtrado]` — Crea el directorio padre y escribe `data/interim/homi_filtrado_2024.parquet` en disco.
- `[filtros.py:guardar_insular]` — Crea el directorio padre y escribe `data/interim/homi_insular_excluido.parquet` en disco.
- `[normalizar_texto.py:cargar_intermedio_normalizado]` y `[filtros.py:cargar_intermedio_filtrado]` — Realizan lecturas de archivos Parquet en `data/interim/` vía `pyarrow`.
- `[normalizar_texto.py:__main__]` y `[filtros.py:__main__]` — Leen el Parquet de entrada (`INTERIM_RENOMBRADO` / `INTERIM_NORMALIZADO`), escriben transitivamente los Parquet de salida (`INTERIM_NORMALIZADO`; `homi_insular_excluido.parquet` e `INTERIM_FILTRADO`) e imprimen encabezados y mensajes de finalización directamente en `stdout`.
- `[normalizar_texto.py:normalizar_todas_columnas]`, `[normalizar_texto.py:homologar_cantones_por_provincia]`, `[normalizar_texto.py:guardar_intermedio_normalizado]`, `[filtros.py:convertir_anio_a_entero]`, `[filtros.py:filtrar_anio]`, `[filtros.py:excluir_galapagos]`, `[filtros.py:guardar_intermedio_filtrado]` y `[filtros.py:guardar_insular]` — Imprimen reportes de progreso, conteos de auditoría, muestras de registros y tamaños de archivo a `stdout`.

## Verification
- Run: `python -m pytest tests/ -v`
