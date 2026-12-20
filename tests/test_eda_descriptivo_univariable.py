"""Pruebas automatizadas para la Fase 6B — Etapa 1 (Análisis descriptivo y univariable).

Verifica:
1. Capa de contratos (`contratos_eda.py`): lectura validada, esquemas, llaves,
   conservación exacta de los 38,565 homicidios y fallos controlados.
2. Cálculos estadísticos (`descriptivo_univariable.py`): descriptivos completos,
   ceros/conteos, detección IQR y MAD sin eliminación de registros, Pareto/Gini,
   regímenes temporales y perfil criminológico.
3. Inmutabilidad de insumos de Fase 6A (SHA-256 antes y después), reproducibilidad
   determinista entre corridas y generación real de tablas, figuras PNG y reporte MD.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.eda_espaciotemporal.eda_multivariable.contratos_eda import (
    COLUMNAS_PANEL_NACIONAL,
    ORDEN_REGIMENES,
    PATH_HOMI_FINAL,
    PATH_PANEL_NACIONAL,
    PATH_PANEL_PROVINCIAL,
    PATH_POBLACION_CANTONAL,
    PATH_TASAS_CANTONAL_ANUAL,
    PATH_TASAS_CANTONAL_MENSUAL,
    TOTAL_HOMICIDIOS_ESPERADOS,
    asignar_regimen_temporal,
    calcular_sha256_archivo,
    cargar_insumos_fase6b,
    validar_esquema_y_calidad,
)
from src.eda_espaciotemporal.eda_multivariable.descriptivo_univariable import (
    analizar_ceros_y_conteos,
    analizar_perfil_criminologico,
    calcular_concentracion_pareto,
    calcular_estadisticas_univariables,
    comparar_regimenes_temporales,
    detectar_atipicos_iqr_mad,
    ejecutar_etapa1,
    main,
)


@pytest.fixture(scope="module")
def insumos_reales():
    """Carga una única vez en modo solo lectura los artefactos verificados de Fase 6A."""
    return cargar_insumos_fase6b(incluir_geometria=True)


# ---------------------------------------------------------------------------
# 1. Pruebas de contratos y lectura validada
# ---------------------------------------------------------------------------


class TestContratosEda:
    def test_conservacion_exacta_38565_en_todas_las_escalas(self, insumos_reales) -> None:
        totales = insumos_reales.resumen_validacion["homicidios_por_escala"]
        assert totales == {
            "nacional": TOTAL_HOMICIDIOS_ESPERADOS,
            "provincial": TOTAL_HOMICIDIOS_ESPERADOS,
            "cantonal_mensual": TOTAL_HOMICIDIOS_ESPERADOS,
            "cantonal_anual": TOTAL_HOMICIDIOS_ESPERADOS,
            "homi_final": TOTAL_HOMICIDIOS_ESPERADOS,
        }
        assert insumos_reales.nacional.shape == (180, 30)
        assert insumos_reales.provincial.shape == (4_140, 16)
        assert insumos_reales.cantonal_mensual.shape == (39_240, 15)
        assert insumos_reales.cantonal_anual.shape == (3_270, 13)
        assert insumos_reales.poblacion.shape == (5_746, 11)
        assert insumos_reales.unidades_geo is not None
        assert len(insumos_reales.unidades_geo) == 218
        assert insumos_reales.unidades_geo.crs.to_epsg() == 32717

    def test_validar_esquema_falla_si_falta_columna(self) -> None:
        df_bad = pd.DataFrame({"periodo": ["2010-01"]})
        with pytest.raises(ValueError, match="Faltan columnas requeridas"):
            validar_esquema_y_calidad(
                df_bad,
                nombre="test",
                columnas_requeridas=COLUMNAS_PANEL_NACIONAL,
                llave=("periodo",),
            )

    def test_validar_esquema_falla_con_infinitos_o_duplicados(self) -> None:
        df_inf = pd.DataFrame({"periodo": ["2010-01", "2010-02"], "x": [1.0, np.inf]})
        with pytest.raises(ValueError, match="valores infinitos"):
            validar_esquema_y_calidad(
                df_inf, nombre="test_inf", columnas_requeridas=("periodo", "x"), llave=("periodo",)
            )

        df_dup = pd.DataFrame({"periodo": ["2010-01", "2010-01"], "x": [1.0, 2.0]})
        with pytest.raises(ValueError, match="duplicados en llave"):
            validar_esquema_y_calidad(
                df_dup, nombre="test_dup", columnas_requeridas=("periodo", "x"), llave=("periodo",)
            )

    def test_asignar_regimen_temporal_bordes_y_error(self) -> None:
        anios = pd.Series([2010, 2017, 2018, 2020, 2021, 2024])
        regs = asignar_regimen_temporal(anios)
        assert list(regs) == [
            "2010-2017",
            "2010-2017",
            "2018-2020",
            "2018-2020",
            "2021-2024",
            "2021-2024",
        ]
        assert tuple(regs.cat.categories) == ORDEN_REGIMENES

        with pytest.raises(ValueError, match="fuera de la ventana"):
            asignar_regimen_temporal(pd.Series([2009, 2025]))


# ---------------------------------------------------------------------------
# 2. Pruebas unitarias sobre lógica estadística
# ---------------------------------------------------------------------------


class TestEstadisticaUnivariable:
    def test_descriptivos_sinteticos_exactos_y_moda(self) -> None:
        df = pd.DataFrame(
            {
                "discreta": [0, 0, 2, 2, 2, 10],
                "continua_unica": [1.1, 2.2, 3.3, 4.4, 5.5, 6.6],
            }
        )
        res = calcular_estadisticas_univariables(
            df, ["discreta", "continua_unica"], escala="sintetico"
        ).set_index("variable")

        assert res.loc["discreta", "media"] == pytest.approx(16 / 6, rel=1e-5)
        assert res.loc["discreta", "mediana"] == pytest.approx(2.0)
        assert res.loc["discreta", "moda"] == pytest.approx(2.0)
        assert res.loc["discreta", "nota_moda"] == "unica"
        assert res.loc["discreta", "n_ceros"] == 2
        assert res.loc["discreta", "pct_ceros"] == pytest.approx(33.3333, rel=1e-3)
        assert res.loc["discreta", "iqr"] == pytest.approx(2.0 - 0.5)

        assert pd.isna(res.loc["continua_unica", "moda"])
        assert res.loc["continua_unica", "nota_moda"] == "sin_repeticion"

    def test_atipicos_iqr_mad_sin_eliminar_y_mad_cero(self) -> None:
        df = pd.DataFrame(
            {
                "normal_con_extremo": [10.0, 11.0, 10.5, 9.8, 10.2, 10.1, 9.9, 10.3, 10.4, 100.0],
                "inflada_ceros": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.2, 1.1, 50.0],
            }
        )
        n_antes = len(df)
        res = detectar_atipicos_iqr_mad(
            df, ["normal_con_extremo", "inflada_ceros"], escala="sintetico"
        ).set_index("variable")

        # Nunca modifica ni elimina filas del DataFrame original
        assert len(df) == n_antes
        assert res.loc["normal_con_extremo", "n_atipicos_iqr_sup"] == 1
        assert res.loc["normal_con_extremo", "n_atipicos_mad_sup"] == 1
        assert bool(res.loc["normal_con_extremo", "mad_es_cero"]) is False

        # En serie con >50% ceros, MAD global = 0 -> bandera explícita + MAD sobre positivos
        assert bool(res.loc["inflada_ceros", "mad_es_cero"]) is True
        assert pd.isna(res.loc["inflada_ceros", "n_atipicos_mad_total"])
        assert res.loc["inflada_ceros", "n_atipicos_mad_positivos_sup"] == 1

    def test_ceros_pareto_regimenes_y_criminologia_en_datos_reales(
        self, insumos_reales
    ) -> None:
        df_ceros, cantones_cero = analizar_ceros_y_conteos(insumos_reales)
        assert list(df_ceros["suma_homicidios"]) == [TOTAL_HOMICIDIOS_ESPERADOS] * 4
        assert len(cantones_cero) == 5

        pareto_prov, gini_prov = calcular_concentracion_pareto(
            insumos_reales.provincial,
            columna_unidad="dpa_provin",
            columna_etiqueta="provincia_etiqueta",
            escala="provincial",
        )
        assert int(pareto_prov["homicidios"].sum()) == TOTAL_HOMICIDIOS_ESPERADOS
        assert pareto_prov["pct_acumulado_homicidios"].iloc[-1] == pytest.approx(100.0, abs=1e-2)
        assert 0.5 < gini_prov < 1.0
        assert pareto_prov.iloc[0]["provincia_etiqueta"] == "Guayas"

        regimenes = comparar_regimenes_temporales(insumos_reales)
        reg_nac_solo = regimenes["nacional"][
            regimenes["nacional"]["tipo_corte"] == "regimen_temporal"
        ]
        vent_nac_solo = regimenes["nacional"][
            regimenes["nacional"]["tipo_corte"] == "ventana_tesis"
        ]
        assert int(reg_nac_solo["total_homicidios"].sum()) == TOTAL_HOMICIDIOS_ESPERADOS
        assert int(vent_nac_solo["total_homicidios"].sum()) == TOTAL_HOMICIDIOS_ESPERADOS
        assert int(regimenes["provincial"]["total_homicidios"].sum()) == TOTAL_HOMICIDIOS_ESPERADOS
        assert int(regimenes["cantonal"]["total_homicidios"].sum()) == TOTAL_HOMICIDIOS_ESPERADOS

        crim_cat, crim_num = analizar_perfil_criminologico(insumos_reales.homi_final)
        for var in crim_cat["variable"].unique():
            suma_var = int(crim_cat.loc[crim_cat["variable"] == var, "frecuencia"].sum())
            assert suma_var == TOTAL_HOMICIDIOS_ESPERADOS
        edad_row = crim_num[crim_num["variable"] == "edad_victima"].iloc[0]
        assert int(edad_row["n_nulos"]) == 337


# ---------------------------------------------------------------------------
# 3. Integración: inmutabilidad de Fase 6A, reproducibilidad y generación real
# ---------------------------------------------------------------------------


class TestEjecucionReproducibilidadEtapa1:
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

        run1_tab = tmp_path / "run1" / "tablas"
        run1_fig = tmp_path / "run1" / "figuras"
        run1_rep = tmp_path / "run1" / "etapa1.md"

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

        # Segunda ejecución (sin figuras para acelerar) para verificar determinismo exacto
        run2_tab = tmp_path / "run2" / "tablas"
        run2_fig = tmp_path / "run2" / "figuras"
        run2_rep = tmp_path / "run2" / "etapa1.md"
        res2 = ejecutar_etapa1(
            tablas_dir=run2_tab,
            figuras_dir=run2_fig,
            report_path=run2_rep,
            generar_figuras=False,
        )

        # 1. Inmutabilidad absoluta de archivos fuente de Fase 6A y Fase 5
        hashes_despues = {r.name: calcular_sha256_archivo(r) for r in rutas_fuente}
        assert hashes_antes == hashes_despues

        # 2. Reproducibilidad byte a byte de todas las tablas CSV
        csvs_run1 = sorted(p.name for p in run1_tab.glob("*.csv"))
        csvs_run2 = sorted(p.name for p in run2_tab.glob("*.csv"))
        assert csvs_run1 == csvs_run2
        assert len(csvs_run1) == 15
        for nombre in csvs_run1:
            assert (run1_tab / nombre).read_bytes() == (run2_tab / nombre).read_bytes()

        # 3. Verificación de figuras PNG reales (firma mágica PNG y tamaño > 10 KB)
        pngs = sorted(run1_fig.glob("*.png"))
        assert len(pngs) == 6
        for png in pngs:
            cabecera = png.read_bytes()[:8]
            assert cabecera == b"\x89PNG\r\n\x1a\n"
            assert png.stat().st_size > 10_000

        # 4. Reporte Markdown generado y con verificación explícita de 38,565
        assert run1_rep.exists()
        texto_rep = run1_rep.read_text(encoding="utf-8")
        assert "38,565" in texto_rep
        assert "2010–2017" in texto_rep or "2010-2017" in texto_rep
        assert res2.metadatos_validacion["resumen_validacion"]["total_homicidios_verificado"] == 38_565
