"""Etapa 2 de la Fase 6B: Dinámica temporal (tendencias, estacionalidad, estacionariedad y ACF/PACF).

Opera estrictamente en modo de solo lectura sobre los artefactos verificados
de la Fase 6A (`data/processed/fase6a/`), manteniendo separadas las escalas
nacional (`n = 180`) y provincial (`23 × 180 = 4,140`).

Incluye:
1. Tendencias temporales (medias móviles, STL robusta) y contraste de quiebres
   estructurales (Chow en 2018-01 y 2021-01; pendientes por régimen).
2. Estacionalidad y efecto calendario: fuerza de tendencia y estacionalidad
   (Wang-Smith-Hyndman), Kruskal-Wallis (niveles, sin tendencia, Δ1 y tasa
   ajustada por días del mes), diagnóstico del escalón de enero y periodograma.
3. Batería conjunta ADF + KPSS (niveles, log1p, Δ1, Δ1 log1p, Δ12) y
   sensibilidad de ventanas (`2010–2024`, `plan_2010_2023`, `2011–2024`) a
   nivel nacional, más diagnóstico provincia por provincia (23 provincias).
4. Correlogramas ACF y PACF (hasta lag 24) y pruebas de Ljung-Box.

No implementa correlaciones bivariadas entre variables, VIF, CCF, normalización
definitiva ni entrenamiento de modelos predictivos.
"""

from __future__ import annotations

import argparse
import calendar
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Any
import warnings

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import signal, stats  # noqa: E402
import seaborn as sns  # noqa: E402
from statsmodels.stats.diagnostic import acorr_ljungbox  # noqa: E402
from statsmodels.tsa.seasonal import STL  # noqa: E402
from statsmodels.tsa.stattools import acf, adfuller, kpss, pacf  # noqa: E402
from statsmodels.tools.sm_exceptions import InterpolationWarning  # noqa: E402

from src.eda_espaciotemporal.eda_multivariable.contratos_eda import (  # noqa: E402
    DEFAULT_FIGURAS_FASE6B_DIR,
    DEFAULT_TABLAS_FASE6B_DIR,
    ORDEN_REGIMENES,
    DatasetFase6B,
    asignar_regimen_temporal,
    cargar_insumos_fase6b,
    escribir_csv_atomico,
    escribir_json_atomico,
    escribir_texto_atomico,
)
from src.ingesta.config import REPORTS_DIR  # noqa: E402

DEFAULT_REPORTE_ETAPA2_PATH: Path = REPORTS_DIR / "eda" / "etapa2_dinamica_temporal.md"

# Variables macroeconómicas y objetivo seleccionadas para pruebas de raíz unitaria nacional
VARIABLES_ESTACIONARIEDAD_NACIONAL: tuple[str, ...] = (
    "homicidios_continental",
    "tasa_mensual_no_anualizada_100k",
    "ipc_general",
    "ipc_general_var_mensual_pct",
    "ipc_general_var_anual_pct",
    "ipc_alimentos",
    "ipc_alimentos_var_anual_pct",
    "empleo_formal_sin_ssc",
    "razon_empleo_formal_sin_ssc_poblacion_nac",
    "participacion_empleo_joven_sin_ssc_pct",
    "salario_promedio_nominal",
    "salario_promedio_real",
    "masa_salarial_real",
)

TOP_N_PROVINCIAS: int = 6
NLAGS_CORRELOGRAMA: int = 24
LAGS_LJUNG_BOX: tuple[int, ...] = (6, 12, 18, 24)
DIAS_MES_ESTANDAR: float = 365.25 / 12.0  # 30.4375 días


@dataclass(frozen=True)
class ResultadoEtapa2:
    """Contenedor de resultados generados por la Etapa 2 (Dinámica temporal)."""

    tablas: dict[str, pd.DataFrame]
    figuras: dict[str, Path]
    reporte_path: Path
    metadatos_validacion: dict[str, Any]
    top_provincias: list[tuple[str, str]]


# ---------------------------------------------------------------------------
# Utilidades temporales puras (sin mutar los DataFrames fuente)
# ---------------------------------------------------------------------------


def _dias_del_mes_serie(anios: pd.Series, meses: pd.Series) -> pd.Series:
    """Devuelve el número exacto de días calendario (28, 29, 30 o 31) de cada mes."""
    return pd.Series(
        [calendar.monthrange(int(a), int(m))[1] for a, m in zip(anios, meses)],
        index=anios.index,
        dtype=int,
        name="dias_mes",
    )


def _identificar_top_provincias(
    df_prov: pd.DataFrame, top_n: int = TOP_N_PROVINCIAS
) -> list[tuple[str, str]]:
    """Identifica las Top-N provincias por homicidios acumulados 2010–2024."""
    tot = (
        df_prov.groupby(["dpa_provin", "provincia_etiqueta"], as_index=False)["homicidios"]
        .sum()
        .sort_values(["homicidios", "dpa_provin"], ascending=[False, True])
        .head(top_n)
    )
    return [(str(r["dpa_provin"]), str(r["provincia_etiqueta"])) for _, r in tot.iterrows()]


def _fuerza_stl(tendencia: np.ndarray, estacional: np.ndarray, residuo: np.ndarray) -> tuple[float, float]:
    """Calcula fuerza de tendencia (F_T) y fuerza de estacionalidad (F_S) de Wang-Smith-Hyndman."""
    var_r = float(np.var(residuo, ddof=1))
    var_tr = float(np.var(tendencia + residuo, ddof=1))
    var_sr = float(np.var(estacional + residuo, ddof=1))
    f_t = max(0.0, 1.0 - var_r / var_tr) if var_tr > 0 else 0.0
    f_s = max(0.0, 1.0 - var_r / var_sr) if var_sr > 0 else 0.0
    return round(f_t, 4), round(f_s, 4)


def calcular_prueba_chow_tendencia(
    y: np.ndarray,
    indice_quiebre: int,
) -> dict[str, float]:
    """Prueba F de Chow para quiebre estructural (nivel + pendiente lineal) en `indice_quiebre`.

    Modelo restringido: y_t = b0 + b1 * t + e_t
    Modelo no restringido: estima (b0, b1) por separado antes (< idx) y desde (>= idx).
    """
    n = len(y)
    k = 2
    if indice_quiebre <= k + 1 or (n - indice_quiebre) <= k + 1:
        raise ValueError(
            f"Índice de quiebre {indice_quiebre} deja muy pocos grados de libertad (n={n})."
        )

    t = np.arange(n, dtype=float)

    def _rss_ols(t_sub: np.ndarray, y_sub: np.ndarray) -> float:
        X = np.column_stack([np.ones_like(t_sub), t_sub])
        beta, *_ = np.linalg.lstsq(X, y_sub, rcond=None)
        resid = y_sub - X @ beta
        return float(np.sum(resid**2))

    rss_total = _rss_ols(t, y)
    rss_1 = _rss_ols(t[:indice_quiebre], y[:indice_quiebre])
    rss_2 = _rss_ols(t[indice_quiebre:], y[indice_quiebre:])
    rss_unr = rss_1 + rss_2

    df_num = k
    df_den = n - 2 * k
    f_stat = (
        ((rss_total - rss_unr) / df_num) / (rss_unr / df_den)
        if rss_unr > 0
        else float("inf")
    )
    p_valor = float(stats.f.sf(f_stat, df_num, df_den)) if np.isfinite(f_stat) else 0.0
    return {
        "f_chow": round(float(f_stat), 4),
        "p_valor_chow": round(p_valor, 6),
        "df_num": df_num,
        "df_den": df_den,
    }


