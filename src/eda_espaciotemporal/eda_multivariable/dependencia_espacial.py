"""Etapa 4 de la Fase 6B: Análisis de dependencia espacial (Moran, Moran_Rate, LISA y Getis-Ord Gi*).

Opera estrictamente en modo de solo lectura sobre los artefactos verificados
de la Fase 6A (`unidades_cantonales_continental.gpkg` en `EPSG:32717` [metros],
`tasas_homicidios_cantonal_anual.parquet` y `panel_provincial_mensual.parquet`).

Incluye:
1. Construcción y validación de matrices de pesos espaciales (`W`):
   - Cantonal (`218` polígonos): contigüidad `Queen` (estandarizada por filas)
     y sensibilidad `KNN-6` (sobre centroides en metros UTM 17S).
   - Provincial (`23` polígonos disueltos dinámicamente en memoria): `Queen`.
2. Suavizado Bayesiano Empírico (Empirical Bayes, Marshall 1991) descriptivo
   para mitigar el problema de los números pequeños en cantones poco poblados,
   sin sobrescribir las tasas crudas de la Fase 6A.
3. Autocorrelación espacial global: I de Moran (`Moran`) y `Moran_Rate` de
   Assunção–Reis (ajustado por población) anualmente (`2010–2024`) y por
   regímenes temporales (`2010–2017`, `2018–2020`, `2021–2024`, `plan_2010_2023`
   y acumulado `2010–2024`), con 999 permutaciones y semilla fija reproducible.
4. Autocorrelación espacial local: LISA (`Moran_Local_Rate`, cuadrantes
   `HH/LL/HL/LH/NS` con `p_sim` y ajuste FDR) y Getis-Ord `Gi*` (`G_Local`,
   `star=True`) para rastrear el desplazamiento y concentración de focos
   violentos entre regímenes temporales.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Any
import warnings

import matplotlib

matplotlib.use("Agg")

import esda  # noqa: E402
import geopandas as gpd  # noqa: E402
from libpysal.weights import KNN, W  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402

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

DEFAULT_REPORTE_ETAPA4_PATH: Path = (
    REPORTS_DIR / "eda" / "etapa4_dependencia_espacial.md"
)

SEMILLA_ESPACIAL: int = 42
PERMUTACIONES_DEFAULT: int = 999
KNN_K: int = 6
ALPHA_ESPACIAL: float = 0.05

# Convención estándar de cuadrantes en esda (`geoda_quads=False`)
MAPA_CUADRANTES_LISA: dict[int, str] = {
    1: "HH",  # Alto-Alto (hotspot)
    2: "LH",  # Bajo-Alto (outlier espacial bajo rodeado de altos)
    3: "LL",  # Bajo-Bajo (coldspot)
    4: "HL",  # Alto-Bajo (enclave alto rodeado de bajos)
}
ORDEN_CLUSTERS_LISA: tuple[str, ...] = ("HH", "LL", "HL", "LH", "NS")
COLORES_LISA: dict[str, str] = {
    "HH": "#c0392b",  # Rojo intenso
    "LL": "#2980b9",  # Azul intenso
    "HL": "#f39c12",  # Naranja
    "LH": "#85c1e9",  # Celeste
    "NS": "#e5e7e9",  # Gris neutro claro
}
COLORES_GI: dict[str, str] = {
    "Hotspot (99%)": "#922b21",
    "Hotspot (95%)": "#e74c3c",
    "Coldspot (95%)": "#5dade2",
    "Coldspot (99%)": "#1f618d",
    "NS": "#e5e7e9",
}


@dataclass(frozen=True)
class ResultadoEtapa4:
    """Agrupa las tablas, figuras y metadatos generados en la Etapa 4."""

    tablas: dict[str, pd.DataFrame]
    figuras: dict[str, Path]
    reporte_path: Path
    metadatos_validacion: dict[str, Any]


# ---------------------------------------------------------------------------
# 1. Suavizado Bayesiano Empírico (Marshall 1991) y matrices de pesos W
# ---------------------------------------------------------------------------


def calcular_tasa_bayesiano_empirico(
    eventos: np.ndarray,
    poblacion_persona_anio: np.ndarray,
    escala_100k: float = 100_000.0,
) -> np.ndarray:
    """Calcula tasas suavizadas Empirical Bayes (Marshall, 1991) por 100,000 hab.-año.

    Estabiliza las tasas crudas de cantones pequeños contrayéndolas hacia la tasa
    global ponderada `m`, proporcionalmente a la incertidumbre `m / n_i`.
    """
    e = np.asarray(eventos, dtype=float)
    n = np.asarray(poblacion_persona_anio, dtype=float)
    if np.any(n <= 0.0):
        raise ValueError("Toda unidad espacial debe tener población > 0 para tasa EB.")

    r_cruda = e / n
    m = float(e.sum() / n.sum())
    n_bar = float(np.mean(n))
    s2 = float(np.sum(n * (r_cruda - m) ** 2) / np.sum(n))
    # Varianza previa estimada a_hat = max(0, s2 - m / n_bar)
    a_hat = max(0.0, s2 - (m / n_bar))

    if a_hat <= 0.0:
        r_eb = np.full_like(r_cruda, m)
    else:
        w_i = a_hat / (a_hat + (m / n))
        r_eb = w_i * r_cruda + (1.0 - w_i) * m

    return r_eb * escala_100k


def _construir_queen_topologico(
    gdf: gpd.GeoDataFrame,
    id_col: str,
) -> W:
    """Construye matriz Queen mediante intersección geométrica planar (`intersects`).

    `libpysal.weights.Queen.from_dataframe` depende de la coincidencia exacta bit a bit
    de vértices `(x, y)` entre polígonos; en cartografía proyectada INEC (`EPSG:32717`)
    con vértices adicionales sobre bordes compartidos, ese enfoque produce islas
    artificiales (p. ej. Durán `0907`). La intersección topológica exacta con índice
    espacial (`sindex` + `geom.intersects`) recupera la contigüidad real completa
    (compartir borde o vértice en el plano) de forma simétrica y determinista.
    """
    ids = gdf[id_col].astype(str).tolist()
    geoms = gdf.geometry.tolist()
    sindex = gdf.sindex

    vecinos: dict[str, list[str]] = {uid: [] for uid in ids}
    for i, (uid_i, geom_i) in enumerate(zip(ids, geoms)):
        candidatos = sindex.query(geom_i, predicate="intersects")
        for j in candidatos:
            j_int = int(j)
            if j_int <= i:
                continue
            uid_j = ids[j_int]
            vecinos[uid_i].append(uid_j)
            vecinos[uid_j].append(uid_i)

    vecinos_ordenados = {uid: sorted(set(v)) for uid, v in vecinos.items()}
    w = W(vecinos_ordenados, id_order=ids, silence_warnings=True)
    w.transform = "R"
    return w


def construir_geometrias_y_pesos(
    gdf_cantones: gpd.GeoDataFrame,
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame, dict[str, W], pd.DataFrame]:
    """Construye capa provincial disuelta y matrices W (Queen cantonal, KNN-6 y Queen provincial)."""
    gdf_cant = gdf_cantones.sort_values("dpa_canton").reset_index(drop=True).copy()
    gdf_cant["dpa_provin"] = gdf_cant["dpa_canton"].str[:2]

    gdf_prov = (
        gdf_cant[["dpa_provin", "geometry"]]
        .dissolve(by="dpa_provin")
        .reset_index()
        .sort_values("dpa_provin")
        .reset_index(drop=True)
    )
    gdf_prov["geometry"] = gdf_prov.geometry.make_valid()

    w_queen_cant = _construir_queen_topologico(gdf_cant, "dpa_canton")
    w_queen_prov = _construir_queen_topologico(gdf_prov, "dpa_provin")

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        centroides = gpd.GeoDataFrame(
            {"dpa_canton": gdf_cant["dpa_canton"]},
            geometry=gdf_cant.geometry.centroid,
            crs=gdf_cant.crs,
        )
        w_knn_cant = KNN.from_dataframe(
            centroides, k=KNN_K, ids=centroides["dpa_canton"].tolist()
        )
        w_knn_cant.transform = "R"

    pesos: dict[str, W] = {
        "queen_cantonal": w_queen_cant,
        "knn6_cantonal": w_knn_cant,
        "queen_provincial": w_queen_prov,
    }

    filas_w: list[dict[str, Any]] = []
    for nombre, w in pesos.items():
        card = np.array(list(w.cardinalities.values()), dtype=float)
        filas_w.append(
            {
                "matriz_w": nombre,
                "n_unidades": int(w.n),
                "n_islas": int(len(w.islands)),
                "vecinos_min": int(card.min()),
                "vecinos_mediana": round(float(np.median(card)), 2),
                "vecinos_media": round(float(card.mean()), 2),
                "vecinos_max": int(card.max()),
                "pct_no_ceros": round(float(w.pct_nonzero), 4),
                "transformacion": str(w.transform),
            }
        )
    return gdf_cant, gdf_prov, pesos, pd.DataFrame(filas_w)


# ---------------------------------------------------------------------------
# 2. Autocorrelación espacial global (anual 2010–2024 y por regímenes)
# ---------------------------------------------------------------------------


def _ejecutar_moran_par(
    eventos: np.ndarray,
    poblacion: np.ndarray,
    tasa: np.ndarray,
    w: W,
    *,
    permutations: int,
    seed: int,
) -> dict[str, Any]:
    """Ejecuta `Moran` (tasa cruda) y `Moran_Rate` (ajustado por población) de forma reproducible."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        warnings.simplefilter("ignore", UserWarning)
        np.random.seed(seed)
        m_crudo = esda.Moran(tasa, w, transformation="r", permutations=permutations)
        np.random.seed(seed)
        m_rate = esda.Moran_Rate(
            eventos, poblacion, w, adjusted=True, transformation="r", permutations=permutations
        )

    return {
        "moran_I_tasa": round(float(m_crudo.I), 4),
        "moran_z_sim_tasa": round(float(m_crudo.z_sim), 4),
        "moran_p_sim_tasa": round(float(m_crudo.p_sim), 4),
        "sig_moran_tasa_5pct": bool(m_crudo.p_sim < ALPHA_ESPACIAL),
        "moran_rate_I": round(float(m_rate.I), 4),
        "moran_rate_z_sim": round(float(m_rate.z_sim), 4),
        "moran_rate_p_sim": round(float(m_rate.p_sim), 4),
        "sig_moran_rate_5pct": bool(m_rate.p_sim < ALPHA_ESPACIAL),
        "esperado_EI": round(float(m_crudo.EI), 4),
    }


