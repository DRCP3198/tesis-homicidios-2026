"""Etapa 1 de la Fase 6B: Análisis descriptivo y estadístico univariable.

Opera estrictamente en modo de solo lectura sobre los artefactos verificados
de la Fase 6A (`data/processed/fase6a/`) y la Fase 5 (`homi_final.parquet`),
manteniendo las tres escalas geográficas completamente separadas:
  - Nacional: `panel_nacional_mensual.parquet` (180 observaciones mensuales)
  - Provincial: `panel_provincial_mensual.parquet` (23 provincias × 180 meses)
  - Cantonal: `tasas_homicidios_cantonal_mensual.parquet` (218 × 180) y
              `tasas_homicidios_cantonal_anual.parquet` (218 × 15)

No elimina atípicos, no transforma los datos fuente, no replica variables
macroeconómicas en cantones y no ejecuta análisis multivariables ni modelos
predictivos (reservados para etapas posteriores).
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

from src.eda_espaciotemporal.eda_multivariable.contratos_eda import (  # noqa: E402
    DEFAULT_FIGURAS_FASE6B_DIR,
    DEFAULT_REPORTE_ETAPA1_PATH,
    DEFAULT_TABLAS_FASE6B_DIR,
    ETIQUETAS_REGIMENES,
    ORDEN_REGIMENES,
    DatasetFase6B,
    asignar_regimen_temporal,
    cargar_insumos_fase6b,
    escribir_csv_atomico,
    escribir_json_atomico,
    escribir_texto_atomico,
)

# ---------------------------------------------------------------------------
# Selección explícita de columnas numéricas por escala (sin mezclar escalas)
# ---------------------------------------------------------------------------

COLUMNAS_NUM_NACIONAL: tuple[str, ...] = (
    "homicidios_continental",
    "poblacion_continental",
    "tasa_mensual_no_anualizada_100k",
    "poblacion_nacional_221",
    "ipc_general",
    "ipc_general_var_mensual_pct",
    "ipc_general_var_anual_pct",
    "ipc_alimentos",
    "ipc_alimentos_var_mensual_pct",
    "ipc_alimentos_var_anual_pct",
    "empleo_privado",
    "empleo_publico",
    "empleo_domestico",
    "empleo_ssc",
    "empleo_registrado_total",
    "empleo_formal_sin_ssc",
    "razon_empleo_formal_sin_ssc_poblacion_nac",
    "empleo_joven_18_29",
    "empleo_joven_18_29_sin_ssc",
    "participacion_empleo_joven_sin_ssc_pct",
    "salario_promedio_nominal",
    "salario_promedio_real",
    "masa_salarial_nominal",
    "masa_salarial_real",
)

COLUMNAS_NUM_PROVINCIAL: tuple[str, ...] = (
    "homicidios",
    "poblacion",
    "tasa_mensual_no_anualizada_100k",
    "empleo_formal_privado_publico",
    "empleo_privado",
    "empleo_publico",
    "razon_empleo_formal_priv_pub_poblacion",
    "participacion_empleo_privado_pct",
)

COLUMNAS_NUM_CANTONAL_MENSUAL: tuple[str, ...] = (
    "homicidios",
    "poblacion",
    "tasa_mensual_no_anualizada_100k",
)

COLUMNAS_NUM_CANTONAL_ANUAL: tuple[str, ...] = (
    "homicidios",
    "poblacion",
    "tasa_anual_100k",
)

COLUMNAS_ATIPICOS_NACIONAL: tuple[str, ...] = (
    "homicidios_continental",
    "tasa_mensual_no_anualizada_100k",
    "ipc_general_var_mensual_pct",
    "ipc_general_var_anual_pct",
    "ipc_alimentos_var_anual_pct",
    "razon_empleo_formal_sin_ssc_poblacion_nac",
    "participacion_empleo_joven_sin_ssc_pct",
    "salario_promedio_real",
)

COLUMNAS_ATIPICOS_PROVINCIAL: tuple[str, ...] = (
    "homicidios",
    "tasa_mensual_no_anualizada_100k",
    "razon_empleo_formal_priv_pub_poblacion",
    "participacion_empleo_privado_pct",
)

COLUMNAS_ATIPICOS_CANTONAL_MENSUAL: tuple[str, ...] = (
    "homicidios",
    "tasa_mensual_no_anualizada_100k",
    "poblacion",
)

COLUMNAS_ATIPICOS_CANTONAL_ANUAL: tuple[str, ...] = (
    "homicidios",
    "tasa_anual_100k",
    "poblacion",
)

COLUMNAS_CRIMINOLOGICAS_CAT: tuple[str, ...] = (
    "tipo_delito",
    "tipo_arma",
    "zona_tipo",
    "lugar_especifico",
    "motivacion_detalle",
    "causa_especifica",
    "sexo_victima",
    "nacionalidad_victima",
    "dia_semana",
)

FACTOR_CONSISTENCIA_MAD: float = 0.6744897501960817  # Phi^-1(0.75)


@dataclass(frozen=True)
class ResultadoEtapa1:
    """Agrupa todas las tablas, figuras y metadatos generados en la Etapa 1."""

    tablas: dict[str, pd.DataFrame]
    figuras: dict[str, Path]
    reporte_path: Path
    metadatos_validacion: dict[str, Any]
    resumen_gini: dict[str, float]
    cantones_cero_historico: list[dict[str, str]]


# ---------------------------------------------------------------------------
# 1. Estadísticas descriptivas univariables completas
# ---------------------------------------------------------------------------


def calcular_estadisticas_univariables(
    df: pd.DataFrame,
    columnas: Sequence[str],
    *,
    escala: str,
) -> pd.DataFrame:
    """Calcula batería completa de estadísticos descriptivos univariables.

    Incluye tendencia central (media, mediana, moda), dispersión (DE, varianza,
    mínimo, Q1, Q3, máximo, IQR, CV), forma (asimetría, curtosis), cuantiles
    superiores (P90, P95, P99) y porcentaje de ceros.

    Nota metodológica sobre la moda:
        Si una variable continua no repite ningún valor (`nunique == n`), se
        reporta `moda = NaN` y `nota_moda = "sin_repeticion"` en lugar de
        escoger arbitrariamente el mínimo muestral.
    """
    filas: list[dict[str, Any]] = []
    for col in columnas:
        if col not in df.columns:
            raise KeyError(f"[{escala}] Columna inexistente: '{col}'")
        serie = df[col]
        n_total = int(len(serie))
        n_nulos = int(serie.isna().sum())
        vals = pd.to_numeric(serie.dropna(), errors="raise").astype(float)
        n_validos = int(len(vals))

        if n_validos == 0:
            filas.append(
                {
                    "escala": escala,
                    "variable": col,
                    "n_total": n_total,
                    "n_validos": 0,
                    "n_nulos": n_nulos,
                    "pct_nulos": round(100.0 * n_nulos / n_total, 4) if n_total else 0.0,
                }
            )
            continue

        media = float(vals.mean())
        mediana = float(vals.median())
        desv_std = float(vals.std(ddof=1)) if n_validos > 1 else 0.0
        varianza = float(vals.var(ddof=1)) if n_validos > 1 else 0.0
        minimo = float(vals.min())
        q25 = float(vals.quantile(0.25))
        q75 = float(vals.quantile(0.75))
        maximo = float(vals.max())
        iqr = q75 - q25
        cv = (desv_std / abs(media)) if media != 0.0 else float("nan")
        asimetria = float(vals.skew()) if n_validos > 2 else float("nan")
        curtosis = float(vals.kurt()) if n_validos > 3 else float("nan")
        p90 = float(vals.quantile(0.90))
        p95 = float(vals.quantile(0.95))
        p99 = float(vals.quantile(0.99))
        n_ceros = int((vals == 0.0).sum())
        pct_ceros = 100.0 * n_ceros / n_validos

        # Cálculo riguroso de la moda
        conteos = vals.value_counts()
        freq_max = int(conteos.iloc[0])
        if freq_max <= 1:
            moda = float("nan")
            n_modas = 0
            nota_moda = "sin_repeticion"
        else:
            modas = sorted(conteos[conteos == freq_max].index.tolist())
            moda = float(modas[0])
            n_modas = len(modas)
            nota_moda = "unica" if n_modas == 1 else f"multimodal({n_modas})"

        filas.append(
            {
                "escala": escala,
                "variable": col,
                "n_total": n_total,
                "n_validos": n_validos,
                "n_nulos": n_nulos,
                "pct_nulos": round(100.0 * n_nulos / n_total, 4) if n_total else 0.0,
                "media": round(media, 6),
                "mediana": round(mediana, 6),
                "moda": round(moda, 6) if np.isfinite(moda) else np.nan,
                "frecuencia_moda": freq_max if n_modas > 0 else 0,
                "nota_moda": nota_moda,
                "desv_std": round(desv_std, 6),
                "varianza": round(varianza, 6),
                "minimo": round(minimo, 6),
                "q25": round(q25, 6),
                "q75": round(q75, 6),
                "maximo": round(maximo, 6),
                "iqr": round(iqr, 6),
                "cv": round(cv, 6) if np.isfinite(cv) else np.nan,
                "asimetria": round(asimetria, 4) if np.isfinite(asimetria) else np.nan,
                "curtosis": round(curtosis, 4) if np.isfinite(curtosis) else np.nan,
                "p90": round(p90, 6),
                "p95": round(p95, 6),
                "p99": round(p99, 6),
                "n_ceros": n_ceros,
                "pct_ceros": round(pct_ceros, 4),
            }
        )

    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# 2. Distribución de ceros, conteos y sobredispersión
# ---------------------------------------------------------------------------


def analizar_ceros_y_conteos(
    datos: DatasetFase6B,
) -> tuple[pd.DataFrame, list[dict[str, str]]]:
    """Resume distribución de ceros, tramos de conteo e índice de dispersión."""
    escalas_conteo = [
        ("nacional_mensual", datos.nacional["homicidios_continental"]),
        ("provincial_mensual", datos.provincial["homicidios"]),
        ("cantonal_mensual", datos.cantonal_mensual["homicidios"]),
        ("cantonal_anual", datos.cantonal_anual["homicidios"]),
    ]
    filas: list[dict[str, Any]] = []
    for nombre, serie in escalas_conteo:
        vals = serie.astype(int)
        n = int(len(vals))
        total = int(vals.sum())
        media = float(vals.mean())
        varianza = float(vals.var(ddof=1))
        indice_disp = varianza / media if media > 0 else float("nan")
        n_0 = int((vals == 0).sum())
        n_1 = int((vals == 1).sum())
        n_2_5 = int(((vals >= 2) & (vals <= 5)).sum())
        n_6_10 = int(((vals >= 6) & (vals <= 10)).sum())
        n_11_50 = int(((vals >= 11) & (vals <= 50)).sum())
        n_gt_50 = int((vals > 50).sum())

        filas.append(
            {
                "escala": nombre,
                "n_observaciones": n,
                "suma_homicidios": total,
                "media_conteo": round(media, 4),
                "varianza_conteo": round(varianza, 4),
                "indice_dispersion_var_media": round(indice_disp, 4),
                "n_ceros": n_0,
                "pct_ceros": round(100.0 * n_0 / n, 2),
                "n_uno": n_1,
                "pct_uno": round(100.0 * n_1 / n, 2),
                "n_2_a_5": n_2_5,
                "pct_2_a_5": round(100.0 * n_2_5 / n, 2),
                "n_6_a_10": n_6_10,
                "pct_6_a_10": round(100.0 * n_6_10 / n, 2),
                "n_11_a_50": n_11_50,
                "pct_11_a_50": round(100.0 * n_11_50 / n, 2),
                "n_mayor_50": n_gt_50,
                "pct_mayor_50": round(100.0 * n_gt_50 / n, 2),
                "max_conteo": int(vals.max()),
            }
        )

    # Identificar cantones continentales con 0 homicidios en todo 2010–2024
    totales_canton = (
        datos.cantonal_anual.groupby(
            ["dpa_canton", "provincia_etiqueta", "canton_etiqueta"], as_index=False
        )["homicidios"]
        .sum()
    )
    ceros_hist = totales_canton[totales_canton["homicidios"] == 0].sort_values(
        "dpa_canton"
    )
    cantones_cero = [
        {
            "dpa_canton": str(r["dpa_canton"]),
            "provincia": str(r["provincia_etiqueta"]),
            "canton": str(r["canton_etiqueta"]),
        }
        for _, r in ceros_hist.iterrows()
    ]
    return pd.DataFrame(filas), cantones_cero


# ---------------------------------------------------------------------------
# 3. Detección de valores atípicos mediante IQR y MAD (SIN eliminar registros)
# ---------------------------------------------------------------------------


def detectar_atipicos_iqr_mad(
    df: pd.DataFrame,
    columnas: Sequence[str],
    *,
    escala: str,
    factor_iqr: float = 1.5,
    umbral_mad: float = 3.5,
) -> pd.DataFrame:
    """Identifica valores atípicos usando cercas de Tukey (IQR) y Z-modificado (MAD).

    No elimina ni modifica observaciones del DataFrame original.
    Cuando `MAD == 0` (por ejemplo, en series cantonales con >50% de ceros),
    marca `mad_es_cero = True` y calcula de forma complementaria el criterio
    MAD condicional sobre valores estrictamente positivos (`x > 0`).
    """
    filas: list[dict[str, Any]] = []
    for col in columnas:
        vals = pd.to_numeric(df[col].dropna(), errors="raise").astype(float)
        n = int(len(vals))
        q1 = float(vals.quantile(0.25))
        q3 = float(vals.quantile(0.75))
        iqr = q3 - q1
        lim_inf = q1 - factor_iqr * iqr
        lim_sup = q3 + factor_iqr * iqr

        mask_iqr_inf = vals < lim_inf
        mask_iqr_sup = vals > lim_sup
        n_iqr_inf = int(mask_iqr_inf.sum())
        n_iqr_sup = int(mask_iqr_sup.sum())
        n_iqr_total = n_iqr_inf + n_iqr_sup

        mediana = float(vals.median())
        mad = float(np.median(np.abs(vals - mediana)))
        mad_es_cero = bool(mad == 0.0)

        if not mad_es_cero:
            z_mod = FACTOR_CONSISTENCIA_MAD * (vals - mediana) / mad
            n_mad_inf = int((z_mod < -umbral_mad).sum())
            n_mad_sup = int((z_mod > umbral_mad).sum())
            n_mad_total = n_mad_inf + n_mad_sup
            pct_mad_total = round(100.0 * n_mad_total / n, 4)
        else:
            n_mad_inf = np.nan
            n_mad_sup = np.nan
            n_mad_total = np.nan
            pct_mad_total = np.nan

        # MAD condicional sobre observaciones estrictamente positivas (útil ante inflación de ceros)
        positivos = vals[vals > 0.0]
        n_pos = int(len(positivos))
        if n_pos > 0:
            med_pos = float(positivos.median())
            mad_pos = float(np.median(np.abs(positivos - med_pos)))
            if mad_pos > 0.0:
                z_mod_pos = FACTOR_CONSISTENCIA_MAD * (positivos - med_pos) / mad_pos
                n_mad_pos_sup = int((z_mod_pos > umbral_mad).sum())
                pct_mad_pos_sup = round(100.0 * n_mad_pos_sup / n_pos, 4)
            else:
                n_mad_pos_sup = 0
                pct_mad_pos_sup = 0.0
        else:
            med_pos = np.nan
            mad_pos = np.nan
            n_mad_pos_sup = np.nan
            pct_mad_pos_sup = np.nan

        filas.append(
            {
                "escala": escala,
                "variable": col,
                "n_validos": n,
                "q25": round(q1, 6),
                "q75": round(q3, 6),
                "iqr": round(iqr, 6),
                "limite_iqr_inf": round(lim_inf, 6),
                "limite_iqr_sup": round(lim_sup, 6),
                "n_atipicos_iqr_inf": n_iqr_inf,
                "n_atipicos_iqr_sup": n_iqr_sup,
                "n_atipicos_iqr_total": n_iqr_total,
                "pct_atipicos_iqr": round(100.0 * n_iqr_total / n, 4),
                "mediana": round(mediana, 6),
                "mad": round(mad, 6),
                "mad_es_cero": mad_es_cero,
                "n_atipicos_mad_inf": n_mad_inf,
                "n_atipicos_mad_sup": n_mad_sup,
                "n_atipicos_mad_total": n_mad_total,
                "pct_atipicos_mad": pct_mad_total,
                "n_positivos": n_pos,
                "mad_positivos": round(mad_pos, 6) if np.isfinite(mad_pos) else np.nan,
                "n_atipicos_mad_positivos_sup": n_mad_pos_sup,
                "pct_atipicos_mad_positivos_sup": pct_mad_pos_sup,
            }
        )

    return pd.DataFrame(filas)


def extraer_top_atipicos_tasas_cantonales(
    df_cant_m: pd.DataFrame,
    *,
    top_n: int = 20,
) -> pd.DataFrame:
    """Extrae los casos más extremos de tasa mensual cantonal para documentar números pequeños."""
    tasa = df_cant_m["tasa_mensual_no_anualizada_100k"]
    q1, q3 = float(tasa.quantile(0.25)), float(tasa.quantile(0.75))
    lim_sup_iqr = q3 + 1.5 * (q3 - q1)

    positivos = tasa[tasa > 0.0]
    med_pos = float(positivos.median())
    mad_pos = float(np.median(np.abs(positivos - med_pos)))

    top = (
        df_cant_m.sort_values(
            ["tasa_mensual_no_anualizada_100k", "homicidios", "dpa_canton", "periodo"],
            ascending=[False, False, True, True],
        )
        .head(top_n)
        .loc[
            :,
            [
                "dpa_canton",
                "provincia_etiqueta",
                "canton_etiqueta",
                "periodo",
                "homicidios",
                "poblacion",
                "tasa_mensual_no_anualizada_100k",
            ],
        ]
        .copy()
    )
    top["atipico_iqr"] = top["tasa_mensual_no_anualizada_100k"] > lim_sup_iqr
    top["z_mod_positivos"] = (
        FACTOR_CONSISTENCIA_MAD
        * (top["tasa_mensual_no_anualizada_100k"] - med_pos)
        / mad_pos
        if mad_pos > 0
        else np.nan
    ).round(3)
    top["tasa_mensual_no_anualizada_100k"] = top[
        "tasa_mensual_no_anualizada_100k"
    ].round(4)
    return top.reset_index(drop=True)


# ---------------------------------------------------------------------------
# 4. Concentración territorial (tablas de frecuencia, Pareto y Gini)
# ---------------------------------------------------------------------------


def _calcular_gini_concentracion(valores: np.ndarray) -> float:
    """Calcula el índice de Gini territorial (0 = igualdad perfecta, 1 = concentración máxima)."""
    arr = np.sort(np.asarray(valores, dtype=float))
    n = len(arr)
    total = float(arr.sum())
    if n == 0 or total <= 0.0:
        return 0.0
    indices = np.arange(1, n + 1, dtype=float)
    gini = float((2.0 * np.sum(indices * arr)) / (n * total) - (n + 1.0) / n)
    return max(0.0, min(1.0, gini))


def calcular_concentracion_pareto(
    df: pd.DataFrame,
    *,
    columna_unidad: str,
    columna_etiqueta: str,
    escala: str,
    columna_provincia: str | None = None,
) -> tuple[pd.DataFrame, float]:
    """Construye tabla de concentración territorial ordenada (Pareto) e índice de Gini."""
    group_cols = [columna_unidad, columna_etiqueta]
    if columna_provincia is not None and columna_provincia not in group_cols:
        group_cols.append(columna_provincia)

    agrupado = (
        df.groupby(group_cols, as_index=False)
        .agg(
            homicidios=("homicidios", "sum"),
            poblacion_media=("poblacion", "mean"),
            meses_con_homicidios=("homicidios", lambda s: int((s > 0).sum())),
            n_periodos=("homicidios", "size"),
        )
        .sort_values(
            ["homicidios", columna_unidad],
            ascending=[False, True],
        )
        .reset_index(drop=True)
    )

    total_homicidios = int(agrupado["homicidios"].sum())
    n_unidades = int(len(agrupado))
    agrupado.insert(0, "ranking", np.arange(1, n_unidades + 1))
    agrupado.insert(0, "escala", escala)
    agrupado["pct_homicidios"] = (
        100.0 * agrupado["homicidios"] / total_homicidios
    ).round(4)
    agrupado["homicidios_acumulados"] = agrupado["homicidios"].cumsum()
    agrupado["pct_acumulado_homicidios"] = (
        100.0 * agrupado["homicidios_acumulados"] / total_homicidios
    ).round(4)
    agrupado["pct_acumulado_unidades"] = (
        100.0 * agrupado["ranking"] / n_unidades
    ).round(4)
    agrupado["poblacion_media"] = agrupado["poblacion_media"].round(1)
    # Tasa promedio anual acumulada sobre los 15 años: (homicidios / 15) / pob_media * 100k
    agrupado["tasa_anual_media_15a_100k"] = (
        (agrupado["homicidios"] / 15.0) / agrupado["poblacion_media"] * 100_000.0
    ).round(4)
    agrupado["pct_periodos_cero"] = (
        100.0
        * (agrupado["n_periodos"] - agrupado["meses_con_homicidios"])
        / agrupado["n_periodos"]
    ).round(2)

    gini = round(_calcular_gini_concentracion(agrupado["homicidios"].to_numpy()), 4)
    return agrupado, gini


# ---------------------------------------------------------------------------
# 5. Comparación de regímenes temporales (2010–2017, 2018–2020, 2021–2024)
# ---------------------------------------------------------------------------


def comparar_regimenes_temporales(datos: DatasetFase6B) -> dict[str, pd.DataFrame]:
    """Compara los regímenes 2010–2017, 2018–2020 y 2021–2024 y sensibilidad de ventana."""
    # --- Escala Nacional ---
    nac = datos.nacional.copy()
    nac["regimen"] = asignar_regimen_temporal(nac["anio"])
    filas_nac: list[dict[str, Any]] = []

    grupos_nac: list[tuple[str, str, pd.DataFrame]] = [
        ("regimen_temporal", reg, nac[nac["regimen"] == reg])
        for reg in ORDEN_REGIMENES
    ] + [
        ("ventana_tesis", vent, nac[nac["ventana_tesis"] == vent])
        for vent in ("plan_2010_2023", "extension_2024")
    ]
    for tipo_corte, etiqueta, sub in grupos_nac:
        filas_nac.append(
            {
                "tipo_corte": tipo_corte,
                "periodo_grupo": etiqueta,
                "n_meses": int(len(sub)),
                "total_homicidios": int(sub["homicidios_continental"].sum()),
                "pct_homicidios_total": round(
                    100.0
                    * sub["homicidios_continental"].sum()
                    / nac["homicidios_continental"].sum(),
                    2,
                ),
                "homicidios_media_mes": round(
                    float(sub["homicidios_continental"].mean()), 2
                ),
                "homicidios_mediana_mes": round(
                    float(sub["homicidios_continental"].median()), 2
                ),
                "homicidios_std_mes": round(
                    float(sub["homicidios_continental"].std(ddof=1)), 2
                ),
                "tasa_media_mes_100k": round(
                    float(sub["tasa_mensual_no_anualizada_100k"].mean()), 4
                ),
                "tasa_mediana_mes_100k": round(
                    float(sub["tasa_mensual_no_anualizada_100k"].median()), 4
                ),
                "tasa_iqr_mes_100k": round(
                    float(
                        sub["tasa_mensual_no_anualizada_100k"].quantile(0.75)
                        - sub["tasa_mensual_no_anualizada_100k"].quantile(0.25)
                    ),
                    4,
                ),
                "tasa_min_mes_100k": round(
                    float(sub["tasa_mensual_no_anualizada_100k"].min()), 4
                ),
                "tasa_max_mes_100k": round(
                    float(sub["tasa_mensual_no_anualizada_100k"].max()), 4
                ),
                "ipc_var_anual_media_pct": round(
                    float(sub["ipc_general_var_anual_pct"].mean()), 3
                ),
                "razon_empleo_formal_media": round(
                    float(sub["razon_empleo_formal_sin_ssc_poblacion_nac"].mean()), 4
                ),
                "salario_real_media_usd": round(
                    float(sub["salario_promedio_real"].mean()), 2
                ),
            }
        )

    # --- Escala Provincial ---
    prov = datos.provincial.copy()
    prov["regimen"] = asignar_regimen_temporal(prov["anio"])
    filas_prov: list[dict[str, Any]] = []
    for reg in ORDEN_REGIMENES:
        sub = prov[prov["regimen"] == reg]
        filas_prov.append(
            {
                "regimen": reg,
                "n_obs_prov_mes": int(len(sub)),
                "total_homicidios": int(sub["homicidios"].sum()),
                "pct_homicidios_total": round(
                    100.0 * sub["homicidios"].sum() / prov["homicidios"].sum(), 2
                ),
                "homicidios_media": round(float(sub["homicidios"].mean()), 3),
                "homicidios_mediana": round(float(sub["homicidios"].median()), 3),
                "tasa_media_100k": round(
                    float(sub["tasa_mensual_no_anualizada_100k"].mean()), 4
                ),
                "tasa_mediana_100k": round(
                    float(sub["tasa_mensual_no_anualizada_100k"].median()), 4
                ),
                "tasa_iqr_100k": round(
                    float(
                        sub["tasa_mensual_no_anualizada_100k"].quantile(0.75)
                        - sub["tasa_mensual_no_anualizada_100k"].quantile(0.25)
                    ),
                    4,
                ),
                "tasa_max_100k": round(
                    float(sub["tasa_mensual_no_anualizada_100k"].max()), 4
                ),
                "pct_ceros": round(100.0 * float((sub["homicidios"] == 0).mean()), 2),
                "razon_empleo_prov_media": round(
                    float(sub["razon_empleo_formal_priv_pub_poblacion"].mean()), 4
                ),
            }
        )

    # --- Escala Cantonal (mensual y anual) ---
    cant_m = datos.cantonal_mensual.copy()
    cant_m["regimen"] = asignar_regimen_temporal(cant_m["anio"])
    cant_a = datos.cantonal_anual.copy()
    cant_a["regimen"] = asignar_regimen_temporal(cant_a["anio"])
    filas_cant: list[dict[str, Any]] = []
    for reg in ORDEN_REGIMENES:
        sub_m = cant_m[cant_m["regimen"] == reg]
        sub_a = cant_a[cant_a["regimen"] == reg]
        cantones_activos = int(
            sub_m.groupby("dpa_canton")["homicidios"].sum().gt(0).sum()
        )
        filas_cant.append(
            {
                "regimen": reg,
                "n_obs_canton_mes": int(len(sub_m)),
                "total_homicidios": int(sub_m["homicidios"].sum()),
                "pct_homicidios_total": round(
                    100.0 * sub_m["homicidios"].sum() / cant_m["homicidios"].sum(), 2
                ),
                "cantones_con_eventos": cantones_activos,
                "pct_cantones_con_eventos": round(100.0 * cantones_activos / 218.0, 2),
                "pct_ceros_mensual": round(
                    100.0 * float((sub_m["homicidios"] == 0).mean()), 2
                ),
                "pct_ceros_anual": round(
                    100.0 * float((sub_a["homicidios"] == 0).mean()), 2
                ),
                "tasa_mensual_media_100k": round(
                    float(sub_m["tasa_mensual_no_anualizada_100k"].mean()), 4
                ),
                "tasa_mensual_p95_100k": round(
                    float(sub_m["tasa_mensual_no_anualizada_100k"].quantile(0.95)), 4
                ),
                "tasa_anual_media_100k": round(
                    float(sub_a["tasa_anual_100k"].mean()), 4
                ),
                "tasa_anual_mediana_100k": round(
                    float(sub_a["tasa_anual_100k"].median()), 4
                ),
                "tasa_anual_max_100k": round(float(sub_a["tasa_anual_100k"].max()), 4),
            }
        )

    return {
        "nacional": pd.DataFrame(filas_nac),
        "provincial": pd.DataFrame(filas_prov),
        "cantonal": pd.DataFrame(filas_cant),
    }


# ---------------------------------------------------------------------------
# 6. Referencia demográfica (`poblacion_cantonal_2010_2035.parquet`)
# ---------------------------------------------------------------------------


def analizar_demografia_referencia(df_pob: pd.DataFrame) -> pd.DataFrame:
    """Resume la evolución demográfica continental vs. Galápagos (2010–2035)."""
    anios_hito = (2010, 2017, 2020, 2022, 2023, 2024, 2030, 2035)
    filas: list[dict[str, Any]] = []
    for anio in anios_hito:
        sub = df_pob[df_pob["anio"] == anio]
        cont = sub[~sub["es_galapagos"]]
        gal = sub[sub["es_galapagos"]]
        pob_total = int(sub["poblacion"].sum())
        pob_cont = int(cont["poblacion"].sum())
        pob_gal = int(gal["poblacion"].sum())
        filas.append(
            {
                "anio": anio,
                "tipo_serie_poblacion": str(sub["tipo_serie_poblacion"].iloc[0]),
                "poblacion_nacional_221": pob_total,
                "poblacion_continental_218": pob_cont,
                "poblacion_galapagos_3": pob_gal,
                "pct_galapagos": round(100.0 * pob_gal / pob_total, 4),
                "canton_min_pob_cont": int(cont["poblacion"].min()),
                "canton_mediana_pob_cont": round(float(cont["poblacion"].median()), 1),
                "canton_max_pob_cont": int(cont["poblacion"].max()),
            }
        )
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# 7. Perfil criminológico complementario (`homi_final.parquet`)
# ---------------------------------------------------------------------------


def analizar_perfil_criminologico(
    df_homi: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Genera frecuencias categóricas (global y por régimen) y descriptivos continuos."""
    homi = df_homi.copy()
    homi["regimen"] = asignar_regimen_temporal(homi["anio_hecho"])
    n_total = int(len(homi))

    filas_cat: list[dict[str, Any]] = []
    for col in COLUMNAS_CRIMINOLOGICAS_CAT:
        conteo_global = homi[col].astype(str).value_counts()
        tabla_reg = pd.crosstab(homi[col].astype(str), homi["regimen"])
        totales_reg = {
            reg: int((homi["regimen"] == reg).sum()) for reg in ORDEN_REGIMENES
        }
        for categoria, freq in conteo_global.items():
            fila: dict[str, Any] = {
                "variable": col,
                "categoria": str(categoria),
                "frecuencia": int(freq),
                "pct_total": round(100.0 * int(freq) / n_total, 2),
            }
            for reg in ORDEN_REGIMENES:
                f_reg = (
                    int(tabla_reg.loc[categoria, reg])
                    if reg in tabla_reg.columns and categoria in tabla_reg.index
                    else 0
                )
                fila[f"n_{reg}"] = f_reg
                fila[f"pct_{reg}"] = (
                    round(100.0 * f_reg / totales_reg[reg], 2)
                    if totales_reg[reg] > 0
                    else 0.0
                )
            filas_cat.append(fila)

    df_num_homi = calcular_estadisticas_univariables(
        df_homi,
        columnas=("edad_victima", "hora_aproximada"),
        escala="eventos_homi_final",
    )
    return pd.DataFrame(filas_cat), df_num_homi


