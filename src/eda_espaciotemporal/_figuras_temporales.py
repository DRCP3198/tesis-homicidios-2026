"""Figuras estaticas (300 DPI) del modulo 6B.1 con Matplotlib orientado a objetos.

Usa unicamente `Figure` + `FigureCanvasAgg` dentro de `rc_context`: sin `seaborn`, sin
`pyplot` y sin estado global de backend. El import de `analisis_temporal` es solo para
anotaciones (`TYPE_CHECKING`) y evita el ciclo de importacion.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd
from matplotlib import rc_context
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from src.eda_espaciotemporal._utilidades_fase6b import (
    calcular_consenso_quiebres,
    ruta_temporal_hermana,
)

if TYPE_CHECKING:
    from src.eda_espaciotemporal.analisis_temporal import ResumenValidacionTemporal

NOMBRES_FIGURAS_TEMPORALES: tuple[str, ...] = (
    "eda_6b_series_multirresolucion.png",
    "eda_6b_stl_comparativo.png",
    "eda_6b_quiebres_pelt_principal.png",
    "eda_6b_pelt_sensibilidad_alcance.png",
    "eda_6b_composicion_temporal.png",
    "eda_6b_heatmap_dia_hora.png",
)

_HITOS: tuple[tuple[str, str, str], ...] = (
    ("hito_covid_confinamiento", "COVID-19", "#d95f02"),
    ("hito_crisis_carcelaria", "Crisis carcelaria", "#7570b3"),
    ("hito_estado_excepcion_seguridad", "Estado de excepci\u00f3n", "#e7298a"),
    ("hito_conflicto_armado_interno", "Conflicto armado interno", "#66a61e"),
)
_RC = {
    "font.size": 8,
    "axes.titlesize": 9,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "legend.fontsize": 7,
    "figure.dpi": 100,
}
_MIN_SIZE = 6
_VENTANA_HITOS = 3


def _ms(df_series: pd.DataFrame, alcance: str) -> pd.DataFrame:
    sel = df_series[(df_series["alcance"] == alcance) & (df_series["frecuencia"] == "MS")]
    return sel.sort_values("periodo", kind="mergesort").reset_index(drop=True)


def _corte(df_series: pd.DataFrame) -> tuple[int, pd.Timestamp]:
    anio = int(df_series.loc[df_series["alcance"] == "entrenamiento", "anio_max_alcance"].iloc[0])
    return anio, pd.Timestamp(year=anio + 1, month=1, day=1)


def _fin_mes(ts: pd.Timestamp) -> pd.Timestamp:
    return ts + pd.DateOffset(months=1)


def _corridas(valores: np.ndarray) -> list[tuple[int, int]]:
    corridas: list[tuple[int, int]] = []
    inicio = None
    for i, v in enumerate(valores):
        if v == 1 and inicio is None:
            inicio = i
        if v != 1 and inicio is not None:
            corridas.append((inicio, i - 1))
            inicio = None
    if inicio is not None:
        corridas.append((inicio, len(valores) - 1))
    return corridas


def _sombrear_hitos(ax, catalogo: pd.DataFrame, fechas: pd.Series, *, alpha: float = 0.15) -> None:
    for col, _, color in _HITOS:
        for ini, fin in _corridas(catalogo[col].to_numpy()):
            ax.axvspan(fechas.iloc[ini], _fin_mes(fechas.iloc[fin]), color=color, alpha=alpha, lw=0)


def _parches_hitos() -> list[Patch]:
    return [Patch(facecolor=c, alpha=0.3, label=n) for _, n, c in _HITOS]


def _nueva(nrows: int, ncols: int, figsize: tuple[float, float]):
    fig = Figure(figsize=figsize, layout="constrained")
    FigureCanvasAgg(fig)
    axes = fig.subplots(nrows, ncols, squeeze=False)
    return fig, axes


def _guardar(fig: Figure, destino: Path) -> tuple[Path, Path]:
    temporal = ruta_temporal_hermana(destino)
    try:
        fig.savefig(temporal, dpi=300, format="png", metadata={"Software": None})
    except BaseException:
        temporal.unlink(missing_ok=True)
        raise
    return temporal, destino


def _figura_series(catalogo, series, corte) -> Figure:
    fig, axes = _nueva(3, 1, (10, 9))
    fechas = _ms(series, "completo")["fecha_inicio"]
    for ax, freq, titulo in zip(axes[:, 0], ("MS", "QS", "YS"), ("Mensual (MS)", "Trimestral (QS)", "Anual (YS)")):
        bloque = series[(series["alcance"] == "completo") & (series["frecuencia"] == freq)]
        bloque = bloque.sort_values("periodo", kind="mergesort")
        ax.plot(bloque["fecha_inicio"], bloque["homicidios_continental"], color="#1f4e79", lw=1.2, label="Homicidios")
        ax.set_ylabel("Homicidios", color="#1f4e79")
        ax2 = ax.twinx()
        ax2.plot(bloque["fecha_inicio"], bloque["tasa_periodo_100k"], color="#c0392b", lw=1.0, ls="--", label="Tasa por 100k")
        ax2.set_ylabel("Tasa por 100k", color="#c0392b")
        ax2.grid(False)
        _sombrear_hitos(ax, catalogo, fechas)
        ax.axvline(corte, color="black", lw=1.0, ls=":")
        ax.set_title(f"Serie {titulo} (completo)")
    axes[0, 0].legend(handles=_parches_hitos(), loc="upper left", ncols=2)
    fig.suptitle("Series multirresoluci\u00f3n: homicidios continentales y tasa (l\u00ednea punteada = corte anio_max)")
    return fig


def _figura_stl(series) -> Figure:
    fig, axes = _nueva(4, 2, (11, 11))
    nombres = (
        ("Observada", "homicidios_continental", "log1p_homicidios"),
        ("Tendencia", "stl_nivel_tendencia", "stl_log1p_tendencia"),
        ("Estacionalidad", "stl_nivel_estacional", "stl_log1p_estacional"),
        ("Residuo", "stl_nivel_residuo", "stl_log1p_residuo"),
    )
    completo, entren = _ms(series, "completo"), _ms(series, "entrenamiento")
    for i, (titulo, col_n, col_l) in enumerate(nombres):
        for j, (col, escala) in enumerate(((col_n, "Niveles"), (col_l, "log1p(y)"))):
            ax = axes[i, j]
            ax.plot(completo["fecha_inicio"], completo[col], color="#1f4e79", lw=1.1, label="completo")
            ax.plot(entren["fecha_inicio"], entren[col], color="#e67e22", lw=1.1, ls="--", label="entrenamiento")
            ax.set_title(f"{titulo} - {escala}")
    axes[0, 0].legend(loc="upper left")
    fig.suptitle("Descomposici\u00f3n STL (period=12, seasonal=7, robust): niveles vs log1p")
    return fig


def _figura_quiebres_principal(catalogo, series, quiebres, corte) -> Figure:
    fig, axes = _nueva(2, 1, (10, 7))
    ms = _ms(series, "completo")
    fechas = ms["fecha_inicio"]
    q = quiebres[
        (quiebres["alcance"] == "completo")
        & (quiebres["multiplicador_pen"] == 1.0)
        & (quiebres["orden_quiebre"] > 0)
    ]
    paneles = (
        ("log1p_homicidios", "log1p_homicidios", "log1p(homicidios)"),
        ("tasa_mensual_no_anualizada_100k", "tasa_periodo_100k", "Tasa mensual por 100k"),
    )
    estilos = {"l2": ("#c0392b", "--"), "rbf": ("#16a085", ":")}
    for ax, (serie, col, etiqueta) in zip(axes[:, 0], paneles):
        ax.plot(fechas, ms[col], color="#1f4e79", lw=1.1)
        _sombrear_hitos(ax, catalogo, fechas)
        for modelo, (color, estilo) in estilos.items():
            ks = q.loc[(q["serie"] == serie) & (q["modelo"] == modelo), "indice_quiebre"].astype("int64")
            for n, k in enumerate(ks):
                ax.axvline(fechas.iloc[k], color=color, ls=estilo, lw=1.3, label=f"PELT {modelo} 1.0x" if n == 0 else None)
        ax.axvline(corte, color="black", lw=1.0, ls="-.", label="corte anio_max")
        ax.set_ylabel(etiqueta)
        ax.legend(loc="upper left", ncols=3)
    fig.suptitle("Quiebres PELT principales (multiplicador 1.0x, alcance completo)")
    return fig


def _figura_sensibilidad(catalogo, series, quiebres) -> Figure:
    fig, axes = _nueva(1, 1, (12, 9))
    ax = axes[0, 0]
    fechas = _ms(series, "completo")["fecha_inicio"]
    t_train = len(_ms(series, "entrenamiento"))
    n = len(fechas)
    claves = ["alcance", "serie", "modelo", "multiplicador_pen"]
    configs = quiebres.drop_duplicates(claves)[claves].itertuples(index=False)
    configs = list(configs)
    # inicios de episodio 0 -> 1
    inicios = []
    for col, _, _ in _HITOS:
        for ini, _ in _corridas(catalogo[col].to_numpy()):
            inicios.append(ini)
    for ini in sorted(set(inicios)):
        a, b = max(ini - _VENTANA_HITOS, 0), min(ini + _VENTANA_HITOS, n - 1)
        ax.axvspan(fechas.iloc[a], _fin_mes(fechas.iloc[b]), color="#f1c40f", alpha=0.18, lw=0)
    ax.axvspan(fechas.iloc[0], _fin_mes(fechas.iloc[_MIN_SIZE - 1]), color="gray", alpha=0.3, lw=0)
    ax.axvspan(fechas.iloc[n - 5], _fin_mes(fechas.iloc[n - 1]), color="gray", alpha=0.3, lw=0)
    ax.axvspan(fechas.iloc[t_train - 5], _fin_mes(fechas.iloc[t_train - 1]), facecolor="none", edgecolor="gray", hatch="///", lw=0)

    idx_principal = {
        alc: {
            f"{'log1p' if s.startswith('log1p') else 'tasa'}/{m}": sorted(
                g.loc[g["orden_quiebre"] > 0, "indice_quiebre"].astype("int64").tolist()
            )
            for (s, m), g in quiebres[(quiebres["alcance"] == alc) & (quiebres["multiplicador_pen"] == 1.0)].groupby(["serie", "modelo"])
        }
        for alc in ("completo", "entrenamiento")
    }
    anclas = {alc: [a for a, _ in calcular_consenso_quiebres(idx, 1)] for alc, idx in idx_principal.items()}
    etiquetas = []
    for y, (alc, serie, modelo, mult) in enumerate(configs):
        etiquetas.append(f"{alc[:5]}|{'log1p' if serie.startswith('log1p') else 'tasa'}|{modelo}|{mult:.1f}x")
        g = quiebres[
            (quiebres["alcance"] == alc) & (quiebres["serie"] == serie)
            & (quiebres["modelo"] == modelo) & (quiebres["multiplicador_pen"] == mult)
            & (quiebres["orden_quiebre"] > 0)
        ]
        if g.empty:
            ax.text(fechas.iloc[n // 2], y, "SIN_QUIEBRE", ha="center", va="center", fontsize=6, color="gray")
            continue
        for k in g["indice_quiebre"].astype("int64"):
            destacado = mult == 1.0 and any(a <= k <= a + 1 for a in anclas[alc])
            ax.scatter(
                fechas.iloc[k], y, s=28, color="#c0392b" if modelo == "l2" else "#16a085",
                edgecolor="black" if destacado else "none", linewidths=1.4, zorder=3,
            )
    ax.set_yticks(range(len(configs)))
    ax.set_yticklabels(etiquetas, fontsize=6)
    ax.invert_yaxis()
    ax.set_title("Sensibilidad PELT: 24 configuraciones (borde negro = consenso 1.0x \u00b11 mes)")
    ax.legend(
        handles=[
            Patch(facecolor="#f1c40f", alpha=0.3, label="\u00b13 meses de inicio de episodio"),
            Patch(facecolor="gray", alpha=0.4, label="punto ciego inicial/terminal (min_size=6)"),
            Patch(facecolor="none", edgecolor="gray", hatch="///", label="punto ciego terminal (entrenamiento)"),
        ],
        loc="lower left",
    )
    return fig


def _figura_composicion(comp: pd.DataFrame, top_k: int) -> Figure:
    fig, axes = _nueva(2, 2, (12, 8))
    ys = comp[comp["frecuencia"] == "YS"]
    for ax, variable in zip(axes.ravel(), ("tipo_arma", "zona_tipo", "lugar_especifico", "tipo_delito")):
        sub = ys[ys["variable"] == variable]
        tabla = sub.pivot_table(index="anio", columns="categoria", values="homicidios", aggfunc="sum", fill_value=0)
        totales = tabla.sum(axis=0).reset_index()
        totales.columns = ["categoria", "homicidios"]
        orden = totales.sort_values(["homicidios", "categoria"], ascending=[False, True], kind="mergesort")["categoria"].tolist()
        if len(orden) > top_k:
            top = orden[:top_k]
            resto = [c for c in orden if c not in top]
            tabla = tabla[top].assign(OTRAS_CATEGORIAS=tabla[resto].sum(axis=1))
            orden = top + ["OTRAS_CATEGORIAS"]
        tabla = tabla[orden]
        suma = tabla.sum(axis=1).replace(0, np.nan)
        pct = tabla.div(suma, axis=0).fillna(0.0) * 100.0
        base = np.zeros(len(pct))
        for cat in orden:
            ax.bar(pct.index.astype(str), pct[cat].to_numpy(), bottom=base, label=str(cat))
            base = base + pct[cat].to_numpy()
        ax.set_title(variable)
        ax.set_ylim(0, 100)
        ax.set_ylabel("% de homicidios")
        ax.tick_params(axis="x", rotation=90)
        ax.legend(fontsize=6, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    fig.suptitle("Composici\u00f3n anual (YS) al 100%: Top-5 por variable")
    return fig


def _figura_heatmap(matriz: pd.DataFrame, validacion) -> Figure:
    fig, axes = _nueva(1, 1, (11, 5))
    ax = axes[0, 0]
    im = ax.imshow(matriz.to_numpy(dtype=float), aspect="auto", cmap="viridis")
    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}" for h in range(24)])
    ax.set_yticks(range(7))
    ax.set_yticklabels(list(matriz.index))
    ax.grid(False)
    ax.set_xlabel("Hora aproximada (0-23)")
    a = validacion.auditoria_horaria
    ax.set_title(
        f"Incluidos: {a.n_incluidos_heatmap} | Excluidos: {a.n_excluidos_heatmap} de {a.n_total_homi} "
        f"(AUX_HORA_SISTEMA fuera de rango: {a.n_aux_fuera_rango})"
    )
    fig.colorbar(im, ax=ax, label="Homicidios")
    fig.suptitle("Perfil semanal/circadiano 7 x 24 (2010-2024)")
    return fig


def generar_figuras_temporales(
    df_catalogo_hitos: pd.DataFrame,
    df_series_temporales: pd.DataFrame,
    df_quiebres_pelt: pd.DataFrame,
    df_composicion_temporal: pd.DataFrame,
    matriz_dia_hora: pd.DataFrame,
    validacion: "ResumenValidacionTemporal",
    figures_dir: Path,
    *,
    top_k: int = 5,
) -> tuple[tuple[Path, Path], ...]:
    """Genera las 6 figuras en temporales hermanos y devuelve `(temporal, destino)`."""
    figures_dir = Path(figures_dir)
    _, corte = _corte(df_series_temporales)
    pares: list[tuple[Path, Path]] = []
    try:
        with rc_context(_RC):
            constructores = (
                lambda: _figura_series(df_catalogo_hitos, df_series_temporales, corte),
                lambda: _figura_stl(df_series_temporales),
                lambda: _figura_quiebres_principal(df_catalogo_hitos, df_series_temporales, df_quiebres_pelt, corte),
                lambda: _figura_sensibilidad(df_catalogo_hitos, df_series_temporales, df_quiebres_pelt),
                lambda: _figura_composicion(df_composicion_temporal, top_k),
                lambda: _figura_heatmap(matriz_dia_hora, validacion),
            )
            for nombre, construir in zip(NOMBRES_FIGURAS_TEMPORALES, constructores):
                fig = construir()
                pares.append(_guardar(fig, figures_dir / nombre))
    except BaseException:
        for temporal, _ in pares:
            temporal.unlink(missing_ok=True)
        raise
    return tuple(pares)
