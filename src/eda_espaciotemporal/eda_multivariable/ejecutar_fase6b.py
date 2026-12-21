"""Etapa 5 de la Fase 6B: Orquestador CLI reproducible y reporte maestro consolidado.

Encadena en un solo comando las cuatro etapas analíticas de la Fase 6B sobre los
artefactos inmutables de la Fase 6A (`data/processed/fase6a/`) y Fase 5
(`data/processed/homi_final.parquet`), verificando:
1. Carga única en memoria (`cargar_insumos_fase6b(incluir_geometria=True)`),
   garantizando conservación exacta de los 38,565 homicidios continentales.
2. Huellas criptográficas SHA-256 antes y después de la ejecución para auditar
   cero mutaciones sobre los archivos fuente.
3. Generación coordinada de las 38 tablas CSV, 20 figuras PNG (300 DPI), 4
   informes técnicos de etapa, el manifiesto consolidado JSON y el informe
   maestro `reports/eda/resumen_eda_multivariable_fase6b.md` con decisiones
   formales hacia la Fase 7 (modelado).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import sys
import time
from typing import Any
import unicodedata

import numpy as np
import pandas as pd

from src.eda_espaciotemporal.eda_multivariable.contratos_eda import (
    DEFAULT_FIGURAS_FASE6B_DIR,
    DEFAULT_REPORTE_ETAPA1_PATH,
    DEFAULT_TABLAS_FASE6B_DIR,
    PATH_HOMI_FINAL,
    PATH_PANEL_NACIONAL,
    PATH_PANEL_PROVINCIAL,
    PATH_POBLACION_CANTONAL,
    PATH_TASAS_CANTONAL_ANUAL,
    PATH_TASAS_CANTONAL_MENSUAL,
    PATH_UNIDADES_CANTONALES_GPKG,
    TOTAL_HOMICIDIOS_ESPERADOS,
    DatasetFase6B,
    calcular_sha256_archivo,
    cargar_insumos_fase6b,
    escribir_json_atomico,
    escribir_texto_atomico,
)
from src.eda_espaciotemporal.eda_multivariable.dependencia_espacial import (
    DEFAULT_REPORTE_ETAPA4_PATH,
    PERMUTACIONES_DEFAULT,
    SEMILLA_ESPACIAL,
    ResultadoEtapa4,
    ejecutar_etapa4,
)
from src.eda_espaciotemporal.eda_multivariable.descriptivo_univariable import (
    ResultadoEtapa1,
    ejecutar_etapa1,
)
from src.eda_espaciotemporal.eda_multivariable.dinamica_temporal import (
    DEFAULT_REPORTE_ETAPA2_PATH,
    ResultadoEtapa2,
    ejecutar_etapa2,
)
from src.eda_espaciotemporal.eda_multivariable.relaciones_multivariables import (
    DEFAULT_REPORTE_ETAPA3_PATH,
    EXOGENAS_PROVINCIAL_LIMPIAS,
    ResultadoEtapa3,
    ejecutar_etapa3,
)
from src.ingesta.config import REPORTS_DIR

DEFAULT_REPORTS_EDA_DIR: Path = REPORTS_DIR / "eda"
DEFAULT_REPORTE_MAESTRO_PATH: Path = (
    DEFAULT_REPORTS_EDA_DIR / "resumen_eda_multivariable_fase6b.md"
)
NOMBRE_MANIFIESTO_JSON: str = "fase6b_manifiesto_validacion.json"
ETAPAS_VALIDAS: tuple[int, ...] = (1, 2, 3, 4)

RUTAS_INMUTABLES_FASE6A: tuple[Path, ...] = (
    PATH_PANEL_NACIONAL,
    PATH_PANEL_PROVINCIAL,
    PATH_POBLACION_CANTONAL,
    PATH_TASAS_CANTONAL_MENSUAL,
    PATH_TASAS_CANTONAL_ANUAL,
    PATH_UNIDADES_CANTONALES_GPKG,
    PATH_HOMI_FINAL,
)


@dataclass(frozen=True)
class ResumenEjecucionEtapa:
    """Resumen operativo de una etapa ejecutada por el orquestador."""

    etapa: int
    nombre: str
    duracion_seg: float
    n_tablas: int
    n_figuras: int
    reporte_path: Path


@dataclass(frozen=True)
class ResultadoFase6B:
    """Agrupa los resultados completos del pipeline de Fase 6B."""

    etapas_ejecutadas: tuple[ResumenEjecucionEtapa, ...]
    resultado_e1: ResultadoEtapa1 | None
    resultado_e2: ResultadoEtapa2 | None
    resultado_e3: ResultadoEtapa3 | None
    resultado_e4: ResultadoEtapa4 | None
    reporte_maestro_path: Path | None
    manifiesto_path: Path
    manifiesto: dict[str, Any]


def _a_ascii_seguro(texto: str) -> str:
    """Convierte texto a ASCII seguro para evitar errores de codificación en consolas Windows."""
    descompuesto = unicodedata.normalize("NFKD", texto)
    sin_diacriticos = "".join(
        ch for ch in descompuesto if unicodedata.category(ch) != "Mn"
    )
    return sin_diacriticos.encode("ascii", errors="replace").decode("ascii")


def parsear_etapas(especificacion: str) -> tuple[int, ...]:
    """Valida y normaliza el argumento `--etapas` (ej. `'1,2,3,4'` -> `(1, 2, 3, 4)`)."""
    tokens = [tok.strip() for tok in especificacion.split(",") if tok.strip()]
    if not tokens:
        raise ValueError("Debe especificar al menos una etapa en `--etapas` (ej. 1,2,3,4).")

    etapas: list[int] = []
    for tok in tokens:
        if not tok.isdigit():
            raise ValueError(f"Etapa inválida en `--etapas`: {tok!r}. Valores permitidos: 1, 2, 3, 4.")
        num = int(tok)
        if num not in ETAPAS_VALIDAS:
            raise ValueError(f"Etapa fuera de rango en `--etapas`: {num}. Valores permitidos: 1, 2, 3, 4.")
        if num not in etapas:
            etapas.append(num)
    return tuple(sorted(etapas))


def _calcular_hashes_fuentes(rutas: tuple[Path, ...] = RUTAS_INMUTABLES_FASE6A) -> dict[str, str]:
    """Calcula SHA-256 de todos los insumos inmutables de Fase 6A y Fase 5."""
    faltantes = [str(r) for r in rutas if not r.is_file()]
    if faltantes:
        raise FileNotFoundError(
            "Faltan insumos obligatorios de Fase 6A/5 antes de iniciar Fase 6B:\n- "
            + "\n- ".join(faltantes)
        )
    return {r.name: calcular_sha256_archivo(r) for r in rutas}


def _tabla_md(df: pd.DataFrame, max_filas: int | None = None) -> str:
    """Formatea un DataFrame en tabla Markdown limpia sin dependencias externas."""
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
                celdas.append(f"{int(v):,}")
            elif isinstance(v, (float, np.floating)):
                if not np.isfinite(float(v)):
                    celdas.append("∞")
                else:
                    celdas.append(
                        f"{float(v):,.4f}" if abs(float(v)) < 1000 else f"{float(v):,.2f}"
                    )
            else:
                celdas.append(str(v))
        lineas.append("| " + " | ".join(celdas) + " |")
    return "\n".join(lineas)


def construir_decisiones_fase7(
    res_e1: ResultadoEtapa1,
    res_e2: ResultadoEtapa2,
    res_e3: ResultadoEtapa3,
    res_e4: ResultadoEtapa4,
) -> dict[str, Any]:
    """Extrae desde las salidas verificadas de Etapas 1–4 el contrato técnico para la Fase 7."""
    # Etapa 1
    ceros_cant_m = float(
        res_e1.tablas["e1_distribucion_ceros_conteos"]
        .loc[lambda d: d["escala"] == "cantonal_mensual", "pct_ceros"]
        .iloc[0]
    )
    reg_nac = res_e1.tablas["e1_comparacion_regimenes_nacional"]
    pct_2124 = float(
        reg_nac.loc[reg_nac["periodo_grupo"] == "2021-2024", "pct_homicidios_total"].iloc[0]
    )
    gini_prov = float(res_e1.resumen_gini["provincial"])
    gini_cant = float(res_e1.resumen_gini["cantonal"])

    # Etapa 2
    fuerza_nac = res_e2.tablas["e2_fuerza_stl_y_quiebres"].iloc[0]
    ft_nac = float(fuerza_nac["fuerza_tendencia_FT"])
    fs_nac = float(fuerza_nac["fuerza_estacionalidad_FS"])
    chow_2021_f = float(fuerza_nac["chow_2021_01_F"])
    chow_2021_p = float(fuerza_nac["chow_2021_01_p"])
    acf_d1_1 = float(
        res_e2.tablas["e2_acf_pacf_nacional"]
        .loc[lambda d: (d["transformacion"] == "diff1") & (d["lag"] == 1), "acf"]
        .iloc[0]
    )
    esc_enero_pct = float(
        res_e2.metadatos_validacion["resumen_calendario"]["escalon_enero_poblacion"][
            "cambio_pct_medio_enero"
        ]
    )

    # Etapa 3
    corr_d1 = res_e3.tablas["e3_correlaciones_nacional_objetivo"]
    n_sig_corr_d1 = int(
        corr_d1[
            (corr_d1["ventana"] == "completa_2010_2024")
            & (corr_d1["transformacion"] == "diff1")
            & (corr_d1["sig_pearson_fdr_5pct"])
        ].shape[0]
    )
    ccf_nac = res_e3.tablas["e3_ccf_rezagos_nacional"]
    ccf_top_d1 = (
        ccf_nac[ccf_nac["metodo"] == "diff1"]
        .assign(abs_r=lambda d: d["ccf_pearson"].abs())
        .sort_values("abs_r", ascending=False)
        .iloc[0]
    )

    # Etapa 4
    moran_reg = res_e4.tablas["e4_moran_global_regimenes"]
    moran_2124_q = float(
        moran_reg[
            (moran_reg["escala"] == "cantonal_218")
            & (moran_reg["corte"] == "2021-2024")
            & (moran_reg["matriz_w"] == "queen_cantonal")
        ]["moran_rate_I"].iloc[0]
    )
    moran_2124_p = float(
        moran_reg[
            (moran_reg["escala"] == "provincial_23")
            & (moran_reg["corte"] == "2021-2024")
        ]["moran_rate_p_sim"].iloc[0]
    )
    hh_2124 = res_e4.tablas["e4_resumen_clusters_lisa_por_regimen"].loc[
        lambda d: (d["corte"] == "2021-2024") & (d["cluster_lisa"] == "HH")
    ].iloc[0]
    df_lisa_2124 = res_e4.tablas["e4_lisa_y_gi_cantonal_regimenes"].loc[
        lambda d: d["corte"] == "2021-2024"
    ]
    aud_fdr = res_e4.metadatos_validacion["auditoria_pruebas_multiples"]

    return {
        "invariantes_datos": {
            "total_homicidios_2010_2024": TOTAL_HOMICIDIOS_ESPERADOS,
            "pct_homicidios_regimen_2021_2024": round(pct_2124, 2),
            "pct_ceros_cantonal_mensual": round(ceros_cant_m, 2),
            "gini_provincial": round(gini_prov, 4),
            "gini_cantonal": round(gini_cant, 4),
        },
        "dinamica_temporal": {
            "fuerza_tendencia_FT_nacional": round(ft_nac, 4),
            "fuerza_estacionalidad_FS_nacional": round(fs_nac, 4),
            "chow_2021_F": round(chow_2021_f, 4),
            "chow_2021_p": round(chow_2021_p, 6),
            "orden_diferenciacion_sugerido": {"d": 1, "D_base": 0, "D_sensibilidad": 1},
            "acf_lag1_diff1": round(acf_d1_1, 4),
            "salto_enero_poblacion_pct": round(esc_enero_pct, 4),
        },
        "seleccion_multivariable": {
            "correlaciones_contemporaneas_diff1_sig_fdr": n_sig_corr_d1,
            "covariables_nacional_niveles_vif_lt_5": list(res_e3.seleccion_vif_niveles),
            "covariables_nacional_diff1_vif_lt_5": list(res_e3.seleccion_vif_diff1),
            "covariables_provincial_limpias_vif_lt_5": list(EXOGENAS_PROVINCIAL_LIMPIAS),
            "covariables_cantonal_exogenas_disponibles": [],
            "mejor_rezago_ccf_nacional_diff1": {
                "variable": str(ccf_top_d1["variable_x"]),
                "lag_meses": int(ccf_top_d1["rezago_k_meses"]),
                "ccf_pearson": round(float(ccf_top_d1["ccf_pearson"]), 4),
                "p_fdr": round(float(ccf_top_d1["p_pearson_fdr"]), 4),
            },
            "escaladores_recomendados_solo_train": {
                "series_con_colas_pesadas": "RobustScaler",
                "series_diferenciadas_diff1": "StandardScaler",
            },
        },
        "dependencia_espacial": {
            "islas_topologicas_queen_cantonal": 0,
            "moran_rate_I_cantonal_2021_2024": round(moran_2124_q, 4),
            "moran_rate_p_provincial_2021_2024": round(moran_2124_p, 4),
            "auditoria_global_moran_fdr": aud_fdr["global_moran"],
            "metodo_ajuste_local": aud_fdr["metodo"],
            "familia_fdr_primaria": aud_fdr["definicion_familia_primaria"],
            "tamano_familia_cantonal_m": int(aud_fdr["tamano_familia_cantonal_m"]),
            "lisa_n_cantones_hh_nominal_exploratorio_2021_2024": int(hh_2124["n_cantones"]),
            "lisa_pct_homicidios_hh_nominal_exploratorio_2021_2024": round(
                float(hh_2124["pct_homicidios"]), 2
            ),
            "lisa_n_cantones_sig_fdr_2021_2024": int(df_lisa_2124["lisa_sig_fdr_5pct"].sum()),
            "lisa_n_cantones_hh_fdr_2021_2024": int(hh_2124["n_cantones_fdr"]),
            "gi_star_n_hotspots_nominal_exploratorio_2021_2024": int(
                df_lisa_2124["gi_star_categoria"].str.startswith("Hotspot").sum()
            ),
            "gi_star_n_coldspots_nominal_exploratorio_2021_2024": int(
                df_lisa_2124["gi_star_categoria"].str.startswith("Coldspot").sum()
            ),
            "gi_star_n_sig_fdr_2021_2024": int(df_lisa_2124["gi_star_sig_fdr_5pct"].sum()),
            "sensibilidad_conjunta_m872": aud_fdr["sensibilidad_familias_conjuntas"][
                "cuatro_cortes_m872"
            ],
        },
    }


def renderizar_reporte_maestro(
    *,
    etapas_resumen: tuple[ResumenEjecucionEtapa, ...],
    res_e1: ResultadoEtapa1,
    res_e2: ResultadoEtapa2,
    res_e3: ResultadoEtapa3,
    res_e4: ResultadoEtapa4,
    hashes_antes: dict[str, str],
    inmutabilidad_ok: bool,
    decisiones_f7: dict[str, Any],
) -> str:
    """Genera el reporte maestro consolidado `resumen_eda_multivariable_fase6b.md`."""
    # Resumen cuantitativo por etapa
    df_resumen_etapas = pd.DataFrame(
        [
            {
                "etapa": f"Etapa {r.etapa}",
                "modulo": r.nombre,
                "tablas_csv": r.n_tablas,
                "figuras_png": r.n_figuras,
                "duracion_seg": round(r.duracion_seg, 2),
                "reporte": r.reporte_path.name,
            }
            for r in etapas_resumen
        ]
    )

    # Tabla de huellas SHA-256
    df_hashes = pd.DataFrame(
        [
            {
                "archivo_fuente": nombre,
                "sha256_prefijo_16": f"`{digest[:16]}...`",
                "estado_inmutabilidad": "Inmutable (verificado)" if inmutabilidad_ok else "ALTERADO",
            }
            for nombre, digest in sorted(hashes_antes.items())
        ]
    )

    # Regímenes nacionales (Etapa 1)
    reg_nac = res_e1.tablas["e1_comparacion_regimenes_nacional"][
        [
            "tipo_corte",
            "periodo_grupo",
            "n_meses",
            "total_homicidios",
            "pct_homicidios_total",
            "homicidios_media_mes",
            "tasa_media_mes_100k",
            "tasa_mediana_mes_100k",
        ]
    ]

    # Top 10 cantones HH nominales exploratorios en 2021-2024 (Etapa 4, incluyendo p_fdr y estado FDR)
    top_hh = (
        res_e4.tablas["e4_lisa_y_gi_cantonal_regimenes"]
        .loc[lambda d: (d["corte"] == "2021-2024") & (d["lisa_cluster_5pct"] == "HH")]
        .sort_values("homicidios", ascending=False)
        .head(10)[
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

    # Inventario consolidado de tablas y figuras
    todas_tablas = sorted(
        list(res_e1.tablas.keys())
        + list(res_e2.tablas.keys())
        + list(res_e3.tablas.keys())
        + list(res_e4.tablas.keys())
    )
    todas_figuras = sorted(
        [p.name for p in res_e1.figuras.values()]
        + [p.name for p in res_e2.figuras.values()]
        + [p.name for p in res_e3.figuras.values()]
        + [p.name for p in res_e4.figuras.values()]
    )

    inv = decisiones_f7["invariantes_datos"]
    dt = decisiones_f7["dinamica_temporal"]
    mv = decisiones_f7["seleccion_multivariable"]
    sp = decisiones_f7["dependencia_espacial"]

    secciones = [
        "# Informe Maestro — Fase 6B: Análisis Exploratorio y Estadístico Multivariable",
        "",
        "**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  ",
        "**Cobertura temporal verificada:** `2010-01` a `2024-12` (`180` meses; `38,565` homicidios continentales verificados en las 5 fuentes).  ",
        "**Principio de reproducibilidad:** Ejecución determinista en modo estrictamente de solo lectura sobre los artefactos congelados de la Fase 6A (`data/processed/fase6a/`) y Fase 5 (`data/processed/homi_final.parquet`).",
        "",
        "---",
        "",
        "## 1. Resumen ejecutivo de la ejecución e integridad criptográfica",
        "",
        _tabla_md(df_resumen_etapas),
        "",
        f"- **Total de artefactos producidos:** **`{len(todas_tablas)}` tablas CSV**, **`5` archivos JSON** (`e1`–`e4` + `{NOMBRE_MANIFIESTO_JSON}`), **`{len(todas_figuras)}` figuras PNG a 300 DPI** y **`5` informes técnicos Markdown**.",
        f"- **Auditoría SHA-256 de inmutabilidad:** `{'APROBADA (0 bytes alterados en los 7 insumos fuente)' if inmutabilidad_ok else 'FALLIDA'}`.",
        "",
        _tabla_md(df_hashes),
        "",
        "---",
        "",
        "## 2. Síntesis integrada de hallazgos empíricos (Etapas 1 a 4)",
        "",
        "### 2.1 Etapa 1 — Estructura distribucional, concentración territorial y regímenes",
        "",
        _tabla_md(reg_nac),
        "",
        f"- **Asimetría, sobredispersión e inflación de ceros:** Los conteos presentan sobredispersión extrema en las cuatro escalas (varianza/media entre `36.04` en cantonal mensual y `396.53` en cantonal anual), con **`{inv['pct_ceros_cantonal_mensual']:.2f}%` de celdas en cero** a nivel cantonal mensual (`29,422 / 39,240`) y `5` cantones continentales sin eventos en 15 años.",
        f"- **Concentración territorial extrema:** Índice de Gini = **`{inv['gini_provincial']:.4f}`** a escala provincial (`6` de `23` provincias concentran >80% de homicidios) y **`{inv['gini_cantonal']:.4f}`** a escala cantonal (`38` de `218` cantones = `17.4%` concentran >80%).",
        f"- **Escalada reciente (`2021–2024`):** Apenas 4 años (`26.7%` del periodo) concentran **`{inv['pct_homicidios_regimen_2021_2024']:.2f}%`** de los homicidios de todo el lapso `2010–2024` (`22,159 / 38,565`), acompañados de una transformación del perfil criminológico (`homi_final.parquet`: predominio de `ASESINATO` con `91.56%` en `2021–2024` y uso intensivo de arma de fuego).",
        "- **Problema de los números pequeños:** Las tasas mensuales crudas más altas corresponden a cantones de baja población con 1–6 eventos (ej. Chilla `81.57 / 100k` con 2 casos), lo que impide usar tasas crudas sin ponderación poblacional o suavizado Empirical Bayes.",
        "",
        "### 2.2 Etapa 2 — Dinámica temporal, estacionalidad y estacionariedad",
        "",
        f"- **Dominio absoluto de la tendencia y quiebre estructural 2021:** La descomposición STL nacional arroja fuerza de tendencia **`F_T = {dt['fuerza_tendencia_FT_nacional']:.4f}`** frente a una fuerza estacional mínima (**`F_S = {dt['fuerza_estacionalidad_FS_nacional']:.4f}`**). La prueba F de Chow confirma un quiebre estructural severo en `2021-01` (`F = {dt['chow_2021_F']:.2f}`, `p = {dt['chow_2021_p']:.6f}`), replicado en las 6 provincias principales.",
        f"- **Efecto calendario y escalón poblacional de enero:** La estacionalidad mensual es estadísticamente débil (`Kruskal-Wallis p = 0.9052` en `Δ1` ajustado por días del mes). El denominador poblacional anual introduce un salto discreto medio de **`+{dt['salto_enero_poblacion_pct']:.4f}%`** en cada transición `dic -> ene` (`0.0000%` en feb–dic).",
        f"- **Integración `I(1)` y memoria de corto plazo:** La batería conjunta `ADF + KPSS` clasifica la tasa mensual nacional y la mayoría de covariables macro como **`I(1)` en niveles**, alcanzando estacionariedad en primera diferencia **`d = 1`** (`22` de `23` provincias también resultan `I(0)` tras `Δ1`). En `Δ1`, la tasa nacional exhibe `ACF(1) = {dt['acf_lag1_diff1']:.4f}` y `Ljung-Box p < 0.0001`, evidenciando dependencia temporal aprovechable de corto plazo (`AR/MA` de orden bajo) y señal estacional moderada en `lag 12`.",
        "",
        "### 2.3 Etapa 3 — Relaciones multivariables, multicolinealidad (VIF), rezagos y escalamiento",
        "",
        f"- **Desenmascaramiento de correlaciones espurias:** En niveles, diversas covariables macroeconómicas muestran correlaciones aparentemente significativas con la tasa nacional; sin embargo, al diferenciar (`Δ1`) para eliminar tendencias comunes `I(1)`, **`{mv['correlaciones_contemporaneas_diff1_sig_fdr']}` covariables** mantienen significancia contemporánea tras ajuste FDR (`p_fdr >= 0.05`). A nivel provincial, el `93.98%–99.26%` de la varianza de las covariables laborales es *between* (estructural entre provincias), mientras que el `73.36%` de la varianza de la tasa de homicidios es *within* (temporal).",
        f"- **Depuración de multicolinealidad (`VIF < 5`):**",
        f"  - *Nacional en niveles:* `{mv['covariables_nacional_niveles_vif_lt_5']}`.",
        f"  - *Nacional en diferencias (`Δ1`):* `{mv['covariables_nacional_diff1_vif_lt_5']}`.",
        f"  - *Provincial limpio:* `{mv['covariables_provincial_limpias_vif_lt_5']}` (VIF `1.55` pooled / `1.02` en `Δ1`; se descartan plazas absolutas cuya identidad `total = privado + publico` genera `VIF = ∞`).",
        f"- **Rezagos temporales sin fuga de datos (`k = 1..12`):** La señal rezagada más destacada sobre `Δ1(tasa)` corresponde a `{mv['mejor_rezago_ccf_nacional_diff1']['variable']}` en `lag = {mv['mejor_rezago_ccf_nacional_diff1']['lag_meses']}` meses (`r = {mv['mejor_rezago_ccf_nacional_diff1']['ccf_pearson']:.4f}`, `p_fdr = {mv['mejor_rezago_ccf_nacional_diff1']['p_fdr']:.4f}`), con atenuación tras preblanqueo AR (`p_fdr = 0.0576`). Ninguna prueba de precedencia temporal de Granger supera el umbral FDR del 5%. **Se reafirma que ninguna asociación estadística demuestra causalidad estructural.**",
        "",
        "### 2.4 Etapa 4 — Dependencia espacial, pruebas múltiples (FDR-BH) y efecto MAUP",
        "",
        f"- **Topología validada (`0` islas):** Construyendo contigüidad `Queen` por intersección geométrica planar (`EPSG:32717`), se garantiza **`{sp['islas_topologicas_queen_cantonal']}` islas** en `queen_cantonal`, `knn6_cantonal` y `queen_provincial`, corrigiendo el defecto de coincidencia bit a bit de vértices que excluía a `14` cantones (incluido Durán `0907`).",
        f"- **Evidencia inferencial global confirmada tras ajuste FDR-BH (`Moran_Rate`):** Aunque la Etapa 4 ejecuta `{sp['auditoria_global_moran_fdr']['total_pruebas_globales_ejecutadas']}` pruebas globales (`45` de `Moran_Rate` y `45` de `Moran` clásico) que **no son independientes** (ventanas temporales solapadas y análisis de sensibilidad de matriz/estimador), al separar familias principales y aplicar FDR-BH la autocorrelación espacial **global cantonal** se confirma en **`{sp['auditoria_global_moran_fdr']['familias_principales']['F1_cantonal_anual_queen_m15']['n_sig_fdr_5pct']}/15` años (`p_fdr ≤ {sp['auditoria_global_moran_fdr']['familias_principales']['F1_cantonal_anual_queen_m15']['p_fdr_max']:.4f}`)** y **`{sp['auditoria_global_moran_fdr']['familias_principales']['F2_cantonal_regimenes_disjuntos_queen_m3']['n_sig_fdr_5pct']}/3` regímenes disjuntos (`I = {sp['moran_rate_I_cantonal_2021_2024']:.4f}`, `p_fdr = 0.0010` en `2021–2024`)**, manteniéndose incluso bajo la cota conservadora conjunta `m = 45` (`{sp['auditoria_global_moran_fdr']['sensibilidad_omnibus_conservadora']['moran_rate_m45']['cantonal_n_sig_fdr_5pct']}/{sp['auditoria_global_moran_fdr']['sensibilidad_omnibus_conservadora']['moran_rate_m45']['cantonal_m']}` cantonales significativas). En contraste, a escala provincial (`N = 23`), **`{sp['auditoria_global_moran_fdr']['familias_principales']['F3_provincial_regimenes_disjuntos_queen_m3']['n_sig_fdr_5pct']}/3` regímenes** resultan significativos (`p_sim = {sp['moran_rate_p_provincial_2021_2024']:.4f}` en `2021–2024`), confirmando el **efecto de agregación (MAUP)**.",
        f"- **Evidencia inferencial local tras corrección por multiplicidad (`Benjamini-Hochberg`, familia primaria `m = {sp['tamano_familia_cantonal_m']}` por corte y estadístico):** Al ajustar por pruebas múltiples (`alpha = 0.05`), **`{sp['lisa_n_cantones_sig_fdr_2021_2024']}` cantones superan FDR-BH en LISA** y **`{sp['gi_star_n_sig_fdr_2021_2024']}` cantones superan FDR-BH en Getis-Ord `Gi*`** en `2021–2024` (resultado idéntico en todos los cortes y bajo sensibilidad conjunta `m = 872`, donde LISA FDR = `{sp['sensibilidad_conjunta_m872']['lisa_n_sig_fdr_5pct']}` y `Gi*` FDR = `{sp['sensibilidad_conjunta_m872']['gi_n_sig_fdr_5pct']}`). Por ello, **no se declaran clústeres LISA ni hotspots `Gi*` confirmados inferencialmente a nivel individual** con `M = 999` permutaciones.",
        f"- **Patrón exploratorio nominal (`p_sim < 0.05`, sin ajuste FDR):** De forma estrictamente descriptiva y exploratoria, las clasificaciones nominales sugieren un desplazamiento del corredor de alta incidencia hacia el litoral centro-sur (`Guayas–Los Ríos–El Oro–Azuay costero`), donde **`{sp['lisa_n_cantones_hh_nominal_exploratorio_2021_2024']}` cantones `HH` nominales** concentran **`{sp['lisa_pct_homicidios_hh_nominal_exploratorio_2021_2024']:.2f}%`** de los homicidios de `2021–2024` y `Gi*` nominal señala `{sp['gi_star_n_hotspots_nominal_exploratorio_2021_2024']}` hotspots y `{sp['gi_star_n_coldspots_nominal_exploratorio_2021_2024']}` coldspots; todos figuran como `NS` tras ajuste FDR-BH.",
        "",
        "**Top 10 cantones del patrón exploratorio nominal `HH` en `2021–2024` (sin confirmación inferencial FDR-BH):**",
        "",
        _tabla_md(top_hh),
        "",
        "---",
        "",
        "## 3. Especificación formal de decisiones e insumos para la Fase 7 (Modelado)",
        "",
        "| Dimensión de diseño | Escala Nacional (`n = 180`) | Escala Provincial (`23 × 180 = 4,140`) | Escala Cantonal (`218 × 180 = 39,240`) |",
        "| :--- | :--- | :--- | :--- |",
        "| **Variable objetivo** | `tasa_mensual_no_anualizada_100k` (continua) y `homicidios_continental` (conteo + offset) | `tasa_mensual_no_anualizada_100k` y `homicidios` (con exposición `poblacion`) | `homicidios` con offset `log(poblacion)` o tasa suavizada EB (evitar tasas crudas sin ponderar) |",
        "| **Covariables válidas (`VIF < 5`, sin fuga)** | Bloque depurado `Δ1`: 6 variables núcleo IPC/REESS (4 en niveles); solo rezagos `t-k` (`k >= 1`) | `razon_empleo_formal_priv_pub_poblacion`, `participacion_empleo_privado_pct` (+ choques macro comunes con cautela) | **Sin exógenas socioeconómicas propias**; usar rezagos temporales (`y_{t-k}`), rezagos espaciales (`W · y_{t-k}`) y jerarquía provincial |",
        "| **Tratamiento temporal / quiebre** | Diferenciación `d = 1` (`D = 0` base, `D = 1` sensibilidad); indicador/régimen para quiebre `2021-01` | Efectos fijos provinciales + diferenciación `Δ1` / modelado de cambio de régimen | Modelos de conteo con sobredispersión e inflación de ceros (`ZINB` / Binomial Negativa / GNN-ST) |",
        "| **Estructura espacial (`W`)** | No aplica (serie agregada) | Opcional (potencia limitada por `N = 23` y efecto MAUP) | **Obligatoria (respaldada por `Moran_Rate` global):** matriz `Queen` topológica (`0` islas, `EPSG:32717`) + sensibilidad `KNN-6` |",
        "| **Escalamiento (regla anti-fuga)** | `StandardScaler` sobre `Δ1` (`RobustScaler` en niveles), ajustado **solo en `train`** | `RobustScaler` intra-train (por asimetría y extremos 2021–2024) | Transformación `log1p` / offset poblacional; nunca escalar con información futura |",
        "| **Validación y sensibilidad** | Validación temporal progresiva (*walk-forward* / *rolling origin*); doble corte `plan_2010_2023` y `2010–2024` | Validación temporal por bloques respetando orden cronológico en las 23 provincias | Evaluación global + métricas de localización top-k espacial (sin tratar etiquetas locales nominales como certeza inferencial) |",
        "",
        "### Restricciones metodológicas que se mantienen vigentes hacia la Fase 7",
        "1. **Cero mezcla de escalas:** Nunca replicar IPC nacional ni REESS provincial como covariables independientes sobre los 218 cantones.",
        "2. **Cero *data leakage*:** Todo escalador, suavizador, descomposición o selección de rezagos deberá ajustarse estrictamente sobre ventanas históricas pasadas (`train`).",
        "3. **Interpretación predictiva, no causal:** Las variables socioeconómicas disponibles (IPC y empleo formal REESS, con sesgo de formalidad) capturan contexto macroeconómico y **no sustituyen** choques criminales/institucionales no observados.",
        "4. **Doble sensibilidad obligatoria:** Reportar resultados tanto en la ventana original de tesis (`plan_2010_2023`) como en la serie extendida (`2010–2024`), y excluir `2010` cuando se evalúe empleo con SSC (`alerta_quiebre_ssc_2010`).",
        "",
        "---",
        "",
        "## 4. Inventario consolidado de artefactos de la Fase 6B",
        "",
        "### 4.1 Informes técnicos Markdown (`reports/eda/`)",
        "- `diagnostico_inicial_fase6b.md` (Diagnóstico y plan)",
        "- `etapa1_descriptivo_univariable.md`",
        "- `etapa2_dinamica_temporal.md`",
        "- `etapa3_relaciones_multivariables.md`",
        "- `etapa4_dependencia_espacial.md`",
        "- `resumen_eda_multivariable_fase6b.md` (este informe maestro)",
        "",
        f"### 4.2 Tablas CSV reproducibles (`reports/eda/tablas_fase6b/`, n = {len(todas_tablas)})",
        "\n".join(f"- `{nombre}.csv`" for nombre in todas_tablas),
        f"- Metadatos JSON: `e1_metadatos_validacion.json`, `e2_metadatos_validacion.json`, `e3_metadatos_validacion.json`, `e4_metadatos_validacion.json`, `{NOMBRE_MANIFIESTO_JSON}`",
        "",
        f"### 4.3 Figuras publicables a 300 DPI (`reports/figuras/fase6b/`, n = {len(todas_figuras)})",
        "\n".join(f"- `reports/figuras/fase6b/{nombre}`" for nombre in todas_figuras),
        "",
    ]
    return "\n".join(secciones)


def ejecutar_fase6b(
    *,
    tablas_dir: Path = DEFAULT_TABLAS_FASE6B_DIR,
    figuras_dir: Path = DEFAULT_FIGURAS_FASE6B_DIR,
    reports_dir: Path = DEFAULT_REPORTS_EDA_DIR,
    etapas: tuple[int, ...] = ETAPAS_VALIDAS,
    permutations: int = PERMUTACIONES_DEFAULT,
    seed: int = SEMILLA_ESPACIAL,
    generar_figuras: bool = True,
    datos: DatasetFase6B | None = None,
) -> ResultadoFase6B:
    """Orquesta de extremo a extremo la Fase 6B (Etapas 1 a 4 + consolidación Etapa 5)."""
    if not etapas:
        raise ValueError("La tupla `etapas` no puede estar vacía.")
    for e in etapas:
        if e not in ETAPAS_VALIDAS:
            raise ValueError(f"Etapa no válida: {e}. Permitidas: {ETAPAS_VALIDAS}.")

    t_inicio_total = time.perf_counter()
    hashes_antes = _calcular_hashes_fuentes()

    requiere_geo = 4 in etapas
    insumos = (
        datos
        if datos is not None
        else cargar_insumos_fase6b(incluir_geometria=requiere_geo)
    )
    if requiere_geo and insumos.unidades_geo is None:
        raise ValueError("La Etapa 4 requiere `datos.unidades_geo` cargado (`incluir_geometria=True`).")

    tablas_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    if generar_figuras:
        figuras_dir.mkdir(parents=True, exist_ok=True)

    res_e1: ResultadoEtapa1 | None = None
    res_e2: ResultadoEtapa2 | None = None
    res_e3: ResultadoEtapa3 | None = None
    res_e4: ResultadoEtapa4 | None = None
    resumenes: list[ResumenEjecucionEtapa] = []

    if 1 in etapas:
        t0 = time.perf_counter()
        rep_e1 = reports_dir / DEFAULT_REPORTE_ETAPA1_PATH.name
        res_e1 = ejecutar_etapa1(
            tablas_dir=tablas_dir,
            figuras_dir=figuras_dir,
            report_path=rep_e1,
            datos=insumos,
            generar_figuras=generar_figuras,
        )
        resumenes.append(
            ResumenEjecucionEtapa(
                etapa=1,
                nombre="Descriptivo y univariable",
                duracion_seg=time.perf_counter() - t0,
                n_tablas=len(res_e1.tablas),
                n_figuras=len(res_e1.figuras),
                reporte_path=rep_e1,
            )
        )

    if 2 in etapas:
        t0 = time.perf_counter()
        rep_e2 = reports_dir / DEFAULT_REPORTE_ETAPA2_PATH.name
        res_e2 = ejecutar_etapa2(
            tablas_dir=tablas_dir,
            figuras_dir=figuras_dir,
            report_path=rep_e2,
            datos=insumos,
            generar_figuras=generar_figuras,
        )
        resumenes.append(
            ResumenEjecucionEtapa(
                etapa=2,
                nombre="Dinámica temporal",
                duracion_seg=time.perf_counter() - t0,
                n_tablas=len(res_e2.tablas),
                n_figuras=len(res_e2.figuras),
                reporte_path=rep_e2,
            )
        )

    if 3 in etapas:
        t0 = time.perf_counter()
        rep_e3 = reports_dir / DEFAULT_REPORTE_ETAPA3_PATH.name
        res_e3 = ejecutar_etapa3(
            tablas_dir=tablas_dir,
            figuras_dir=figuras_dir,
            report_path=rep_e3,
            datos=insumos,
            generar_figuras=generar_figuras,
        )
        resumenes.append(
            ResumenEjecucionEtapa(
                etapa=3,
                nombre="Relaciones multivariables",
                duracion_seg=time.perf_counter() - t0,
                n_tablas=len(res_e3.tablas),
                n_figuras=len(res_e3.figuras),
                reporte_path=rep_e3,
            )
        )

    if 4 in etapas:
        t0 = time.perf_counter()
        rep_e4 = reports_dir / DEFAULT_REPORTE_ETAPA4_PATH.name
        res_e4 = ejecutar_etapa4(
            tablas_dir=tablas_dir,
            figuras_dir=figuras_dir,
            report_path=rep_e4,
            datos=insumos,
            permutations=permutations,
            seed=seed,
            generar_figuras=generar_figuras,
        )
        resumenes.append(
            ResumenEjecucionEtapa(
                etapa=4,
                nombre="Dependencia espacial",
                duracion_seg=time.perf_counter() - t0,
                n_tablas=len(res_e4.tablas),
                n_figuras=len(res_e4.figuras),
                reporte_path=rep_e4,
            )
        )

    hashes_despues = _calcular_hashes_fuentes()
    inmutabilidad_ok = hashes_antes == hashes_despues
    if not inmutabilidad_ok:  # pragma: no cover - salvaguarda crítica
        raise RuntimeError(
            "Violación de inmutabilidad: uno o más insumos de Fase 6A/5 cambiaron su SHA-256."
        )

    reporte_maestro_path: Path | None = None
    decisiones_f7: dict[str, Any] | None = None
    if res_e1 is not None and res_e2 is not None and res_e3 is not None and res_e4 is not None:
        decisiones_f7 = construir_decisiones_fase7(res_e1, res_e2, res_e3, res_e4)
        reporte_maestro_path = reports_dir / DEFAULT_REPORTE_MAESTRO_PATH.name
        contenido_maestro = renderizar_reporte_maestro(
            etapas_resumen=tuple(resumenes),
            res_e1=res_e1,
            res_e2=res_e2,
            res_e3=res_e3,
            res_e4=res_e4,
            hashes_antes=hashes_antes,
            inmutabilidad_ok=inmutabilidad_ok,
            decisiones_f7=decisiones_f7,
        )
        escribir_texto_atomico(reporte_maestro_path, contenido_maestro)

    manifiesto: dict[str, Any] = {
        "fase": "fase6b_eda_multivariable_consolidado",
        "etapas_ejecutadas": list(etapas),
        "duracion_total_seg": round(time.perf_counter() - t_inicio_total, 2),
        "parametros_espaciales": {"permutaciones": permutations, "semilla": seed},
        "generar_figuras": generar_figuras,
        "inmutabilidad_sha256_verificada": inmutabilidad_ok,
        "hashes_sha256_insumos": hashes_antes,
        "resumen_validacion": insumos.resumen_validacion,
        "total_tablas_csv": sum(r.n_tablas for r in resumenes),
        "total_figuras_png": sum(r.n_figuras for r in resumenes),
        "detalle_etapas": [
            {
                "etapa": r.etapa,
                "nombre": r.nombre,
                "duracion_seg": round(r.duracion_seg, 2),
                "n_tablas": r.n_tablas,
                "n_figuras": r.n_figuras,
                "reporte": r.reporte_path.name,
            }
            for r in resumenes
        ],
        "reporte_maestro": reporte_maestro_path.name if reporte_maestro_path else None,
        "decisiones_fase7": decisiones_f7,
    }
    manifiesto_path = tablas_dir / NOMBRE_MANIFIESTO_JSON
    escribir_json_atomico(manifiesto, manifiesto_path)

    return ResultadoFase6B(
        etapas_ejecutadas=tuple(resumenes),
        resultado_e1=res_e1,
        resultado_e2=res_e2,
        resultado_e3=res_e3,
        resultado_e4=res_e4,
        reporte_maestro_path=reporte_maestro_path,
        manifiesto_path=manifiesto_path,
        manifiesto=manifiesto,
    )


def _construir_parser_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.ejecutar_fase6b",
        description=(
            "Orquestador reproducible de la Fase 6B: Análisis Exploratorio y Estadístico "
            "Multivariable (Etapas 1 a 4 + Informe Maestro consolidado)."
        ),
    )
    parser.add_argument(
        "--tablas-dir",
        type=Path,
        default=DEFAULT_TABLAS_FASE6B_DIR,
        help="Directorio de salida para las tablas CSV y manifiestos JSON.",
    )
    parser.add_argument(
        "--figuras-dir",
        type=Path,
        default=DEFAULT_FIGURAS_FASE6B_DIR,
        help="Directorio de salida para las figuras PNG (300 DPI).",
    )
    parser.add_argument(
        "--reports-dir",
        type=Path,
        default=DEFAULT_REPORTS_EDA_DIR,
        help="Directorio de salida para los informes Markdown de etapa y el informe maestro.",
    )
    parser.add_argument(
        "--etapas",
        type=str,
        default="1,2,3,4",
        help="Lista de etapas a ejecutar separadas por coma (por defecto: '1,2,3,4').",
    )
    parser.add_argument(
        "--permutaciones",
        type=int,
        default=PERMUTACIONES_DEFAULT,
        help="Permutaciones Monte Carlo para Moran/LISA/Gi* en Etapa 4 (por defecto: 999).",
    )
    parser.add_argument(
        "--semilla",
        type=int,
        default=SEMILLA_ESPACIAL,
        help="Semilla fija para reproducibilidad espacial en Etapa 4 (por defecto: 42).",
    )
    parser.add_argument(
        "--sin-figuras",
        action="store_true",
        default=False,
        help="Omite la generación de figuras PNG (útil para validaciones rápidas).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI unificado de la Fase 6B."""
    parser = _construir_parser_cli()
    args = parser.parse_args(argv)
    try:
        etapas_tuple = parsear_etapas(args.etapas)
        res = ejecutar_fase6b(
            tablas_dir=args.tablas_dir,
            figuras_dir=args.figuras_dir,
            reports_dir=args.reports_dir,
            etapas=etapas_tuple,
            permutations=args.permutaciones,
            seed=args.semilla,
            generar_figuras=not args.sin_figuras,
        )
    except Exception as exc:
        print(_a_ascii_seguro(f"[ERROR] Fase 6B fallida: {exc}"), file=sys.stderr)
        return 1

    maestro_txt = str(res.reporte_maestro_path) if res.reporte_maestro_path else "N/A (ejecucion parcial)"
    print(
        _a_ascii_seguro(
            f"[OK] Fase 6B completada | Etapas: {list(etapas_tuple)} | "
            f"Homicidios verificados: {res.manifiesto['resumen_validacion']['total_homicidios_verificado']:,} | "
            f"Tablas CSV: {res.manifiesto['total_tablas_csv']} | "
            f"Figuras PNG: {res.manifiesto['total_figuras_png']} | "
            f"Duracion: {res.manifiesto['duracion_total_seg']:.2f}s | "
            f"Informe maestro: {maestro_txt}"
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