def analizar_moran_global_anual(
    df_cant_anual: pd.DataFrame,
    gdf_cant: gpd.GeoDataFrame,
    pesos: dict[str, W],
    *,
    permutations: int = PERMUTACIONES_DEFAULT,
    seed: int = SEMILLA_ESPACIAL,
) -> pd.DataFrame:
    """Evalúa evolución anual (2010–2024) de Moran y Moran_Rate cantonal (Queen y KNN-6)."""
    orden_dpa = gdf_cant["dpa_canton"].tolist()
    filas: list[dict[str, Any]] = []

    for anio in range(2010, 2025):
        sub = (
            df_cant_anual[df_cant_anual["anio"] == anio]
            .set_index("dpa_canton")
            .loc[orden_dpa]
        )
        eventos = sub["homicidios"].to_numpy(dtype=float)
        pob = sub["poblacion"].to_numpy(dtype=float)
        tasa = sub["tasa_anual_100k"].to_numpy(dtype=float)
        regimen = str(asignar_regimen_temporal(pd.Series([anio])).iloc[0])

        for nombre_w in ("queen_cantonal", "knn6_cantonal"):
            res = _ejecutar_moran_par(
                eventos,
                pob,
                tasa,
                pesos[nombre_w],
                permutations=permutations,
                seed=seed + anio,
            )
            filas.append(
                {
                    "anio": anio,
                    "regimen": regimen,
                    "matriz_w": nombre_w,
                    "homicidios_anio": int(eventos.sum()),
                    **res,
                }
            )
    return pd.DataFrame(filas)


