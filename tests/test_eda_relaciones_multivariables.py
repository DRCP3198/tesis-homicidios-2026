"""Pruebas automatizadas para la Fase 6B — Etapa 3 (Relaciones multivariables).

Verifica:
1. Lógica sintética de VIF (colinealidad exacta vs. ortogonalidad) y depuración iterativa.
2. Propiedades en datos reales: correlaciones nacionales (niveles vs. Δ1),
   descomposición between/within provincial, cero cruce entre provincias al rezagar,
   VIF < 5 en conjuntos seleccionados, CCF/Granger y escaladores exploratorios.
3. Inmutabilidad de Fase 6A (SHA-256), reproducibilidad byte a byte de las 10 tablas
   CSV y generación válida de las 5 figuras PNG y del informe Markdown.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.eda_espaciotemporal.eda_multivariable.contratos_eda import (
    PATH_HOMI_FINAL,
    PATH_PANEL_NACIONAL,
    PATH_PANEL_PROVINCIAL,
    PATH_POBLACION_CANTONAL,
    PATH_TASAS_CANTONAL_ANUAL,
    PATH_TASAS_CANTONAL_MENSUAL,
    TOTAL_HOMICIDIOS_ESPERADOS,
    calcular_sha256_archivo,
    cargar_insumos_fase6b,
)
from src.eda_espaciotemporal.eda_multivariable.relaciones_multivariables import (
    UMBRAL_VIF_ESTRICTO,
    analizar_correlaciones_nacional,
    analizar_multicolinealidad_vif,
    analizar_panel_provincial,
    analizar_rezagos_y_granger,
    calcular_vif_bloque,
    depurar_vif_iterativo,
    ejecutar_etapa3,
    evaluar_normalizacion_exploratoria,
    main,
)


@pytest.fixture(scope="module")
def insumos_reales():
    return cargar_insumos_fase6b(incluir_geometria=False)


class TestVifSintetico:
    def test_vif_colineal_exacto_y_depuracion_iterativa(self) -> None:
        rng = np.random.default_rng(7)
        x1 = rng.normal(0, 1, 150)
        x2 = rng.normal(0, 1, 150)
        x3 = 2.0 * x1 - 3.0 * x2  # Combinación lineal exacta
        x4 = x1 + rng.normal(0, 0.05, 150)  # Altamente colineal con x1
        df = pd.DataFrame({"x1": x1, "x2": x2, "x3": x3, "x4": x4})

        vif_ini = calcular_vif_bloque(df, ["x1", "x2", "x3"])
        assert np.isinf(vif_ini["vif"]).all()

        seleccion, hist = depurar_vif_iterativo(df, ["x1", "x2", "x3", "x4"], umbral=5.0)
        assert len(seleccion) == 2
        assert len(hist) > 0
        vif_fin = calcular_vif_bloque(df, seleccion)
        assert (vif_fin["vif"] < 5.0).all()


class TestRelacionesMultivariablesDatosReales:
    def test_correlaciones_nacionales_y_panel_provincial(self, insumos_reales) -> None:
        df_obj, mat_niv, mat_d1 = analizar_correlaciones_nacional(insumos_reales.nacional)
        assert set(df_obj["ventana"].unique()) == {
            "completa_2010_2024",
            "plan_2010_2023",
            "sin_ssc_2010_2011_2024",
        }
        # En Δ1 completo no debe haber falsas correlaciones gigantes
        d1_comp = df_obj[
            (df_obj["ventana"] == "completa_2010_2024")
            & (df_obj["transformacion"] == "diff1")
        ]
        assert (d1_comp["pearson_r"].abs() < 0.25).all()
        assert mat_niv.shape == (7, 8)
        assert mat_d1.shape == (7, 8)

        df_var, df_corr_p = analizar_panel_provincial(insumos_reales.provincial)
        # between + within debe sumar ~100%
        suma_pct = df_var["pct_varianza_between"] + df_var["pct_varianza_within"]
        assert np.allclose(suma_pct, 100.0, atol=0.5)

        # Verificar n exacto por vista (sin cruzar provincias en diff1!)
        n_por_vista = df_corr_p.groupby("vista_panel")["n"].first().to_dict()
        assert n_por_vista["pooled"] == 4_140
        assert n_por_vista["between_23_prov"] == 23
        assert n_por_vista["within_efectos_fijos"] == 4_140
        assert n_por_vista["diff1_intra_provincia"] == 23 * 179

    def test_vif_rezagos_y_normalizacion_reales(self, insumos_reales) -> None:
        df_vif, sel_niv, sel_d1 = analizar_multicolinealidad_vif(insumos_reales)
        assert len(sel_niv) >= 2
        assert len(sel_d1) >= 2

        # Verificar que el último paso de depuración cumple VIF < 5
        for esc in ("02_nucleo_niveles_iterativo", "03_nucleo_diff1_iterativo"):
            sub = df_vif[df_vif["escenario"] == esc]
            ult = sub[sub["paso_depuracion"] == sub["paso_depuracion"].max()]
            assert (ult["vif"] < UMBRAL_VIF_ESTRICTO).all()

        # Colinealidad exacta provincial detectada y conjunto limpio sano
        prov_col = df_vif[df_vif["escenario"] == "04_todas_pooled_colineal"]
        assert np.isinf(prov_col["vif"]).sum() == 3
        prov_limp = df_vif[df_vif["escenario"] == "05_limpias_pooled"]
        assert (prov_limp["vif"] < 2.0).all()

        ccf_nac, granger, ccf_prov = analizar_rezagos_y_granger(insumos_reales)
        # Verificar n exacto sin fuga futura ni cruce entre provincias
        k1_nac = ccf_nac[(ccf_nac["metodo"] == "diff1") & (ccf_nac["rezago_k_meses"] == 1)]
        assert (k1_nac["n"] == 178).all()
        pb_nac = ccf_nac[ccf_nac["metodo"] == "preblanqueo_ar"]
        assert (pb_nac["orden_ar_x"] >= 1).all()
        k1_prov = ccf_prov[ccf_prov["rezago_k_meses"] == 1]
        assert (k1_prov["n"] == 23 * 178).all()
        k12_prov = ccf_prov[ccf_prov["rezago_k_meses"] == 12]
        assert (k12_prov["n"] == 23 * 167).all()
        assert len(granger) == 6 * 5  # 6 exógenas núcleo x 5 rezagos

        df_norm, ratios = evaluar_normalizacion_exploratoria(insumos_reales)
        z_rows = df_norm[df_norm["metodo"] == "zscore"]
        mm_rows = df_norm[df_norm["metodo"] == "minmax"]
        assert np.allclose(z_rows["media"], 0.0, atol=1e-3)
        assert np.allclose(mm_rows["minimo"], 0.0, atol=1e-4)
        assert np.allclose(mm_rows["maximo"], 1.0, atol=1e-4)
        assert "nacional" in ratios and "provincial" in ratios


class TestEjecucionReproducibilidadEtapa3:
    def test_inmutabilidad_fase6a_reproducibilidad_y_salidas_cli(
        self, tmp_path: Path
    ) -> None:
        rutas_fuente = [
            PATH_PANEL_NACIONAL,
            PATH_PANEL_PROVINCIAL,
            PATH_POBLACION_CANTONAL,
            PATH_TASAS_CANTONAL_MENSUAL,
            PATH_TASAS_CANTONAL_ANUAL,
            PATH_HOMI_FINAL,
        ]
        hashes_antes = {r.name: calcular_sha256_archivo(r) for r in rutas_fuente}

        r1_tab = tmp_path / "r1" / "tablas"
        r1_fig = tmp_path / "r1" / "figuras"
        r1_rep = tmp_path / "r1" / "etapa3.md"

        rc = main(
            [
                "--tablas-dir",
                str(r1_tab),
                "--figuras-dir",
                str(r1_fig),
                "--report-path",
                str(r1_rep),
            ]
        )
        assert rc == 0

        r2_tab = tmp_path / "r2" / "tablas"
        r2_fig = tmp_path / "r2" / "figuras"
        r2_rep = tmp_path / "r2" / "etapa3.md"
        res2 = ejecutar_etapa3(
            tablas_dir=r2_tab,
            figuras_dir=r2_fig,
            report_path=r2_rep,
            generar_figuras=False,
        )

        # 1. Inmutabilidad absoluta de insumos de Fase 6A/5
        hashes_despues = {r.name: calcular_sha256_archivo(r) for r in rutas_fuente}
        assert hashes_antes == hashes_despues

        # 2. Reproducibilidad byte a byte de las 10 tablas CSV
        csvs_1 = sorted(p.name for p in r1_tab.glob("*.csv"))
        csvs_2 = sorted(p.name for p in r2_tab.glob("*.csv"))
        assert csvs_1 == csvs_2
        assert len(csvs_1) == 10
        for nombre in csvs_1:
            assert (r1_tab / nombre).read_bytes() == (r2_tab / nombre).read_bytes()

        # 3. 5 figuras PNG válidas
        pngs = sorted(r1_fig.glob("*.png"))
        assert len(pngs) == 5
        for png in pngs:
            assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
            assert png.stat().st_size > 10_000

        # 4. Reporte Markdown generado
        texto = r1_rep.read_text(encoding="utf-8")
        assert "VIF" in texto and "Granger" in texto and "RobustScaler" in texto
        assert (
            res2.metadatos_validacion["resumen_validacion"]["total_homicidios_verificado"]
            == TOTAL_HOMICIDIOS_ESPERADOS
        )
