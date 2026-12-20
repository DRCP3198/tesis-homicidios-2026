"""Etapa 3 de la Fase 6B: Relaciones multivariables (correlaciones, VIF, rezagos y normalización).

Opera estrictamente en modo de solo lectura sobre los artefactos verificados
de la Fase 6A (`data/processed/fase6a/`), manteniendo separadas las escalas
nacional (`n = 180`) y provincial (`23 × 180 = 4,140`) sin replicar variables
macroeconómicas en los 218 cantones.

Incluye:
1. Correlaciones Pearson y Spearman con p-valores y ajuste por pruebas múltiples
   FDR (Benjamini-Hochberg), contrastando niveles vs. primeras diferencias (Δ1)
   a nivel nacional (con sensibilidad de ventanas) y descomposición pooled /
   between / within / Δ1 intra-provincia a nivel provincial.
2. Diagnóstico de multicolinealidad mediante VIF (escenarios redundantes vs.
   compactos) y depuración iterativa hacia atrás hasta VIF < 5.0.
3. Análisis de rezagos temporales (k = 1..12 meses, sin data leakage):
   correlación cruzada (CCF) sobre Δ1 y series preblanqueadas AR(p), además de
   pruebas exploratorias de precedencia temporal de Granger (aclarando que no
   demuestran causalidad estructural).
4. Evaluación exploratoria de normalización (Z-score, Min-Max y RobustScaler)
   exclusivamente en memoria, sin modificar los archivos fuente ni introducir
   fuga de información para Fase 7.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Any
import warnings

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402
import seaborn as sns  # noqa: E402
from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402
from statsmodels.stats.outliers_influence import variance_inflation_factor  # noqa: E402
from statsmodels.tsa.ar_model import AutoReg  # noqa: E402
from statsmodels.tsa.stattools import grangercausalitytests  # noqa: E402

from src.eda_espaciotemporal.eda_multivariable.contratos_eda import (  # noqa: E402
    DEFAULT_FIGURAS_FASE6B_DIR,
    DEFAULT_TABLAS_FASE6B_DIR,
    DatasetFase6B,
    cargar_insumos_fase6b,
    escribir_csv_atomico,
    escribir_json_atomico,
    escribir_texto_atomico,
)
from src.ingesta.config import REPORTS_DIR  # noqa: E402

DEFAULT_REPORTE_ETAPA3_PATH: Path = (
    REPORTS_DIR / "eda" / "etapa3_relaciones_multivariables.md"
)

OBJETIVO_TASA: str = "tasa_mensual_no_anualizada_100k"

# Conjuntos de variables explicativas nacionales (sin duplicar el objetivo)
EXOGENAS_NACIONAL_TODAS: tuple[str, ...] = (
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

EXOGENAS_NACIONAL_REDUNDANTE: tuple[str, ...] = (
    "ipc_general",
    "ipc_alimentos",
    "empleo_formal_sin_ssc",
    "empleo_joven_18_29_sin_ssc",
    "salario_promedio_nominal",
    "salario_promedio_real",
    "masa_salarial_real",
)

EXOGENAS_NACIONAL_NUCLEO: tuple[str, ...] = (
    "ipc_general_var_mensual_pct",
    "ipc_general_var_anual_pct",
    "ipc_alimentos_var_anual_pct",
    "razon_empleo_formal_sin_ssc_poblacion_nac",
    "participacion_empleo_joven_sin_ssc_pct",
    "salario_promedio_real",
)

EXOGENAS_PROVINCIAL_TODAS: tuple[str, ...] = (
    "empleo_formal_privado_publico",
    "empleo_privado",
    "empleo_publico",
    "razon_empleo_formal_priv_pub_poblacion",
    "participacion_empleo_privado_pct",
)

EXOGENAS_PROVINCIAL_LIMPIAS: tuple[str, ...] = (
    "razon_empleo_formal_priv_pub_poblacion",
    "participacion_empleo_privado_pct",
)

LAGS_CCF: tuple[int, ...] = tuple(range(1, 13))
LAGS_GRANGER: tuple[int, ...] = (1, 2, 3, 6, 12)
UMBRAL_VIF_ESTRICTO: float = 5.0


@dataclass(frozen=True)
class ResultadoEtapa3:
    """Agrupa las tablas, figuras y metadatos generados en la Etapa 3."""

    tablas: dict[str, pd.DataFrame]
    figuras: dict[str, Path]
    reporte_path: Path
    metadatos_validacion: dict[str, Any]
    seleccion_vif_niveles: list[str]
    seleccion_vif_diff1: list[str]


# ---------------------------------------------------------------------------
# Utilidad común: ajuste FDR Benjamini-Hochberg
# ---------------------------------------------------------------------------


def _ajustar_fdr(p_valores: Sequence[float]) -> list[float]:
    arr = np.asarray(p_valores, dtype=float)
    valido = np.isfinite(arr)
    out = np.full(len(arr), np.nan, dtype=float)
    if valido.sum() > 0:
        _, p_adj, _, _ = multipletests(arr[valido], alpha=0.05, method="fdr_bh")
        out[valido] = p_adj
    return [round(float(v), 6) if np.isfinite(v) else np.nan for v in out]


def _correlacion_par(x: np.ndarray, y: np.ndarray) -> dict[str, float]:
    mask = np.isfinite(x) & np.isfinite(y)
    xv, yv = x[mask], y[mask]
    n = int(len(xv))
    if n < 4 or np.std(xv) == 0.0 or np.std(yv) == 0.0:
        return {
            "n": n,
            "pearson_r": np.nan,
            "pearson_p": np.nan,
            "spearman_rho": np.nan,
            "spearman_p": np.nan,
        }
    r_p, p_p = stats.pearsonr(xv, yv)
    r_s, p_s = stats.spearmanr(xv, yv)
    return {
        "n": n,
        "pearson_r": round(float(r_p), 4),
        "pearson_p": round(float(p_p), 6),
        "spearman_rho": round(float(r_s), 4),
        "spearman_p": round(float(p_s), 6),
    }


# ---------------------------------------------------------------------------
# 1. Correlaciones Nacionales (niveles vs. Δ1 + sensibilidad de ventanas)
# ---------------------------------------------------------------------------


def analizar_correlaciones_nacional(
    df_nac: pd.DataFrame,
    variables: Sequence[str] = EXOGENAS_NACIONAL_TODAS,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Calcula Pearson/Spearman (con FDR) frente al objetivo y matrices par-a-par."""
    ventanas: list[tuple[str, pd.DataFrame]] = [
        ("completa_2010_2024", df_nac),
        ("plan_2010_2023", df_nac[df_nac["ventana_tesis"] == "plan_2010_2023"]),
        ("sin_ssc_2010_2011_2024", df_nac[~df_nac["alerta_quiebre_ssc_2010"]]),
    ]

    filas: list[dict[str, Any]] = []
    for nombre_vent, sub in ventanas:
        for transf in ("nivel", "diff1"):
            base = sub[[OBJETIVO_TASA, *variables]].astype(float)
            if transf == "diff1":
                base = base.diff().dropna()

            y = base[OBJETIVO_TASA].to_numpy()
            bloque: list[dict[str, Any]] = []
            for var in variables:
                res = _correlacion_par(base[var].to_numpy(), y)
                bloque.append(
                    {
                        "ventana": nombre_vent,
                        "transformacion": transf,
                        "variable": var,
                        **res,
                    }
                )
            df_blq = pd.DataFrame(bloque)
            df_blq["pearson_p_fdr"] = _ajustar_fdr(df_blq["pearson_p"].tolist())
            df_blq["spearman_p_fdr"] = _ajustar_fdr(df_blq["spearman_p"].tolist())
            df_blq["sig_pearson_fdr_5pct"] = df_blq["pearson_p_fdr"] < 0.05
            df_blq["sig_spearman_fdr_5pct"] = df_blq["spearman_p_fdr"] < 0.05
            filas.extend(df_blq.to_dict(orient="records"))

    df_obj = pd.DataFrame(filas)

    cols_matriz = [OBJETIVO_TASA, *EXOGENAS_NACIONAL_NUCLEO]
    mat_niveles = df_nac[cols_matriz].astype(float).corr(method="pearson").round(4)
    mat_niveles.insert(0, "variable", mat_niveles.index)
    mat_niveles = mat_niveles.reset_index(drop=True)

    mat_diff1 = df_nac[cols_matriz].astype(float).diff().dropna().corr(method="pearson").round(4)
    mat_diff1.insert(0, "variable", mat_diff1.index)
    mat_diff1 = mat_diff1.reset_index(drop=True)

    return df_obj, mat_niveles, mat_diff1


