"""Punto de entrada CLI de conveniencia para la Fase 6B.

Permite ejecutar la Fase 6B de forma simétrica con la Fase 6A:
    python -m src.eda_espaciotemporal.ejecutar_fase6b
delegando al orquestador oficial en
`src.eda_espaciotemporal.eda_multivariable.ejecutar_fase6b`.
"""

from __future__ import annotations

from src.eda_espaciotemporal.eda_multivariable.ejecutar_fase6b import (
    DEFAULT_REPORTE_MAESTRO_PATH,
    DEFAULT_REPORTS_EDA_DIR,
    NOMBRE_MANIFIESTO_JSON,
    ResultadoFase6B,
    ejecutar_fase6b,
    main,
    parsear_etapas,
)

__all__ = [
    "DEFAULT_REPORTE_MAESTRO_PATH",
    "DEFAULT_REPORTS_EDA_DIR",
    "NOMBRE_MANIFIESTO_JSON",
    "ResultadoFase6B",
    "ejecutar_fase6b",
    "main",
    "parsear_etapas",
]


if __name__ == "__main__":
    raise SystemExit(main())

