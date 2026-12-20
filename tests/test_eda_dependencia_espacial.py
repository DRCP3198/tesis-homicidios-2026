"""Pruebas automatizadas para la Fase 6B — Etapa 4 (Dependencia espacial).

Verifica:
1. Suavizado Bayesiano Empírico (contracción de cantones pequeños hacia la media global).
2. Matrices de pesos W (`queen_cantonal`, `knn6_cantonal`, `queen_provincial`) con
   0 islas topológicas sobre `EPSG:32717`.
3. Moran global anual (`2010–2024`), Moran/Moran_Rate por regímenes, LISA local
   (`HH/LL/HL/LH/NS`) y Getis-Ord Gi* con conservación de los 38,565 homicidios.
4. Inmutabilidad SHA-256 de Fase 6A (incluyendo GeoPackage), determinismo exacto
   byte a byte con semilla fija y generación válida de 4 mapas/figuras PNG + reporte MD.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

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
    ORDEN_CLUSTERS_LISA,
    analizar_moran_global_anual,
    analizar_moran_y_local_por_regimen,
    calcular_tasa_bayesiano_empirico,
    construir_geometrias_y_pesos,
    ejecutar_etapa4,
    main,
)


@pytest.fixture(scope="module")
def insumos_geo():
    return cargar_insumos_fase6b(incluir_geometria=True)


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
        # En la escalada 2021–2024 debe haber autocorrelación espacial positiva significativa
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

        # 2. Reproducibilidad byte a byte de las 6 tablas CSV con semilla fija
        csvs_1 = sorted(p.name for p in r1_tab.glob("*.csv"))
        csvs_2 = sorted(p.name for p in r2_tab.glob("*.csv"))
        assert csvs_1 == csvs_2
        assert len(csvs_1) == 6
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
        assert "Moran_Rate" in texto and "LISA" in texto and "Gi*" in texto
        assert (
            res2.metadatos_validacion["resumen_validacion"]["total_homicidios_verificado"]
            == TOTAL_HOMICIDIOS_ESPERADOS
        )

