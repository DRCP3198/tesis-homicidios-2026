r"""
mapa_diagnostico.py — Generación del mapa diagnóstico de validación continental (Paso 5.6).

Corresponde a la Fase R 12 (líneas 522-557) del script original:
    Mapa_Provincias <- Mapa_Completo %>%
      filter(DPA_DESPRO != "GALAPAGOS") %>%
      group_by(DPA_DESPRO) %>%
      summarize(.groups = "drop")

    ggplot() +
      geom_sf(data = Mapa_Provincias, fill = "gray96", color = "black", size = 0.4) +
      geom_jitter(data = test_mapa, aes(geometry = geometry),
                  stat = "sf_coordinates", alpha = 0.4, color = "darkred", size = 0.8) +
      theme_minimal() +
      labs(title = "Distribución Geográfica de Homicidios en Ecuador", ...)

Objetivo en Python (Paso 5.6):
    Generar de forma 100% desatendida (sin abrir ventanas interactivas que bloqueen la
    ejecución automatizada) una figura cartográfica en alta resolución (`dpi=300`) lista para tesis:
      • Capa base cantonal: polígonos continentales en gris neutro claro (`#E0E0E0`)
        con bordes internos blancos delgados (`edgecolor="white"`).
      • Capa de referencia provincial: contornos provinciales disueltos (`dissolve`)
        en gris grafito (`#616161`) para facilitar la lectura territorial.
      • Capa de eventos: puntos georreferenciados en rojo carmesí con transparencia
        controlada (`alpha`), tamaño fino (`markersize`) y micro-desplazamiento
        determinista (`jitter` con semilla fija) para mitigar el solapamiento visual (*overplotting*)
        de eventos ocurridos en una misma intersección vial o centroide urbano.
      • Salida física: `reports/figuras/mapa_diagnostico_continental.png` a `300 DPI`.

En palabras simples:
    Es la verificación visual final del pipeline espacial. Si hubiera quedado alguna
    coordenada invertida o con el punto decimal mal ubicado, aparecerían puntos fuera
    del continente o sobre el océano. Comprobar visualmente que los 38,565 eventos se
    ajustan a la silueta cantonal y provincial del Ecuador confirma la validez de la Fase 4.
"""
from pathlib import Path

# ── Configuración de renderizado sin interfaz gráfica (Headless Backend) ──
# `matplotlib.use("Agg")` selecciona el motor de rasterización en C++ "Anti-Grain Geometry"
# ANTES de importar `matplotlib.pyplot`.
# ¿Por qué debe ejecutarse antes de `import matplotlib.pyplot as plt`?
#   Al importar `pyplot`, Matplotlib intenta conectarse al servidor de ventanas del sistema
#   operativo (`TkAgg` o `QtAgg`). En ejecuciones automatizadas, pruebas con `pytest` o
#   terminales remotas, abrir ventanas gráficas puede congelar el proceso esperando clic del usuario.
#   Con `"Agg"`, todo el dibujo ocurre en un búfer de memoria RAM y se exporta directo a `.png`.
import matplotlib

matplotlib.use("Agg")

# Nota sobre el comentario `# noqa: E402`:
#   Los analizadores de estilo (linters como `ruff` o `flake8`) avisan con el código `E402`
#   cuando un `import` aparece después de una instrucción ejecutable (`matplotlib.use("Agg")`).
#   `# noqa: E402` documenta que este orden es intencional y técnicamente obligatorio aquí.
import geopandas as gpd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402 — primitiva gráfica para símbolos de línea/punto en la leyenda.
from matplotlib.patches import Patch, Rectangle  # noqa: E402 — primitivas para polígonos y barra de escala.
import matplotlib.pyplot as plt  # noqa: E402 — interfaz de creación de figuras (`Figure`) y ejes (`Axes`).
import numpy as np  # noqa: E402 — operaciones vectorizadas sobre arreglos numéricos contiguos (`ndarray`).
import pandas as pd  # noqa: E402

from src.ingesta.config import (
    CRS_OBJETIVO,                # Código entero `4326` (WGS84).
    INTERIM_INSULAR_EXCLUIDO,    # Respaldo insular de Fase 3: `data/interim/homi_insular_excluido.parquet`.
    PROCESSED_GEORREFERENCIADO,  # Respaldo de entrada si se invoca antes del Paso 5.3.
    SALIDA_MAPA_DIAGNOSTICO,     # Ruta destino continental: `reports/figuras/mapa_diagnostico_continental.png`.
    SALIDA_MAPA_GALAPAGOS,       # Ruta destino insular: `reports/figuras/mapa_diagnostico_galapagos.png`.
    SALIDA_PARQUET_FINAL,        # Entrada principal: `data/processed/homi_final.parquet`.
    SALIDA_PARQUET_GALAPAGOS,    # Referencia insular: `data/processed/homi_galapagos_referencia.parquet`.
)
from src.utils.texto import normalizar_texto  # noqa: E402
from src.validacion_geo.cartografia import (  # noqa: E402
    cargar_mapa_cantonal,
    cargar_mapa_galapagos,
)
from src.validacion_geo.insular import validar_registros_galapagos  # noqa: E402

# Etiquetas cartográficas con ortografía española para los 3 cantones de Galápagos.
_ETIQUETAS_CANTONES_GALAPAGOS: dict[str, str] = {
    "SAN CRISTOBAL": "San Cristóbal",
    "SANTA CRUZ": "Santa Cruz",
    "ISABELA": "Isabela",
}