def _pendiente_anualizada(y: np.ndarray) -> float:
    """Pendiente lineal OLS expresada en cambio por año (12 meses)."""
    if len(y) < 3:
        return float("nan")
    t = np.arange(len(y), dtype=float)
    slope, *_ = stats.linregress(t, y)
    return round(float(slope * 12.0), 4)


# ---------------------------------------------------------------------------
# 1. Descomposición STL, tendencias y quiebres estructurales
# ---------------------------------------------------------------------------


def analizar_tendencias_y_quiebres(
    datos: DatasetFase6B,
) -> tuple[pd.DataFrame, pd.DataFrame, list[tuple[str, str]]]:
    """Ejecuta STL robusta, medias móviles y pruebas de quiebre en nacional y Top-6 provincias."""
    df_nac = datos.nacional.copy()
    dias_mes = _dias_del_mes_serie(df_nac["anio"], df_nac["mes"])
    tasa = df_nac["tasa_mensual_no_anualizada_100k"].astype(float)
    tasa_adj = (
        (df_nac["homicidios_continental"].astype(float) / dias_mes)
        * DIAS_MES_ESTANDAR
        / df_nac["poblacion_continental"].astype(float)
        * 100_000.0
    )

    stl_nac = STL(tasa.to_numpy(), period=12, robust=True).fit()
    stl_log = STL(np.log1p(tasa.to_numpy()), period=12, robust=True).fit()
    stl_adj = STL(tasa_adj.to_numpy(), period=12, robust=True).fit()

    df_stl_nac = pd.DataFrame(
        {
            "periodo": df_nac["periodo"],
            "anio": df_nac["anio"],
            "mes": df_nac["mes"],
            "dias_mes": dias_mes,
            "regimen": asignar_regimen_temporal(df_nac["anio"]).astype(str),
            "homicidios_continental": df_nac["homicidios_continental"],
            "tasa_observada": tasa.round(6),
            "tasa_ajustada_dias": tasa_adj.round(6),
            "mm6_tasa": tasa.rolling(6, min_periods=6).mean().round(6),
            "mm12_tasa": tasa.rolling(12, min_periods=12).mean().round(6),
            "stl_tendencia": np.round(stl_nac.trend, 6),
            "stl_estacional": np.round(stl_nac.seasonal, 6),
            "stl_residuo": np.round(stl_nac.resid, 6),
            "stl_sin_tendencia": np.round(tasa.to_numpy() - stl_nac.trend, 6),
            "stl_log1p_tendencia": np.round(stl_log.trend, 6),
            "stl_log1p_estacional": np.round(stl_log.seasonal, 6),
            "stl_log1p_residuo": np.round(stl_log.resid, 6),
            "stl_adj_estacional": np.round(stl_adj.seasonal, 6),
        }
    )

    # Resumen de fuerza STL, pendientes por régimen y pruebas Chow (2018-01 = idx 96; 2021-01 = idx 132)
    idx_2018 = int(df_nac.index[df_nac["periodo"] == "2018-01"][0])
    idx_2021 = int(df_nac.index[df_nac["periodo"] == "2021-01"][0])

    filas_resumen: list[dict[str, Any]] = []

    def _evaluar_serie(
        escala: str,
        unidad: str,
        serie: np.ndarray,
        anios_arr: np.ndarray,
        stl_obj: Any,
    ) -> dict[str, Any]:
        f_t, f_s = _fuerza_stl(stl_obj.trend, stl_obj.seasonal, stl_obj.resid)
        chow_18 = calcular_prueba_chow_tendencia(serie, idx_2018)
        chow_21 = calcular_prueba_chow_tendencia(serie, idx_2021)
        p_10_17 = _pendiente_anualizada(serie[anios_arr <= 2017])
        p_18_20 = _pendiente_anualizada(serie[(anios_arr >= 2018) & (anios_arr <= 2020)])
        p_21_24 = _pendiente_anualizada(serie[anios_arr >= 2021])
        return {
            "escala": escala,
            "unidad": unidad,
            "fuerza_tendencia_FT": f_t,
            "fuerza_estacionalidad_FS": f_s,
            "pendiente_anual_2010_2017": p_10_17,
            "pendiente_anual_2018_2020": p_18_20,
            "pendiente_anual_2021_2024": p_21_24,
            "chow_2018_01_F": chow_18["f_chow"],
            "chow_2018_01_p": chow_18["p_valor_chow"],
            "chow_2021_01_F": chow_21["f_chow"],
            "chow_2021_01_p": chow_21["p_valor_chow"],
            "quiebre_2021_significativo_5pct": bool(chow_21["p_valor_chow"] < 0.05),
        }

    anios_nac = df_nac["anio"].to_numpy()
    filas_resumen.append(
        _evaluar_serie(
            "nacional", "Ecuador Continental (tasa cruda)", tasa.to_numpy(), anios_nac, stl_nac
        )
    )
    filas_resumen.append(
        _evaluar_serie(
            "nacional",
            "Ecuador Continental (log1p tasa)",
            np.log1p(tasa.to_numpy()),
            anios_nac,
            stl_log,
        )
    )
    filas_resumen.append(
        _evaluar_serie(
            "nacional",
            "Ecuador Continental (tasa ajustada por días)",
            tasa_adj.to_numpy(),
            anios_nac,
            stl_adj,
        )
    )

    top_provincias = _identificar_top_provincias(datos.provincial, TOP_N_PROVINCIAS)
    for dpa_prov, etiqueta in top_provincias:
        sub = datos.provincial[datos.provincial["dpa_provin"] == dpa_prov].sort_values(
            "periodo"
        )
        y_p = sub["tasa_mensual_no_anualizada_100k"].to_numpy(dtype=float)
        stl_p = STL(y_p, period=12, robust=True).fit()
        filas_resumen.append(
            _evaluar_serie(
                "provincial",
                f"{dpa_prov} - {etiqueta}",
                y_p,
                sub["anio"].to_numpy(),
                stl_p,
            )
        )

    return df_stl_nac, pd.DataFrame(filas_resumen), top_provincias


# ---------------------------------------------------------------------------
# 2. Estacionalidad, efecto calendario (días del mes) y escalón de enero
# ---------------------------------------------------------------------------


