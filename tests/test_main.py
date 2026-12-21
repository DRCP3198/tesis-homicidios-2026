"""Pruebas unitarias para el orquestador raíz `main.py` (CLI y menú interactivo)
y la centralización de constantes de Fase 6A en `src/ingesta/config.py`.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Iterator

import pytest

import main as app_main
from src.eda_espaciotemporal import auditar_exogenas as ae
from src.eda_espaciotemporal import ejecutar_fase6a as ef
from src.eda_espaciotemporal import series_exogenas as se
from src.eda_espaciotemporal import unidades_espaciales as ue
from src.ingesta import config as cfg


def _input_desde_lista(respuestas: list[str]):
    """Crea una función `input_fn` determinista alimentada por una lista."""
    it: Iterator[str] = iter(respuestas)

    def _leer(_prompt: str = "") -> str:
        return next(it)

    return _leer


# ---------------------------------------------------------------------------
# 1. Verificación de centralización en `src/ingesta/config.py`
# ---------------------------------------------------------------------------


def test_config_fase6a_conectada_con_modulos() -> None:
    """Verifica que `config.py` centraliza las rutas y constantes principales de Fase 6A."""
    assert ae.DEFAULT_INPUT_DIR == cfg.RAW_EXOGENAS_DIR
    assert ae.DEFAULT_OUTPUT_MD == cfg.SALIDA_REPORTE_AUDITORIA_EXOGENAS

    assert ue.DEFAULT_EXCEL_PATH == cfg.ARCHIVO_EXCEL_POBLACION_FASE6A
    assert ue.DEFAULT_OUTPUT_DIR == cfg.PROCESSED_FASE6A_DIR
    assert ue.DEFAULT_REPORT_PATH == cfg.SALIDA_REPORTE_POBLACION_TASAS
    assert ue.ARCHIVO_POBLACION == cfg.NOMBRE_POBLACION_FASE6A
    assert ue.ARCHIVO_TASAS_ANUAL == cfg.NOMBRE_TASAS_ANUAL_FASE6A
    assert ue.ARCHIVO_TASAS_MENSUAL == cfg.NOMBRE_TASAS_MENSUAL_FASE6A
    assert ue.ARCHIVO_GPKG_CONTINENTAL == cfg.NOMBRE_GPKG_CONTINENTAL_FASE6A
    assert ue.CAPA_GPKG_CONTINENTAL == cfg.CAPA_GPKG_CONTINENTAL_FASE6A
    assert ue.EPSG_SALIDA == cfg.CRS_METRICO_FASE6A

    assert se.NOMBRE_EXCEL_IPC == cfg.NOMBRE_EXCEL_IPC_FASE6A
    assert se.NOMBRE_EXCEL_REESS == cfg.NOMBRE_EXCEL_REESS_FASE6A
    assert se.DEFAULT_EXCEL_IPC_PATH == cfg.ARCHIVO_EXCEL_IPC_FASE6A
    assert se.DEFAULT_EXCEL_REESS_PATH == cfg.ARCHIVO_EXCEL_REESS_FASE6A
    assert se.DEFAULT_REPORT_PATH == cfg.SALIDA_REPORTE_SERIES_EXOGENAS
    assert se.ARCHIVO_PANEL_NACIONAL == cfg.NOMBRE_PANEL_NACIONAL_FASE6A
    assert se.ARCHIVO_PANEL_PROVINCIAL == cfg.NOMBRE_PANEL_PROVINCIAL_FASE6A

    assert ef.DEFAULT_REPORTS_DIR == cfg.REPORTS_EDA_DIR


# ---------------------------------------------------------------------------
# 2. Pruebas de banderas CLI no interactivas en `main.py`
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("argv", "esperado_auditoria"),
    [
        (["--todo"], False),
        (["--todo", "--incluir-auditoria"], True),
    ],
)
def test_cli_todo_ejecuta_fases_1_5_y_fase_6a(
    monkeypatch: pytest.MonkeyPatch,
    argv: list[str],
    esperado_auditoria: bool,
) -> None:
    """`--todo` ejecuta Fases 1–5 seguidas de Fase 6A en orden."""
    eventos: list[tuple[str, object]] = []

    monkeypatch.setattr(
        app_main,
        "ejecutar_fases_1_a_5",
        lambda: (eventos.append(("fases_1_5", None)) or 0),
    )
    monkeypatch.setattr(
        app_main,
        "ejecutar_fase6a",
        lambda *, incluir_auditoria=False: (
            eventos.append(("fase_6a", incluir_auditoria))
            or SimpleNamespace(exit_code=0)
        ),
    )

    rc = app_main.main(argv)

    assert rc == 0
    assert eventos == [("fases_1_5", None), ("fase_6a", esperado_auditoria)]


def test_cli_todo_fail_fast_si_falla_fases_1_5(monkeypatch: pytest.MonkeyPatch) -> None:
    """Si Fases 1–5 devuelve error, `--todo` detiene la ejecución y no corre Fase 6A."""
    eventos: list[str] = []

    monkeypatch.setattr(
        app_main,
        "ejecutar_fases_1_a_5",
        lambda: (eventos.append("fases_1_5") or 1),
    )
    monkeypatch.setattr(
        app_main,
        "ejecutar_fase6a",
        lambda *, incluir_auditoria=False: (
            eventos.append("fase_6a") or SimpleNamespace(exit_code=0)
        ),
    )

    rc = app_main.main(["--todo"])

    assert rc == 1
    assert eventos == ["fases_1_5"]


def test_cli_fase_1_5(monkeypatch: pytest.MonkeyPatch) -> None:
    """`--fase 1-5` ejecuta únicamente Fases 1–5."""
    llamadas: list[str] = []
    monkeypatch.setattr(
        app_main,
        "ejecutar_fases_1_a_5",
        lambda: (llamadas.append("fases_1_5") or 0),
    )
    monkeypatch.setattr(
        app_main,
        "ejecutar_fase6a",
        lambda **kwargs: (llamadas.append("fase_6a") or SimpleNamespace(exit_code=0)),
    )

    assert app_main.main(["--fase", "1-5"]) == 0
    assert llamadas == ["fases_1_5"]


@pytest.mark.parametrize(
    ("argv", "esperado_auditoria", "exit_code_6a"),
    [
        (["--fase", "6a"], False, 0),
        (["--fase", "6a", "--incluir-auditoria"], True, 0),
        (["--fase", "6a", "--incluir-auditoria"], True, 1),
    ],
)
def test_cli_fase_6a(
    monkeypatch: pytest.MonkeyPatch,
    argv: list[str],
    esperado_auditoria: bool,
    exit_code_6a: int,
) -> None:
    """`--fase 6a` llama a `ejecutar_fase6a` con el flag de auditoría y propaga el exit code."""
    recibido: list[bool] = []
    monkeypatch.setattr(
        app_main,
        "ejecutar_fase6a",
        lambda *, incluir_auditoria=False: (
            recibido.append(incluir_auditoria)
            or SimpleNamespace(exit_code=exit_code_6a)
        ),
    )

    rc = app_main.main(argv)

    assert rc == exit_code_6a
    assert recibido == [esperado_auditoria]


@pytest.mark.parametrize(
    ("modulo", "attr_target"),
    [
        ("auditar_exogenas", "auditar_exogenas_main"),
        ("unidades_espaciales", "unidades_espaciales_main"),
        ("series_exogenas", "series_exogenas_main"),
    ],
)
def test_cli_modulo_fase6a_individual(
    monkeypatch: pytest.MonkeyPatch,
    modulo: str,
    attr_target: str,
) -> None:
    """`--modulo-fase6a <modulo>` invoca el módulo correspondiente en proceso con `[]`."""
    llamadas: list[list[str] | None] = []
    monkeypatch.setattr(
        app_main,
        attr_target,
        lambda argv=None: (llamadas.append(argv) or 0),
    )

    rc = app_main.main(["--modulo-fase6a", modulo])

    assert rc == 0
    assert llamadas == [[]]


@pytest.mark.parametrize(
    "argv_invalido",
    [
        ["--incluir-auditoria"],
        ["--fase", "1-5", "--incluir-auditoria"],
        ["--modulo-fase6a", "auditar_exogenas", "--incluir-auditoria"],
        ["--todo", "--fase", "6a"],
        ["--fase", "99"],
    ],
)
def test_cli_combinaciones_invalidas(argv_invalido: list[str]) -> None:
    """Rechaza combinaciones de banderas CLI inválidas con `SystemExit(2)`."""
    with pytest.raises(SystemExit) as exc_info:
        app_main.main(argv_invalido)
    assert exc_info.value.code == 2


# ---------------------------------------------------------------------------
# 3. Pruebas del menú interactivo (`python main.py` sin argumentos)
# ---------------------------------------------------------------------------


def test_menu_opcion_0_salir(capsys: pytest.CaptureFixture[str]) -> None:
    """La opción `0` sale limpiamente con código 0 sin ejecutar etapas."""
    rc = app_main.main([], input_fn=_input_desde_lista(["0"]))
    out = capsys.readouterr().out
    assert rc == 0
    assert "PIPELINE DE HOMICIDIOS ECUADOR" in out
    assert "Saliendo" in out


@pytest.mark.parametrize(
    ("opcion", "target_fn", "esperado"),
    [
        ("1", "ejecutar_todo", ("todo", False)),
        ("2", "ejecutar_fases_1_a_5", ("fases_1_5", None)),
        ("3", "ejecutar_fase_6a", ("fase_6a", False)),
        ("4", "ejecutar_fase_6a", ("fase_6a", True)),
    ],
)
def test_menu_opciones_1_a_4(
    monkeypatch: pytest.MonkeyPatch,
    opcion: str,
    target_fn: str,
    esperado: tuple[str, object],
) -> None:
    """Las opciones `1` a `4` del menú interactivo despachan al flujo esperado."""
    eventos: list[tuple[str, object]] = []

    if target_fn == "ejecutar_fases_1_a_5":
        monkeypatch.setattr(
            app_main,
            target_fn,
            lambda: (eventos.append(("fases_1_5", None)) or 0),
        )
    elif target_fn == "ejecutar_todo":
        monkeypatch.setattr(
            app_main,
            target_fn,
            lambda *, incluir_auditoria=False: (
                eventos.append(("todo", incluir_auditoria)) or 0
            ),
        )
    else:
        monkeypatch.setattr(
            app_main,
            target_fn,
            lambda *, incluir_auditoria=False: (
                eventos.append(("fase_6a", incluir_auditoria)) or 0
            ),
        )

    rc = app_main.main([], input_fn=_input_desde_lista([opcion]))

    assert rc == 0
    assert eventos == [esperado]


@pytest.mark.parametrize(
    ("subopcion", "modulo_esperado"),
    [
        ("1", "auditar_exogenas"),
        ("2", "unidades_espaciales"),
        ("3", "series_exogenas"),
    ],
)
def test_menu_opcion_5_submodulo_individual(
    monkeypatch: pytest.MonkeyPatch,
    subopcion: str,
    modulo_esperado: str,
) -> None:
    """La opción `5` abre el submenú de Fase 6A y ejecuta el módulo elegido."""
    llamados: list[str] = []
    monkeypatch.setattr(
        app_main,
        "ejecutar_modulo_fase_6a",
        lambda modulo: (llamados.append(modulo) or 0),
    )

    rc = app_main.main([], input_fn=_input_desde_lista(["5", subopcion]))

    assert rc == 0
    assert llamados == [modulo_esperado]


def test_menu_reintenta_opcion_invalida_y_vuelve_desde_submenu(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Ante entradas inválidas re-pregunta; en submenú `0` vuelve al menú principal."""
    rc = app_main.main(
        [],
        input_fn=_input_desde_lista(["9", "5", "x", "0", "0"]),
    )
    out = capsys.readouterr().out
    assert rc == 0
    assert "Opcion no valida" in out
    assert "Saliendo" in out


def test_menu_maneja_eof_y_ctrl_c() -> None:
    """`EOFError` y `KeyboardInterrupt` terminan ordenadamente con código 0."""

    def _eof(_prompt: str = "") -> str:
        raise EOFError

    def _ctrl_c(_prompt: str = "") -> str:
        raise KeyboardInterrupt

    assert app_main.main([], input_fn=_eof) == 0
    assert app_main.main([], input_fn=_ctrl_c) == 0