# Desplazamientos tipográficos finos `(dx_pts, dy_pts)` respecto a la isla principal
# de cada cantón para evitar solapamientos con islas vecinas y marcadores puntuales.
_OFFSETS_ETIQUETA_GALAPAGOS: dict[str, tuple[float, float]] = {
    "ISABELA": (-42.0, -36.0),
    "SANTA CRUZ": (48.0, 38.0),
    "SAN CRISTOBAL": (14.0, 34.0),
}


# =========================================================================
# FUNCIÓN AUXILIAR 1 — Disolución topológica de cantones a provincias
# =========================================================================
def disolver_limites_provinciales(mapa_cantones: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    r"""
    Fusiona geométricamente los polígonos cantonales por provincia (`unary_union` por grupo).

    Equivalencia R (Fase 12, líneas 532-535):
        Mapa_Provincias <- Mapa_Completo %>%
          filter(DPA_DESPRO != "GALAPAGOS") %>%
          group_by(DPA_DESPRO) %>%
          summarize(.groups = "drop")

    Mapeo R → Python:
        group_by(DPA_DESPRO) %>% summarize()  →  mapa.dissolve(by="DPA_DESPRO", as_index=False)

    ¿Qué hace `dissolve` a nivel geométrico?
        Agrupa todas las filas que comparten el mismo valor en `DPA_DESPRO` (ej. todos los
        cantones de `"GUAYAS"`) y calcula su unión espacial (`shapely.unary_union`), eliminando
        las aristas internas compartidas entre cantones vecinos y conservando únicamente el
        perímetro exterior de cada provincia.

    Parameters
    ----------
    mapa_cantones : gpd.GeoDataFrame
        Capa cartográfica cantonal continental en `EPSG:4326`.

    Returns
    -------
    gpd.GeoDataFrame
        Capa con una fila geométrica unificada por cada provincia continental.
    """
    # Validación defensiva: si se pasa un mapa sintético de prueba sin columna `DPA_DESPRO`,
    # devolvemos una copia intacta en lugar de interrumpir con `KeyError`.
    if "DPA_DESPRO" not in mapa_cantones.columns:
        return mapa_cantones.copy()

    # `as_index=False` mantiene `DPA_DESPRO` como columna normal de la tabla en vez de
    # convertirla en el índice del GeoDataFrame (equivalente a `.groups = "drop"` en `dplyr`).
    return mapa_cantones.dissolve(by="DPA_DESPRO", as_index=False)


# =========================================================================
# FUNCIÓN AUXILIAR 2 — Preparación de puntos de eventos con micro-jitter
# =========================================================================
def _preparar_eventos_para_ploteo(
    eventos: pd.DataFrame | gpd.GeoDataFrame,
    jitter_grados: float = 0.0035,
    semilla: int = 42,
    crs_epsg: int = CRS_OBJETIVO,
) -> gpd.GeoDataFrame:
    """
    Construye un `GeoDataFrame` temporal de eventos aplicando un micro-jitter reproducible.

    Fundamento técnico del parámetro `jitter_grados = 0.0035`:
        Equivale a `geom_jitter(..., stat = "sf_coordinates")` del script R (línea 548).
        En la latitud ecuatorial, `1°` equivale a ~111.32 km, por lo que `0.0035°` representa
        ~390 metros: imperceptible a escala nacional (1:4,000,000), pero suficiente para
        desacoplar visualmente decenas de registros con coordenadas idénticas y revelar
        gradientes reales de concentración espacial mediante transparencia (`alpha`).
        GARANTÍA DE INMUTABILIDAD: opera sobre arreglos NumPy nuevos (`copy=True`); las
        coordenadas del dataset original NUNCA se modifican.
    """
    if len(eventos) == 0:
        raise ValueError("No hay eventos georreferenciados para graficar (0 filas).")

    # Caso A: `eventos` ya entra como un `GeoDataFrame` con columna `geometry` activa.
    if isinstance(eventos, gpd.GeoDataFrame) and eventos.geometry is not None:
        gdf_temp = eventos.to_crs(epsg=crs_epsg) if eventos.crs else eventos.set_crs(epsg=crs_epsg)
        # `.geometry.x` extrae todas las longitudes; `.to_numpy(dtype="float64", copy=True)`
        # crea un arreglo contiguo en C independiente de la tabla original.
        lon = gdf_temp.geometry.x.to_numpy(dtype="float64", copy=True)
        lat = gdf_temp.geometry.y.to_numpy(dtype="float64", copy=True)
    else:
        # Caso B: `eventos` entra como `pd.DataFrame` tabular (acepta tanto nombres finales
        # `longitud`/`latitud` como nombres intermedios de Fase 4 `lon_num`/`lat_num`).
        col_lon = "longitud" if "longitud" in eventos.columns else "lon_num"
        col_lat = "latitud" if "latitud" in eventos.columns else "lat_num"
        if col_lon not in eventos.columns or col_lat not in eventos.columns:
            raise KeyError(
                "El DataFrame de eventos debe contener ('latitud', 'longitud') o ('lat_num', 'lon_num')."
            )
        lon = pd.to_numeric(eventos[col_lon], errors="coerce").to_numpy(dtype="float64", copy=True)
        lat = pd.to_numeric(eventos[col_lat], errors="coerce").to_numpy(dtype="float64", copy=True)

    # Filtrado vectorizado en NumPy de posibles valores `NaN`:
    #   • `np.isnan(lon) | np.isnan(lat)`: `True` donde falte longitud O (`|`) falte latitud.
    #   • `~(...)`: niega la máscara para quedarnos únicamente con pares `(lon, lat)` completos.
    mascara_valida = ~(np.isnan(lon) | np.isnan(lat))
    lon = lon[mascara_valida]
    lat = lat[mascara_valida]

    if len(lon) == 0:
        raise ValueError("Todas las coordenadas de eventos son NaN; no se puede generar el mapa.")

    # Aplicación de ruido uniforme acotado y reproducible:
    #   • `np.random.default_rng(semilla)` instancia el generador pseudoaleatorio moderno PCG64
    #     de NumPy inicializado con `semilla=42` (produce exactamente la misma secuencia en cada corrida).
    #   • `generador.uniform(-a, +a, size=N)` genera `N` desplazamientos independientes en `[-a, +a]`.
    if jitter_grados > 0:
        generador = np.random.default_rng(semilla)
        lon = lon + generador.uniform(-jitter_grados, jitter_grados, size=len(lon))
        lat = lat + generador.uniform(-jitter_grados, jitter_grados, size=len(lat))

    return gpd.GeoDataFrame(
        geometry=gpd.points_from_xy(lon, lat),
        crs=f"EPSG:{crs_epsg}",
    )


# =========================================================================
# PASO 5.6 — Mapa diagnóstico de validación con calidad de publicación
# =========================================================================
def generar_mapa_diagnostico(
    eventos: pd.DataFrame | gpd.GeoDataFrame,
    mapa_cantones: gpd.GeoDataFrame,
    ruta_salida: Path = SALIDA_MAPA_DIAGNOSTICO,
    dpi: int = 300,
    color_base: str = "#E0E0E0",
    color_borde_canton: str = "white",
    color_borde_provincia: str = "#616161",
    color_eventos: str = "#C62828",
    alpha_eventos: float = 0.25,
    markersize_eventos: float = 1.6,
    jitter_grados: float = 0.0035,
) -> Path:
    r"""
    Construye y exporta el mapa diagnóstico de homicidios sobre Ecuador continental.

    Arquitectura de capas superpuestas (controladas mediante `zorder` ascendente):
      • `zorder=0` — Grilla cartográfica de paralelos y meridianos en trazo discontinuo tenue.
      • `zorder=1` — Capa base cantonal: 216 cantones en gris neutro claro (`#E0E0E0`) con
                     límites internos blancos (`edgecolor="white"`).
      • `zorder=2` — Contornos provinciales disueltos (`#616161`) para jerarquía administrativa.
      • `zorder=3` — Nube puntual de homicidios (`#C62828`, `alpha=0.25`, `markersize=1.6`).

    Parameters
    ----------
    eventos : pd.DataFrame or gpd.GeoDataFrame
        Registros finales georreferenciados.
    mapa_cantones : gpd.GeoDataFrame
        Cartografía cantonal continental homologada en `EPSG:4326`.
    ruta_salida : Path, optional
        Ruta donde se escribirá el archivo PNG (`reports/figuras/mapa_diagnostico_continental.png`).
    dpi : int, optional
        Puntos por pulgada (*Dots Per Inch*); `300` es el estándar editorial para tesis impresas.
    color_base : str, optional
        Color hexadecimal de relleno de los polígonos cantonales (`"#E0E0E0"`).
    color_borde_canton : str, optional
        Color de las divisiones cantonales (`"white"`).
    color_borde_provincia : str, optional
        Color de los bordes provinciales unificados (`"#616161"`).
    color_eventos : str, optional
        Color de los eventos puntuales (`"#C62828"`).
    alpha_eventos : float, optional
        Opacidad en `[0.0, 1.0]` (`0.25` evita saturación y visibiliza densidad espacial).
    markersize_eventos : float, optional
        Área en puntos tipográficos de cada marcador (`1.6`).
    jitter_grados : float, optional
        Semiamplitud del micro-desplazamiento visual en grados (`0.0035`).

    Returns
    -------
    Path
        Ruta del archivo PNG exportado.
    """
    print(f"  [5.6] Generando mapa diagnóstico continental ({dpi} DPI)")

    if len(mapa_cantones) == 0:
        raise ValueError("El GeoDataFrame `mapa_cantones` está vacío; no hay capa base.")

    ruta_salida = Path(ruta_salida)
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)

    # Garantizamos que la cartografía base esté proyectada en WGS84 (`EPSG:4326`).
    mapa_base = (
        mapa_cantones.to_crs(epsg=CRS_OBJETIVO)
        if mapa_cantones.crs and mapa_cantones.crs.to_epsg() != CRS_OBJETIVO
        else mapa_cantones.copy()
    )

    # Derivamos la capa de contornos provinciales y la capa puntual de eventos.
    mapa_provincias = disolver_limites_provinciales(mapa_base)
    gdf_eventos = _preparar_eventos_para_ploteo(
        eventos,
        jitter_grados=jitter_grados,
    )
    n_eventos = len(gdf_eventos)

    # ── 1. Creación orientada a objetos de Figura (`fig`) y Ejes (`ax`) ──
    # `plt.subplots(figsize=(ancho, alto), dpi=...)` devuelve una tupla de dos objetos:
    #   • `fig` (`Figure`): el lienzo exterior completo (márgenes, fondo general, pie de página).
    #   • `ax`  (`Axes`):   el recuadro cartesiano donde GeoPandas dibuja las capas espaciales.
    # A `300 DPI`, `figsize=(9.5, 10.5)` genera un mapa de alta definición (~2850 × 3150 píxeles).
    fig, ax = plt.subplots(figsize=(9.5, 10.5), dpi=dpi)
    fig.patch.set_facecolor("white")   # Color blanco puro en el margen exterior del documento.
    ax.set_facecolor("#F8FAFC")        # Gris azulado ultra claro para el fondo exterior al mapa.

    # ── 2. Grilla de referencia geográfica (`zorder=0`: nivel más profundo) ──
    ax.grid(
        True,
        linestyle="--",    # Línea segmentada suave.
        linewidth=0.45,    # Grosor fino para no competir visualmente con los polígonos.
        color="#CBD5E1",
        alpha=0.75,
        zorder=0,
    )
    # `set_axisbelow(True)` asegura que las líneas de la grilla nunca se dibujen encima del mapa.
    ax.set_axisbelow(True)

    # ── 3. CAPA 1: Polígonos cantonales (`zorder=1`) ──
    mapa_base.plot(
        ax=ax,                        # Dibuja sobre nuestro sistema de ejes `ax`.
        color=color_base,             # Relleno gris claro neutro `#E0E0E0`.
        edgecolor=color_borde_canton, # Bordes internos blancos delgados.
        linewidth=0.35,
        zorder=1,
    )

    # ── 4. CAPA 2: Límites provinciales disueltos (`zorder=2`) ──
    # `.boundary` extrae únicamente los anillos lineales (`LineString`/`MultiLineString`) de cada
    # provincia sin relleno interior, para no tapar las divisiones cantonales blancas de la Capa 1.
    mapa_provincias.boundary.plot(
        ax=ax,
        color=color_borde_provincia,
        linewidth=0.70,
        zorder=2,
    )

    # ── 5. CAPA 3: Eventos georreferenciados (`zorder=3`, capa superior) ──
    # `linewidth=0` desactiva el trazo perimetral de cada círculo individual para que la
    # superposición de miles de puntos con `alpha=0.25` produzca una transición limpia de densidad.
    gdf_eventos.plot(
        ax=ax,
        color=color_eventos,
        alpha=alpha_eventos,
        markersize=markersize_eventos,
        marker="o",
        linewidth=0,
        zorder=3,
    )

    # ── 6. Encuadre espacial basado en la caja envolvente (`total_bounds`) ──
    # `.total_bounds` devuelve un arreglo de 4 números `[min_lon, min_lat, max_lon, max_lat]`
    # con las coordenadas extremas del Ecuador continental. Añadimos un 4% de aire perimetral.
    minx, miny, maxx, maxy = mapa_base.total_bounds
    margen_x = (maxx - minx) * 0.04
    margen_y = (maxy - miny) * 0.04
    ax.set_xlim(minx - margen_x, maxx + margen_x)
    ax.set_ylim(miny - margen_y, maxy + margen_y)

    # ── 7. Jerarquía tipográfica: título, subtítulo técnico y ejes ──
    ax.set_title(
        "Distribución Geográfica de Homicidios Intencionales\nEcuador Continental (2010–2024)",
        fontsize=13.5,
        fontweight="bold",
        color="#1E293B",
        pad=22,  # Separación vertical en puntos para alojar debajo el subtítulo técnico.
    )

    # `transform=ax.transAxes` cambia el sistema de referencia de este texto: en vez de usar
    # grados de longitud/latitud, `(0.5, 1.012)` significa "centrado al 50% del ancho y apenas
    # por encima (101.2%) del borde superior del recuadro".
    ax.text(
        0.5,
        1.012,
        f"Validación topológica punto-en-polígono | n = {n_eventos:,} registros georreferenciados (WGS84 / EPSG:4326)",
        transform=ax.transAxes,
        ha="center",  # Alineación horizontal centrada (`horizontalalignment`).
        va="bottom",  # Alineación vertical apoyada en la base (`verticalalignment`).
        fontsize=9.2,
        color="#475569",
    )

    ax.set_xlabel("Longitud (°)", fontsize=10, color="#334155", labelpad=8)
    ax.set_ylabel("Latitud (°)", fontsize=10, color="#334155", labelpad=8)
    ax.tick_params(axis="both", labelsize=8.5, colors="#475569")

    # `ax.spines` contiene los 4 bordes del recuadro (`top`, `bottom`, `left`, `right`).
    for spine in ax.spines.values():
        spine.set_edgecolor("#CBD5E1")
        spine.set_linewidth(0.8)

    # ── 8. Construcción manual de leyenda cartográfica clara (`handles`) ──
    # ¿Por qué construimos `Patch` y `Line2D` explícitos en vez de `legend=True` automático?
    #   Porque en el mapa los puntos tienen `markersize=1.6` y `alpha=0.25`; si Matplotlib
    #   copiara ese tamaño diminuto dentro de la leyenda sería casi invisible. Con `Line2D`
    #   mostramos un marcador representativo nítido (`markersize=6.0`, `alpha=0.85`).
    elementos_leyenda = [
        Patch(
            facecolor=color_base,
            edgecolor=color_borde_canton,
            linewidth=0.8,
            label="Polígonos cantonales (INEC)",
        ),
        Line2D(
            [0],
            [0],
            color=color_borde_provincia,
            linewidth=1.1,
            label="Límites provinciales unificados",
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",                # `"none"` oculta la línea y deja únicamente el marcador circular.
            markerfacecolor=color_eventos,
            markeredgecolor="none",
            markersize=6.0,
            alpha=0.85,
            label=f"Homicidios validados (n = {n_eventos:,})",
        ),
    ]
    # `loc="lower right"` ubica la leyenda en el cuadrante sureste exterior al territorio
    # ecuatoriano, donde no cubre ningún cantón ni clúster de eventos.
    leyenda = ax.legend(
        handles=elementos_leyenda,
        loc="lower right",
        frameon=True,
        facecolor="white",
        edgecolor="#CBD5E1",
        framealpha=0.95,
        fontsize=8.8,
        title="Simbología",
        title_fontsize=9.2,
        borderpad=0.7,
    )
    leyenda.get_title().set_fontweight("bold")

    # Nota metodológica al pie del lienzo (`fig.text` usa coordenadas relativas `0..1` de toda la figura).
    fig.text(
        0.5,
        0.01,
        "Fuente: Pipeline de Preprocesamiento Espacial Migrado R → Python | "
        "Nota: micro-jitter visual (±0.0035°) aplicado solo para representación de densidad.",
        ha="center",
        fontsize=7.6,
        color="#64748B",
        style="italic",
    )

    # ── 9. Exportación rasterizada y liberación explícita de memoria ──
    # `bbox_inches="tight"` recorta márgenes blancos sobrantes sin cortar títulos ni etiquetas.
    fig.savefig(
        ruta_salida,
        dpi=dpi,
        bbox_inches="tight",
        facecolor="white",
    )
    # `plt.close(fig)` destruye el objeto `Figure` de la memoria interna de Matplotlib;
    # evita fugas de RAM cuando se invoca repetidamente desde scripts o suites de tests.
    plt.close(fig)

    tamanio_kb = ruta_salida.stat().st_size / 1024
    print(f"        Mapa guardado: {ruta_salida} ({tamanio_kb:.1f} KB | {dpi} DPI)")
    return ruta_salida


