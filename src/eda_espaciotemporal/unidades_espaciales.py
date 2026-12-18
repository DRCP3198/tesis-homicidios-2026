"""Construccion de unidades espaciales, poblacion cantonal y tasas de homicidios (Fase 6A)."""

from __future__ import annotations

import argparse
import math
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from zipfile import BadZipFile

import geopandas as gpd
import openpyxl
import pandas as pd
import pyarrow as pa
from openpyxl.utils.exceptions import InvalidFileException
from pyogrio.errors import DataSourceError
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union
from shapely.validation import make_valid

from src.ingesta.config import (
    ANIO_MAXIMO,
    ARCHIVO_SHAPEFILE_CANTONES,
    MAPEO_CARACTERES_CORRUPTOS_SHP,
    MAPEO_ZONAS_NO_DELIMITADAS_SHP,
    PROCESSED_DIR,
    PROJECT_ROOT,
    PROVINCIA_INSULAR,
    RAW_DIR,
    REPORTS_DIR,
    SALIDA_PARQUET_FINAL,
)
from src.utils.texto import normalizar_texto

DEFAULT_EXCEL_PATH = (
    RAW_DIR / "variables_adicionales" / "Tabulado_cantonal_2010-2035_rev2024.xlsx"
)
DEFAULT_HOMI_PATH = SALIDA_PARQUET_FINAL
DEFAULT_SHP_PATH = ARCHIVO_SHAPEFILE_CANTONES
DEFAULT_OUTPUT_DIR = PROCESSED_DIR / "fase6a"
DEFAULT_REPORT_PATH = REPORTS_DIR / "eda" / "verificacion_poblacion_tasas.md"

ARCHIVO_POBLACION = "poblacion_cantonal_2010_2035.parquet"
ARCHIVO_TASAS_ANUAL = "tasas_homicidios_cantonal_anual.parquet"
ARCHIVO_TASAS_MENSUAL = "tasas_homicidios_cantonal_mensual.parquet"
ARCHIVO_GPKG_CONTINENTAL = "unidades_cantonales_continental.gpkg"
CAPA_GPKG_CONTINENTAL = "unidades_cantonales_continental"

ANIO_INICIO_POBLACION = 2010
ANIO_FIN_POBLACION = 2035
ANIO_FIN_ESTIMACION = 2022
ANIO_FIN_VENTANA_PLAN = 2023
ANIO_FIN_TASAS = ANIO_MAXIMO

DPA_PROVIN_GALAPAGOS = "20"
DPA_PROVIN_ZND = "90"
EPSG_SALIDA = 32717

NUM_PROVINCIAS_ESPERADAS = 24
NUM_CANTONES_TOTALES = 221
NUM_CANTONES_CONTINENTALES = 218
NUM_CANTONES_GALAPAGOS = 3
TOLERANCIA_ADITIVA_TASAS = 1e-9

COLUMNAS_TERRITORIALES = (
    "dpa_provin",
    "dpa_canton",
    "dpa_canton_shp",
    "provincia",
    "canton",
    "provincia_etiqueta",
    "canton_etiqueta",
)
COLUMNAS_GPKG = ("dpa_canton", "dpa_canton_shp", "geometry")
COLUMNAS_POBLACION = (
    *COLUMNAS_TERRITORIALES,
    "anio",
    "poblacion",
    "tipo_serie_poblacion",
    "es_galapagos",
)
COLUMNAS_TASAS_ANUAL = (
    *COLUMNAS_TERRITORIALES,
    "anio",
    "homicidios",
    "poblacion",
    "tasa_anual_100k",
    "tipo_serie_poblacion",
    "ventana_tesis",
)
COLUMNAS_TASAS_MENSUAL = (
    *COLUMNAS_TERRITORIALES,
    "anio",
    "mes",
    "periodo",
    "homicidios",
    "poblacion",
    "tasa_mensual_no_anualizada_100k",
    "tipo_serie_poblacion",
    "ventana_tesis",
)

MESES_ES_A_INT: MappingProxyType[str, int] = MappingProxyType(
    {
        "ENERO": 1,
        "FEBRERO": 2,
        "MARZO": 3,
        "ABRIL": 4,
        "MAYO": 5,
        "JUNIO": 6,
        "JULIO": 7,
        "AGOSTO": 8,
        "SEPTIEMBRE": 9,
        "OCTUBRE": 10,
        "NOVIEMBRE": 11,
        "DICIEMBRE": 12,
    }
)

PUENTE_LA_CONCORDIA: MappingProxyType[str, str] = MappingProxyType(
    {
        "dpa_canton_shp": "0808",
        "dpa_canton": "2302",
        "dpa_provin": "23",
        "provincia": "SANTO DOMINGO DE LOS TSACHILAS",
        "canton": "LA CONCORDIA",
    }
)

ALIAS_CANTONES_EXCEL: MappingProxyType[tuple[str, str], str] = MappingProxyType(
    {
        ("GUAYAS", "ALFREDO BAQUERIZO MORENO (JUJAN)"): "ALFREDO BAQUERIZO MORENO",
        ("GUAYAS", "CORONEL MARCELINO MARIDUENA"): "CRNEL. MARCELINO MARIDUENA",
        ("GUAYAS", "EL EMPALME"): "EMPALME",
        ("GUAYAS", "GENERAL ANTONIO ELIZALDE"): "GNRAL. ANTONIO ELIZALDE",
        ("ORELLANA", "FRANCISCO DE ORELLANA"): "ORELLANA",
        ("PICHINCHA", "DISTRITO METROPOLITANO DE QUITO"): "QUITO",
    }
)

_PATRON_ESPACIOS = re.compile(r"\s+")
_PATRON_DPA_PROVIN = re.compile(r"^\d{2}$")
_PATRON_DPA_CANTON = re.compile(r"^\d{4}$")


@dataclass(frozen=True)
class ResumenValidacion:
    total_homicidios: int
    max_error_aditivo_tasas: float
    cantones_sin_homicidios: tuple[str, ...]
    reglas_excel_aplicadas: tuple[tuple[str, str, str], ...]
    ex_znd_disueltas: tuple[tuple[str, str, str], ...]
    geometrias_reparadas_entrada: int
    geometrias_reparadas_post_dissolve: int
    homicidios_la_concordia: int


@dataclass(frozen=True)
class ResultadoUnidadesEspaciales:
    df_poblacion: pd.DataFrame
    df_tasas_anual: pd.DataFrame
    df_tasas_mensual: pd.DataFrame
    gdf_continental: gpd.GeoDataFrame
    validacion: ResumenValidacion
    reporte_markdown: str


def _limpiar_espacios(valor: object) -> str:
    if valor is None:
        return ""
    if isinstance(valor, float) and math.isnan(valor):
        return ""
    if not isinstance(valor, str):
        try:
            if pd.isna(valor):
                return ""
        except (TypeError, ValueError):
            pass
    texto = str(valor).replace("\xa0", " ")
    return _PATRON_ESPACIOS.sub(" ", texto).strip()


def _normalizar_clave(valor: object, *, reparar_shp: bool = False) -> str:
    texto = _limpiar_espacios(valor)
    if not texto:
        return ""
    if reparar_shp:
        for origen, destino in MAPEO_CARACTERES_CORRUPTOS_SHP.items():
            texto = texto.replace(origen, destino)
    return str(normalizar_texto(texto))


def _formatear_ruta_reporte(ruta: Path, base_alterna: Path | None = None) -> str:
    resuelta = ruta.resolve()
    base = (base_alterna if base_alterna is not None else PROJECT_ROOT).resolve()
    if resuelta.is_relative_to(base):
        return resuelta.relative_to(base).as_posix()
    return f"<externo>/{ruta.name}"


def _extraer_poligonos(geom: BaseGeometry) -> list[BaseGeometry]:
    if geom.is_empty:
        return []
    if geom.geom_type in {"Polygon", "MultiPolygon"}:
        return [geom]
    if geom.geom_type == "GeometryCollection":
        partes: list[BaseGeometry] = []
        for sub in geom.geoms:
            partes.extend(_extraer_poligonos(sub))
        return partes
    return []


def _asegurar_poligono(geom: BaseGeometry) -> BaseGeometry:
    if geom is None or geom.is_empty:
        raise ValueError("Se encontro una geometria vacia o nula en la capa cantonal.")
    reparada = geom if geom.is_valid else make_valid(geom)
    if reparada.geom_type == "GeometryCollection":
        poligonos = _extraer_poligonos(reparada)
        if not poligonos:
            raise ValueError(
                "La reparacion geometrica no produjo poligonos validos en la capa cantonal."
            )
        reparada = unary_union(poligonos)
    if (
        reparada.is_empty
        or not reparada.is_valid
        or reparada.geom_type not in {"Polygon", "MultiPolygon"}
    ):
        raise ValueError(
            f"La geometria resultante no es un poligono valido (tipo={reparada.geom_type})."
        )
    return reparada


