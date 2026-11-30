r"""
insular.py — Validación geoespacial ligera y trazabilidad de la región insular (Galápagos).

Propósito arquitectónico:
    Los registros de homicidios de la provincia de Galápagos se excluyen del análisis
    continental en la Fase 3 (`src/limpieza/filtros.py`) y se respaldan en
    `data/interim/homi_insular_excluido.parquet` para no distorsionar los modelos
    espacio-temporales continentales (`homi_final.parquet`, 38,565 registros).

    Este módulo proporciona una validación geoespacial ligera y completamente aislada
    de la tubería continental para garantizar trazabilidad espacial y visual íntegra:
      1. Conversión de `latitud` y `longitud` a punto flotante (`float64`).
      2. Construcción de geometrías puntuales `Point(longitud, latitud)` en `EPSG:4326`.
      3. Cruce espacial (`gpd.sjoin(..., predicate="intersects")`) contra los polígonos
         cantonales de Galápagos (`SAN CRISTOBAL`, `SANTA CRUZ`, `ISABELA`).
      4. Exportación opcional de una tabla limpia de referencia
         (`data/processed/homi_galapagos_referencia.parquet`) claramente separada de la
         base continental definitiva (`homi_final.parquet`).
      5. Construcción de un diccionario resumen estructurado para `auditoria_pipeline.json`
         y `auditoria_pipeline.md` sin alterar las 3 ecuaciones de balance continental.
"""
from pathlib import Path

import geopandas as gpd
import pandas as pd

from src.ingesta.config import (
    COLUMNAS_CATEGORICAS_FINALES,
    CRS_OBJETIVO,
    INTERIM_INSULAR_EXCLUIDO,
    PROJECT_ROOT,
    SALIDA_MAPA_GALAPAGOS,
    SALIDA_PARQUET_GALAPAGOS,
)
from src.utils.texto import normalizar_texto
from src.validacion_geo.cartografia import cargar_mapa_galapagos

_COLUMNAS_ENTERO_NULABLE: tuple[str, ...] = (
    "anio_hecho",
    "AUX_HORA_SISTEMA",
    "AUX_MINUTO_SISTEMA",
)

_COLUMNAS_FLOTANTES: tuple[str, ...] = (
    "hora_aproximada",
    "edad_victima",
    "latitud",
    "longitud",
)


def _formatear_ruta_relativa(ruta: Path | str | None) -> str | None:
    """Devuelve la ruta en formato POSIX relativa a `PROJECT_ROOT` cuando aplica."""
    if ruta is None:
        return None
    ruta_path = Path(ruta)
    try:
        return ruta_path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return ruta_path.as_posix()


