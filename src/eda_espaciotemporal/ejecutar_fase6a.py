"""
Orquestador CLI de la Fase 6A (unidades espaciales, tasas y series exogenas).

Encadena en proceso:
- Etapa 1 (opcional, `--incluir-auditoria`): `auditar_exogenas` via su API publica
  (fail-fast solo sobre los 3 Excel de Fase 6A y catalogo territorial).
- Etapa 2: `unidades_espaciales.main(...)`
- Etapa 3: `series_exogenas.main(...)`

Valida insumos antes de tocar disco (pre-flight), propaga rutas sin mezclar
directorios redirigidos con valores por defecto del repositorio y aborta con
codigo de salida 1 ante el primer fallo.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import gc
from pathlib import Path
import sys
import time
from typing import Callable
import unicodedata

from src.eda_espaciotemporal.auditar_exogenas import (
    DEFAULT_INPUT_DIR,
    DEFAULT_OUTPUT_MD,
    cargar_catalogo_territorial_inec,
    ejecutar_auditoria,
    escribir_reporte_markdown,
    renderizar_resumen_consola,
)
from src.eda_espaciotemporal.series_exogenas import (
    DEFAULT_REPORT_PATH as DEFAULT_REPORT_EXOGENAS_PATH,
    NOMBRE_EXCEL_IPC,
    NOMBRE_EXCEL_REESS,
    main as series_main,
)
from src.eda_espaciotemporal.unidades_espaciales import (
    ARCHIVO_POBLACION,
    ARCHIVO_TASAS_MENSUAL,
    DEFAULT_EXCEL_PATH,
    DEFAULT_HOMI_PATH,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_REPORT_PATH,
    DEFAULT_SHP_PATH,
    main as unidades_main,
)
from src.ingesta.config import PROJECT_ROOT, REPORTS_DIR

DEFAULT_REPORTS_DIR = REPORTS_DIR / "eda"

RunnerAuditoria = Callable[["RutasResueltasFase6A"], tuple[int, tuple[str, ...]]]
RunnerCli = Callable[[list[str]], int]


@dataclass(frozen=True)
class RutasResueltasFase6A:
    """Rutas canonicas resueltas en cascada para una ejecucion de Fase 6A."""

    raw_exogenas_dir: Path
    excel_poblacion_path: Path
    excel_ipc_path: Path
    excel_reess_path: Path
    homi_path: Path
    shp_path: Path
    output_dir: Path
    reports_dir: Path
    report_auditoria_path: Path
    report_unidades_path: Path
    report_series_path: Path
    usa_raw_dir_por_defecto: bool


@dataclass(frozen=True)
class ResultadoEtapa:
    """Resumen de ejecucion de una etapa individual de Fase 6A."""

    nombre: str
    codigo_salida: int
    duracion_seg: float
    advertencias: tuple[str, ...] = ()


@dataclass(frozen=True)
class ResultadoFase6A:
    """Resumen consolidado de ejecucion del orquestador de Fase 6A."""

    exit_code: int
    etapas: tuple[ResultadoEtapa, ...]
    rutas: RutasResueltasFase6A


def _a_ascii_seguro(texto: str) -> str:
    """Convierte texto a ASCII seguro para consolas Windows `cp1252`."""
    descompuesto = unicodedata.normalize("NFKD", texto)
    sin_diacriticos = "".join(
        ch for ch in descompuesto if unicodedata.category(ch) != "Mn"
    )
    return sin_diacriticos.encode("ascii", errors="replace").decode("ascii")


def _resolver_rutas(
    *,
    raw_exogenas_dir: Path,
    excel_poblacion_path: Path | None,
    excel_ipc_path: Path | None,
    excel_reess_path: Path | None,
    homi_path: Path,
    shp_path: Path,
    output_dir: Path,
    reports_dir: Path,
) -> RutasResueltasFase6A:
    """Resuelve en cascada los 3 Excel desde `raw_exogenas_dir` y los 3 reportes en `reports_dir`."""
    usa_raw_dir = any(
        p is None for p in (excel_poblacion_path, excel_ipc_path, excel_reess_path)
    )
    pob_excel = (
        excel_poblacion_path
        if excel_poblacion_path is not None
        else raw_exogenas_dir / DEFAULT_EXCEL_PATH.name
    )
    ipc_excel = (
        excel_ipc_path
        if excel_ipc_path is not None
        else raw_exogenas_dir / NOMBRE_EXCEL_IPC
    )
    reess_excel = (
        excel_reess_path
        if excel_reess_path is not None
        else raw_exogenas_dir / NOMBRE_EXCEL_REESS
    )

    return RutasResueltasFase6A(
        raw_exogenas_dir=raw_exogenas_dir,
        excel_poblacion_path=pob_excel,
        excel_ipc_path=ipc_excel,
        excel_reess_path=reess_excel,
        homi_path=homi_path,
        shp_path=shp_path,
        output_dir=output_dir,
        reports_dir=reports_dir,
        report_auditoria_path=reports_dir / DEFAULT_OUTPUT_MD.name,
        report_unidades_path=reports_dir / DEFAULT_REPORT_PATH.name,
        report_series_path=reports_dir / DEFAULT_REPORT_EXOGENAS_PATH.name,
        usa_raw_dir_por_defecto=usa_raw_dir,
    )


def _validar_preflight(rutas: RutasResueltasFase6A, *, incluir_auditoria: bool) -> None:
    """Valida existencia de todos los insumos obligatorios antes de ejecutar cualquier etapa."""
    errores: list[str] = []

    if (incluir_auditoria or rutas.usa_raw_dir_por_defecto) and not rutas.raw_exogenas_dir.is_dir():
        errores.append(
            f"Directorio --raw-exogenas-dir inexistente o no es carpeta: {rutas.raw_exogenas_dir}"
        )

    obligatorios = (
        ("Excel poblacion INEC", rutas.excel_poblacion_path),
        ("Excel BCE IPC", rutas.excel_ipc_path),
        ("Excel INEC REESS", rutas.excel_reess_path),
        ("Parquet homicidios", rutas.homi_path),
        ("Shapefile cantonal", rutas.shp_path),
    )
    for etiqueta, ruta in obligatorios:
        if not ruta.is_file():
            errores.append(f"Insumo obligatorio no encontrado ({etiqueta}): {ruta}")

    if incluir_auditoria and rutas.raw_exogenas_dir.is_dir():
        raw_dir_res = rutas.raw_exogenas_dir.resolve()
        for etiqueta, ruta in (
            ("--excel-poblacion-path", rutas.excel_poblacion_path),
            ("--excel-ipc-path", rutas.excel_ipc_path),
            ("--excel-reess-path", rutas.excel_reess_path),
        ):
            try:
                ruta.resolve().relative_to(raw_dir_res)
            except ValueError:
                errores.append(
                    f"Con --incluir-auditoria, {etiqueta} ({ruta}) debe residir dentro de "
                    f"--raw-exogenas-dir ({rutas.raw_exogenas_dir})"
                )

    if errores:
        raise ValueError("; ".join(errores))


def _clave_relativa_auditoria(ruta: Path, input_dir: Path) -> str:
    """Replica la regla de `auditar_exogenas` para `FileAudit.ruta_relativa_posix`."""
    ruta_res = ruta.resolve()
    for base in (PROJECT_ROOT.resolve(), input_dir.resolve()):
        try:
            return ruta_res.relative_to(base).as_posix()
        except ValueError:
            continue
    return ruta.name


def _ejecutar_etapa_auditoria(rutas: RutasResueltasFase6A) -> tuple[int, tuple[str, ...]]:
    """Ejecuta Etapa 1 (`auditar_exogenas` via API publica) con fail-fast selectivo en 4 pasos."""
    try:
        # Paso 1: catalogo territorial (abortar inmediatamente si no disponible)
        catalogo = cargar_catalogo_territorial_inec(ruta_shp=rutas.shp_path)
        if not catalogo.disponible:
            print(
                _a_ascii_seguro(
                    f"[ERROR] Etapa auditar_exogenas: catalogo territorial no disponible ({catalogo.nota})"
                ),
                file=sys.stderr,
            )
            return 1, ()

        # Paso 2: auditoria en memoria (no escribe en disco)
        reporte = ejecutar_auditoria(
            input_dir=rutas.raw_exogenas_dir,
            output_md=rutas.report_auditoria_path,
            catalogo=catalogo,
        )

        # Paso 3: emparejamiento exacto y validacion de los 3 Excel de Fase 6A ANTES de tocar disco
        mapa_archivos = {a.ruta_relativa_posix: a for a in reporte.archivos}
        requeridos = (
            ("Excel poblacion INEC", rutas.excel_poblacion_path),
            ("Excel BCE IPC", rutas.excel_ipc_path),
            ("Excel INEC REESS", rutas.excel_reess_path),
        )
        claves_requeridas: set[str] = set()
        fallas_fase6a: list[str] = []

        for etiqueta, ruta in requeridos:
            clave = _clave_relativa_auditoria(ruta, rutas.raw_exogenas_dir)
            claves_requeridas.add(clave)
            aud = mapa_archivos.get(clave)
            if aud is None:
                fallas_fase6a.append(f"{etiqueta} ('{clave}') ausente en reporte.archivos")
            elif aud.estado != "OK":
                fallas_fase6a.append(
                    f"{etiqueta} ('{clave}') estado={aud.estado} ({aud.nota_diagnostica})"
                )

        if fallas_fase6a:
            print(
                _a_ascii_seguro(
                    "[ERROR] Etapa auditar_exogenas fallo sobre insumos de Fase 6A: "
                    + "; ".join(fallas_fase6a)
                ),
                file=sys.stderr,
            )
            return 1, ()

        # Paso 4: solo tras validar los 3 libros, persistir reporte y emitir resumen/advertencias
        escribir_reporte_markdown(reporte, rutas.report_auditoria_path)
        print(_a_ascii_seguro(renderizar_resumen_consola(reporte)))

        advertencias: list[str] = []
        for aud in reporte.archivos:
            if aud.ruta_relativa_posix in claves_requeridas:
                continue
            if aud.estado in ("READ_ERROR", "SKIPPED_TOO_LARGE"):
                advertencias.append(f"{aud.ruta_relativa_posix} ({aud.estado})")

        if advertencias:
            print(
                _a_ascii_seguro(
                    "[WARN] Archivos ajenos a Fase 6A degradados en auditoria (no bloqueantes): "
                    + ", ".join(advertencias)
                ),
                file=sys.stderr,
            )

        return 0, tuple(advertencias)
    except Exception as exc:  # noqa: BLE001
        print(
            _a_ascii_seguro(f"[ERROR] Etapa auditar_exogenas fallo con excepcion: {exc}"),
            file=sys.stderr,
        )
        return 1, ()


def _invocar_cli_etapa(nombre: str, fn_main: RunnerCli, argv: list[str]) -> int:
    """Invoca un `main(argv)` en proceso normalizando `SystemExit` y excepciones a 0/1."""
    try:
        rc = fn_main(argv)
    except SystemExit as exc:
        code = exc.code
        if code is None or code == 0:
            return 0
        if isinstance(code, int):
            print(
                _a_ascii_seguro(
                    f"[ERROR] Etapa {nombre} fallo con codigo {code} (SystemExit)."
                ),
                file=sys.stderr,
            )
            return 1
        print(
            _a_ascii_seguro(f"[ERROR] Etapa {nombre} fallo (SystemExit): {code}"),
            file=sys.stderr,
        )
        return 1
    except Exception as exc:  # noqa: BLE001
        print(
            _a_ascii_seguro(f"[ERROR] Etapa {nombre} fallo con excepcion: {exc}"),
            file=sys.stderr,
        )
        return 1

    if rc != 0:
        print(
            _a_ascii_seguro(f"[ERROR] Etapa {nombre} fallo con codigo {rc}."),
            file=sys.stderr,
        )
        return 1
    return 0


def ejecutar_fase6a(
    *,
    incluir_auditoria: bool = False,
    raw_exogenas_dir: Path = DEFAULT_INPUT_DIR,
    excel_poblacion_path: Path | None = None,
    excel_ipc_path: Path | None = None,
    excel_reess_path: Path | None = None,
    homi_path: Path = DEFAULT_HOMI_PATH,
    shp_path: Path = DEFAULT_SHP_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    reports_dir: Path = DEFAULT_REPORTS_DIR,
    runner_auditoria: RunnerAuditoria | None = None,
    runner_unidades: RunnerCli | None = None,
    runner_series: RunnerCli | None = None,
) -> ResultadoFase6A:
    """Orquesta la ejecucion completa de Fase 6A en 2 o 3 etapas con pre-flight y fail-fast."""
    rutas = _resolver_rutas(
        raw_exogenas_dir=raw_exogenas_dir,
        excel_poblacion_path=excel_poblacion_path,
        excel_ipc_path=excel_ipc_path,
        excel_reess_path=excel_reess_path,
        homi_path=homi_path,
        shp_path=shp_path,
        output_dir=output_dir,
        reports_dir=reports_dir,
    )

    try:
        _validar_preflight(rutas, incluir_auditoria=incluir_auditoria)
    except ValueError as exc:
        print(_a_ascii_seguro(f"[ERROR] Pre-flight Fase 6A: {exc}"), file=sys.stderr)
        return ResultadoFase6A(exit_code=1, etapas=(), rutas=rutas)

    fn_auditoria = runner_auditoria if runner_auditoria is not None else _ejecutar_etapa_auditoria
    fn_unidades = runner_unidades if runner_unidades is not None else unidades_main
    fn_series = runner_series if runner_series is not None else series_main

    total_etapas = 3 if incluir_auditoria else 2
    idx_etapa = 0
    etapas_ejecutadas: list[ResultadoEtapa] = []

    # Etapa 1 (opcional): auditar_exogenas
    if incluir_auditoria:
        idx_etapa += 1
        print(_a_ascii_seguro(f"[{idx_etapa}/{total_etapas}] auditar_exogenas: iniciando..."))
        t0 = time.perf_counter()
        rc_aud, adv_aud = fn_auditoria(rutas)
        dur_aud = time.perf_counter() - t0
        rc_norm = 0 if rc_aud == 0 else 1
        etapas_ejecutadas.append(
            ResultadoEtapa(
                nombre="auditar_exogenas",
                codigo_salida=rc_norm,
                duracion_seg=dur_aud,
                advertencias=adv_aud,
            )
        )
        print(
            _a_ascii_seguro(
                f"[{idx_etapa}/{total_etapas}] auditar_exogenas: rc={rc_norm} ({dur_aud:.2f} s)"
            )
        )
        gc.collect()
        if rc_norm != 0:
            return ResultadoFase6A(exit_code=1, etapas=tuple(etapas_ejecutadas), rutas=rutas)

    # Etapa 2: unidades_espaciales
    idx_etapa += 1
    argv_unidades = [
        "--excel-path",
        str(rutas.excel_poblacion_path),
        "--homi-path",
        str(rutas.homi_path),
        "--shp-path",
        str(rutas.shp_path),
        "--output-dir",
        str(rutas.output_dir),
        "--report-path",
        str(rutas.report_unidades_path),
    ]
    print(_a_ascii_seguro(f"[{idx_etapa}/{total_etapas}] unidades_espaciales: iniciando..."))
    t0 = time.perf_counter()
    rc_uni = _invocar_cli_etapa("unidades_espaciales", fn_unidades, argv_unidades)
    dur_uni = time.perf_counter() - t0
    etapas_ejecutadas.append(
        ResultadoEtapa(
            nombre="unidades_espaciales",
            codigo_salida=rc_uni,
            duracion_seg=dur_uni,
        )
    )
    print(
        _a_ascii_seguro(
            f"[{idx_etapa}/{total_etapas}] unidades_espaciales: rc={rc_uni} ({dur_uni:.2f} s)"
        )
    )
    gc.collect()
    if rc_uni != 0:
        return ResultadoFase6A(exit_code=1, etapas=tuple(etapas_ejecutadas), rutas=rutas)

    # Etapa 3: series_exogenas
    idx_etapa += 1
    argv_series = [
        "--excel-ipc-path",
        str(rutas.excel_ipc_path),
        "--excel-reess-path",
        str(rutas.excel_reess_path),
        "--poblacion-path",
        str(rutas.output_dir / ARCHIVO_POBLACION),
        "--tasas-mensual-path",
        str(rutas.output_dir / ARCHIVO_TASAS_MENSUAL),
        "--output-dir",
        str(rutas.output_dir),
        "--report-path",
        str(rutas.report_series_path),
    ]
    print(_a_ascii_seguro(f"[{idx_etapa}/{total_etapas}] series_exogenas: iniciando..."))
    t0 = time.perf_counter()
    rc_ser = _invocar_cli_etapa("series_exogenas", fn_series, argv_series)
    dur_ser = time.perf_counter() - t0
    etapas_ejecutadas.append(
        ResultadoEtapa(
            nombre="series_exogenas",
            codigo_salida=rc_ser,
            duracion_seg=dur_ser,
        )
    )
    print(
        _a_ascii_seguro(
            f"[{idx_etapa}/{total_etapas}] series_exogenas: rc={rc_ser} ({dur_ser:.2f} s)"
        )
    )
    gc.collect()

    return ResultadoFase6A(
        exit_code=0 if rc_ser == 0 else 1,
        etapas=tuple(etapas_ejecutadas),
        rutas=rutas,
    )


def _construir_parser_cli() -> argparse.ArgumentParser:
    """Construye el parser CLI de `ejecutar_fase6a.py` con los 9 flags de contrato."""
    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.ejecutar_fase6a",
        description=(
            "Orquestador CLI reproducible de Fase 6A: encadena opcionalmente "
            "auditar_exogenas (--incluir-auditoria), unidades_espaciales y series_exogenas."
        ),
    )
    parser.add_argument(
        "--incluir-auditoria",
        action="store_true",
        default=False,
        help="Ejecuta auditar_exogenas via API publica antes de unidades_espaciales y series_exogenas.",
    )
    parser.add_argument(
        "--raw-exogenas-dir",
        type=Path,
        default=DEFAULT_INPUT_DIR,
        help="Directorio base de los 3 libros Excel crudos de Fase 6A.",
    )
    parser.add_argument(
        "--excel-poblacion-path",
        type=Path,
        default=None,
        help="Ruta explicita al Excel de poblacion INEC (por defecto se deriva de --raw-exogenas-dir).",
    )
    parser.add_argument(
        "--excel-ipc-path",
        type=Path,
        default=None,
        help="Ruta explicita al Excel BCE del IPC (por defecto se deriva de --raw-exogenas-dir).",
    )
    parser.add_argument(
        "--excel-reess-path",
        type=Path,
        default=None,
        help="Ruta explicita al Excel INEC REESS (por defecto se deriva de --raw-exogenas-dir).",
    )
    parser.add_argument(
        "--homi-path",
        type=Path,
        default=DEFAULT_HOMI_PATH,
        help="Ruta al archivo Parquet consolidado de homicidios continentales.",
    )
    parser.add_argument(
        "--shp-path",
        type=Path,
        default=DEFAULT_SHP_PATH,
        help="Ruta al shapefile cantonal oficial INEC (`nxcantones.shp`).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directorio de salida para los 6 artefactos de datos de Fase 6A.",
    )
    parser.add_argument(
        "--reports-dir",
        type=Path,
        default=DEFAULT_REPORTS_DIR,
        help="Directorio de salida para los reportes Markdown de Fase 6A.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI de `ejecutar_fase6a.py`."""
    parser = _construir_parser_cli()
    args = parser.parse_args(argv)
    resultado = ejecutar_fase6a(
        incluir_auditoria=args.incluir_auditoria,
        raw_exogenas_dir=args.raw_exogenas_dir,
        excel_poblacion_path=args.excel_poblacion_path,
        excel_ipc_path=args.excel_ipc_path,
        excel_reess_path=args.excel_reess_path,
        homi_path=args.homi_path,
        shp_path=args.shp_path,
        output_dir=args.output_dir,
        reports_dir=args.reports_dir,
    )
    return resultado.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