def _formatear_codigo_dpa(valor: object, longitud: int) -> str:
    limpio = _limpiar_espacios(valor)
    if not limpio:
        return ""
    if limpio.isdigit():
        return limpio.zfill(longitud)
    return limpio


def _parsear_entero_exacto(valor: object, *, permitir_cero: bool = False) -> int | None:
    if valor is None or isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        entero = valor
    elif isinstance(valor, float):
        if not math.isfinite(valor) or not valor.is_integer():
            return None
        entero = int(valor)
    else:
        return None
    if permitir_cero:
        return entero if entero >= 0 else None
    return entero if entero > 0 else None


def _normalizar_serie_texto(serie: pd.Series) -> pd.Series:
    as_str = serie.astype("string")
    unicos = as_str.dropna().unique().tolist()
    mapa = {val: _normalizar_clave(val) for val in unicos}
    return as_str.map(mapa).astype("string")


def _a_ascii_seguro(texto: str) -> str:
    return texto.encode("ascii", errors="replace").decode("ascii")


def _cargar_catalogo_dpa_shapefile(
    shp_path: Path,
) -> tuple[pd.DataFrame, gpd.GeoDataFrame]:
    if not shp_path.exists():
        raise FileNotFoundError(f"No existe el shapefile requerido: {shp_path}")

    gdf_raw = gpd.read_file(shp_path)
    cols_requeridas = ("DPA_PROVIN", "DPA_DESPRO", "DPA_CANTON", "DPA_DESCAN")
    faltantes = [col for col in cols_requeridas if col not in gdf_raw.columns]
    if faltantes:
        raise ValueError(
            f"El shapefile no contiene las columnas requeridas: {', '.join(faltantes)}."
        )

    errores: list[str] = []
    if gdf_raw.crs is None or gdf_raw.crs.to_epsg() != EPSG_SALIDA:
        epsg_detectado = gdf_raw.crs.to_epsg() if gdf_raw.crs is not None else None
        errores.append(
            f"CRS invalido en shapefile: se esperaba EPSG:{EPSG_SALIDA}, se detecto {epsg_detectado}."
        )

    registros: list[dict[str, object]] = []
    znd_claves: list[str] = []
    for idx, row in gdf_raw[list(cols_requeridas)].iterrows():
        dpa_provin = _formatear_codigo_dpa(row["DPA_PROVIN"], 2)
        dpa_canton = _formatear_codigo_dpa(row["DPA_CANTON"], 4)
        provincia = _normalizar_clave(row["DPA_DESPRO"], reparar_shp=True)
        canton = _normalizar_clave(row["DPA_DESCAN"], reparar_shp=True)

        if not _PATRON_DPA_PROVIN.match(dpa_provin):
            errores.append(f"Fila {idx} del shapefile: DPA_PROVIN invalido ({row['DPA_PROVIN']!r}).")
        if not _PATRON_DPA_CANTON.match(dpa_canton):
            errores.append(f"Fila {idx} del shapefile: DPA_CANTON invalido ({row['DPA_CANTON']!r}).")
        if not provincia or not canton:
            errores.append(
                f"Fila {idx} del shapefile: DPA_DESPRO o DPA_DESCAN vacio ({dpa_canton!r})."
            )

        if dpa_provin == DPA_PROVIN_ZND:
            if canton not in MAPEO_ZONAS_NO_DELIMITADAS_SHP:
                errores.append(
                    f"Fila {idx} del shapefile: ex-ZND no mapeada ({dpa_canton}, {canton!r})."
                )
            else:
                znd_claves.append(canton)
            continue

        registros.append(
            {
                "dpa_provin": dpa_provin,
                "dpa_canton": dpa_canton,
                "dpa_canton_shp": dpa_canton,
                "provincia": provincia,
                "canton": canton,
            }
        )

    esperadas_znd = set(MAPEO_ZONAS_NO_DELIMITADAS_SHP.keys())
    if len(znd_claves) != len(esperadas_znd) or set(znd_claves) != esperadas_znd:
        errores.append(
            "El shapefile debe contener exactamente las 3 ex-ZND mapeadas "
            f"({sorted(esperadas_znd)}); se detectaron {sorted(znd_claves)}."
        )

    catalogo = pd.DataFrame(
        registros,
        columns=["dpa_provin", "dpa_canton", "dpa_canton_shp", "provincia", "canton"],
    )

    mask_lc = catalogo["dpa_canton_shp"] == PUENTE_LA_CONCORDIA["dpa_canton_shp"]
    if int(mask_lc.sum()) != 1:
        errores.append(
            "Se esperaba exactamente 1 fila para La Concordia "
            f"(dpa_canton_shp={PUENTE_LA_CONCORDIA['dpa_canton_shp']}); se hallaron {int(mask_lc.sum())}."
        )
    else:
        catalogo.loc[mask_lc, "dpa_provin"] = PUENTE_LA_CONCORDIA["dpa_provin"]
        catalogo.loc[mask_lc, "dpa_canton"] = PUENTE_LA_CONCORDIA["dpa_canton"]
        catalogo.loc[mask_lc, "provincia"] = PUENTE_LA_CONCORDIA["provincia"]
        catalogo.loc[mask_lc, "canton"] = PUENTE_LA_CONCORDIA["canton"]

    catalogo["es_galapagos"] = (catalogo["dpa_provin"] == DPA_PROVIN_GALAPAGOS).astype(bool)

    desajuste_gal = catalogo["es_galapagos"] != (catalogo["provincia"] == PROVINCIA_INSULAR)
    if bool(desajuste_gal.any()):
        errores.append(
            "Inconsistencia entre dpa_provin == '20' y provincia == PROVINCIA_INSULAR en shapefile."
        )

    for col in ("dpa_canton", "dpa_canton_shp"):
        dups = catalogo.loc[catalogo.duplicated(subset=[col], keep=False), col].tolist()
        if dups:
            errores.append(f"Duplicados en {col} del catalogo shapefile: {sorted(set(dups))}.")

    dups_par = catalogo.loc[catalogo.duplicated(subset=["provincia", "canton"], keep=False)]
    if not dups_par.empty:
        pares = sorted(set(zip(dups_par["provincia"], dups_par["canton"])))
        errores.append(f"Duplicados en (provincia, canton) del catalogo shapefile: {pares}.")

    n_total = len(catalogo)
    n_gal = int(catalogo["es_galapagos"].sum())
    n_cont = n_total - n_gal
    if n_total != NUM_CANTONES_TOTALES:
        errores.append(
            f"Catalogo shapefile esperado de {NUM_CANTONES_TOTALES} cantones; se obtuvieron {n_total}."
        )
    if n_gal != NUM_CANTONES_GALAPAGOS or n_cont != NUM_CANTONES_CONTINENTALES:
        errores.append(
            f"Distribucion territorial invalida: {n_cont} continentales y {n_gal} Galapagos "
            f"(esperado {NUM_CANTONES_CONTINENTALES}/{NUM_CANTONES_GALAPAGOS})."
        )

    pares_continentales = set(
        zip(
            catalogo.loc[~catalogo["es_galapagos"], "provincia"],
            catalogo.loc[~catalogo["es_galapagos"], "canton"],
        )
    )
    for clave_znd, (prov_dest, canton_dest, _sustento) in MAPEO_ZONAS_NO_DELIMITADAS_SHP.items():
        if (prov_dest, canton_dest) not in pares_continentales:
            errores.append(
                f"Destino continental inexistente para ex-ZND {clave_znd!r}: ({prov_dest}, {canton_dest})."
            )

    if errores:
        raise ValueError("Errores al validar shapefile cantonal:\n- " + "\n- ".join(errores))

    for col in ("dpa_provin", "dpa_canton", "dpa_canton_shp", "provincia", "canton"):
        catalogo[col] = catalogo[col].astype("string")
    catalogo = catalogo.sort_values("dpa_canton").reset_index(drop=True)
    return catalogo, gdf_raw


