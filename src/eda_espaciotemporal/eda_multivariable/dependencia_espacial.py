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
ORDEN_CATEGORIAS_GI: tuple[str, ...] = (
    "Hotspot (99%)",
    "Hotspot (95%)",
    "Coldspot (95%)",
    "Coldspot (99%)",
    "NS",
)
FAMILIA_FDR_PRIMARIA: str = "por_corte_temporal_y_estadistico"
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


def ajustar_fdr_bh(
    p_valores: np.ndarray,
    *,
    alpha: float = ALPHA_ESPACIAL,
) -> np.ndarray:
    """Aplica corrección Benjamini-Hochberg (FDR-BH) garantizando salida finita en [0, 1]."""
    arr = np.asarray(p_valores, dtype=float)
    if arr.size == 0:
        raise ValueError("El vector de valores p no puede estar vacío.")
    if not np.all(np.isfinite(arr)) or np.any((arr < 0.0) | (arr > 1.0)):
        raise ValueError("Todos los valores p deben ser finitos y estar en el intervalo [0, 1].")
    _, p_fdr, _, _ = multipletests(arr, alpha=alpha, method="fdr_bh")
    return np.clip(np.asarray(p_fdr, dtype=float), 0.0, 1.0)


def clasificar_gi_star(
    z_valores: np.ndarray,
    p_valores: np.ndarray,
    *,
    sufijo: str = "",
) -> list[str]:
    """Clasifica unidades Getis-Ord Gi* en Hotspot/Coldspot (99%/95%) o NS según `(z, p)`."""
    zs = np.asarray(z_valores, dtype=float)
    ps = np.asarray(p_valores, dtype=float)
    if zs.shape != ps.shape:
        raise ValueError("`z_valores` y `p_valores` deben tener la misma longitud.")

    et_h99 = f"Hotspot (99%{sufijo})"
    et_h95 = f"Hotspot (95%{sufijo})"
    et_c99 = f"Coldspot (99%{sufijo})"
    et_c95 = f"Coldspot (95%{sufijo})"

    categorias: list[str] = []
    for z_g, p_g in zip(zs, ps):
        if p_g < 0.01 and z_g > 0.0:
            categorias.append(et_h99)
        elif p_g < 0.05 and z_g > 0.0:
            categorias.append(et_h95)
        elif p_g < 0.01 and z_g < 0.0:
            categorias.append(et_c99)
        elif p_g < 0.05 and z_g < 0.0:
            categorias.append(et_c95)
        else:
            categorias.append("NS")
    return categorias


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
    """Evalúa evolución anual (2010–2024) de Moran y Moran_Rate cantonal con FDR-BH por familia."""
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
            es_principal = nombre_w == "queen_cantonal"
            filas.append(
                {
                    "anio": anio,
                    "regimen": regimen,
                    "matriz_w": nombre_w,
                    "rol_hipotesis": "principal" if es_principal else "sensibilidad_matriz_w",
                    "familia_fdr_global": (
                        "cantonal_anual_queen_m15" if es_principal else "cantonal_anual_knn6_m15"
                    ),
                    "familia_fdr_m": 15,
                    "homicidios_anio": int(eventos.sum()),
                    **res,
                }
            )

    df = pd.DataFrame(filas)
    # Corrección FDR-BH por familia anual (m = 15) dentro de cada matriz W y cada estadístico
    df["moran_p_fdr_tasa"] = np.nan
    df["sig_moran_tasa_fdr_5pct"] = False
    df["moran_rate_p_fdr"] = np.nan
    df["sig_moran_rate_fdr_5pct"] = False

    for nombre_w in ("queen_cantonal", "knn6_cantonal"):
        mask = df["matriz_w"] == nombre_w
        p_tasa_fdr = ajustar_fdr_bh(df.loc[mask, "moran_p_sim_tasa"].to_numpy(dtype=float))
        p_rate_fdr = ajustar_fdr_bh(df.loc[mask, "moran_rate_p_sim"].to_numpy(dtype=float))
        df.loc[mask, "moran_p_fdr_tasa"] = np.round(p_tasa_fdr, 4)
        df.loc[mask, "sig_moran_tasa_fdr_5pct"] = p_tasa_fdr < ALPHA_ESPACIAL
        df.loc[mask, "moran_rate_p_fdr"] = np.round(p_rate_fdr, 4)
        df.loc[mask, "sig_moran_rate_fdr_5pct"] = p_rate_fdr < ALPHA_ESPACIAL

    return df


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

            # Corrección FDR-BH por familia primaria: 218 cantones dentro de cada corte
            # temporal y por estadístico espacial (LISA y Gi* son familias distintas).
            p_fdr = ajustar_fdr_bh(lisa.p_sim, alpha=ALPHA_ESPACIAL)
            p_gi_fdr = ajustar_fdr_bh(gi.p_sim, alpha=ALPHA_ESPACIAL)

            clusters = [
                MAPA_CUADRANTES_LISA[int(q)] if float(p) < ALPHA_ESPACIAL else "NS"
                for q, p in zip(lisa.q, lisa.p_sim)
            ]
            clusters_fdr = [
                MAPA_CUADRANTES_LISA[int(q)] if float(pf) < ALPHA_ESPACIAL else "NS"
                for q, pf in zip(lisa.q, p_fdr)
            ]

            cat_gi = clasificar_gi_star(gi.z_sim, gi.p_sim, sufijo="")
            cat_gi_fdr = clasificar_gi_star(gi.z_sim, p_gi_fdr, sufijo=" FDR")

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
                    "lisa_sig_nominal_5pct": np.asarray(lisa.p_sim, dtype=float) < ALPHA_ESPACIAL,
                    "lisa_sig_fdr_5pct": p_fdr < ALPHA_ESPACIAL,
                    "lisa_cluster_5pct": clusters,
                    "lisa_cluster_fdr_5pct": clusters_fdr,
                    "gi_star_z_sim": np.round(gi.z_sim, 4),
                    "gi_star_p_sim": np.round(gi.p_sim, 4),
                    "gi_star_p_fdr": np.round(p_gi_fdr, 4),
                    "gi_star_sig_nominal_5pct": np.asarray(gi.p_sim, dtype=float) < ALPHA_ESPACIAL,
                    "gi_star_sig_fdr_5pct": p_gi_fdr < ALPHA_ESPACIAL,
                    "gi_star_categoria": cat_gi,
                    "gi_star_categoria_fdr": cat_gi_fdr,
                    "familia_fdr_m": len(agg),
                }
            )
            filas_lisa_cant.append(df_loc)

            total_h = int(df_loc["homicidios"].sum())
            for cl in ORDEN_CLUSTERS_LISA:
                sub_cl = df_loc[df_loc["lisa_cluster_5pct"] == cl]
                sub_cl_fdr = df_loc[df_loc["lisa_cluster_fdr_5pct"] == cl]
                h_cl = int(sub_cl["homicidios"].sum())
                h_cl_fdr = int(sub_cl_fdr["homicidios"].sum())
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
                        "n_cantones_fdr": int(len(sub_cl_fdr)),
                        "pct_cantones_fdr": round(100.0 * len(sub_cl_fdr) / len(df_loc), 2),
                        "homicidios_fdr": h_cl_fdr,
                        "pct_homicidios_fdr": round(100.0 * h_cl_fdr / total_h, 2)
                        if total_h > 0
                        else 0.0,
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
            p_fdr_p = ajustar_fdr_bh(lisa_p.p_sim, alpha=ALPHA_ESPACIAL)
            clusters_p = [
                MAPA_CUADRANTES_LISA[int(q)] if float(p) < ALPHA_ESPACIAL else "NS"
                for q, p in zip(lisa_p.q, lisa_p.p_sim)
            ]
            clusters_p_fdr = [
                MAPA_CUADRANTES_LISA[int(q)] if float(pf) < ALPHA_ESPACIAL else "NS"
                for q, pf in zip(lisa_p.q, p_fdr_p)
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
                        "lisa_p_fdr": np.round(p_fdr_p, 4),
                        "lisa_sig_nominal_5pct": np.asarray(lisa_p.p_sim, dtype=float) < ALPHA_ESPACIAL,
                        "lisa_sig_fdr_5pct": p_fdr_p < ALPHA_ESPACIAL,
                        "lisa_cluster_5pct": clusters_p,
                        "lisa_cluster_fdr_5pct": clusters_p_fdr,
                        "familia_fdr_m": len(agg_p),
                    }
                )
            )

    df_global = pd.DataFrame(filas_global)
    # Separar regímenes disjuntos (m = 3) de ventanas solapadas de sensibilidad (m = 2)
    es_disjunto = df_global["corte"].isin(ORDEN_REGIMENES)
    df_global["tipo_corte_temporal"] = np.where(
        es_disjunto, "regimen_disjunto", "ventana_solapada_sensibilidad"
    )

    roles_global: list[str] = []
    familias_global: list[str] = []
    tamanos_m: list[int] = []
    for _, row in df_global.iterrows():
        esc = str(row["escala"])
        mw = str(row["matriz_w"])
        tipo = str(row["tipo_corte_temporal"])
        pref = "cantonal" if esc == "cantonal_218" else "provincial"
        mat_tag = "queen" if "queen" in mw else "knn6"
        if tipo == "regimen_disjunto":
            if esc == "cantonal_218" and mw == "queen_cantonal":
                roles_global.append("principal")
            elif esc == "cantonal_218":
                roles_global.append("sensibilidad_matriz_w")
            else:
                roles_global.append("contraste_escala_maup")
            familias_global.append(f"{pref}_regimenes_disjuntos_{mat_tag}_m3")
            tamanos_m.append(3)
        else:
            roles_global.append("sensibilidad_ventana_solapada")
            familias_global.append(f"{pref}_ventanas_solapadas_{mat_tag}_m2")
            tamanos_m.append(2)

    df_global["rol_hipotesis"] = roles_global
    df_global["familia_fdr_global"] = familias_global
    df_global["familia_fdr_m"] = tamanos_m
    df_global["moran_p_fdr_tasa"] = np.nan
    df_global["sig_moran_tasa_fdr_5pct"] = False
    df_global["moran_rate_p_fdr"] = np.nan
    df_global["sig_moran_rate_fdr_5pct"] = False

    for fam, idx in df_global.groupby("familia_fdr_global").groups.items():
        p_tasa_fdr = ajustar_fdr_bh(df_global.loc[idx, "moran_p_sim_tasa"].to_numpy(dtype=float))
        p_rate_fdr = ajustar_fdr_bh(df_global.loc[idx, "moran_rate_p_sim"].to_numpy(dtype=float))
        df_global.loc[idx, "moran_p_fdr_tasa"] = np.round(p_tasa_fdr, 4)
        df_global.loc[idx, "sig_moran_tasa_fdr_5pct"] = p_tasa_fdr < ALPHA_ESPACIAL
        df_global.loc[idx, "moran_rate_p_fdr"] = np.round(p_rate_fdr, 4)
        df_global.loc[idx, "sig_moran_rate_fdr_5pct"] = p_rate_fdr < ALPHA_ESPACIAL

    return (
        df_global,
        pd.concat(filas_lisa_cant, ignore_index=True),
        pd.DataFrame(filas_resumen_lisa),
        pd.concat(filas_lisa_prov, ignore_index=True),
    )


