"""
cartografia.py — Carga y homologación del mapa base cantonal.

Corresponde a las Fases R 5 (líneas 206-229) del código original:
    Provincia <- read_sf("nxcantones.shp")
    Provincia <- st_transform(Provincia, crs = 4326)
    Provincia <- st_make_valid(Provincia)
    Provincia <- Provincia %>%
        mutate(CANTON_MAPA = iconv(str_to_upper(str_trim(DPA_DESCAN)),
                                   to = "ASCII//TRANSLIT")) %>%
        filter(DPA_DESPRO != "GALAPAGOS", DPA_DESPRO != "ZONA NO DELIMITADA")

Funciones principales:
    - cargar_mapa_cantonal(): Lectura + reproyección + validación continental (Pasos 4.1–4.2)
    - cargar_mapa_galapagos(): Lectura + reproyección + validación exclusiva de Galápagos (región insular)

En palabras simples: este módulo abre el mapa digital de los cantones del
Ecuador, lo convierte al sistema de coordenadas GPS (latitud/longitud),
"repara" los bordes mal dibujados y deja los nombres de los cantones en el
mismo formato que la base de homicidios (MAYÚSCULAS, sin tildes), para que
después se puedan comparar.
"""
# geopandas: extensión de pandas para trabajar con MAPAS (equivale al paquete sf de R).
# Su tabla principal es el GeoDataFrame: un DataFrame normal + una columna
# especial llamada "geometry" que guarda la forma de cada fila (punto, polígono...).
import geopandas as gpd
import pandas as pd

from src.ingesta.config import (
    ARCHIVO_SHAPEFILE_CANTONES,     # data/raw/cartografia/nxcantones.shp
    CRS_OBJETIVO,                   # 4326 (WGS84)
    MAPEO_CARACTERES_CORRUPTOS_SHP, # {'Ð': 'N', 'ð': 'n'} (corrección de Ñ corrupta en shapefile)
    MAPEO_ZONAS_NO_DELIMITADAS_SHP, # Homologación legal de los 3 polígonos Código 90
    PROVINCIA_INSULAR,              # 'GALAPAGOS' (región insular para trazabilidad dedicada)
    PROVINCIAS_EXCLUIR_MAPA,        # ['GALAPAGOS']
)
# Reutilizamos la MISMA función de limpieza de texto de la Fase 2, para que
# los nombres del mapa queden idénticos a los de la base de datos.
from src.utils.texto import normalizar_texto


