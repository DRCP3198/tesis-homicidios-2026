"""Pruebas de `src/eda_espaciotemporal/analisis_temporal.py` (modulo 6B.1).

18 pruebas unitarias sobre insumos sinteticos (`homi_final` + `panel_nacional` coherentes,
180 meses, dtypes reales) y 1 prueba de integracion de solo lectura sobre los insumos reales.
Toda escritura ocurre en `tmp_path` / `tmp_path_factory`; un fixture de modulo verifica que las
carpetas productivas no cambian durante la suite.
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import ruptures as rpt

from src.eda_espaciotemporal import _figuras_temporales as figs
from src.eda_espaciotemporal import analisis_temporal as at
from src.eda_espaciotemporal.series_exogenas import (
    COLUMNAS_PANEL_NACIONAL,
    DTYPES_PANEL_NACIONAL,
    PERIODOS_PANEL,
)
from src.ingesta.config import (
    SALIDA_CATALOGO_HITOS_FASE6B,
    SALIDA_PANEL_NACIONAL_FASE6A,
    SALIDA_PARQUET_FINAL,
    SALIDA_SERIES_TEMPORALES_FASE6B,
)

DIAS = ("LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO", "DOMINGO")
MESES = ("ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE")
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


# ---------------------------------------------------------------------------
# Generador sintetico
# ---------------------------------------------------------------------------
def _generar_insumos(post_anio: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Crea `homi_final` (10 columnas) y `panel_nacional` coherentes.

    Si `post_anio` no es None, los meses con `anio > post_anio` se generan distintos
    (mas homicidios y poblacion) sin alterar los meses previos (semilla por mes).
    """
    filas: list[dict[str, object]] = []
    panel_h: list[int] = []
    panel_pob: list[int] = []
    for idx, periodo in enumerate(PERIODOS_PANEL):
        anio, mes = int(periodo[:4]), int(periodo[5:])
        n = 4 + (idx * 7) % 5 + (max(0, anio - 2019) * 6)
        mutado = post_anio is not None and anio > post_anio
        if mutado:
            n = n * 3 + 11
        rng = np.random.default_rng(1000 + idx + (777 if mutado else 0))
        for _ in range(n):
            dia = int(rng.integers(1, 29))
            fecha = pd.Timestamp(year=anio, month=mes, day=dia)
            hora = float(rng.uniform(0, 24))
            filas.append(
                {
                    "fecha_hecho": fecha,
                    "anio_hecho": anio,
                    "mes_hecho": MESES[mes - 1],
                    "dia_semana": DIAS[fecha.weekday()],
                    "hora_aproximada": float(np.floor(hora * 60) / 60),
                    "AUX_HORA_SISTEMA": int(np.floor(np.floor(hora * 60) / 60)),
                    "tipo_arma": str(rng.choice(["FUEGO", "BLANCA", "OTRAS"])),
                    "zona_tipo": str(rng.choice(["URBANO", "RURAL", "SD"])),
                    "lugar_especifico": str(rng.choice(["HOGAR", "VIA PUBLICA", "OTRO"])),
                    "tipo_delito": str(rng.choice(["ASESINATO", "HOMICIDIO"])),
                }
            )
        panel_h.append(n)
        pob = 14_000_000 + 100_000 * (anio - 2010)
        panel_pob.append(int(pob * 1.1) if mutado else pob)
    homi = pd.DataFrame(filas)
    homi = homi.astype(
        {
            "fecha_hecho": "datetime64[ns]",
            "anio_hecho": "Int64",
            "mes_hecho": "category",
            "dia_semana": "category",
            "hora_aproximada": "float64",
            "AUX_HORA_SISTEMA": "Int64",
            "tipo_arma": "category",
            "zona_tipo": "category",
            "lugar_especifico": "category",
            "tipo_delito": "category",
        }
    )
    datos: dict[str, object] = {}
    for col in COLUMNAS_PANEL_NACIONAL:
        tipo = DTYPES_PANEL_NACIONAL[col]
        if tipo == "string":
            datos[col] = ["x"] * len(PERIODOS_PANEL)
        elif tipo == "bool":
            datos[col] = [False] * len(PERIODOS_PANEL)
        elif tipo.startswith("float"):
            datos[col] = [1.0] * len(PERIODOS_PANEL)
        else:
            datos[col] = [1] * len(PERIODOS_PANEL)
    panel = pd.DataFrame(datos)
    panel["anio"] = [int(p[:4]) for p in PERIODOS_PANEL]
    panel["mes"] = [int(p[5:]) for p in PERIODOS_PANEL]
    panel["periodo"] = list(PERIODOS_PANEL)
    panel["homicidios_continental"] = panel_h
    panel["poblacion_continental"] = panel_pob
    panel["tasa_mensual_no_anualizada_100k"] = 100_000.0 * np.array(panel_h) / np.array(panel_pob)
    panel["alerta_quiebre_ssc_2010"] = panel["anio"] == 2010
    panel = panel.astype(dict(DTYPES_PANEL_NACIONAL))
    return homi, panel


def _escribir_insumos(carpeta: Path, homi: pd.DataFrame, panel: pd.DataFrame) -> tuple[Path, Path]:
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta_h, ruta_p = carpeta / "homi_final.parquet", carpeta / "panel_nacional_mensual.parquet"
    homi.to_parquet(ruta_h, engine="pyarrow", index=False)
    panel.to_parquet(ruta_p, engine="pyarrow", index=False)
    return ruta_h, ruta_p