def _leer_poblacion_excel(
    excel_path: Path,
    catalogo_dpa_shp: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, tuple[tuple[str, str, str], ...]]:
    if not excel_path.exists():
        raise FileNotFoundError(f"No existe el archivo Excel requerido: {excel_path}")

    anios_esperados = list(range(ANIO_INICIO_POBLACION, ANIO_FIN_POBLACION + 1))
    catalogo_por_par: dict[tuple[str, str], dict[str, object]] = {
        (str(row.provincia), str(row.canton)): {
            "dpa_provin": str(row.dpa_provin),
            "dpa_canton": str(row.dpa_canton),
            "dpa_canton_shp": str(row.dpa_canton_shp),
            "provincia": str(row.provincia),
            "canton": str(row.canton),
            "es_galapagos": bool(row.es_galapagos),
        }
        for row in catalogo_dpa_shp.itertuples(index=False)
    }

    errores: list[str] = []
    provincias_vistas: set[str] = set()
    cantones_vistos: set[str] = set()
    reglas_usadas_conteo: dict[tuple[str, str], int] = {k: 0 for k in ALIAS_CANTONES_EXCEL}
    reglas_aplicadas: list[tuple[str, str, str]] = []
    filas_poblacion: list[dict[str, object]] = []
    filas_dimension: list[dict[str, object]] = []

    wb = openpyxl.load_workbook(excel_path, read_only=True, data_only=True)
    try:
        hojas_provinciales = [
            nombre for nombre in wb.sheetnames if _normalizar_clave(nombre) != "INDICE"
        ]
        if len(hojas_provinciales) != NUM_PROVINCIAS_ESPERADAS:
            errores.append(
                f"Se esperaban {NUM_PROVINCIAS_ESPERADAS} hojas provinciales (sin Indice); "
                f"se encontraron {len(hojas_provinciales)}."
            )

        for nombre_hoja in hojas_provinciales:
            ws = wb[nombre_hoja]
            ws.reset_dimensions()
            filas = list(ws.iter_rows(min_row=1, min_col=1, max_col=29, values_only=True))
            if len(filas) < 16:
                errores.append(f"Hoja '{nombre_hoja}': contiene menos de 16 filas ({len(filas)}).")
                continue

            def _pad(fila: tuple[object, ...]) -> tuple[object, ...]:
                if len(fila) >= 29:
                    return fila
                return fila + (None,) * (29 - len(fila))

            filas_pad = [_pad(f) for f in filas]

            for idx_fila, fila in enumerate(filas_pad, start=1):
                if _limpiar_espacios(fila[28]) != "":
                    errores.append(
                        f"Hoja '{nombre_hoja}', fila {idx_fila}: valor inesperado en columna AC ({fila[28]!r})."
                    )

            provincia_etiqueta = _limpiar_espacios(filas_pad[10][1])
            provincia_norm = _normalizar_clave(provincia_etiqueta)
            provincia_b15_norm = _normalizar_clave(filas_pad[14][1])
            if not provincia_norm:
                errores.append(f"Hoja '{nombre_hoja}': celda B11 vacia.")
            elif provincia_norm != provincia_b15_norm:
                errores.append(
                    f"Hoja '{nombre_hoja}': B11 ({provincia_norm!r}) != B15 ({provincia_b15_norm!r})."
                )
            elif provincia_norm in provincias_vistas:
                errores.append(f"Hoja '{nombre_hoja}': provincia duplicada ({provincia_norm!r}).")
            else:
                provincias_vistas.add(provincia_norm)

            fila13 = filas_pad[12]
            c13_norm = _normalizar_clave(fila13[2])
            p13_norm = _normalizar_clave(fila13[15])
            if c13_norm != "ESTIMACION":
                errores.append(
                    f"Hoja '{nombre_hoja}': ancla C13 invalida ({fila13[2]!r}, esperado 'Estimacion')."
                )
            if p13_norm != "PROYECCION":
                errores.append(
                    f"Hoja '{nombre_hoja}': ancla P13 invalida ({fila13[15]!r}, esperado 'Proyeccion')."
                )
            for col_idx in range(3, 15):
                if _limpiar_espacios(fila13[col_idx]) != "":
                    errores.append(
                        f"Hoja '{nombre_hoja}': celda intermedia no vacia en fila 13, columna {col_idx + 1}."
                    )
            for col_idx in range(16, 28):
                if _limpiar_espacios(fila13[col_idx]) != "":
                    errores.append(
                        f"Hoja '{nombre_hoja}': celda intermedia no vacia en fila 13, columna {col_idx + 1}."
                    )

            tipos_por_offset: list[str] = []
            ultimo_tipo = ""
            for col_idx in range(2, 28):
                norm_celda = _normalizar_clave(fila13[col_idx])
                if norm_celda == "ESTIMACION":
                    ultimo_tipo = "estimacion"
                elif norm_celda == "PROYECCION":
                    ultimo_tipo = "proyeccion"
                tipos_por_offset.append(ultimo_tipo)

            fila14 = filas_pad[13]
            anios_hoja = [_parsear_entero_exacto(fila14[col_idx]) for col_idx in range(2, 28)]
            if anios_hoja != anios_esperados:
                errores.append(
                    f"Hoja '{nombre_hoja}': fila 14 no coincide con los anios {ANIO_INICIO_POBLACION}..{ANIO_FIN_POBLACION}."
                )

            fila15 = filas_pad[14]
            totales_prov: list[int | None] = [
                _parsear_entero_exacto(fila15[col_idx]) for col_idx in range(2, 28)
            ]
            totales_validos = True
            for offset, total_val in enumerate(totales_prov):
                if total_val is None:
                    totales_validos = False
                    errores.append(
                        f"Hoja '{nombre_hoja}', fila 15, anio {anios_esperados[offset]}: "
                        f"total provincial invalido ({fila15[2 + offset]!r})."
                    )

            fin_tabla = False
            cantones_en_hoja = 0
            sumas_cantones = [0] * len(anios_esperados)
            cantones_numericos_validos = True

            for idx_cero in range(15, len(filas_pad)):
                num_fila = idx_cero + 1
                fila = filas_pad[idx_cero]
                b_limpio = _limpiar_espacios(fila[1])

                if not fin_tabla:
                    if b_limpio == "":
                        fin_tabla = True
                        for col_idx in range(2, 29):
                            if _limpiar_espacios(fila[col_idx]) != "":
                                errores.append(
                                    f"Hoja '{nombre_hoja}', fila {num_fila}, col {col_idx + 1}: "
                                    "celda no vacia en primera fila vacia de la tabla."
                                )
                        continue

                    cantones_en_hoja += 1
                    canton_etiqueta = b_limpio
                    canton_excel_norm = _normalizar_clave(canton_etiqueta)
                    clave_alias = (provincia_norm, canton_excel_norm)
                    if clave_alias in ALIAS_CANTONES_EXCEL:
                        canton_canonico = ALIAS_CANTONES_EXCEL[clave_alias]
                        reglas_usadas_conteo[clave_alias] += 1
                        reglas_aplicadas.append((provincia_norm, canton_excel_norm, canton_canonico))
                    else:
                        canton_canonico = canton_excel_norm

                    info_cat = catalogo_por_par.get((provincia_norm, canton_canonico))
                    if info_cat is None:
                        errores.append(
                            f"Hoja '{nombre_hoja}', fila {num_fila}: canton no reconocido "
                            f"({provincia_norm!r}, {canton_excel_norm!r})."
                        )
                    else:
                        dpa_canton = str(info_cat["dpa_canton"])
                        if dpa_canton in cantones_vistos:
                            errores.append(
                                f"Hoja '{nombre_hoja}', fila {num_fila}: dpa_canton duplicado ({dpa_canton})."
                            )
                        else:
                            cantones_vistos.add(dpa_canton)

                    valores_fila: list[int] = []
                    fila_ok = True
                    for offset, anio in enumerate(anios_esperados):
                        val_int = _parsear_entero_exacto(fila[2 + offset])
                        if val_int is None:
                            fila_ok = False
                            cantones_numericos_validos = False
                            errores.append(
                                f"Hoja '{nombre_hoja}', fila {num_fila}, anio {anio}: "
                                f"poblacion invalida ({fila[2 + offset]!r})."
                            )
                        else:
                            sumas_cantones[offset] += val_int
                            valores_fila.append(val_int)

                    if info_cat is not None and fila_ok:
                        registro_dim = {
                            "dpa_provin": info_cat["dpa_provin"],
                            "dpa_canton": info_cat["dpa_canton"],
                            "dpa_canton_shp": info_cat["dpa_canton_shp"],
                            "provincia": info_cat["provincia"],
                            "canton": info_cat["canton"],
                            "provincia_etiqueta": provincia_etiqueta,
                            "canton_etiqueta": canton_etiqueta,
                            "es_galapagos": info_cat["es_galapagos"],
                        }
                        filas_dimension.append(registro_dim)
                        for offset, anio in enumerate(anios_esperados):
                            tipo_esperado = (
                                "estimacion" if anio <= ANIO_FIN_ESTIMACION else "proyeccion"
                            )
                            tipo_serie = tipos_por_offset[offset]
                            if tipo_serie != tipo_esperado:
                                errores.append(
                                    f"Hoja '{nombre_hoja}', anio {anio}: tipo_serie_poblacion "
                                    f"({tipo_serie!r}) != esperado ({tipo_esperado!r})."
                                )
                            filas_poblacion.append(
                                {
                                    "dpa_provin": info_cat["dpa_provin"],
                                    "dpa_canton": info_cat["dpa_canton"],
                                    "dpa_canton_shp": info_cat["dpa_canton_shp"],
                                    "provincia": info_cat["provincia"],
                                    "canton": info_cat["canton"],
                                    "provincia_etiqueta": provincia_etiqueta,
                                    "canton_etiqueta": canton_etiqueta,
                                    "anio": anio,
                                    "poblacion": valores_fila[offset],
                                    "tipo_serie_poblacion": tipo_serie,
                                    "es_galapagos": info_cat["es_galapagos"],
                                }
                            )
                else:
                    for col_idx in range(1, 29):
                        if _limpiar_espacios(fila[col_idx]) != "":
                            errores.append(
                                f"Hoja '{nombre_hoja}', fila {num_fila}, col {col_idx + 1}: "
                                "celda no vacia posterior al fin de la tabla cantonal."
                            )

            if cantones_en_hoja < 1:
                errores.append(
                    f"Hoja '{nombre_hoja}': no se encontraron filas cantonales desde la fila 16."
                )
            elif totales_validos and cantones_numericos_validos:
                for offset, anio in enumerate(anios_esperados):
                    esperado_prov = totales_prov[offset]
                    if esperado_prov is not None and sumas_cantones[offset] != esperado_prov:
                        errores.append(
                            f"Hoja '{nombre_hoja}', anio {anio}: descuadre fila 15 "
                            f"({esperado_prov}) != suma cantones ({sumas_cantones[offset]})."
                        )
    finally:
        wb.close()

    for regla, usos in sorted(reglas_usadas_conteo.items()):
        if usos != 1:
            errores.append(
                f"Cobertura biyectiva incumplida para ALIAS_CANTONES_EXCEL {regla}: usos={usos} (esperado 1)."
            )

    esperados_dpa = set(catalogo_dpa_shp["dpa_canton"].astype(str))
    faltantes_dpa = sorted(esperados_dpa - cantones_vistos)
    extras_dpa = sorted(cantones_vistos - esperados_dpa)
    if faltantes_dpa:
        errores.append(f"Cantones faltantes en Excel respecto al catalogo DPA: {faltantes_dpa}.")
    if extras_dpa:
        errores.append(f"Cantones extras en Excel respecto al catalogo DPA: {extras_dpa}.")

    if errores:
        raise ValueError("Errores al leer/validar Excel de poblacion:\n- " + "\n- ".join(errores))

    dimension_221 = pd.DataFrame(filas_dimension, columns=[*COLUMNAS_TERRITORIALES, "es_galapagos"])
    for col in COLUMNAS_TERRITORIALES:
        dimension_221[col] = dimension_221[col].astype("string")
    dimension_221["es_galapagos"] = dimension_221["es_galapagos"].astype(bool)
    dimension_221 = dimension_221.sort_values("dpa_canton").reset_index(drop=True)

    df_poblacion = pd.DataFrame(filas_poblacion, columns=list(COLUMNAS_POBLACION))
    for col in (*COLUMNAS_TERRITORIALES, "tipo_serie_poblacion"):
        df_poblacion[col] = df_poblacion[col].astype("string")
    df_poblacion["anio"] = df_poblacion["anio"].astype("int64")
    df_poblacion["poblacion"] = df_poblacion["poblacion"].astype("int64")
    df_poblacion["es_galapagos"] = df_poblacion["es_galapagos"].astype(bool)
    df_poblacion = df_poblacion.sort_values(["dpa_canton", "anio"]).reset_index(drop=True)

    return df_poblacion, dimension_221, tuple(sorted(reglas_aplicadas))


