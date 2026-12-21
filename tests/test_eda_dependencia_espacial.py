"""Pruebas automatizadas para la Fase 6B — Etapa 4 (Dependencia espacial).

Verifica:
1. Suavizado Bayesiano Empírico (contracción de cantones pequeños hacia la media global).
2. Matrices de pesos W (`queen_cantonal`, `knn6_cantonal`, `queen_provincial`) con
   0 islas topológicas sobre `EPSG:32717`.
3. Moran global anual (`2010–2024`), Moran/Moran_Rate por regímenes, LISA local
   (`HH/LL/HL/LH/NS`) y Getis-Ord Gi* con conservación de los 38,565 homicidios.
4. Auditoría de pruebas múltiples (FDR-BH):
   - Valores p ajustados finitos en [0, 1] y consistentes con Benjamini-Hochberg
     en todos los 218 cantones (y 23 provincias) de cada familia definida.
   - Coincidencia exacta entre categorías ajustadas y valores p ajustados.
   - Ausencia de clústeres o hotspots declarados significativos tras FDR cuando
     no superan el umbral alpha = 0.05.
   - Conservación íntegra de los resultados nominales exploratorios originales.
   - Coherencia entre tablas CSV, metadatos JSON e informe Markdown.
5. Inmutabilidad SHA-256 de Fase 6A (incluyendo GeoPackage), determinismo exacto
   byte a byte con semilla fija y generación válida de 4 mapas/figuras PNG + reporte MD.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from statsmodels.stats.multitest import multipletests

from src.eda_espaciotemporal.eda_multivariable.contratos_eda import (
    PATH_HOMI_FINAL,
    PATH_PANEL_NACIONAL,
    PATH_PANEL_PROVINCIAL,
    PATH_POBLACION_CANTONAL,
    PATH_TASAS_CANTONAL_ANUAL,
    PATH_TASAS_CANTONAL_MENSUAL,
    PATH_UNIDADES_CANTONALES_GPKG,
    TOTAL_HOMICIDIOS_ESPERADOS,
    calcular_sha256_archivo,
    cargar_insumos_fase6b,
)
from src.eda_espaciotemporal.eda_multivariable.dependencia_espacial import (
    ALPHA_ESPACIAL,
    ORDEN_CATEGORIAS_GI,
    ORDEN_CLUSTERS_LISA,
    PERMUTACIONES_DEFAULT,
    SEMILLA_ESPACIAL,
    ajustar_fdr_bh,
    analizar_moran_global_anual,
    analizar_moran_y_local_por_regimen,
    calcular_tasa_bayesiano_empirico,
    clasificar_gi_star,
    construir_geometrias_y_pesos,
    ejecutar_etapa4,
    main,
)


@pytest.fixture(scope="module")
def insumos_geo():
    return cargar_insumos_fase6b(incluir_geometria=True)


@pytest.fixture(scope="module")
def resultado_etapa4_999(insumos_geo, tmp_path_factory: pytest.TempPathFactory):
    """Ejecuta una sola vez la Etapa 4 con parámetros oficiales (M=999, seed=42) sin figuras."""
    base = tmp_path_factory.mktemp("etapa4_fdr_999")
    return ejecutar_etapa4(
        tablas_dir=base / "tablas",
        figuras_dir=base / "figuras",
        report_path=base / "etapa4_dependencia_espacial.md",
        datos=insumos_geo,
        permutations=PERMUTACIONES_DEFAULT,
        seed=SEMILLA_ESPACIAL,
        generar_figuras=False,
    )


class TestBayesianoEmpiricoSintetico:
    def test_contraccion_numeros_pequenos_y_validacion_poblacion(self) -> None:
        eventos = np.array([2, 200, 100, 50, 10], dtype=float)
        poblacion = np.array([1_000, 1_000_000, 500_000, 400_000, 200_000], dtype=float)
        tasa_cruda = eventos / poblacion * 100_000.0
        tasa_eb = calcular_tasa_bayesiano_empirico(eventos, poblacion)

        # El cantón muy pequeño (200/100k) se contrae fuertemente hacia la media global (~17.2)
        assert tasa_eb[0] < tasa_cruda[0] * 0.5
        # El cantón grande (20/100k) apenas se mueve
        assert abs(tasa_eb[1] - tasa_cruda[1]) < 1.0

        with pytest.raises(ValueError, match="población > 0"):
            calcular_tasa_bayesiano_empirico(np.array([1]), np.array([0]))


class TestAuditoriaPruebasMultiplesFDR:
    def test_helpers_fdr_bh_y_clasificacion_gi_star_sinteticos(self) -> None:
        # Validación de entradas inválidas
        with pytest.raises(ValueError):
            ajustar_fdr_bh(np.array([]))
        with pytest.raises(ValueError):
            ajustar_fdr_bh(np.array([-0.01, 0.2]))
        with pytest.raises(ValueError):
            ajustar_fdr_bh(np.array([0.1, 1.2]))

        # Caso controlado con señales verdaderas (99% y 95% tras BH) y ruido
        p_raw = np.array([0.0001, 0.015, 0.0002, 0.020, 0.5, 0.8])
        z_sim = np.array([4.2, 2.6, -4.1, -2.5, 0.5, -0.3])
        p_adj = ajustar_fdr_bh(p_raw, alpha=ALPHA_ESPACIAL)

        assert np.all(np.isfinite(p_adj))
        assert np.all((p_adj >= 0.0) & (p_adj <= 1.0))
        assert np.all(p_adj >= p_raw - 1e-12)

        cats_fdr = clasificar_gi_star(z_sim, p_adj, sufijo=" FDR")
        assert cats_fdr == [
            "Hotspot (99% FDR)",
            "Hotspot (95% FDR)",
            "Coldspot (99% FDR)",
            "Coldspot (95% FDR)",
            "NS",
            "NS",
        ]

        # Caso donde ningún p ajustado supera alpha = 0.05 -> todo NS
        p_nulo = np.array([0.04, 0.045, 0.2, 0.5])
        p_nulo_adj = ajustar_fdr_bh(p_nulo, alpha=ALPHA_ESPACIAL)
        assert np.all(p_nulo_adj >= ALPHA_ESPACIAL)
        assert clasificar_gi_star(np.array([2.5, -2.5, 1.0, -1.0]), p_nulo_adj, sufijo=" FDR") == [
            "NS",
            "NS",
            "NS",
            "NS",
        ]

    def test_fdr_aplicado_por_familia_y_coherencia_categorias_reales(
        self, resultado_etapa4_999
    ) -> None:
        df_loc = resultado_etapa4_999.tablas["e4_lisa_y_gi_cantonal_regimenes"]
        df_prov = resultado_etapa4_999.tablas["e4_lisa_provincial_regimenes"]
        df_res_lisa = resultado_etapa4_999.tablas["e4_resumen_clusters_lisa_por_regimen"]
        df_res_gi = resultado_etapa4_999.tablas["e4_resumen_gi_star_por_regimen"]

        # 1. Todos los p ajustados están en [0, 1] y son finitos
        for col in ("lisa_p_fdr", "gi_star_p_fdr"):
            vals = df_loc[col].to_numpy(dtype=float)
            assert np.all(np.isfinite(vals))
            assert np.all((vals >= 0.0) & (vals <= 1.0))
        prov_vals = df_prov["lisa_p_fdr"].to_numpy(dtype=float)
        assert np.all(np.isfinite(prov_vals))
        assert np.all((prov_vals >= 0.0) & (prov_vals <= 1.0))

        # 2. El ajuste FDR-BH se aplicó exactamente a los 218 cantones de cada corte
        assert (df_loc["familia_fdr_m"] == 218).all()
        for corte, sub in df_loc.groupby("corte"):
            assert len(sub) == 218, f"Corte {corte} debe contener 218 cantones"
            _, ref_lisa_fdr, _, _ = multipletests(
                sub["lisa_p_sim"].to_numpy(dtype=float), alpha=ALPHA_ESPACIAL, method="fdr_bh"
            )
            _, ref_gi_fdr, _, _ = multipletests(
                sub["gi_star_p_sim"].to_numpy(dtype=float), alpha=ALPHA_ESPACIAL, method="fdr_bh"
            )
            assert np.allclose(sub["lisa_p_fdr"].to_numpy(dtype=float), ref_lisa_fdr, atol=5e-4)
            assert np.allclose(sub["gi_star_p_fdr"].to_numpy(dtype=float), ref_gi_fdr, atol=5e-4)

        # Y a las 23 provincias de cada corte en la tabla provincial
        assert (df_prov["familia_fdr_m"] == 23).all()
        for corte, sub_p in df_prov.groupby("corte"):
            assert len(sub_p) == 23
            _, ref_prov_fdr, _, _ = multipletests(
                sub_p["lisa_p_sim"].to_numpy(dtype=float), alpha=ALPHA_ESPACIAL, method="fdr_bh"
            )
            assert np.allclose(sub_p["lisa_p_fdr"].to_numpy(dtype=float), ref_prov_fdr, atol=5e-4)

        # 3. Categorías ajustadas coinciden exactamente con los p ajustados
        assert (
            (df_loc["lisa_cluster_fdr_5pct"] != "NS") == (df_loc["lisa_p_fdr"] < ALPHA_ESPACIAL)
        ).all()
        assert (
            df_loc["lisa_sig_fdr_5pct"] == (df_loc["lisa_p_fdr"] < ALPHA_ESPACIAL)
        ).all()
        assert (
            df_loc["gi_star_sig_fdr_5pct"] == (df_loc["gi_star_p_fdr"] < ALPHA_ESPACIAL)
        ).all()
        assert (
            df_loc["gi_star_categoria_fdr"].tolist()
            == clasificar_gi_star(
                df_loc["gi_star_z_sim"].to_numpy(dtype=float),
                df_loc["gi_star_p_fdr"].to_numpy(dtype=float),
                sufijo=" FDR",
            )
        )
        assert (
            (df_prov["lisa_cluster_fdr_5pct"] != "NS") == (df_prov["lisa_p_fdr"] < ALPHA_ESPACIAL)
        ).all()

        # 4. Con M=999 y seed=42, ningún cantón ni provincia supera FDR-BH al 5%
        assert int(df_loc["lisa_sig_fdr_5pct"].sum()) == 0
        assert (df_loc["lisa_cluster_fdr_5pct"] == "NS").all()
        assert int(df_loc["gi_star_sig_fdr_5pct"].sum()) == 0
        assert (df_loc["gi_star_categoria_fdr"] == "NS").all()
        assert int(df_prov["lisa_sig_fdr_5pct"].sum()) == 0
        assert (df_prov["lisa_cluster_fdr_5pct"] == "NS").all()

        # 5. Los resultados nominales exploratorios originales se conservan íntegros
        sub_2124 = df_loc[df_loc["corte"] == "2021-2024"]
        assert int((sub_2124["lisa_cluster_5pct"] == "HH").sum()) == 22
        assert int((sub_2124["lisa_cluster_5pct"] == "LL").sum()) == 44
        assert int(sub_2124["gi_star_categoria"].str.startswith("Hotspot").sum()) == 21
        assert int(sub_2124["gi_star_categoria"].str.startswith("Coldspot").sum()) == 46

        # 6. Coherencia de tablas resumen (LISA y Gi*) y reporte Markdown
        for corte in ("2010-2017", "2018-2020", "2021-2024", "2010-2024_completo"):
            r_lisa = df_res_lisa[df_res_lisa["corte"] == corte]
            r_gi = df_res_gi[df_res_gi["corte"] == corte]
            assert int(r_lisa["n_cantones"].sum()) == 218
            assert int(r_lisa["n_cantones_fdr"].sum()) == 218
            assert int(r_lisa[r_lisa["cluster_lisa"] != "NS"]["n_cantones_fdr"].sum()) == 0
            assert int(r_gi["n_cantones_nominal"].sum()) == 218
            assert int(r_gi["n_cantones_fdr"].sum()) == 218
            assert set(r_gi["categoria_gi_star"]) == set(ORDEN_CATEGORIAS_GI)
            assert int(r_gi[r_gi["categoria_gi_star"] != "NS"]["n_cantones_fdr"].sum()) == 0

        assert (
            int(df_res_gi[df_res_gi["corte"] == "2010-2024_completo"]["homicidios_nominal"].sum())
            == TOTAL_HOMICIDIOS_ESPERADOS
        )
        assert (
            int(df_res_gi[df_res_gi["corte"] == "2010-2024_completo"]["homicidios_fdr"].sum())
            == TOTAL_HOMICIDIOS_ESPERADOS
        )

        # Verificación de metadatos JSON y coherencia textual del informe Markdown
        aud = resultado_etapa4_999.metadatos_validacion["auditoria_pruebas_multiples"]
        assert aud["tamano_familia_cantonal_m"] == 218
        assert aud["tamano_familia_provincial_m"] == 23
        assert aud["sensibilidad_familias_conjuntas"]["cuatro_cortes_m872"]["lisa_n_sig_fdr_5pct"] == 0
        assert aud["sensibilidad_familias_conjuntas"]["cuatro_cortes_m872"]["gi_n_sig_fdr_5pct"] == 0

        texto_md = resultado_etapa4_999.reporte_path.read_text(encoding="utf-8")
        for marcador in (
            "FDR-BH",
            "0` cantones resultan significativos en LISA",
            "0` cantones resultan significativos en Getis-Ord `Gi*`",
            "exploratorios nominales",
            "m = 218",
            "m = 872",
            "e4_resumen_gi_star_por_regimen.csv",
            "e4_auditoria_moran_global_fdr.csv",
        ):
            assert marcador in texto_md

    def test_auditoria_fdr_pruebas_globales_moran_y_sensibilidad(
        self, resultado_etapa4_999
    ) -> None:
        df_anual = resultado_etapa4_999.tablas["e4_moran_global_anual_cantonal"]
        df_reg = resultado_etapa4_999.tablas["e4_moran_global_regimenes"]
        df_aud_glob = resultado_etapa4_999.tablas["e4_auditoria_moran_global_fdr"]

        # 1. Todos los valores p ajustados globales son finitos y están en [0, 1]
        for df_g in (df_anual, df_reg):
            for col_p, col_fdr in (
                ("moran_p_sim_tasa", "moran_p_fdr_tasa"),
                ("moran_rate_p_sim", "moran_rate_p_fdr"),
            ):
                p_nom = df_g[col_p].to_numpy(dtype=float)
                p_fdr = df_g[col_fdr].to_numpy(dtype=float)
                assert np.all(np.isfinite(p_fdr))
                assert np.all((p_fdr >= 0.0) & (p_fdr <= 1.0))
                assert np.all(p_fdr >= p_nom - 1e-4)

        # 2. Recálculo independiente de FDR-BH por familia anual (m = 15 por matriz y estadístico)
        assert (df_anual["familia_fdr_m"] == 15).all()
        assert set(df_anual["rol_hipotesis"]) == {"principal", "sensibilidad_matriz_w"}
        for mw, sub in df_anual.groupby("matriz_w"):
            assert len(sub) == 15
            _, ref_tasa, _, _ = multipletests(
                sub["moran_p_sim_tasa"].to_numpy(dtype=float), alpha=ALPHA_ESPACIAL, method="fdr_bh"
            )
            _, ref_rate, _, _ = multipletests(
                sub["moran_rate_p_sim"].to_numpy(dtype=float), alpha=ALPHA_ESPACIAL, method="fdr_bh"
            )
            assert np.allclose(sub["moran_p_fdr_tasa"].to_numpy(dtype=float), ref_tasa, atol=5e-4)
            assert np.allclose(sub["moran_rate_p_fdr"].to_numpy(dtype=float), ref_rate, atol=5e-4)

        # 3. Separación explícita de regímenes disjuntos (m=3) vs ventanas solapadas (m=2)
        assert set(df_reg["tipo_corte_temporal"]) == {
            "regimen_disjunto",
            "ventana_solapada_sensibilidad",
        }
        assert set(df_reg["rol_hipotesis"]) == {
            "principal",
            "sensibilidad_matriz_w",
            "contraste_escala_maup",
            "sensibilidad_ventana_solapada",
        }
        for fam, sub in df_reg.groupby("familia_fdr_global"):
            esperado_m = 3 if "m3" in str(fam) else 2
            assert len(sub) == esperado_m
            assert (sub["familia_fdr_m"] == esperado_m).all()
            _, ref_tasa, _, _ = multipletests(
                sub["moran_p_sim_tasa"].to_numpy(dtype=float), alpha=ALPHA_ESPACIAL, method="fdr_bh"
            )
            _, ref_rate, _, _ = multipletests(
                sub["moran_rate_p_sim"].to_numpy(dtype=float), alpha=ALPHA_ESPACIAL, method="fdr_bh"
            )
            assert np.allclose(sub["moran_p_fdr_tasa"].to_numpy(dtype=float), ref_tasa, atol=5e-4)
            assert np.allclose(sub["moran_rate_p_fdr"].to_numpy(dtype=float), ref_rate, atol=5e-4)

        # 4. Conservación de hallazgos nominales y confirmación FDR global cantonal (M=999, seed=42)
        queen_anual = df_anual[df_anual["matriz_w"] == "queen_cantonal"]
        assert int(queen_anual["sig_moran_rate_5pct"].sum()) == 15
        assert int(queen_anual["sig_moran_rate_fdr_5pct"].sum()) == 15
        assert int(queen_anual["sig_moran_tasa_5pct"].sum()) == 14
        assert int(queen_anual["sig_moran_tasa_fdr_5pct"].sum()) == 14
        fila_2016_q = queen_anual[queen_anual["anio"] == 2016].iloc[0]
        assert bool(fila_2016_q["sig_moran_tasa_fdr_5pct"]) is False
        assert bool(fila_2016_q["sig_moran_rate_fdr_5pct"]) is True

        prov_reg = df_reg[df_reg["escala"] == "provincial_23"]
        assert int(prov_reg["sig_moran_rate_5pct"].sum()) == 0
        assert int(prov_reg["sig_moran_rate_fdr_5pct"].sum()) == 0

        # 5. Coherencia de tabla e4_auditoria_moran_global_fdr, JSON y reporte Markdown
        assert {"cota_conjunta_moran_rate_m45", "cota_conjunta_todas_pruebas_globales_m90"}.issubset(
            set(df_aud_glob["familia"])
        )
        aud_glob = resultado_etapa4_999.metadatos_validacion["auditoria_pruebas_multiples"][
            "global_moran"
        ]
        assert aud_glob["total_pruebas_globales_ejecutadas"] == 90
        assert aud_glob["familias_principales"]["F1_cantonal_anual_queen_m15"]["n_sig_fdr_5pct"] == 15
        assert aud_glob["familias_principales"]["F2_cantonal_regimenes_disjuntos_queen_m3"]["n_sig_fdr_5pct"] == 3
        assert aud_glob["familias_principales"]["F3_provincial_regimenes_disjuntos_queen_m3"]["n_sig_fdr_5pct"] == 0
        assert aud_glob["sensibilidad_omnibus_conservadora"]["moran_rate_m45"]["cantonal_n_sig_fdr_5pct"] == 40
        assert aud_glob["sensibilidad_omnibus_conservadora"]["todas_pruebas_globales_m90"]["n_sig_fdr_5pct"] == 79

        texto_md = resultado_etapa4_999.reporte_path.read_text(encoding="utf-8")
        for marcador in (
            "no son `90` hipótesis independientes",
            "m = 15",
            "m = 45",
            "m = 90",
            "regímenes disjuntos",
            "ventanas solapadas",
        ):
            assert marcador in texto_md


class TestDependenciaEspacialDatosReales:
    def test_matrices_w_sin_islas_y_moran_lisa_reales(self, insumos_geo) -> None:
        gdf_cant, gdf_prov, pesos, df_w = construir_geometrias_y_pesos(
            insumos_geo.unidades_geo
        )
        assert len(gdf_cant) == 218
        assert len(gdf_prov) == 23
        assert (df_w["n_islas"] == 0).all()
        assert int((~gdf_prov.geometry.is_valid).sum()) == 0

        # Usar 199 permutaciones en prueba unitaria para rapidez manteniendo rigor
        df_anual = analizar_moran_global_anual(
            insumos_geo.cantonal_anual, gdf_cant, pesos, permutations=199, seed=42
        )
        assert len(df_anual) == 30  # 15 años x 2 matrices
        queen_anual = df_anual[df_anual["matriz_w"] == "queen_cantonal"]
        assert int(queen_anual["homicidios_anio"].sum()) == TOTAL_HOMICIDIOS_ESPERADOS
        # En la escalada 2021–2024 debe haber autocorrelación espacial global positiva significativa
        anios_esc = queen_anual[queen_anual["anio"] >= 2021]
        assert (anios_esc["moran_rate_I"] > 0.2).all()
        assert anios_esc["sig_moran_rate_5pct"].all()

        df_reg, df_lisa_cant, df_res_lisa, df_lisa_prov = (
            analizar_moran_y_local_por_regimen(
                insumos_geo, gdf_cant, gdf_prov, pesos, permutations=199, seed=42
            )
        )
        assert len(df_lisa_cant) == 218 * 4
        assert len(df_lisa_prov) == 23 * 4
        assert set(df_lisa_cant["lisa_cluster_5pct"].unique()).issubset(
            set(ORDEN_CLUSTERS_LISA)
        )
        assert set(df_lisa_cant["lisa_cluster_fdr_5pct"].unique()).issubset(
            set(ORDEN_CLUSTERS_LISA)
        )

        # Conservación exacta de 38,565 en el corte completo 2010–2024
        comp_cant = df_lisa_cant[df_lisa_cant["corte"] == "2010-2024_completo"]
        comp_prov = df_lisa_prov[df_lisa_prov["corte"] == "2010-2024_completo"]
        assert int(comp_cant["homicidios"].sum()) == TOTAL_HOMICIDIOS_ESPERADOS
        assert int(comp_prov["homicidios"].sum()) == TOTAL_HOMICIDIOS_ESPERADOS
        assert len(df_reg) == 15  # 5 cortes x 2 matrices cantonal + 5 cortes provincial
        assert int(
            df_res_lisa[df_res_lisa["corte"] == "2010-2024_completo"]["homicidios"].sum()
        ) == TOTAL_HOMICIDIOS_ESPERADOS


class TestEjecucionReproducibilidadEtapa4:
    def test_inmutabilidad_fase6a_reproducibilidad_y_salidas_cli(
        self, tmp_path: Path
    ) -> None:
        rutas_fuente = [
            PATH_PANEL_NACIONAL,
            PATH_PANEL_PROVINCIAL,
            PATH_POBLACION_CANTONAL,
            PATH_TASAS_CANTONAL_MENSUAL,
            PATH_TASAS_CANTONAL_ANUAL,
            PATH_UNIDADES_CANTONALES_GPKG,
            PATH_HOMI_FINAL,
        ]
        hashes_antes = {r.name: calcular_sha256_archivo(r) for r in rutas_fuente}

        r1_tab = tmp_path / "r1" / "tablas"
        r1_fig = tmp_path / "r1" / "figuras"
        r1_rep = tmp_path / "r1" / "etapa4.md"

        rc = main(
            [
                "--tablas-dir",
                str(r1_tab),
                "--figuras-dir",
                str(r1_fig),
                "--report-path",
                str(r1_rep),
                "--permutaciones",
                "199",
            ]
        )
        assert rc == 0

        r2_tab = tmp_path / "r2" / "tablas"
        r2_fig = tmp_path / "r2" / "figuras"
        r2_rep = tmp_path / "r2" / "etapa4.md"
        res2 = ejecutar_etapa4(
            tablas_dir=r2_tab,
            figuras_dir=r2_fig,
            report_path=r2_rep,
            permutations=199,
            generar_figuras=False,
        )

        # 1. Inmutabilidad absoluta de todos los insumos de Fase 6A/5 (incl. GPKG)
        hashes_despues = {r.name: calcular_sha256_archivo(r) for r in rutas_fuente}
        assert hashes_antes == hashes_despues

        # 2. Reproducibilidad byte a byte de las 8 tablas CSV con semilla fija
        csvs_1 = sorted(p.name for p in r1_tab.glob("*.csv"))
        csvs_2 = sorted(p.name for p in r2_tab.glob("*.csv"))
        assert csvs_1 == csvs_2
        assert len(csvs_1) == 8
        for nombre in csvs_1:
            assert (r1_tab / nombre).read_bytes() == (r2_tab / nombre).read_bytes()

        # 3. 4 figuras PNG válidas
        pngs = sorted(r1_fig.glob("*.png"))
        assert len(pngs) == 4
        for png in pngs:
            assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
            assert png.stat().st_size > 10_000

        # 4. Reporte Markdown generado
        texto = r1_rep.read_text(encoding="utf-8")
        assert "Moran_Rate" in texto and "LISA" in texto and "Gi*" in texto and "FDR-BH" in texto
        assert (
            res2.metadatos_validacion["resumen_validacion"]["total_homicidios_verificado"]
            == TOTAL_HOMICIDIOS_ESPERADOS
        )