# =========================================================================
# FUNCIONES AUXILIARES PARA CARTOGRAFÍA DE GALÁPAGOS
# =========================================================================
def _obtener_ancla_isla_principal(geometria) -> tuple[float, float]:
    """
    Calcula un punto representativo dentro del polígono de mayor área de un cantón
    (evita que el centroide de un MultiPolygon archipelágico caiga en medio del océano).
    """
    if hasattr(geometria, "geoms"):
        poligono_principal = max(geometria.geoms, key=lambda g: g.area)
    else:
        poligono_principal = geometria
    punto = poligono_principal.representative_point()
    return float(punto.x), float(punto.y)


def _dibujar_barra_escala_km(
    ax: plt.Axes,
    minx: float,
    maxx: float,
    miny: float,
    maxy: float,
) -> None:
    """
    Dibuja una barra de escala cartográfica en kilómetros (en la esquina inferior izquierda)
    calibrada a la latitud media del encuadre (`1° lon ≈ 111.32 × cos(lat) km`).
    """
    lat_media = 0.5 * (miny + maxy)
    km_por_grado_lon = 111.32 * max(0.1, float(np.cos(np.deg2rad(lat_media))))
    ancho_grados = max(maxx - minx, 1e-6)
    alto_grados = max(maxy - miny, 1e-6)
    ancho_km = ancho_grados * km_por_grado_lon

    objetivo_km = ancho_km * 0.22
    candidatos_km = (1, 2, 5, 10, 20, 25, 50, 100, 200, 500)
    escala_km = min(candidatos_km, key=lambda k: abs(k - objetivo_km))
    largo_grados = escala_km / km_por_grado_lon

    # Posición en la esquina inferior izquierda con margen interior limpio.
    x0 = minx + ancho_grados * 0.045
    y0 = miny + alto_grados * 0.055
    alto_barra = alto_grados * 0.012
    mitad = largo_grados / 2.0

    # Fondo semitransparente con holgura suficiente para la etiqueta derecha ("100 km").
    pad_x_izq = ancho_grados * 0.028
    pad_x_der = ancho_grados * 0.068
    pad_y_inf = alto_grados * 0.016
    pad_y_sup = alto_grados * 0.036
    ax.add_patch(
        Rectangle(
            (x0 - pad_x_izq, y0 - pad_y_inf),
            largo_grados + pad_x_izq + pad_x_der,
            alto_barra + pad_y_inf + pad_y_sup,
            facecolor="white",
            edgecolor="#CBD5E1",
            linewidth=0.75,
            alpha=0.94,
            zorder=5,
        )
    )

    # Dos segmentos alternados (oscuro / blanco) al estilo cartográfico clásico.
    ax.add_patch(
        Rectangle(
            (x0, y0),
            mitad,
            alto_barra,
            facecolor="#334155",
            edgecolor="#334155",
            linewidth=0.7,
            zorder=6,
        )
    )
    ax.add_patch(
        Rectangle(
            (x0 + mitad, y0),
            mitad,
            alto_barra,
            facecolor="white",
            edgecolor="#334155",
            linewidth=0.7,
            zorder=6,
        )
    )

    y_texto = y0 + alto_barra + alto_grados * 0.010
    mitad_label = f"{escala_km // 2}" if escala_km % 2 == 0 else f"{escala_km / 2:.1f}"
    ax.text(x0, y_texto, "0", ha="center", va="bottom", fontsize=7.6, color="#334155", zorder=7)
    ax.text(
        x0 + mitad,
        y_texto,
        mitad_label,
        ha="center",
        va="bottom",
        fontsize=7.6,
        color="#334155",
        zorder=7,
    )
    ax.text(
        x0 + largo_grados,
        y_texto,
        f"{escala_km} km",
        ha="center",
        va="bottom",
        fontsize=7.6,
        fontweight="bold",
        color="#334155",
        zorder=7,
    )