def resumir_gi_star_por_corte(df_lisa_cant: pd.DataFrame) -> pd.DataFrame:
    """Resume Getis-Ord Gi* cantonal contrastando categorías nominales vs. ajustadas por FDR-BH."""
    filas: list[dict[str, Any]] = []
    for corte, sub in df_lisa_cant.groupby("corte", sort=False):
        total_n = len(sub)
        total_h = int(sub["homicidios"].sum())
        cat_fdr_base = sub["gi_star_categoria_fdr"].str.replace(" FDR", "", regex=False)
        for cat in ORDEN_CATEGORIAS_GI:
            sub_nom = sub[sub["gi_star_categoria"] == cat]
            sub_fdr = sub[cat_fdr_base == cat]
            h_nom = int(sub_nom["homicidios"].sum())
            h_fdr = int(sub_fdr["homicidios"].sum())
            filas.append(
                {
                    "corte": corte,
                    "categoria_gi_star": cat,
                    "n_cantones_nominal": int(len(sub_nom)),
                    "pct_cantones_nominal": round(100.0 * len(sub_nom) / total_n, 2),
                    "homicidios_nominal": h_nom,
                    "pct_homicidios_nominal": round(100.0 * h_nom / total_h, 2) if total_h > 0 else 0.0,
                    "n_cantones_fdr": int(len(sub_fdr)),
                    "pct_cantones_fdr": round(100.0 * len(sub_fdr) / total_n, 2),
                    "homicidios_fdr": h_fdr,
                    "pct_homicidios_fdr": round(100.0 * h_fdr / total_h, 2) if total_h > 0 else 0.0,
                }
            )
    return pd.DataFrame(filas)