def _sha(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def _rutas_salida(base: Path) -> dict[str, Path]:
    return {"output_dir": base / "parquets", "figures_dir": base / "figuras", "report_path": base / "reportes" / "analisis_temporal.md"}


def _cli_args(ruta_h: Path, ruta_p: Path, base: Path, anio: int | None = None) -> list[str]:
    r = _rutas_salida(base)
    args = [
        "--homi-path", str(ruta_h), "--panel-nacional-path", str(ruta_p),
        "--output-dir", str(r["output_dir"]), "--figures-dir", str(r["figures_dir"]), "--report-path", str(r["report_path"]),
    ]
    return args + (["--anio-max", str(anio)] if anio is not None else [])


def _huellas(base: Path) -> dict[str, str]:
    return {str(p.relative_to(base)): _sha(p) for p in sorted(base.rglob("*")) if p.is_file() and p.suffix != ".png"}


def _snapshot_productivo() -> dict[str, tuple[int, int]]:
    rutas = [at.DEFAULT_REPORT_PATH]
    for carpeta in (at.DEFAULT_OUTPUT_DIR, at.DEFAULT_FIGURES_DIR):
        if carpeta.exists():
            rutas += [p for p in carpeta.rglob("*") if p.is_file()]
    return {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for p in rutas if p.exists()}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module", autouse=True)
def _sin_residuos_productivos():
    antes = _snapshot_productivo()
    yield
    assert _snapshot_productivo() == antes, "La suite altero carpetas productivas."


@pytest.fixture(scope="module")
def sinteticos(tmp_path_factory):
    homi, panel = _generar_insumos()
    base = tmp_path_factory.mktemp("sinteticos")
    ruta_h, ruta_p = _escribir_insumos(base / "insumos", homi, panel)
    return {"homi": homi, "panel": panel, "ruta_h": ruta_h, "ruta_p": ruta_p, "base": base}


@pytest.fixture(scope="module")
def resultado_base(sinteticos):
    destino = _rutas_salida(sinteticos["base"] / "sin_escribir")
    resultado = at.ejecutar_pipeline(
        homi_path=sinteticos["ruta_h"], panel_nacional_path=sinteticos["ruta_p"], anio_max=2023, escribir=False, **destino
    )
    return resultado


@pytest.fixture(scope="module")
def corrida_escrita(sinteticos, tmp_path_factory):
    base = tmp_path_factory.mktemp("corrida_2023")
    assert at.main(_cli_args(sinteticos["ruta_h"], sinteticos["ruta_p"], base)) == 0
    return base


# ---------------------------------------------------------------------------
# 1. --anio-max y guarda de rutas
# ---------------------------------------------------------------------------
def test_01_validacion_anio_max_y_guarda_de_rutas(tmp_path):
    separadas = _rutas_salida(tmp_path)
    for malo in (2010, 2024, 2025, True):
        with pytest.raises(ValueError):
            at._validar_anio_max_y_rutas(malo, escribir=True, **separadas)
    canonicas = {"output_dir": at.DEFAULT_OUTPUT_DIR, "figures_dir": at.DEFAULT_FIGURES_DIR, "report_path": at.DEFAULT_REPORT_PATH}
    for nombre in canonicas:
        rutas = {**separadas, nombre: canonicas[nombre]}
        with pytest.raises(ValueError, match="canonicas"):
            at._validar_anio_max_y_rutas(2022, escribir=True, **rutas)
    with pytest.raises(ValueError):
        at._validar_anio_max_y_rutas(2022, escribir=True, **canonicas)
    assert at._validar_anio_max_y_rutas(2022, escribir=False, **canonicas) == 2022
    assert at._validar_anio_max_y_rutas(2023, escribir=True, **canonicas) == 2023
    for anio in range(2011, 2024):
        assert at._validar_anio_max_y_rutas(anio, escribir=True, **separadas) == anio
    assert at.DEFAULT_OUTPUT_DIR / at.ARCHIVO_CATALOGO_HITOS == SALIDA_CATALOGO_HITOS_FASE6B
    assert at.DEFAULT_OUTPUT_DIR / at.ARCHIVO_SERIES_TEMPORALES == SALIDA_SERIES_TEMPORALES_FASE6B
    assert at.DEFAULT_HOMI_PATH == SALIDA_PARQUET_FINAL and at.DEFAULT_PANEL_NACIONAL_PATH == SALIDA_PANEL_NACIONAL_FASE6A


# ---------------------------------------------------------------------------
# 2. Verificacion previa de insumos
# ---------------------------------------------------------------------------
def _m_descuadre(h, p):
    return h.iloc[1:].reset_index(drop=True), p


def _m_panel_desordenado(h, p):
    orden = [1, 0, *range(2, len(p))]
    return h, p.iloc[orden].reset_index(drop=True)


def _m_fecha_nula(h, p):
    h = h.copy()
    h.loc[0, "fecha_hecho"] = pd.NaT
    return h, p


def _m_anio_inconsistente(h, p):
    h = h.copy()
    h.loc[0, "anio_hecho"] = 2011
    return h, p


def _m_mes_nulo(h, p):
    h = h.copy()
    h["mes_hecho"] = h["mes_hecho"].astype(object)
    h.loc[0, "mes_hecho"] = None
    return h, p


def _m_mes_inconsistente(h, p):
    h = h.copy()
    h["mes_hecho"] = h["mes_hecho"].astype(object)
    h.loc[0, "mes_hecho"] = "DICIEMBRE" if h.loc[0, "mes_hecho"] != "DICIEMBRE" else "ENERO"
    return h, p


def _m_poblacion_cero(h, p):
    p = p.copy()
    p.loc[5, "poblacion_continental"] = 0
    return h, p


def _m_homicidios_negativos(h, p):
    p = p.copy()
    p.loc[5, "homicidios_continental"] = -1
    return h, p


def _m_homi_vacio(h, p):
    return h.iloc[0:0].copy(), p


@pytest.mark.parametrize(
    "mutador",
    [_m_descuadre, _m_panel_desordenado, _m_fecha_nula, _m_anio_inconsistente, _m_mes_nulo, _m_mes_inconsistente, _m_poblacion_cero, _m_homicidios_negativos, _m_homi_vacio],
)
def test_02_verificacion_previa_rechaza_insumos_corruptos(sinteticos, tmp_path, mutador):
    homi, panel = mutador(sinteticos["homi"], sinteticos["panel"])
    ruta_h, ruta_p = _escribir_insumos(tmp_path / "in", homi, panel)
    destino = _rutas_salida(tmp_path / "out")
    with pytest.raises(ValueError):
        at.ejecutar_pipeline(homi_path=ruta_h, panel_nacional_path=ruta_p, anio_max=2023, escribir=True, **destino)
    assert not (tmp_path / "out").exists()


# ---------------------------------------------------------------------------
# 3. Catalogo de hitos
# ---------------------------------------------------------------------------
def test_03_catalogo_de_hitos(sinteticos):
    df, aud = at.construir_catalogo_hitos(2023)
    assert df.shape == (180, 10) and df["periodo"].is_unique
    assert list(df.columns) == list(at.COLUMNAS_CATALOGO_HITOS)
    panel = sinteticos["panel"]
    unido = panel.merge(df, on="periodo", validate="one_to_one")
    assert len(unido) == 180 and not any(c.endswith(("_x", "_y")) for c in unido.columns)
    activos = {c: int(df[c].sum()) for c in at.COLUMNAS_HITOS_DUMMIES}
    assert activos == {
        "hito_covid_confinamiento": 7, "hito_crisis_carcelaria": 35,
        "hito_estado_excepcion_seguridad": 25, "hito_conflicto_armado_interno": 12,
    }
    assert all(v >= 2 for v in activos.values())
    fila = df.set_index("periodo")
    assert fila.loc["2024-04", "hito_estado_excepcion_seguridad"] == 0
    assert set(df["cobertura_territorial"]).issubset(at.COBERTURAS_TERRITORIALES_VALIDAS)
    assert fila.loc["2023-12", "notas"] == "Cierre de régimen penitenciario (CRISIS_CARCELARIA) previo al relevo normativo de 2024-01."
    assert fila.loc["2024-01", "notas"] == "Relevo normativo desde CRISIS_CARCELARIA (2023-12) hacia CONFLICTO_ARMADO_INTERNO (D.E. 111)."
    assert fila.loc["2024-04", "notas"].startswith("hito_estado_excepcion_seguridad = 0 por regla >= 10 días: D.E. 193")
    assert fila.loc["2021-10", "cobertura_territorial"] == "MIXTO"
    assert fila.loc["2024-01", "hito_codigo"] == "ESTADO_EXCEPCION_SEGURIDAD | CONFLICTO_ARMADO_INTERNO"
    assert fila.loc["2010-01", "hito_codigo"] == "NINGUNO" and fila.loc["2010-01", "notas"] == ""
    assert aud["rango_completo"] == 5 and aud["colinealidad_exacta_completo"] is False
    for anio in (2023, 2022):
        _, a = at.construir_catalogo_hitos(anio)
        assert "hito_conflicto_armado_interno" in a["dummies_excluidas_entrenamiento"]
    _, a15 = at.construir_catalogo_hitos(2015)
    assert a15["rango_entrenamiento"] == 0 and a15["colinealidad_exacta_entrenamiento"] is False
    assert len(a15["dummies_excluidas_entrenamiento"]) == 4


# ---------------------------------------------------------------------------
# 4. Series MS/QS/YS
# ---------------------------------------------------------------------------
def test_04_series_ms_qs_ys(sinteticos, resultado_base):
    s = resultado_base.df_series_temporales
    assert len(s) == 423 and list(s.columns) == list(at.COLUMNAS_SERIES_TEMPORALES)
    assert len(at.construir_series_y_stl(sinteticos["panel"], 2022)) == 411
    total = int(sinteticos["panel"]["homicidios_continental"].sum())
    comp = s[s["alcance"] == "completo"]
    for freq, n in (("MS", 180), ("QS", 60), ("YS", 15)):
        bloque = comp[comp["frecuencia"] == freq]
        assert len(bloque) == n and int(bloque["homicidios_continental"].sum()) == total
    assert str(s["poblacion_continental"].dtype) == "int64"
    ms = comp[comp["frecuencia"] == "MS"]
    qs_sum = ms.groupby(["anio", "trimestre"])["tasa_periodo_100k"].sum().to_numpy()
    qs = comp[comp["frecuencia"] == "QS"].sort_values("periodo")["tasa_periodo_100k"].to_numpy()
    assert np.abs(qs - qs_sum).max() <= 1e-9
    ys_sum = ms.groupby("anio")["tasa_periodo_100k"].sum().to_numpy()
    ys = comp[comp["frecuencia"] == "YS"].sort_values("periodo")["tasa_periodo_100k"].to_numpy()
    assert np.abs(ys - ys_sum).max() <= 1e-9
    stl_cols = [c for c in s.columns if c.startswith("stl_")]
    assert s.loc[s["frecuencia"] == "MS", stl_cols].notna().all().all()
    assert s.loc[s["frecuencia"] != "MS", stl_cols].isna().all().all()
    malo = sinteticos["panel"].copy()
    malo.loc[0, "poblacion_continental"] += 1
    with pytest.raises(ValueError, match="constante"):
        at.construir_series_y_stl(malo, 2023)


# ---------------------------------------------------------------------------
# 5. Reconstruccion STL
# ---------------------------------------------------------------------------
def test_05_reconstruccion_stl(resultado_base):
    s = resultado_base.df_series_temporales
    for alcance in ("completo", "entrenamiento"):
        ms = s[(s["alcance"] == alcance) & (s["frecuencia"] == "MS")]
        nivel = ms["stl_nivel_tendencia"] + ms["stl_nivel_estacional"] + ms["stl_nivel_residuo"] - ms["homicidios_continental"]
        logs = ms["stl_log1p_tendencia"] + ms["stl_log1p_estacional"] + ms["stl_log1p_residuo"] - ms["log1p_homicidios"]
        assert nivel.abs().max() <= 1e-9 and logs.abs().max() <= 1e-9
    v = resultado_base.validacion
    assert v.max_error_stl_nivel <= 1e-9 and v.max_error_stl_log1p <= 1e-9


# ---------------------------------------------------------------------------
# 6. Invariancia anti-fuga bit a bit
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("anio_max", [2023, 2022])
def test_06_invariancia_antifuga_bit_a_bit(sinteticos, tmp_path, anio_max):
    homi_m, panel_m = _generar_insumos(post_anio=anio_max)
    ruta_h, ruta_p = _escribir_insumos(tmp_path / "mut", homi_m, panel_m)
    destino = _rutas_salida(tmp_path / "o")
    base = at.ejecutar_pipeline(homi_path=sinteticos["ruta_h"], panel_nacional_path=sinteticos["ruta_p"], anio_max=anio_max, escribir=False, **destino)
    mut = at.ejecutar_pipeline(homi_path=ruta_h, panel_nacional_path=ruta_p, anio_max=anio_max, escribir=False, **destino)
    for nombre in ("df_series_temporales", "df_quiebres_pelt"):
        a, b = getattr(base, nombre), getattr(mut, nombre)
        a_tr = a[a["alcance"] == "entrenamiento"].reset_index(drop=True)
        b_tr = b[b["alcance"] == "entrenamiento"].reset_index(drop=True)
        assert len(a_tr) > 0 and a_tr.equals(b_tr)
        for col in a_tr.columns:
            if a_tr[col].dtype == np.float64:
                assert np.array_equal(a_tr[col].to_numpy().view(np.int64), b_tr[col].to_numpy().view(np.int64))
        assert not a[a["alcance"] == "completo"].reset_index(drop=True).equals(b[b["alcance"] == "completo"].reset_index(drop=True))


# ---------------------------------------------------------------------------
# 7. PELT l2 y casos borde
# ---------------------------------------------------------------------------
def test_07_pelt_l2_y_casos_borde(resultado_base):
    q = resultado_base.df_quiebres_pelt
    s = resultado_base.df_series_temporales
    for alcance, t_sub in (("completo", 180), ("entrenamiento", 168)):
        y = s[(s["alcance"] == alcance) & (s["frecuencia"] == "MS")].sort_values("periodo")["log1p_homicidios"].to_numpy()
        assert len(y) == t_sub
        d = np.diff(y)
        sigma = np.median(np.abs(d - np.median(d))) / (0.6744897501960817 * np.sqrt(2.0))
        fila = q[(q["alcance"] == alcance) & (q["serie"] == "log1p_homicidios") & (q["modelo"] == "l2") & (q["multiplicador_pen"] == 1.0)].iloc[0]
        assert fila["sigma_hat"] == pytest.approx(sigma, rel=1e-12)
        assert fila["pen_base"] == pytest.approx(2.0 * sigma**2 * np.log(t_sub), rel=1e-12)
        assert not fila["sigma_hat_fallback_std"]
    # MAD == 0 pero std(diff) > 0 -> respaldo std
    y = np.zeros(60)
    y[30:] = 5.0
    meta, _ = at._quiebres_modelo(y, "l2")
    assert meta["fallback"] is True
    assert meta["sigma_hat"] == pytest.approx(np.std(np.diff(y), ddof=1) / np.sqrt(2.0))
    assert meta["pen_base"] == pytest.approx(2.0 * meta["sigma_hat"] ** 2 * np.log(60))
    # constante y rampa exacta -> centinela
    for serie in (np.full(60, 3.0), np.arange(60.0)):
        meta, por_mult = at._quiebres_modelo(serie, "l2")
        assert meta["sigma_hat"] == 0.0 and meta["pen_base"] == 0.0
        assert all(v == [] for v in por_mult.values())
    series_borde = _series_constantes(resultado_base)
    catalogo, _ = at.construir_catalogo_hitos(2023)
    qb = at.detectar_quiebres_pelt(series_borde, catalogo, 2023)
    l2 = qb[qb["modelo"] == "l2"]
    assert (l2["orden_quiebre"] == 0).all() and (l2["periodo_quiebre"] == "SIN_QUIEBRE").all()
    assert l2["indice_quiebre"].isna().all() and (l2["n_quiebres_config"] == 0).all()
    assert (l2["hito_inicio_mas_cercano"] == "NINGUNO").all() and not l2["en_hito_activo"].any()
    assert len(qb.drop_duplicates(["alcance", "serie", "modelo", "multiplicador_pen"])) == 24


def _series_constantes(resultado) -> pd.DataFrame:
    s = resultado.df_series_temporales.copy()
    ms = s["frecuencia"] == "MS"
    s.loc[ms, "log1p_homicidios"] = 1.0
    s.loc[ms, "tasa_periodo_100k"] = s.loc[ms].groupby("alcance").cumcount().astype(float) * 0.5
    return s


# ---------------------------------------------------------------------------
# 8. PELT rbf y 24 configuraciones
# ---------------------------------------------------------------------------
def test_08_pelt_rbf_y_24_configuraciones(resultado_base):
    q, s = resultado_base.df_quiebres_pelt, resultado_base.df_series_temporales
    claves = ["alcance", "serie", "modelo", "multiplicador_pen"]
    assert len(q.drop_duplicates(claves)) == 24 and not q.duplicated(claves + ["orden_quiebre"]).any()
    rbf = q[q["modelo"] == "rbf"]
    assert np.isfinite(rbf["gamma_rbf"]).all() and (rbf["gamma_rbf"] > 0).all()
    assert q.loc[q["modelo"] == "l2", "gamma_rbf"].isna().all() and rbf["sigma_hat"].isna().all()
    y = s[(s["alcance"] == "completo") & (s["frecuencia"] == "MS")].sort_values("periodo")["log1p_homicidios"].to_numpy()
    gamma = rpt.Pelt(model="rbf", min_size=6, jump=1).fit(y).cost.gamma
    leido = rbf[(rbf["alcance"] == "completo") & (rbf["serie"] == "log1p_homicidios")]["gamma_rbf"].iloc[0]
    assert leido == pytest.approx(gamma, rel=1e-12)
    assert np.allclose(rbf["pen_base"], np.log(rbf["alcance"].map({"completo": 180, "entrenamiento": 168}).astype(float)), rtol=1e-12)
    for alcance, t_sub in (("completo", 180), ("entrenamiento", 168)):
        ev = q[(q["alcance"] == alcance) & (q["orden_quiebre"] > 0)]["indice_quiebre"].astype("int64")
        assert ((ev >= 6) & (ev <= t_sub - 6)).all() and (ev != t_sub).all()
    cero = q[q["n_quiebres_config"] == 0]
    assert (cero["orden_quiebre"] == 0).all() and (q[q["orden_quiebre"] == 0]["n_quiebres_config"] == 0).all()
    # serie constante: rbf no falla y deja gamma finito
    meta, _ = at._quiebres_modelo(np.full(60, 2.0), "rbf")
    assert np.isfinite(meta["gamma"])


# ---------------------------------------------------------------------------
# 9. Cruce PELT x hitos
# ---------------------------------------------------------------------------
def test_09_cruce_pelt_hitos_y_desempates(sinteticos, monkeypatch):
    idx = {p: i for i, p in enumerate(PERIODOS_PANEL)}
    catalogo, _ = at.construir_catalogo_hitos(2020)
    series = at.construir_series_y_stl(sinteticos["panel"], 2020)
    llamadas: list[int] = []

    def falso(y_sub, modelo):
        llamadas.append(len(y_sub))
        ks = [130, 156, 168] if len(y_sub) == 180 else [130]
        meta = {"sigma_hat": 1.0, "fallback": False, "gamma": 1.0, "pen_base": 1.0}
        return meta, {m: list(ks) for m in at.MULTIPLICADORES_PELT}

    monkeypatch.setattr(at, "_quiebres_modelo", falso)
    q = at.detectar_quiebres_pelt(series, catalogo, 2020)
    base = q[(q["alcance"] == "completo") & (q["modelo"] == "l2") & (q["serie"] == "log1p_homicidios") & (q["multiplicador_pen"] == 1.0)].set_index("indice_quiebre")
    # k=130: inicio 2021-02 (133) a 3 meses -> CRISIS_CARCELARIA, distancia -3, sin dummy activa
    assert base.loc[130, "hito_inicio_mas_cercano"] == "CRISIS_CARCELARIA" and base.loc[130, "distancia_meses"] == -3
    assert not base.loc[130, "en_hito_activo"]
    # k=156: equidistante entre 2022-11 (154) y 2023-03 (158): gana el inicio mas temprano (+2); crisis activa
    assert idx["2022-11"] == 154 and idx["2023-03"] == 158
    assert base.loc[156, "hito_inicio_mas_cercano"] == "ESTADO_EXCEPCION_SEGURIDAD" and base.loc[156, "distancia_meses"] == 2
    assert base.loc[156, "en_hito_activo"]
    # k=168 (2024-01): empate de distancia 0 entre estado (3) y conflicto (4) -> orden canonico 3
    assert base.loc[168, "hito_inicio_mas_cercano"] == "ESTADO_EXCEPCION_SEGURIDAD" and base.loc[168, "distancia_meses"] == 0
    # sin candidato -> NINGUNO / NA
    assert q.loc[q["distancia_meses"].isna() & (q["orden_quiebre"] > 0), "hito_inicio_mas_cercano"].eq("NINGUNO").all()
    assert q["distancia_meses"].dropna().abs().le(3).all()
    # entrenamiento (T_sub = 132): el inicio 2021-02 (133) queda excluido
    tr = q[(q["alcance"] == "entrenamiento") & (q["orden_quiebre"] > 0)]
    assert len(tr) > 0 and (tr["hito_inicio_mas_cercano"] == "NINGUNO").all() and tr["distancia_meses"].isna().all()
    assert 132 in llamadas or 180 in llamadas


# ---------------------------------------------------------------------------
# 10. Reporte Markdown
# ---------------------------------------------------------------------------
def test_10_reporte_markdown(resultado_base):
    texto = resultado_base.reporte_markdown
    assert "alerta_quiebre_ssc_2010" in texto and "REESS/IESS" in texto
    assert "efecto escalera" in texto.lower()
    assert "2010-01..2010-06" in texto and "2023-08..2023-12" in texto and "2024-08..2024-12" in texto
    assert "\r" not in texto and not re.search(r"\d{2}:\d{2}:\d{2}", texto) and "C:\\" not in texto
    comp = resultado_base.df_composicion_temporal
    cat0 = comp.loc[comp["variable"] == "tipo_arma", "categoria"].iloc[0]
    alterado = comp.assign(categoria=comp["categoria"].replace({cat0: "X|Y"}))
    v = resultado_base.validacion
    seccion = at._renderizar_seccion_temporal(
        resultado_base.df_catalogo_hitos, resultado_base.df_series_temporales, resultado_base.df_quiebres_pelt,
        alterado, resultado_base.matriz_dia_hora, v,
    )
    assert "X\\|Y" in seccion and "X|Y" not in seccion


# ---------------------------------------------------------------------------
# 11. Composicion temporal
# ---------------------------------------------------------------------------
def test_11_composicion_temporal(sinteticos):
    homi = sinteticos["homi"].copy()
    n = len(homi)
    valores = ["A", "B", "C", "D", "E", "F", "OTROS", "SD", None, "   "]
    homi["tipo_arma"] = pd.Categorical([valores[i % len(valores)] for i in range(n)])
    vacio = homi["fecha_hecho"].dt.strftime("%Y-%m") == "2015-03"
    homi = homi[~vacio].reset_index(drop=True)
    comp = at.construir_composicion_temporal(homi)
    ta = comp[comp["variable"] == "tipo_arma"]
    assert set(ta["categoria"]) == {"A", "B", "C", "D", "E", "F", "OTROS", "SD", "SIN_DATO"}
    for freq, n_per in (("MS", 180), ("YS", 15)):
        b = ta[ta["frecuencia"] == freq]
        assert len(b) == n_per * 9 and int(b["homicidios"].sum()) == len(homi)
    marzo = ta[(ta["frecuencia"] == "MS") & (ta["periodo"] == "2015-03")]
    assert (marzo["homicidios"] == 0).all() and (marzo["total_periodo"] == 0).all() and (marzo["porcentaje"] == 0.0).all()
    sumas = ta[ta["frecuencia"] == "MS"].groupby("periodo")["porcentaje"].sum()
    assert (sumas.drop("2015-03") - 100.0).abs().max() <= 1e-9
    assert (comp["homicidios"] >= 0).all()
    fig = figs._figura_composicion(comp, 5)
    etiquetas = fig.axes[0].get_legend_handles_labels()[1]
    assert len(etiquetas) == 6 and "OTRAS_CATEGORIAS" in etiquetas and len(set(etiquetas)) == 6


# ---------------------------------------------------------------------------
# 12. Perfil 7x24
# ---------------------------------------------------------------------------
def test_12_perfil_dia_hora():
    df = pd.DataFrame(
        {
            "dia_semana": pd.Categorical(["LUNES", " MARTES ", "DOMINGO", "LUNES", "LUNES", "LUNES", "LUNES", "LUNES", "LUNES", "FOO", "FOO", "SABADO"]),
            "hora_aproximada": [0.0, 13.5, 23.99, np.nan, -0.1, 24.0, 25.5, np.inf, -np.inf, 5.0, np.nan, 7.2],
            "AUX_HORA_SISTEMA": pd.array([0, 13, 23, 1, 1, 1, 1, 1, 1, 5, 5, 7], dtype="Int64"),
        }
    )
    matriz, aud = at.construir_perfil_dia_hora(df)
    assert list(matriz.index) == list(DIAS) and list(matriz.columns) == list(range(24))
    assert matriz.loc["LUNES", 0] == 1 and matriz.loc["MARTES", 13] == 1
    assert matriz.loc["DOMINGO", 23] == 1 and matriz.loc["SABADO", 7] == 1
    assert aud.n_total_homi == 12 and aud.n_incluidos_heatmap == 4 and aud.n_excluidos_heatmap == 8
    assert aud.n_incluidos_heatmap + aud.n_excluidos_heatmap == aud.n_total_homi
    assert int(matriz.to_numpy().sum()) == aud.n_incluidos_heatmap
    assert aud.n_hora_valida == 5  # 4 incluidos + (FOO, 5.0) con hora valida


# ---------------------------------------------------------------------------
# 13. Diagnostico AUX_HORA_SISTEMA
# ---------------------------------------------------------------------------
def test_13_diagnostico_aux_hora_sistema():
    df = pd.DataFrame(
        {
            "dia_semana": ["LUNES"] * 9,
            "hora_aproximada": [10.2, 10.7, 10.0, 10.0, 10.0, 10.0, 0.5, 1.2, np.nan],
            "AUX_HORA_SISTEMA": pd.array([10, 11, pd.NA, -1, 24, 99, 23, 23, 3], dtype="Int64"),
        }
    )
    _, a = at.construir_perfil_dia_hora(df)
    assert a.n_hora_valida == 8 and a.n_aux_nulo == 1 and a.n_aux_fuera_rango == 3 and a.n_aux_en_rango == 4
    assert a.n_aux_en_rango + a.n_aux_fuera_rango + a.n_aux_nulo == a.n_hora_valida
    # discrepancias solo sobre en_rango: (10,10)=0 ; (10,11)=1 ; (0 vs 23)=circ 1 ; (1 vs 23)=circ 2
    assert a.n_discrepancias_exactas == 3
    assert a.n_discrepancias_circulares_gt_1h == 1


# ---------------------------------------------------------------------------
# 14. Composicion 6B.4
# ---------------------------------------------------------------------------
def test_14_seccion_componible_nivel_base(resultado_base):
    texto = at.renderizar_seccion_temporal(resultado_base, nivel_base=3)
    encabezados = [l for l in texto.splitlines() if l.startswith("#")]
    assert texto.startswith("### 1.") and encabezados
    assert not any(re.match(r"#{1,2} ", l) for l in encabezados)
    assert sum(1 for l in encabezados if l.startswith("### ")) == 6
    for malo in (0, 5, True, "2", 2.0):
        with pytest.raises(ValueError):
            at.renderizar_seccion_temporal(resultado_base, nivel_base=malo)  # type: ignore[arg-type]
    assert at.renderizar_seccion_temporal(resultado_base).startswith("## 1.")


# ---------------------------------------------------------------------------
# 15. Staging en dos fases
# ---------------------------------------------------------------------------
def test_15_staging_y_no_sobrescritura(sinteticos, corrida_escrita, resultado_base, tmp_path, monkeypatch):
    antes = _huellas(corrida_escrita)
    homi_m, panel_m = sinteticos["homi"].iloc[1:].reset_index(drop=True), sinteticos["panel"]
    ruta_h, ruta_p = _escribir_insumos(tmp_path / "in", homi_m, panel_m)
    with pytest.raises(ValueError):
        at.ejecutar_pipeline(homi_path=ruta_h, panel_nacional_path=ruta_p, escribir=True, **_rutas_salida(corrida_escrita))
    assert _huellas(corrida_escrita) == antes

    def figuras_falsas(*args, figures_dir, **kwargs):
        pares = []
        for nombre in at.FIGURAS_TEMPORALES_6B:
            destino = Path(figures_dir) / nombre
            temporal = at.ruta_temporal_hermana(destino)
            temporal.write_bytes(PNG_MAGIC)
            pares.append((temporal, destino))
        return tuple(pares)

    monkeypatch.setattr(at, "generar_figuras_temporales", lambda *a, **k: figuras_falsas(figures_dir=a[6], **k))
    real_replace = os.replace
    contador = {"n": 0}

    def replace_bloqueado(src, dst):
        contador["n"] += 1
        if contador["n"] == 3:
            raise PermissionError("bloqueado por prueba")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", replace_bloqueado)
    destino = _rutas_salida(tmp_path / "bloqueo")
    with pytest.raises(PermissionError, match="bloqueado"):
        at._escribir_artefactos(resultado_base, **destino)
    residuos = [p for carpeta in (tmp_path / "bloqueo").rglob("*") for p in [carpeta] if ".tmp." in p.name]
    assert residuos == []


# ---------------------------------------------------------------------------
# 16. Figuras y escribir=False
# ---------------------------------------------------------------------------
def test_16_figuras_y_escribir_false(sinteticos, corrida_escrita, resultado_base, tmp_path):
    assert not (sinteticos["base"] / "sin_escribir").exists()
    figuras = sorted(p.name for p in (corrida_escrita / "figuras").iterdir())
    assert figuras == sorted(at.FIGURAS_TEMPORALES_6B)
    for p in (corrida_escrita / "figuras").iterdir():
        contenido = p.read_bytes()
        assert contenido.startswith(PNG_MAGIC) and len(contenido) > 5_000
    # serie constante: filas centinela no rompen las figuras
    series = _series_constantes(resultado_base)
    catalogo, _ = at.construir_catalogo_hitos(2023)
    quiebres = at.detectar_quiebres_pelt(series, catalogo, 2023)
    (tmp_path / "figs").mkdir()
    pares = figs.generar_figuras_temporales(
        catalogo, series, quiebres, resultado_base.df_composicion_temporal, resultado_base.matriz_dia_hora,
        resultado_base.validacion, tmp_path / "figs",
    )
    assert len(pares) == 6
    for temporal, destino in pares:
        assert temporal.read_bytes().startswith(PNG_MAGIC) and destino.name in at.FIGURAS_TEMPORALES_6B
        temporal.unlink()


# ---------------------------------------------------------------------------
# 17. Determinismo SHA-256 y CLI plano
# ---------------------------------------------------------------------------
def test_17_determinismo_y_corrida_espejo(sinteticos, corrida_escrita, tmp_path):
    reporte = corrida_escrita / "reportes" / "analisis_temporal.md"
    sha1 = _sha(reporte)
    base2 = tmp_path / "segunda"
    assert at.main(_cli_args(sinteticos["ruta_h"], sinteticos["ruta_p"], base2)) == 0
    assert _sha(base2 / "reportes" / "analisis_temporal.md") == sha1
    texto = reporte.read_text(encoding="utf-8")
    assert "C:\\Users" not in texto and "\r" not in texto
    assert sorted(p.name for p in (corrida_escrita / "parquets").iterdir()) == sorted(
        [at.ARCHIVO_CATALOGO_HITOS, at.ARCHIVO_SERIES_TEMPORALES, at.ARCHIVO_QUIEBRES_PELT, at.ARCHIVO_COMPOSICION_TEMPORAL]
    )
    for nombre in (at.ARCHIVO_CATALOGO_HITOS, at.ARCHIVO_SERIES_TEMPORALES, at.ARCHIVO_QUIEBRES_PELT, at.ARCHIVO_COMPOSICION_TEMPORAL):
        pd.testing.assert_frame_equal(
            pd.read_parquet(corrida_escrita / "parquets" / nombre), pd.read_parquet(base2 / "parquets" / nombre), check_exact=True
        )
    antes = _huellas(corrida_escrita)
    espejo = tmp_path / "espejo"
    assert at.main(_cli_args(sinteticos["ruta_h"], sinteticos["ruta_p"], espejo, anio=2022)) == 0
    assert len(pd.read_parquet(espejo / "parquets" / at.ARCHIVO_SERIES_TEMPORALES)) == 411
    assert _huellas(corrida_escrita) == antes
    assert len(pd.read_parquet(corrida_escrita / "parquets" / at.ARCHIVO_SERIES_TEMPORALES)) == 423


# ---------------------------------------------------------------------------
# 18. Errores CLI
# ---------------------------------------------------------------------------
def test_18_errores_cli(sinteticos, tmp_path, capsys):
    base = tmp_path / "cli"
    inexistente = tmp_path / "no_existe.parquet"
    args = _cli_args(inexistente, sinteticos["ruta_p"], base)
    assert at.main(args) == 1
    err = capsys.readouterr().err
    assert "[ERROR]" in err and err.isascii()
    for valor in ("2030", "2010", "abc"):
        assert at.main(_cli_args(sinteticos["ruta_h"], sinteticos["ruta_p"], base, anio=valor)) == 1  # type: ignore[arg-type]
        assert capsys.readouterr().err.isascii()
    # 2022 sin rutas separadas: rechazo sin escribir
    assert at.main(["--homi-path", str(sinteticos["ruta_h"]), "--panel-nacional-path", str(sinteticos["ruta_p"]), "--anio-max", "2022"]) == 1
    assert "canonicas" in capsys.readouterr().err
    assert not base.exists()


# ---------------------------------------------------------------------------
# Integracion de solo lectura sobre insumos reales
# ---------------------------------------------------------------------------
def test_integracion_insumos_reales_solo_lectura(tmp_path):
    if not (SALIDA_PARQUET_FINAL.is_file() and SALIDA_PANEL_NACIONAL_FASE6A.is_file()):
        pytest.skip("Insumos reales no disponibles.")
    huellas = (_sha(SALIDA_PARQUET_FINAL), _sha(SALIDA_PANEL_NACIONAL_FASE6A))
    destino = _rutas_salida(tmp_path / "real")
    r = at.ejecutar_pipeline(anio_max=2023, escribir=True, **destino)
    assert r.validacion.total_homicidios == 38_565
    for freq in ("MS", "QS", "YS"):
        s = r.df_series_temporales
        assert int(s[(s["alcance"] == "completo") & (s["frecuencia"] == freq)]["homicidios_continental"].sum()) == 38_565
    for freq in ("MS", "YS"):
        c = r.df_composicion_temporal
        for variable in at.VARIABLES_COMPOSICION:
            assert int(c[(c["frecuencia"] == freq) & (c["variable"] == variable)]["homicidios"].sum()) == 38_565
    assert len(r.df_catalogo_hitos) == 180 and len(r.df_series_temporales) == 423
    assert len(r.df_quiebres_pelt.drop_duplicates(["alcance", "serie", "modelo", "multiplicador_pen"])) == 24
    a = r.validacion.auditoria_horaria
    assert a.n_incluidos_heatmap + a.n_excluidos_heatmap == 38_565
    assert a.n_aux_en_rango + a.n_aux_fuera_rango + a.n_aux_nulo == a.n_hora_valida
    figuras = list(Path(destino["figures_dir"]).glob("*.png"))
    assert len(figuras) == 6 and all(p.read_bytes().startswith(PNG_MAGIC) for p in figuras)
    sha = _sha(Path(destino["report_path"]))
    at.ejecutar_pipeline(anio_max=2023, escribir=True, **destino)
    assert _sha(Path(destino["report_path"])) == sha
    assert huellas == (_sha(SALIDA_PARQUET_FINAL), _sha(SALIDA_PANEL_NACIONAL_FASE6A))