def _dibujar_flecha_norte(ax: plt.Axes) -> None:
    """Dibuja un indicador minimalista del Norte geográfico en la esquina inferior derecha."""
    ax.annotate(
        "N",
        xy=(0.945, 0.145),
        xytext=(0.945, 0.055),
        xycoords="axes fraction",
        textcoords="axes fraction",
        ha="center",
        va="center",
        fontsize=9.0,
        fontweight="bold",
        color="#334155",
        arrowprops={
            "arrowstyle": "-|>",
            "color": "#334155",
            "lw": 1.3,
            "mutation_scale": 12,
        },
        bbox={
            "boxstyle": "round,pad=0.22",
            "facecolor": "white",
            "edgecolor": "#CBD5E1",
            "linewidth": 0.75,
            "alpha": 0.94,
        },
        zorder=7,
    )


# =========================================================================
# PASO 5.6b — Mapa diagnóstico dedicado para la Región Insular (Galápagos)
# =========================================================================
def generar_mapa_galapagos(
    eventos: pd.DataFrame | gpd.GeoDataFrame | None = None,
    mapa_galapagos: gpd.GeoDataFrame | None = None,
    ruta_salida: Path = SALIDA_MAPA_GALAPAGOS,
    dpi: int = 300,
    color_base: str = "#E0E0E0",
    color_borde_canton: str = "#616161",
    color_eventos: str = "#C62828",
    alpha_eventos: float = 0.92,
    markersize_eventos: float = 55.0,
    jitter_grados: float = 0.0,
) -> Path:
    r"""
    Genera y exporta el mapa diagnóstico de trazabilidad espacial para Galápagos.

    Mantiene la misma línea gráfica editorial que `generar_mapa_diagnostico()`
    (backend `Agg`, `300 DPI`, paleta gris neutro `#E0E0E0` / grafito `#616161` /
    rojo carmesí `#C62828`), incorporando:
      • Los 3 polígonos cantonales del archipiélago (`San Cristóbal`, `Santa Cruz`,
        `Isabela`) etiquetados con conteo explícito por cantón.
      • Eventos georreferenciados en coordenadas reales `EPSG:4326` (sin mutar la entrada).
      • Grilla geográfica (`Longitud °` / `Latitud °`), barra de escala en km,
        indicador de Norte geográfico, simbología y conteo explícito total y validado.

    Parameters
    ----------
    eventos : pd.DataFrame, gpd.GeoDataFrame or None, optional
        Registros insulares (con `latitud`/`longitud` o `geometry`). Si es `None`,
        carga y valida automáticamente `data/interim/homi_insular_excluido.parquet`
        (o `data/processed/homi_galapagos_referencia.parquet`).
    mapa_galapagos : gpd.GeoDataFrame or None, optional
        Polígonos cantonales de Galápagos en `EPSG:4326`. Si es `None`, los carga
        mediante `cargar_mapa_galapagos()`.
    ruta_salida : Path, optional
        Ruta destino del PNG (`reports/figuras/mapa_diagnostico_galapagos.png`).
    dpi : int, optional
        Resolución de salida en puntos por pulgada (por defecto `300`).
    color_base : str, optional
        Color de relleno de los polígonos cantonales (`"#E0E0E0"`).
    color_borde_canton : str, optional
        Color del contorno costero/cantonal (`"#616161"`).
    color_eventos : str, optional
        Color de los eventos registrados (`"#C62828"`).
    alpha_eventos : float, optional
        Opacidad de los marcadores puntuales (`0.92`).
    markersize_eventos : float, optional
        Área en `pt²` de cada marcador de evento (`55.0`).
    jitter_grados : float, optional
        Micro-desplazamiento visual opcional en grados (`0.0` por defecto para
        preservar la ubicación GPS exacta de los eventos insulares).

    Returns
    -------
    Path
        Ruta del archivo PNG exportado.
    """
    print(f"  [5.6b] Generando mapa diagnóstico insular — Galápagos ({dpi} DPI)")

    if mapa_galapagos is None:
        mapa_galapagos = cargar_mapa_galapagos()

    if len(mapa_galapagos) == 0:
        raise ValueError("El GeoDataFrame `mapa_galapagos` está vacío; no hay capa base insular.")

    ruta_salida = Path(ruta_salida)
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)

    # Normalizamos CRS a WGS84 (`EPSG:4326`) y garantizamos columna `CANTON_MAPA`.
    mapa_base = mapa_galapagos.copy()
    if mapa_base.crs is None:
        mapa_base = mapa_base.set_crs(epsg=CRS_OBJETIVO)
    elif mapa_base.crs.to_epsg() != CRS_OBJETIVO:
        mapa_base = mapa_base.to_crs(epsg=CRS_OBJETIVO)

    if "CANTON_MAPA" not in mapa_base.columns:
        if "DPA_DESCAN" in mapa_base.columns:
            mapa_base["CANTON_MAPA"] = mapa_base["DPA_DESCAN"].map(normalizar_texto)
        else:
            mapa_base["CANTON_MAPA"] = [f"CANTON_{i + 1}" for i in range(len(mapa_base))]

    # Carga perezosa de eventos insulares cuando se invoca sin argumentos.
    if eventos is None:
        if SALIDA_PARQUET_GALAPAGOS.exists():
            eventos = pd.read_parquet(SALIDA_PARQUET_GALAPAGOS)
        elif INTERIM_INSULAR_EXCLUIDO.exists():
            eventos = validar_registros_galapagos(
                mapa_galapagos=mapa_base,
                ruta_salida=None,
            )
        else:
            eventos = pd.DataFrame(columns=["canton", "latitud", "longitud"])

    # Construcción inmutable de puntos a graficar (soporta 0 eventos sin fallar).
    gdf_eventos = gpd.GeoDataFrame(
        geometry=gpd.GeoSeries([], crs=f"EPSG:{CRS_OBJETIVO}"),
        crs=f"EPSG:{CRS_OBJETIVO}",
    )
    if len(eventos) > 0:
        gdf_eventos = _preparar_eventos_para_ploteo(
            eventos,
            jitter_grados=jitter_grados,
            crs_epsg=CRS_OBJETIVO,
        )

    n_eventos = len(gdf_eventos)

    # Cruce espacial rápido (en memoria, sin mutar `eventos`) para conteo por cantón.
    conteo_canton: dict[str, int] = {
        str(c): 0 for c in mapa_base["CANTON_MAPA"].dropna().unique()
    }
    n_validados_poligono = 0
    if n_eventos > 0:
        cruce_vis = gpd.sjoin(
            gdf_eventos[["geometry"]].reset_index(names="_pt_id"),
            mapa_base[["CANTON_MAPA", "geometry"]],
            how="left",
            predicate="intersects",
        ).drop_duplicates(subset=["_pt_id"], keep="first")
        n_validados_poligono = int(cruce_vis["CANTON_MAPA"].notna().sum())
        for canton_hit, count in cruce_vis["CANTON_MAPA"].dropna().value_counts().items():
            conteo_canton[str(canton_hit)] = int(count)

    # ── 1. Creación de figura y ejes con la misma estética que el mapa continental ──
    fig, ax = plt.subplots(figsize=(9.5, 10.0), dpi=dpi)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#F8FAFC")

    # ── 2. Grilla de coordenadas geográficas (`zorder=0`) ──
    ax.grid(
        True,
        linestyle="--",
        linewidth=0.45,
        color="#CBD5E1",
        alpha=0.75,
        zorder=0,
    )
    ax.set_axisbelow(True)

    # ── 3. CAPA 1: Polígonos cantonales del archipiélago (`zorder=1`) ──
    mapa_base.plot(
        ax=ax,
        color=color_base,
        edgecolor=color_borde_canton,
        linewidth=0.75,
        zorder=1,
    )

    # ── 4. CAPA 2: Eventos puntuales registrados (`zorder=3`) ──
    if n_eventos > 0:
        gdf_eventos.plot(
            ax=ax,
            color=color_eventos,
            edgecolor="white",
            linewidth=0.9,
            alpha=alpha_eventos,
            markersize=markersize_eventos,
            marker="o",
            zorder=3,
        )

    # ── 5. Encuadre espacial con margen equilibrado alrededor del archipiélago ──
    minx, miny, maxx, maxy = mapa_base.total_bounds
    if n_eventos > 0:
        ev_minx, ev_miny, ev_maxx, ev_maxy = gdf_eventos.total_bounds
        minx = min(minx, ev_minx)
        miny = min(miny, ev_miny)
        maxx = max(maxx, ev_maxx)
        maxy = max(maxy, ev_maxy)

    margen_x = max((maxx - minx) * 0.08, 0.05)
    margen_y = max((maxy - miny) * 0.08, 0.05)
    xlim_min, xlim_max = minx - margen_x, maxx + margen_x
    ylim_min, ylim_max = miny - margen_y, maxy + margen_y
    ax.set_xlim(xlim_min, xlim_max)
    ax.set_ylim(ylim_min, ylim_max)

    # ── 6. Etiquetado explícito de los 3 cantones con su conteo de registros ──
    coords_eventos = (
        np.column_stack([gdf_eventos.geometry.x.to_numpy(), gdf_eventos.geometry.y.to_numpy()])
        if n_eventos > 0
        else np.empty((0, 2))
    )
    for _, fila in mapa_base.iterrows():
        canton_norm = str(fila["CANTON_MAPA"])
        nombre_bonito = _ETIQUETAS_CANTONES_GALAPAGOS.get(
            canton_norm, canton_norm.title()
        )
        n_canton = conteo_canton.get(canton_norm, 0)
        etiqueta = f"{nombre_bonito}\n(n = {n_canton:,})"
        ancla_x, ancla_y = _obtener_ancla_isla_principal(fila.geometry)
        # Si el ancla cae muy cerca de un evento puntual, la desplazamos hacia el borde
        # norte de la isla principal para que la línea guía apunte a la isla y no tape el marcador.
        if len(coords_eventos) > 0:
            dist_min = float(
                np.min(np.hypot(coords_eventos[:, 0] - ancla_x, coords_eventos[:, 1] - ancla_y))
            )
            if dist_min < 0.06:
                poli_princ = (
                    max(fila.geometry.geoms, key=lambda g: g.area)
                    if hasattr(fila.geometry, "geoms")
                    else fila.geometry
                )
                _, _, _, poli_maxy = poli_princ.bounds
                ancla_y = 0.5 * (ancla_y + poli_maxy)

        dx_pts, dy_pts = _OFFSETS_ETIQUETA_GALAPAGOS.get(canton_norm, (0.0, 18.0))

        ax.annotate(
            etiqueta,
            xy=(ancla_x, ancla_y),
            xytext=(dx_pts, dy_pts),
            textcoords="offset points",
            ha="center",
            va="center",
            fontsize=8.6,
            fontweight="bold",
            color="#1E293B",
            bbox={
                "boxstyle": "round,pad=0.30",
                "facecolor": "white",
                "edgecolor": "#94A3B8" if n_canton == 0 else color_eventos,
                "linewidth": 0.85 if n_canton == 0 else 1.1,
                "alpha": 0.94,
            },
            arrowprops={
                "arrowstyle": "-",
                "color": "#64748B",
                "linewidth": 0.8,
                "shrinkA": 2,
                "shrinkB": 3,
            },
            zorder=4,
        )

    # ── 7. Barra de escala en km e indicador de Norte ──
    _dibujar_barra_escala_km(ax, xlim_min, xlim_max, ylim_min, ylim_max)
    _dibujar_flecha_norte(ax)

    # ── 8. Jerarquía tipográfica: título, subtítulo técnico y ejes ──
    ax.set_title(
        "Distribución Geográfica de Homicidios Intencionales\n"
        "Región Insular — Galápagos (2010–2024)",
        fontsize=13.5,
        fontweight="bold",
        color="#1E293B",
        pad=22,
    )

    ax.text(
        0.5,
        1.012,
        f"Trazabilidad espacial insular (excluida de base continental) | "
        f"n = {n_eventos:,} registros ({n_validados_poligono:,}/{n_eventos:,} en polígono cantonal) | "
        "WGS84 / EPSG:4326",
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=8.8,
        color="#475569",
    )

    ax.set_xlabel("Longitud (°)", fontsize=10, color="#334155", labelpad=8)
    ax.set_ylabel("Latitud (°)", fontsize=10, color="#334155", labelpad=8)
    ax.tick_params(axis="both", labelsize=8.5, colors="#475569")

    for spine in ax.spines.values():
        spine.set_edgecolor("#CBD5E1")
        spine.set_linewidth(0.8)

    # ── 9. Leyenda cartográfica clara en cuadrante oceánico superior derecho ──
    elementos_leyenda = [
        Patch(
            facecolor=color_base,
            edgecolor=color_borde_canton,
            linewidth=0.9,
            label=f"Polígonos cantonales Galápagos ({len(mapa_base)} cantones INEC)",
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=color_eventos,
            markeredgecolor="white",
            markeredgewidth=0.9,
            markersize=7.2,
            alpha=0.95,
            label=f"Homicidios registrados (n = {n_eventos:,}; validados = {n_validados_poligono:,})",
        ),
    ]
    leyenda = ax.legend(
        handles=elementos_leyenda,
        loc="upper right",
        frameon=True,
        facecolor="white",
        edgecolor="#CBD5E1",
        framealpha=0.95,
        fontsize=8.6,
        title="Simbología",
        title_fontsize=9.2,
        borderpad=0.7,
    )
    leyenda.get_title().set_fontweight("bold")

    # Nota metodológica al pie del lienzo (coherente con el mapa continental).
    fig.text(
        0.5,
        0.01,
        "Fuente: Pipeline de Preprocesamiento Espacial Migrado R → Python | "
        "Nota: Registro insular respaldado con fines de trazabilidad; excluido de homi_final.parquet (base continental).",
        ha="center",
        fontsize=7.6,
        color="#64748B",
        style="italic",
    )

    # ── 10. Exportación rasterizada y liberación explícita de memoria ──
    fig.savefig(
        ruta_salida,
        dpi=dpi,
        bbox_inches="tight",
        facecolor="white",
    )
    plt.close(fig)

    tamanio_kb = ruta_salida.stat().st_size / 1024
    print(f"         Mapa insular guardado: {ruta_salida} ({tamanio_kb:.1f} KB | {dpi} DPI)")
    return ruta_salida


