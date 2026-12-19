"""
Suite de pruebas unitarias e integracion E2E para `src/eda_espaciotemporal/ejecutar_fase6a.py`.

Todas las escrituras se redirigen a `tmp_path`, sin modificar
`data/processed/fase6a/` ni `reports/eda/`.
"""

from __future__ import annotations

from pathlib import Path
import shutil

import geopandas as gpd
import pandas as pd
import pytest

from src.eda_espaciotemporal import auditar_exogenas as ae
from src.eda_espaciotemporal import ejecutar_fase6a as ef
from src.eda_espaciotemporal import series_exogenas as se
from src.eda_espaciotemporal import unidades_espaciales as ue
from tests.test_series_exogenas import (
    crear_excel_bce_sintetico,
    crear_excel_reess_sintetico,
)


def _crear_insumos_dummy(tmp_path: Path) -> dict[str, Path]:
    """Crea archivos vacios con los nombres esperados para pruebas unitarias de orquestacion."""
    raw_dir = tmp_path / "raw_exogenas"
    raw_dir.mkdir(parents=True, exist_ok=True)
    pob_xl = raw_dir / ue.DEFAULT_EXCEL_PATH.name
    ipc_xl = raw_dir / se.NOMBRE_EXCEL_IPC
    reess_xl = raw_dir / se.NOMBRE_EXCEL_REESS
    homi_pq = tmp_path / "homi_final.parquet"
    shp_f = tmp_path / "nxcantones.shp"

    for p in (pob_xl, ipc_xl, reess_xl, homi_pq, shp_f):
        p.write_bytes(b"dummy")

    return {
        "raw_dir": raw_dir,
        "pob_xl": pob_xl,
        "ipc_xl": ipc_xl,
        "reess_xl": reess_xl,
        "homi": homi_pq,
        "shp": shp_f,
        "out_dir": tmp_path / "out",
        "rep_dir": tmp_path / "reports",
    }


def _hacer_file_audit(ruta_rel: str, estado: str, nota: str = "OK") -> ae.FileAudit:
    return ae.FileAudit(
        file_id="F01",
        nombre=Path(ruta_rel).name,
        ruta_relativa_posix=ruta_rel,
        extension=".xlsx",
        tamano_mb=0.1,
        tamano_xml_mb=0.1,
        tamano_shared_strings_mb=0.0,
        estado=estado,  # type: ignore[arg-type]
        banderas=[],
        nota_diagnostica=nota,
        tiempo_seg=0.01,
        hojas=[],
    )


def _hacer_audit_report(archivos: list[ae.FileAudit], input_dir: Path, out_md: Path) -> ae.AuditReport:
    return ae.AuditReport(
        fecha_utc="2026-12-18T00:00:00Z",
        python_version="3.13",
        openpyxl_version="3.1",
        input_dir_posix=input_dir.as_posix(),
        output_md_posix=out_md.as_posix(),
        catalogo_disponible=True,
        catalogo_nota="OK",
        total_descubiertos=len(archivos),
        temporales_office=[],
        otros_no_excel=[],
        archivos=archivos,
    )


def _hacer_catalogo(disponible: bool = True, nota: str = "OK") -> ae.CatalogoTerritorialINEC:
    return ae.CatalogoTerritorialINEC(
        disponible=disponible,
        nota=nota,
        provincias=frozenset(),
        provincias_continentales=frozenset(),
        cantones_nombres_unicos=frozenset(),
        cantones_galapagos=frozenset(),
        ex_znd=frozenset(),
        dpa_provincias=frozenset(),
        dpa_cantones=frozenset(),
        homonimos_prov_canton=frozenset(),
        cantones_multiprovincia=frozenset(),
    )


# ---------------------------------------------------------------------------
# 11 escenarios unitarios con monkeypatch / runners inyectables
# ---------------------------------------------------------------------------


