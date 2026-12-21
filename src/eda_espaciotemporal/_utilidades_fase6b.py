"""Utilidades privadas compartidas de la Fase 6B (modulos 6B.1..6B.4).

Contiene rutas deterministas para reportes, saneamiento ASCII de mensajes de consola
(Windows `cp1252`), escape de celdas Markdown, rutas temporales hermanas y promocion
atomica por archivo en dos fases. No modifica ningun modulo congelado de las Fases 1-6A.
"""

from __future__ import annotations

import os
import unicodedata
from collections.abc import Mapping, Sequence
from pathlib import Path

from src.ingesta.config import PROJECT_ROOT


def formatear_ruta_reporte(ruta: Path, *, project_root: Path = PROJECT_ROOT) -> str:
    """Devuelve la ruta POSIX relativa a `project_root` o `<externo>/<nombre>`."""
    try:
        relativa = Path(ruta).resolve().relative_to(Path(project_root).resolve())
    except ValueError:
        return f"<externo>/{Path(ruta).name}"
    return relativa.as_posix()


def a_ascii_seguro(texto: str) -> str:
    """Translitera diacriticos y reemplaza por `?` lo que no sea ASCII."""
    descompuesto = unicodedata.normalize("NFKD", texto)
    sin_diacriticos = "".join(ch for ch in descompuesto if unicodedata.category(ch) != "Mn")
    return sin_diacriticos.encode("ascii", errors="replace").decode("ascii")


def escapar_celda_markdown(texto: object) -> str:
    """Escapa `|` y normaliza saltos de linea para celdas GFM seguras."""
    limpio = str(texto).replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
    return limpio.replace("|", "\\|")


def ruta_temporal_hermana(destino: Path) -> Path:
    """Ruta temporal hermana `.<stem>.tmp.<pid><suffix>` en el mismo directorio."""
    destino = Path(destino)
    return destino.with_name(f".{destino.stem}.tmp.{os.getpid()}{destino.suffix}")


def promover_temporales_en_dos_fases(pares: Sequence[tuple[Path, Path]]) -> None:
    """Promueve cada `(temporal, destino)` con `os.replace()` (atomico por archivo).

    Todos los temporales deben existir antes de la llamada (fase 1 completa). Ante un
    `PermissionError` se propaga con la ruta exacta bloqueada. En `finally` se borra
    cualquier temporal que no haya sido promovido.
    """
    try:
        for temporal, destino in pares:
            try:
                os.replace(temporal, destino)
            except PermissionError as exc:
                raise PermissionError(
                    f"No se pudo promover el temporal a '{destino}': archivo bloqueado ({exc})"
                ) from exc
    finally:
        for temporal, _ in pares:
            try:
                Path(temporal).unlink(missing_ok=True)
            except OSError:
                pass


def calcular_consenso_quiebres(
    quiebres_por_config: Mapping[str, Sequence[int]], ventana: int = 1
) -> list[tuple[int, tuple[str, ...]]]:
    """Agrupa quiebres de varias configuraciones que coinciden dentro de `+-ventana` meses.

    Algoritmo determinista: ordena `(indice, config)`, abre un grupo con el primer indice
    y agrega quiebres cuyo indice difiere `<= ventana` del ancla del grupo. Devuelve
    `(indice_ancla, configuraciones_distintas_ordenadas)` solo para grupos con al menos
    dos configuraciones distintas.
    """
    eventos = sorted(
        (int(k), str(config)) for config, indices in quiebres_por_config.items() for k in indices
    )
    grupos: list[list[tuple[int, str]]] = []
    for evento in eventos:
        if grupos and evento[0] - grupos[-1][0][0] <= ventana:
            grupos[-1].append(evento)
        else:
            grupos.append([evento])
    consenso: list[tuple[int, tuple[str, ...]]] = []
    for grupo in grupos:
        configs = tuple(sorted({config for _, config in grupo}))
        if len(configs) >= 2:
            consenso.append((grupo[0][0], configs))
    return consenso