# =========================================================================
# EJECUCIÓN AUTÓNOMA DESDE ARTEFACTOS PROCESADOS
# =========================================================================
def ejecutar_visualizacion_autonoma() -> dict[str, Path]:
    """
    Carga los artefactos procesados y genera los mapas diagnósticos continental e insular.

    Uso directo desde terminal:
        python -m src.visualizacion.mapa_diagnostico
    """
    # 1. Mapa continental (homi_final.parquet → respaldo homi_georreferenciado.parquet)
    ruta_datos = (
        SALIDA_PARQUET_FINAL
        if SALIDA_PARQUET_FINAL.exists()
        else PROCESSED_GEORREFERENCIADO
    )
    if not ruta_datos.exists():
        raise FileNotFoundError(
            f"No se encontró dataset georreferenciado en '{ruta_datos}'. "
            "Ejecute primero hasta la Fase 4 o 5."
        )

    df_eventos = pd.read_parquet(ruta_datos)
    mapa_continental = cargar_mapa_cantonal()
    ruta_continental = generar_mapa_diagnostico(df_eventos, mapa_continental)
    rutas_generadas: dict[str, Path] = {"continental": ruta_continental}

    # 2. Mapa insular (Galápagos) — completamente aislado de la base continental
    if INTERIM_INSULAR_EXCLUIDO.exists() or SALIDA_PARQUET_GALAPAGOS.exists():
        mapa_galapagos = cargar_mapa_galapagos()
        if INTERIM_INSULAR_EXCLUIDO.exists():
            gdf_galapagos = validar_registros_galapagos(
                mapa_galapagos=mapa_galapagos,
                ruta_salida=SALIDA_PARQUET_GALAPAGOS,
            )
        else:
            gdf_galapagos = pd.read_parquet(SALIDA_PARQUET_GALAPAGOS)
        ruta_galapagos = generar_mapa_galapagos(gdf_galapagos, mapa_galapagos)
        rutas_generadas["galapagos"] = ruta_galapagos

    return rutas_generadas


if __name__ == "__main__":
    ejecutar_visualizacion_autonoma()