def construir_auditoria_pruebas_multiples(
    df_lisa_cant: pd.DataFrame,
    df_lisa_prov: pd.DataFrame,
) -> dict[str, Any]:
    """Audita significancia nominal vs. FDR-BH por familia primaria y sensibilidad conjunta."""
    por_corte_cantonal: list[dict[str, Any]] = []
    for corte, sub in df_lisa_cant.groupby("corte", sort=False):
        por_corte_cantonal.append(
            {
                "corte": str(corte),
                "familia_m": int(len(sub)),
                "lisa_n_sig_nominal_5pct": int(sub["lisa_sig_nominal_5pct"].sum()),
                "lisa_n_sig_fdr_5pct": int(sub["lisa_sig_fdr_5pct"].sum()),
                "lisa_n_hh_nominal": int((sub["lisa_cluster_5pct"] == "HH").sum()),
                "lisa_n_hh_fdr": int((sub["lisa_cluster_fdr_5pct"] == "HH").sum()),
                "lisa_p_sim_min": round(float(sub["lisa_p_sim"].min()), 4),
                "lisa_p_fdr_min": round(float(sub["lisa_p_fdr"].min()), 4),
                "gi_n_sig_nominal_5pct": int(sub["gi_star_sig_nominal_5pct"].sum()),
                "gi_n_sig_fdr_5pct": int(sub["gi_star_sig_fdr_5pct"].sum()),
                "gi_n_hotspots_nominal": int(sub["gi_star_categoria"].str.startswith("Hotspot").sum()),
                "gi_n_hotspots_fdr": int(sub["gi_star_categoria_fdr"].str.startswith("Hotspot").sum()),
                "gi_n_coldspots_nominal": int(sub["gi_star_categoria"].str.startswith("Coldspot").sum()),
                "gi_n_coldspots_fdr": int(sub["gi_star_categoria_fdr"].str.startswith("Coldspot").sum()),
                "gi_p_sim_min": round(float(sub["gi_star_p_sim"].min()), 4),
                "gi_p_fdr_min": round(float(sub["gi_star_p_fdr"].min()), 4),
            }
        )

    por_corte_provincial: list[dict[str, Any]] = []
    for corte, sub_p in df_lisa_prov.groupby("corte", sort=False):
        por_corte_provincial.append(
            {
                "corte": str(corte),
                "familia_m": int(len(sub_p)),
                "lisa_n_sig_nominal_5pct": int(sub_p["lisa_sig_nominal_5pct"].sum()),
                "lisa_n_sig_fdr_5pct": int(sub_p["lisa_sig_fdr_5pct"].sum()),
                "lisa_p_sim_min": round(float(sub_p["lisa_p_sim"].min()), 4),
                "lisa_p_fdr_min": round(float(sub_p["lisa_p_fdr"].min()), 4),
            }
        )

    # Sensibilidad: familia conjunta (872 = 4 cortes × 218) y 3 regímenes disjuntos (654 = 3 × 218)
    p_lisa_872 = ajustar_fdr_bh(df_lisa_cant["lisa_p_sim"].to_numpy(dtype=float))
    p_gi_872 = ajustar_fdr_bh(df_lisa_cant["gi_star_p_sim"].to_numpy(dtype=float))

    solo_reg = df_lisa_cant[df_lisa_cant["corte"].isin(ORDEN_REGIMENES)]
    p_lisa_654 = ajustar_fdr_bh(solo_reg["lisa_p_sim"].to_numpy(dtype=float))
    p_gi_654 = ajustar_fdr_bh(solo_reg["gi_star_p_sim"].to_numpy(dtype=float))

    return {
        "metodo": "Benjamini-Hochberg (fdr_bh)",
        "alpha": ALPHA_ESPACIAL,
        "definicion_familia_primaria": FAMILIA_FDR_PRIMARIA,
        "tamano_familia_cantonal_m": 218,
        "tamano_familia_provincial_m": 23,
        "por_corte_cantonal": por_corte_cantonal,
        "por_corte_provincial": por_corte_provincial,
        "sensibilidad_familias_conjuntas": {
            "tres_regimenes_disjuntos_m654": {
                "m": int(len(solo_reg)),
                "lisa_n_sig_fdr_5pct": int((p_lisa_654 < ALPHA_ESPACIAL).sum()),
                "lisa_p_fdr_min": round(float(p_lisa_654.min()), 4),
                "gi_n_sig_fdr_5pct": int((p_gi_654 < ALPHA_ESPACIAL).sum()),
                "gi_p_fdr_min": round(float(p_gi_654.min()), 4),
            },
            "cuatro_cortes_m872": {
                "m": int(len(df_lisa_cant)),
                "lisa_n_sig_fdr_5pct": int((p_lisa_872 < ALPHA_ESPACIAL).sum()),
                "lisa_p_fdr_min": round(float(p_lisa_872.min()), 4),
                "gi_n_sig_fdr_5pct": int((p_gi_872 < ALPHA_ESPACIAL).sum()),
                "gi_p_fdr_min": round(float(p_gi_872.min()), 4),
            },
        },
    }