def test_01_flujo_por_defecto_2_etapas(tmp_path: Path) -> None:
    d = _crear_insumos_dummy(tmp_path)
    orden: list[str] = []

    def r_aud(rutas: ef.RutasResueltasFase6A) -> tuple[int, tuple[str, ...]]:
        orden.append("auditar_exogenas")
        return 0, ()

    def r_uni(argv: list[str]) -> int:
        orden.append("unidades_espaciales")
        return 0

    def r_ser(argv: list[str]) -> int:
        orden.append("series_exogenas")
        return 0

    res = ef.ejecutar_fase6a(
        incluir_auditoria=False,
        raw_exogenas_dir=d["raw_dir"],
        homi_path=d["homi"],
        shp_path=d["shp"],
        output_dir=d["out_dir"],
        reports_dir=d["rep_dir"],
        runner_auditoria=r_aud,
        runner_unidades=r_uni,
        runner_series=r_ser,
    )

    assert res.exit_code == 0
    assert orden == ["unidades_espaciales", "series_exogenas"]
    assert [e.nombre for e in res.etapas] == ["unidades_espaciales", "series_exogenas"]


def test_02_flujo_con_auditoria_propaga_shp_y_raw_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    d = _crear_insumos_dummy(tmp_path)
    llamadas: list[str] = []
    shp_recibido: list[Path] = []
    dir_recibido: list[Path] = []

    def fake_catalogo(*, ruta_shp: Path) -> ae.CatalogoTerritorialINEC:
        llamadas.append("catalogo")
        shp_recibido.append(ruta_shp)
        return _hacer_catalogo(disponible=True)

    def fake_auditoria(
        *, input_dir: Path, output_md: Path, catalogo: ae.CatalogoTerritorialINEC
    ) -> ae.AuditReport:
        llamadas.append("auditoria")
        dir_recibido.append(input_dir)
        archivos = [
            _hacer_file_audit(ef._clave_relativa_auditoria(p, input_dir), "OK")
            for p in (d["pob_xl"], d["ipc_xl"], d["reess_xl"])
        ]
        return _hacer_audit_report(archivos, input_dir, output_md)

    def fake_escribir(reporte: ae.AuditReport, ruta_salida: Path) -> Path:
        llamadas.append("escribir_md")
        ruta_salida.parent.mkdir(parents=True, exist_ok=True)
        ruta_salida.write_text("# ok\n", encoding="utf-8")
        return ruta_salida

    monkeypatch.setattr(ef, "cargar_catalogo_territorial_inec", fake_catalogo)
    monkeypatch.setattr(ef, "ejecutar_auditoria", fake_auditoria)
    monkeypatch.setattr(ef, "escribir_reporte_markdown", fake_escribir)
    monkeypatch.setattr(ef, "renderizar_resumen_consola", lambda r: "RESUMEN OK")

    def r_uni(argv: list[str]) -> int:
        llamadas.append("unidades_espaciales")
        return 0

    def r_ser(argv: list[str]) -> int:
        llamadas.append("series_exogenas")
        return 0

    res = ef.ejecutar_fase6a(
        incluir_auditoria=True,
        raw_exogenas_dir=d["raw_dir"],
        homi_path=d["homi"],
        shp_path=d["shp"],
        output_dir=d["out_dir"],
        reports_dir=d["rep_dir"],
        runner_unidades=r_uni,
        runner_series=r_ser,
    )

    assert res.exit_code == 0
    assert llamadas == [
        "catalogo",
        "auditoria",
        "escribir_md",
        "unidades_espaciales",
        "series_exogenas",
    ]
    assert shp_recibido == [d["shp"]]
    assert dir_recibido == [d["raw_dir"]]
    assert (d["rep_dir"] / ae.DEFAULT_OUTPUT_MD.name).is_file()


def test_03_resolucion_en_cascada_desde_raw_dir(tmp_path: Path) -> None:
    d = _crear_insumos_dummy(tmp_path)
    argv_uni: list[str] = []
    argv_ser: list[str] = []

    res = ef.ejecutar_fase6a(
        raw_exogenas_dir=d["raw_dir"],
        homi_path=d["homi"],
        shp_path=d["shp"],
        output_dir=d["out_dir"],
        reports_dir=d["rep_dir"],
        runner_unidades=lambda a: (argv_uni.extend(a) or 0),
        runner_series=lambda a: (argv_ser.extend(a) or 0),
    )

    assert res.exit_code == 0
    assert res.rutas.excel_poblacion_path == d["pob_xl"]
    assert res.rutas.excel_ipc_path == d["ipc_xl"]
    assert res.rutas.excel_reess_path == d["reess_xl"]
    assert str(d["pob_xl"]) in argv_uni
    assert str(d["ipc_xl"]) in argv_ser
    assert str(d["reess_xl"]) in argv_ser


