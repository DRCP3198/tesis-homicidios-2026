"""Pruebas automatizadas para la Fase 6B — Etapa 2 (Dinámica temporal).

Verifica:
1. Lógica estadística sintética: prueba de Chow (quiebre vs. sin quiebre) y
   clasificación conjunta ADF + KPSS (ruido blanco I(0) vs. caminata aleatoria I(1)).
2. Propiedades en datos reales de Fase 6A: identidad aditiva STL, fuerzas F_T/F_S,
   quiebre 2021, escalón de enero, batería ADF+KPSS nacional y de 23 provincias,
   ACF/PACF (lags 1..24) y Ljung-Box.
3. Inmutabilidad de Fase 6A (SHA-256), reproducibilidad byte a byte de CSVs y
   generación válida de las 5 figuras PNG y del informe Markdown.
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
from src.eda_espaciotemporal.eda_multivariable.dinamica_temporal import (
    analizar_acf_pacf_y_ljung_box,
    analizar_estacionalidad_y_calendario,
    analizar_tendencias_y_quiebres,
    calcular_prueba_chow_tendencia,
    ejecutar_adf_kpss_serie,
    ejecutar_etapa2,
    evaluar_estacionariedad_nacional,
    evaluar_estacionariedad_provincial,
    main,
)


@pytest.fixture(scope="module")
def insumos_reales():
    return cargar_insumos_fase6b(incluir_geometria=False)


class TestLogicaTemporalSintetica:
    def test_chow_detecta_quiebre_y_no_rechaza_linea_estable(self) -> None:
        rng = np.random.default_rng(42)
        t = np.arange(120, dtype=float)
        y_estable = 1.0 + 0.02 * t + rng.normal(0.0, 0.1, size=120)
        res_estable = calcular_prueba_chow_tendencia(y_estable, indice_quiebre=60)
        assert res_estable["p_valor_chow"] > 0.05

        y_quiebre = y_estable.copy()
        y_quiebre[60:] += 3.0 + 0.15 * (t[60:] - 60.0)
        res_quiebre = calcular_prueba_chow_tendencia(y_quiebre, indice_quiebre=60)
        assert res_quiebre["p_valor_chow"] < 0.001
        assert res_quiebre["f_chow"] > 50.0

    def test_adf_kpss_clasifica_i0_y_i1(self) -> None:
        rng = np.random.default_rng(123)
        ruido_blanco = pd.Series(rng.normal(0.0, 1.0, size=200))
        res_i0 = ejecutar_adf_kpss_serie(ruido_blanco)
        assert res_i0["diagnostico"] == "Estacionaria (I(0))"
        assert res_i0["adf_p"] < 0.05
        assert res_i0["kpss_p"] >= 0.05

        caminata = pd.Series(np.cumsum(rng.normal(0.15, 1.0, size=200)))
        res_i1 = ejecutar_adf_kpss_serie(caminata)
        assert res_i1["diagnostico"] == "No estacionaria (I(1))"
        assert res_i1["adf_p"] >= 0.05
        assert res_i1["kpss_p"] < 0.05

        constante = pd.Series(np.ones(50))
        assert ejecutar_adf_kpss_serie(constante)["diagnostico"] == "constante_o_insuficiente"


class TestDinamicaTemporalDatosReales:
    def test_stl_quiebres_y_escalon_enero(self, insumos_reales) -> None:
        df_stl, df_fuerza, top_prov = analizar_tendencias_y_quiebres(insumos_reales)
        assert len(df_stl) == 180
        assert len(top_prov) == 6
        assert top_prov[0][0] == "09"  # Guayas

        # Identidad aditiva exacta de descomposición STL
        reconstruida = (
            df_stl["stl_tendencia"] + df_stl["stl_estacional"] + df_stl["stl_residuo"]
        )
        assert np.allclose(reconstruida, df_stl["tasa_observada"], atol=1e-4)

        nac_row = df_fuerza[df_fuerza["unidad"] == "Ecuador Continental (tasa cruda)"].iloc[0]
        assert 0.85 <= nac_row["fuerza_tendencia_FT"] <= 1.0
        assert 0.0 <= nac_row["fuerza_estacionalidad_FS"] <= 1.0
        assert bool(nac_row["quiebre_2021_significativo_5pct"]) is True

        df_estac, res_cal = analizar_estacionalidad_y_calendario(
            df_stl, insumos_reales.nacional
        )
        assert len(df_estac) == 12
        esc = res_cal["escalon_enero_poblacion"]
        assert esc["n_saltos_enero"] == 14
        assert esc["cambio_pct_max_feb_dic"] == 0.0
        assert esc["cambio_pct_medio_enero"] > 0.5

    def test_estacionariedad_nacional_provincial_y_correlogramas(self, insumos_reales) -> None:
        df_adf_nac = evaluar_estacionariedad_nacional(insumos_reales.nacional)
        tasa_lvl = df_adf_nac[
            (df_adf_nac["ventana"] == "completa_2010_2024")
            & (df_adf_nac["variable"] == "tasa_mensual_no_anualizada_100k")
            & (df_adf_nac["transformacion"] == "nivel")
            & (df_adf_nac["especificacion"] == "constante (c)")
        ].iloc[0]
        assert tasa_lvl["diagnostico"] == "No estacionaria (I(1))"

        tasa_d1 = df_adf_nac[
            (df_adf_nac["ventana"] == "completa_2010_2024")
            & (df_adf_nac["variable"] == "tasa_mensual_no_anualizada_100k")
            & (df_adf_nac["transformacion"] == "diff1")
        ].iloc[0]
        assert tasa_d1["diagnostico"] == "Estacionaria (I(0))"

        df_adf_prov = evaluar_estacionariedad_provincial(insumos_reales.provincial)
        # 23 provincias x 2 variables x 2 transformaciones = 92 filas
        assert len(df_adf_prov) == 92
        assert df_adf_prov["adf_stat"].notna().all()

        _, _, top_prov = analizar_tendencias_y_quiebres(insumos_reales)
        df_acf, df_lb = analizar_acf_pacf_y_ljung_box(insumos_reales, top_prov)
        assert len(df_acf[df_acf["transformacion"] == "nivel"]) == 24
        assert (df_acf["acf"].abs() <= 1.0).all()
        assert len(df_lb[df_lb["escala"] == "nacional"]) == 16  # 4 transformaciones x 4 lags
        assert len(df_lb[df_lb["escala"] == "provincial"]) == 48  # 6 provs x 2 transf x 4 lags


class TestEjecucionReproducibilidadEtapa2:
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

        run1_tab = tmp_path / "r1" / "tablas"
        run1_fig = tmp_path / "r1" / "figuras"
        run1_rep = tmp_path / "r1" / "etapa2.md"

        rc = main(
            [
                "--tablas-dir",
                str(run1_tab),
                "--figuras-dir",
                str(run1_fig),
                "--report-path",
                str(run1_rep),
            ]
        )
        assert rc == 0

        run2_tab = tmp_path / "r2" / "tablas"
        run2_fig = tmp_path / "r2" / "figuras"
        run2_rep = tmp_path / "r2" / "etapa2.md"
        res2 = ejecutar_etapa2(
            tablas_dir=run2_tab,
            figuras_dir=run2_fig,
            report_path=run2_rep,
            generar_figuras=False,
        )

        # 1. Inmutabilidad absoluta de insumos de Fase 6A/5
        hashes_despues = {r.name: calcular_sha256_archivo(r) for r in rutas_fuente}
        assert hashes_antes == hashes_despues

        # 2. Reproducibilidad byte a byte de las 7 tablas CSV
        csvs_1 = sorted(p.name for p in run1_tab.glob("*.csv"))
        csvs_2 = sorted(p.name for p in run2_tab.glob("*.csv"))
        assert csvs_1 == csvs_2
        assert len(csvs_1) == 7
        for nombre in csvs_1:
            assert (run1_tab / nombre).read_bytes() == (run2_tab / nombre).read_bytes()

        # 3. Verificación de las 5 figuras PNG válidas
        pngs = sorted(run1_fig.glob("*.png"))
        assert len(pngs) == 5
        for png in pngs:
            assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
            assert png.stat().st_size > 10_000

        # 4. Reporte Markdown generado y con verificación de 38,565
        texto = run1_rep.read_text(encoding="utf-8")
        assert "38,565" in texto
        assert "ADF" in texto and "KPSS" in texto and "Ljung-Box" in texto
        assert (
            res2.metadatos_validacion["resumen_validacion"]["total_homicidios_verificado"]
            == TOTAL_HOMICIDIOS_ESPERADOS
        )

