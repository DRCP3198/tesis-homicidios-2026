"""Suite de pruebas unitarias e integracion E2E para `src/eda_espaciotemporal/ejecutar_fase6a.py`.

¿Qué es este archivo explicado para quien nunca ha usado pruebas (`pytest`)?
---------------------------------------------------------------------------
Imagina un "laboratorio de simulacros de vuelo" para nuestro director de orquesta
(`ejecutar_fase6a.py`). Cada función cuyo nombre empieza por `test_` es un simulacro
automático que verifica una promesa concreta del programa usando `assert` ("exijo que
esto se cumpla; si no, avísame en rojo"):
  - **Pruebas unitarias (`test_01` a `test_11`)**: son ultra rápidas (milisegundos) porque
    crean archivos de mentira (`dummy`, de 5 bytes) y reemplazan las etapas pesadas por
    pequeñas funciones simuladas ("dobles de prueba") para probar el orden, la propagación
    de rutas, el pre-flight y el fail-fast sin leer Excel gigantes.
  - **Pruebas E2E (`test_e2e_01` y `test_e2e_02`)**: `E2E` significa *End-to-End* ("de
    principio a fin"). Aquí SÍ se ejecuta el comando real completo y se comprueba que
    se generen todos los Parquets, el GeoPackage y los reportes Markdown con sus filas exactas.

Seguridad garantizada:
TODAS las escrituras ocurren dentro de `tmp_path` (una carpeta temporal desechable que
`pytest` crea solo para el test), así que correr `pytest` NUNCA toca ni altera tus datos
reales en `data/processed/fase6a/` ni `reports/eda/`.

Glosario rápido de herramientas mágicas de `pytest` que verás aquí:
  - `tmp_path`: carpeta vacía temporal que `pytest` inyecta automáticamente a cada test.
  - `monkeypatch` ("parche temporal"): cambia una función real por una simulada SOLO
    mientras corre ese test y la restaura automáticamente al terminar.
  - `capsys` ("capture sys"): grabadora que captura todo lo que el código imprimió en
    `stdout` (`.out`) y `stderr` (`.err`) para poder revisarlo con `assert`.
  - `@pytest.mark.parametrize`: corre el mismo test varias veces variando un parámetro.
"""

# -------------------------------------------------------------------------
# IMPORTACIONES
# -------------------------------------------------------------------------
from __future__ import annotations  # Permite anotaciones de tipos modernas (`list[str]`, `Path | None`).

from pathlib import Path  # Manejo multiplataforma de rutas de archivos/carpetas.
import shutil  # `shutil` ("shell utilities"): utilidades de archivos; usamos `copy2` para copiar un Excel real a la carpeta temporal.

import geopandas as gpd  # Para abrir y contar polígonos del GeoPackage generado en la prueba E2E.
import pandas as pd  # Para abrir y verificar filas/columnas de los Parquets generados en la prueba E2E.
import pytest  # Marco de pruebas automáticas (`MonkeyPatch`, `CaptureFixture`, `mark.parametrize`, `skip`).

# Importamos los 4 módulos de Fase 6A con alias cortos de 2 letras (`ae`, `ef`, `se`, `ue`)
# para escribir menos y leer con claridad a qué módulo pertenece cada cosa.
from src.eda_espaciotemporal import auditar_exogenas as ae
from src.eda_espaciotemporal import ejecutar_fase6a as ef
from src.eda_espaciotemporal import series_exogenas as se
from src.eda_espaciotemporal import unidades_espaciales as ue
# Reutilizamos las fábricas de Excels sintéticos (pequeños y válidos) definidas en `test_series_exogenas.py`.
from tests.test_series_exogenas import (
    crear_excel_bce_sintetico,
    crear_excel_reess_sintetico,
)


# ---------------------------------------------------------------------------
# Helpers de pruebas ("fábricas" de archivos ficticios y objetos de auditoría)
# ---------------------------------------------------------------------------