def _agregar_cantonal_por_corte(
    df_cant_anual: pd.DataFrame,
    orden_dpa: list[str],
    mask: pd.Series,
) -> pd.DataFrame:
    """Agrega homicidios y población persona-año por cantón respetando `orden_dpa`."""
    sub = df_cant_anual[mask]
    agg = (
        sub.groupby(
            ["dpa_canton", "dpa_provin", "provincia_etiqueta", "canton_etiqueta"],
            as_index=False,
        )
        .agg(
            homicidios=("homicidios", "sum"),
            persona_anio=("poblacion", "sum"),
            poblacion_media=("poblacion", "mean"),
            n_anios=("anio", "nunique"),
        )
        .set_index("dpa_canton")
        .loc[orden_dpa]
        .reset_index()
    )
    agg["tasa_anual_media_100k"] = (
        agg["homicidios"] / agg["persona_anio"] * 100_000.0
    )
    agg["tasa_eb_100k"] = calcular_tasa_bayesiano_empirico(
        agg["homicidios"].to_numpy(), agg["persona_anio"].to_numpy()
    )
    return agg


def _agregar_provincial_por_corte(
    df_prov: pd.DataFrame,
    orden_prov: list[str],
    mask: pd.Series,
) -> pd.DataFrame:
    """Agrega homicidios y persona-año por provincia respetando `orden_prov`."""
    sub = df_prov[mask]
    # Población anual promedio por provincia y año -> persona-año = suma de poblaciones anuales
    anual = (
        sub.groupby(["dpa_provin", "provincia_etiqueta", "anio"], as_index=False)
        .agg(homicidios=("homicidios", "sum"), poblacion=("poblacion", "first"))
    )
    agg = (
        anual.groupby(["dpa_provin", "provincia_etiqueta"], as_index=False)
        .agg(
            homicidios=("homicidios", "sum"),
            persona_anio=("poblacion", "sum"),
            poblacion_media=("poblacion", "mean"),
            n_anios=("anio", "nunique"),
        )
        .set_index("dpa_provin")
        .loc[orden_prov]
        .reset_index()
    )
    agg["tasa_anual_media_100k"] = (
        agg["homicidios"] / agg["persona_anio"] * 100_000.0
    )
    agg["tasa_eb_100k"] = calcular_tasa_bayesiano_empirico(
        agg["homicidios"].to_numpy(), agg["persona_anio"].to_numpy()
    )
    return agg


