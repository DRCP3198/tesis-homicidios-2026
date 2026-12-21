"""Pruebas de integración de extremo a extremo para el orquestador Fase 6B (Etapa 5).

Verifica:
1. Validación estricta del parser `--etapas` y manejo controlado de errores CLI.
2. Ejecución parcial (`--etapas 1,2`) con aislamiento completo de rutas de salida.
3. Ejecución completa de las 4 etapas vía el punto de entrada
   `src.eda_espaciotemporal.ejecutar_fase6b.main(...)`:
   - 38 tablas CSV + 5 manifiestos JSON + 5 reportes Markdown (incluyendo
     `resumen_eda_multivariable_fase6b.md`).
   - Conservación exacta de 38,565 homicidios.
   - Inmutabilidad criptográfica SHA-256 de los 7 insumos de Fase 6A/5.
   - Contrato formal `decisiones_fase7` coherente y no vacío.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.eda_espaciotemporal.eda_multivariable.contratos_eda import (
    TOTAL_HOMICIDIOS_ESPERADOS,
    calcular_sha256_archivo,
)
from src.eda_espaciotemporal.eda_multivariable.ejecutar_fase6b import (
    NOMBRE_MANIFIESTO_JSON,
    RUTAS_INMUTABLES_FASE6A,
)
from src.eda_espaciotemporal.ejecutar_fase6b import (
    DEFAULT_REPORTE_MAESTRO_PATH,
    main,
    parsear_etapas,
)


class TestParserEtapasFase6B:
    def test_parseo_valido_ordenado_y_sin_duplicados(self) -> None:
        assert parsear_etapas("4, 2, 1, 2") == (1, 2, 4)
        assert parsear_etapas("1,2,3,4") == (1, 2, 3, 4)

    @pytest.mark.parametrize("entrada", ["", "   ", "0", "5", "1,abc", "9"])
    def test_parseo_invalido_lanza_value_error(self, entrada: str) -> None:
        with pytest.raises(ValueError):
            parsear_etapas(entrada)

    def test_cli_etapa_invalida_retorna_codigo_1(self, tmp_path: Path) -> None:
        rc = main(
            [
                "--tablas-dir",
                str(tmp_path / "tablas"),
                "--figuras-dir",
                str(tmp_path / "figuras"),
                "--reports-dir",
                str(tmp_path / "reports"),
                "--etapas",
                "9",
            ]
        )
        assert rc == 1


class TestOrquestadorIntegracionFase6B:
    def test_ejecucion_parcial_etapas_1_y_2(self, tmp_path: Path) -> None:
        tab_dir = tmp_path / "tablas"
        fig_dir = tmp_path / "figuras"
        rep_dir = tmp_path / "reports"

        rc = main(
            [
                "--tablas-dir",
                str(tab_dir),
                "--figuras-dir",
                str(fig_dir),
                "--reports-dir",
                str(rep_dir),
                "--etapas",
                "1,2",
                "--sin-figuras",
            ]
        )
        assert rc == 0

        # 15 CSV (E1) + 7 CSV (E2) = 22 CSV
        assert len(list(tab_dir.glob("*.csv"))) == 22
        assert (rep_dir / "etapa1_descriptivo_univariable.md").is_file()
        assert (rep_dir / "etapa2_dinamica_temporal.md").is_file()
        # No debe emitir reporte maestro ni etapas no solicitadas
        assert not (rep_dir / DEFAULT_REPORTE_MAESTRO_PATH.name).exists()
        assert not (rep_dir / "etapa3_relaciones_multivariables.md").exists()

        manifiesto = json.loads((tab_dir / NOMBRE_MANIFIESTO_JSON).read_text(encoding="utf-8"))
        assert manifiesto["etapas_ejecutadas"] == [1, 2]
        assert manifiesto["reporte_maestro"] is None
        assert manifiesto["inmutabilidad_sha256_verificada"] is True
        assert manifiesto["total_tablas_csv"] == 22

    def test_ejecucion_completa_cuatro_etapas_y_maestro(self, tmp_path: Path) -> None:
        hashes_antes = {r.name: calcular_sha256_archivo(r) for r in RUTAS_INMUTABLES_FASE6A}

        tab_dir = tmp_path / "tablas"
        fig_dir = tmp_path / "figuras"
        rep_dir = tmp_path / "reports"

        rc = main(
            [
                "--tablas-dir",
                str(tab_dir),
                "--figuras-dir",
                str(fig_dir),
                "--reports-dir",
                str(rep_dir),
                "--etapas",
                "1,2,3,4",
                "--permutaciones",
                "99",
                "--semilla",
                "42",
                "--sin-figuras",
            ]
        )
        assert rc == 0

        # 1. Inmutabilidad absoluta de los 7 insumos de Fase 6A/5
        hashes_despues = {r.name: calcular_sha256_archivo(r) for r in RUTAS_INMUTABLES_FASE6A}
        assert hashes_antes == hashes_despues

        # 2. Conteo exacto de artefactos: 40 CSV + 5 JSON + 5 reportes Markdown
        csvs = sorted(p.name for p in tab_dir.glob("*.csv"))
        jsons = sorted(p.name for p in tab_dir.glob("*.json"))
        mds = sorted(p.name for p in rep_dir.glob("*.md"))
        assert len(csvs) == 40
        assert len(jsons) == 5
        assert len(mds) == 5
        assert DEFAULT_REPORTE_MAESTRO_PATH.name in mds

        # 3. Verificación del manifiesto consolidado y decisiones hacia Fase 7
        manifiesto = json.loads((tab_dir / NOMBRE_MANIFIESTO_JSON).read_text(encoding="utf-8"))
        assert manifiesto["etapas_ejecutadas"] == [1, 2, 3, 4]
        assert manifiesto["inmutabilidad_sha256_verificada"] is True
        assert manifiesto["total_tablas_csv"] == 40
        assert manifiesto["total_figuras_png"] == 0
        assert (
            manifiesto["resumen_validacion"]["total_homicidios_verificado"]
            == TOTAL_HOMICIDIOS_ESPERADOS
        )

        f7 = manifiesto["decisiones_fase7"]
        assert f7["invariantes_datos"]["total_homicidios_2010_2024"] == TOTAL_HOMICIDIOS_ESPERADOS
        assert f7["dinamica_temporal"]["orden_diferenciacion_sugerido"]["d"] == 1
        assert f7["dependencia_espacial"]["islas_topologicas_queen_cantonal"] == 0
        assert f7["dependencia_espacial"]["moran_rate_I_cantonal_2021_2024"] > 0.4
        assert f7["dependencia_espacial"]["lisa_n_cantones_sig_fdr_2021_2024"] == 0
        assert f7["dependencia_espacial"]["gi_star_n_sig_fdr_2021_2024"] == 0
        assert f7["dependencia_espacial"]["tamano_familia_cantonal_m"] == 218
        aud_glob = f7["dependencia_espacial"]["auditoria_global_moran_fdr"]
        assert aud_glob["total_pruebas_globales_ejecutadas"] == 90
        assert aud_glob["familias_principales"]["F1_cantonal_anual_queen_m15"]["n_sig_fdr_5pct"] == 15
        assert aud_glob["familias_principales"]["F2_cantonal_regimenes_disjuntos_queen_m3"]["n_sig_fdr_5pct"] == 3
        assert aud_glob["familias_principales"]["F3_provincial_regimenes_disjuntos_queen_m3"]["n_sig_fdr_5pct"] == 0
        assert f7["seleccion_multivariable"]["covariables_cantonal_exogenas_disponibles"] == []

        # 4. Contenido verificado del reporte maestro (incluyendo separación nominal vs. FDR-BH)
        texto_maestro = (rep_dir / DEFAULT_REPORTE_MAESTRO_PATH.name).read_text(encoding="utf-8")
        for marcador in (
            "38,565",
            "Fase 7",
            "Moran_Rate",
            "VIF < 5",
            "RobustScaler",
            "MAUP",
            "FDR-BH",
            "15/15` años",
            "3/3` regímenes disjuntos",
            "0` cantones superan FDR-BH en LISA",
            "0` cantones superan FDR-BH en Getis-Ord `Gi*`",
            "exploratorio nominal",
        ):
            assert marcador in texto_maestro

