# src/utils

## Overview
Paquete transversal de utilidades puras para limpieza y validación textual compartidas entre múltiples fases del pipeline —en particular la Fase 2 (`src/limpieza`) sobre la base tabular de homicidios y la Fase 4 (`src/validacion_geo`) sobre atributos toponímicos del shapefile cartográfico— replicando la semántica R de `iconv(str_to_upper(str_trim(x)), to = "ASCII//TRANSLIT")` y `grepl("[áéíóúÁÉÍÓÚñÑüÜ]", x)`.

## Interface
- `[__init__.py]` — Marcador de paquete (solo comentario) para utilidades transversales, sin re-exportaciones.
- `[texto.py:normalizar_texto]` — `normalizar_texto(texto: str) -> str`: normaliza una cadena escalar aplicando `strip()`, `upper()` y `unidecode()`.
- `[texto.py:normalizar_columna]` — `normalizar_columna(serie: pd.Series) -> pd.Series`: aplica `normalizar_texto` a cada valor no nulo de una Serie de pandas.
- `[texto.py:PATRON_CARACTERES_ESPECIALES]` — Constante `str` (`r"[áéíóúÁÉÍÓÚñÑüÜ]"`) usada para detectar tildes, eñes y diéresis residuales.
- `[texto.py:contiene_caracteres_especiales]` — `contiene_caracteres_especiales(texto: str) -> bool`: verifica mediante `re.search` si una cadena contiene caracteres definidos en `PATRON_CARACTERES_ESPECIALES`.

## Invariants
- `[texto.py:normalizar_texto]` — Ejecuta estrictamente el orden `strip() -> upper() -> unidecode()`; preserva espacios internos y retorna el valor original sin lanzar excepciones cuando `not isinstance(texto, str)` (`None`, `NaN`, numéricos).
- `[texto.py:normalizar_columna]` — Invoca `serie.map(normalizar_texto, na_action="ignore")`, garantizando preservación de valores faltantes (`NaN`/`None`) sin mutar la `pd.Series` de entrada.
- `[texto.py:contiene_caracteres_especiales]` — Retorna `False` para cualquier entrada no-`str` y evalúa únicamente el patrón `[texto.py:PATRON_CARACTERES_ESPECIALES]`.
- `[texto.py]` — El módulo no depende de ningún otro paquete interno de `src/` (solo `re`, `pandas` y `unidecode`), manteniendo un límite libre de ciclos de importación.

## Side Effects
- `[texto.py:normalizar_texto]` — Ninguno; función pura sin I/O, sin impresión a consola ni mutación de estado.
- `[texto.py:normalizar_columna]` — Ninguno; retorna una nueva `pd.Series` sin modificar la Serie original ni acceder a disco/red.
- `[texto.py:contiene_caracteres_especiales]` — Ninguno; evaluación regex pura de solo lectura.

## Verification
- Run: `python -m pytest tests/ -v`