# ---------------------------------------------------------------------------
# 8. Visualizaciones publicables (300 DPI, backend headless Agg)
# ---------------------------------------------------------------------------


def _configurar_estilo_graficos() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#424242",
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.5,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.fontsize": 8.5,
        }
    )


def _guardar_figura(fig: plt.Figure, ruta: Path) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return ruta


def graficar_distribucion_nacional(df_nac: pd.DataFrame, ruta: Path) -> Path:
    """Figura 01: Histogramas, KDE y boxplots de homicidios y tasa nacional mensual."""
    _configurar_estilo_graficos()
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8.2))
    fig.suptitle(
        "Distribución Univariable — Homicidios y Tasa Mensual Nacional Continental (2010–2024, n = 180)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )

    h = df_nac["homicidios_continental"]
    t = df_nac["tasa_mensual_no_anualizada_100k"]

    sns.histplot(h, bins=24, kde=True, color="#1f4e79", ax=axes[0, 0])
    axes[0, 0].axvline(h.mean(), color="#c0392b", linestyle="--", label=f"Media: {h.mean():.1f}")
    axes[0, 0].axvline(h.median(), color="#27ae60", linestyle="-", label=f"Mediana: {h.median():.1f}")
    axes[0, 0].set_title("Conteo mensual de homicidios (escala original)")
    axes[0, 0].set_xlabel("Homicidios por mes")
    axes[0, 0].set_ylabel("Frecuencia (meses)")
    axes[0, 0].legend()

    sns.histplot(t, bins=24, kde=True, color="#2e86ab", ax=axes[0, 1])
    axes[0, 1].axvline(t.mean(), color="#c0392b", linestyle="--", label=f"Media: {t.mean():.2f}")
    axes[0, 1].axvline(t.median(), color="#27ae60", linestyle="-", label=f"Mediana: {t.median():.2f}")
    axes[0, 1].set_title("Tasa mensual no anualizada por 100k hab.")
    axes[0, 1].set_xlabel("Tasa mensual (por 100,000 hab.)")
    axes[0, 1].set_ylabel("Frecuencia (meses)")
    axes[0, 1].legend()

    sns.histplot(np.log1p(t), bins=24, kde=True, color="#6c5ce7", ax=axes[1, 0])
    axes[1, 0].set_title("Tasa mensual en escala log(1 + tasa)")
    axes[1, 0].set_xlabel("log(1 + tasa mensual por 100k)")
    axes[1, 0].set_ylabel("Frecuencia (meses)")

    sns.boxplot(x=t, color="#74b9ff", ax=axes[1, 1], fliersize=4)
    axes[1, 1].set_title("Boxplot de tasa mensual nacional (sin eliminar atípicos)")
    axes[1, 1].set_xlabel("Tasa mensual no anualizada (por 100,000 hab.)")

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    return _guardar_figura(fig, ruta)


def graficar_distribucion_provincial_cantonal(
    df_prov: pd.DataFrame,
    df_cant_m: pd.DataFrame,
    df_cant_a: pd.DataFrame,
    ruta: Path,
) -> Path:
    """Figura 02: Distribuciones en escala original y log1p a nivel provincial y cantonal."""
    _configurar_estilo_graficos()
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5))
    fig.suptitle(
        "Distribución de Tasas de Homicidios — Escalas Provincial y Cantonal (Asimetría e Inflación de Ceros)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )

    tp = df_prov["tasa_mensual_no_anualizada_100k"]
    tcm = df_cant_m["tasa_mensual_no_anualizada_100k"]
    tca = df_cant_a["tasa_anual_100k"]

    sns.histplot(tp, bins=40, color="#1b6ca8", ax=axes[0, 0])
    axes[0, 0].set_title(f"Provincial mensual (n={len(tp):,} | ceros={(tp == 0).mean()*100:.1f}%)")
    axes[0, 0].set_xlabel("Tasa mensual no anualizada (por 100k)")
    axes[0, 0].set_ylabel("Frecuencia")

    sns.histplot(np.log1p(tp), bins=35, kde=True, color="#2a9d8f", ax=axes[0, 1])
    axes[0, 1].set_title("Provincial mensual — transformación log(1 + tasa)")
    axes[0, 1].set_xlabel("log(1 + tasa mensual por 100k)")
    axes[0, 1].set_ylabel("Frecuencia")

    sns.histplot(np.log1p(tcm), bins=35, color="#e76f51", ax=axes[1, 0])
    axes[1, 0].set_title(
        f"Cantonal mensual log(1 + tasa) (n={len(tcm):,} | ceros={(tcm == 0).mean()*100:.1f}%)"
    )
    axes[1, 0].set_xlabel("log(1 + tasa mensual cantonal por 100k)")
    axes[1, 0].set_ylabel("Frecuencia")

    sns.histplot(np.log1p(tca), bins=35, kde=True, color="#f4a261", ax=axes[1, 1])
    axes[1, 1].set_title(
        f"Cantonal anual log(1 + tasa) (n={len(tca):,} | ceros={(tca == 0).mean()*100:.1f}%)"
    )
    axes[1, 1].set_xlabel("log(1 + tasa anual cantonal por 100k)")
    axes[1, 1].set_ylabel("Frecuencia")

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    return _guardar_figura(fig, ruta)


def graficar_boxplots_regimenes(
    df_nac: pd.DataFrame,
    df_prov: pd.DataFrame,
    df_cant_a: pd.DataFrame,
    ruta: Path,
) -> Path:
    """Figura 03: Boxplots comparativos por régimen temporal (2010–2017, 2018–2020, 2021–2024)."""
    _configurar_estilo_graficos()
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.2))
    fig.suptitle(
        "Comparación de Regímenes Temporales (2010–2017, 2018–2020 y 2021–2024) por Escala",
        fontsize=12.5,
        fontweight="bold",
        y=1.01,
    )
    paleta = ["#3498db", "#f39c12", "#c0392b"]

    nac = df_nac.assign(regimen=asignar_regimen_temporal(df_nac["anio"]))
    prov = df_prov.assign(regimen=asignar_regimen_temporal(df_prov["anio"]))
    cant = df_cant_a.assign(regimen=asignar_regimen_temporal(df_cant_a["anio"]))

    sns.boxplot(
        data=nac,
        x="regimen",
        y="tasa_mensual_no_anualizada_100k",
        hue="regimen",
        palette=paleta,
        legend=False,
        ax=axes[0],
    )
    axes[0].set_title("Nacional mensual (n = 180)")
    axes[0].set_xlabel("Régimen temporal")
    axes[0].set_ylabel("Tasa mensual no anualizada (por 100k)")

    sns.boxplot(
        data=prov,
        x="regimen",
        y="tasa_mensual_no_anualizada_100k",
        hue="regimen",
        palette=paleta,
        legend=False,
        fliersize=2.5,
        ax=axes[1],
    )
    axes[1].set_title("Provincial mensual (n = 4,140)")
    axes[1].set_xlabel("Régimen temporal")
    axes[1].set_ylabel("Tasa mensual no anualizada (por 100k)")

    sns.boxplot(
        data=cant.assign(log_tasa=np.log1p(cant["tasa_anual_100k"])),
        x="regimen",
        y="log_tasa",
        hue="regimen",
        palette=paleta,
        legend=False,
        fliersize=2.5,
        ax=axes[2],
    )
    axes[2].set_title("Cantonal anual — log(1 + tasa anual) (n = 3,270)")
    axes[2].set_xlabel("Régimen temporal")
    axes[2].set_ylabel("log(1 + tasa anual por 100k)")

    fig.tight_layout()
    return _guardar_figura(fig, ruta)