def test_04_override_explicito_excel_ipc(tmp_path: Path) -> None:
    d = _crear_insumos_dummy(tmp_path)
    otro_ipc = tmp_path / "custom_ipc.xlsx"
    otro_ipc.write_bytes(b"custom")
    argv_ser: list[str] = []

    res = ef.ejecutar_fase6a(
        incluir_auditoria=False,
        raw_exogenas_dir=d["raw_dir"],
        excel_ipc_path=otro_ipc,
        homi_path=d["homi"],
        shp_path=d["shp"],
        output_dir=d["out_dir"],
        reports_dir=d["rep_dir"],
        runner_unidades=lambda a: 0,
        runner_series=lambda a: (argv_ser.extend(a) or 0),
    )

    assert res.exit_code == 0
    assert res.rutas.excel_ipc_path == otro_ipc
    assert res.rutas.excel_poblacion_path == d["pob_xl"]
    assert res.rutas.excel_reess_path == d["reess_xl"]
    assert str(otro_ipc) in argv_ser


def test_05_preflight_insumo_faltante(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    d = _crear_insumos_dummy(tmp_path)
    d["reess_xl"].unlink()
    ejecutadas: list[str] = []

    res = ef.ejecutar_fase6a(
        raw_exogenas_dir=d["raw_dir"],
        homi_path=d["homi"],
        shp_path=d["shp"],
        output_dir=d["out_dir"],
        reports_dir=d["rep_dir"],
        runner_unidades=lambda a: (ejecutadas.append("uni") or 0),
        runner_series=lambda a: (ejecutadas.append("ser") or 0),
    )

    assert res.exit_code == 1
    assert ejecutadas == []
    assert res.etapas == ()
    err = capsys.readouterr().err
    assert "[ERROR] Pre-flight Fase 6A:" in err
    err.encode("ascii")


def test_06_preflight_auditoria_override_fuera_de_raw_dir(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    d = _crear_insumos_dummy(tmp_path)
    fuera = tmp_path / "externo_ipc.xlsx"
    fuera.write_bytes(b"x")
    ejecutadas: list[str] = []

    res = ef.ejecutar_fase6a(
        incluir_auditoria=True,
        raw_exogenas_dir=d["raw_dir"],
        excel_ipc_path=fuera,
        homi_path=d["homi"],
        shp_path=d["shp"],
        output_dir=d["out_dir"],
        reports_dir=d["rep_dir"],
        runner_auditoria=lambda r: (ejecutadas.append("aud") or (0, ())),
        runner_unidades=lambda a: (ejecutadas.append("uni") or 0),
        runner_series=lambda a: (ejecutadas.append("ser") or 0),
    )

    assert res.exit_code == 1
    assert ejecutadas == []
    err = capsys.readouterr().err
    assert "debe residir dentro de --raw-exogenas-dir" in err


@pytest.mark.parametrize("modo_fallo", ["catalogo_invalido", "read_error", "ausente"])
def test_07_fail_fast_selectivo_etapa1_sin_tocar_disco(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    modo_fallo: str,
) -> None:
    d = _crear_insumos_dummy(tmp_path)
    ejecutadas: list[str] = []

    monkeypatch.setattr(
        ef,
        "cargar_catalogo_territorial_inec",
        lambda *, ruta_shp: _hacer_catalogo(
            disponible=(modo_fallo != "catalogo_invalido"),
            nota="shp corrupto",
        ),
    )

    def fake_auditoria(
        *, input_dir: Path, output_md: Path, catalogo: ae.CatalogoTerritorialINEC
    ) -> ae.AuditReport:
        ejecutadas.append("ejecutar_auditoria")
        archivos = [
            _hacer_file_audit(ef._clave_relativa_auditoria(d["pob_xl"], input_dir), "OK"),
            _hacer_file_audit(
                ef._clave_relativa_auditoria(d["ipc_xl"], input_dir),
                "READ_ERROR" if modo_fallo == "read_error" else "OK",
                "corrupto",
            ),
        ]
        if modo_fallo != "ausente":
            archivos.append(
                _hacer_file_audit(ef._clave_relativa_auditoria(d["reess_xl"], input_dir), "OK")
            )
        return _hacer_audit_report(archivos, input_dir, output_md)

    escribio_md = []
    monkeypatch.setattr(ef, "ejecutar_auditoria", fake_auditoria)
    monkeypatch.setattr(
        ef,
        "escribir_reporte_markdown",
        lambda rep, ruta: (escribio_md.append(ruta) or ruta),
    )

    res = ef.ejecutar_fase6a(
        incluir_auditoria=True,
        raw_exogenas_dir=d["raw_dir"],
        homi_path=d["homi"],
        shp_path=d["shp"],
        output_dir=d["out_dir"],
        reports_dir=d["rep_dir"],
        runner_unidades=lambda a: (ejecutadas.append("uni") or 0),
        runner_series=lambda a: (ejecutadas.append("ser") or 0),
    )

    assert res.exit_code == 1
    assert escribio_md == []
    assert not (d["rep_dir"] / ae.DEFAULT_OUTPUT_MD.name).exists()
    assert "uni" not in ejecutadas
    assert "ser" not in ejecutadas
    if modo_fallo == "catalogo_invalido":
        assert "ejecutar_auditoria" not in ejecutadas
    err = capsys.readouterr().err
    assert "[ERROR] Etapa auditar_exogenas" in err
    err.encode("ascii")


def test_08_archivo_ajeno_degradado_emite_warn_y_continua(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    d = _crear_insumos_dummy(tmp_path)
    ejecutadas: list[str] = []

    monkeypatch.setattr(
        ef, "cargar_catalogo_territorial_inec", lambda *, ruta_shp: _hacer_catalogo(True)
    )

    def fake_auditoria(
        *, input_dir: Path, output_md: Path, catalogo: ae.CatalogoTerritorialINEC
    ) -> ae.AuditReport:
        archivos = [
            _hacer_file_audit(ef._clave_relativa_auditoria(p, input_dir), "OK")
            for p in (d["pob_xl"], d["ipc_xl"], d["reess_xl"])
        ]
        archivos.append(_hacer_file_audit("otro.xlsx", "READ_ERROR", "danado"))
        return _hacer_audit_report(archivos, input_dir, output_md)

    monkeypatch.setattr(ef, "ejecutar_auditoria", fake_auditoria)
    monkeypatch.setattr(
        ef,
        "escribir_reporte_markdown",
        lambda rep, ruta: (ruta.parent.mkdir(parents=True, exist_ok=True) or ruta.write_text("# ok\n", encoding="utf-8") or ruta),
    )
    monkeypatch.setattr(ef, "renderizar_resumen_consola", lambda r: "RESUMEN")

    res = ef.ejecutar_fase6a(
        incluir_auditoria=True,
        raw_exogenas_dir=d["raw_dir"],
        homi_path=d["homi"],
        shp_path=d["shp"],
        output_dir=d["out_dir"],
        reports_dir=d["rep_dir"],
        runner_unidades=lambda a: (ejecutadas.append("uni") or 0),
        runner_series=lambda a: (ejecutadas.append("ser") or 0),
    )

    assert res.exit_code == 0
    assert ejecutadas == ["uni", "ser"]
    assert res.etapas[0].advertencias == ("otro.xlsx (READ_ERROR)",)
    err = capsys.readouterr().err
    assert "[WARN] Archivos ajenos a Fase 6A degradados" in err
    assert "otro.xlsx" in err
    err.encode("ascii")


@pytest.mark.parametrize("modo", ["return_1", "system_exit_2"])
def test_09_fail_fast_etapa2_incluye_system_exit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], modo: str
) -> None:
    d = _crear_insumos_dummy(tmp_path)
    ejecutadas: list[str] = []

    def r_uni(argv: list[str]) -> int:
        ejecutadas.append("uni")
        if modo == "system_exit_2":
            raise SystemExit(2)
        return 1

    res = ef.ejecutar_fase6a(
        raw_exogenas_dir=d["raw_dir"],
        homi_path=d["homi"],
        shp_path=d["shp"],
        output_dir=d["out_dir"],
        reports_dir=d["rep_dir"],
        runner_unidades=r_uni,
        runner_series=lambda a: (ejecutadas.append("ser") or 0),
    )

    assert res.exit_code == 1
    assert ejecutadas == ["uni"]
    err = capsys.readouterr().err
    assert "[ERROR] Etapa unidades_espaciales" in err
    err.encode("ascii")


def test_10_fail_fast_etapa3_reporta_etapa_en_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    d = _crear_insumos_dummy(tmp_path)

    res = ef.ejecutar_fase6a(
        raw_exogenas_dir=d["raw_dir"],
        homi_path=d["homi"],
        shp_path=d["shp"],
        output_dir=d["out_dir"],
        reports_dir=d["rep_dir"],
        runner_unidades=lambda a: 0,
        runner_series=lambda a: 1,
    )

    assert res.exit_code == 1
    assert [e.nombre for e in res.etapas] == ["unidades_espaciales", "series_exogenas"]
    err = capsys.readouterr().err
    assert "[ERROR] Etapa series_exogenas" in err
    err.encode("ascii")


def test_11_aislamiento_output_dir_y_reports_dir(tmp_path: Path) -> None:
    d = _crear_insumos_dummy(tmp_path)
    argv_uni: list[str] = []
    argv_ser: list[str] = []
    rutas_aud: list[ef.RutasResueltasFase6A] = []

    res = ef.ejecutar_fase6a(
        incluir_auditoria=True,
        raw_exogenas_dir=d["raw_dir"],
        homi_path=d["homi"],
        shp_path=d["shp"],
        output_dir=d["out_dir"],
        reports_dir=d["rep_dir"],
        runner_auditoria=lambda r: (rutas_aud.append(r) or (0, ())),
        runner_unidades=lambda a: (argv_uni.extend(a) or 0),
        runner_series=lambda a: (argv_ser.extend(a) or 0),
    )

    assert res.exit_code == 0
    assert rutas_aud[0].report_auditoria_path == d["rep_dir"] / ae.DEFAULT_OUTPUT_MD.name

    idx_rep_u = argv_uni.index("--report-path") + 1
    assert Path(argv_uni[idx_rep_u]) == d["rep_dir"] / ue.DEFAULT_REPORT_PATH.name

    idx_pob_s = argv_ser.index("--poblacion-path") + 1
    idx_tas_s = argv_ser.index("--tasas-mensual-path") + 1
    idx_out_s = argv_ser.index("--output-dir") + 1
    idx_rep_s = argv_ser.index("--report-path") + 1

    assert Path(argv_ser[idx_pob_s]) == d["out_dir"] / ue.ARCHIVO_POBLACION
    assert Path(argv_ser[idx_tas_s]) == d["out_dir"] / ue.ARCHIVO_TASAS_MENSUAL
    assert Path(argv_ser[idx_out_s]) == d["out_dir"]
    assert Path(argv_ser[idx_rep_s]) == d["rep_dir"] / se.DEFAULT_REPORT_PATH.name


# ---------------------------------------------------------------------------
# 2 escenarios de integracion E2E en tmp_path
# ---------------------------------------------------------------------------


def test_e2e_01_flujo_real_por_defecto_2_etapas(tmp_path: Path) -> None:
    for ruta in (
        ue.DEFAULT_EXCEL_PATH,
        se.DEFAULT_EXCEL_IPC_PATH,
        se.DEFAULT_EXCEL_REESS_PATH,
        ue.DEFAULT_HOMI_PATH,
        ue.DEFAULT_SHP_PATH,
    ):
        if not ruta.is_file():
            pytest.skip(f"Insumo real no disponible: {ruta}")

    tmp_out = tmp_path / "out_real"
    tmp_rep = tmp_path / "rep_real"

    rc = ef.main(["--output-dir", str(tmp_out), "--reports-dir", str(tmp_rep)])
    assert rc == 0

    esperados = (
        ue.ARCHIVO_POBLACION,
        ue.ARCHIVO_TASAS_ANUAL,
        ue.ARCHIVO_TASAS_MENSUAL,
        ue.ARCHIVO_GPKG_CONTINENTAL,
        se.ARCHIVO_PANEL_NACIONAL,
        se.ARCHIVO_PANEL_PROVINCIAL,
    )
    for nombre in esperados:
        assert (tmp_out / nombre).is_file(), f"Falta artefacto {nombre}"

    assert len(pd.read_parquet(tmp_out / ue.ARCHIVO_POBLACION)) == 5_746
    assert len(pd.read_parquet(tmp_out / ue.ARCHIVO_TASAS_ANUAL)) == 3_270
    assert len(pd.read_parquet(tmp_out / ue.ARCHIVO_TASAS_MENSUAL)) == 39_240
    assert len(gpd.read_file(tmp_out / ue.ARCHIVO_GPKG_CONTINENTAL)) == 218
    assert pd.read_parquet(tmp_out / se.ARCHIVO_PANEL_NACIONAL).shape == (180, 30)
    assert pd.read_parquet(tmp_out / se.ARCHIVO_PANEL_PROVINCIAL).shape == (4_140, 16)

    assert (tmp_rep / ue.DEFAULT_REPORT_PATH.name).is_file()
    assert (tmp_rep / se.DEFAULT_REPORT_PATH.name).is_file()
    assert not (tmp_rep / ae.DEFAULT_OUTPUT_MD.name).exists()


def test_e2e_02_hibrido_3_etapas_con_archivo_ajeno_corrupto(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for ruta in (ue.DEFAULT_EXCEL_PATH, ue.DEFAULT_HOMI_PATH, ue.DEFAULT_SHP_PATH):
        if not ruta.is_file():
            pytest.skip(f"Insumo real no disponible: {ruta}")

    tmp_raw = tmp_path / "raw_hibrido"
    tmp_out = tmp_path / "out_hibrido"
    tmp_rep = tmp_path / "rep_hibrido"
    tmp_raw.mkdir(parents=True, exist_ok=True)

    # Copia liviana de Tabulado_cantonal real (0.43 MB) + BCE/REESS sinteticos + 4to archivo danado
    shutil.copy2(ue.DEFAULT_EXCEL_PATH, tmp_raw / ue.DEFAULT_EXCEL_PATH.name)
    crear_excel_bce_sintetico(tmp_raw / se.NOMBRE_EXCEL_IPC)
    crear_excel_reess_sintetico(tmp_raw / se.NOMBRE_EXCEL_REESS, escala=1.0)
    (tmp_raw / "corrupto_ajeno.xlsx").write_bytes(b"archivo corrupto ajeno a fase 6a")

    rc = ef.main(
        [
            "--incluir-auditoria",
            "--raw-exogenas-dir",
            str(tmp_raw),
            "--shp-path",
            str(ue.DEFAULT_SHP_PATH),
            "--homi-path",
            str(ue.DEFAULT_HOMI_PATH),
            "--output-dir",
            str(tmp_out),
            "--reports-dir",
            str(tmp_rep),
        ]
    )

    assert rc == 0
    err = capsys.readouterr().err
    assert "[WARN] Archivos ajenos a Fase 6A degradados" in err
    assert "corrupto_ajeno.xlsx" in err

    assert (tmp_rep / ae.DEFAULT_OUTPUT_MD.name).is_file()
    assert (tmp_rep / ue.DEFAULT_REPORT_PATH.name).is_file()
    assert (tmp_rep / se.DEFAULT_REPORT_PATH.name).is_file()

    for nombre in (
        ue.ARCHIVO_POBLACION,
        ue.ARCHIVO_TASAS_ANUAL,
        ue.ARCHIVO_TASAS_MENSUAL,
        ue.ARCHIVO_GPKG_CONTINENTAL,
        se.ARCHIVO_PANEL_NACIONAL,
        se.ARCHIVO_PANEL_PROVINCIAL,
    ):
        assert (tmp_out / nombre).is_file()