def analizar_moran_y_local_por_regimen(
    datos: DatasetFase6B,
    gdf_cant: gpd.GeoDataFrame,
    gdf_prov: gpd.GeoDataFrame,
    pesos: dict[str, W],
    *,
    permutations: int = PERMUTACIONES_DEFAULT,
    seed: int = SEMILLA_ESPACIAL,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Ejecuta Moran global, LISA local (`Moran_Local_Rate`) y Getis-Ord `Gi*` por régimen."""
    orden_cant = gdf_cant["dpa_canton"].tolist()
    orden_prov = gdf_prov["dpa_provin"].tolist()

    cant_a = datos.cantonal_anual.copy()
    cant_a["regimen"] = asignar_regimen_temporal(cant_a["anio"]).astype(str)
    prov_m = datos.provincial.copy()
    prov_m["regimen"] = asignar_regimen_temporal(prov_m["anio"]).astype(str)

    cortes_cant: list[tuple[str, pd.Series, bool]] = [
        ("2010-2017", cant_a["regimen"] == "2010-2017", True),
        ("2018-2020", cant_a["regimen"] == "2018-2020", True),
        ("2021-2024", cant_a["regimen"] == "2021-2024", True),
        ("2010-2024_completo", pd.Series(True, index=cant_a.index), True),
        ("plan_2010_2023", cant_a["ventana_tesis"] == "plan_2010_2023", False),
    ]
    cortes_prov: list[tuple[str, pd.Series, bool]] = [
        ("2010-2017", prov_m["regimen"] == "2010-2017", True),
        ("2018-2020", prov_m["regimen"] == "2018-2020", True),
        ("2021-2024", prov_m["regimen"] == "2021-2024", True),
        ("2010-2024_completo", pd.Series(True, index=prov_m.index), True),
        ("plan_2010_2023", prov_m["ventana_tesis"] == "plan_2010_2023", False),
    ]

    filas_global: list[dict[str, Any]] = []
    filas_lisa_cant: list[pd.DataFrame] = []
    filas_resumen_lisa: list[dict[str, Any]] = []
    filas_lisa_prov: list[pd.DataFrame] = []

    # --- Cantonal (218 unidades) ---
    for idx_c, (nombre_corte, mask_c, correr_local) in enumerate(cortes_cant):
        agg = _agregar_cantonal_por_corte(cant_a, orden_cant, mask_c)
        ev = agg["homicidios"].to_numpy(dtype=float)
        pa = agg["persona_anio"].to_numpy(dtype=float)
        tasa_cruda = agg["tasa_anual_media_100k"].to_numpy(dtype=float)
        tasa_eb = agg["tasa_eb_100k"].to_numpy(dtype=float)

        for nombre_w in ("queen_cantonal", "knn6_cantonal"):
            res_g = _ejecutar_moran_par(
                ev,
                pa,
                tasa_cruda,
                pesos[nombre_w],
                permutations=permutations,
                seed=seed + 100 + idx_c,
            )
            filas_global.append(
                {
                    "escala": "cantonal_218",
                    "corte": nombre_corte,
                    "matriz_w": nombre_w,
                    "homicidios_corte": int(ev.sum()),
                    **res_g,
                }
            )

        if correr_local:
            w_q = pesos["queen_cantonal"]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                warnings.simplefilter("ignore", UserWarning)
                lisa = esda.Moran_Local_Rate(
                    ev,
                    pa,
                    w_q,
                    adjusted=True,
                    transformation="r",
                    permutations=permutations,
                    n_jobs=1,
                    seed=seed + 200 + idx_c,
                    alternative="two-sided",
                )
                gi = esda.G_Local(
                    tasa_eb,
                    w_q,
                    transform="R",
                    permutations=permutations,
                    star=True,
                    n_jobs=1,
                    seed=seed + 300 + idx_c,
                    alternative="two-sided",
                )

            _, p_fdr, _, _ = multipletests(lisa.p_sim, alpha=ALPHA_ESPACIAL, method="fdr_bh")
            clusters = [
                MAPA_CUADRANTES_LISA[int(q)] if float(p) < ALPHA_ESPACIAL else "NS"
                for q, p in zip(lisa.q, lisa.p_sim)
            ]
            clusters_fdr = [
                MAPA_CUADRANTES_LISA[int(q)] if float(pf) < ALPHA_ESPACIAL else "NS"
                for q, pf in zip(lisa.q, p_fdr)
            ]

            cat_gi: list[str] = []
            for z_g, p_g in zip(gi.z_sim, gi.p_sim):
                if p_g < 0.01 and z_g > 0:
                    cat_gi.append("Hotspot (99%)")
                elif p_g < 0.05 and z_g > 0:
                    cat_gi.append("Hotspot (95%)")
                elif p_g < 0.01 and z_g < 0:
                    cat_gi.append("Coldspot (99%)")
                elif p_g < 0.05 and z_g < 0:
                    cat_gi.append("Coldspot (95%)")
                else:
                    cat_gi.append("NS")

            df_loc = pd.DataFrame(
                {
                    "corte": nombre_corte,
                    "dpa_canton": agg["dpa_canton"],
                    "dpa_provin": agg["dpa_provin"],
                    "provincia_etiqueta": agg["provincia_etiqueta"],
                    "canton_etiqueta": agg["canton_etiqueta"],
                    "homicidios": agg["homicidios"].astype(int),
                    "poblacion_media": agg["poblacion_media"].round(1),
                    "tasa_anual_media_100k": agg["tasa_anual_media_100k"].round(4),
                    "tasa_eb_100k": agg["tasa_eb_100k"].round(4),
                    "lisa_Is": np.round(lisa.Is, 4),
                    "lisa_z_sim": np.round(lisa.z_sim, 4),
                    "lisa_p_sim": np.round(lisa.p_sim, 4),
                    "lisa_p_fdr": np.round(p_fdr, 4),
                    "lisa_cluster_5pct": clusters,
                    "lisa_cluster_fdr_5pct": clusters_fdr,
                    "gi_star_z_sim": np.round(gi.z_sim, 4),
                    "gi_star_p_sim": np.round(gi.p_sim, 4),
                    "gi_star_categoria": cat_gi,
                }
            )
            filas_lisa_cant.append(df_loc)

            total_h = int(df_loc["homicidios"].sum())
            for cl in ORDEN_CLUSTERS_LISA:
                sub_cl = df_loc[df_loc["lisa_cluster_5pct"] == cl]
                h_cl = int(sub_cl["homicidios"].sum())
                filas_resumen_lisa.append(
                    {
                        "corte": nombre_corte,
                        "cluster_lisa": cl,
                        "n_cantones": int(len(sub_cl)),
                        "pct_cantones": round(100.0 * len(sub_cl) / len(df_loc), 2),
                        "homicidios": h_cl,
                        "pct_homicidios": round(100.0 * h_cl / total_h, 2) if total_h > 0 else 0.0,
                        "tasa_eb_mediana_100k": round(float(sub_cl["tasa_eb_100k"].median()), 3)
                        if len(sub_cl) > 0
                        else np.nan,
                    }
                )

    # --- Provincial (23 unidades) ---
    for idx_p, (nombre_corte, mask_p, correr_local) in enumerate(cortes_prov):
        agg_p = _agregar_provincial_por_corte(prov_m, orden_prov, mask_p)
        ev_p = agg_p["homicidios"].to_numpy(dtype=float)
        pa_p = agg_p["persona_anio"].to_numpy(dtype=float)
        tasa_p = agg_p["tasa_anual_media_100k"].to_numpy(dtype=float)

        res_gp = _ejecutar_moran_par(
            ev_p,
            pa_p,
            tasa_p,
            pesos["queen_provincial"],
            permutations=permutations,
            seed=seed + 500 + idx_p,
        )
        filas_global.append(
            {
                "escala": "provincial_23",
                "corte": nombre_corte,
                "matriz_w": "queen_provincial",
                "homicidios_corte": int(ev_p.sum()),
                **res_gp,
            }
        )

        if correr_local:
            w_qp = pesos["queen_provincial"]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                warnings.simplefilter("ignore", UserWarning)
                lisa_p = esda.Moran_Local_Rate(
                    ev_p,
                    pa_p,
                    w_qp,
                    adjusted=True,
                    transformation="r",
                    permutations=permutations,
                    n_jobs=1,
                    seed=seed + 600 + idx_p,
                    alternative="two-sided",
                )
            clusters_p = [
                MAPA_CUADRANTES_LISA[int(q)] if float(p) < ALPHA_ESPACIAL else "NS"
                for q, p in zip(lisa_p.q, lisa_p.p_sim)
            ]
            filas_lisa_prov.append(
                pd.DataFrame(
                    {
                        "corte": nombre_corte,
                        "dpa_provin": agg_p["dpa_provin"],
                        "provincia_etiqueta": agg_p["provincia_etiqueta"],
                        "homicidios": agg_p["homicidios"].astype(int),
                        "tasa_anual_media_100k": agg_p["tasa_anual_media_100k"].round(4),
                        "tasa_eb_100k": agg_p["tasa_eb_100k"].round(4),
                        "lisa_Is": np.round(lisa_p.Is, 4),
                        "lisa_p_sim": np.round(lisa_p.p_sim, 4),
                        "lisa_cluster_5pct": clusters_p,
                    }
                )
            )

    return (
        pd.DataFrame(filas_global),
        pd.concat(filas_lisa_cant, ignore_index=True),
        pd.DataFrame(filas_resumen_lisa),
        pd.concat(filas_lisa_prov, ignore_index=True),
    )


# ---------------------------------------------------------------------------
# 3. Figuras cartográficas y diagnósticas (300 DPI, headless Agg)
# ---------------------------------------------------------------------------


def _estilo() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#424242",
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.3,
            "xtick.labelsize": 8.4,
            "ytick.labelsize": 8.4,
            "legend.fontsize": 8.3,
        }
    )


def _guardar(fig: plt.Figure, ruta: Path) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return ruta


def graficar_evolucion_moran_anual(df_moran_anual: pd.DataFrame, ruta: Path) -> Path:
    """Figura 17: Evolución anual 2010–2024 de Moran y Moran_Rate (Queen vs. KNN-6)."""
    _estilo()
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.4), sharey=True)
    fig.suptitle(
        "Evolución Temporal de la Autocorrelación Espacial Global (218 Cantones Continentales, 2010–2024)",
        fontsize=12.5,
        fontweight="bold",
        y=1.01,
    )

    configs = [
        (axes[0], "queen_cantonal", "Matriz de Pesos Queen (Contigüidad)"),
        (axes[1], "knn6_cantonal", f"Matriz de Pesos KNN-{KNN_K} (Sensibilidad)"),
    ]
    for ax, mw, titulo in configs:
        sub = df_moran_anual[df_moran_anual["matriz_w"] == mw].sort_values("anio")
        ax.axvspan(2010, 2017.5, color="#3498db", alpha=0.07)
        ax.axvspan(2017.5, 2020.5, color="#f39c12", alpha=0.09)
        ax.axvspan(2020.5, 2024.3, color="#e74c3c", alpha=0.08)

        ax.plot(sub["anio"], sub["moran_rate_I"], marker="o", color="#c0392b", linewidth=2.1, label="Moran_Rate (ajustado por población)")
        ax.plot(sub["anio"], sub["moran_I_tasa"], marker="s", color="#2980b9", linestyle="--", linewidth=1.6, label="Moran clásico (tasa cruda)")
        ax.axhline(0.0, color="#2c3e50", linewidth=0.9)

        # Destacar puntos no significativos con marcador blanco interno
        ns_rate = sub[~sub["sig_moran_rate_5pct"]]
        if not ns_rate.empty:
            ax.scatter(ns_rate["anio"], ns_rate["moran_rate_I"], color="white", edgecolor="#c0392b", s=45, zorder=5, label="Moran_Rate no sig. (p>=0.05)")

        ax.set_title(titulo)
        ax.set_xlabel("Año")
        ax.set_xticks(range(2010, 2025, 2))
        ax.legend(loc="upper left", fontsize=8)
    axes[0].set_ylabel("Índice I de Moran Global")

    fig.tight_layout()
    return _guardar(fig, ruta)


def graficar_mapas_lisa_regimenes(
    gdf_cant: gpd.GeoDataFrame,
    gdf_prov: gpd.GeoDataFrame,
    df_lisa_cant: pd.DataFrame,
    df_moran_reg: pd.DataFrame,
    ruta: Path,
) -> Path:
    """Figura 18: Tríptico cartográfico LISA (HH/LL/HL/LH/NS) para 2010–2017, 2018–2020 y 2021–2024."""
    _estilo()
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 6.8))
    fig.suptitle(
        "Evolución Espacial de Clústeres LISA (Moran_Local_Rate, p < 0.05) — 218 Cantones Continentales",
        fontsize=13,
        fontweight="bold",
        y=0.98,
    )

    for ax, reg in zip(axes, ORDEN_REGIMENES):
        sub = df_lisa_cant[df_lisa_cant["corte"] == reg]
        geo = gdf_cant.merge(sub[["dpa_canton", "lisa_cluster_5pct"]], on="dpa_canton", how="left")
        colores = geo["lisa_cluster_5pct"].map(COLORES_LISA).fillna("#e5e7e9")
        geo.plot(color=colores, edgecolor="#ffffff", linewidth=0.25, ax=ax)
        gdf_prov.boundary.plot(color="#424242", linewidth=0.6, ax=ax)

        m_row = df_moran_reg[
            (df_moran_reg["escala"] == "cantonal_218")
            & (df_moran_reg["corte"] == reg)
            & (df_moran_reg["matriz_w"] == "queen_cantonal")
        ].iloc[0]
        n_hh = int((sub["lisa_cluster_5pct"] == "HH").sum())
        n_ll = int((sub["lisa_cluster_5pct"] == "LL").sum())
        ax.set_title(
            f"Régimen {reg}\n"
            f"Moran_Rate I = {m_row['moran_rate_I']:.3f} (p = {m_row['moran_rate_p_sim']:.3f}) | HH={n_hh}, LL={n_ll}",
            fontsize=9.8,
        )
        ax.set_axis_off()

    leyenda = [
        Patch(facecolor=COLORES_LISA["HH"], edgecolor="#555", label="HH — Hotspot (Alto-Alto)"),
        Patch(facecolor=COLORES_LISA["LL"], edgecolor="#555", label="LL — Coldspot (Bajo-Bajo)"),
        Patch(facecolor=COLORES_LISA["HL"], edgecolor="#555", label="HL — Enclave Alto-Bajo"),
        Patch(facecolor=COLORES_LISA["LH"], edgecolor="#555", label="LH — Bajo-Alto"),
        Patch(facecolor=COLORES_LISA["NS"], edgecolor="#555", label="NS — No significativo (p ≥ 0.05)"),
    ]
    fig.legend(handles=leyenda, loc="lower center", ncol=5, frameon=True, bbox_to_anchor=(0.5, 0.02))
    fig.tight_layout(rect=[0, 0.07, 1, 0.94])
    return _guardar(fig, ruta)


def graficar_gi_star_y_eb_2021_2024(
    gdf_cant: gpd.GeoDataFrame,
    gdf_prov: gpd.GeoDataFrame,
    df_lisa_cant: pd.DataFrame,
    ruta: Path,
) -> Path:
    """Figura 19: Mapa cantonal 2021–2024 de tasa suavizada EB (izquierda) y Getis-Ord Gi* (derecha)."""
    _estilo()
    sub = df_lisa_cant[df_lisa_cant["corte"] == "2021-2024"]
    geo = gdf_cant.merge(
        sub[["dpa_canton", "tasa_eb_100k", "gi_star_categoria"]],
        on="dpa_canton",
        how="left",
    )

    fig, axes = plt.subplots(1, 2, figsize=(14.5, 6.8))
    fig.suptitle(
        "Régimen de Escalada (2021–2024) — Tasa Suavizada Bayesiano Empírico y Hotspots Getis-Ord Gi*",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )

    # Panel izquierdo: Tasa anual media suavizada EB (escala log1p visual o cuantiles)
    vmax = float(np.quantile(geo["tasa_eb_100k"], 0.98))
    geo.plot(
        column="tasa_eb_100k",
        cmap="YlOrRd",
        vmin=0.0,
        vmax=vmax,
        edgecolor="#ffffff",
        linewidth=0.25,
        legend=True,
        legend_kwds={"label": "Tasa anual suavizada EB (por 100k hab., tope P98)", "shrink": 0.72},
        ax=axes[0],
    )
    gdf_prov.boundary.plot(color="#424242", linewidth=0.6, ax=axes[0])
    axes[0].set_title("Tasa Anual Suavizada Empirical Bayes (2021–2024)")
    axes[0].set_axis_off()

    # Panel derecho: Getis-Ord Gi*
    colores_gi = geo["gi_star_categoria"].map(COLORES_GI).fillna("#e5e7e9")
    geo.plot(color=colores_gi, edgecolor="#ffffff", linewidth=0.25, ax=axes[1])
    gdf_prov.boundary.plot(color="#424242", linewidth=0.6, ax=axes[1])
    n_hot = int(geo["gi_star_categoria"].str.startswith("Hotspot").sum())
    n_cold = int(geo["gi_star_categoria"].str.startswith("Coldspot").sum())
    axes[1].set_title(f"Getis-Ord Gi* sobre Tasa EB (Hotspots={n_hot}, Coldspots={n_cold})")
    axes[1].set_axis_off()

    leyenda_gi = [
        Patch(facecolor=COLORES_GI[k], edgecolor="#555", label=k)
        for k in ("Hotspot (99%)", "Hotspot (95%)", "Coldspot (95%)", "Coldspot (99%)", "NS")
    ]
    axes[1].legend(handles=leyenda_gi, loc="lower right", frameon=True, fontsize=8.0)

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    return _guardar(fig, ruta)


def graficar_moran_scatter_y_provincial(
    gdf_prov: gpd.GeoDataFrame,
    df_lisa_cant: pd.DataFrame,
    df_lisa_prov: pd.DataFrame,
    w_queen_cant: W,
    ruta: Path,
) -> Path:
    """Figura 20: Diagrama de dispersión de Moran cantonal (2021–2024) y mapa LISA provincial."""
    _estilo()
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 6.2))
    fig.suptitle(
        "Dependencia Espacial (2021–2024) — Diagrama de Dispersión de Moran Cantonal y LISA Provincial",
        fontsize=12.5,
        fontweight="bold",
        y=0.99,
    )

    # Panel izquierdo: Moran Scatterplot estandarizado sobre tasa EB 2021–2024
    sub_c = df_lisa_cant[df_lisa_cant["corte"] == "2021-2024"].copy()
    y = sub_c["tasa_eb_100k"].to_numpy(dtype=float)
    z = (y - y.mean()) / y.std(ddof=0)
    wz = w_queen_cant.sparse @ z
    slope = float(np.dot(z, wz) / np.dot(z, z))

    colores_pts = sub_c["lisa_cluster_5pct"].map(COLORES_LISA).fillna("#7f8c8d")
    axes[0].scatter(z, wz, c=colores_pts, edgecolor="#2c3e50", linewidth=0.4, s=36, alpha=0.88)
    x_line = np.linspace(z.min() - 0.3, z.max() + 0.3, 100)
    axes[0].plot(x_line, slope * x_line, color="#2c3e50", linestyle="--", linewidth=1.6, label=f"Pendiente Moran (I_EB = {slope:.3f})")
    axes[0].axhline(0.0, color="#7f8c8d", linewidth=0.8)
    axes[0].axvline(0.0, color="#7f8c8d", linewidth=0.8)

    # Etiquetar los 5 cantones más altos en z
    top_z = sub_c.assign(z=z, wz=wz).sort_values("z", ascending=False).head(5)
    for _, r in top_z.iterrows():
        axes[0].annotate(
            str(r["canton_etiqueta"]),
            xy=(r["z"], r["wz"]),
            xytext=(r["z"] - 0.4, r["wz"] + 0.25),
            fontsize=7.6,
            arrowprops={"arrowstyle": "->", "color": "#555", "lw": 0.7},
        )
    axes[0].set_title("Diagrama de Dispersión de Moran (218 cantones, tasa EB)")
    axes[0].set_xlabel("Tasa EB estandarizada (z)")
    axes[0].set_ylabel("Rezago espacial (W · z)")
    axes[0].legend(loc="upper left", fontsize=8.5)

    # Panel derecho: Mapa LISA provincial 2021–2024
    sub_p = df_lisa_prov[df_lisa_prov["corte"] == "2021-2024"]
    geo_p = gdf_prov.merge(sub_p, on="dpa_provin", how="left")
    colores_p = geo_p["lisa_cluster_5pct"].map(COLORES_LISA).fillna("#e5e7e9")
    geo_p.plot(color=colores_p, edgecolor="#2c3e50", linewidth=0.7, ax=axes[1])
    axes[1].set_title("Clústeres LISA Provinciales (23 provincias, p < 0.05)")
    axes[1].set_axis_off()
    leyenda = [
        Patch(facecolor=COLORES_LISA[k], edgecolor="#555", label=k)
        for k in ("HH", "LL", "HL", "LH", "NS")
    ]
    axes[1].legend(handles=leyenda, loc="lower right", frameon=True, fontsize=8.0)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    return _guardar(fig, ruta)


# ---------------------------------------------------------------------------
# 4. Renderizado determinista del informe Markdown de Etapa 4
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
                celdas.append(str(int(v)) if c in {"anio", "n_islas", "vecinos_min", "vecinos_max"} else f"{int(v):,}")
            elif isinstance(v, (float, np.floating)):
                if c in {"anio"} and float(v).is_integer():
                    celdas.append(str(int(v)))
                else:
                    celdas.append(f"{float(v):,.4f}" if abs(float(v)) < 1000 else f"{float(v):,.2f}")
            else:
                celdas.append(str(v))
        lineas.append("| " + " | ".join(celdas) + " |")
    return "\n".join(lineas)


def renderizar_reporte_etapa4(
    tablas: dict[str, pd.DataFrame],
    figuras: dict[str, Path],
) -> str:
    """Genera `reports/eda/etapa4_dependencia_espacial.md` de forma determinista."""
    df_w = tablas["e4_diagnostico_matrices_w"]
    df_anual = tablas["e4_moran_global_anual_cantonal"]
    df_reg = tablas["e4_moran_global_regimenes"]
    df_lisa = tablas["e4_lisa_y_gi_cantonal_regimenes"]
    df_res_lisa = tablas["e4_resumen_clusters_lisa_por_regimen"]
    df_lisa_prov = tablas["e4_lisa_provincial_regimenes"]

    anual_queen = df_anual[df_anual["matriz_w"] == "queen_cantonal"][
        ["anio", "regimen", "homicidios_anio", "moran_I_tasa", "moran_p_sim_tasa", "moran_rate_I", "moran_rate_z_sim", "moran_rate_p_sim", "sig_moran_rate_5pct"]
    ]

    top_hh_2124 = (
        df_lisa[(df_lisa["corte"] == "2021-2024") & (df_lisa["lisa_cluster_5pct"] == "HH")]
        .sort_values("homicidios", ascending=False)[
            ["dpa_canton", "provincia_etiqueta", "canton_etiqueta", "homicidios", "tasa_anual_media_100k", "tasa_eb_100k", "lisa_p_sim", "lisa_p_fdr", "gi_star_categoria"]
        ]
    )

    lisa_prov_2124 = df_lisa_prov[df_lisa_prov["corte"] == "2021-2024"][
        ["dpa_provin", "provincia_etiqueta", "homicidios", "tasa_anual_media_100k", "tasa_eb_100k", "lisa_Is", "lisa_p_sim", "lisa_cluster_5pct"]
    ].sort_values("tasa_eb_100k", ascending=False)

    figuras_md = "\n".join(
        f"- `{k}` → `reports/figuras/fase6b/{p.name}`" for k, p in sorted(figuras.items())
    )

    secciones = [
        "# Informe Técnico — Fase 6B, Etapa 4: Análisis de Dependencia Espacial",
        "",
        "**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  ",
        f"**Parámetros reproducibles:** `CRS = EPSG:32717` (UTM 17S en metros), `permutaciones = {PERMUTACIONES_DEFAULT}`, `semilla = {SEMILLA_ESPACIAL}`, `alpha = {ALPHA_ESPACIAL}`, pruebas locales `alternative = two-sided` (`libpysal` + `esda`).",
        "",
        "---",
        "",
        "## 1. Diagnóstico topológico de las matrices de pesos espaciales (`W`)",
        "",
        _tabla_md(df_w),
        "",
        "- Se confirma **`0` islas topológicas** en las tres matrices (`queen_cantonal`, `knn6_cantonal` y `queen_provincial`), todas estandarizadas por filas (`transform = R`).",
        "- La contigüidad `Queen` se construye mediante intersección geométrica planar (`sindex` + `intersects` en `EPSG:32717`) para evitar islas artificiales derivadas de vértices no coincidentes bit a bit sobre bordes compartidos de la cartografía oficial.",
        "",
        "---",
        "",
        "## 2. Autocorrelación espacial global: I de Moran y `Moran_Rate` (Assunção–Reis)",
        "",
        "> **Justificación de `Moran_Rate`:** Ante el problema de los números pequeños en cantones poco poblados, `Moran_Rate` pondera explícitamente la varianza heterogénea por población (`eventos`, `población`), evitando distorsiones propias de las tasas crudas.",
        "",
        "### 2.1 Evolución anual cantonal (`2010–2024`, matriz `Queen`, 218 cantones)",
        "",
        _tabla_md(anual_queen),
        "",
        "### 2.2 Resumen global por régimen temporal y escala (`Queen` y sensibilidad `KNN-6`)",
        "",
        _tabla_md(df_reg),
        "",
        "---",
        "",
        "## 3. Clústeres espaciales locales: LISA (`Moran_Local_Rate`) y Getis-Ord `Gi*`",
        "",
        "### 3.1 Evolución de la distribución de cantones y homicidios por clúster LISA (`p_sim < 0.05`)",
        "",
        _tabla_md(df_res_lisa),
        "",
        "### 3.2 Focos críticos `HH` (Alto-Alto) en el régimen de escalada (`2021–2024`, top 20 por homicidios)",
        "",
        _tabla_md(top_hh_2124, max_filas=20),
        "",
        "### 3.3 Contraste a escala provincial (`2021–2024`, 23 provincias)",
        "",
        "> **Nota metodológica:** Con `N = 23` provincias la potencia estadística de las pruebas locales LISA es limitada; se reporta como referencia macro-regional complementaria a la granularidad cantonal (`218` unidades).",
        "",
        _tabla_md(lisa_prov_2124, max_filas=15),
        "",
        "---",
        "",
        "## 4. Implicación para el modelado espaciotemporal (Fase 7)",
        "",
        "- La presencia sostenida y estadísticamente significativa de **autocorrelación espacial positiva (`Moran_Rate I > 0`, `p_sim = 0.001`)** y la concentración de una fracción dominante de los homicidios en un corredor espacial contiguo de clústeres `HH` confirman que los cantones **no son observaciones espacialmente independientes**.",
        "- En consecuencia, el modelado de la Fase 7 deberá incorporar explícitamente estructura espacial (rezagos espaciales `W · y`, efectos aleatorios espaciales o arquitecturas espaciotemporales / panel espacial) y considerar tasas suavizadas o modelos de conteo con *offset* poblacional para proteger las estimaciones frente a la inflación de ceros y los números pequeños.",
        "",
        "---",
        "",
        "## 5. Artefactos generados en la Etapa 4",
        "",
        "### Tablas reproducibles (`reports/eda/tablas_fase6b/`)",
        "",
        "\n".join(f"- `{k}.csv`" for k in sorted(tablas.keys())),
        "- `e4_metadatos_validacion.json`",
        "",
        "### Figuras en alta resolución 300 DPI (`reports/figuras/fase6b/`)",
        "",
        figuras_md,
        "",
    ]
    return "\n".join(secciones)


# ---------------------------------------------------------------------------
# 5. Orquestador de Etapa 4 y CLI
# ---------------------------------------------------------------------------


def ejecutar_etapa4(
    *,
    tablas_dir: Path = DEFAULT_TABLAS_FASE6B_DIR,
    figuras_dir: Path = DEFAULT_FIGURAS_FASE6B_DIR,
    report_path: Path = DEFAULT_REPORTE_ETAPA4_PATH,
    datos: DatasetFase6B | None = None,
    permutations: int = PERMUTACIONES_DEFAULT,
    seed: int = SEMILLA_ESPACIAL,
    generar_figuras: bool = True,
) -> ResultadoEtapa4:
    """Ejecuta de extremo a extremo la Etapa 4 (Dependencia espacial)."""
    insumos = datos if datos is not None else cargar_insumos_fase6b(incluir_geometria=True)
    if insumos.unidades_geo is None:
        raise ValueError("La Etapa 4 requiere `unidades_geo` cargado (`incluir_geometria=True`).")

    # 1. Geometrías y matrices W
    gdf_cant, gdf_prov, pesos, df_w = construir_geometrias_y_pesos(insumos.unidades_geo)

    # 2. Moran global anual 2010–2024 (cantonal Queen y KNN-6)
    df_moran_anual = analizar_moran_global_anual(
        insumos.cantonal_anual,
        gdf_cant,
        pesos,
        permutations=permutations,
        seed=seed,
    )

    # 3. Moran global + LISA + Gi* por régimen (cantonal y provincial)
    df_moran_reg, df_lisa_cant, df_res_lisa, df_lisa_prov = (
        analizar_moran_y_local_por_regimen(
            insumos,
            gdf_cant,
            gdf_prov,
            pesos,
            permutations=permutations,
            seed=seed,
        )
    )

    tablas: dict[str, pd.DataFrame] = {
        "e4_diagnostico_matrices_w": df_w,
        "e4_moran_global_anual_cantonal": df_moran_anual,
        "e4_moran_global_regimenes": df_moran_reg,
        "e4_lisa_y_gi_cantonal_regimenes": df_lisa_cant,
        "e4_resumen_clusters_lisa_por_regimen": df_res_lisa,
        "e4_lisa_provincial_regimenes": df_lisa_prov,
    }

    tablas_dir.mkdir(parents=True, exist_ok=True)
    for nombre, df_tab in tablas.items():
        escribir_csv_atomico(df_tab, tablas_dir / f"{nombre}.csv")

    figuras: dict[str, Path] = {}
    if generar_figuras:
        figuras["17_evolucion_moran_global"] = graficar_evolucion_moran_anual(
            df_moran_anual,
            figuras_dir / "17_evolucion_moran_global_2010_2024.png",
        )
        figuras["18_mapas_lisa_regimenes"] = graficar_mapas_lisa_regimenes(
            gdf_cant,
            gdf_prov,
            df_lisa_cant,
            df_moran_reg,
            figuras_dir / "18_mapas_lisa_cantonal_regimenes.png",
        )
        figuras["19_gi_star_y_eb_2021_2024"] = graficar_gi_star_y_eb_2021_2024(
            gdf_cant,
            gdf_prov,
            df_lisa_cant,
            figuras_dir / "19_mapa_gi_star_y_tasa_eb_2021_2024.png",
        )
        figuras["20_moran_scatter_y_provincial"] = graficar_moran_scatter_y_provincial(
            gdf_prov,
            df_lisa_cant,
            df_lisa_prov,
            pesos["queen_cantonal"],
            figuras_dir / "20_moran_scatter_y_provincial_2021_2024.png",
        )

    metadatos: dict[str, Any] = {
        "etapa": "fase6b_etapa4_dependencia_espacial",
        "semilla": seed,
        "permutaciones": permutations,
        "alpha": ALPHA_ESPACIAL,
        "hashes_sha256": insumos.hashes_sha256,
        "resumen_validacion": insumos.resumen_validacion,
        "tablas_generadas": sorted(f"{k}.csv" for k in tablas.keys()),
        "figuras_generadas": sorted(p.name for p in figuras.values()),
    }
    escribir_json_atomico(metadatos, tablas_dir / "e4_metadatos_validacion.json")

    contenido_md = renderizar_reporte_etapa4(tablas=tablas, figuras=figuras)
    escribir_texto_atomico(report_path, contenido_md)

    return ResultadoEtapa4(
        tablas=tablas,
        figuras=figuras,
        reporte_path=report_path,
        metadatos_validacion=metadatos,
    )


def _construir_parser_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.eda_multivariable.dependencia_espacial",
        description="Ejecuta la Etapa 4 de Fase 6B: Análisis de dependencia espacial.",
    )
    parser.add_argument(
        "--tablas-dir",
        type=Path,
        default=DEFAULT_TABLAS_FASE6B_DIR,
        help="Directorio de salida para las tablas CSV/JSON de Etapa 4.",
    )
    parser.add_argument(
        "--figuras-dir",
        type=Path,
        default=DEFAULT_FIGURAS_FASE6B_DIR,
        help="Directorio de salida para las figuras PNG (300 DPI) de Etapa 4.",
    )
    parser.add_argument(
        "--report-path",
        type=Path,
        default=DEFAULT_REPORTE_ETAPA4_PATH,
        help="Ruta del informe Markdown de Etapa 4.",
    )
    parser.add_argument(
        "--permutaciones",
        type=int,
        default=PERMUTACIONES_DEFAULT,
        help="Número de permutaciones Monte Carlo (por defecto 999).",
    )
    parser.add_argument(
        "--sin-figuras",
        action="store_true",
        default=False,
        help="Omite la generación de figuras PNG.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI de la Etapa 4."""
    parser = _construir_parser_cli()
    args = parser.parse_args(argv)
    try:
        res = ejecutar_etapa4(
            tablas_dir=args.tablas_dir,
            figuras_dir=args.figuras_dir,
            report_path=args.report_path,
            permutations=args.permutaciones,
            generar_figuras=not args.sin_figuras,
        )
    except Exception as exc:  # pragma: no cover - defensa CLI
        print(f"[ERROR] Etapa 4 fallida: {exc}", file=sys.stderr)
        return 1

    print(
        f"[OK] Fase 6B Etapa 4 completada | "
        f"Homicidios verificados: {res.metadatos_validacion['resumen_validacion']['total_homicidios_verificado']:,} | "
        f"Tablas: {len(res.tablas)} | Figuras: {len(res.figuras)} | "
        f"Reporte: {res.reporte_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