def _crear_insumos_dummy(tmp_path: Path) -> dict[str, Path]:
    """Crea archivos vacios con los nombres esperados para pruebas unitarias de orquestacion.

    ¿Qué es "dummy" ("maniquí" / "de relleno")?
    Como en las pruebas unitarias vamos a inyectar etapas simuladas que NO leen el contenido
    de los Excel ni del shapefile, solo necesitamos que los 5 archivos EXISTAN físicamente en
    el disco para pasar el chequeo `pre-flight`. Escribir `b"dummy"` (5 bytes) crea cada
    archivo al instante.
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_crear_insumos_dummy(tmp_path)`
    # ==============================================================================
    # A. GLOSARIO COMPACTO:
    # - `b"dummy"`: el prefijo `b` indica `bytes` crudos (los 5 bytes de las letras d-u-m-m-y).
    # - `.write_bytes(...)`: crea el archivo en `tmp_path` con esos bytes.
    #
    # B. EJEMPLO MAESTRO (escribe 5 mini-archivos en `tmp_path` y devuelve un diccionario
    #    con las 8 rutas listas para pasarlas a `ef.ejecutar_fase6a(...)`):
    #    `{"raw_dir": ..., "pob_xl": ..., "ipc_xl": ..., "reess_xl": ..., "homi": ...,
    #      "shp": ..., "out_dir": ..., "rep_dir": ...}`
    # ==============================================================================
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
    """Fabrica un objeto `FileAudit` simulado (ficha de un archivo auditado) para tests de Etapa 1.

    Sirve para simular en memoria que un Excel salió `"OK"` o `"READ_ERROR"` sin tener que
    abrir ni leer un Excel real. (`# type: ignore[arg-type]` solo silencia al verificador
    estático de tipos porque `estado` aquí se declara como `str` genérico).
    """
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
    """Fabrica un `AuditReport` completo simulado que envuelve la lista de `FileAudit`."""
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
    """Fabrica un `CatalogoTerritorialINEC` simulado (`disponible=True` o `False` para probar fallos)."""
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
# Nota sobre el truco `lambda a: (lista.extend(a) or 0)` que verás abajo:
# `lambda` crea una mini-función anónima en una sola línea. En Python, `lista.extend(a)`
# y `lista.append(x)` devuelven `None` (que se comporta como Falso en un `or`), por lo que
# `(lista.append("x") or 0)` primero agrega `"x"` a la lista (para espiar qué pasó) y luego
# devuelve `0` (código de éxito).


def test_01_flujo_por_defecto_2_etapas(tmp_path: Path) -> None:
    """Verifica que por defecto (`incluir_auditoria=False`) solo corran Etapas 2 y 3 en orden.

    Aunque inyectamos un simulador `r_aud`, como `incluir_auditoria=False`, comprobamos que
    `auditar_exogenas` NO se ejecuta y que `orden` sea exactamente `["unidades_espaciales", "series_exogenas"]`.
    """
    d = _crear_insumos_dummy(tmp_path)
    orden: list[str] = []  # "Libreta espía" donde cada simulador anota su nombre al ejecutarse.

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
    """Verifica el flujo completo de 3 etapas (`incluir_auditoria=True`) y sus rutas propagadas.

    Usa `monkeypatch.setattr(ef, "funcion", fake)` para interceptar las 4 funciones de
    `auditar_exogenas` dentro de `ejecutar_fase6a.py` y comprobar el orden estricto:
    `catalogo -> auditoria -> escribir_md -> unidades_espaciales -> series_exogenas`,
    además de verificar que el shapefile (`shp`) y `raw_dir` se pasaron correctamente.
    """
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

    # `monkeypatch.setattr` sustituye estas funciones dentro del módulo `ef` SOLO durante este test.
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
    """Verifica que al dar solo `raw_exogenas_dir`, los 3 Excel se deducen y propagan en cascada."""
    d = _crear_insumos_dummy(tmp_path)
    argv_uni: list[str] = []  # Aquí capturaremos los argumentos CLI recibidos por Etapa 2.
    argv_ser: list[str] = []  # Aquí capturaremos los argumentos CLI recibidos por Etapa 3.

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
    """Verifica que sobrescribir (`override`) solo `--excel-ipc-path` respeta esa ruta y mantiene las otras 2 en cascada."""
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
    """Verifica que si falta un archivo obligatorio (aquí borramos REESS con `.unlink()`), el pre-flight aborte con `1` sin correr ninguna etapa."""
    d = _crear_insumos_dummy(tmp_path)
    d["reess_xl"].unlink()  # Borramos el Excel REESS para provocar el fallo en pre-flight.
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
    err = capsys.readouterr().err  # Lee lo que se imprimió en el canal de errores `sys.stderr`.
    assert "[ERROR] Pre-flight Fase 6A:" in err
    err.encode("ascii")  # Comprueba que el error sea 100% ASCII puro (nunca falla en consolas Windows).


def test_06_preflight_auditoria_override_fuera_de_raw_dir(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Verifica que con `--incluir-auditoria` se rechace un Excel que viva FUERA de `--raw-exogenas-dir`."""
    d = _crear_insumos_dummy(tmp_path)
    fuera = tmp_path / "externo_ipc.xlsx"  # Vive en `tmp_path`, NO dentro de `tmp_path/raw_exogenas`.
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