# =========================================================================
# FUNCIÓN AUXILIAR: Reparación de bytes corruptos en nombres del Shapefile
# =========================================================================
def reparar_codificacion_shapefile(mapa: gpd.GeoDataFrame) -> pd.Series:
    """
    Corrige caracteres con codificación corrupta en la columna `DPA_DESCAN`
    del shapefile antes de aplicar `normalizar_texto()`, e imprime en consola
    una muestra explícita de los cantones reparados.

    ¿Por qué es necesario este paso?
        En `nxcantones.shp`, la letra "Ñ" quedó almacenada como el carácter
        islandés "Ð" (Eth mayúscula, U+00D0) en "RUMIÐAHUI" y "LOGROÐO".
        Cuando `unidecode("Ð")` intenta transliterar ese carácter a ASCII,
        lo convierte en "D" ("RUMIDAHUI", "LOGRODO"), provocando que ningún
        homicidio de Rumiñahui ("RUMINAHUI") o Logroño ("LOGRONO") coincida
        con su polígono en el `sjoin`. Al sustituir "Ð" → "N" primero, el
        nombre normalizado queda en "RUMINAHUI" y "LOGRONO".

    Parameters
    ----------
    mapa : gpd.GeoDataFrame
        GeoDataFrame recién leído del archivo `.shp` con columnas
        `DPA_DESPRO` y `DPA_DESCAN`.

    Returns
    -------
    pd.Series
        Serie de texto con los nombres de `DPA_DESCAN` ya reparados y
        normalizados en mayúsculas ASCII sin tildes (`CANTON_MAPA`).
    """
    # Convertimos la columna original a tipo string de Pandas para manipular texto de forma segura.
    serie_original = mapa["DPA_DESCAN"].astype(str)

    # Construimos una expresión regular uniendo las claves corruptas del diccionario (ej. "Ð|ð").
    # `"|".join(...)` une los caracteres con el operador OR ("|") de expresiones regulares.
    patron_corrupto = "|".join(MAPEO_CARACTERES_CORRUPTOS_SHP.keys())

    # `.str.contains(patron_corrupto, na=False)` devuelve True en las filas que tienen el carácter corrupto.
    mascara_corruptos = serie_original.str.contains(patron_corrupto, regex=True, na=False)

    # Aplicamos el reemplazo de cada carácter corrupto ("Ð" → "N", "ð" → "n") sobre toda la serie.
    serie_reparada = serie_original.copy()
    for char_corrupto, char_limpio in MAPEO_CARACTERES_CORRUPTOS_SHP.items():
        # `regex=False` hace reemplazo literal carácter por carácter (más rápido y seguro).
        serie_reparada = serie_reparada.str.replace(
            char_corrupto, char_limpio, regex=False
        )

    # Finalmente pasamos cada nombre reparado por `normalizar_texto` (strip + upper + unidecode).
    canton_mapa = serie_reparada.map(normalizar_texto)

    # Si detectamos filas con el carácter corrupto, imprimimos la muestra explícita en consola
    # para que el analista verifique visualmente cómo habría fallado sin la corrección.
    if mascara_corruptos.any():
        print("-" * 60)
        print("  [AUDITORÍA SHP] Corrección de caracteres corruptos en DPA_DESCAN:")
        print(
            f"  {'Provincia (SHP)':<18} | {'DPA_DESCAN (Crudo)':<14} | "
            f"{'Sin corrección':<14} | {'CANTON_MAPA (Corregido)':<14}"
        )
        print("  " + "-" * 66)
        # Iteramos únicamente por las filas afectadas (`mapa.loc[mascara_corruptos]`).
        for idx, fila in mapa.loc[mascara_corruptos].iterrows():
            prov_raw = str(fila.get("DPA_DESPRO", ""))
            can_raw = str(fila["DPA_DESCAN"])
            # Simulamos qué habría devuelto `normalizar_texto` directo sin corregir "Ð" → "N".
            sin_correccion = normalizar_texto(can_raw)
            con_correccion = canton_mapa.loc[idx]
            print(
                f"  {prov_raw:<18} | {can_raw:<14} | "
                f"{sin_correccion:<14} | {con_correccion:<14}"
            )
        print("-" * 60)

    return canton_mapa


