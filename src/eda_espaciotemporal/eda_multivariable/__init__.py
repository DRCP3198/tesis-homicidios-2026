"""Subpaquete de Análisis Exploratorio Multivariable (Fase 6B).

Organiza de forma modular y reproducible las etapas de la Fase 6B
consumiendo en modo estrictamente de solo lectura los artefactos
verificados de la Fase 6A (`data/processed/fase6a/`) y Fase 5
(`data/processed/homi_final.parquet`).
"""

from __future__ import annotations

from src.eda_espaciotemporal.eda_multivariable.contratos_eda import (
    DEFAULT_FIGURAS_FASE6B_DIR,
    DEFAULT_REPORTE_ETAPA1_PATH,
    DEFAULT_TABLAS_FASE6B_DIR,
    ORDEN_REGIMENES,
    TOTAL_HOMICIDIOS_ESPERADOS,
    DatasetFase6B,
    asignar_regimen_temporal,
    cargar_homi_final,
    cargar_insumos_fase6b,
    cargar_panel_nacional,
    cargar_panel_provincial,
    cargar_poblacion_cantonal,
    cargar_tasas_cantonal_anual,
    cargar_tasas_cantonal_mensual,
    cargar_unidades_cantonales,
)

__all__ = [
    "DEFAULT_FIGURAS_FASE6B_DIR",
    "DEFAULT_REPORTE_ETAPA1_PATH",
    "DEFAULT_TABLAS_FASE6B_DIR",
    "ORDEN_REGIMENES",
    "TOTAL_HOMICIDIOS_ESPERADOS",
    "DatasetFase6B",
    "asignar_regimen_temporal",
    "cargar_homi_final",
    "cargar_insumos_fase6b",
    "cargar_panel_nacional",
    "cargar_panel_provincial",
    "cargar_poblacion_cantonal",
    "cargar_tasas_cantonal_anual",
    "cargar_tasas_cantonal_mensual",
    "cargar_unidades_cantonales",
]