def construir_auditoria_global_pruebas_multiples(
    df_moran_anual: pd.DataFrame,
    df_moran_reg: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Audita multiplicidad (FDR-BH) en pruebas globales Moran y Moran_Rate.

    Separa explícitamente hipótesis principales (`Moran_Rate` sobre `Queen` en
    series anuales y en 3 regímenes disjuntos, más contraste provincial de escala)
    de los análisis de sensibilidad (matriz `KNN-6`, estimador clásico de tasa cruda
    `Moran`, y ventanas temporales solapadas `2010–2024_completo` / `plan_2010_2023`),
    y reporta además cotas conjuntas conservadoras (`m = 45` y `m = 90`).
    """
    filas: list[dict[str, Any]] = []

    def _registrar(
        *,
        familia: str,
        clasificacion: str,
        escala: str,
        matriz_w: str,
        estadistico: str,
        p_nom: np.ndarray,
        p_fdr: np.ndarray,
    ) -> None:
        filas.append(
            {
                "familia": familia,
                "clasificacion": clasificacion,
                "escala": escala,
                "matriz_w": matriz_w,
                "estadistico": estadistico,
                "m_pruebas": int(len(p_nom)),
                "n_sig_nominal_5pct": int((p_nom < ALPHA_ESPACIAL).sum()),
                "n_sig_fdr_5pct": int((p_fdr < ALPHA_ESPACIAL).sum()),
                "p_sim_min": round(float(p_nom.min()), 4),
                "p_sim_max": round(float(p_nom.max()), 4),
                "p_fdr_min": round(float(p_fdr.min()), 4),
                "p_fdr_max": round(float(p_fdr.max()), 4),
            }
        )

    # 1. Familias anuales cantonales (m = 15 por matriz y estadístico)
    for mw, clas_rate, clas_crudo in (
        ("queen_cantonal", "principal", "sensibilidad_tasa_cruda"),
        ("knn6_cantonal", "sensibilidad_matriz_w", "sensibilidad_matriz_y_tasa"),
    ):
        sub = df_moran_anual[df_moran_anual["matriz_w"] == mw]
        fam = str(sub["familia_fdr_global"].iloc[0])
        _registrar(
            familia=fam,
            clasificacion=clas_rate,
            escala="cantonal_218",
            matriz_w=mw,
            estadistico="Moran_Rate",
            p_nom=sub["moran_rate_p_sim"].to_numpy(dtype=float),
            p_fdr=ajustar_fdr_bh(sub["moran_rate_p_sim"].to_numpy(dtype=float)),
        )
        _registrar(
            familia=fam,
            clasificacion=clas_crudo,
            escala="cantonal_218",
            matriz_w=mw,
            estadistico="Moran_tasa_cruda",
            p_nom=sub["moran_p_sim_tasa"].to_numpy(dtype=float),
            p_fdr=ajustar_fdr_bh(sub["moran_p_sim_tasa"].to_numpy(dtype=float)),
        )

    # 2. Familias de cortes temporales (3 regímenes disjuntos vs. 2 ventanas solapadas)
    orden_familias_reg = (
        ("cantonal_regimenes_disjuntos_queen_m3", "principal", "sensibilidad_tasa_cruda"),
        ("cantonal_regimenes_disjuntos_knn6_m3", "sensibilidad_matriz_w", "sensibilidad_matriz_y_tasa"),
        ("provincial_regimenes_disjuntos_queen_m3", "contraste_escala_maup", "sensibilidad_escala_y_tasa"),
        ("cantonal_ventanas_solapadas_queen_m2", "sensibilidad_ventana_solapada", "sensibilidad_ventana_y_tasa"),
        ("cantonal_ventanas_solapadas_knn6_m2", "sensibilidad_ventana_y_matriz", "sensibilidad_ventana_matriz_tasa"),
        ("provincial_ventanas_solapadas_queen_m2", "sensibilidad_ventana_provincial", "sensibilidad_ventana_prov_tasa"),
    )
    for fam, clas_rate, clas_crudo in orden_familias_reg:
        sub = df_moran_reg[df_moran_reg["familia_fdr_global"] == fam]
        esc = str(sub["escala"].iloc[0])
        mw = str(sub["matriz_w"].iloc[0])
        _registrar(
            familia=fam,
            clasificacion=clas_rate,
            escala=esc,
            matriz_w=mw,
            estadistico="Moran_Rate",
            p_nom=sub["moran_rate_p_sim"].to_numpy(dtype=float),
            p_fdr=ajustar_fdr_bh(sub["moran_rate_p_sim"].to_numpy(dtype=float)),
        )
        _registrar(
            familia=fam,
            clasificacion=clas_crudo,
            escala=esc,
            matriz_w=mw,
            estadistico="Moran_tasa_cruda",
            p_nom=sub["moran_p_sim_tasa"].to_numpy(dtype=float),
            p_fdr=ajustar_fdr_bh(sub["moran_p_sim_tasa"].to_numpy(dtype=float)),
        )

    # 3. Cotas conjuntas conservadoras (sensibilidad global omnibus: m = 45 y m = 90)
    p_rate_45 = np.concatenate(
        [
            df_moran_anual["moran_rate_p_sim"].to_numpy(dtype=float),
            df_moran_reg["moran_rate_p_sim"].to_numpy(dtype=float),
        ]
    )
    p_rate_45_fdr = ajustar_fdr_bh(p_rate_45)
    _registrar(
        familia="cota_conjunta_moran_rate_m45",
        clasificacion="sensibilidad_omnibus_conservadora",
        escala="cantonal_y_provincial",
        matriz_w="queen_y_knn6",
        estadistico="Moran_Rate",
        p_nom=p_rate_45,
        p_fdr=p_rate_45_fdr,
    )

    p_todas_90 = np.concatenate(
        [
            df_moran_anual["moran_rate_p_sim"].to_numpy(dtype=float),
            df_moran_anual["moran_p_sim_tasa"].to_numpy(dtype=float),
            df_moran_reg["moran_rate_p_sim"].to_numpy(dtype=float),
            df_moran_reg["moran_p_sim_tasa"].to_numpy(dtype=float),
        ]
    )
    p_todas_90_fdr = ajustar_fdr_bh(p_todas_90)
    _registrar(
        familia="cota_conjunta_todas_pruebas_globales_m90",
        clasificacion="sensibilidad_omnibus_conservadora",
        escala="cantonal_y_provincial",
        matriz_w="queen_y_knn6",
        estadistico="Moran_y_Moran_Rate",
        p_nom=p_todas_90,
        p_fdr=p_todas_90_fdr,
    )

    df_aud = pd.DataFrame(filas)

    # Índices de pruebas cantonales dentro del vector m = 45:
    # 30 filas anuales cantonales + 10 filas de cortes cantonales (las 5 últimas son provinciales)
    es_cant_45 = np.concatenate(
        [
            np.ones(len(df_moran_anual), dtype=bool),
            (df_moran_reg["escala"] == "cantonal_218").to_numpy(dtype=bool),
        ]
    )
    resumen_dict: dict[str, Any] = {
        "metodo": "Benjamini-Hochberg (fdr_bh)",
        "alpha": ALPHA_ESPACIAL,
        "total_pruebas_globales_ejecutadas": int(len(p_todas_90)),
        "total_pruebas_moran_rate": int(len(p_rate_45)),
        "familias_principales": {
            "F1_cantonal_anual_queen_m15": {
                "m": 15,
                "n_sig_nominal_5pct": int(
                    df_moran_anual[df_moran_anual["matriz_w"] == "queen_cantonal"][
                        "sig_moran_rate_5pct"
                    ].sum()
                ),
                "n_sig_fdr_5pct": int(
                    df_moran_anual[df_moran_anual["matriz_w"] == "queen_cantonal"][
                        "sig_moran_rate_fdr_5pct"
                    ].sum()
                ),
                "p_fdr_max": round(
                    float(
                        df_moran_anual[df_moran_anual["matriz_w"] == "queen_cantonal"][
                            "moran_rate_p_fdr"
                        ].max()
                    ),
                    4,
                ),
            },
            "F2_cantonal_regimenes_disjuntos_queen_m3": {
                "m": 3,
                "n_sig_nominal_5pct": int(
                    df_moran_reg[
                        df_moran_reg["familia_fdr_global"]
                        == "cantonal_regimenes_disjuntos_queen_m3"
                    ]["sig_moran_rate_5pct"].sum()
                ),
                "n_sig_fdr_5pct": int(
                    df_moran_reg[
                        df_moran_reg["familia_fdr_global"]
                        == "cantonal_regimenes_disjuntos_queen_m3"
                    ]["sig_moran_rate_fdr_5pct"].sum()
                ),
                "p_fdr_max": round(
                    float(
                        df_moran_reg[
                            df_moran_reg["familia_fdr_global"]
                            == "cantonal_regimenes_disjuntos_queen_m3"
                        ]["moran_rate_p_fdr"].max()
                    ),
                    4,
                ),
            },
            "F3_provincial_regimenes_disjuntos_queen_m3": {
                "m": 3,
                "n_sig_nominal_5pct": int(
                    df_moran_reg[
                        df_moran_reg["familia_fdr_global"]
                        == "provincial_regimenes_disjuntos_queen_m3"
                    ]["sig_moran_rate_5pct"].sum()
                ),
                "n_sig_fdr_5pct": int(
                    df_moran_reg[
                        df_moran_reg["familia_fdr_global"]
                        == "provincial_regimenes_disjuntos_queen_m3"
                    ]["sig_moran_rate_fdr_5pct"].sum()
                ),
                "p_fdr_min": round(
                    float(
                        df_moran_reg[
                            df_moran_reg["familia_fdr_global"]
                            == "provincial_regimenes_disjuntos_queen_m3"
                        ]["moran_rate_p_fdr"].min()
                    ),
                    4,
                ),
            },
        },
        "sensibilidad_omnibus_conservadora": {
            "moran_rate_m45": {
                "m": int(len(p_rate_45)),
                "n_sig_nominal_5pct": int((p_rate_45 < ALPHA_ESPACIAL).sum()),
                "n_sig_fdr_5pct": int((p_rate_45_fdr < ALPHA_ESPACIAL).sum()),
                "cantonal_n_sig_fdr_5pct": int((p_rate_45_fdr[es_cant_45] < ALPHA_ESPACIAL).sum()),
                "cantonal_m": int(es_cant_45.sum()),
                "cantonal_p_fdr_max": round(float(p_rate_45_fdr[es_cant_45].max()), 4),
                "provincial_n_sig_fdr_5pct": int(
                    (p_rate_45_fdr[~es_cant_45] < ALPHA_ESPACIAL).sum()
                ),
            },
            "todas_pruebas_globales_m90": {
                "m": int(len(p_todas_90)),
                "n_sig_nominal_5pct": int((p_todas_90 < ALPHA_ESPACIAL).sum()),
                "n_sig_fdr_5pct": int((p_todas_90_fdr < ALPHA_ESPACIAL).sum()),
            },
        },
    }
    return df_aud, resumen_dict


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
        "Agrupamientos Exploratorios LISA Nominales (Moran_Local_Rate, p_sim < 0.05 sin superar FDR-BH) — 218 Cantones",
        fontsize=12.4,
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
        n_fdr = int(sub["lisa_sig_fdr_5pct"].sum())
        ax.set_title(
            f"Régimen {reg}\n"
            f"Moran_Rate I = {m_row['moran_rate_I']:.3f} (p = {m_row['moran_rate_p_sim']:.3f}) | "
            f"Nominal: HH={n_hh}, LL={n_ll} | FDR<0.05: {n_fdr}",
            fontsize=9.2,
        )
        ax.set_axis_off()

    leyenda = [
        Patch(facecolor=COLORES_LISA["HH"], edgecolor="#555", label="HH — Alto-Alto (nominal)"),
        Patch(facecolor=COLORES_LISA["LL"], edgecolor="#555", label="LL — Bajo-Bajo (nominal)"),
        Patch(facecolor=COLORES_LISA["HL"], edgecolor="#555", label="HL — Enclave Alto-Bajo (nominal)"),
        Patch(facecolor=COLORES_LISA["LH"], edgecolor="#555", label="LH — Bajo-Alto (nominal)"),
        Patch(facecolor=COLORES_LISA["NS"], edgecolor="#555", label="NS — No significativo (p_sim ≥ 0.05)"),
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
        "Régimen de Escalada (2021–2024) — Tasa Suavizada EB y Getis-Ord Gi* Exploratorio Nominal",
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

    # Panel derecho: Getis-Ord Gi* (nominal exploratorio, explicitando conteo FDR-BH)
    colores_gi = geo["gi_star_categoria"].map(COLORES_GI).fillna("#e5e7e9")
    geo.plot(color=colores_gi, edgecolor="#ffffff", linewidth=0.25, ax=axes[1])
    gdf_prov.boundary.plot(color="#424242", linewidth=0.6, ax=axes[1])
    n_hot = int(geo["gi_star_categoria"].str.startswith("Hotspot").sum())
    n_cold = int(geo["gi_star_categoria"].str.startswith("Coldspot").sum())
    n_gi_fdr = int(sub["gi_star_sig_fdr_5pct"].sum())
    axes[1].set_title(
        f"Getis-Ord Gi* Nominal (p_sim < 0.05: Hot={n_hot}, Cold={n_cold} | FDR<0.05: {n_gi_fdr})",
        fontsize=10.0,
    )
    axes[1].set_axis_off()

    leyenda_gi = [
        Patch(facecolor=COLORES_GI[k], edgecolor="#555", label=f"{k} (nominal)" if k != "NS" else "NS (p_sim ≥ 0.05)")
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
    axes[0].set_title("Diagrama de Dispersión de Moran (218 cantones, tasa EB; color LISA nominal)")
    axes[0].set_xlabel("Tasa EB estandarizada (z)")
    axes[0].set_ylabel("Rezago espacial (W · z)")
    axes[0].legend(loc="upper left", fontsize=8.5)

    # Panel derecho: Mapa LISA provincial 2021–2024
    sub_p = df_lisa_prov[df_lisa_prov["corte"] == "2021-2024"]
    geo_p = gdf_prov.merge(sub_p, on="dpa_provin", how="left")
    colores_p = geo_p["lisa_cluster_5pct"].map(COLORES_LISA).fillna("#e5e7e9")
    geo_p.plot(color=colores_p, edgecolor="#2c3e50", linewidth=0.7, ax=axes[1])
    n_p_fdr = int(sub_p["lisa_sig_fdr_5pct"].sum())
    axes[1].set_title(
        f"LISA Provincial Nominal (23 provincias, p_sim < 0.05 | FDR<0.05: {n_p_fdr})",
        fontsize=10.0,
    )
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
    auditoria_fdr: dict[str, Any],
    *,
    permutations: int = PERMUTACIONES_DEFAULT,
    seed: int = SEMILLA_ESPACIAL,
) -> str:
    """Genera `reports/eda/etapa4_dependencia_espacial.md` diferenciando resultados nominales y FDR."""
    df_w = tablas["e4_diagnostico_matrices_w"]
    df_anual = tablas["e4_moran_global_anual_cantonal"]
    df_reg = tablas["e4_moran_global_regimenes"]
    df_aud_glob = tablas["e4_auditoria_moran_global_fdr"]
    df_lisa = tablas["e4_lisa_y_gi_cantonal_regimenes"]
    df_res_lisa = tablas["e4_resumen_clusters_lisa_por_regimen"]
    df_res_gi = tablas["e4_resumen_gi_star_por_regimen"]
    df_lisa_prov = tablas["e4_lisa_provincial_regimenes"]

    anual_queen = df_anual[df_anual["matriz_w"] == "queen_cantonal"][
        [
            "anio",
            "regimen",
            "homicidios_anio",
            "moran_I_tasa",
            "moran_p_sim_tasa",
            "moran_p_fdr_tasa",
            "moran_rate_I",
            "moran_rate_z_sim",
            "moran_rate_p_sim",
            "moran_rate_p_fdr",
            "sig_moran_rate_fdr_5pct",
        ]
    ]

    reg_mostrar = df_reg[
        [
            "escala",
            "corte",
            "matriz_w",
            "rol_hipotesis",
            "familia_fdr_m",
            "homicidios_corte",
            "moran_I_tasa",
            "moran_p_fdr_tasa",
            "moran_rate_I",
            "moran_rate_p_sim",
            "moran_rate_p_fdr",
            "sig_moran_rate_fdr_5pct",
        ]
    ]

    df_aud_cant = pd.DataFrame(auditoria_fdr["por_corte_cantonal"])[
        [
            "corte",
            "familia_m",
            "lisa_n_sig_nominal_5pct",
            "lisa_n_sig_fdr_5pct",
            "lisa_p_sim_min",
            "lisa_p_fdr_min",
            "gi_n_sig_nominal_5pct",
            "gi_n_sig_fdr_5pct",
            "gi_p_sim_min",
            "gi_p_fdr_min",
        ]
    ]

    top_hh_nom_2124 = (
        df_lisa[(df_lisa["corte"] == "2021-2024") & (df_lisa["lisa_cluster_5pct"] == "HH")]
        .sort_values("homicidios", ascending=False)[
            [
                "dpa_canton",
                "provincia_etiqueta",
                "canton_etiqueta",
                "homicidios",
                "tasa_anual_media_100k",
                "tasa_eb_100k",
                "lisa_p_sim",
                "lisa_p_fdr",
                "lisa_cluster_fdr_5pct",
                "gi_star_categoria",
                "gi_star_p_fdr",
                "gi_star_categoria_fdr",
            ]
        ]
    )

    lisa_prov_2124 = df_lisa_prov[df_lisa_prov["corte"] == "2021-2024"][
        [
            "dpa_provin",
            "provincia_etiqueta",
            "homicidios",
            "tasa_anual_media_100k",
            "tasa_eb_100k",
            "lisa_Is",
            "lisa_p_sim",
            "lisa_p_fdr",
            "lisa_cluster_5pct",
            "lisa_cluster_fdr_5pct",
        ]
    ].sort_values("tasa_eb_100k", ascending=False)

    aud_glob = auditoria_fdr["global_moran"]
    f1_g = aud_glob["familias_principales"]["F1_cantonal_anual_queen_m15"]
    f2_g = aud_glob["familias_principales"]["F2_cantonal_regimenes_disjuntos_queen_m3"]
    f3_g = aud_glob["familias_principales"]["F3_provincial_regimenes_disjuntos_queen_m3"]
    s45_g = aud_glob["sensibilidad_omnibus_conservadora"]["moran_rate_m45"]
    s90_g = aud_glob["sensibilidad_omnibus_conservadora"]["todas_pruebas_globales_m90"]

    sens_654 = auditoria_fdr["sensibilidad_familias_conjuntas"]["tres_regimenes_disjuntos_m654"]
    sens_872 = auditoria_fdr["sensibilidad_familias_conjuntas"]["cuatro_cortes_m872"]
    total_lisa_fdr_cant = int(df_lisa["lisa_sig_fdr_5pct"].sum())
    total_gi_fdr_cant = int(df_lisa["gi_star_sig_fdr_5pct"].sum())
    total_lisa_fdr_prov = int(df_lisa_prov["lisa_sig_fdr_5pct"].sum())

    figuras_md = "\n".join(
        f"- `{k}` → `reports/figuras/fase6b/{p.name}`" for k, p in sorted(figuras.items())
    )

    secciones = [
        "# Informe Técnico — Fase 6B, Etapa 4: Análisis de Dependencia Espacial",
        "",
        "**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  ",
        f"**Parámetros reproducibles:** `CRS = EPSG:32717` (UTM 17S en metros), `permutaciones = {permutations}`, `semilla = {seed}`, `alpha = {ALPHA_ESPACIAL}`, pruebas locales `alternative = two-sided`, ajuste por multiplicidad `Benjamini-Hochberg (FDR-BH)` aplicado tanto a las familias globales como a las locales (`libpysal` + `esda`).",
        "",
        "> **Distinción metodológica crítica (Resultados Inferenciales vs. Exploratorios):**",
        f"> - **Evidencia inferencial confirmada (escala global tras FDR-BH):** En conjunto, la Etapa 4 ejecuta `{aud_glob['total_pruebas_globales_ejecutadas']}` pruebas globales (`45` de `Moran_Rate` y `45` de `Moran` clásico) que **no son independientes** (comparten ventanas solapadas, dependencia temporal interanual y reespecificaciones de `W`/estimador). Separando hipótesis principales de análisis de sensibilidad y aplicando FDR-BH, la autocorrelación espacial **global cantonal** se confirma en **`{f1_g['n_sig_fdr_5pct']}/{f1_g['m']}` años (`2010–2024`, `p_fdr ≤ {f1_g['p_fdr_max']:.4f}`)** y en **`{f2_g['n_sig_fdr_5pct']}/{f2_g['m']}` regímenes disjuntos (`p_fdr ≤ {f2_g['p_fdr_max']:.4f}`)**, manteniéndose incluso bajo la cota conservadora conjunta de `m = 45` (`{s45_g['cantonal_n_sig_fdr_5pct']}/{s45_g['cantonal_m']}` pruebas cantonales significativas, `p_fdr ≤ {s45_g['cantonal_p_fdr_max']:.4f}`). A escala provincial (`N = 23`), **`{f3_g['n_sig_fdr_5pct']}/{f3_g['m']}` regímenes** son significativos.",
        f"> - **Evidencia inferencial confirmada (escala local tras FDR-BH):** Al corregir por pruebas múltiples con Benjamini-Hochberg (`alpha = 0.05`) sobre cada familia de `218` cantones (`23` provincias en escala provincial), **`{total_lisa_fdr_cant}` cantones resultan significativos en LISA (`Moran_Local_Rate`)**, **`{total_gi_fdr_cant}` cantones resultan significativos en Getis-Ord `Gi*`** y **`{total_lisa_fdr_prov}` provincias resultan significativas en LISA provincial**. En consecuencia, **no se declaran clústeres ni hotspots locales confirmados inferencialmente tras ajuste FDR** bajo la especificación actual (`M = {permutations}`).",
        "> - **Resultados exploratorios nominales (`p_sim < 0.05`, sin ajuste FDR):** Las agrupaciones locales nominales (`lisa_cluster_5pct` y `gi_star_categoria`) se conservan y reportan **estrictamente como patrones exploratorios descriptivos** para orientar la lectura geográfica y el diseño del modelado espacial en la Fase 7, **no como descubrimientos locales confirmados por inferencia múltiple**.",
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
        "## 2. Autocorrelación espacial global: I de Moran, `Moran_Rate` y multiplicidad global (FDR-BH)",
        "",
        "> **Justificación de `Moran_Rate` como estimador principal:** Ante el problema de los números pequeños en cantones poco poblados, `Moran_Rate` pondera explícitamente la varianza heterogénea por población (`eventos`, `población`), evitando distorsiones propias de las tasas crudas. El índice `Moran` clásico sobre tasas crudas se conserva como **análisis de sensibilidad por estimador**.",
        "",
        "### 2.1 Evolución anual cantonal (`2010–2024`, familia principal `F1`: `Queen`, `m = 15`)",
        "",
        _tabla_md(anual_queen),
        "",
        "### 2.2 Cortes temporales y escalas (`regímenes disjuntos` vs. `ventanas solapadas`, `Queen` vs. `KNN-6`)",
        "",
        _tabla_md(reg_mostrar),
        "",
        "### 2.3 Auditoría de multiplicidad en pruebas globales: hipótesis principales vs. análisis de sensibilidad",
        "",
        "- **Por qué las `90` pruebas globales no son `90` hipótesis independientes:**",
        "  1. **Solapamiento temporal:** Los cortes `2010–2024_completo` (`38,565` eventos) y `plan_2010_2023` (`31,604` eventos) agregan exactamente los mismos datos ya evaluados en los `15` años individuales y en los `3` regímenes disjuntos (`2010–2017`, `2018–2020`, `2021–2024`).",
        "  2. **Reespecificación de matriz y estimador sobre los mismos datos:** Replicar las pruebas con `KNN-6` (sensibilidad de vecindad) o con `Moran` clásico sobre tasa cruda (sensibilidad del estimador) evalúa robustez metodológica, no hipótesis independientes nuevas.",
        "  3. **Dependencia serial interanual y agregación geográfica:** Años consecutivos comparten persistencia territorial (`I(1)` demostrada en Etapa 2) y el panel provincial (`23` unidades) es una agregación directa de los `218` cantones.",
        "- **Arquitectura de familias globales adoptada y conveniencia de FDR-BH:** Resulta estadísticamente conveniente aplicar **Benjamini–Hochberg (`FDR-BH`)** dentro de cada familia coherente para controlar la tasa de falsos descubrimientos ante pruebas repetidas:",
        "  - **Familias principales:** `F1` (`cantonal_anual_queen_m15`, `Moran_Rate`, `m = 15`), `F2` (`cantonal_regimenes_disjuntos_queen_m3`, `Moran_Rate`, `m = 3`) y `F3` (`provincial_regimenes_disjuntos_queen_m3`, contraste de escala MAUP, `m = 3`).",
        "  - **Familias de sensibilidad (no independientes de F1–F3):** `KNN-6` (`m = 15` anual y `m = 3` regímenes), `Moran` clásico sobre tasa cruda (`m = 15` y `m = 3`) y ventanas solapadas (`2010–2024_completo` y `plan_2010_2023`, `m = 2`).",
        f"  - **Cotas conjuntas conservadoras (sensibilidad omnibus):** Incluso agrupando todas las `45` pruebas `Moran_Rate` (`m = 45`) se confirman **`{s45_g['cantonal_n_sig_fdr_5pct']}/{s45_g['cantonal_m']}` pruebas cantonales (`p_fdr ≤ {s45_g['cantonal_p_fdr_max']:.4f}`)** y **`{s45_g['provincial_n_sig_fdr_5pct']}/5` provinciales**; agrupando las `90` pruebas globales (`Moran` + `Moran_Rate`, `m = 90`), **`{s90_g['n_sig_fdr_5pct']}/{s90_g['m']}`** siguen siendo significativas (exactamente las mismas `79` pruebas que bajo significancia nominal; la única prueba cantonal no significativa es `2016` con tasa cruda `Queen`, `p_sim = p_fdr = 0.0950`, que `Moran_Rate` sí confirma en `p_sim = p_fdr = 0.0030`).",
        "",
        _tabla_md(df_aud_glob),
        "",
        "---",
        "",
        "## 3. Auditoría de pruebas múltiples locales (FDR-BH) y definición de familias de hipótesis",
        "",
        "### 3.1 Definición y justificación de la familia primaria local",
        "",
        "- **Familia primaria local adoptada:** **Por corte temporal y por estadístico espacial** (`m = 218` pruebas simultáneas por corte en LISA cantonal; `m = 218` por corte en Getis-Ord `Gi*` cantonal; `m = 23` por corte en LISA provincial).",
        "- **Fundamento estadístico y sustantivo:**",
        "  1. Cada régimen temporal (`2010–2017`, `2018–2020`, `2021–2024`) corresponde a un régimen estructural distinto (confirmado en las Etapas 1–2) y plantea una pregunta cartográfica independiente (mapa local del régimen), acorde con la práctica estándar en econometría espacial local (Anselin, 1995; Caldas de Castro y Singer, 2006).",
        "  2. El corte `2010–2024_completo` es la **unión agregada** de los tres regímenes disjuntos; agrupar los cuatro cortes en una única familia de `872` pruebas (`4 × 218`) duplicaría la información de los mismos `38,565` homicidios e introduciría dependencia redundante artificial.",
        "  3. `Moran_Local_Rate` (autocorrelación espacial local bivariada entre unidad y vecindario) y Getis-Ord `Gi*` (concentración espacial local de tasas suavizadas) contrastan hipótesis nulas distintas, por lo que forman familias separadas.",
        "- **Verificación de neutralidad (sin sesgo de selección por significancia):** La familia por corte (`m = 218`) **no** fue elegida para obtener más resultados significativos. Como muestra la auditoría de sensibilidad inferior, bajo **las tres definiciones posibles** (`m = 218` por corte, `m = 654` sobre los 3 regímenes disjuntos y `m = 872` sobre los 4 cortes), el número de cantones que supera FDR-BH al 5% es exactamente el mismo:",
        f"  - *Sensibilidad `m = 654` (3 regímenes disjuntos):* LISA FDR<0.05 = **`{sens_654['lisa_n_sig_fdr_5pct']}`** (`p_fdr_min = {sens_654['lisa_p_fdr_min']:.4f}`); `Gi*` FDR<0.05 = **`{sens_654['gi_n_sig_fdr_5pct']}`** (`p_fdr_min = {sens_654['gi_p_fdr_min']:.4f}`).",
        f"  - *Sensibilidad `m = 872` (4 cortes conjuntos):* LISA FDR<0.05 = **`{sens_872['lisa_n_sig_fdr_5pct']}`** (`p_fdr_min = {sens_872['lisa_p_fdr_min']:.4f}`); `Gi*` FDR<0.05 = **`{sens_872['gi_n_sig_fdr_5pct']}`** (`p_fdr_min = {sens_872['gi_p_fdr_min']:.4f}`).",
        f"- **Limitación de resolución discreta de permutaciones (`M = {permutations}`):** Con `M = {permutations}` permutaciones y prueba bilateral (`alternative = two-sided`), el valor `p_sim` discreto mínimo alcanzable en `esda` es `0.003` (en `2021–2024`, `12` cantones alcanzan exactamente ese piso en LISA, arrojando `p_fdr = 0.003 × 218 / 12 = 0.0545 > 0.05`, y `6` cantones en `Gi*`, arrojando `p_fdr_min = 0.0898 > 0.05`). Esta cota discreta limita la potencia bajo FDR con `M = 999`; no obstante, manteniendo intacta la especificación reproducible de la Fase 6B, se reporta con rigor que **ningún cantón supera el umbral inferencial FDR del 5%**.",
        "",
        "### 3.2 Tabla de auditoría local: significancia nominal (`p_sim < 0.05`) vs. inferencial ajustada (`FDR-BH < 0.05`)",
        "",
        _tabla_md(df_aud_cant),
        "",
        "---",
        "",
        "## 4. Análisis espacial local: contraste entre patrones exploratorios nominales y resultados inferenciales FDR-BH",
        "",
        "### 4.1 LISA cantonal (`Moran_Local_Rate`): distribución nominal exploratoria vs. inferencial FDR-BH",
        "",
        _tabla_md(df_res_lisa),
        "",
        "### 4.2 Getis-Ord `Gi*` cantonal (sobre tasa EB): distribución nominal exploratoria vs. inferencial FDR-BH",
        "",
        _tabla_md(df_res_gi),
        "",
        "### 4.3 Patrón exploratorio nominal `HH` en el régimen `2021–2024` (sin confirmación inferencial FDR; top 20 por homicidios)",
        "",
        "> **Advertencia inferencial:** Los `22` cantones clasificados como `HH` nominal (`p_sim < 0.05`, `52.21%` de los homicidios del régimen `2021–2024`) **NO superan el umbral `p_fdr < 0.05`** (`lisa_cluster_fdr_5pct = NS` y `gi_star_categoria_fdr = NS` en todos los casos). Se reportan únicamente como caracterización exploratoria del corredor de alta incidencia, no como clústeres o hotspots confirmados inferencialmente tras ajuste por pruebas múltiples.",
        "",
        _tabla_md(top_hh_nom_2124, max_filas=20),
        "",
        "### 4.4 Contraste a escala provincial (`2021–2024`, 23 provincias — nominal vs. FDR-BH)",
        "",
        "> **Nota metodológica:** Con `N = 23` provincias la potencia estadística local es reducida; además, tras el ajuste FDR-BH sobre la familia de `23` provincias, **`0` provincias resultan significativas** (`lisa_cluster_fdr_5pct = NS` en los cuatro cortes).",
        "",
        _tabla_md(lisa_prov_2124, max_filas=15),
        "",
        "---",
        "",
        "## 5. Implicación para el modelado espaciotemporal (Fase 7)",
        "",
        "- **Evidencia inferencial sólida para incorporar estructura espacial global:** La autocorrelación espacial **global** cantonal (`Moran_Rate I > 0`, significativa tras FDR-BH en `15/15` años, `3/3` regímenes disjuntos y `40/40` pruebas cantonales incluso bajo la cota conjunta `m = 45`) confirma inferencialmente que los cantones **no son observaciones espacialmente independientes**.",
        "- **Lectura cautelosa de la escala local:** Aunque los mapas locales nominales (`p_sim < 0.05`) sugieren de forma exploratoria una fuerte concentración en el eje costero (`Guayas–Los Ríos–El Oro`), **ningún cantón individual queda confirmado inferencialmente tras FDR-BH con `M = 999`**. Por tanto, la Fase 7 debe introducir estructura espacial **a nivel de todo el sistema de 218 cantones** (matriz `W` topológica, rezagos espaciales `W · y`, efectos aleatorios espaciales o modelos espaciotemporales de conteo con *offset* poblacional), evitando decisiones de modelado basadas en etiquetas locales nominales tratadas como certeza inferencial.",
        "",
        "---",
        "",
        "## 6. Artefactos generados en la Etapa 4",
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

    # 3. Moran global + LISA + Gi* por régimen (cantonal y provincial) con ajuste FDR-BH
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
    df_res_gi = resumir_gi_star_por_corte(df_lisa_cant)
    auditoria_fdr = construir_auditoria_pruebas_multiples(df_lisa_cant, df_lisa_prov)
    df_aud_glob, aud_glob_dict = construir_auditoria_global_pruebas_multiples(
        df_moran_anual, df_moran_reg
    )
    auditoria_fdr["global_moran"] = aud_glob_dict

    tablas: dict[str, pd.DataFrame] = {
        "e4_diagnostico_matrices_w": df_w,
        "e4_moran_global_anual_cantonal": df_moran_anual,
        "e4_moran_global_regimenes": df_moran_reg,
        "e4_auditoria_moran_global_fdr": df_aud_glob,
        "e4_lisa_y_gi_cantonal_regimenes": df_lisa_cant,
        "e4_resumen_clusters_lisa_por_regimen": df_res_lisa,
        "e4_resumen_gi_star_por_regimen": df_res_gi,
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
        "auditoria_pruebas_multiples": auditoria_fdr,
        "hashes_sha256": insumos.hashes_sha256,
        "resumen_validacion": insumos.resumen_validacion,
        "tablas_generadas": sorted(f"{k}.csv" for k in tablas.keys()),
        "figuras_generadas": sorted(p.name for p in figuras.values()),
    }
    escribir_json_atomico(metadatos, tablas_dir / "e4_metadatos_validacion.json")

    contenido_md = renderizar_reporte_etapa4(
        tablas=tablas,
        figuras=figuras,
        auditoria_fdr=auditoria_fdr,
        permutations=permutations,
        seed=seed,
    )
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