def graficar_pareto_concentracion(
    df_pareto_prov: pd.DataFrame,
    df_pareto_cant: pd.DataFrame,
    gini_prov: float,
    gini_cant: float,
    ruta: Path,
) -> Path:
    """Figura 04: Diagrama de Pareto provincial y curva de concentración acumulada cantonal."""
    _configurar_estilo_graficos()
    fig, axes = plt.subplots(1, 2, figsize=(15, 6.0))
    fig.suptitle(
        "Concentración Territorial de Homicidios en Ecuador Continental (2010–2024, Total = 38,565)",
        fontsize=12.5,
        fontweight="bold",
        y=1.00,
    )

    # Panel A: Pareto de las 23 provincias
    ax1 = axes[0]
    ax1.bar(
        df_pareto_prov["provincia_etiqueta"],
        df_pareto_prov["homicidios"],
        color="#1f4e79",
        alpha=0.88,
        label="Homicidios acumulados",
    )
    ax1.set_ylabel("Homicidios (2010–2024)", color="#1f4e79")
    ax1.tick_params(axis="x", rotation=75, labelsize=7.8)
    ax1.set_title(f"Pareto Provincial (23 provincias | Gini = {gini_prov:.3f})")

    ax1_r = ax1.twinx()
    ax1_r.plot(
        df_pareto_prov["provincia_etiqueta"],
        df_pareto_prov["pct_acumulado_homicidios"],
        color="#c0392b",
        marker="o",
        markersize=3.5,
        linewidth=1.8,
        label="% acumulado",
    )
    ax1_r.axhline(80.0, color="#7f8c8d", linestyle="--", linewidth=1.0)
    ax1_r.set_ylabel("Porcentaje acumulado (%)", color="#c0392b")
    ax1_r.set_ylim(0, 105)
    ax1_r.grid(False)

    # Panel B: Curva Pareto/concentración de los 218 cantones + Top-15 etiquetado
    ax2 = axes[1]
    x_pct = np.concatenate([[0.0], df_pareto_cant["pct_acumulado_unidades"].to_numpy()])
    y_pct = np.concatenate([[0.0], df_pareto_cant["pct_acumulado_homicidios"].to_numpy()])
    ax2.plot(x_pct, y_pct, color="#c0392b", linewidth=2.2, label="Concentración observada")
    ax2.plot([0, 100], [0, 100], color="#7f8c8d", linestyle="--", label="Distribución uniforme")
    ax2.fill_between(x_pct, y_pct, x_pct, color="#e74c3c", alpha=0.14)
    ax2.axhline(80.0, color="#2c3e50", linestyle=":", linewidth=1.0)

    n_80_cant = int(
        df_pareto_cant[df_pareto_cant["pct_acumulado_homicidios"] >= 80.0]["ranking"].iloc[0]
    )
    pct_u_80 = 100.0 * n_80_cant / len(df_pareto_cant)
    ax2.axvline(pct_u_80, color="#2c3e50", linestyle=":", linewidth=1.0)
    ax2.annotate(
        f"{n_80_cant} cantones ({pct_u_80:.1f}%)\nconcentran >=80% de homicidios",
        xy=(pct_u_80, 80.0),
        xytext=(pct_u_80 + 14, 62.0),
        arrowprops={"arrowstyle": "->", "color": "#2c3e50"},
        fontsize=8.5,
        bbox={"boxstyle": "round,pad=0.3", "fc": "white", "ec": "#bdc3c7"},
    )
    ax2.set_title(f"Curva de Concentración Cantonal (218 cantones | Gini = {gini_cant:.3f})")
    ax2.set_xlabel("% acumulado de cantones (ordenados de mayor a menor)")
    ax2.set_ylabel("% acumulado de homicidios")
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 102)
    ax2.legend(loc="lower right")

    fig.tight_layout()
    return _guardar_figura(fig, ruta)