def _conciliar_homicidios(
    homi_path: Path,
    dimension_221: pd.DataFrame,
) -> tuple[pd.DataFrame, int]:
    if not homi_path.exists():
        raise FileNotFoundError(f"No existe el archivo de homicidios requerido: {homi_path}")

    df_raw = pd.read_parquet(homi_path)
    cols_requeridas = ("fecha_hecho", "anio_hecho", "mes_hecho", "provincia", "canton")
    faltantes = [col for col in cols_requeridas if col not in df_raw.columns]
    if faltantes:
        raise ValueError(
            f"El archivo de homicidios no contiene las columnas requeridas: {', '.join(faltantes)}."
        )

    errores: list[str] = []
    es_fecha_dt = pd.api.types.is_datetime64_any_dtype(df_raw["fecha_hecho"])
    if not es_fecha_dt:
        errores.append(
            f"La columna fecha_hecho debe ser datetime64; se detecto {df_raw['fecha_hecho'].dtype}."
        )

    for col in cols_requeridas:
        nulos = int(df_raw[col].isna().sum())
        if nulos > 0:
            errores.append(f"La columna {col} contiene {nulos} valores nulos/NaT.")

    mes_norm = _normalizar_serie_texto(df_raw["mes_hecho"])
    prov_norm = _normalizar_serie_texto(df_raw["provincia"])
    canton_norm = _normalizar_serie_texto(df_raw["canton"])

    for nombre, serie in (("mes_hecho", mes_norm), ("provincia", prov_norm), ("canton", canton_norm)):
        vacios = int((serie.notna() & (serie == "")).sum())
        if vacios > 0:
            errores.append(f"La columna {nombre} contiene {vacios} cadenas vacias.")

    mes_int = mes_norm.map(MESES_ES_A_INT).astype("Int64")
    mask_mes_invalido = mes_norm.notna() & (mes_norm != "") & mes_int.isna()
    if bool(mask_mes_invalido.any()):
        valores_inv = sorted(mes_norm.loc[mask_mes_invalido].unique().tolist())
        errores.append(f"Valores de mes_hecho fuera del dominio espanol: {valores_inv}.")

    anio_num = pd.to_numeric(df_raw["anio_hecho"], errors="coerce")
    no_numericos = int((df_raw["anio_hecho"].notna() & anio_num.isna()).sum())
    if no_numericos > 0:
        errores.append(f"La columna anio_hecho contiene {no_numericos} valores no numericos.")
    no_enteros = int((anio_num.notna() & ((anio_num % 1) != 0)).sum())
    if no_enteros > 0:
        errores.append(f"La columna anio_hecho contiene {no_enteros} valores no enteros.")
    anio_int = anio_num.where(anio_num.isna() | ((anio_num % 1) == 0)).astype("Int64")

    if es_fecha_dt:
        mask_anio = df_raw["fecha_hecho"].notna() & anio_int.notna()
        if bool(mask_anio.any()):
            descuadre_anio = int(
                (
                    df_raw.loc[mask_anio, "fecha_hecho"].dt.year
                    != anio_int.loc[mask_anio].astype("int64")
                ).sum()
            )
            if descuadre_anio > 0:
                errores.append(
                    f"Inconsistencia temporal: {descuadre_anio} filas con fecha_hecho.dt.year != anio_hecho."
                )

        mask_mes = df_raw["fecha_hecho"].notna() & mes_int.notna()
        if bool(mask_mes.any()):
            descuadre_mes = int(
                (
                    df_raw.loc[mask_mes, "fecha_hecho"].dt.month
                    != mes_int.loc[mask_mes].astype("int64")
                ).sum()
            )
            if descuadre_mes > 0:
                errores.append(
                    f"Inconsistencia temporal: {descuadre_mes} filas con fecha_hecho.dt.month != mes_hecho."
                )

    anios_validos = anio_int.dropna()
    if not anios_validos.empty:
        fuera_rango = anios_validos[
            (anios_validos < ANIO_INICIO_POBLACION) | (anios_validos > ANIO_FIN_TASAS)
        ]
        if not fuera_rango.empty:
            errores.append(
                f"Anios de homicidios fuera del rango {ANIO_INICIO_POBLACION}..{ANIO_FIN_TASAS}: "
                f"{sorted(fuera_rango.astype(int).unique().tolist())}."
            )

    trabajo = pd.DataFrame(
        {
            "provincia": prov_norm,
            "canton": canton_norm,
            "anio": anio_int,
            "mes": mes_int,
        }
    )
    dim_cruce = dimension_221[["provincia", "canton", "dpa_canton", "es_galapagos"]].copy()
    cruzado = trabajo.merge(
        dim_cruce,
        on=["provincia", "canton"],
        how="left",
        validate="many_to_one",
    )

    sin_emparejar = cruzado["dpa_canton"].isna()
    if bool(sin_emparejar.any()):
        pares_no_map = sorted(
            set(
                zip(
                    cruzado.loc[sin_emparejar, "provincia"].fillna("<NA>").astype(str),
                    cruzado.loc[sin_emparejar, "canton"].fillna("<NA>").astype(str),
                )
            )
        )
        errores.append(
            f"{int(sin_emparejar.sum())} registros de homicidios sin emparejar contra dimension_221: "
            f"{pares_no_map}."
        )

    en_galapagos = cruzado["es_galapagos"].astype("boolean").fillna(False).astype(bool)
    if bool(en_galapagos.any()):
        cantones_gal = sorted(cruzado.loc[en_galapagos, "dpa_canton"].astype(str).unique().tolist())
        errores.append(
            f"{int(en_galapagos.sum())} registros de homicidios mapeados a Galapagos: {cantones_gal}."
        )

    if errores:
        raise ValueError("Errores al conciliar homicidios:\n- " + "\n- ".join(errores))

    homicidios_la_concordia = int(
        (cruzado["dpa_canton"] == PUENTE_LA_CONCORDIA["dpa_canton"]).sum()
    )
    df_homologado = cruzado[["dpa_canton", "anio", "mes"]].copy()
    df_homologado["dpa_canton"] = df_homologado["dpa_canton"].astype("string")
    df_homologado["anio"] = df_homologado["anio"].astype("int64")
    df_homologado["mes"] = df_homologado["mes"].astype("int64")
    return df_homologado, homicidios_la_concordia