# `@pytest.mark.parametrize` ejecuta este mismo test 3 veces seguidas:
#   1) `modo_fallo="catalogo_invalido"` (shapefile roto -> falla en Paso 1 sin siquiera auditar Excel)
#   2) `modo_fallo="read_error"`        (Excel IPC corrupto -> falla en Paso 3)
#   3) `modo_fallo="ausente"`           (Excel REESS ausente en reporte -> falla en Paso 3)
@pytest.mark.parametrize("modo_fallo", ["catalogo_invalido", "read_error", "ausente"])
def test_07_fail_fast_selectivo_etapa1_sin_tocar_disco(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    modo_fallo: str,
) -> None:
    """Verifica que cualquier fallo en Etapa 1 sobre insumos de Fase 6A aborte SIN escribir el `.md` ni correr Etapas 2 y 3."""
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
    assert escribio_md == []  # Promesa crítica: NO se escribió reporte de auditoría en disco.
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
    """Verifica el otro lado del fail-fast selectivo: si un archivo AJENO (`otro.xlsx`) falla, emite `[WARN]` pero continúa hasta terminar con éxito (`0`)."""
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
        # Agregamos un 4to archivo que NO es de Fase 6A en estado `READ_ERROR`.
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


# Prueba ambos modos de fallo de Etapa 2: devolver `1` normal o disparar `SystemExit(2)` (ej. error de argparse).
@pytest.mark.parametrize("modo", ["return_1", "system_exit_2"])
def test_09_fail_fast_etapa2_incluye_system_exit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], modo: str
) -> None:
    """Verifica que si Etapa 2 falla (incluso con `SystemExit(2)`), el orquestador lo atrapa, devuelve `1` y NO ejecuta Etapa 3."""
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
    assert ejecutadas == ["uni"]  # Etapa 3 (`"ser"`) nunca se ejecutó.
    err = capsys.readouterr().err
    assert "[ERROR] Etapa unidades_espaciales" in err
    err.encode("ascii")


def test_10_fail_fast_etapa3_reporta_etapa_en_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Verifica que si Etapa 2 pasa (`0`) y Etapa 3 falla (`1`), se reporta exactamente `series_exogenas` en `stderr`."""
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
    """Verifica que redirigir `output_dir` y `reports_dir` aísla TODAS las etapas (ninguna se fuga a carpetas del repo).

    Comprueba específicamente el encadenamiento: Etapa 3 recibe `--poblacion-path` y
    `--tasas-mensual-path` apuntando dentro de `d["out_dir"]`, NO a `data/processed/fase6a/`.
    """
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

    # `.index("--flag") + 1` obtiene el valor que viene inmediatamente después de cada bandera en `argv`.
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
# 2 escenarios de integracion E2E ("End-to-End", de principio a fin) en tmp_path
# ---------------------------------------------------------------------------


def test_e2e_01_flujo_real_por_defecto_2_etapas(tmp_path: Path) -> None:
    """Prueba E2E real: ejecuta `ef.main(...)` sobre los 5 archivos reales del repositorio redirigiendo salidas a `tmp_path`.

    Comprueba que se crean los 6 artefactos de datos con sus tamaños exactos (`5,746`, `3,270`,
    `39,240`, `218`, `(180, 30)`, `(4_140, 16)`), los 2 reportes `.md` (unidades y series) y
    que NO se creó el reporte de auditoría (porque no pasamos `--incluir-auditoria`).
    Si los insumos reales no están presentes en otra máquina, `pytest.skip(...)` omite el test sin fallar.
    """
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
    """Prueba E2E híbrida de 3 etapas (`--incluir-auditoria`): mezcla insumos reales + sintéticos ligeros + un 4to archivo ajeno corrupto.

    ¿Por qué "híbrida"? Copiamos el Excel real de población (`0.43 MB`, liviano) y creamos
    Excels sintéticos rápidos de BCE y REESS dentro de `tmp_raw`, más un 4to archivo roto
    (`corrupto_ajeno.xlsx`). Así probamos en pocos segundos las 3 etapas REALES completas
    confirmando que `corrupto_ajeno.xlsx` solo dispara `[WARN]` y se producen los 3 reportes
    Markdown + los 6 artefactos de datos.
    """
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