# ---------------------------------------------------------------------------
# 2. Panel Provincial: descomposición Between/Within y correlaciones por vista
# ---------------------------------------------------------------------------


def analizar_panel_provincial(
    df_prov: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Descompone varianza between/within y evalúa correlaciones pooled/between/within/Δ1."""
    cols_num = [OBJETIVO_TASA, "homicidios", "poblacion", *EXOGENAS_PROVINCIAL_TODAS]

    # Descomposición de varianza Between vs Within
    filas_var: list[dict[str, Any]] = []
    for col in cols_num:
        s = df_prov[col].astype(float)
        var_total = float(s.var(ddof=1))
        medias_grp = df_prov.groupby("dpa_provin")[col].transform("mean").astype(float)
        var_between = float(medias_grp.var(ddof=1))
        var_within = float((s - medias_grp).var(ddof=1))
        filas_var.append(
            {
                "variable": col,
                "std_total": round(float(np.sqrt(var_total)), 4),
                "std_between": round(float(np.sqrt(var_between)), 4),
                "std_within": round(float(np.sqrt(var_within)), 4),
                "pct_varianza_between": round(100.0 * var_between / var_total, 2) if var_total > 0 else 0.0,
                "pct_varianza_within": round(100.0 * var_within / var_total, 2) if var_total > 0 else 0.0,
            }
        )
    df_var = pd.DataFrame(filas_var)

    # Vistas de correlación provincial contra OBJETIVO_TASA
    vars_eval = ["poblacion", *EXOGENAS_PROVINCIAL_TODAS]
    vistas: dict[str, pd.DataFrame] = {}

    # 1. Pooled (4,140 obs.)
    vistas["pooled"] = df_prov[[OBJETIVO_TASA, *vars_eval]].astype(float)

    # 2. Between (23 promedios provinciales)
    vistas["between_23_prov"] = (
        df_prov.groupby("dpa_provin")[[OBJETIVO_TASA, *vars_eval]].mean().astype(float)
    )

    # 3. Within (centrado por provincia = efectos fijos provinciales)
    within_df = df_prov[[OBJETIVO_TASA, *vars_eval]].astype(float).copy()
    for col in [OBJETIVO_TASA, *vars_eval]:
        within_df[col] = within_df[col] - df_prov.groupby("dpa_provin")[col].transform("mean")
    vistas["within_efectos_fijos"] = within_df

    # 4. Primera diferencia intra-provincia (sin cruzar fronteras entre provincias)
    ord_prov = df_prov.sort_values(["dpa_provin", "periodo"])
    diff_within = ord_prov.groupby("dpa_provin")[[OBJETIVO_TASA, *vars_eval]].diff().dropna()
    vistas["diff1_intra_provincia"] = diff_within

    filas_corr: list[dict[str, Any]] = []
    for nombre_vista, sub_v in vistas.items():
        y = sub_v[OBJETIVO_TASA].to_numpy()
        bloque: list[dict[str, Any]] = []
        for var in vars_eval:
            res = _correlacion_par(sub_v[var].to_numpy(), y)
            bloque.append(
                {
                    "vista_panel": nombre_vista,
                    "variable": var,
                    **res,
                }
            )
        df_b = pd.DataFrame(bloque)
        df_b["pearson_p_fdr"] = _ajustar_fdr(df_b["pearson_p"].tolist())
        df_b["spearman_p_fdr"] = _ajustar_fdr(df_b["spearman_p"].tolist())
        df_b["sig_pearson_fdr_5pct"] = df_b["pearson_p_fdr"] < 0.05
        df_b["sig_spearman_fdr_5pct"] = df_b["spearman_p_fdr"] < 0.05
        filas_corr.extend(df_b.to_dict(orient="records"))

    return df_var, pd.DataFrame(filas_corr)


# ---------------------------------------------------------------------------
# 3. Multicolinealidad mediante VIF y depuración iterativa (VIF < 5)
# ---------------------------------------------------------------------------


def calcular_vif_bloque(df: pd.DataFrame, columnas: Sequence[str]) -> pd.DataFrame:
    """Calcula el Factor de Inflación de Varianza (VIF) con intercepto explícito."""
    cols = list(columnas)
    X = df[cols].dropna().astype(float)
    X_const = X.copy()
    X_const["__const__"] = 1.0
    matriz = X_const.to_numpy(dtype=float)

    filas: list[dict[str, Any]] = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        warnings.simplefilter("ignore", UserWarning)
        for idx, col in enumerate(cols):
            val = float(variance_inflation_factor(matriz, idx))
            if not np.isfinite(val) or val > 1e12:
                vif_clean = float("inf")
                nivel = "colinealidad_exacta"
            elif val >= 10.0:
                vif_clean = round(val, 2)
                nivel = "severa (>=10)"
            elif val >= UMBRAL_VIF_ESTRICTO:
                vif_clean = round(val, 2)
                nivel = "moderada (5-10)"
            else:
                vif_clean = round(val, 2)
                nivel = "aceptable (<5)"
            filas.append(
                {
                    "variable": col,
                    "vif": vif_clean,
                    "clasificacion_vif": nivel,
                }
            )

    out = pd.DataFrame(filas)
    return out.sort_values(
        by="vif", ascending=False, key=lambda s: s.replace(np.inf, 1e18)
    ).reset_index(drop=True)


def depurar_vif_iterativo(
    df: pd.DataFrame,
    columnas_iniciales: Sequence[str],
    *,
    umbral: float = UMBRAL_VIF_ESTRICTO,
) -> tuple[list[str], list[dict[str, Any]]]:
    """Elimina iterativamente la variable de mayor VIF hasta que todas queden < umbral."""
    activas = list(columnas_iniciales)
    historial: list[dict[str, Any]] = []
    paso = 0
    while len(activas) >= 2:
        tabla = calcular_vif_bloque(df, activas)
        max_row = tabla.iloc[0]
        max_vif = float(max_row["vif"])
        for _, r in tabla.iterrows():
            historial.append(
                {
                    "paso_depuracion": paso,
                    "n_variables": len(activas),
                    "variable": str(r["variable"]),
                    "vif": r["vif"],
                    "clasificacion_vif": str(r["clasificacion_vif"]),
                    "eliminada_en_este_paso": bool(
                        str(r["variable"]) == str(max_row["variable"]) and max_vif >= umbral
                    ),
                }
            )
        if np.isfinite(max_vif) and max_vif < umbral:
            break
        activas.remove(str(max_row["variable"]))
        paso += 1
    return activas, historial


def analizar_multicolinealidad_vif(
    datos: DatasetFase6B,
) -> tuple[pd.DataFrame, list[str], list[str]]:
    """Evalúa VIF en escenarios redundantes, compactos y depurados (nacional y provincial)."""
    bloques: list[pd.DataFrame] = []

    def _etiquetar(df_vif: pd.DataFrame, escala: str, escenario: str, paso: int = 0) -> pd.DataFrame:
        out = df_vif.copy()
        out.insert(0, "paso_depuracion", paso)
        out.insert(0, "escenario", escenario)
        out.insert(0, "escala", escala)
        if "eliminada_en_este_paso" not in out.columns:
            out["eliminada_en_este_paso"] = False
        return out

    # 1. Nacional redundante en niveles
    bloques.append(
        _etiquetar(
            calcular_vif_bloque(datos.nacional, EXOGENAS_NACIONAL_REDUNDANTE),
            "nacional",
            "01_redundante_niveles",
        )
    )

    # 2. Nacional núcleo en niveles + depuración iterativa hasta VIF < 5
    sel_niveles, hist_niv = depurar_vif_iterativo(
        datos.nacional, EXOGENAS_NACIONAL_NUCLEO, umbral=UMBRAL_VIF_ESTRICTO
    )
    df_hist_niv = pd.DataFrame(hist_niv)
    df_hist_niv.insert(0, "escenario", "02_nucleo_niveles_iterativo")
    df_hist_niv.insert(0, "escala", "nacional")
    bloques.append(df_hist_niv)

    # 3. Nacional núcleo en primeras diferencias Δ1 + depuración iterativa
    df_nac_d1 = datos.nacional[list(EXOGENAS_NACIONAL_NUCLEO)].astype(float).diff().dropna()
    sel_diff1, hist_d1 = depurar_vif_iterativo(
        df_nac_d1, EXOGENAS_NACIONAL_NUCLEO, umbral=UMBRAL_VIF_ESTRICTO
    )
    df_hist_d1 = pd.DataFrame(hist_d1)
    df_hist_d1.insert(0, "escenario", "03_nucleo_diff1_iterativo")
    df_hist_d1.insert(0, "escala", "nacional")
    bloques.append(df_hist_d1)

    # 4. Provincial completo (colinealidad exacta) y limpio (pooled, within y Δ1)
    bloques.append(
        _etiquetar(
            calcular_vif_bloque(datos.provincial, EXOGENAS_PROVINCIAL_TODAS),
            "provincial",
            "04_todas_pooled_colineal",
        )
    )
    bloques.append(
        _etiquetar(
            calcular_vif_bloque(datos.provincial, EXOGENAS_PROVINCIAL_LIMPIAS),
            "provincial",
            "05_limpias_pooled",
        )
    )
    prov_within = datos.provincial[list(EXOGENAS_PROVINCIAL_LIMPIAS)].astype(float).copy()
    for col in EXOGENAS_PROVINCIAL_LIMPIAS:
        prov_within[col] = prov_within[col] - datos.provincial.groupby("dpa_provin")[col].transform("mean")
    bloques.append(
        _etiquetar(
            calcular_vif_bloque(prov_within, EXOGENAS_PROVINCIAL_LIMPIAS),
            "provincial",
            "06_limpias_within",
        )
    )
    prov_d1 = (
        datos.provincial.sort_values(["dpa_provin", "periodo"])
        .groupby("dpa_provin")[list(EXOGENAS_PROVINCIAL_LIMPIAS)]
        .diff()
        .dropna()
    )
    bloques.append(
        _etiquetar(
            calcular_vif_bloque(prov_d1, EXOGENAS_PROVINCIAL_LIMPIAS),
            "provincial",
            "07_limpias_diff1_intra",
        )
    )

    cols_orden = [
        "escala",
        "escenario",
        "paso_depuracion",
        "variable",
        "vif",
        "clasificacion_vif",
        "eliminada_en_este_paso",
    ]
    df_vif_total = pd.concat(bloques, ignore_index=True)[cols_orden]
    return df_vif_total, sel_niveles, sel_diff1


# ---------------------------------------------------------------------------
# 4. Rezagos temporales (CCF Δ1, CCF preblanqueada AR y Granger exploratoria)
# ---------------------------------------------------------------------------


def _preblanquear_par_ar(x: np.ndarray, y: np.ndarray, max_lag_ar: int = 6) -> tuple[np.ndarray, np.ndarray, int]:
    """Ajusta un AR(p) óptimo por AIC a `x` y aplica el mismo filtro lineal a `x` e `y`."""
    mejor_aic = float("inf")
    mejor_p = 1
    mejor_fit = None
    for p in range(1, max_lag_ar + 1):
        try:
            fit = AutoReg(x, lags=p, trend="c").fit()
            if np.isfinite(fit.aic) and fit.aic < mejor_aic:
                mejor_aic = float(fit.aic)
                mejor_p = p
                mejor_fit = fit
        except Exception:
            continue

    if mejor_fit is None:
        return x, y, 0

    params = np.asarray(mejor_fit.params, dtype=float)
    intercepto = params[0]
    phis = params[1:]  # phi_1 .. phi_p
    p = len(phis)
    x_filt = np.empty(len(x) - p, dtype=float)
    y_filt = np.empty(len(y) - p, dtype=float)
    for t in range(p, len(x)):
        x_filt[t - p] = x[t] - intercepto - float(np.dot(phis, x[t - p : t][::-1]))
        y_filt[t - p] = y[t] - float(np.dot(phis, y[t - p : t][::-1]))
    return x_filt, y_filt, mejor_p


def analizar_rezagos_y_granger(
    datos: DatasetFase6B,
    *,
    lags_ccf: Sequence[int] = LAGS_CCF,
    lags_granger: Sequence[int] = LAGS_GRANGER,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Evalúa CCF (lags 1..12) y precedencia temporal de Granger sin data leakage."""
    # --- A. Nacional: CCF en Δ1 y preblanqueado AR ---
    cols_nac = [OBJETIVO_TASA, *EXOGENAS_NACIONAL_NUCLEO]
    df_d1 = datos.nacional[cols_nac].astype(float).diff().dropna().reset_index(drop=True)
    y_d1 = df_d1[OBJETIVO_TASA].to_numpy()

    filas_ccf_nac: list[dict[str, Any]] = []
    for var in EXOGENAS_NACIONAL_NUCLEO:
        x_d1 = df_d1[var].to_numpy()
        x_pb, y_pb, orden_ar = _preblanquear_par_ar(x_d1, y_d1, max_lag_ar=6)

        for metodo, x_arr, y_arr, ar_p in (
            ("diff1", x_d1, y_d1, 0),
            ("preblanqueo_ar", x_pb, y_pb, orden_ar),
        ):
            for k in lags_ccf:
                # X_{t-k} correlacionado con Y_t (estrictamente causal: sin fuga futura)
                x_lag = x_arr[:-k]
                y_cur = y_arr[k:]
                n_k = len(y_cur)
                banda = 1.96 / np.sqrt(n_k)
                r_p, p_p = stats.pearsonr(x_lag, y_cur)
                r_s, p_s = stats.spearmanr(x_lag, y_cur)
                filas_ccf_nac.append(
                    {
                        "escala": "nacional",
                        "metodo": metodo,
                        "orden_ar_x": ar_p,
                        "variable_x": var,
                        "rezago_k_meses": int(k),
                        "n": int(n_k),
                        "ccf_pearson": round(float(r_p), 4),
                        "p_pearson": round(float(p_p), 6),
                        "ccf_spearman": round(float(r_s), 4),
                        "p_spearman": round(float(p_s), 6),
                        "banda_95": round(float(banda), 4),
                        "supera_banda_95": bool(abs(r_p) > banda),
                    }
                )

    df_ccf_nac = pd.DataFrame(filas_ccf_nac)
    for metodo in ("diff1", "preblanqueo_ar"):
        mask = df_ccf_nac["metodo"] == metodo
        df_ccf_nac.loc[mask, "p_pearson_fdr"] = _ajustar_fdr(
            df_ccf_nac.loc[mask, "p_pearson"].tolist()
        )
        df_ccf_nac.loc[mask, "sig_fdr_5pct"] = (
            df_ccf_nac.loc[mask, "p_pearson_fdr"] < 0.05
        )

    # --- B. Nacional: Prueba exploratoria de precedencia temporal de Granger sobre Δ1 ---
    filas_granger: list[dict[str, Any]] = []
    max_g = max(lags_granger)
    for var in EXOGENAS_NACIONAL_NUCLEO:
        datos_par = df_d1[[OBJETIVO_TASA, var]].to_numpy(dtype=float)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", FutureWarning)
            res_g = grangercausalitytests(datos_par, maxlag=max_g)
        for k in lags_granger:
            f_stat, p_val, df_den, df_num = res_g[k][0]["ssr_ftest"]
            filas_granger.append(
                {
                    "variable_x": var,
                    "variable_y": OBJETIVO_TASA,
                    "transformacion": "diff1",
                    "rezago_k": int(k),
                    "f_stat": round(float(f_stat), 4),
                    "p_valor": round(float(p_val), 6),
                    "df_num": int(df_num),
                    "df_den": int(df_den),
                    "precedencia_cruda_5pct": bool(p_val < 0.05),
                }
            )
    df_granger = pd.DataFrame(filas_granger)
    df_granger["p_valor_fdr"] = _ajustar_fdr(df_granger["p_valor"].tolist())
    df_granger["precedencia_fdr_5pct"] = df_granger["p_valor_fdr"] < 0.05

    # --- C. Provincial: Rezagos k = 1..12 en Δ1 intra-provincia (sin cruzar provincias) ---
    ord_prov = datos.provincial.sort_values(["dpa_provin", "periodo"]).copy()
    cols_p = [OBJETIVO_TASA, *EXOGENAS_PROVINCIAL_LIMPIAS]
    for col in cols_p:
        ord_prov[f"d1_{col}"] = ord_prov.groupby("dpa_provin")[col].diff()

    filas_ccf_prov: list[dict[str, Any]] = []
    for var in EXOGENAS_PROVINCIAL_LIMPIAS:
        for k in lags_ccf:
            x_lag = ord_prov.groupby("dpa_provin")[f"d1_{var}"].shift(k)
            y_cur = ord_prov[f"d1_{OBJETIVO_TASA}"]
            par = pd.DataFrame({"x": x_lag, "y": y_cur}).dropna()
            n_k = int(len(par))
            banda = 1.96 / np.sqrt(n_k)
            r_p, p_p = stats.pearsonr(par["x"], par["y"])
            r_s, p_s = stats.spearmanr(par["x"], par["y"])
            filas_ccf_prov.append(
                {
                    "escala": "provincial_diff1_intra",
                    "variable_x": var,
                    "rezago_k_meses": int(k),
                    "n": n_k,
                    "ccf_pearson": round(float(r_p), 4),
                    "p_pearson": round(float(p_p), 6),
                    "ccf_spearman": round(float(r_s), 4),
                    "p_spearman": round(float(p_s), 6),
                    "banda_95": round(float(banda), 4),
                    "supera_banda_95": bool(abs(r_p) > banda),
                }
            )
    df_ccf_prov = pd.DataFrame(filas_ccf_prov)
    df_ccf_prov["p_pearson_fdr"] = _ajustar_fdr(df_ccf_prov["p_pearson"].tolist())
    df_ccf_prov["sig_fdr_5pct"] = df_ccf_prov["p_pearson_fdr"] < 0.05

    return df_ccf_nac, df_granger, df_ccf_prov


# ---------------------------------------------------------------------------
# 5. Evaluación exploratoria de normalización (Z-score, Min-Max, RobustScaler)
# ---------------------------------------------------------------------------


def evaluar_normalizacion_exploratoria(
    datos: DatasetFase6B,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Compara Z-score, Min-Max y RobustScaler en memoria sin alterar insumos de Fase 6A."""
    bloques = [
        ("nacional", datos.nacional, [OBJETIVO_TASA, *EXOGENAS_NACIONAL_NUCLEO, "masa_salarial_real"]),
        ("provincial", datos.provincial, [OBJETIVO_TASA, "poblacion", *EXOGENAS_PROVINCIAL_LIMPIAS]),
    ]
    escaladores = {
        "zscore": StandardScaler(),
        "minmax": MinMaxScaler(),
        "robust": RobustScaler(),
    }

    filas: list[dict[str, Any]] = []
    ratios_escala: dict[str, Any] = {}

    for nombre_escala, df, cols in bloques:
        mat = df[cols].astype(float)
        stds = mat.std(ddof=1)
        ratios_escala[nombre_escala] = {
            "var_min_std": str(stds.idxmin()),
            "min_std": round(float(stds.min()), 6),
            "var_max_std": str(stds.idxmax()),
            "max_std": round(float(stds.max()), 2),
            "ratio_max_min_std": f"{float(stds.max() / stds.min()):.2e}",
        }

        for col in cols:
            arr = mat[[col]].to_numpy()
            for metodo in ("original", "zscore", "minmax", "robust"):
                if metodo == "original":
                    v = arr.ravel()
                else:
                    v = escaladores[metodo].fit_transform(arr).ravel()
                q1, q3 = float(np.quantile(v, 0.25)), float(np.quantile(v, 0.75))
                p95 = float(np.quantile(v, 0.95))
                rango = float(v.max() - v.min())
                compresion_iqr_rango = (q3 - q1) / rango if rango > 0 else np.nan
                filas.append(
                    {
                        "escala": nombre_escala,
                        "variable": col,
                        "metodo": metodo,
                        "media": round(float(np.mean(v)), 4),
                        "mediana": round(float(np.median(v)), 4),
                        "desv_std": round(float(np.std(v, ddof=1)), 4),
                        "iqr": round(q3 - q1, 4),
                        "minimo": round(float(np.min(v)), 4),
                        "p95": round(p95, 4),
                        "maximo": round(float(np.max(v)), 4),
                        "razon_iqr_sobre_rango": round(compresion_iqr_rango, 4),
                    }
                )

    return pd.DataFrame(filas), ratios_escala


# ---------------------------------------------------------------------------
# 6. Figuras publicables de la Etapa 3 (300 DPI, headless Agg)
# ---------------------------------------------------------------------------


def _estilo() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#424242",
            "axes.titlesize": 10.8,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.3,
            "xtick.labelsize": 8.2,
            "ytick.labelsize": 8.2,
            "legend.fontsize": 8.2,
        }
    )


def _guardar(fig: plt.Figure, ruta: Path) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return ruta


def graficar_correlaciones_nacional(
    df_corr_obj: pd.DataFrame,
    mat_niv: pd.DataFrame,
    mat_d1: pd.DataFrame,
    ruta: Path,
) -> Path:
    """Figura 12: Contraste de correlaciones nacionales en niveles vs. Δ1 y heatmaps núcleo."""
    _estilo()
    fig, axes = plt.subplots(1, 3, figsize=(17.5, 6.2))
    fig.suptitle(
        "Correlaciones Nacionales (2010–2024) — Evidencia de Tendencias Espurias en Niveles vs. Primeras Diferencias (Δ1)",
        fontsize=12.5,
        fontweight="bold",
        y=1.01,
    )

    sub = df_corr_obj[
        (df_corr_obj["ventana"] == "completa_2010_2024")
        & (df_corr_obj["variable"].isin(EXOGENAS_NACIONAL_NUCLEO + ("empleo_domestico", "ipc_general", "ipc_alimentos")))
    ]
    piv = sub.pivot(index="variable", columns="transformacion", values="pearson_r").sort_values("nivel")
    y_pos = np.arange(len(piv))
    h = 0.36
    axes[0].barh(y_pos + h / 2, piv["nivel"], height=h, color="#2980b9", label="En niveles (riesgo espurio)")
    axes[0].barh(y_pos - h / 2, piv["diff1"], height=h, color="#e74c3c", label="En Δ1 (estacionarizado)")
    axes[0].axvline(0.0, color="#2c3e50", linewidth=0.9)
    axes[0].set_yticks(y_pos)
    axes[0].set_yticklabels(piv.index, fontsize=7.8)
    axes[0].set_xlim(-0.85, 0.85)
    axes[0].set_xlabel("Correlación de Pearson (r) con tasa mensual")
    axes[0].set_title("Objetivo vs. Exógenas (Niveles vs. Δ1)")
    axes[0].legend(fontsize=7.8, loc="lower right")

    etiquetas_cortas = {
        OBJETIVO_TASA: "tasa_homi",
        "ipc_general_var_mensual_pct": "ipc_var_m",
        "ipc_general_var_anual_pct": "ipc_var_a",
        "ipc_alimentos_var_anual_pct": "ipc_alim_a",
        "razon_empleo_formal_sin_ssc_poblacion_nac": "raz_emp",
        "participacion_empleo_joven_sin_ssc_pct": "emp_joven%",
        "salario_promedio_real": "sal_real",
    }
    m1 = mat_niv.set_index("variable").rename(index=etiquetas_cortas, columns=etiquetas_cortas)
    m2 = mat_d1.set_index("variable").rename(index=etiquetas_cortas, columns=etiquetas_cortas)

    sns.heatmap(m1, annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1, center=0, ax=axes[1], cbar=False, annot_kws={"size": 7.8})
    axes[1].set_title("Matriz Pearson — Niveles (Núcleo)")
    axes[1].tick_params(axis="x", rotation=40)

    sns.heatmap(m2, annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1, center=0, ax=axes[2], annot_kws={"size": 7.8})
    axes[2].set_title("Matriz Pearson — Primeras Diferencias (Δ1)")
    axes[2].tick_params(axis="x", rotation=40)

    fig.tight_layout()
    return _guardar(fig, ruta)


def graficar_panel_provincial(
    df_var_prov: pd.DataFrame,
    df_corr_prov: pd.DataFrame,
    ruta: Path,
) -> Path:
    """Figura 13: Descomposición de varianza Between/Within y correlaciones por vista provincial."""
    _estilo()
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.6))
    fig.suptitle(
        "Panel Provincial (23 Provincias × 180 Meses) — Descomposición Between/Within y Correlaciones",
        fontsize=12.5,
        fontweight="bold",
        y=1.01,
    )

    # Panel 1: Barras apiladas % Between vs % Within
    y = np.arange(len(df_var_prov))
    axes[0].barh(y, df_var_prov["pct_varianza_between"], color="#1f4e79", label="% Between (estructural/territorial)")
    axes[0].barh(
        y,
        df_var_prov["pct_varianza_within"],
        left=df_var_prov["pct_varianza_between"],
        color="#e67e22",
        label="% Within (dinámica temporal)",
    )
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(df_var_prov["variable"], fontsize=8.0)
    axes[0].set_xlabel("Porcentaje de varianza total (%)")
    axes[0].set_xlim(0, 100)
    axes[0].set_title("Descomposición de Varianza (Between vs. Within)")
    axes[0].legend(loc="lower right", fontsize=8)

    # Panel 2: Correlaciones Pearson por vista (pooled, between, within, diff1)
    piv = df_corr_prov.pivot(index="variable", columns="vista_panel", values="pearson_r")[
        ["pooled", "between_23_prov", "within_efectos_fijos", "diff1_intra_provincia"]
    ]
    piv.plot(kind="barh", ax=axes[1], color=["#34495e", "#2980b9", "#e67e22", "#c0392b"])
    axes[1].axvline(0.0, color="#2c3e50", linewidth=0.9)
    axes[1].set_xlabel("Correlación de Pearson (r) con tasa mensual provincial")
    axes[1].set_title("Correlaciones Provinciales según Vista de Panel")
    axes[1].legend(title="Vista", fontsize=7.8, loc="lower right")

    fig.tight_layout()
    return _guardar(fig, ruta)


def graficar_vif_comparativo(df_vif: pd.DataFrame, ruta: Path) -> Path:
    """Figura 14: Comparativa de VIF antes y después de la depuración iterativa (escala log)."""
    _estilo()
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.4))
    fig.suptitle(
        "Diagnóstico de Multicolinealidad (VIF) — Niveles Redundantes vs. Conjuntos Depurados",
        fontsize=12.5,
        fontweight="bold",
        y=1.01,
    )

    # Panel 1: Nacional redundante en niveles (escala log)
    sub1 = df_vif[df_vif["escenario"] == "01_redundante_niveles"].copy()
    sub1["vif_plot"] = sub1["vif"].replace(np.inf, 1e6)
    axes[0].barh(sub1["variable"], sub1["vif_plot"], color="#c0392b", alpha=0.88)
    axes[0].set_xscale("log")
    axes[0].axvline(5.0, color="#27ae60", linestyle="--", linewidth=1.2, label="Umbral estricto (VIF = 5)")
    axes[0].axvline(10.0, color="#f39c12", linestyle=":", linewidth=1.2, label="Umbral severo (VIF = 10)")
    axes[0].set_title("Nacional — Exógenas Redundantes en Niveles (escala log)")
    axes[0].set_xlabel("VIF (escala logarítmica)")
    axes[0].legend(fontsize=8)

    # Panel 2: Nacional paso final depurado (niveles vs Δ1) + Provincial limpio
    ult_paso_niv = int(df_vif[df_vif["escenario"] == "02_nucleo_niveles_iterativo"]["paso_depuracion"].max())
    ult_paso_d1 = int(df_vif[df_vif["escenario"] == "03_nucleo_diff1_iterativo"]["paso_depuracion"].max())
    sub_n = df_vif[
        (df_vif["escenario"] == "02_nucleo_niveles_iterativo")
        & (df_vif["paso_depuracion"] == ult_paso_niv)
    ].assign(grupo="Nac. depurado (niveles)")
    sub_d = df_vif[
        (df_vif["escenario"] == "03_nucleo_diff1_iterativo")
        & (df_vif["paso_depuracion"] == ult_paso_d1)
    ].assign(grupo="Nac. depurado (Δ1)")
    sub_p = df_vif[df_vif["escenario"] == "05_limpias_pooled"].assign(grupo="Prov. limpias")

    comb = pd.concat([sub_n, sub_d, sub_p], ignore_index=True)
    comb["etiqueta"] = comb["grupo"] + " | " + comb["variable"]
    colores = comb["grupo"].map(
        {
            "Nac. depurado (niveles)": "#2980b9",
            "Nac. depurado (Δ1)": "#27ae60",
            "Prov. limpias": "#8e44ad",
        }
    )
    axes[1].barh(comb["etiqueta"], comb["vif"].astype(float), color=colores)
    axes[1].axvline(5.0, color="#c0392b", linestyle="--", linewidth=1.2, label="Límite VIF = 5")
    axes[1].set_xlim(0, max(5.8, float(comb["vif"].max()) + 0.8))
    axes[1].set_title("Conjuntos Depurados Finales (Todos VIF < 5)")
    axes[1].set_xlabel("VIF")
    axes[1].tick_params(axis="y", labelsize=7.5)
    axes[1].legend(fontsize=8)

    fig.tight_layout()
    return _guardar(fig, ruta)


def graficar_rezagos_ccf(
    df_ccf_nac: pd.DataFrame,
    df_ccf_prov: pd.DataFrame,
    ruta: Path,
) -> Path:
    """Figura 15: Perfiles CCF (lags 1..12) en Δ1 nacional (6 exógenas) y provincial (2 exógenas)."""
    _estilo()
    fig, axes = plt.subplots(2, 4, figsize=(16.5, 7.6), sharey=True)
    fig.suptitle(
        "Correlación Cruzada con Rezagos Temporales (X_{t-k} → Δ1 Tasa_t, k = 1..12 meses, sin data leakage)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )

    paneles: list[tuple[str, pd.DataFrame, str]] = []
    sub_nac = df_ccf_nac[df_ccf_nac["metodo"] == "diff1"]
    for var in EXOGENAS_NACIONAL_NUCLEO:
        paneles.append((f"Nac. | {var}", sub_nac[sub_nac["variable_x"] == var], "#1f4e79"))
    for var in EXOGENAS_PROVINCIAL_LIMPIAS:
        paneles.append((f"Prov. | {var}", df_ccf_prov[df_ccf_prov["variable_x"] == var], "#8e44ad"))

    for idx, (titulo, sub, color) in enumerate(paneles):
        ax = axes[idx // 4, idx % 4]
        lags = sub["rezago_k_meses"].to_numpy()
        vals = sub["ccf_pearson"].to_numpy()
        banda = float(sub["banda_95"].iloc[0])

        ax.vlines(lags, 0, vals, color=color, linewidth=1.8)
        ax.scatter(lags, vals, color=color, s=22, zorder=3)
        ax.axhline(0.0, color="#2c3e50", linewidth=0.8)
        ax.axhline(banda, color="#c0392b", linestyle="--", linewidth=0.9)
        ax.axhline(-banda, color="#c0392b", linestyle="--", linewidth=0.9)
        ax.fill_between([0.5, 12.5], -banda, banda, color="#e74c3c", alpha=0.08)
        ax.set_title(titulo, fontsize=8.4)
        ax.set_xticks(range(2, 13, 2))
        ax.set_ylim(-0.32, 0.32)
        if idx // 4 == 1:
            ax.set_xlabel("Rezago k (meses)")
        if idx % 4 == 0:
            ax.set_ylabel("CCF Pearson")

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    return _guardar(fig, ruta)


def graficar_comparativa_normalizacion(
    datos: DatasetFase6B,
    ruta: Path,
) -> Path:
    """Figura 16: Contraste visual de Z-score, Min-Max y RobustScaler en variables con escalas dispares."""
    _estilo()
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.2))
    fig.suptitle(
        "Comparativa Exploratoria de Normalización (Z-score vs. Min-Max vs. RobustScaler) — Nivel Nacional",
        fontsize=12.5,
        fontweight="bold",
        y=1.01,
    )
    cols = [
        OBJETIVO_TASA,
        "ipc_general_var_anual_pct",
        "razon_empleo_formal_sin_ssc_poblacion_nac",
        "salario_promedio_real",
        "masa_salarial_real",
    ]
    etiquetas = ["tasa_homi", "ipc_var_a", "raz_emp", "sal_real", "masa_real"]
    X = datos.nacional[cols].astype(float).to_numpy()

    configs = [
        ("Z-score (StandardScaler)", StandardScaler().fit_transform(X), "#2980b9"),
        ("Min-Max ([0, 1])", MinMaxScaler().fit_transform(X), "#e67e22"),
        ("RobustScaler (mediana / IQR)", RobustScaler().fit_transform(X), "#27ae60"),
    ]
    for ax, (titulo, X_tr, color) in zip(axes, configs):
        df_tr = pd.DataFrame(X_tr, columns=etiquetas)
        df_melt = df_tr.melt(var_name="variable", value_name="valor")
        sns.boxplot(data=df_melt, x="variable", y="valor", color=color, ax=ax, fliersize=3)
        ax.set_title(titulo)
        ax.set_xlabel("")
        ax.set_ylabel("Valor reescalado")
        ax.tick_params(axis="x", rotation=25)

    fig.tight_layout()
    return _guardar(fig, ruta)


# ---------------------------------------------------------------------------
# 7. Renderizado determinista del informe Markdown de Etapa 3
# ---------------------------------------------------------------------------


def _tabla_md(df: pd.DataFrame, max_filas: int | None = None) -> str:
    sub = df.head(max_filas) if max_filas is not None else df
    cols = list(sub.columns)
    lineas = [
        "| " + " | ".join(str(c) for c in cols) + " |",
        "| " + " | ".join("---" for _ in cols) + " |",
    ]
    for _, row in sub.iterrows():
        celdas: list[str] = []
        for c in cols:
            v = row[c]
            if pd.isna(v):
                celdas.append("—")
            elif isinstance(v, (bool, np.bool_)):
                celdas.append("Sí" if bool(v) else "No")
            elif isinstance(v, (int, np.integer)):
                celdas.append(
                    str(int(v))
                    if c in {"paso_depuracion", "rezago_k", "rezago_k_meses", "orden_ar_x", "df_num", "df_den"}
                    else f"{int(v):,}"
                )
            elif isinstance(v, (float, np.floating)):
                if not np.isfinite(float(v)):
                    celdas.append("∞")
                elif c in {"paso_depuracion", "rezago_k", "rezago_k_meses", "orden_ar_x"} and float(v).is_integer():
                    celdas.append(str(int(v)))
                else:
                    celdas.append(f"{float(v):,.4f}" if abs(float(v)) < 1000 else f"{float(v):,.2f}")
            else:
                celdas.append(str(v))
        lineas.append("| " + " | ".join(celdas) + " |")
    return "\n".join(lineas)


def renderizar_reporte_etapa3(
    tablas: dict[str, pd.DataFrame],
    figuras: dict[str, Path],
    ratios_escala: dict[str, Any],
    sel_vif_niveles: list[str],
    sel_vif_diff1: list[str],
) -> str:
    """Genera `reports/eda/etapa3_relaciones_multivariables.md` de forma determinista."""
    corr_nac = tablas["e3_correlaciones_nacional_objetivo"]
    var_prov = tablas["e3_descomposicion_varianza_provincial"]
    corr_prov = tablas["e3_correlaciones_provincial_panel"]
    df_vif = tablas["e3_vif_diagnostico_y_seleccion"]
    ccf_nac = tablas["e3_ccf_rezagos_nacional"]
    granger = tablas["e3_granger_exploratorio_nacional"]
    ccf_prov = tablas["e3_ccf_rezagos_provincial"]
    norm_df = tablas["e3_comparativa_normalizacion_escalas"]

    # Tabla comparativa niveles vs Δ1 en ventana completa (top variables núcleo + clave)
    vars_mostrar = list(EXOGENAS_NACIONAL_NUCLEO) + ["empleo_domestico", "ipc_general", "ipc_alimentos", "masa_salarial_real"]
    c_comp = corr_nac[
        (corr_nac["ventana"] == "completa_2010_2024")
        & (corr_nac["variable"].isin(vars_mostrar))
    ][["transformacion", "variable", "pearson_r", "pearson_p_fdr", "spearman_rho", "spearman_p_fdr", "sig_pearson_fdr_5pct"]]

    # Mejor rezago absoluto por variable en CCF nacional (diff1 y preblanqueo_ar)
    top_ccf_nac = (
        ccf_nac.assign(abs_r=ccf_nac["ccf_pearson"].abs())
        .sort_values(["metodo", "variable_x", "abs_r"], ascending=[True, True, False])
        .groupby(["metodo", "variable_x"], as_index=False)
        .first()[
            ["metodo", "variable_x", "rezago_k_meses", "ccf_pearson", "p_pearson", "p_pearson_fdr", "supera_banda_95", "sig_fdr_5pct"]
        ]
    )
    top_ccf_prov = (
        ccf_prov.assign(abs_r=ccf_prov["ccf_pearson"].abs())
        .sort_values(["variable_x", "abs_r"], ascending=[True, False])
        .groupby("variable_x", as_index=False)
        .first()[
            ["variable_x", "rezago_k_meses", "ccf_pearson", "p_pearson", "p_pearson_fdr", "supera_banda_95", "sig_fdr_5pct"]
        ]
    )

    granger_sig = granger[granger["precedencia_cruda_5pct"] | (granger["rezago_k"].isin([1, 3, 6]))][
        ["variable_x", "rezago_k", "f_stat", "p_valor", "p_valor_fdr", "precedencia_cruda_5pct", "precedencia_fdr_5pct"]
    ]

    norm_resumen = norm_df[
        (norm_df["escala"] == "nacional")
        & (norm_df["variable"].isin([OBJETIVO_TASA, "razon_empleo_formal_sin_ssc_poblacion_nac", "masa_salarial_real"]))
    ][["variable", "metodo", "media", "mediana", "desv_std", "iqr", "minimo", "maximo", "razon_iqr_sobre_rango"]]

    figuras_md = "\n".join(
        f"- `{k}` → `reports/figuras/fase6b/{p.name}`" for k, p in sorted(figuras.items())
    )

    secciones = [
        "# Informe Técnico — Fase 6B, Etapa 3: Relaciones Multivariables",
        "",
        "**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  ",
        "**Advertencia metodológica:** Ninguna correlación (contemporánea, con rezagos o prueba de Granger) implica causalidad estructural. Los insumos de Fase 6A se consumen estrictamente en modo solo lectura sin replicar covariables macro sobre los 218 cantones.",
        "",
        "---",
        "",
        "## 1. Correlaciones Pearson y Spearman (Niveles vs. Primeras Diferencias `Δ1`)",
        "",
        "### 1.1 Escala Nacional (`panel_nacional_mensual.parquet`, n = 180; ajuste FDR Benjamini-Hochberg)",
        "",
        _tabla_md(c_comp),
        "",
        "**Hallazgo central (riesgo de correlación espuria):**",
        "- En **niveles**, varias variables macroeconómicas muestran correlaciones aparentemente significativas con la tasa de homicidios (ej. `empleo_domestico`, `ipc_alimentos`, `participacion_empleo_joven_sin_ssc_pct`, `salario_promedio_real`).",
        "- Al diferenciar las series (**`Δ1`**) para remover la no estacionariedad `I(1)` demostrada en la Etapa 2, **todas las correlaciones contemporáneas colapsan cerca de cero y ninguna resulta significativa tras corrección FDR (`p_fdr >= 0.05`)**, confirmando que la asociación contemporánea en niveles responde primordialmente a tendencias compartidas.",
        "",
        "### 1.2 Escala Provincial (`panel_provincial_mensual.parquet`, 23 × 180 = 4,140): Between vs. Within",
        "",
        "**Descomposición de varianza:**",
        "",
        _tabla_md(var_prov),
        "",
        "**Correlaciones contra `tasa_mensual_no_anualizada_100k` según vista de panel:**",
        "",
        _tabla_md(
            corr_prov[
                ["vista_panel", "variable", "n", "pearson_r", "pearson_p_fdr", "spearman_rho", "spearman_p_fdr"]
            ]
        ),
        "",
        "---",
        "",
        "## 2. Diagnóstico de multicolinealidad (VIF) y selección parsimoniosa",
        "",
        _tabla_md(df_vif),
        "",
        "**Conjuntos depurados (`VIF < 5.0`):**",
        f"- **Nacional en niveles (tras depuración iterativa):** `{sel_vif_niveles}`.",
        f"- **Nacional en primeras diferencias (`Δ1`):** `{sel_vif_diff1}` (al remover tendencias comunes, el bloque completo queda libre de colinealidad severa).",
        f"- **Provincial limpio (`pooled`, `within` y `Δ1`):** `{list(EXOGENAS_PROVINCIAL_LIMPIAS)}` (se excluyen las plazas absolutas `empleo_formal_privado_publico = privado + publico` cuya identidad contable produce `VIF = ∞`).",
        "",
        "---",
        "",
        "## 3. Análisis de rezagos temporales (`lags k = 1..12`, sin *data leakage*)",
        "",
        "### 3.1 Mejor rezago CCF por covariable nacional (`X_{t-k}` → `Δ1 Tasa_t`)",
        "",
        _tabla_md(top_ccf_nac),
        "",
        "### 3.2 Mejor rezago CCF en panel provincial (`Δ1` intra-provincia, sin cruzar provincias)",
        "",
        _tabla_md(top_ccf_prov),
        "",
        "### 3.3 Prueba exploratoria de precedencia temporal de Granger (nacional sobre `Δ1`)",
        "",
        "> **Nota:** La prueba de Granger evalúa únicamente precedencia predictiva lineal en el tiempo (*predictive precedence*), **no causalidad**.",
        "",
        _tabla_md(granger_sig),
        "",
        "---",
        "",
        "## 4. Evaluación exploratoria de normalización (Z-score, Min-Max y RobustScaler)",
        "",
        f"- **Disparidad original de escalas (Nacional):** `max(std) / min(std) = {ratios_escala['nacional']['ratio_max_min_std']}` (`{ratios_escala['nacional']['var_max_std']}` vs. `{ratios_escala['nacional']['var_min_std']}`).",
        f"- **Disparidad original de escalas (Provincial):** `max(std) / min(std) = {ratios_escala['provincial']['ratio_max_min_std']}` (`{ratios_escala['provincial']['var_max_std']}` vs. `{ratios_escala['provincial']['var_min_std']}`).",
        "",
        _tabla_md(norm_resumen),
        "",
        "**Recomendación de escalamiento para la Fase 7 (regla anti-fuga):**",
        "- Para modelos sensibles a la escala (redes neuronales, regularización Ridge/Lasso, SVM), se recomienda **`RobustScaler`** en series con colas pesadas/atípicos (como tasas provinciales) y **`StandardScaler` (Z-score)** en series diferenciadas (`Δ1`), evitando `MinMaxScaler` cuando existan extremos marcados que compriman el IQR (`razon_iqr_sobre_rango` baja).",
        "- Todo escalador en la Fase 7 deberá ajustarse (`fit`) **exclusivamente sobre el bloque temporal de entrenamiento (`train`)** y aplicarse (`transform`) sobre validación/prueba.",
        "",
        "---",
        "",
        "## 5. Artefactos generados en la Etapa 3",
        "",
        "### Tablas reproducibles (`reports/eda/tablas_fase6b/`)",
        "",
        "\n".join(f"- `{k}.csv`" for k in sorted(tablas.keys())),
        "- `e3_metadatos_validacion.json`",
        "",
        "### Figuras en alta resolución 300 DPI (`reports/figuras/fase6b/`)",
        "",
        figuras_md,
        "",
    ]
    return "\n".join(secciones)


# ---------------------------------------------------------------------------
# 8. Orquestador de Etapa 3 y CLI
# ---------------------------------------------------------------------------


def ejecutar_etapa3(
    *,
    tablas_dir: Path = DEFAULT_TABLAS_FASE6B_DIR,
    figuras_dir: Path = DEFAULT_FIGURAS_FASE6B_DIR,
    report_path: Path = DEFAULT_REPORTE_ETAPA3_PATH,
    datos: DatasetFase6B | None = None,
    generar_figuras: bool = True,
) -> ResultadoEtapa3:
    """Ejecuta de extremo a extremo la Etapa 3 (Relaciones multivariables)."""
    insumos = datos if datos is not None else cargar_insumos_fase6b(incluir_geometria=False)

    # 1. Correlaciones nacionales y matrices
    corr_nac_obj, mat_nac_niv, mat_nac_d1 = analizar_correlaciones_nacional(insumos.nacional)

    # 2. Descomposición between/within y correlaciones provinciales
    var_prov, corr_prov = analizar_panel_provincial(insumos.provincial)

    # 3. Multicolinealidad VIF + selección iterativa
    df_vif, sel_vif_niveles, sel_vif_diff1 = analizar_multicolinealidad_vif(insumos)

    # 4. Rezagos CCF (Δ1 y preblanqueo AR) + Granger exploratoria + CCF provincial
    ccf_nac, df_granger, ccf_prov = analizar_rezagos_y_granger(insumos)

    # 5. Comparativa exploratoria de normalización (en memoria)
    df_norm, ratios_escala = evaluar_normalizacion_exploratoria(insumos)

    tablas: dict[str, pd.DataFrame] = {
        "e3_correlaciones_nacional_objetivo": corr_nac_obj,
        "e3_correlaciones_nacional_matriz_niveles": mat_nac_niv,
        "e3_correlaciones_nacional_matriz_diff1": mat_nac_d1,
        "e3_descomposicion_varianza_provincial": var_prov,
        "e3_correlaciones_provincial_panel": corr_prov,
        "e3_vif_diagnostico_y_seleccion": df_vif,
        "e3_ccf_rezagos_nacional": ccf_nac,
        "e3_granger_exploratorio_nacional": df_granger,
        "e3_ccf_rezagos_provincial": ccf_prov,
        "e3_comparativa_normalizacion_escalas": df_norm,
    }

    tablas_dir.mkdir(parents=True, exist_ok=True)
    for nombre, df_tab in tablas.items():
        escribir_csv_atomico(df_tab, tablas_dir / f"{nombre}.csv")

    figuras: dict[str, Path] = {}
    if generar_figuras:
        figuras["12_correlaciones_nacional"] = graficar_correlaciones_nacional(
            corr_nac_obj,
            mat_nac_niv,
            mat_nac_d1,
            figuras_dir / "12_correlaciones_nacional_niveles_vs_diff1.png",
        )
        figuras["13_panel_provincial"] = graficar_panel_provincial(
            var_prov,
            corr_prov,
            figuras_dir / "13_panel_provincial_between_within_y_correlaciones.png",
        )
        figuras["14_vif_comparativo"] = graficar_vif_comparativo(
            df_vif,
            figuras_dir / "14_multicolinealidad_vif_comparativo.png",
        )
        figuras["15_rezagos_ccf"] = graficar_rezagos_ccf(
            ccf_nac,
            ccf_prov,
            figuras_dir / "15_rezagos_ccf_nacional_y_provincial.png",
        )
        figuras["16_normalizacion_comparativa"] = graficar_comparativa_normalizacion(
            insumos,
            figuras_dir / "16_comparativa_normalizacion_zscore_minmax_robust.png",
        )

    metadatos: dict[str, Any] = {
        "etapa": "fase6b_etapa3_relaciones_multivariables",
        "hashes_sha256": insumos.hashes_sha256,
        "resumen_validacion": insumos.resumen_validacion,
        "seleccion_vif_niveles": sel_vif_niveles,
        "seleccion_vif_diff1": sel_vif_diff1,
        "seleccion_vif_provincial": list(EXOGENAS_PROVINCIAL_LIMPIAS),
        "ratios_escala": ratios_escala,
        "tablas_generadas": sorted(f"{k}.csv" for k in tablas.keys()),
        "figuras_generadas": sorted(p.name for p in figuras.values()),
    }
    escribir_json_atomico(metadatos, tablas_dir / "e3_metadatos_validacion.json")

    contenido_md = renderizar_reporte_etapa3(
        tablas=tablas,
        figuras=figuras,
        ratios_escala=ratios_escala,
        sel_vif_niveles=sel_vif_niveles,
        sel_vif_diff1=sel_vif_diff1,
    )
    escribir_texto_atomico(report_path, contenido_md)

    return ResultadoEtapa3(
        tablas=tablas,
        figuras=figuras,
        reporte_path=report_path,
        metadatos_validacion=metadatos,
        seleccion_vif_niveles=sel_vif_niveles,
        seleccion_vif_diff1=sel_vif_diff1,
    )


def _construir_parser_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.eda_multivariable.relaciones_multivariables",
        description="Ejecuta la Etapa 3 de Fase 6B: Relaciones multivariables.",
    )
    parser.add_argument(
        "--tablas-dir",
        type=Path,
        default=DEFAULT_TABLAS_FASE6B_DIR,
        help="Directorio de salida para las tablas CSV/JSON de Etapa 3.",
    )
    parser.add_argument(
        "--figuras-dir",
        type=Path,
        default=DEFAULT_FIGURAS_FASE6B_DIR,
        help="Directorio de salida para las figuras PNG (300 DPI) de Etapa 3.",
    )
    parser.add_argument(
        "--report-path",
        type=Path,
        default=DEFAULT_REPORTE_ETAPA3_PATH,
        help="Ruta del informe Markdown de Etapa 3.",
    )
    parser.add_argument(
        "--sin-figuras",
        action="store_true",
        default=False,
        help="Omite la generación de figuras PNG.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI de la Etapa 3."""
    parser = _construir_parser_cli()
    args = parser.parse_args(argv)
    try:
        res = ejecutar_etapa3(
            tablas_dir=args.tablas_dir,
            figuras_dir=args.figuras_dir,
            report_path=args.report_path,
            generar_figuras=not args.sin_figuras,
        )
    except Exception as exc:  # pragma: no cover - defensa CLI
        print(f"[ERROR] Etapa 3 fallida: {exc}", file=sys.stderr)
        return 1

    print(
        f"[OK] Fase 6B Etapa 3 completada | "
        f"Homicidios verificados: {res.metadatos_validacion['resumen_validacion']['total_homicidios_verificado']:,} | "
        f"Tablas: {len(res.tablas)} | Figuras: {len(res.figuras)} | "
        f"Reporte: {res.reporte_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