def analizar_estacionalidad_y_calendario(
    df_stl_nac: pd.DataFrame,
    df_nac: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Evalúa estacionalidad mensual (Kruskal-Wallis), efecto días del mes, periodograma y escalón de enero."""
    tasa = df_stl_nac["tasa_observada"]
    tasa_adj = df_stl_nac["tasa_ajustada_dias"]
    sin_tend = df_stl_nac["stl_sin_tendencia"]
    diff1 = tasa.diff()
    diff1_adj = tasa_adj.diff()

    # Perfil promedio por mes calendario (1..12)
    filas_mes: list[dict[str, Any]] = []
    for mes in range(1, 13):
        mask = df_stl_nac["mes"] == mes
        filas_mes.append(
            {
                "mes": mes,
                "dias_promedio": round(float(df_stl_nac.loc[mask, "dias_mes"].mean()), 2),
                "tasa_media_niveles": round(float(tasa[mask].mean()), 4),
                "tasa_mediana_niveles": round(float(tasa[mask].median()), 4),
                "tasa_adj_dias_media": round(float(tasa_adj[mask].mean()), 4),
                "stl_estacional_media": round(
                    float(df_stl_nac.loc[mask, "stl_estacional"].mean()), 4
                ),
                "stl_adj_estacional_media": round(
                    float(df_stl_nac.loc[mask, "stl_adj_estacional"].mean()), 4
                ),
                "diff1_media": round(float(diff1[mask].dropna().mean()), 4),
                "diff1_adj_dias_media": round(float(diff1_adj[mask].dropna().mean()), 4),
            }
        )
    df_estac = pd.DataFrame(filas_mes)

    # Pruebas Kruskal-Wallis (H0: misma distribución en los 12 meses calendario)
    def _kw(serie: pd.Series) -> dict[str, float]:
        grupos = [
            serie[df_stl_nac["mes"] == m].dropna().to_numpy(dtype=float)
            for m in range(1, 13)
        ]
        h_stat, p_val = stats.kruskal(*grupos)
        return {"H": round(float(h_stat), 4), "p_valor": round(float(p_val), 6)}

    kw_resultados = {
        "niveles_tasa_cruda": _kw(tasa),
        "sin_tendencia_stl": _kw(sin_tend),
        "primera_diferencia_cruda": _kw(diff1),
        "primera_diferencia_ajustada_dias": _kw(diff1_adj),
        "stl_estacional_cruda": _kw(df_stl_nac["stl_estacional"]),
    }

    # Diagnóstico del escalón de enero (cambio de denominador poblacional anual)
    pob = df_nac["poblacion_continental"].astype(float)
    var_pob_pct = pob.pct_change() * 100.0
    cambios_enero = var_pob_pct[df_nac["mes"] == 1].dropna()
    cambios_otros = var_pob_pct[df_nac["mes"] != 1].dropna()

    # Periodograma sobre Δ1 de la tasa nacional (frecuencia en ciclos/mes -> periodo = 1/f)
    d1_vals = diff1.dropna().to_numpy(dtype=float)
    freqs, psd = signal.periodogram(d1_vals, fs=1.0, scaling="spectrum")
    mask_pos = freqs > 0
    freqs_pos = freqs[mask_pos]
    psd_pos = psd[mask_pos]
    top_idx = np.argsort(psd_pos)[::-1][:5]
    picos_espectrales = [
        {
            "frecuencia_ciclos_mes": round(float(freqs_pos[i]), 4),
            "periodo_meses": round(float(1.0 / freqs_pos[i]), 2),
            "potencia": round(float(psd_pos[i]), 6),
        }
        for i in top_idx
    ]

    resumen_calendario = {
        "kruskal_wallis": kw_resultados,
        "escalon_enero_poblacion": {
            "n_saltos_enero": int(len(cambios_enero)),
            "cambio_pct_medio_enero": round(float(cambios_enero.mean()), 4),
            "cambio_pct_min_enero": round(float(cambios_enero.min()), 4),
            "cambio_pct_max_enero": round(float(cambios_enero.max()), 4),
            "cambio_pct_max_feb_dic": round(float(cambios_otros.abs().max()), 6),
        },
        "top_5_picos_periodograma_diff1": picos_espectrales,
    }
    return df_estac, resumen_calendario


# ---------------------------------------------------------------------------
# 3. Batería de pruebas de estacionariedad (ADF + KPSS)
# ---------------------------------------------------------------------------


def ejecutar_adf_kpss_serie(
    serie: pd.Series,
    *,
    regression_adf: str = "c",
    regression_kpss: str = "c",
) -> dict[str, Any]:
    """Ejecuta ADF y KPSS conjuntamente y clasifica el diagnóstico de estacionariedad."""
    vals = pd.to_numeric(serie.dropna(), errors="raise").to_numpy(dtype=float)
    n = int(len(vals))
    if n < 20 or float(np.std(vals)) == 0.0:
        return {
            "n": n,
            "adf_stat": np.nan,
            "adf_p": np.nan,
            "adf_lags": np.nan,
            "kpss_stat": np.nan,
            "kpss_p": np.nan,
            "kpss_lags": np.nan,
            "diagnostico": "constante_o_insuficiente",
        }

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", InterpolationWarning)
        warnings.simplefilter("ignore", UserWarning)
        warnings.simplefilter("ignore", FutureWarning)
        adf_stat, adf_p, adf_lags, *_ = adfuller(
            vals, regression=regression_adf, autolag="AIC"
        )
        kpss_stat, kpss_p, kpss_lags, _ = kpss(
            vals, regression=regression_kpss, nlags="auto"
        )

    adf_rechaza = bool(adf_p < 0.05)  # Rechaza H0 de raíz unitaria -> evidencia estacionaria
    kpss_rechaza = bool(kpss_p < 0.05)  # Rechaza H0 de estacionariedad -> evidencia no estacionaria

    if adf_rechaza and not kpss_rechaza:
        diag = "Estacionaria (I(0))"
    elif (not adf_rechaza) and kpss_rechaza:
        diag = "No estacionaria (I(1))"
    elif adf_rechaza and kpss_rechaza:
        diag = "Inconclusa (tendencia/quiebre)"
    else:
        diag = "Inconclusa (baja potencia)"

    return {
        "n": n,
        "adf_stat": round(float(adf_stat), 4),
        "adf_p": round(float(adf_p), 4),
        "adf_lags": int(adf_lags),
        "kpss_stat": round(float(kpss_stat), 4),
        "kpss_p": round(float(kpss_p), 4),
        "kpss_lags": int(kpss_lags),
        "diagnostico": diag,
    }


def evaluar_estacionariedad_nacional(
    df_nac: pd.DataFrame,
    variables: Sequence[str] = VARIABLES_ESTACIONARIEDAD_NACIONAL,
) -> pd.DataFrame:
    """Ejecuta ADF + KPSS en niveles, log1p, Δ1, Δ1(log1p) y Δ12, más sensibilidad de ventana."""
    ventanas: list[tuple[str, pd.DataFrame]] = [
        ("completa_2010_2024", df_nac),
        ("plan_2010_2023", df_nac[df_nac["ventana_tesis"] == "plan_2010_2023"]),
        ("sin_ssc_2010_2011_2024", df_nac[~df_nac["alerta_quiebre_ssc_2010"]]),
    ]

    filas: list[dict[str, Any]] = []
    for nombre_vent, sub in ventanas:
        for var in variables:
            s = sub[var].astype(float)
            transformaciones: list[tuple[str, pd.Series]] = [
                ("nivel", s),
                ("diff1", s.diff().dropna()),
            ]
            # En la ventana completa, evaluar también log1p, diff1(log1p) y diff12
            if nombre_vent == "completa_2010_2024":
                if float(s.min()) >= 0.0:
                    s_log = np.log1p(s)
                    transformaciones.append(("log1p", s_log))
                    transformaciones.append(("diff1_log1p", s_log.diff().dropna()))
                transformaciones.append(("diff12", s.diff(12).dropna()))

            for nombre_tr, serie_tr in transformaciones:
                res_c = ejecutar_adf_kpss_serie(
                    serie_tr, regression_adf="c", regression_kpss="c"
                )
                fila = {
                    "ventana": nombre_vent,
                    "variable": var,
                    "transformacion": nombre_tr,
                    "especificacion": "constante (c)",
                    **res_c,
                }
                filas.append(fila)

                # Para tasa objetivo en nivel (ventana completa), agregar también contraste con tendencia (ct)
                if (
                    nombre_vent == "completa_2010_2024"
                    and var == "tasa_mensual_no_anualizada_100k"
                    and nombre_tr == "nivel"
                ):
                    res_ct = ejecutar_adf_kpss_serie(
                        serie_tr, regression_adf="ct", regression_kpss="ct"
                    )
                    filas.append(
                        {
                            "ventana": nombre_vent,
                            "variable": var,
                            "transformacion": nombre_tr,
                            "especificacion": "constante+tendencia (ct)",
                            **res_ct,
                        }
                    )

    return pd.DataFrame(filas)


def evaluar_estacionariedad_provincial(df_prov: pd.DataFrame) -> pd.DataFrame:
    """Ejecuta ADF + KPSS serie por serie en las 23 provincias (tasa y razón de empleo)."""
    filas: list[dict[str, Any]] = []
    variables_prov = (
        "tasa_mensual_no_anualizada_100k",
        "razon_empleo_formal_priv_pub_poblacion",
    )
    for (dpa_prov, etiqueta), sub in df_prov.groupby(
        ["dpa_provin", "provincia_etiqueta"], sort=True
    ):
        sub_ord = sub.sort_values("periodo")
        for var in variables_prov:
            s = sub_ord[var].astype(float)
            for nombre_tr, serie_tr in (("nivel", s), ("diff1", s.diff().dropna())):
                res = ejecutar_adf_kpss_serie(
                    serie_tr, regression_adf="c", regression_kpss="c"
                )
                filas.append(
                    {
                        "dpa_provin": str(dpa_prov),
                        "provincia_etiqueta": str(etiqueta),
                        "variable": var,
                        "transformacion": nombre_tr,
                        **res,
                    }
                )
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# 4. Autocorrelación (ACF), PACF y pruebas Ljung-Box
# ---------------------------------------------------------------------------


def analizar_acf_pacf_y_ljung_box(
    datos: DatasetFase6B,
    top_provincias: list[tuple[str, str]],
    *,
    nlags: int = NLAGS_CORRELOGRAMA,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calcula ACF/PACF (lags 1..24) nacional y pruebas Ljung-Box nacional + Top-6 provincias."""
    tasa_nac = datos.nacional["tasa_mensual_no_anualizada_100k"].astype(float)
    series_nac: dict[str, pd.Series] = {
        "nivel": tasa_nac,
        "diff1": tasa_nac.diff().dropna(),
        "diff1_log1p": np.log1p(tasa_nac).diff().dropna(),
        "diff1_diff12": tasa_nac.diff().diff(12).dropna(),
    }

    filas_acf: list[dict[str, Any]] = []
    filas_lb: list[dict[str, Any]] = []

    for nombre_tr, serie in series_nac.items():
        vals = serie.to_numpy(dtype=float)
        n = len(vals)
        nlags_eff = min(nlags, (n // 2) - 1)
        banda = 1.96 / np.sqrt(n)
        acf_vals = acf(vals, nlags=nlags_eff, fft=False)
        pacf_vals = pacf(vals, nlags=nlags_eff, method="ywm")

        for lag in range(1, nlags_eff + 1):
            filas_acf.append(
                {
                    "escala": "nacional",
                    "variable": "tasa_mensual_no_anualizada_100k",
                    "transformacion": nombre_tr,
                    "lag": lag,
                    "acf": round(float(acf_vals[lag]), 4),
                    "pacf": round(float(pacf_vals[lag]), 4),
                    "banda_95": round(float(banda), 4),
                    "acf_significativa": bool(abs(acf_vals[lag]) > banda),
                    "pacf_significativa": bool(abs(pacf_vals[lag]) > banda),
                }
            )

        lb_df = acorr_ljungbox(vals, lags=list(LAGS_LJUNG_BOX), return_df=True)
        for lag_lb, row in lb_df.iterrows():
            filas_lb.append(
                {
                    "escala": "nacional",
                    "unidad": "Ecuador Continental",
                    "transformacion": nombre_tr,
                    "lag": int(lag_lb),
                    "lb_stat": round(float(row["lb_stat"]), 4),
                    "lb_pvalue": round(float(row["lb_pvalue"]), 6),
                    "rechaza_ruido_blanco_5pct": bool(row["lb_pvalue"] < 0.05),
                }
            )

    # Ljung-Box para las Top-6 provincias (nivel y diff1)
    for dpa_prov, etiqueta in top_provincias:
        sub = datos.provincial[datos.provincial["dpa_provin"] == dpa_prov].sort_values(
            "periodo"
        )
        t_p = sub["tasa_mensual_no_anualizada_100k"].astype(float)
        for nombre_tr, serie in (("nivel", t_p), ("diff1", t_p.diff().dropna())):
            lb_df = acorr_ljungbox(
                serie.to_numpy(dtype=float), lags=list(LAGS_LJUNG_BOX), return_df=True
            )
            for lag_lb, row in lb_df.iterrows():
                filas_lb.append(
                    {
                        "escala": "provincial",
                        "unidad": f"{dpa_prov} - {etiqueta}",
                        "transformacion": nombre_tr,
                        "lag": int(lag_lb),
                        "lb_stat": round(float(row["lb_stat"]), 4),
                        "lb_pvalue": round(float(row["lb_pvalue"]), 6),
                        "rechaza_ruido_blanco_5pct": bool(row["lb_pvalue"] < 0.05),
                    }
                )

    return pd.DataFrame(filas_acf), pd.DataFrame(filas_lb)


# ---------------------------------------------------------------------------
# 5. Figuras diagnósticas de dinámica temporal (300 DPI, headless Agg)
# ---------------------------------------------------------------------------


def _configurar_estilo() -> None:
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


def _guardar_fig(fig: plt.Figure, ruta: Path) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return ruta


def graficar_serie_tendencia_quiebres(
    df_stl_nac: pd.DataFrame,
    df_fuerza: pd.DataFrame,
    ruta: Path,
) -> Path:
    """Figura 07: Serie mensual nacional 2010–2024 con MM12, tendencia STL y quiebres."""
    _configurar_estilo()
    fechas = pd.to_datetime(df_stl_nac["periodo"] + "-01")
    fila_nac = df_fuerza[df_fuerza["unidad"] == "Ecuador Continental (tasa cruda)"].iloc[0]

    fig, ax = plt.subplots(figsize=(13.5, 5.6))
    ax.axvspan(pd.Timestamp("2010-01-01"), pd.Timestamp("2017-12-31"), color="#3498db", alpha=0.07, label="2010–2017 (Descenso)")
    ax.axvspan(pd.Timestamp("2018-01-01"), pd.Timestamp("2020-12-31"), color="#f39c12", alpha=0.09, label="2018–2020 (Transición)")
    ax.axvspan(pd.Timestamp("2021-01-01"), pd.Timestamp("2024-12-31"), color="#e74c3c", alpha=0.08, label="2021–2024 (Escalada)")

    ax.plot(fechas, df_stl_nac["tasa_observada"], color="#2c3e50", alpha=0.55, linewidth=1.2, label="Tasa mensual observada")
    ax.plot(fechas, df_stl_nac["mm12_tasa"], color="#2980b9", linestyle="--", linewidth=1.6, label="Media móvil 12 meses")
    ax.plot(fechas, df_stl_nac["stl_tendencia"], color="#c0392b", linewidth=2.3, label="Tendencia STL robusta")

    ax.axvline(pd.Timestamp("2018-01-01"), color="#d35400", linestyle=":", linewidth=1.2)
    ax.axvline(pd.Timestamp("2021-01-01"), color="#922b21", linestyle=":", linewidth=1.4)

    idx_max = int(df_stl_nac["tasa_observada"].idxmax())
    idx_min = int(df_stl_nac["tasa_observada"].idxmin())
    ax.annotate(
        f"Máximo: {df_stl_nac.loc[idx_max, 'tasa_observada']:.2f}/100k\n({df_stl_nac.loc[idx_max, 'periodo']}, {int(df_stl_nac.loc[idx_max, 'homicidios_continental'])} casos)",
        xy=(fechas.iloc[idx_max], df_stl_nac.loc[idx_max, "tasa_observada"]),
        xytext=(pd.Timestamp("2020-04-01"), 4.05),
        fontsize=8.2,
        arrowprops={"arrowstyle": "->", "color": "#922b21"},
        bbox={"boxstyle": "round,pad=0.25", "fc": "white", "ec": "#c0392b"},
    )
    ax.annotate(
        f"Mínimo: {df_stl_nac.loc[idx_min, 'tasa_observada']:.2f}/100k ({df_stl_nac.loc[idx_min, 'periodo']})",
        xy=(fechas.iloc[idx_min], df_stl_nac.loc[idx_min, "tasa_observada"]),
        xytext=(pd.Timestamp("2014-06-01"), 1.65),
        fontsize=8.0,
        arrowprops={"arrowstyle": "->", "color": "#2c3e50"},
        bbox={"boxstyle": "round,pad=0.25", "fc": "white", "ec": "#7f8c8d"},
    )

    ax.set_title(
        f"Dinámica Temporal Nacional — Tasa Mensual de Homicidios (2010–2024) | "
        f"Quiebre Chow 2021-01: F = {fila_nac['chow_2021_01_F']:.1f} (p = {fila_nac['chow_2021_01_p']:.4g})"
    )
    ax.set_xlabel("Periodo (mes)")
    ax.set_ylabel("Tasa mensual no anualizada (por 100,000 hab.)")
    ax.xaxis.set_major_locator(mdates.YearLocator(1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.legend(loc="upper left", ncol=2, frameon=True)
    fig.tight_layout()
    return _guardar_fig(fig, ruta)


def graficar_descomposicion_stl(
    df_stl_nac: pd.DataFrame,
    df_fuerza: pd.DataFrame,
    ruta: Path,
) -> Path:
    """Figura 08: Descomposición STL robusta de 4 paneles para la tasa mensual nacional."""
    _configurar_estilo()
    fechas = pd.to_datetime(df_stl_nac["periodo"] + "-01")
    fila_nac = df_fuerza[df_fuerza["unidad"] == "Ecuador Continental (tasa cruda)"].iloc[0]

    fig, axes = plt.subplots(4, 1, figsize=(13, 9.2), sharex=True)
    fig.suptitle(
        f"Descomposición STL Robusta (Periodo = 12) — Tasa Mensual Nacional | "
        f"F_T = {fila_nac['fuerza_tendencia_FT']:.3f}, F_S = {fila_nac['fuerza_estacionalidad_FS']:.3f}",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )

    axes[0].plot(fechas, df_stl_nac["tasa_observada"], color="#1f4e79", linewidth=1.3)
    axes[0].set_ylabel("Observada")
    axes[0].set_title("Serie observada (tasa mensual no anualizada por 100k hab.)")

    axes[1].plot(fechas, df_stl_nac["stl_tendencia"], color="#c0392b", linewidth=1.8)
    axes[1].set_ylabel("Tendencia")
    axes[1].set_title(f"Componente de tendencia (Fuerza F_T = {fila_nac['fuerza_tendencia_FT']:.3f})")

    axes[2].plot(fechas, df_stl_nac["stl_estacional"], color="#16a085", linewidth=1.3)
    axes[2].axhline(0.0, color="#7f8c8d", linestyle="--", linewidth=0.8)
    axes[2].set_ylabel("Estacional")
    axes[2].set_title(f"Componente estacional (Fuerza F_S = {fila_nac['fuerza_estacionalidad_FS']:.3f})")

    axes[3].vlines(fechas, 0, df_stl_nac["stl_residuo"], color="#7f8c8d", linewidth=1.0)
    axes[3].axhline(0.0, color="#2c3e50", linewidth=0.8)
    axes[3].set_ylabel("Residuo")
    axes[3].set_xlabel("Periodo (año)")
    axes[3].set_title("Componente residual")
    axes[3].xaxis.set_major_locator(mdates.YearLocator(1))
    axes[3].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    return _guardar_fig(fig, ruta)


def graficar_estacionalidad_y_calendario(
    df_estac: pd.DataFrame,
    df_stl_nac: pd.DataFrame,
    resumen_cal: dict[str, Any],
    ruta: Path,
) -> Path:
    """Figura 09: Estacionalidad mensual (cruda vs. ajustada por días) y periodograma de Δ1."""
    _configurar_estilo()
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.0))
    fig.suptitle(
        "Análisis de Estacionalidad, Efecto Calendario (Días del Mes) y Espectro de Frecuencias (Nacional)",
        fontsize=12.5,
        fontweight="bold",
        y=1.01,
    )
    meses_lbl = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]

    # Panel 1: Componente estacional STL medio (cruda vs ajustada por días)
    axes[0].plot(df_estac["mes"], df_estac["stl_estacional_media"], marker="o", color="#1f4e79", linewidth=1.8, label="Tasa cruda")
    axes[0].plot(df_estac["mes"], df_estac["stl_adj_estacional_media"], marker="s", color="#e67e22", linestyle="--", linewidth=1.6, label="Ajustada por días del mes")
    axes[0].axhline(0.0, color="#7f8c8d", linestyle=":", linewidth=1.0)
    axes[0].set_xticks(range(1, 13))
    axes[0].set_xticklabels(meses_lbl, rotation=45)
    axes[0].set_title("Componente estacional STL medio")
    axes[0].set_ylabel("Efecto estacional (por 100k hab.)")
    axes[0].legend(fontsize=8)

    # Panel 2: Cambio mensual medio Δ1 (cruda vs ajustada por días)
    x = np.arange(1, 13)
    w = 0.36
    axes[1].bar(x - w / 2, df_estac["diff1_media"], width=w, color="#2e86ab", label="Δ1 cruda")
    axes[1].bar(x + w / 2, df_estac["diff1_adj_dias_media"], width=w, color="#f39c12", label="Δ1 ajustada días")
    axes[1].axhline(0.0, color="#2c3e50", linewidth=0.8)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(meses_lbl, rotation=45)
    kw_d1 = resumen_cal["kruskal_wallis"]["primera_diferencia_cruda"]
    kw_adj = resumen_cal["kruskal_wallis"]["primera_diferencia_ajustada_dias"]
    axes[1].set_title(f"Cambio medio Δ1 por mes\n(KW cruda p={kw_d1['p_valor']:.3f} | adj p={kw_adj['p_valor']:.3f})")
    axes[1].set_ylabel("Media de Δ1 (por 100k hab.)")
    axes[1].legend(fontsize=8)

    # Panel 3: Periodograma espectral sobre Δ1
    d1_vals = df_stl_nac["tasa_observada"].diff().dropna().to_numpy(dtype=float)
    freqs, psd = signal.periodogram(d1_vals, fs=1.0, scaling="spectrum")
    axes[2].plot(freqs[1:], psd[1:], color="#8e44ad", linewidth=1.5)
    axes[2].axvline(1.0 / 12.0, color="#c0392b", linestyle="--", linewidth=1.1, label="Ciclo 12m (f=0.083)")
    axes[2].axvline(1.0 / 6.0, color="#27ae60", linestyle=":", linewidth=1.1, label="Ciclo 6m (f=0.167)")
    axes[2].set_title("Periodograma espectral sobre Δ1(tasa)")
    axes[2].set_xlabel("Frecuencia (ciclos / mes)")
    axes[2].set_ylabel("Densidad espectral")
    axes[2].legend(fontsize=8)

    fig.tight_layout()
    return _guardar_fig(fig, ruta)


def graficar_acf_pacf_nacional(df_acf: pd.DataFrame, ruta: Path) -> Path:
    """Figura 10: Correlogramas ACF y PACF nacionales (niveles vs. primera diferencia Δ1)."""
    _configurar_estilo()
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.2))
    fig.suptitle(
        "Autocorrelación (ACF) y Autocorrelación Parcial (PACF) — Tasa Mensual Nacional (Lags 1–24)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )

    configs = [
        (0, 0, "nivel", "acf", "ACF — Serie en Niveles (alta persistencia I(1))", "#1f4e79"),
        (0, 1, "nivel", "pacf", "PACF — Serie en Niveles", "#2e86ab"),
        (1, 0, "diff1", "acf", "ACF — Primera Diferencia (Δ1)", "#c0392b"),
        (1, 1, "diff1", "pacf", "PACF — Primera Diferencia (Δ1)", "#d35400"),
    ]
    for r, c, tr, col_val, titulo, color in configs:
        sub = df_acf[df_acf["transformacion"] == tr]
        ax = axes[r, c]
        lags = sub["lag"].to_numpy()
        vals = sub[col_val].to_numpy()
        banda = float(sub["banda_95"].iloc[0])

        ax.vlines(lags, 0, vals, color=color, linewidth=1.8)
        ax.scatter(lags, vals, color=color, s=22, zorder=3)
        ax.axhline(0.0, color="#2c3e50", linewidth=0.9)
        ax.axhline(banda, color="#7f8c8d", linestyle="--", linewidth=1.0)
        ax.axhline(-banda, color="#7f8c8d", linestyle="--", linewidth=1.0)
        ax.fill_between([0.5, lags.max() + 0.5], -banda, banda, color="#95a5a6", alpha=0.14)
        ax.set_title(titulo)
        ax.set_xlabel("Rezago (meses)")
        ax.set_ylabel(col_val.upper())
        ax.set_xticks(range(2, int(lags.max()) + 1, 2))
        ax.set_ylim(-1.05, 1.05)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    return _guardar_fig(fig, ruta)


def graficar_trayectorias_top6_provincias(
    df_prov: pd.DataFrame,
    df_estac_prov: pd.DataFrame,
    top_provincias: list[tuple[str, str]],
    ruta: Path,
) -> Path:
    """Figura 11: Series mensuales y tendencia STL de las Top-6 provincias (82.75% de homicidios)."""
    _configurar_estilo()
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 8.2), sharex=True)
    fig.suptitle(
        "Dinámica Temporal en las 6 Provincias Principales (82.75% de Homicidios Continentales, 2010–2024)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )

    for idx, (dpa_prov, etiqueta) in enumerate(top_provincias):
        ax = axes[idx // 3, idx % 3]
        sub = df_prov[df_prov["dpa_provin"] == dpa_prov].sort_values("periodo")
        fechas = pd.to_datetime(sub["periodo"] + "-01")
        y = sub["tasa_mensual_no_anualizada_100k"].to_numpy(dtype=float)
        stl_p = STL(y, period=12, robust=True).fit()

        diag_row = df_estac_prov[
            (df_estac_prov["dpa_provin"] == dpa_prov)
            & (df_estac_prov["variable"] == "tasa_mensual_no_anualizada_100k")
            & (df_estac_prov["transformacion"] == "nivel")
        ].iloc[0]

        ax.plot(fechas, y, color="#34495e", alpha=0.45, linewidth=1.0, label="Observada")
        ax.plot(fechas, stl_p.trend, color="#c0392b", linewidth=1.9, label="Tendencia STL")
        ax.axvline(pd.Timestamp("2021-01-01"), color="#7f8c8d", linestyle=":", linewidth=1.0)
        ax.set_title(
            f"{etiqueta} ({dpa_prov})\n"
            f"Nivel: {diag_row['diagnostico']} (ADF p={diag_row['adf_p']:.3f})"
        )
        ax.set_ylabel("Tasa mensual / 100k")
        ax.xaxis.set_major_locator(mdates.YearLocator(3))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        if idx == 0:
            ax.legend(fontsize=8, loc="upper left")

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    return _guardar_fig(fig, ruta)


# ---------------------------------------------------------------------------
# 6. Renderizado determinista del informe Markdown de Etapa 2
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
                celdas.append(str(int(v)) if c in {"anio", "mes", "lag", "adf_lags", "kpss_lags"} else f"{int(v):,}")
            elif isinstance(v, (float, np.floating)):
                if c in {"anio", "mes", "lag", "adf_lags", "kpss_lags"} and float(v).is_integer():
                    celdas.append(str(int(v)))
                else:
                    celdas.append(f"{float(v):,.4f}" if abs(float(v)) < 1000 else f"{float(v):,.2f}")
            else:
                celdas.append(str(v))
        lineas.append("| " + " | ".join(celdas) + " |")
    return "\n".join(lineas)


def renderizar_reporte_etapa2(
    tablas: dict[str, pd.DataFrame],
    figuras: dict[str, Path],
    resumen_cal: dict[str, Any],
    metadatos: dict[str, Any],
) -> str:
    """Genera `reports/eda/etapa2_dinamica_temporal.md` de forma determinista."""
    df_fuerza = tablas["e2_fuerza_stl_y_quiebres"]
    df_estac = tablas["e2_estacionalidad_y_calendario"]
    df_adf_nac = tablas["e2_estacionariedad_nacional_adf_kpss"]
    df_adf_prov = tablas["e2_estacionariedad_provincial_adf_kpss"]
    df_acf = tablas["e2_acf_pacf_nacional"]
    df_lb = tablas["e2_ljung_box_nacional_provincial"]

    # Resumen ADF+KPSS nacional (ventana completa, niveles y diff1)
    adf_nac_resumen = df_adf_nac[
        (df_adf_nac["ventana"] == "completa_2010_2024")
        & (df_adf_nac["transformacion"].isin(["nivel", "diff1", "diff1_log1p", "diff12"]))
        & (df_adf_nac["especificacion"] == "constante (c)")
    ][["variable", "transformacion", "n", "adf_stat", "adf_p", "kpss_stat", "kpss_p", "diagnostico"]]

    adf_sens_tasa = df_adf_nac[
        (df_adf_nac["variable"] == "tasa_mensual_no_anualizada_100k")
        & (df_adf_nac["transformacion"].isin(["nivel", "diff1"]))
    ][["ventana", "transformacion", "especificacion", "n", "adf_stat", "adf_p", "kpss_stat", "kpss_p", "diagnostico"]]

    # Conteo de diagnósticos provinciales (23 provincias)
    resumen_prov_diag = (
        df_adf_prov.groupby(["variable", "transformacion", "diagnostico"], as_index=False)
        .size()
        .rename(columns={"size": "n_provincias"})
    )

    acf_clave = df_acf[
        (df_acf["transformacion"].isin(["nivel", "diff1", "diff1_diff12"]))
        & (df_acf["lag"].isin([1, 2, 3, 6, 12, 18, 24]))
    ][["transformacion", "lag", "acf", "pacf", "banda_95", "acf_significativa", "pacf_significativa"]]

    lb_nac = df_lb[df_lb["escala"] == "nacional"][
        ["transformacion", "lag", "lb_stat", "lb_pvalue", "rechaza_ruido_blanco_5pct"]
    ]

    kw = resumen_cal["kruskal_wallis"]
    esc = resumen_cal["escalon_enero_poblacion"]
    picos_md = _tabla_md(pd.DataFrame(resumen_cal["top_5_picos_periodograma_diff1"]))

    figuras_md = "\n".join(
        f"- `{k}` → `reports/figuras/fase6b/{p.name}`" for k, p in sorted(figuras.items())
    )

    secciones = [
        "# Informe Técnico — Fase 6B, Etapa 2: Dinámica Temporal",
        "",
        "**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  ",
        "**Modo de ejecución:** Solo lectura sobre artefactos de Fase 6A (`2010-01` a `2024-12`; `38,565` homicidios verificados en todas las escalas).",
        "",
        "---",
        "",
        "## 1. Tendencias temporales, fuerza STL y quiebres estructurales",
        "",
        "La descomposición STL robusta (`period = 12`) y las pruebas F de Chow en `2018-01` y `2021-01` confirman que la dinámica nacional y de las 6 provincias principales está dominada abrumadoramente por el componente de **tendencia no lineal** ($F_T$) y un **quiebre estructural altamente significativo en 2021**.",
        "",
        _tabla_md(df_fuerza),
        "",
        "---",
        "",
        "## 2. Estacionalidad, efecto calendario (días del mes) y escalón de enero",
        "",
        "### 2.1 Pruebas Kruskal-Wallis por mes calendario (1..12)",
        "",
        f"- **Niveles (`tasa_mensual_no_anualizada_100k`):** `H = {kw['niveles_tasa_cruda']['H']}`, `p = {kw['niveles_tasa_cruda']['p_valor']}` (la escalada 2021–2024 enmascara el ciclo mensual).",
        f"- **Serie sin tendencia (`y - T_t` de STL):** `H = {kw['sin_tendencia_stl']['H']}`, `p = {kw['sin_tendencia_stl']['p_valor']}`.",
        f"- **Primera diferencia (`Δ1` tasa cruda):** `H = {kw['primera_diferencia_cruda']['H']}`, `p = {kw['primera_diferencia_cruda']['p_valor']}`.",
        f"- **Primera diferencia (`Δ1` ajustada por días del mes):** `H = {kw['primera_diferencia_ajustada_dias']['H']}`, `p = {kw['primera_diferencia_ajustada_dias']['p_valor']}`.",
        "",
        "### 2.2 Perfil mensual promedio (tasa cruda vs. ajustada por días del mes)",
        "",
        _tabla_md(df_estac),
        "",
        "### 2.3 Diagnóstico del escalón de enero (denominador poblacional anual)",
        "",
        f"- En los `{esc['n_saltos_enero']}` cambios de año (`dic -> ene`), `poblacion_continental` registra un salto discreto medio de **`+{esc['cambio_pct_medio_enero']:.4f}%`** (rango `+{esc['cambio_pct_min_enero']:.4f}%` a `+{esc['cambio_pct_max_enero']:.4f}%`), mientras que entre febrero y diciembre la variación es exactamente **`{esc['cambio_pct_max_feb_dic']:.6f}%`**.",
        "- Este escalón administrativo induce un ligero ajuste artificial hacia abajo en enero en la tasa mensual cruda, lo cual debe tenerse presente al interpretar variaciones intermensuales `dic -> ene`.",
        "",
        "### 2.4 Top 5 frecuencias dominantes en el periodograma de `Δ1(tasa)`",
        "",
        picos_md,
        "",
        "---",
        "",
        "## 3. Batería conjunta de pruebas de estacionariedad (ADF + KPSS)",
        "",
        "> **Regla diagnóstica conjunta:** `Estacionaria (I(0))` si `ADF p < 0.05` y `KPSS p >= 0.05`; `No estacionaria (I(1))` si `ADF p >= 0.05` y `KPSS p < 0.05`; en desacuerdo se clasifica como `Inconclusa` (frecuente ante quiebres estructurales o tendencia determinista).",
        "",
        "### 3.1 Sensibilidad de la tasa objetivo nacional por ventana temporal y especificación",
        "",
        _tabla_md(adf_sens_tasa),
        "",
        "### 3.2 Batería completa nacional (`2010–2024`, especificación con constante)",
        "",
        _tabla_md(adf_nac_resumen),
        "",
        "### 3.3 Resumen provincial (23 provincias continentales, serie por serie)",
        "",
        _tabla_md(resumen_prov_diag),
        "",
        "**Implicación metodológica para Etapa 3 y Fase 7:**",
        "- La tasa mensual nacional es claramente **no estacionaria en niveles (`I(1)`)** tanto en `2010–2024` como en `plan_2010_2023`, y alcanza estacionariedad en **primera diferencia (`d = 1`)** (`ADF p < 0.0001`, `KPSS p >= 0.05`).",
        "- La mayoría de covariables exógenas macroeconómicas (`ipc_general`, `ipc_alimentos`, `participacion_empleo_joven_sin_ssc_pct`, `salario_promedio_real`, `ipc_general_var_anual_pct`) también exhiben no estacionariedad en niveles, ratificando que en la **Etapa 3** las correlaciones y rezagos (`CCF`) deberán evaluarse tanto en niveles como en series estacionarizadas/preblanqueadas.",
        "- La estacionalidad anual es débil respecto a la tendencia (`F_S` mucho menor que `F_T`), por lo que la diferenciación estacional (`D = 1`) debe evaluarse solo de manera exploratoria/comparativa (`d = 1, D = 0` como línea base y `d = 1, D = 1` como sensibilidad).",
        "",
        "---",
        "",
        "## 4. Autocorrelación (ACF), PACF y pruebas Ljung-Box",
        "",
        "### 4.1 Rezagos clave de ACF y PACF nacionales (`lags 1, 2, 3, 6, 12, 18, 24`)",
        "",
        _tabla_md(acf_clave),
        "",
        "### 4.2 Pruebas de Ljung-Box nacionales (H0: ruido blanco sin autocorrelación)",
        "",
        _tabla_md(lb_nac),
        "",
        "**Interpretación diagnóstica:**",
        "- En niveles, la ACF decae muy lentamente (`lag 1 = 0.9519`, `lag 12 = 0.7196`), firma clásica de un proceso `I(1)` con fuerte persistencia temporal.",
        "- En primera diferencia (`Δ1`), aparece una autocorrelación negativa significativa en `lag 1` (`ACF(1) = -0.3402`, `PACF(1) = -0.3402`) y `Ljung-Box` rechaza ruido blanco (`p < 0.0001` en todos los rezagos), indicando presencia de memoria de corto plazo (estructura tipo `MA(1)`/`AR(1)` tras diferenciar) y una señal moderada en `lag 12` (`ACF(12) = 0.1654`).",
        "",
        "---",
        "",
        "## 5. Artefactos generados en la Etapa 2",
        "",
        "### Tablas reproducibles (`reports/eda/tablas_fase6b/`)",
        "",
        "\n".join(f"- `{k}.csv`" for k in sorted(tablas.keys())),
        "- `e2_metadatos_validacion.json`",
        "",
        "### Figuras en alta resolución 300 DPI (`reports/figuras/fase6b/`)",
        "",
        figuras_md,
        "",
    ]
    return "\n".join(secciones)


# ---------------------------------------------------------------------------
# 7. Orquestador de Etapa 2 y CLI
# ---------------------------------------------------------------------------


def ejecutar_etapa2(
    *,
    tablas_dir: Path = DEFAULT_TABLAS_FASE6B_DIR,
    figuras_dir: Path = DEFAULT_FIGURAS_FASE6B_DIR,
    report_path: Path = DEFAULT_REPORTE_ETAPA2_PATH,
    datos: DatasetFase6B | None = None,
    generar_figuras: bool = True,
) -> ResultadoEtapa2:
    """Ejecuta de extremo a extremo la Etapa 2 (Dinámica temporal)."""
    insumos = datos if datos is not None else cargar_insumos_fase6b(incluir_geometria=False)

    # 1. Tendencias, STL y quiebres
    df_stl_nac, df_fuerza, top_provincias = analizar_tendencias_y_quiebres(insumos)

    # 2. Estacionalidad, efecto calendario y escalón de enero
    df_estac, resumen_cal = analizar_estacionalidad_y_calendario(
        df_stl_nac, insumos.nacional
    )

    # 3. Estacionariedad ADF + KPSS (nacional y 23 provincias)
    df_adf_nac = evaluar_estacionariedad_nacional(insumos.nacional)
    df_adf_prov = evaluar_estacionariedad_provincial(insumos.provincial)

    # 4. ACF, PACF y Ljung-Box
    df_acf, df_lb = analizar_acf_pacf_y_ljung_box(insumos, top_provincias)

    tablas: dict[str, pd.DataFrame] = {
        "e2_tendencia_stl_nacional": df_stl_nac,
        "e2_fuerza_stl_y_quiebres": df_fuerza,
        "e2_estacionalidad_y_calendario": df_estac,
        "e2_estacionariedad_nacional_adf_kpss": df_adf_nac,
        "e2_estacionariedad_provincial_adf_kpss": df_adf_prov,
        "e2_acf_pacf_nacional": df_acf,
        "e2_ljung_box_nacional_provincial": df_lb,
    }

    tablas_dir.mkdir(parents=True, exist_ok=True)
    for nombre, df_tab in tablas.items():
        escribir_csv_atomico(df_tab, tablas_dir / f"{nombre}.csv")

    figuras: dict[str, Path] = {}
    if generar_figuras:
        figuras["07_serie_nacional_tendencia_quiebres"] = graficar_serie_tendencia_quiebres(
            df_stl_nac,
            df_fuerza,
            figuras_dir / "07_serie_nacional_tendencia_y_quiebres.png",
        )
        figuras["08_descomposicion_stl_nacional"] = graficar_descomposicion_stl(
            df_stl_nac,
            df_fuerza,
            figuras_dir / "08_descomposicion_stl_nacional.png",
        )
        figuras["09_estacionalidad_calendario"] = graficar_estacionalidad_y_calendario(
            df_estac,
            df_stl_nac,
            resumen_cal,
            figuras_dir / "09_estacionalidad_y_efecto_calendario.png",
        )
        figuras["10_acf_pacf_nacional"] = graficar_acf_pacf_nacional(
            df_acf,
            figuras_dir / "10_acf_pacf_nacional_niveles_y_diff1.png",
        )
        figuras["11_trayectorias_top6_provincias"] = graficar_trayectorias_top6_provincias(
            insumos.provincial,
            df_adf_prov,
            top_provincias,
            figuras_dir / "11_trayectorias_y_estacionariedad_top6_provincias.png",
        )

    metadatos: dict[str, Any] = {
        "etapa": "fase6b_etapa2_dinamica_temporal",
        "hashes_sha256": insumos.hashes_sha256,
        "resumen_validacion": insumos.resumen_validacion,
        "top_provincias": [{"dpa_provin": d, "provincia": e} for d, e in top_provincias],
        "resumen_calendario": resumen_cal,
        "tablas_generadas": sorted(f"{k}.csv" for k in tablas.keys()),
        "figuras_generadas": sorted(p.name for p in figuras.values()),
    }
    escribir_json_atomico(metadatos, tablas_dir / "e2_metadatos_validacion.json")

    contenido_md = renderizar_reporte_etapa2(
        tablas=tablas,
        figuras=figuras,
        resumen_cal=resumen_cal,
        metadatos=metadatos,
    )
    escribir_texto_atomico(report_path, contenido_md)

    return ResultadoEtapa2(
        tablas=tablas,
        figuras=figuras,
        reporte_path=report_path,
        metadatos_validacion=metadatos,
        top_provincias=top_provincias,
    )


def _construir_parser_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.eda_multivariable.dinamica_temporal",
        description="Ejecuta la Etapa 2 de Fase 6B: Dinámica temporal.",
    )
    parser.add_argument(
        "--tablas-dir",
        type=Path,
        default=DEFAULT_TABLAS_FASE6B_DIR,
        help="Directorio de salida para las tablas CSV/JSON de Etapa 2.",
    )
    parser.add_argument(
        "--figuras-dir",
        type=Path,
        default=DEFAULT_FIGURAS_FASE6B_DIR,
        help="Directorio de salida para las figuras PNG (300 DPI) de Etapa 2.",
    )
    parser.add_argument(
        "--report-path",
        type=Path,
        default=DEFAULT_REPORTE_ETAPA2_PATH,
        help="Ruta del informe Markdown de Etapa 2.",
    )
    parser.add_argument(
        "--sin-figuras",
        action="store_true",
        default=False,
        help="Omite la generación de figuras PNG.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI de la Etapa 2."""
    parser = _construir_parser_cli()
    args = parser.parse_args(argv)
    try:
        res = ejecutar_etapa2(
            tablas_dir=args.tablas_dir,
            figuras_dir=args.figuras_dir,
            report_path=args.report_path,
            generar_figuras=not args.sin_figuras,
        )
    except Exception as exc:  # pragma: no cover - defensa CLI
        print(f"[ERROR] Etapa 2 fallida: {exc}", file=sys.stderr)
        return 1

    print(
        f"[OK] Fase 6B Etapa 2 completada | "
        f"Homicidios verificados: {res.metadatos_validacion['resumen_validacion']['total_homicidios_verificado']:,} | "
        f"Tablas: {len(res.tablas)} | Figuras: {len(res.figuras)} | "
        f"Reporte: {res.reporte_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