def graficar_atipicos_numeros_pequenos(
    df_cant_m: pd.DataFrame,
    df_top_atip: pd.DataFrame,
    ruta: Path,
) -> Path:
    """Figura 05: Relación tasa mensual cantonal vs. población (problema de números pequeños)."""
    _configurar_estilo_graficos()
    fig, ax = plt.subplots(figsize=(11.5, 6.0))
    positivos = df_cant_m[df_cant_m["homicidios"] > 0].copy()

    sc = ax.scatter(
        positivos["poblacion"],
        positivos["tasa_mensual_no_anualizada_100k"],
        c=np.log1p(positivos["homicidios"]),
        cmap="YlOrRd",
        alpha=0.55,
        s=18,
        edgecolors="none",
    )
    cbar = fig.colorbar(sc, ax=ax)
    cbar.set_label("log(1 + homicidios en el mes)")

    # Etiquetar los 5 casos extremos principales
    for _, row in df_top_atip.head(5).iterrows():
        etiqueta = (
            f"{row['canton_etiqueta']} ({row['periodo']})\n"
            f"{int(row['homicidios'])} casos / {int(row['poblacion']):,} hab."
        )
        ax.annotate(
            etiqueta,
            xy=(row["poblacion"], row["tasa_mensual_no_anualizada_100k"]),
            xytext=(row["poblacion"] * 1.35, row["tasa_mensual_no_anualizada_100k"] - 3.0),
            fontsize=7.6,
            arrowprops={"arrowstyle": "->", "color": "#2c3e50", "lw": 0.8},
            bbox={"boxstyle": "round,pad=0.2", "fc": "white", "alpha": 0.85, "ec": "#bdc3c7"},
        )

    ax.set_xscale("log")
    ax.set_title(
        "Problema de los Números Pequeños — Tasa Mensual Cantonal vs. Población (Observaciones con Homicidios > 0)"
    )
    ax.set_xlabel("Población cantonal (escala logarítmica)")
    ax.set_ylabel("Tasa mensual cruda no anualizada (por 100,000 hab.)")
    fig.tight_layout()
    return _guardar_figura(fig, ruta)