def _construir_paneles_tasas(
    df_poblacion: pd.DataFrame,
    df_homi_homologado: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    pob_cont = (
        df_poblacion.loc[
            (~df_poblacion["es_galapagos"])
            & (df_poblacion["anio"].between(ANIO_INICIO_POBLACION, ANIO_FIN_TASAS))
        ]
        .drop(columns=["es_galapagos"])
        .copy()
    )
    pob_cont["ventana_tesis"] = pd.Series(
        "plan_2010_2023", index=pob_cont.index, dtype="string"
    ).where(pob_cont["anio"] <= ANIO_FIN_VENTANA_PLAN, "extension_2024").astype("string")

    conteo_anual = (
        df_homi_homologado.groupby(["dpa_canton", "anio"], observed=True)
        .size()
        .rename("homicidios")
        .reset_index()
    )
    df_anual = pob_cont.merge(
        conteo_anual,
        on=["dpa_canton", "anio"],
        how="left",
        validate="one_to_one",
    )
    df_anual["homicidios"] = df_anual["homicidios"].fillna(0).astype("int64")
    df_anual["tasa_anual_100k"] = (
        (df_anual["homicidios"] / df_anual["poblacion"]) * 100_000.0
    ).astype("float64")
    for col in (*COLUMNAS_TERRITORIALES, "tipo_serie_poblacion", "ventana_tesis"):
        df_anual[col] = df_anual[col].astype("string")
    df_anual["anio"] = df_anual["anio"].astype("int64")
    df_anual["poblacion"] = df_anual["poblacion"].astype("int64")
    df_anual = (
        df_anual[list(COLUMNAS_TASAS_ANUAL)]
        .sort_values(["dpa_canton", "anio"])
        .reset_index(drop=True)
    )

    df_meses = pd.DataFrame({"mes": pd.Series(range(1, 13), dtype="int64")})
    base_mensual = pob_cont.merge(df_meses, how="cross")
    conteo_mensual = (
        df_homi_homologado.groupby(["dpa_canton", "anio", "mes"], observed=True)
        .size()
        .rename("homicidios")
        .reset_index()
    )
    df_mensual = base_mensual.merge(
        conteo_mensual,
        on=["dpa_canton", "anio", "mes"],
        how="left",
        validate="one_to_one",
    )
    df_mensual["homicidios"] = df_mensual["homicidios"].fillna(0).astype("int64")
    df_mensual["tasa_mensual_no_anualizada_100k"] = (
        (df_mensual["homicidios"] / df_mensual["poblacion"]) * 100_000.0
    ).astype("float64")
    df_mensual["periodo"] = (
        df_mensual["anio"].astype("string")
        + "-"
        + df_mensual["mes"].astype("string").str.zfill(2)
    ).astype("string")
    for col in (*COLUMNAS_TERRITORIALES, "periodo", "tipo_serie_poblacion", "ventana_tesis"):
        df_mensual[col] = df_mensual[col].astype("string")
    df_mensual["anio"] = df_mensual["anio"].astype("int64")
    df_mensual["mes"] = df_mensual["mes"].astype("int64")
    df_mensual["poblacion"] = df_mensual["poblacion"].astype("int64")
    df_mensual = (
        df_mensual[list(COLUMNAS_TASAS_MENSUAL)]
        .sort_values(["dpa_canton", "anio", "mes"])
        .reset_index(drop=True)
    )

    return df_anual, df_mensual


def _construir_capa_continental_gpkg(
    gdf_raw: gpd.GeoDataFrame,
    dimension_221: pd.DataFrame,
) -> tuple[gpd.GeoDataFrame, tuple[tuple[str, str, str], ...], int, int]:
    if gdf_raw.crs is None or gdf_raw.crs.to_epsg() != EPSG_SALIDA:
        epsg_detectado = gdf_raw.crs.to_epsg() if gdf_raw.crs is not None else None
        raise ValueError(
            f"CRS invalido en gdf_raw: se esperaba EPSG:{EPSG_SALIDA}, se detecto {epsg_detectado}."
        )

    gdf = gdf_raw.copy()
    geometrias_reparadas_entrada = 0
    geoms_limpias: list[BaseGeometry] = []
    for geom in gdf.geometry:
        necesita_reparar = (
            geom is None
            or geom.is_empty
            or not geom.is_valid
            or geom.geom_type not in {"Polygon", "MultiPolygon"}
        )
        if necesita_reparar:
            geometrias_reparadas_entrada += 1
        geoms_limpias.append(_asegurar_poligono(geom))
    gdf = gdf.set_geometry(geoms_limpias, crs=gdf_raw.crs)

    dim_cont = dimension_221.loc[~dimension_221["es_galapagos"]].copy()
    lookup_cont: dict[tuple[str, str], str] = {
        (str(row.provincia), str(row.canton)): str(row.dpa_canton)
        for row in dim_cont.itertuples(index=False)
    }

    dpa_provin_lista = [_formatear_codigo_dpa(v, 2) for v in gdf["DPA_PROVIN"]]
    dpa_canton_lista = [_formatear_codigo_dpa(v, 4) for v in gdf["DPA_CANTON"]]
    canton_norm_lista = [_normalizar_clave(v, reparar_shp=True) for v in gdf["DPA_DESCAN"]]

    ex_znd_disueltas: list[tuple[str, str, str]] = []
    dpa_asignado: list[str] = []
    conservar_fila: list[bool] = []

    for dpa_prov, dpa_cant, cant_norm in zip(dpa_provin_lista, dpa_canton_lista, canton_norm_lista):
        if dpa_prov == DPA_PROVIN_GALAPAGOS:
            dpa_asignado.append(dpa_cant)
            conservar_fila.append(False)
            continue

        if dpa_prov == DPA_PROVIN_ZND:
            if cant_norm not in MAPEO_ZONAS_NO_DELIMITADAS_SHP:
                raise ValueError(
                    f"Poligono ex-ZND no mapeado en MAPEO_ZONAS_NO_DELIMITADAS_SHP: ({dpa_cant}, {cant_norm!r})."
                )
            prov_dest, canton_dest, _sustento = MAPEO_ZONAS_NO_DELIMITADAS_SHP[cant_norm]
            dpa_dest = lookup_cont.get((prov_dest, canton_dest))
            if dpa_dest is None:
                raise ValueError(
                    f"Destino continental inexistente para ex-ZND {cant_norm!r}: ({prov_dest}, {canton_dest})."
                )
            ex_znd_disueltas.append((dpa_cant, cant_norm, dpa_dest))
            dpa_asignado.append(dpa_dest)
            conservar_fila.append(True)
            continue

        if dpa_cant == PUENTE_LA_CONCORDIA["dpa_canton_shp"]:
            dpa_asignado.append(PUENTE_LA_CONCORDIA["dpa_canton"])
        else:
            dpa_asignado.append(dpa_cant)
        conservar_fila.append(True)

    gdf["dpa_canton"] = pd.Series(dpa_asignado, index=gdf.index, dtype="string")
    gdf_filtrado = gdf.loc[conservar_fila, ["dpa_canton", "geometry"]].copy()
    gdf_disuelto = gdf_filtrado.dissolve(by="dpa_canton", as_index=False)

    geometrias_reparadas_post_dissolve = 0
    geoms_post: list[BaseGeometry] = []
    for geom in gdf_disuelto.geometry:
        necesita_reparar = (
            geom is None
            or geom.is_empty
            or not geom.is_valid
            or geom.geom_type not in {"Polygon", "MultiPolygon"}
        )
        if necesita_reparar:
            geometrias_reparadas_post_dissolve += 1
        geoms_post.append(_asegurar_poligono(geom))
    gdf_disuelto = gdf_disuelto.set_geometry(geoms_post, crs=gdf_raw.crs)

    puente_shp = dim_cont[["dpa_canton", "dpa_canton_shp"]].copy()
    gdf_final = gdf_disuelto.merge(
        puente_shp,
        on="dpa_canton",
        how="left",
        validate="one_to_one",
    )
    gdf_final["dpa_canton"] = gdf_final["dpa_canton"].astype("string")
    gdf_final["dpa_canton_shp"] = gdf_final["dpa_canton_shp"].astype("string")
    gdf_final = gdf_final[list(COLUMNAS_GPKG)].sort_values("dpa_canton").reset_index(drop=True)
    gdf_final = gpd.GeoDataFrame(gdf_final, geometry="geometry", crs=gdf_raw.crs)

    return (
        gdf_final,
        tuple(sorted(ex_znd_disueltas)),
        geometrias_reparadas_entrada,
        geometrias_reparadas_post_dissolve,
    )


def _validar_invariantes_cruzados(
    df_poblacion: pd.DataFrame,
    df_tasas_anual: pd.DataFrame,
    df_tasas_mensual: pd.DataFrame,
    gdf_continental: gpd.GeoDataFrame,
    df_homi_homologado: pd.DataFrame,
    catalogo_dpa_shp: pd.DataFrame,
    *,
    reglas_excel_aplicadas: tuple[tuple[str, str, str], ...],
    ex_znd_disueltas: tuple[tuple[str, str, str], ...],
    geometrias_reparadas_entrada: int,
    geometrias_reparadas_post_dissolve: int,
    homicidios_la_concordia: int,
) -> ResumenValidacion:
    errores: list[str] = []

    n_anios_pob = ANIO_FIN_POBLACION - ANIO_INICIO_POBLACION + 1
    n_anios_tasas = ANIO_FIN_TASAS - ANIO_INICIO_POBLACION + 1
    esperado_pob = NUM_CANTONES_TOTALES * n_anios_pob
    esperado_anual = NUM_CANTONES_CONTINENTALES * n_anios_tasas
    esperado_mensual = NUM_CANTONES_CONTINENTALES * n_anios_tasas * 12

    if len(df_poblacion) != esperado_pob:
        errores.append(f"Cardinalidad df_poblacion invalida: {len(df_poblacion)} != {esperado_pob}.")
    if len(df_tasas_anual) != esperado_anual:
        errores.append(
            f"Cardinalidad df_tasas_anual invalida: {len(df_tasas_anual)} != {esperado_anual}."
        )
    if len(df_tasas_mensual) != esperado_mensual:
        errores.append(
            f"Cardinalidad df_tasas_mensual invalida: {len(df_tasas_mensual)} != {esperado_mensual}."
        )
    if len(gdf_continental) != NUM_CANTONES_CONTINENTALES:
        errores.append(
            f"Cardinalidad gdf_continental invalida: {len(gdf_continental)} != {NUM_CANTONES_CONTINENTALES}."
        )

    for nombre, df_obj, cols_esp in (
        ("df_poblacion", df_poblacion, COLUMNAS_POBLACION),
        ("df_tasas_anual", df_tasas_anual, COLUMNAS_TASAS_ANUAL),
        ("df_tasas_mensual", df_tasas_mensual, COLUMNAS_TASAS_MENSUAL),
        ("gdf_continental", gdf_continental, COLUMNAS_GPKG),
    ):
        if tuple(df_obj.columns) != cols_esp:
            errores.append(
                f"Esquema de columnas invalido en {nombre}: {tuple(df_obj.columns)} != {cols_esp}."
            )
        nulos_total = int(df_obj.isna().sum().sum())
        if nulos_total > 0:
            errores.append(f"Se detectaron {nulos_total} valores nulos en {nombre}.")

    for nombre, df_obj, llave in (
        ("df_poblacion", df_poblacion, ["dpa_canton", "anio"]),
        ("df_tasas_anual", df_tasas_anual, ["dpa_canton", "anio"]),
        ("df_tasas_mensual", df_tasas_mensual, ["dpa_canton", "anio", "mes"]),
        ("gdf_continental", gdf_continental, ["dpa_canton"]),
    ):
        dups = int(df_obj.duplicated(subset=llave).sum())
        if dups > 0:
            errores.append(f"Se detectaron {dups} llaves duplicadas en {nombre} ({llave}).")

    for nombre, df_obj in (
        ("df_poblacion", df_poblacion),
        ("df_tasas_anual", df_tasas_anual),
        ("df_tasas_mensual", df_tasas_mensual),
    ):
        if bool((df_obj["poblacion"] <= 0).any()):
            errores.append(f"Se detectaron poblaciones <= 0 en {nombre}.")

    for nombre, df_obj, col_tasa in (
        ("df_tasas_anual", df_tasas_anual, "tasa_anual_100k"),
        ("df_tasas_mensual", df_tasas_mensual, "tasa_mensual_no_anualizada_100k"),
    ):
        if bool((df_obj["homicidios"] < 0).any()):
            errores.append(f"Se detectaron homicidios negativos en {nombre}.")
        if bool((df_obj[col_tasa] < 0).any()):
            errores.append(f"Se detectaron tasas negativas en {nombre}.{col_tasa}.")

    total_homi_raw = int(len(df_homi_homologado))
    total_homi_anual = int(df_tasas_anual["homicidios"].sum())
    total_homi_mensual = int(df_tasas_mensual["homicidios"].sum())
    if total_homi_anual != total_homi_raw:
        errores.append(
            f"Conservacion anual rota: sum(anual)={total_homi_anual} != homicidios={total_homi_raw}."
        )
    if total_homi_mensual != total_homi_raw:
        errores.append(
            f"Conservacion mensual rota: sum(mensual)={total_homi_mensual} != homicidios={total_homi_raw}."
        )

    cierre_mensual = (
        df_tasas_mensual.groupby(["dpa_canton", "anio"], observed=True)
        .agg(
            homicidios_mes=("homicidios", "sum"),
            tasa_mes_sum=("tasa_mensual_no_anualizada_100k", "sum"),
        )
        .reset_index()
    )
    comparacion = df_tasas_anual[["dpa_canton", "anio", "homicidios", "tasa_anual_100k"]].merge(
        cierre_mensual,
        on=["dpa_canton", "anio"],
        how="outer",
        validate="one_to_one",
    )
    if bool(comparacion.isna().any().any()):
        errores.append("Desalineacion de llaves (dpa_canton, anio) entre panel anual y mensual.")
        max_error_aditivo = float("inf")
    else:
        if bool((comparacion["homicidios"] != comparacion["homicidios_mes"]).any()):
            errores.append("Descuadre de homicidios por (dpa_canton, anio) entre anual y mensual.")
        max_error_aditivo = float(
            (comparacion["tasa_mes_sum"] - comparacion["tasa_anual_100k"]).abs().max()
        )
        if max_error_aditivo > TOLERANCIA_ADITIVA_TASAS:
            errores.append(
                f"Cierre aditivo mensual-anual excede tolerancia: "
                f"{max_error_aditivo:.3e} > {TOLERANCIA_ADITIVA_TASAS:.1e}."
            )

    set_pob_cont = set(
        df_poblacion.loc[~df_poblacion["es_galapagos"], "dpa_canton"].astype(str).unique()
    )
    set_anual = set(df_tasas_anual["dpa_canton"].astype(str).unique())
    set_mensual = set(df_tasas_mensual["dpa_canton"].astype(str).unique())
    set_gpkg = set(gdf_continental["dpa_canton"].astype(str).unique())
    if not (
        len(set_pob_cont) == NUM_CANTONES_CONTINENTALES
        and set_pob_cont == set_anual == set_mensual == set_gpkg
    ):
        errores.append(
            "Los conjuntos de 218 dpa_canton continentales no coinciden exactamente entre "
            "poblacion, panel anual, panel mensual y GeoPackage."
        )

    catalogo_shp_set = set(catalogo_dpa_shp["dpa_canton_shp"].astype(str).unique())
    for nombre, df_obj in (
        ("df_tasas_anual", df_tasas_anual),
        ("df_tasas_mensual", df_tasas_mensual),
        ("gdf_continental", gdf_continental),
    ):
        codigos_shp = set(df_obj["dpa_canton_shp"].dropna().astype(str).unique())
        faltantes_shp = sorted(codigos_shp - catalogo_shp_set)
        if faltantes_shp or len(codigos_shp) != NUM_CANTONES_CONTINENTALES:
            errores.append(
                f"Integridad dpa_canton_shp invalida en {nombre}: "
                f"unicos={len(codigos_shp)}, faltantes={faltantes_shp}."
            )

    if gdf_continental.crs is None or gdf_continental.crs.to_epsg() != EPSG_SALIDA:
        epsg_gpkg = gdf_continental.crs.to_epsg() if gdf_continental.crs is not None else None
        errores.append(
            f"CRS invalido en gdf_continental: esperado EPSG:{EPSG_SALIDA}, detectado {epsg_gpkg}."
        )
    if not bool(gdf_continental.geometry.is_valid.all()):
        errores.append("Existen geometrias invalidas en gdf_continental.")
    if not bool((~gdf_continental.geometry.is_empty).all()):
        errores.append("Existen geometrias vacias en gdf_continental.")
    if not bool(gdf_continental.geometry.geom_type.isin({"Polygon", "MultiPolygon"}).all()):
        tipos = sorted(gdf_continental.geometry.geom_type.unique().tolist())
        errores.append(f"Tipos de geometria no poligonales en gdf_continental: {tipos}.")

    if errores:
        raise ValueError("Errores en validacion cruzada:\n- " + "\n- ".join(errores))

    totales_canton = (
        df_tasas_anual.groupby(["dpa_canton", "provincia", "canton"], observed=True)["homicidios"]
        .sum()
        .reset_index()
    )
    sin_homi_df = totales_canton.loc[totales_canton["homicidios"] == 0].sort_values("dpa_canton")
    cantones_sin_homicidios = tuple(
        f"{row.dpa_canton} - {row.provincia} / {row.canton}"
        for row in sin_homi_df.itertuples(index=False)
    )

    return ResumenValidacion(
        total_homicidios=total_homi_raw,
        max_error_aditivo_tasas=max_error_aditivo,
        cantones_sin_homicidios=cantones_sin_homicidios,
        reglas_excel_aplicadas=reglas_excel_aplicadas,
        ex_znd_disueltas=ex_znd_disueltas,
        geometrias_reparadas_entrada=geometrias_reparadas_entrada,
        geometrias_reparadas_post_dissolve=geometrias_reparadas_post_dissolve,
        homicidios_la_concordia=homicidios_la_concordia,
    )


def _renderizar_reporte_verificacion(
    df_poblacion: pd.DataFrame,
    df_tasas_anual: pd.DataFrame,
    df_tasas_mensual: pd.DataFrame,
    gdf_continental: gpd.GeoDataFrame,
    validacion: ResumenValidacion,
    *,
    excel_path: Path,
    homi_path: Path,
    shp_path: Path,
    output_dir: Path,
    report_path: Path,
) -> str:
    anios_control = (2010, 2022, 2023, 2024, 2035)
    pob_control_filas: list[str] = []
    for anio in anios_control:
        sub = df_poblacion.loc[df_poblacion["anio"] == anio]
        tot_nac = int(sub["poblacion"].sum())
        tot_cont = int(sub.loc[~sub["es_galapagos"], "poblacion"].sum())
        tot_gal = int(sub.loc[sub["es_galapagos"], "poblacion"].sum())
        tipo_serie = str(sub["tipo_serie_poblacion"].iloc[0])
        pob_control_filas.append(
            f"| {anio} | `{tipo_serie}` | {tot_nac:,} | {tot_cont:,} | {tot_gal:,} |"
        )

    resumen_anual = (
        df_tasas_anual.groupby(["anio", "ventana_tesis", "tipo_serie_poblacion"], observed=True)
        .agg(homicidios=("homicidios", "sum"), poblacion=("poblacion", "sum"))
        .reset_index()
        .sort_values("anio")
    )
    anual_filas: list[str] = []
    for row in resumen_anual.itertuples(index=False):
        tasa_nac = (row.homicidios / row.poblacion) * 100_000.0
        anual_filas.append(
            f"| {row.anio} | `{row.ventana_tesis}` | `{row.tipo_serie_poblacion}` | "
            f"{row.homicidios:,} | {row.poblacion:,} | {tasa_nac:.2f} |"
        )

    reglas_filas = [
        f"| {prov} | `{orig}` | `{dest}` |"
        for prov, orig, dest in validacion.reglas_excel_aplicadas
    ]
    znd_filas = [
        f"| `{dpa_znd}` | {nombre_znd} | `{dpa_dest}` |"
        for dpa_znd, nombre_znd, dpa_dest in validacion.ex_znd_disueltas
    ]

    n_con_homi = NUM_CANTONES_CONTINENTALES - len(validacion.cantones_sin_homicidios)
    if validacion.cantones_sin_homicidios:
        sin_homi_md = "\n".join(f"- `{item}`" for item in validacion.cantones_sin_homicidios)
    else:
        sin_homi_md = "- Ninguno."

    lineas = [
        "# Verificacion de Unidades Espaciales, Poblacion Cantonal y Tasas de Homicidios (Fase 6A)",
        "",
        "## 1. Fuentes y artefactos",
        "",
        f"- **Excel INEC poblacion**: `{_formatear_ruta_reporte(excel_path)}`",
        f"- **Homicidios continentales**: `{_formatear_ruta_reporte(homi_path)}`",
        f"- **Shapefile cantonal**: `{_formatear_ruta_reporte(shp_path)}`",
        f"- **Directorio de salida**: `{_formatear_ruta_reporte(output_dir)}`",
        f"- **Reporte de verificacion**: `{_formatear_ruta_reporte(report_path)}`",
        "",
        "## 2. Matriz de invariantes (PASS/FAIL)",
        "",
        "| Invariante | Estado | Detalle verificado |",
        "| :--- | :--- | :--- |",
        f"| Cardinalidad poblacion (`221 x 26`) | PASS | {len(df_poblacion):,} filas exactas |",
        f"| Cardinalidad tasas anuales (`218 x 15`) | PASS | {len(df_tasas_anual):,} filas continentales balanceadas |",
        f"| Cardinalidad tasas mensuales (`218 x 180`) | PASS | {len(df_tasas_mensual):,} filas continentales balanceadas |",
        f"| Cardinalidad GeoPackage continental | PASS | {len(gdf_continental):,} poligonos validos en `EPSG:{EPSG_SALIDA}` |",
        "| Cierre fila 15 provincial vs. suma cantones Excel | PASS | 0 descuadres en 24 provincias x 26 anios (624 celdas) |",
        f"| Conservacion exacta de homicidios | PASS | {validacion.total_homicidios:,} eventos en entrada, panel anual y panel mensual (0 sin emparejar) |",
        f"| Cierre aditivo mensual vs. anual (`<= 1e-9`) | PASS | Error absoluto maximo = `{validacion.max_error_aditivo_tasas:.3e}` |",
        "| Llaves primarias sin duplicados ni nulos | PASS | 0 duplicados y 0 nulos en los 4 artefactos; toda `poblacion > 0` |",
        "| Integridad `dpa_canton` y puente `dpa_canton_shp` | PASS | 218/218 codigos continentales alineados entre `.gpkg`, paneles y shapefile |",
        "| Validez geometrica y tipo poligonal | PASS | `is_valid.all() == True`, `~is_empty.all() == True`, solo `Polygon`/`MultiPolygon` |",
        "",
        "## 3. Resumen de esquemas publicados",
        "",
        "| Artefacto | Filas | Columnas | Llave / CRS |",
        "| :--- | ---: | ---: | :--- |",
        f"| `{ARCHIVO_POBLACION}` | {len(df_poblacion):,} | {len(df_poblacion.columns)} | `['dpa_canton', 'anio']` |",
        f"| `{ARCHIVO_TASAS_ANUAL}` | {len(df_tasas_anual):,} | {len(df_tasas_anual.columns)} | `['dpa_canton', 'anio']` |",
        f"| `{ARCHIVO_TASAS_MENSUAL}` | {len(df_tasas_mensual):,} | {len(df_tasas_mensual.columns)} | `['dpa_canton', 'anio', 'mes']` |",
        f"| `{ARCHIVO_GPKG_CONTINENTAL}` | {len(gdf_continental):,} | {len(gdf_continental.columns)} | `['dpa_canton']` / `EPSG:{EPSG_SALIDA}` |",
        "",
        "## 4. Registro de homologacion territorial y cartografica",
        "",
        f"- **La Concordia**: `dpa_canton_shp = '{PUENTE_LA_CONCORDIA['dpa_canton_shp']}'` -> "
        f"`dpa_canton = '{PUENTE_LA_CONCORDIA['dpa_canton']}'`, `dpa_provin = '{PUENTE_LA_CONCORDIA['dpa_provin']}'` "
        f"(`{PUENTE_LA_CONCORDIA['provincia']}` / `{PUENTE_LA_CONCORDIA['canton']}`); "
        f"homicidios conciliados = **{validacion.homicidios_la_concordia:,}**.",
        f"- **Reparacion geometrica**: {validacion.geometrias_reparadas_entrada} geometria(s) reparada(s) en entrada "
        f"y {validacion.geometrias_reparadas_post_dissolve} post-disolucion.",
        "",
        "### 4.1 Discrepancias nominales Excel -> catalogo canonico (6/6 biyectivas)",
        "",
        "| Provincia | Nombre en Excel | Nombre canonico |",
        "| :--- | :--- | :--- |",
        *reglas_filas,
        "",
        "### 4.2 Ex-Zonas No Delimitadas disueltas en la capa continental",
        "",
        "| Codigo original (`90xx`) | Zona No Delimitada | `dpa_canton` destino |",
        "| :--- | :--- | :--- |",
        *znd_filas,
        "",
        "## 5. Totales poblacionales de control",
        "",
        "| Anio | Serie | Total Nacional (221) | Continental (218) | Galapagos (3) |",
        "| ---: | :--- | ---: | ---: | ---: |",
        *pob_control_filas,
        "",
        f"## 6. Cantones continentales sin homicidios ({ANIO_INICIO_POBLACION}-{ANIO_FIN_TASAS})",
        "",
        f"Se registran **{len(validacion.cantones_sin_homicidios)}** cantones continentales con `0` homicidios "
        f"en todo el periodo ({n_con_homi} pares `(provincia, canton)` con al menos un homicidio de "
        f"{NUM_CANTONES_CONTINENTALES} cantones continentales; conciliado frente a los `211` nombres unicos de "
        "canton reportados en `reports/auditoria_pipeline.md` al distinguir los 2 homonimos interprovinciales "
        "`BOLIVAR` [Carchi/Manabi] y `OLMEDO` [Loja/Manabi]):",
        "",
        sin_homi_md,
        "",
        f"## 7. Resumen anual continental ({ANIO_INICIO_POBLACION}-{ANIO_FIN_TASAS})",
        "",
        "| Anio | Ventana tesis | Serie poblacion | Homicidios | Poblacion continental | Tasa continental por 100k |",
        "| ---: | :--- | :--- | ---: | ---: | ---: |",
        *anual_filas,
        "",
        "## 8. Notas metodologicas para consumidores de Fases 6 y 7",
        "",
        "- **Tasa mensual cruda no anualizada**: `tasa_mensual_no_anualizada_100k` corresponde a `(homicidios_mes / poblacion_anual) * 100_000` sin multiplicar por 12, sin suavizado Bayesiano Empirico, sin interpolacion mensual de poblacion y sin ajuste por dias del mes. La suma de los 12 meses coincide exactamente con `tasa_anual_100k`.",
        "- **Salto de enero y volatilidad en cantones pequenos**: mantener constante el denominador poblacional anual al 30 de junio introduce un escalon entre diciembre del anio `t` y enero del anio `t+1`; ademas, cantones con baja poblacion presentan picos de tasa cruda ante pocos eventos. Por ello siempre se persisten `homicidios` y `poblacion` junto a las tasas.",
        "- **Alcance territorial (221 vs. 218)**: `poblacion_cantonal_2010_2035.parquet` conserva los 221 cantones oficiales (con bandera `es_galapagos`), mientras que los paneles de tasas y `unidades_cantonales_continental.gpkg` cubren exclusivamente los 218 cantones continentales.",
        f"- **Sistema de referencia espacial**: `unidades_cantonales_continental.gpkg` usa `EPSG:{EPSG_SALIDA}` (UTM 17S en metros) con esquema liviano `('dpa_canton', 'dpa_canton_shp', 'geometry')`. Al superponer puntos de `data/processed/homi_final.gpkg` (`EPSG:4326`), reproyectar explicitamente mediante `.to_crs(...)`.",
        "",
    ]
    return "\n".join(lineas)


def _ruta_temporal(dest: Path) -> Path:
    return dest.parent / f".{dest.stem}.tmp.{os.getpid()}{dest.suffix}"


def _escribir_artefactos(
    resultado: ResultadoUnidadesEspaciales,
    output_dir: Path,
    report_path: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    dest_gpkg = output_dir / ARCHIVO_GPKG_CONTINENTAL
    dest_pob = output_dir / ARCHIVO_POBLACION
    dest_anual = output_dir / ARCHIVO_TASAS_ANUAL
    dest_mensual = output_dir / ARCHIVO_TASAS_MENSUAL
    dest_report = report_path

    pares = [
        (_ruta_temporal(dest_gpkg), dest_gpkg),
        (_ruta_temporal(dest_pob), dest_pob),
        (_ruta_temporal(dest_anual), dest_anual),
        (_ruta_temporal(dest_mensual), dest_mensual),
        (_ruta_temporal(dest_report), dest_report),
    ]
    temporales = [tmp for tmp, _ in pares]

    try:
        resultado.gdf_continental.to_file(
            pares[0][0],
            layer=CAPA_GPKG_CONTINENTAL,
            driver="GPKG",
            index=False,
        )
        resultado.df_poblacion.to_parquet(
            pares[1][0], engine="pyarrow", compression="snappy", index=False
        )
        resultado.df_tasas_anual.to_parquet(
            pares[2][0], engine="pyarrow", compression="snappy", index=False
        )
        resultado.df_tasas_mensual.to_parquet(
            pares[3][0], engine="pyarrow", compression="snappy", index=False
        )
        pares[4][0].write_text(resultado.reporte_markdown, encoding="utf-8", newline="\n")

        for tmp_path, dest_path in pares:
            try:
                os.replace(tmp_path, dest_path)
            except PermissionError as exc:
                raise PermissionError(
                    f"No se pudo reemplazar el archivo bloqueado: {dest_path} ({exc})"
                ) from exc
    finally:
        for tmp_path in temporales:
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass


def ejecutar_pipeline(
    *,
    excel_path: Path = DEFAULT_EXCEL_PATH,
    homi_path: Path = DEFAULT_HOMI_PATH,
    shp_path: Path = DEFAULT_SHP_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    report_path: Path = DEFAULT_REPORT_PATH,
    escribir: bool = True,
) -> ResultadoUnidadesEspaciales:
    catalogo_dpa_shp, gdf_raw = _cargar_catalogo_dpa_shapefile(shp_path)
    df_poblacion, dimension_221, reglas_aplicadas = _leer_poblacion_excel(
        excel_path, catalogo_dpa_shp
    )
    df_homi_homologado, homicidios_la_concordia = _conciliar_homicidios(
        homi_path, dimension_221
    )

    df_tasas_anual, df_tasas_mensual = _construir_paneles_tasas(
        df_poblacion, df_homi_homologado
    )
    (
        gdf_continental,
        ex_znd_disueltas,
        geometrias_reparadas_entrada,
        geometrias_reparadas_post_dissolve,
    ) = _construir_capa_continental_gpkg(gdf_raw, dimension_221)

    validacion = _validar_invariantes_cruzados(
        df_poblacion,
        df_tasas_anual,
        df_tasas_mensual,
        gdf_continental,
        df_homi_homologado,
        catalogo_dpa_shp,
        reglas_excel_aplicadas=reglas_aplicadas,
        ex_znd_disueltas=ex_znd_disueltas,
        geometrias_reparadas_entrada=geometrias_reparadas_entrada,
        geometrias_reparadas_post_dissolve=geometrias_reparadas_post_dissolve,
        homicidios_la_concordia=homicidios_la_concordia,
    )

    reporte_markdown = _renderizar_reporte_verificacion(
        df_poblacion,
        df_tasas_anual,
        df_tasas_mensual,
        gdf_continental,
        validacion,
        excel_path=excel_path,
        homi_path=homi_path,
        shp_path=shp_path,
        output_dir=output_dir,
        report_path=report_path,
    )

    resultado = ResultadoUnidadesEspaciales(
        df_poblacion=df_poblacion,
        df_tasas_anual=df_tasas_anual,
        df_tasas_mensual=df_tasas_mensual,
        gdf_continental=gdf_continental,
        validacion=validacion,
        reporte_markdown=reporte_markdown,
    )

    if escribir:
        _escribir_artefactos(resultado, output_dir, report_path)

    return resultado


def _construir_parser_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.unidades_espaciales",
        description=(
            "Genera los paneles cantonales de poblacion y tasas de homicidios "
            "y la capa GeoPackage continental armonizada (Fase 6A)."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--excel-path",
        type=Path,
        default=DEFAULT_EXCEL_PATH,
        help="Ruta al Excel oficial INEC de poblacion cantonal 2010-2035.",
    )
    parser.add_argument(
        "--homi-path",
        type=Path,
        default=DEFAULT_HOMI_PATH,
        help="Ruta al Parquet consolidado de homicidios continentales.",
    )
    parser.add_argument(
        "--shp-path",
        type=Path,
        default=DEFAULT_SHP_PATH,
        help="Ruta al shapefile cantonal oficial nxcantones.shp.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directorio de salida para los 3 Parquet y el GeoPackage.",
    )
    parser.add_argument(
        "--report-path",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help="Ruta de salida para el reporte Markdown de verificacion.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _construir_parser_cli()
    args = parser.parse_args(argv)
    try:
        resultado = ejecutar_pipeline(
            excel_path=args.excel_path,
            homi_path=args.homi_path,
            shp_path=args.shp_path,
            output_dir=args.output_dir,
            report_path=args.report_path,
            escribir=True,
        )
    except (
        FileNotFoundError,
        ValueError,
        PermissionError,
        OSError,
        BadZipFile,
        InvalidFileException,
        pa.ArrowInvalid,
        DataSourceError,
    ) as exc:
        print(_a_ascii_seguro(f"[ERROR] {exc}"), file=sys.stderr)
        return 1

    resumen = (
        "[OK] Fase 6A unidades_espaciales completada -> "
        f"poblacion={len(resultado.df_poblacion)} filas, "
        f"anual={len(resultado.df_tasas_anual)} filas, "
        f"mensual={len(resultado.df_tasas_mensual)} filas, "
        f"gpkg={len(resultado.gdf_continental)} poligonos, "
        f"homicidios={resultado.validacion.total_homicidios}, "
        f"max_err_aditivo={resultado.validacion.max_error_aditivo_tasas:.2e}"
    )
    print(_a_ascii_seguro(resumen))
    return 0


if __name__ == "__main__":
    sys.exit(main())