# =========================================================================
# FUNCIÓN AUXILIAR: Homologación legal de las antiguas "Zonas No Delimitadas"
# =========================================================================
def homologar_zonas_no_delimitadas_shp(mapa: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """
    Integra cartográficamente los 3 polígonos catalogados en `nxcantones.shp`
    bajo el código INEC `90` (`DPA_DESPRO == "ZONA NO DELIMITADA"`) hacia su
    jurisdicción provincial y cantonal vigente según las Leyes de Fijación de
    Límites Territoriales Internos (2015–2017) y la zonificación SENPLADES/INEC.

    ¿Por qué homologar estos 3 polígonos en vez de eliminarlos del mapa?
        1. Si se eliminan del mapa continental, quedan 3 "huecos" geográficos
           dentro del Ecuador continental y los 117 homicidios ocurridos allí
           no intersectan ningún polígono en el `sjoin` (cayendo todos al limbo).
        2. Al asignar cada polígono a su provincia y cantón legal:
           • `MANGA DEL CURA` (`9003`)  → `MANABI` / `EL CARMEN` (Ley R.O.S. N.° 994, 2017)
           • `LAS GOLONDRINAS` (`9001`) → `IMBABURA` / `COTACACHI` (Ley R.O.S. N.° 999, 2017)
           • `EL PIEDRERO` (`9004`)     → `CANAR` / `LA TRONCAL` (SENPLADES Distrito 03D03)
           la auditoría punto-en-polígono valida automáticamente los casos cuya
           jurisdicción coincide y deja en el limbo únicamente las discrepancias
           reales de lindero intercantonal o interprovincial.

    Parameters
    ----------
    mapa : gpd.GeoDataFrame
        GeoDataFrame del shapefile cantonal con la columna `CANTON_MAPA` creada.

    Returns
    -------
    gpd.GeoDataFrame
        GeoDataFrame con `DPA_DESPRO` y `CANTON_MAPA` actualizados para las
        3 antiguas Zonas No Delimitadas.
    """
    mapa = mapa.copy()
    filas_homologadas: list[tuple[str, str, str, str, str]] = []

    for zona_znd, (prov_oficial, canton_oficial, sustento) in MAPEO_ZONAS_NO_DELIMITADAS_SHP.items():
        # Buscamos el polígono cuyo CANTON_MAPA coincida con la antigua Zona No Delimitada.
        mascara = mapa["CANTON_MAPA"] == zona_znd
        if mascara.any():
            for idx in mapa.index[mascara]:
                cod_dpa = str(mapa.loc[idx, "DPA_CANTON"]) if "DPA_CANTON" in mapa.columns else "90XX"
                filas_homologadas.append(
                    (cod_dpa, zona_znd, prov_oficial, canton_oficial, sustento)
                )
            # Actualizamos tanto la provincia del mapa (`DPA_DESPRO`) como el cantón (`CANTON_MAPA`).
            mapa.loc[mascara, "DPA_DESPRO"] = prov_oficial
            mapa.loc[mascara, "CANTON_MAPA"] = canton_oficial

    if filas_homologadas:
        print("-" * 60)
        print("  [AUDITORÍA ZND] Incorporación legal de antiguas Zonas No Delimitadas (Código 90):")
        print(
            f"  {'DPA':<6} | {'Zona original (SHP)':<17} | "
            f"{'Jurisdicción asignada':<22} | {'Sustento Legal / Normativo'}"
        )
        print("  " + "-" * 96)
        for cod, z_orig, prov_dest, can_dest, norma in filas_homologadas:
            destino = f"{prov_dest} - {can_dest}"
            print(f"  {cod:<6} | {z_orig:<17} | {destino:<22} | {norma}")
        print("-" * 60)

    return mapa


# =========================================================================
# FUNCIÓN AUXILIAR INTERNA: Lectura, reproyección EPSG:4326 y make_valid()
# =========================================================================
def _leer_y_proyectar_shapefile(
    ruta_shp: str | None = None,
) -> tuple[gpd.GeoDataFrame, dict[str, object]]:
    """
    Lee el shapefile cantonal (`nxcantones.shp`), lo reproyecta a WGS84
    (`EPSG:4326`) y repara cualquier geometría inválida con `make_valid()`.

    Centraliza los pasos comunes de carga cartográfica reutilizados tanto por
    `cargar_mapa_cantonal()` (Ecuador continental) como por `cargar_mapa_galapagos()`
    (región insular).

    Parameters
    ----------
    ruta_shp : str or None
        Ruta al archivo `.shp`. Si es `None`, usa `ARCHIVO_SHAPEFILE_CANTONES`.

    Returns
    -------
    tuple[gpd.GeoDataFrame, dict[str, object]]
        - `mapa`: GeoDataFrame completo en `EPSG:4326` con geometrías válidas.
        - `meta`: Diccionario con metadatos de diagnóstico (`ruta`, `n_cargados`,
          `crs_original`, `columnas`, `n_invalidas_antes`, `n_invalidas_despues`).
    """
    ruta = str(ruta_shp) if ruta_shp is not None else str(ARCHIVO_SHAPEFILE_CANTONES)

    # ── Lectura del shapefile (≡ Provincia <- read_sf("nxcantones.shp")) ──
    mapa = gpd.read_file(ruta)
    crs_original = mapa.crs
    n_cargados = len(mapa)
    columnas = list(mapa.columns)

    # ── Reproyección a WGS84 (≡ st_transform(Provincia, crs = 4326)) ──
    # El shapefile original está en EPSG:32717 (UTM zona 17S en metros).
    # .to_crs() recalcula las coordenadas a grados decimales lat/lon (EPSG:4326).
    if mapa.crs is None:
        mapa = mapa.set_crs(epsg=CRS_OBJETIVO)
    elif mapa.crs.to_epsg() != CRS_OBJETIVO:
        mapa = mapa.to_crs(epsg=CRS_OBJETIVO)

    # ── Reparación de geometrías inválidas (≡ st_make_valid(Provincia)) ──
    n_invalidas_antes = int((~mapa.is_valid).sum())
    mapa.geometry = mapa.make_valid()
    n_invalidas_despues = int((~mapa.is_valid).sum())

    meta: dict[str, object] = {
        "ruta": ruta,
        "n_cargados": n_cargados,
        "crs_original": crs_original,
        "columnas": columnas,
        "n_invalidas_antes": n_invalidas_antes,
        "n_invalidas_despues": n_invalidas_despues,
    }
    return mapa, meta


# =========================================================================
# PASO 4.1 — Carga del Shapefile cantonal (Ecuador Continental)
# =========================================================================
def cargar_mapa_cantonal(
    ruta_shp: str | None = None,  # Ruta opcional al .shp; si no se da, usa la de config.py.
) -> gpd.GeoDataFrame:            # Devuelve un GeoDataFrame (tabla con geometrías).
    """
    Carga, reproyecta y homologa el mapa cantonal de Ecuador continental.

    Paso 4.1: Lee el shapefile, reproyecta a WGS84 (World Geodetic System 1984,
    EPSG:4326) y repara geometrías inválidas.
    Paso 4.2: Crea CANTON_MAPA normalizado, homologa las 3 antiguas Zonas No
    Delimitadas y excluye Galápagos (región insular).

    Equivalencia R (líneas 214-229):
        Provincia <- read_sf("nxcantones.shp")
        Provincia <- st_transform(Provincia, crs = 4326)
        Provincia <- st_make_valid(Provincia)
        Provincia <- Provincia %>%
            mutate(CANTON_MAPA = iconv(str_to_upper(str_trim(DPA_DESCAN)),
                                       to = "ASCII//TRANSLIT")) %>%
            filter(DPA_DESPRO != "GALAPAGOS",
                   DPA_DESPRO != "ZONA NO DELIMITADA")

    Mapeo R → Python:
        read_sf()           →  gpd.read_file()
        st_transform(4326)  →  gdf.to_crs(epsg=4326)
        st_make_valid()     →  gdf.geometry = gdf.make_valid()
        mutate(CANTON_MAPA) →  gdf['CANTON_MAPA'] = gdf['DPA_DESCAN'].map(...)
        filter(!= ...)      →  gdf[~gdf['DPA_DESPRO'].isin([...])]

    Parameters
    ----------
    ruta_shp : str or None
        Ruta al archivo .shp. Si es None, usa ARCHIVO_SHAPEFILE_CANTONES
        de config.py.

    Returns
    -------
    gpd.GeoDataFrame
        Mapa cantonal continental con columna CANTON_MAPA normalizada,
        en CRS WGS84, con geometrías válidas.

    Raises
    ------
    FileNotFoundError
        Si el archivo shapefile no existe.
    ValueError
        Si el GeoDataFrame resultante está vacío.
    """
    print("=" * 60)
    print("  FASE 4.1–4.2: CARGA Y HOMOLOGACIÓN CARTOGRÁFICA")
    print("=" * 60)

    # ── Paso 4.1: Lectura, reproyección a EPSG:4326 y reparación geométrica ──
    mapa, meta = _leer_y_proyectar_shapefile(ruta_shp)
    print(f"  Leyendo shapefile: {meta['ruta']}")
    print(f"  Polígonos cargados: {meta['n_cargados']}")
    print(f"  CRS original: {meta['crs_original']}")
    print(f"  Columnas: {meta['columnas']}")
    print(f"  CRS reproyectado: {mapa.crs}")
    print(
        f"  Geometrías reparadas: {meta['n_invalidas_antes']} (antes) → "
        f"{meta['n_invalidas_despues']} (despues)"
    )

    # ── Paso 4.2a: Crear columna CANTON_MAPA normalizada ──
    # Aplica reparación de bytes corruptos ('Ð' → 'N' en RUMIÐAHUI / LOGROÐO)
    # seguida de strip() + upper() + unidecode() usando normalizar_texto().
    mapa["CANTON_MAPA"] = reparar_codificacion_shapefile(mapa)
    print(f"  Cantones en mapa (antes de integrar ZND): {mapa['CANTON_MAPA'].nunique()}")

    # ── Paso 4.2b: Integrar legalmente las antiguas Zonas No Delimitadas (Código 90) ──
    # Asigna MANGA DEL CURA -> MANABI/EL CARMEN, LAS GOLONDRINAS -> IMBABURA/COTACACHI
    # y EL PIEDRERO -> CANAR/LA TRONCAL según las Leyes de Fijación de Límites (2015-2017).
    mapa = homologar_zonas_no_delimitadas_shp(mapa)

    # ── Paso 4.2c: Excluir Galápagos (región insular) ──
    # La cartografía insular se consulta de forma aislada mediante `cargar_mapa_galapagos()`.
    mapa["_PROV_NORM"] = mapa["DPA_DESPRO"].map(normalizar_texto)
    n_antes = len(mapa)
    mapa = mapa[~mapa["_PROV_NORM"].isin(PROVINCIAS_EXCLUIR_MAPA)].copy()
    mapa = mapa.drop(columns=["_PROV_NORM"])
    n_despues = len(mapa)
    n_excluidos = n_antes - n_despues

    print(f"  Excluidos insulares (Galápagos): {n_excluidos}")
    print(f"  Polígonos continentales activos: {len(mapa)} ({mapa['CANTON_MAPA'].nunique()} cantones únicos)")

    if len(mapa) == 0:
        raise ValueError(
            "El GeoDataFrame del mapa quedó vacío después de filtrar. "
            "Verifica que PROVINCIAS_EXCLUIR_MAPA no elimine todo."
        )

    print("=" * 60)
    return mapa


# =========================================================================
# FUNCIÓN AUXILIAR — Carga del Shapefile cantonal exclusivo de Galápagos
# =========================================================================
def cargar_mapa_galapagos(
    ruta_shp: str | None = None,
) -> gpd.GeoDataFrame:
    """
    Carga, reproyecta a WGS84 (`EPSG:4326`), repara geometrías y normaliza
    únicamente los polígonos cantonales de la provincia insular `GALAPAGOS`
    (San Cristóbal, Santa Cruz e Isabela).

    Reutiliza la misma tubería de lectura, proyección (`EPSG:4326`), reparación
    geométrica (`make_valid()`) y normalización toponímica (`reparar_codificacion_shapefile`
    + `normalizar_texto`) que `cargar_mapa_cantonal()`, manteniéndose estrictamente
    desacoplada del mapa continental para no contaminar la Fase 4 continental.

    Parameters
    ----------
    ruta_shp : str or None, optional
        Ruta al archivo `.shp`. Si es `None`, usa `ARCHIVO_SHAPEFILE_CANTONES`.

    Returns
    -------
    gpd.GeoDataFrame
        GeoDataFrame con los polígonos cantonales de Galápagos (`SAN CRISTOBAL`,
        `SANTA CRUZ`, `ISABELA`), columna `CANTON_MAPA` normalizada, CRS `EPSG:4326`
        y geometrías válidas.

    Raises
    ------
    FileNotFoundError
        Si el archivo shapefile no existe.
    ValueError
        Si no se encuentra ningún polígono perteneciente a la provincia `GALAPAGOS`.
    """
    print("-" * 60)
    print("  CARGA CARTOGRÁFICA INSULAR: GALÁPAGOS (TRAZABILIDAD)")
    print("-" * 60)

    mapa, meta = _leer_y_proyectar_shapefile(ruta_shp)

    # Normalizamos DPA_DESPRO para filtrar con seguridad incluso ante tildes o minúsculas.
    mapa["_PROV_NORM"] = mapa["DPA_DESPRO"].map(normalizar_texto)
    mapa_galapagos = mapa[mapa["_PROV_NORM"] == PROVINCIA_INSULAR].copy()

    if len(mapa_galapagos) == 0:
        raise ValueError(
            f"No se encontraron polígonos para la provincia '{PROVINCIA_INSULAR}' "
            f"en '{meta['ruta']}'."
        )

    # Normalizamos los nombres de provincia y cantón con la misma regla del pipeline.
    mapa_galapagos["DPA_DESPRO"] = mapa_galapagos["_PROV_NORM"]
    mapa_galapagos["CANTON_MAPA"] = reparar_codificacion_shapefile(mapa_galapagos)
    mapa_galapagos = mapa_galapagos.drop(columns=["_PROV_NORM"]).reset_index(drop=True)

    cantones_str = ", ".join(sorted(mapa_galapagos["CANTON_MAPA"].unique()))
    print(f"  Shapefile fuente: {meta['ruta']}")
    print(f"  CRS activo:       {mapa_galapagos.crs}")
    print(f"  Cantones insulares ({len(mapa_galapagos)}): {cantones_str}")
    print("-" * 60)
    return mapa_galapagos