def graficar_perfil_criminologico(df_homi: pd.DataFrame, ruta: Path) -> Path:
    """Figura 06: Perfil criminológico complementario desde `homi_final.parquet` (38,565 eventos)."""
    _configurar_estilo_graficos()
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.0))
    fig.suptitle(
        "Perfil Criminológico Complementario — Base de Eventos Continentales (2010–2024, n = 38,565)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )

    homi = df_homi.assign(regimen=asignar_regimen_temporal(df_homi["anio_hecho"]))

    # Panel 1: Evolución del tipo de arma por régimen (% dentro del régimen)
    arma_pct = (
        pd.crosstab(homi["regimen"], homi["tipo_arma"].astype(str), normalize="index")
        * 100.0
    )
    arma_pct.plot(kind="bar", stacked=True, ax=axes[0, 0], colormap="Set2")
    axes[0, 0].set_title("Distribución de tipo de arma por régimen (%)")
    axes[0, 0].set_xlabel("Régimen temporal")
    axes[0, 0].set_ylabel("Porcentaje (%)")
    axes[0, 0].tick_params(axis="x", rotation=0)
    axes[0, 0].legend(title="Tipo de arma", loc="upper right", fontsize=7.5)

    # Panel 2: Motivación detalle por régimen (%)
    mot_pct = (
        pd.crosstab(
            homi["regimen"], homi["motivacion_detalle"].astype(str), normalize="index"
        )
        * 100.0
    )
    mot_pct.plot(kind="bar", stacked=True, ax=axes[0, 1], colormap="tab10")
    axes[0, 1].set_title("Distribución de motivación por régimen (%)")
    axes[0, 1].set_xlabel("Régimen temporal")
    axes[0, 1].set_ylabel("Porcentaje (%)")
    axes[0, 1].tick_params(axis="x", rotation=0)
    axes[0, 1].legend(title="Motivación", loc="upper right", fontsize=7.2)

    # Panel 3: Distribución de edad de la víctima (válidos = 38,228; nulos = 337)
    edad = homi["edad_victima"].dropna()
    sns.histplot(edad, bins=30, kde=True, color="#2980b9", ax=axes[1, 0])
    axes[1, 0].axvline(edad.median(), color="#c0392b", linestyle="--", label=f"Mediana: {edad.median():.0f} años")
    axes[1, 0].set_title(f"Edad de la víctima (válidos = {len(edad):,} | nulos = {homi['edad_victima'].isna().sum()})")
    axes[1, 0].set_xlabel("Edad (años)")
    axes[1, 0].set_ylabel("Frecuencia")
    axes[1, 0].legend()

    # Panel 4: Distribución horaria (0–23 h)
    horas = homi["AUX_HORA_SISTEMA"].astype(int).value_counts().sort_index()
    axes[1, 1].bar(horas.index, horas.values, color="#34495e", alpha=0.88)
    axes[1, 1].set_title("Distribución de homicidios por hora del día (0–23 h)")
    axes[1, 1].set_xlabel("Hora del día")
    axes[1, 1].set_ylabel("Número de eventos")
    axes[1, 1].set_xticks(range(0, 24, 2))

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    return _guardar_figura(fig, ruta)


# ---------------------------------------------------------------------------
# 9. Renderizado determinista del informe Markdown de Etapa 1
# ---------------------------------------------------------------------------


def _tabla_markdown(df: pd.DataFrame, max_filas: int | None = None) -> str:
    """Convierte un DataFrame a tabla Markdown limpia sin depender de tabulate."""
    sub = df.head(max_filas) if max_filas is not None else df
    cols = list(sub.columns)
    encabezado = "| " + " | ".join(str(c) for c in cols) + " |"
    separador = "| " + " | ".join("---" for _ in cols) + " |"
    lineas = [encabezado, separador]
    for _, row in sub.iterrows():
        celdas: list[str] = []
        for c in cols:
            v = row[c]
            if pd.isna(v):
                celdas.append("—")
            elif isinstance(v, (bool, np.bool_)):
                celdas.append("Sí" if bool(v) else "No")
            elif isinstance(v, (int, np.integer)):
                celdas.append(str(int(v)) if c == "anio" else f"{int(v):,}")
            elif isinstance(v, (float, np.floating)):
                celdas.append(f"{float(v):,.4f}" if abs(float(v)) < 1000 else f"{float(v):,.2f}")
            else:
                celdas.append(str(v))
        lineas.append("| " + " | ".join(celdas) + " |")
    return "\n".join(lineas)


def renderizar_reporte_etapa1(
    tablas: dict[str, pd.DataFrame],
    figuras: dict[str, Path],
    metadatos: dict[str, Any],
    resumen_gini: dict[str, float],
    cantones_cero: list[dict[str, str]],
) -> str:
    """Genera el informe técnico determinista `reports/eda/etapa1_descriptivo_univariable.md`."""
    desc_nac = tablas["e1_descriptivo_nacional"]
    desc_prov = tablas["e1_descriptivo_provincial"]
    desc_cm = tablas["e1_descriptivo_cantonal_mensual"]
    desc_ca = tablas["e1_descriptivo_cantonal_anual"]
    ceros = tablas["e1_distribucion_ceros_conteos"]
    atip = tablas["e1_atipicos_iqr_mad"]
    top_atip = tablas["e1_top_atipicos_tasas_cantonales"]
    pareto_prov = tablas["e1_concentracion_provincial_pareto"]
    pareto_cant = tablas["e1_concentracion_cantonal_pareto"]
    reg_nac = tablas["e1_comparacion_regimenes_nacional"]
    reg_prov = tablas["e1_comparacion_regimenes_provincial"]
    reg_cant = tablas["e1_comparacion_regimenes_cantonal"]
    demo = tablas["e1_descriptivo_poblacion_demografia"]
    crim_cat = tablas["e1_perfil_criminologico_eventos"]
    crim_num = tablas["e1_perfil_criminologico_numerico"]

    cols_resumen_desc = [
        "variable",
        "media",
        "mediana",
        "moda",
        "desv_std",
        "minimo",
        "q25",
        "q75",
        "maximo",
        "iqr",
        "cv",
        "asimetria",
        "curtosis",
        "pct_ceros",
    ]
    vars_nac_clave = [
        "homicidios_continental",
        "tasa_mensual_no_anualizada_100k",
        "poblacion_continental",
        "ipc_general",
        "ipc_general_var_mensual_pct",
        "ipc_general_var_anual_pct",
        "ipc_alimentos_var_anual_pct",
        "empleo_formal_sin_ssc",
        "razon_empleo_formal_sin_ssc_poblacion_nac",
        "participacion_empleo_joven_sin_ssc_pct",
        "salario_promedio_nominal",
        "salario_promedio_real",
        "masa_salarial_real",
    ]
    nac_clave_df = desc_nac[desc_nac["variable"].isin(vars_nac_clave)][cols_resumen_desc]

    n_prov_80 = int(
        pareto_prov[pareto_prov["pct_acumulado_homicidios"] >= 80.0]["ranking"].iloc[0]
    )
    n_cant_80 = int(
        pareto_cant[pareto_cant["pct_acumulado_homicidios"] >= 80.0]["ranking"].iloc[0]
    )
    pct_cant_80 = 100.0 * n_cant_80 / len(pareto_cant)

    hashes_md = "\n".join(
        f"| `{k}` | `{v[:16]}...` |" for k, v in sorted(metadatos["hashes_sha256"].items())
    )
    cantones_cero_md = "\n".join(
        f"- `{c['dpa_canton']}` — {c['provincia']} / {c['canton']}" for c in cantones_cero
    )
    figuras_md = "\n".join(
        f"- `{nombre}` → `reports/figuras/fase6b/{ruta.name}`"
        for nombre, ruta in sorted(figuras.items())
    )

    crim_destacadas = crim_cat[
        crim_cat["variable"].isin(["tipo_delito", "tipo_arma", "zona_tipo", "motivacion_detalle", "sexo_victima"])
    ][["variable", "categoria", "frecuencia", "pct_total", "pct_2010-2017", "pct_2018-2020", "pct_2021-2024"]]

    disp_map = ceros.set_index("escala")["indice_dispersion_var_media"].to_dict()
    disp_cm = float(disp_map["cantonal_mensual"])
    disp_ca = float(disp_map["cantonal_anual"])
    disp_nac = float(disp_map["nacional_mensual"])

    secciones = [
        "# Informe Técnico — Fase 6B, Etapa 1: Análisis Descriptivo y Univariable",
        "",
        "**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  ",
        "**Rama:** `feat/fase6b-eda-multivariable`  ",
        "**Modo de ejecución:** Solo lectura sobre artefactos de Fase 6A (`data/processed/fase6a/`) y Fase 5 (`data/processed/homi_final.parquet`), sin modificar insumos ni eliminar valores atípicos.",
        "",
        "---",
        "",
        "## 1. Verificación de integridad, trazabilidad e inmutabilidad",
        "",
        f"- **Conservación exacta de homicidios (`2010-01` a `2024-12`):** **`{metadatos['resumen_validacion']['total_homicidios_verificado']:,}`** eventos idénticos en las cinco tablas (`panel_nacional_mensual`, `panel_provincial_mensual`, `tasas_homicidios_cantonal_mensual`, `tasas_homicidios_cantonal_anual` y `homi_final`).",
        f"- **Cobertura temporal verificada:** `{metadatos['resumen_validacion']['periodo_min']}` a `{metadatos['resumen_validacion']['periodo_max']}` (`180` meses).",
        f"- **Separación estricta de escalas:** Nacional (`180 × 30`), Provincial (`23 × 180 = 4,140 × 16`), Cantonal mensual (`218 × 180 = 39,240 × 15`) y Cantonal anual (`218 × 15 = 3,270 × 13`).",
        "",
        "### Huellas criptográficas SHA-256 de los insumos (solo lectura)",
        "",
        "| Archivo fuente | SHA-256 (prefijo 16 hex) |",
        "| :--- | :--- |",
        hashes_md,
        "",
        "---",
        "",
        "## 2. Estadística descriptiva univariable por escala",
        "",
        "> **Nota sobre la moda:** Cuando una variable continua en punto flotante no repite valores (`frecuencia_moda = 0`), la moda se reporta como `—` (`sin_repeticion`) para evitar asignar arbitrariamente el mínimo muestral. Las tablas completas con todas las columnas (incluyendo varianza, P90, P95 y P99) se exportan en `reports/eda/tablas_fase6b/`.",
        "",
        "### 2.1 Escala Nacional Mensual (`panel_nacional_mensual.parquet`, n = 180)",
        "",
        _tabla_markdown(nac_clave_df),
        "",
        "### 2.2 Escala Provincial Mensual (`panel_provincial_mensual.parquet`, n = 4,140)",
        "",
        _tabla_markdown(desc_prov[cols_resumen_desc]),
        "",
        "### 2.3 Escala Cantonal Mensual (`n = 39,240`) y Cantonal Anual (`n = 3,270`)",
        "",
        "**Cantonal mensual:**",
        "",
        _tabla_markdown(desc_cm[cols_resumen_desc]),
        "",
        "**Cantonal anual:**",
        "",
        _tabla_markdown(desc_ca[cols_resumen_desc]),
        "",
        "### 2.4 Referencia demográfica (`poblacion_cantonal_2010_2035.parquet`)",
        "",
        _tabla_markdown(demo),
        "",
        "---",
        "",
        "## 3. Distribución de ceros, conteos y sobredispersión",
        "",
        _tabla_markdown(ceros),
        "",
        "**Hallazgos clave:**",
        f"- En las cuatro escalas el índice de dispersión (`varianza / media`) supera ampliamente `1.0` (desde `{disp_cm:.2f}` en cantonal mensual hasta `{disp_ca:.2f}` en cantonal anual y `{disp_nac:.2f}` en nacional mensual), evidenciando **sobredispersión severa** respecto a una distribución de Poisson simple.",
        f"- El porcentaje de ceros crece drásticamente al aumentar la granularidad espacial: `0.00%` nacional, `22.63%` provincial mensual, `32.72%` cantonal anual y **`74.98%` cantonal mensual** (`29,422 / 39,240`).",
        f"- Existen **{len(cantones_cero)} cantones continentales** sin ningún homicidio registrado en todo el periodo `2010–2024`:",
        "",
        cantones_cero_md,
        "",
        "---",
        "",
        "## 4. Identificación de valores atípicos (IQR y MAD, sin eliminación)",
        "",
        "> **Principio metodológico:** Ningún valor atípico es eliminado ni imputado. Los extremos superiores corresponden tanto a la escalada real de violencia (2021–2024) como al **problema de los números pequeños** en cantones con escasa población. En series cantonales mensuales donde más del 50% de observaciones son `0`, `mediana = 0` y `MAD = 0`; por ello se reporta también el criterio MAD condicional sobre observaciones estrictamente positivas (`x > 0`).",
        "",
        _tabla_markdown(
            atip[
                [
                    "escala",
                    "variable",
                    "iqr",
                    "limite_iqr_sup",
                    "n_atipicos_iqr_total",
                    "pct_atipicos_iqr",
                    "mad",
                    "mad_es_cero",
                    "n_atipicos_mad_total",
                    "pct_atipicos_mad",
                    "n_atipicos_mad_positivos_sup",
                ]
            ]
        ),
        "",
        "### Top 10 tasas mensuales cantonales más extremas (evidencia del problema de números pequeños)",
        "",
        _tabla_markdown(top_atip, max_filas=10),
        "",
        "---",
        "",
        "## 5. Concentración territorial y análisis de Pareto",
        "",
        f"- **Concentración provincial:** Índice de Gini = **`{resumen_gini['provincial']:.4f}`**. Solo **`{n_prov_80}` de las 23 provincias** concentran al menos el 80% de todos los homicidios continentales (`2010–2024`).",
        f"- **Concentración cantonal:** Índice de Gini = **`{resumen_gini['cantonal']:.4f}`**. Apenas **`{n_cant_80}` de los 218 cantones (`{pct_cant_80:.1f}%`)** concentran el 80% de los eventos del país.",
        "",
        "### Top 10 provincias por homicidios acumulados (Pareto)",
        "",
        _tabla_markdown(
            pareto_prov[
                [
                    "ranking",
                    "dpa_provin",
                    "provincia_etiqueta",
                    "homicidios",
                    "pct_homicidios",
                    "pct_acumulado_homicidios",
                    "tasa_anual_media_15a_100k",
                    "pct_periodos_cero",
                ]
            ],
            max_filas=10,
        ),
        "",
        "### Top 15 cantones por homicidios acumulados (Pareto)",
        "",
        _tabla_markdown(
            pareto_cant[
                [
                    "ranking",
                    "dpa_canton",
                    "provincia_etiqueta",
                    "canton_etiqueta",
                    "homicidios",
                    "pct_homicidios",
                    "pct_acumulado_homicidios",
                    "tasa_anual_media_15a_100k",
                    "pct_periodos_cero",
                ]
            ],
            max_filas=15,
        ),
        "",
        "---",
        "",
        "## 6. Comparación de regímenes temporales (`2010–2017`, `2018–2020` y `2021–2024`)",
        "",
        "### 6.1 Nivel Nacional (incluye sensibilidad `plan_2010_2023` vs. `extension_2024`)",
        "",
        _tabla_markdown(reg_nac),
        "",
        "### 6.2 Nivel Provincial",
        "",
        _tabla_markdown(reg_prov),
        "",
        "### 6.3 Nivel Cantonal",
        "",
        _tabla_markdown(reg_cant),
        "",
        "---",
        "",
        "## 7. Perfil criminológico complementario (`homi_final.parquet`, n = 38,565)",
        "",
        "### 7.1 Variables continuas de eventos",
        "",
        _tabla_markdown(crim_num[cols_resumen_desc]),
        "",
        "> **Nota de calidad en eventos:** `edad_victima` presenta `337` valores nulos (`0.8738%`) y `sexo_victima` distingue dos categorías administrativas de dato faltante (`SD` y `SIN DATO`), conservadas sin alteración.",
        "",
        "### 7.2 Frecuencias categóricas principales (global y evolución por régimen)",
        "",
        _tabla_markdown(crim_destacadas),
        "",
        "---",
        "",
        "## 8. Artefactos generados en la Etapa 1",
        "",
        "### Tablas reproducibles (`reports/eda/tablas_fase6b/`)",
        "",
        "\n".join(f"- `{nombre}.csv`" for nombre in sorted(tablas.keys())),
        "- `e1_metadatos_validacion.json`",
        "",
        "### Figuras en alta resolución 300 DPI (`reports/figuras/fase6b/`)",
        "",
        figuras_md,
        "",
    ]
    return "\n".join(secciones)


# ---------------------------------------------------------------------------
# 10. Orquestador de la Etapa 1 y CLI
# ---------------------------------------------------------------------------


def ejecutar_etapa1(
    *,
    tablas_dir: Path = DEFAULT_TABLAS_FASE6B_DIR,
    figuras_dir: Path = DEFAULT_FIGURAS_FASE6B_DIR,
    report_path: Path = DEFAULT_REPORTE_ETAPA1_PATH,
    datos: DatasetFase6B | None = None,
    generar_figuras: bool = True,
) -> ResultadoEtapa1:
    """Ejecuta de extremo a extremo la Etapa 1 (descriptivo y univariable)."""
    insumos = datos if datos is not None else cargar_insumos_fase6b(incluir_geometria=False)

    # 1. Descriptivos univariables por escala (separados)
    desc_nac = calcular_estadisticas_univariables(
        insumos.nacional, COLUMNAS_NUM_NACIONAL, escala="nacional_mensual"
    )
    desc_prov = calcular_estadisticas_univariables(
        insumos.provincial, COLUMNAS_NUM_PROVINCIAL, escala="provincial_mensual"
    )
    desc_cant_m = calcular_estadisticas_univariables(
        insumos.cantonal_mensual, COLUMNAS_NUM_CANTONAL_MENSUAL, escala="cantonal_mensual"
    )
    desc_cant_a = calcular_estadisticas_univariables(
        insumos.cantonal_anual, COLUMNAS_NUM_CANTONAL_ANUAL, escala="cantonal_anual"
    )
    demo = analizar_demografia_referencia(insumos.poblacion)

    # 2. Ceros y distribución de conteos
    df_ceros, cantones_cero = analizar_ceros_y_conteos(insumos)

    # 3. Detección de atípicos IQR y MAD (sin eliminar)
    atipicos = pd.concat(
        [
            detectar_atipicos_iqr_mad(
                insumos.nacional, COLUMNAS_ATIPICOS_NACIONAL, escala="nacional_mensual"
            ),
            detectar_atipicos_iqr_mad(
                insumos.provincial, COLUMNAS_ATIPICOS_PROVINCIAL, escala="provincial_mensual"
            ),
            detectar_atipicos_iqr_mad(
                insumos.cantonal_mensual,
                COLUMNAS_ATIPICOS_CANTONAL_MENSUAL,
                escala="cantonal_mensual",
            ),
            detectar_atipicos_iqr_mad(
                insumos.cantonal_anual,
                COLUMNAS_ATIPICOS_CANTONAL_ANUAL,
                escala="cantonal_anual",
            ),
        ],
        ignore_index=True,
    )
    top_atip_cant = extraer_top_atipicos_tasas_cantonales(insumos.cantonal_mensual, top_n=20)

    # 4. Concentración territorial (Pareto + Gini)
    pareto_prov, gini_prov = calcular_concentracion_pareto(
        insumos.provincial,
        columna_unidad="dpa_provin",
        columna_etiqueta="provincia_etiqueta",
        escala="provincial",
    )
    pareto_cant, gini_cant = calcular_concentracion_pareto(
        insumos.cantonal_mensual,
        columna_unidad="dpa_canton",
        columna_etiqueta="canton_etiqueta",
        escala="cantonal",
        columna_provincia="provincia_etiqueta",
    )
    resumen_gini = {"provincial": gini_prov, "cantonal": gini_cant}

    # 5. Comparación de regímenes temporales (2010-2017, 2018-2020, 2021-2024)
    regimenes = comparar_regimenes_temporales(insumos)

    # 6. Perfil criminológico complementario desde homi_final
    crim_cat, crim_num = analizar_perfil_criminologico(insumos.homi_final)

    tablas: dict[str, pd.DataFrame] = {
        "e1_descriptivo_nacional": desc_nac,
        "e1_descriptivo_provincial": desc_prov,
        "e1_descriptivo_cantonal_mensual": desc_cant_m,
        "e1_descriptivo_cantonal_anual": desc_cant_a,
        "e1_descriptivo_poblacion_demografia": demo,
        "e1_distribucion_ceros_conteos": df_ceros,
        "e1_atipicos_iqr_mad": atipicos,
        "e1_top_atipicos_tasas_cantonales": top_atip_cant,
        "e1_concentracion_provincial_pareto": pareto_prov,
        "e1_concentracion_cantonal_pareto": pareto_cant,
        "e1_comparacion_regimenes_nacional": regimenes["nacional"],
        "e1_comparacion_regimenes_provincial": regimenes["provincial"],
        "e1_comparacion_regimenes_cantonal": regimenes["cantonal"],
        "e1_perfil_criminologico_eventos": crim_cat,
        "e1_perfil_criminologico_numerico": crim_num,
    }

    # Escritura atómica de tablas CSV
    tablas_dir.mkdir(parents=True, exist_ok=True)
    for nombre, df_tabla in tablas.items():
        escribir_csv_atomico(df_tabla, tablas_dir / f"{nombre}.csv")

    # Generación de figuras 300 DPI
    figuras: dict[str, Path] = {}
    if generar_figuras:
        figuras["01_distribucion_nacional"] = graficar_distribucion_nacional(
            insumos.nacional,
            figuras_dir / "01_distribucion_nacional_homicidios_tasas.png",
        )
        figuras["02_distribucion_provincial_cantonal"] = (
            graficar_distribucion_provincial_cantonal(
                insumos.provincial,
                insumos.cantonal_mensual,
                insumos.cantonal_anual,
                figuras_dir / "02_distribucion_provincial_cantonal_tasas.png",
            )
        )
        figuras["03_boxplots_regimenes"] = graficar_boxplots_regimenes(
            insumos.nacional,
            insumos.provincial,
            insumos.cantonal_anual,
            figuras_dir / "03_boxplots_regimenes_temporales.png",
        )
        figuras["04_pareto_concentracion"] = graficar_pareto_concentracion(
            pareto_prov,
            pareto_cant,
            gini_prov,
            gini_cant,
            figuras_dir / "04_pareto_concentracion_territorial.png",
        )
        figuras["05_atipicos_numeros_pequenos"] = graficar_atipicos_numeros_pequenos(
            insumos.cantonal_mensual,
            top_atip_cant,
            figuras_dir / "05_atipicos_y_numeros_pequenos_cantonal.png",
        )
        figuras["06_perfil_criminologico"] = graficar_perfil_criminologico(
            insumos.homi_final,
            figuras_dir / "06_perfil_criminologico_homi_final.png",
        )

    metadatos: dict[str, Any] = {
        "etapa": "fase6b_etapa1_descriptivo_univariable",
        "hashes_sha256": insumos.hashes_sha256,
        "resumen_validacion": insumos.resumen_validacion,
        "resumen_gini": resumen_gini,
        "cantones_cero_historico": cantones_cero,
        "tablas_generadas": sorted(f"{k}.csv" for k in tablas.keys()),
        "figuras_generadas": sorted(p.name for p in figuras.values()),
    }
    escribir_json_atomico(metadatos, tablas_dir / "e1_metadatos_validacion.json")

    contenido_md = renderizar_reporte_etapa1(
        tablas=tablas,
        figuras=figuras,
        metadatos=metadatos,
        resumen_gini=resumen_gini,
        cantones_cero=cantones_cero,
    )
    escribir_texto_atomico(report_path, contenido_md)

    return ResultadoEtapa1(
        tablas=tablas,
        figuras=figuras,
        reporte_path=report_path,
        metadatos_validacion=metadatos,
        resumen_gini=resumen_gini,
        cantones_cero_historico=cantones_cero,
    )


def _construir_parser_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.eda_multivariable.descriptivo_univariable",
        description="Ejecuta la Etapa 1 de Fase 6B: Análisis descriptivo y univariable.",
    )
    parser.add_argument(
        "--tablas-dir",
        type=Path,
        default=DEFAULT_TABLAS_FASE6B_DIR,
        help="Directorio de salida para las tablas CSV/JSON de Etapa 1.",
    )
    parser.add_argument(
        "--figuras-dir",
        type=Path,
        default=DEFAULT_FIGURAS_FASE6B_DIR,
        help="Directorio de salida para las figuras PNG (300 DPI) de Etapa 1.",
    )
    parser.add_argument(
        "--report-path",
        type=Path,
        default=DEFAULT_REPORTE_ETAPA1_PATH,
        help="Ruta del informe Markdown de Etapa 1.",
    )
    parser.add_argument(
        "--sin-figuras",
        action="store_true",
        default=False,
        help="Omite la generación de figuras PNG (útil para validaciones rápidas).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI de la Etapa 1."""
    parser = _construir_parser_cli()
    args = parser.parse_args(argv)
    try:
        res = ejecutar_etapa1(
            tablas_dir=args.tablas_dir,
            figuras_dir=args.figuras_dir,
            report_path=args.report_path,
            generar_figuras=not args.sin_figuras,
        )
    except Exception as exc:  # pragma: no cover - defensa CLI
        print(f"[ERROR] Etapa 1 fallida: {exc}", file=sys.stderr)
        return 1

    print(
        f"[OK] Fase 6B Etapa 1 completada | "
        f"Homicidios verificados: {res.metadatos_validacion['resumen_validacion']['total_homicidios_verificado']:,} | "
        f"Tablas: {len(res.tablas)} | Figuras: {len(res.figuras)} | "
        f"Reporte: {res.reporte_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