def _estandarizar_tipos_insulares(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aplica una limpieza ligera y coherente de tipos sobre las columnas presentes
    del subconjunto insular sin exigir rígidamente las 21 columnas en tests mínimos.
    """
    df_out = df.copy()

    if "codigo_caso" in df_out.columns:
        df_out["codigo_caso"] = df_out["codigo_caso"].astype("string")

    if "fecha_hecho" in df_out.columns:
        df_out["fecha_hecho"] = pd.to_datetime(df_out["fecha_hecho"], errors="coerce")

    for col_int in _COLUMNAS_ENTERO_NULABLE:
        if col_int in df_out.columns:
            df_out[col_int] = (
                pd.to_numeric(df_out[col_int], errors="coerce")
                .round()
                .astype("Int64")
            )

    for col_flt in _COLUMNAS_FLOTANTES:
        if col_flt in df_out.columns:
            df_out[col_flt] = pd.to_numeric(
                df_out[col_flt], errors="coerce"
            ).astype("float64")

    for col_cat in COLUMNAS_CATEGORICAS_FINALES:
        if col_cat in df_out.columns:
            df_out[col_cat] = df_out[col_cat].astype("string").astype("category")

    return df_out


def validar_registros_galapagos(
    df_insular: pd.DataFrame | None = None,
    mapa_galapagos: gpd.GeoDataFrame | None = None,
    ruta_salida: Path | None = SALIDA_PARQUET_GALAPAGOS,
    crs_epsg: int = CRS_OBJETIVO,
) -> gpd.GeoDataFrame:
    r"""
    Ejecuta una validación geoespacial ligera sobre los registros insulares de Galápagos.

    Pasos ejecutados:
      1. Si `df_insular` es `None`, lee `data/interim/homi_insular_excluido.parquet`.
      2. Si `mapa_galapagos` es `None`, carga los 3 polígonos cantonales mediante
         `cargar_mapa_galapagos()`.
      3. Convierte `latitud` y `longitud` a `float64` y crea puntos `EPSG:4326`.
      4. Realiza cruce espacial `gpd.sjoin(..., how="left", predicate="intersects")`
         contra los polígonos de Galápagos, añadiendo tres columnas de auditoría:
           • `canton_poligono_mapa`: nombre normalizado del polígono intersectado (`pd.NA` si cae fuera).
           • `en_poligono_galapagos`: `True` si el punto cae dentro de algún cantón de Galápagos.
           • `coincide_canton_mapa`: `True` si el cantón declarado coincide con el polígono físico.
      5. Si `ruta_salida` no es `None`, exporta la tabla limpia de referencia en Parquet
         (`data/processed/homi_galapagos_referencia.parquet`), separada de `homi_final.parquet`.

    Parameters
    ----------
    df_insular : pd.DataFrame or None, optional
        Registros insulares excluidos en Fase 3. Si es `None`, se cargan desde disco.
    mapa_galapagos : gpd.GeoDataFrame or None, optional
        Polígonos cantonales de Galápagos en `EPSG:4326`. Si es `None`, se cargan del shapefile.
    ruta_salida : Path or None, optional
        Ruta Parquet para exportar la tabla limpia de referencia. Pasar `None` omite la escritura.
    crs_epsg : int, optional
        Sistema de referencia espacial objetivo (por defecto `4326` = WGS84).

    Returns
    -------
    gpd.GeoDataFrame
        GeoDataFrame insular validado en `EPSG:4326` con columnas limpias y auditoría espacial.

    Raises
    ------
    FileNotFoundError
        Si `df_insular` es `None` y no existe `INTERIM_INSULAR_EXCLUIDO`.
    KeyError
        Si faltan las columnas `latitud` o `longitud`.
    """
    print("  [Galápagos] Validación geoespacial ligera de registros insulares")

    if df_insular is None:
        if not INTERIM_INSULAR_EXCLUIDO.exists():
            raise FileNotFoundError(
                f"No se encontró el archivo insular de respaldo '{INTERIM_INSULAR_EXCLUIDO}'. "
                "Ejecute primero la Fase 3."
            )
        df_insular = pd.read_parquet(INTERIM_INSULAR_EXCLUIDO)

    if mapa_galapagos is None:
        mapa_galapagos = cargar_mapa_galapagos()

    if len(mapa_galapagos) == 0:
        raise ValueError("El GeoDataFrame `mapa_galapagos` está vacío.")

    # Garantizamos que `mapa_galapagos` tenga columna `CANTON_MAPA` y CRS objetivo.
    mapa_eval = mapa_galapagos.copy()
    if mapa_eval.crs is None:
        mapa_eval = mapa_eval.set_crs(epsg=crs_epsg)
    elif mapa_eval.crs.to_epsg() != crs_epsg:
        mapa_eval = mapa_eval.to_crs(epsg=crs_epsg)

    if "CANTON_MAPA" not in mapa_eval.columns:
        if "DPA_DESCAN" in mapa_eval.columns:
            mapa_eval["CANTON_MAPA"] = mapa_eval["DPA_DESCAN"].map(normalizar_texto)
        else:
            raise KeyError(
                "El mapa de Galápagos debe contener la columna 'CANTON_MAPA' o 'DPA_DESCAN'."
            )

    # Caso borde: 0 registros insulares -> devolvemos estructura válida y consistente.
    if len(df_insular) == 0:
        df_vacio = _estandarizar_tipos_insulares(df_insular)
        df_vacio["canton_poligono_mapa"] = pd.Series(dtype="string")
        df_vacio["en_poligono_galapagos"] = pd.Series(dtype="bool")
        df_vacio["coincide_canton_mapa"] = pd.Series(dtype="bool")
        gdf_vacio = gpd.GeoDataFrame(
            df_vacio,
            geometry=gpd.GeoSeries([], crs=f"EPSG:{crs_epsg}"),
            crs=f"EPSG:{crs_epsg}",
        )
        if ruta_salida is not None:
            _exportar_referencia_galapagos_parquet(gdf_vacio, Path(ruta_salida))
        return gdf_vacio

    for col_coord in ("latitud", "longitud"):
        if col_coord not in df_insular.columns:
            raise KeyError(
                f"La columna '{col_coord}' no existe en el DataFrame insular. "
                f"Columnas disponibles: {list(df_insular.columns)}"
            )

    # ── 1. Conversión de coordenadas a float64 y tipado limpio ──
    df_limpio = _estandarizar_tipos_insulares(df_insular).reset_index(drop=True)
    df_limpio["_idx_insular"] = range(len(df_limpio))

    mascara_coord_valida = df_limpio["latitud"].notna() & df_limpio["longitud"].notna()
    n_total = len(df_limpio)
    n_coord_validas = int(mascara_coord_valida.sum())

    # ── 2. Creación de puntos EPSG:4326 y cruce espacial sjoin ──
    geometrias = gpd.points_from_xy(
        df_limpio["longitud"],
        df_limpio["latitud"],
        crs=f"EPSG:{crs_epsg}",
    )
    gdf_galapagos = gpd.GeoDataFrame(
        df_limpio,
        geometry=geometrias,
        crs=f"EPSG:{crs_epsg}",
    )

    # Preparamos columnas de auditoría espacial por defecto.
    canton_mapa_por_idx: dict[int, object] = {}

    if n_coord_validas > 0:
        gdf_validos = gdf_galapagos.loc[mascara_coord_valida].copy()
        cruce = gpd.sjoin(
            gdf_validos[["_idx_insular", "geometry"] + (["canton"] if "canton" in gdf_validos.columns else [])],
            mapa_eval[["CANTON_MAPA", "geometry"]],
            how="left",
            predicate="intersects",
        )

        # Si un punto tocara un borde compartido entre dos polígonos, priorizamos
        # la coincidencia con el cantón declarado antes de deduplicar por `_idx_insular`.
        if "canton" in cruce.columns:
            canton_decl_norm = cruce["canton"].astype("string").map(
                lambda v: normalizar_texto(v) if pd.notna(v) else None
            )
            cruce["_prioridad"] = (canton_decl_norm == cruce["CANTON_MAPA"]).astype(int)
            cruce = cruce.sort_values(by="_prioridad", ascending=False)

        cruce_unico = cruce.drop_duplicates(subset=["_idx_insular"], keep="first")
        canton_mapa_por_idx = dict(
            zip(cruce_unico["_idx_insular"], cruce_unico["CANTON_MAPA"])
        )

    gdf_galapagos["canton_poligono_mapa"] = (
        gdf_galapagos["_idx_insular"]
        .map(canton_mapa_por_idx)
        .astype("string")
    )
    gdf_galapagos["en_poligono_galapagos"] = (
        gdf_galapagos["canton_poligono_mapa"].notna().astype("bool")
    )

    if "canton" in gdf_galapagos.columns:
        canton_decl_series = gdf_galapagos["canton"].astype("string").map(
            lambda v: normalizar_texto(v) if pd.notna(v) else None
        )
        gdf_galapagos["coincide_canton_mapa"] = (
            gdf_galapagos["en_poligono_galapagos"]
            & (canton_decl_series == gdf_galapagos["canton_poligono_mapa"])
        ).astype("bool")
    else:
        gdf_galapagos["coincide_canton_mapa"] = gdf_galapagos["en_poligono_galapagos"].copy()

    gdf_galapagos = gdf_galapagos.drop(columns=["_idx_insular"])

    n_en_poligono = int(gdf_galapagos["en_poligono_galapagos"].sum())
    n_coincide = int(gdf_galapagos["coincide_canton_mapa"].sum())

    print(f"              Registros insulares evaluados: {n_total:,}")
    print(f"              Con coordenadas válidas:       {n_coord_validas:,}")
    print(f"              Intersectan polígono Galápagos:{n_en_poligono:,}")
    print(f"              Coinciden con cantón declarado:{n_coincide:,}")

    # ── 3. Exportación opcional de tabla limpia de referencia (separada de base continental) ──
    if ruta_salida is not None:
        _exportar_referencia_galapagos_parquet(gdf_galapagos, Path(ruta_salida))

    return gdf_galapagos


def _exportar_referencia_galapagos_parquet(
    gdf_galapagos: gpd.GeoDataFrame,
    ruta_salida: Path,
) -> Path:
    """Persiste la tabla limpia insular en Parquet estándar (sin columna geometry WKB)."""
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    df_export = pd.DataFrame(gdf_galapagos.drop(columns=["geometry"], errors="ignore"))
    df_export.to_parquet(
        ruta_salida,
        index=False,
        engine="pyarrow",
        compression="snappy",
    )
    tamanio_kb = ruta_salida.stat().st_size / 1024
    print(f"              Referencia insular guardada:   {ruta_salida} ({tamanio_kb:.1f} KB)")
    return ruta_salida


def construir_resumen_galapagos(
    datos_galapagos: pd.DataFrame | gpd.GeoDataFrame | None = None,
    mapa_galapagos: gpd.GeoDataFrame | None = None,
    ruta_referencia: Path | None = SALIDA_PARQUET_GALAPAGOS,
    ruta_mapa: Path | None = SALIDA_MAPA_GALAPAGOS,
    ruta_interim: Path | None = INTERIM_INSULAR_EXCLUIDO,
) -> dict:
    """
    Genera el diccionario de trazabilidad insular para `auditoria_pipeline.json` y `.md`.

    Mantiene estrictamente separado el resumen insular de las 3 ecuaciones de balance
    continental (`incluido_en_base_continental = False`).
    """
    df_ref: pd.DataFrame | None = None
    if datos_galapagos is not None:
        df_ref = pd.DataFrame(datos_galapagos.drop(columns=["geometry"], errors="ignore"))
    elif ruta_referencia is not None and Path(ruta_referencia).exists():
        df_ref = pd.read_parquet(ruta_referencia)
    elif ruta_interim is not None and Path(ruta_interim).exists():
        df_ref = pd.read_parquet(ruta_interim)

    if df_ref is None:
        return {}

    n_total = int(len(df_ref))
    if {"latitud", "longitud"}.issubset(df_ref.columns):
        lat_s = pd.to_numeric(df_ref["latitud"], errors="coerce")
        lon_s = pd.to_numeric(df_ref["longitud"], errors="coerce")
        n_coord_validas = int((lat_s.notna() & lon_s.notna()).sum())
    else:
        n_coord_validas = 0

    if "en_poligono_galapagos" in df_ref.columns:
        n_en_poligono = int(df_ref["en_poligono_galapagos"].fillna(False).astype(bool).sum())
    else:
        n_en_poligono = 0

    if "coincide_canton_mapa" in df_ref.columns:
        n_coincide = int(df_ref["coincide_canton_mapa"].fillna(False).astype(bool).sum())
    else:
        n_coincide = 0

    n_fuera_poligono = max(0, n_total - n_en_poligono)

    cantones_carto: list[str] = []
    if mapa_galapagos is not None and len(mapa_galapagos) > 0:
        col_c = "CANTON_MAPA" if "CANTON_MAPA" in mapa_galapagos.columns else "DPA_DESCAN"
        if col_c in mapa_galapagos.columns:
            cantones_carto = sorted(
                str(c) for c in mapa_galapagos[col_c].dropna().unique().tolist()
            )
    if not cantones_carto:
        cantones_carto = ["ISABELA", "SAN CRISTOBAL", "SANTA CRUZ"]

    conteo_por_canton: dict[str, int] = {}
    if "canton" in df_ref.columns and n_total > 0:
        vc_canton = df_ref["canton"].astype("string").dropna().value_counts().sort_index()
        conteo_por_canton = {str(k): int(v) for k, v in vc_canton.items()}

    conteo_por_anio: dict[str, int] = {}
    if "anio_hecho" in df_ref.columns and n_total > 0:
        anios_num = pd.to_numeric(df_ref["anio_hecho"], errors="coerce").dropna().astype(int)
        vc_anio = anios_num.value_counts().sort_index()
        conteo_por_anio = {str(int(k)): int(v) for k, v in vc_anio.items()}

    return {
        "incluido_en_base_continental": False,
        "registros_insulares_total": n_total,
        "registros_con_coordenadas_validas": n_coord_validas,
        "registros_validados_en_poligono": n_en_poligono,
        "registros_coincide_canton_mapa": n_coincide,
        "registros_fuera_poligono": n_fuera_poligono,
        "cantones_cartografia_galapagos": cantones_carto,
        "conteo_por_canton": conteo_por_canton,
        "conteo_por_anio": conteo_por_anio,
        "archivo_respaldo_interim": _formatear_ruta_relativa(ruta_interim),
        "archivo_referencia_procesado": _formatear_ruta_relativa(ruta_referencia),
        "ruta_mapa_diagnostico": _formatear_ruta_relativa(ruta_mapa),
    }


if __name__ == "__main__":
    gdf_ins = validar_registros_galapagos()
    print(f"\n[OK] Validación insular completada ({len(gdf_ins)} registros).")
