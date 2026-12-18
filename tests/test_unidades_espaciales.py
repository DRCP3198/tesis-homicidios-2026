"""Pruebas unitarias e integracion para src/eda_espaciotemporal/unidades_espaciales.py."""

from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

import geopandas as gpd
import openpyxl
import pandas as pd
import pytest
from shapely.geometry import GeometryCollection, LineString, Polygon, box

from src.eda_espaciotemporal import unidades_espaciales as ue
from src.eda_espaciotemporal.unidades_espaciales import (
    ALIAS_CANTONES_EXCEL,
    ANIO_FIN_ESTIMACION,
    ANIO_FIN_POBLACION,
    ANIO_FIN_TASAS,
    ANIO_FIN_VENTANA_PLAN,
    ANIO_INICIO_POBLACION,
    ARCHIVO_GPKG_CONTINENTAL,
    ARCHIVO_POBLACION,
    ARCHIVO_TASAS_ANUAL,
    ARCHIVO_TASAS_MENSUAL,
    COLUMNAS_GPKG,
    COLUMNAS_POBLACION,
    COLUMNAS_TASAS_ANUAL,
    COLUMNAS_TASAS_MENSUAL,
    EPSG_SALIDA,
    MESES_ES_A_INT,
    PUENTE_LA_CONCORDIA,
    _asegurar_poligono,
    ejecutar_pipeline,
    main,
)

INT_A_MES_ES = {v: k for k, v in MESES_ES_A_INT.items()}

PROVINCIAS_BASE: tuple[tuple[str, str, str], ...] = (
    ("01", "Azuay", "Azuay"),
    ("02", "Bolívar", "Bolivar"),
    ("03", "Cañar", "Canar"),
    ("04", "Carchi", "Carchi"),
    ("05", "Cotopaxi", "Cotopaxi"),
    ("06", "Chimborazo", "Chimborazo"),
    ("07", "El Oro", "El Oro"),
    ("08", "Esmeraldas", "Esmeraldas"),
    ("09", "Guayas", "Guayas"),
    ("10", "Imbabura", "Imbabura"),
    ("11", "Loja", "Loja"),
    ("12", "Los Ríos", "Los Rios"),
    ("13", "Manabí", "Manabi"),
    ("14", "Morona Santiago", "Morona"),
    ("15", "Napo", "Napo"),
    ("16", "Pastaza", "Pastaza"),
    ("17", "Pichincha", "Pichincha"),
    ("18", "Tungurahua", "Tungurahua"),
    ("19", "Zamora Chinchipe", "Zamora"),
    ("20", "Galápagos", "Galapagos"),
    ("21", "Sucumbíos", "Sucumbios"),
    ("22", "Orellana", "Orellana"),
    ("23", "Santo Domingo de los Tsáchilas", "Santo Domingo"),
    ("24", "Santa Elena", "Santa Elena"),
)

CANTONES_ESPECIALES: dict[str, list[tuple[str, str, str, str]]] = {
    # (dpa_canton, etiqueta_excel, nombre_shp_raw, dpa_canton_shp)
    "01": [("0101", "Cuenca", "CUENCA", "0101")],
    "03": [("0304", "La Troncal", "LA TRONCAL", "0304")],
    "04": [("0402", "Bolívar", "BOLIVAR", "0402")],
    "09": [
        ("0902", "Alfredo Baquerizo Moreno (Juján)", "ALFREDO BAQUERIZO MORENO", "0902"),
        ("0905", "Coronel Marcelino Maridueña", "CRNEL. MARCELINO MARIDUENA", "0905"),
        ("0908", "El Empalme", "EMPALME", "0908"),
        ("0911", "General Antonio Elizalde", "GNRAL. ANTONIO ELIZALDE", "0911"),
    ],
    "10": [("1003", "Cotacachi", "COTACACHI", "1003")],
    "11": [
        ("1101", "Loja", "LOJA", "1101"),
        ("1116", "Olmedo", "OLMEDO", "1116"),
    ],
    "13": [
        ("1302", "Bolívar", "BOLIVAR", "1302"),
        ("1304", "El Carmen", "EL CARMEN", "1304"),
        ("1318", "Olmedo", "OLMEDO", "1318"),
    ],
    "14": [("1408", "Logroño", "LOGROÐO", "1408")],
    "17": [
        ("1701", "Distrito Metropolitano de Quito", "QUITO", "1701"),
        ("1705", "Rumiñahui", "RUMIÐAHUI", "1705"),
    ],
    "20": [
        ("2001", "San Cristóbal", "SAN CRISTOBAL", "2001"),
        ("2002", "Isabela", "ISABELA", "2002"),
        ("2003", "Santa Cruz", "SANTA CRUZ", "2003"),
    ],
    "22": [("2201", "Francisco de Orellana", "ORELLANA", "2201")],
    "23": [
        ("2301", "Santo Domingo", "SANTO DOMINGO", "2301"),
        ("2302", "La Concordia", "LA CONCORDIA", "0808"),
    ],
}


def _construir_catalogo_sintetico() -> list[dict[str, str]]:
    """Genera exactamente 221 cantones (218 continentales + 3 Galapagos) en 24 provincias."""
    catalogo: list[dict[str, str]] = []
    usados_por_prov: dict[str, set[str]] = {}

    for dpa_prov, prov_etiqueta, hoja in PROVINCIAS_BASE:
        especiales = CANTONES_ESPECIALES.get(dpa_prov, [])
        usados = {item[0] for item in especiales}
        usados_por_prov[dpa_prov] = usados
        for dpa_cant, etiq_excel, shp_raw, dpa_shp in especiales:
            catalogo.append(
                {
                    "dpa_provin": dpa_prov,
                    "provincia_etiqueta": prov_etiqueta,
                    "hoja": hoja,
                    "dpa_canton": dpa_cant,
                    "canton_etiqueta": etiq_excel,
                    "canton_shp_raw": shp_raw,
                    "dpa_canton_shp": dpa_shp,
                }
            )

    continentales_actuales = sum(1 for c in catalogo if c["dpa_provin"] != "20")
    faltantes = 218 - continentales_actuales
    provs_cont = [p for p in PROVINCIAS_BASE if p[0] != "20"]
    idx_prov = 0
    secuencia_por_prov = {p[0]: 1 for p in provs_cont}

    while faltantes > 0:
        dpa_prov, prov_etiqueta, hoja = provs_cont[idx_prov % len(provs_cont)]
        idx_prov += 1
        while True:
            num = secuencia_por_prov[dpa_prov]
            secuencia_por_prov[dpa_prov] += 1
            codigo = f"{dpa_prov}{num:02d}"
            if codigo != "0808" and codigo not in usados_por_prov[dpa_prov]:
                usados_por_prov[dpa_prov].add(codigo)
                break
        nombre = f"Cantón {dpa_prov} {num:02d}"
        catalogo.append(
            {
                "dpa_provin": dpa_prov,
                "provincia_etiqueta": prov_etiqueta,
                "hoja": hoja,
                "dpa_canton": codigo,
                "canton_etiqueta": nombre,
                "canton_shp_raw": f"CANTON {dpa_prov} {num:02d}",
                "dpa_canton_shp": codigo,
            }
        )
        faltantes -= 1

    return catalogo


def _escribir_excel_sintetico(
    ruta: Path,
    catalogo: list[dict[str, str]],
    *,
    usar_float_entero: bool = False,
) -> None:
    wb = openpyxl.Workbook()
    ws_idx = wb.active
    ws_idx.title = "Indice"
    ws_idx["A1"] = "Indice sintetico"

    anios = list(range(ANIO_INICIO_POBLACION, ANIO_FIN_POBLACION + 1))
    por_prov: dict[str, list[dict[str, str]]] = {}
    for item in catalogo:
        por_prov.setdefault(item["dpa_provin"], []).append(item)

    for dpa_prov, prov_etiqueta, hoja in PROVINCIAS_BASE:
        ws = wb.create_sheet(title=hoja)
        cantones = sorted(por_prov[dpa_prov], key=lambda x: x["dpa_canton"])
        ws["B11"] = prov_etiqueta
        ws.merge_cells("C13:O13")
        ws["C13"] = "Estimación"
        ws.merge_cells("P13:AB13")
        ws["P13"] = "Proyección"
        ws["B14"] = "Cantón"
        for offset, anio in enumerate(anios):
            ws.cell(row=14, column=3 + offset, value=anio)

        ws["B15"] = prov_etiqueta
        totales = [0] * len(anios)
        for idx_cant, cant in enumerate(cantones):
            fila = 16 + idx_cant
            ws.cell(row=fila, column=2, value=cant["canton_etiqueta"])
            base_pob = 10_000 + int(cant["dpa_canton"]) * 10
            for offset in range(len(anios)):
                val = base_pob + offset * 100
                totales[offset] += val
                celda_val: int | float = (
                    float(val) if (usar_float_entero and idx_cant == 0 and offset == 0) else val
                )
                ws.cell(row=fila, column=3 + offset, value=celda_val)

        for offset, total in enumerate(totales):
            ws.cell(row=15, column=3 + offset, value=total)

        # Filas vacias finales acolchadas hasta fila 42 (como B6:AB42 en el Excel real)
        for fila_vacia in range(16 + len(cantones), 43):
            ws.cell(row=fila_vacia, column=2, value=None)

    wb.save(ruta)
    wb.close()


def _escribir_shapefile_sintetico(
    ruta: Path,
    catalogo: list[dict[str, str]],
    *,
    epsg: int = EPSG_SALIDA,
    znd_extra: tuple[str, str] | None = None,
) -> None:
    filas: list[dict[str, object]] = []
    origen_x = 500_000.0
    origen_y = 9_800_000.0
    paso = 2_000.0

    for idx, item in enumerate(sorted(catalogo, key=lambda x: x["dpa_canton"])):
        x0 = origen_x + (idx % 20) * paso
        y0 = origen_y + (idx // 20) * paso
        if item["dpa_canton"] == "0101":
            # Poligono bowtie autointersectado reparable con make_valid()
            geom = Polygon(
                [
                    (x0, y0),
                    (x0 + 1000.0, y0 + 1000.0),
                    (x0 + 1000.0, y0),
                    (x0, y0 + 1000.0),
                    (x0, y0),
                ]
            )
        else:
            geom = box(x0, y0, x0 + 1000.0, y0 + 1000.0)

        es_lc = item["dpa_canton"] == PUENTE_LA_CONCORDIA["dpa_canton"]
        dpa_prov_shp = "08" if es_lc else item["dpa_provin"]
        prov_shp = "ESMERALDAS" if es_lc else ue._normalizar_clave(item["provincia_etiqueta"])
        filas.append(
            {
                "DPA_PROVIN": dpa_prov_shp,
                "DPA_DESPRO": prov_shp,
                "DPA_CANTON": item["dpa_canton_shp"],
                "DPA_DESCAN": item["canton_shp_raw"],
                "geometry": geom,
            }
        )

    znds = [
        ("9001", "LAS GOLONDRINAS", 0),
        ("9003", "MANGA DEL CURA", 1),
        ("9004", "EL PIEDRERO", 2),
    ]
    if znd_extra is not None:
        znds.append((znd_extra[0], znd_extra[1], 3))

    for dpa_znd, nombre_znd, pos in znds:
        x0 = origen_x + pos * paso
        y0 = origen_y + 15 * paso
        filas.append(
            {
                "DPA_PROVIN": "90",
                "DPA_DESPRO": "ZONA NO DELIMITADA",
                "DPA_CANTON": dpa_znd,
                "DPA_DESCAN": nombre_znd,
                "geometry": box(x0, y0, x0 + 1000.0, y0 + 1000.0),
            }
        )

    gdf = gpd.GeoDataFrame(filas, geometry="geometry", crs=f"EPSG:{epsg}")
    gdf.to_file(ruta)


def _escribir_homicidios_sinteticos(
    ruta: Path,
    eventos: list[tuple[str, int, int, str, str]],
) -> None:
    df = pd.DataFrame(
        {
            "fecha_hecho": pd.to_datetime([e[0] for e in eventos]),
            "anio_hecho": pd.Series([e[1] for e in eventos], dtype="Int64"),
            "mes_hecho": pd.Series([INT_A_MES_ES[e[2]] for e in eventos], dtype="category"),
            "provincia": pd.Series([e[3] for e in eventos], dtype="category"),
            "canton": pd.Series([e[4] for e in eventos], dtype="category"),
        }
    )
    df.to_parquet(ruta, engine="pyarrow", index=False)


def _eventos_base() -> list[tuple[str, int, int, str, str]]:
    return [
        # Homonimos BOLIVAR (Carchi vs Manabi), OLMEDO (Loja vs Manabi) y LOJA
        ("2010-01-15", 2010, 1, "CARCHI", "BOLIVAR"),
        ("2010-03-10", 2010, 3, "CARCHI", "BOLIVAR"),
        ("2015-06-20", 2015, 6, "MANABI", "BOLIVAR"),
        ("2018-04-05", 2018, 4, "LOJA", "OLMEDO"),
        ("2020-07-11", 2020, 7, "MANABI", "OLMEDO"),
        ("2020-07-22", 2020, 7, "MANABI", "OLMEDO"),
        ("2021-12-01", 2021, 12, "MANABI", "OLMEDO"),
        ("2022-02-14", 2022, 2, "LOJA", "LOJA"),
        ("2023-11-30", 2023, 11, "LOJA", "LOJA"),
        # La Concordia (Santo Domingo de los Tsachilas) en ambas ventanas y series
        ("2010-05-01", 2010, 5, "SANTO DOMINGO DE LOS TSACHILAS", "LA CONCORDIA"),
        ("2022-08-19", 2022, 8, "SANTO DOMINGO DE LOS TSACHILAS", "LA CONCORDIA"),
        ("2023-09-09", 2023, 9, "SANTO DOMINGO DE LOS TSACHILAS", "LA CONCORDIA"),
        ("2024-01-20", 2024, 1, "SANTO DOMINGO DE LOS TSACHILAS", "LA CONCORDIA"),
        # Multiples meses en mismo anio para validar cierre aditivo mensual-anual
        ("2024-02-05", 2024, 2, "PICHINCHA", "QUITO"),
        ("2024-02-18", 2024, 2, "PICHINCHA", "QUITO"),
        ("2024-06-12", 2024, 6, "PICHINCHA", "QUITO"),
        ("2024-12-25", 2024, 12, "PICHINCHA", "QUITO"),
        # Cantones con caracter corrupto reparado en shp
        ("2023-05-05", 2023, 5, "PICHINCHA", "RUMINAHUI"),
        ("2024-03-03", 2024, 3, "MORONA SANTIAGO", "LOGRONO"),
    ]


@pytest.fixture(scope="module")
def insumos_sinteticos_base(tmp_path_factory: pytest.TempPathFactory) -> dict[str, object]:
    base_dir = tmp_path_factory.mktemp("fase6a_base_sintetica")
    catalogo = _construir_catalogo_sintetico()
    excel_path = base_dir / "poblacion.xlsx"
    shp_path = base_dir / "nxcantones.shp"
    homi_path = base_dir / "homi.parquet"

    _escribir_excel_sintetico(excel_path, catalogo)
    _escribir_shapefile_sintetico(shp_path, catalogo)
    _escribir_homicidios_sinteticos(homi_path, _eventos_base())

    return {
        "catalogo": catalogo,
        "excel_path": excel_path,
        "shp_path": shp_path,
        "homi_path": homi_path,
    }


def _copiar_excel(origen: Path, destino: Path) -> Path:
    shutil.copy2(origen, destino)
    return destino


def _sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


# =========================================================================
# Escenario 1: Descuadre fila 15 provincial vs suma de cantones
# =========================================================================
def test_error_descuadre_fila_15_excel(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path
) -> None:
    excel_mut = _copiar_excel(insumos_sinteticos_base["excel_path"], tmp_path / "descuadre.xlsx")
    wb = openpyxl.load_workbook(excel_mut)
    ws = wb["Azuay"]
    ws["C15"] = int(ws["C15"].value) + 1
    wb.save(excel_mut)
    wb.close()

    with pytest.raises(ValueError) as excinfo:
        ejecutar_pipeline(
            excel_path=excel_mut,
            homi_path=insumos_sinteticos_base["homi_path"],
            shp_path=insumos_sinteticos_base["shp_path"],
            output_dir=tmp_path / "out",
            report_path=tmp_path / "rep.md",
            escribir=False,
        )
    msg = str(excinfo.value)
    assert "Azuay" in msg
    assert "2010" in msg
    assert "descuadre fila 15" in msg


# =========================================================================
# Escenario 2: Valores de poblacion invalidos y float entero exacto valido
# =========================================================================
@pytest.mark.parametrize("valor_invalido", [0, -50, 123.45, None, True])
def test_error_poblacion_invalida_excel(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path, valor_invalido: object
) -> None:
    excel_mut = _copiar_excel(insumos_sinteticos_base["excel_path"], tmp_path / "pob_inv.xlsx")
    wb = openpyxl.load_workbook(excel_mut)
    ws = wb["Azuay"]
    ws["C16"] = valor_invalido
    wb.save(excel_mut)
    wb.close()

    with pytest.raises(ValueError, match="poblacion invalida"):
        ejecutar_pipeline(
            excel_path=excel_mut,
            homi_path=insumos_sinteticos_base["homi_path"],
            shp_path=insumos_sinteticos_base["shp_path"],
            output_dir=tmp_path / "out",
            report_path=tmp_path / "rep.md",
            escribir=False,
        )


def test_acepta_poblacion_float_entero_exacto(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path
) -> None:
    excel_float = tmp_path / "pob_float.xlsx"
    _escribir_excel_sintetico(
        excel_float, insumos_sinteticos_base["catalogo"], usar_float_entero=True
    )
    res = ejecutar_pipeline(
        excel_path=excel_float,
        homi_path=insumos_sinteticos_base["homi_path"],
        shp_path=insumos_sinteticos_base["shp_path"],
        output_dir=tmp_path / "out",
        report_path=tmp_path / "rep.md",
        escribir=False,
    )
    assert res.df_poblacion["poblacion"].dtype == "int64"
    assert len(res.df_poblacion) == 221 * 26


# =========================================================================
# Escenario 3: Celdas fuera de rango (fila vacia con datos o columna AC)
# =========================================================================
@pytest.mark.parametrize("caso", ["primera_fila_vacia", "fila_posterior", "columna_ac"])
def test_error_celdas_inesperadas_excel(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path, caso: str
) -> None:
    excel_mut = _copiar_excel(insumos_sinteticos_base["excel_path"], tmp_path / f"{caso}.xlsx")
    wb = openpyxl.load_workbook(excel_mut)
    ws = wb["Galapagos"]  # 3 cantones -> filas 16, 17, 18; fila 19 es la primera vacia
    if caso == "primera_fila_vacia":
        ws["C19"] = 999
    elif caso == "fila_posterior":
        ws["B21"] = "Nota al pie"
    else:
        ws["AC16"] = 123
    wb.save(excel_mut)
    wb.close()

    with pytest.raises(ValueError):
        ejecutar_pipeline(
            excel_path=excel_mut,
            homi_path=insumos_sinteticos_base["homi_path"],
            shp_path=insumos_sinteticos_base["shp_path"],
            output_dir=tmp_path / "out",
            report_path=tmp_path / "rep.md",
            escribir=False,
        )


# =========================================================================
# Escenario 4: Canton no mapeado o regla de ALIAS_CANTONES_EXCEL sin usar
# =========================================================================
def test_error_canton_no_mapeado_y_alias_sin_usar(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path
) -> None:
    # Caso A: canton desconocido en Excel
    excel_desc = _copiar_excel(insumos_sinteticos_base["excel_path"], tmp_path / "desc.xlsx")
    wb = openpyxl.load_workbook(excel_desc)
    wb["Azuay"]["B16"] = "Cantón Desconocido"
    wb.save(excel_desc)
    wb.close()

    with pytest.raises(ValueError, match="canton no reconocido"):
        ejecutar_pipeline(
            excel_path=excel_desc,
            homi_path=insumos_sinteticos_base["homi_path"],
            shp_path=insumos_sinteticos_base["shp_path"],
            output_dir=tmp_path / "out",
            report_path=tmp_path / "rep.md",
            escribir=False,
        )

    # Caso B: nombre canonico directo ("Quito") deja una regla de ALIAS_CANTONES_EXCEL sin usar
    excel_alias = _copiar_excel(insumos_sinteticos_base["excel_path"], tmp_path / "alias.xlsx")
    wb2 = openpyxl.load_workbook(excel_alias)
    ws_pich = wb2["Pichincha"]
    for row_idx in range(16, 40):
        if ws_pich.cell(row=row_idx, column=2).value == "Distrito Metropolitano de Quito":
            ws_pich.cell(row=row_idx, column=2, value="Quito")
            break
    wb2.save(excel_alias)
    wb2.close()

    with pytest.raises(ValueError, match="Cobertura biyectiva incumplida"):
        ejecutar_pipeline(
            excel_path=excel_alias,
            homi_path=insumos_sinteticos_base["homi_path"],
            shp_path=insumos_sinteticos_base["shp_path"],
            output_dir=tmp_path / "out",
            report_path=tmp_path / "rep.md",
            escribir=False,
        )


# =========================================================================
# Escenario 5: Homicidio sin emparejar o mapeado a Galapagos
# =========================================================================
def test_error_homicidio_no_mapeado_o_galapagos(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path
) -> None:
    homi_desc = tmp_path / "homi_desc.parquet"
    _escribir_homicidios_sinteticos(
        homi_desc, [*_eventos_base(), ("2023-01-01", 2023, 1, "AZUAY", "CANTON FANTASMA")]
    )
    with pytest.raises(ValueError, match="sin emparejar"):
        ejecutar_pipeline(
            excel_path=insumos_sinteticos_base["excel_path"],
            homi_path=homi_desc,
            shp_path=insumos_sinteticos_base["shp_path"],
            output_dir=tmp_path / "out",
            report_path=tmp_path / "rep.md",
            escribir=False,
        )

    homi_gal = tmp_path / "homi_gal.parquet"
    _escribir_homicidios_sinteticos(
        homi_gal, [*_eventos_base(), ("2023-05-10", 2023, 5, "GALAPAGOS", "SANTA CRUZ")]
    )
    with pytest.raises(ValueError, match="Galapagos"):
        ejecutar_pipeline(
            excel_path=insumos_sinteticos_base["excel_path"],
            homi_path=homi_gal,
            shp_path=insumos_sinteticos_base["shp_path"],
            output_dir=tmp_path / "out",
            report_path=tmp_path / "rep.md",
            escribir=False,
        )


# =========================================================================
# Escenario 6: Inconsistencia temporal y manejo seguro de NaT / pd.NA
# =========================================================================
def test_error_inconsistencia_temporal_y_na(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path
) -> None:
    homi_bad = tmp_path / "homi_bad_time.parquet"
    df_bad = pd.DataFrame(
        {
            "fecha_hecho": pd.to_datetime(["2020-05-10", "2021-06-15", pd.NaT]),
            "anio_hecho": pd.Series([2021, 2021, pd.NA], dtype="Int64"),
            "mes_hecho": pd.Series(["MAYO", "JULIO", "ENERO"], dtype="category"),
            "provincia": pd.Series(["LOJA", "LOJA", "LOJA"], dtype="category"),
            "canton": pd.Series(["LOJA", "LOJA", "LOJA"], dtype="category"),
        }
    )
    df_bad.to_parquet(homi_bad, engine="pyarrow", index=False)

    with pytest.raises(ValueError) as excinfo:
        ejecutar_pipeline(
            excel_path=insumos_sinteticos_base["excel_path"],
            homi_path=homi_bad,
            shp_path=insumos_sinteticos_base["shp_path"],
            output_dir=tmp_path / "out",
            report_path=tmp_path / "rep.md",
            escribir=False,
        )
    msg = str(excinfo.value)
    assert "nulos/NaT" in msg
    assert "fecha_hecho.dt.year != anio_hecho" in msg
    assert "fecha_hecho.dt.month != mes_hecho" in msg


# =========================================================================
# Escenario 7: Desambiguacion de homonimos y puente La Concordia
# =========================================================================
def test_homonimos_y_puente_la_concordia(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path
) -> None:
    res = ejecutar_pipeline(
        excel_path=insumos_sinteticos_base["excel_path"],
        homi_path=insumos_sinteticos_base["homi_path"],
        shp_path=insumos_sinteticos_base["shp_path"],
        output_dir=tmp_path / "out",
        report_path=tmp_path / "rep.md",
        escribir=False,
    )
    anual = res.df_tasas_anual
    por_dpa = anual.groupby("dpa_canton", observed=True)["homicidios"].sum().to_dict()

    assert por_dpa["0402"] == 2  # BOLIVAR (Carchi)
    assert por_dpa["1302"] == 1  # BOLIVAR (Manabi)
    assert por_dpa["1116"] == 1  # OLMEDO (Loja)
    assert por_dpa["1318"] == 3  # OLMEDO (Manabi)
    assert por_dpa["1101"] == 2  # LOJA (canton)
    assert por_dpa["2302"] == 4  # LA CONCORDIA
    assert res.validacion.homicidios_la_concordia == 4

    lc_rows = res.df_poblacion.loc[res.df_poblacion["dpa_canton"] == "2302"]
    assert len(lc_rows) == 26
    assert set(lc_rows["dpa_provin"]) == {"23"}
    assert set(lc_rows["dpa_canton_shp"]) == {"0808"}
    assert set(lc_rows["provincia"]) == {"SANTO DOMINGO DE LOS TSACHILAS"}
    assert set(lc_rows["canton"]) == {"LA CONCORDIA"}
    assert set(lc_rows["provincia_etiqueta"]) == {"Santo Domingo de los Tsáchilas"}
    assert set(lc_rows["canton_etiqueta"]) == {"La Concordia"}
    assert len(res.validacion.reglas_excel_aplicadas) == len(ALIAS_CANTONES_EXCEL)


# =========================================================================
# Escenario 8: Disolucion ex-ZND, reparacion geometrica, CRS y rechazo
# =========================================================================
def test_disolucion_ex_znd_y_reparacion_geometrica(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path
) -> None:
    res = ejecutar_pipeline(
        excel_path=insumos_sinteticos_base["excel_path"],
        homi_path=insumos_sinteticos_base["homi_path"],
        shp_path=insumos_sinteticos_base["shp_path"],
        output_dir=tmp_path / "out",
        report_path=tmp_path / "rep.md",
        escribir=False,
    )
    gdf = res.gdf_continental
    assert tuple(gdf.columns) == COLUMNAS_GPKG
    assert len(gdf) == 218
    assert gdf.crs is not None and gdf.crs.to_epsg() == EPSG_SALIDA
    assert bool(gdf.geometry.is_valid.all())
    assert bool(gdf.geometry.geom_type.isin({"Polygon", "MultiPolygon"}).all())
    assert res.validacion.geometrias_reparadas_entrada == 1
    assert len(res.validacion.ex_znd_disueltas) == 3

    # Las 3 ex-ZND disueltas incrementan el area de Cotacachi (1003), El Carmen (1304) y La Troncal (0304)
    areas = gdf.set_index("dpa_canton").geometry.area.to_dict()
    for dpa_destino in ("0304", "1003", "1304"):
        assert areas[dpa_destino] == pytest.approx(2_000_000.0)

    # Extraccion poligonal explicita desde GeometryCollection con linea degenerada
    coleccion = GeometryCollection([box(0, 0, 10, 10), LineString([(10, 10), (20, 20)])])
    solo_poligono = _asegurar_poligono(coleccion)
    assert solo_poligono.geom_type in {"Polygon", "MultiPolygon"}
    assert solo_poligono.is_valid


def test_error_crs_invalido_y_ex_znd_no_mapeada(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path
) -> None:
    shp_4326 = tmp_path / "shp_4326.shp"
    _escribir_shapefile_sintetico(shp_4326, insumos_sinteticos_base["catalogo"], epsg=4326)
    with pytest.raises(ValueError, match="CRS invalido"):
        ejecutar_pipeline(
            excel_path=insumos_sinteticos_base["excel_path"],
            homi_path=insumos_sinteticos_base["homi_path"],
            shp_path=shp_4326,
            output_dir=tmp_path / "out",
            report_path=tmp_path / "rep.md",
            escribir=False,
        )

    shp_znd_bad = tmp_path / "shp_znd_bad.shp"
    _escribir_shapefile_sintetico(
        shp_znd_bad,
        insumos_sinteticos_base["catalogo"],
        znd_extra=("9099", "ZONA DESCONOCIDA"),
    )
    with pytest.raises(ValueError, match="ex-ZND no mapeada"):
        ejecutar_pipeline(
            excel_path=insumos_sinteticos_base["excel_path"],
            homi_path=insumos_sinteticos_base["homi_path"],
            shp_path=shp_znd_bad,
            output_dir=tmp_path / "out",
            report_path=tmp_path / "rep.md",
            escribir=False,
        )


# =========================================================================
# Escenario 9: Paneles balanceados, tasas no anualizadas, cierre aditivo y cruce 1:N
# =========================================================================
def test_paneles_balanceados_tasas_y_cruce_espacial_1_a_n(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path
) -> None:
    res = ejecutar_pipeline(
        excel_path=insumos_sinteticos_base["excel_path"],
        homi_path=insumos_sinteticos_base["homi_path"],
        shp_path=insumos_sinteticos_base["shp_path"],
        output_dir=tmp_path / "out",
        report_path=tmp_path / "rep.md",
        escribir=False,
    )
    df_pob = res.df_poblacion
    df_anual = res.df_tasas_anual
    df_mensual = res.df_tasas_mensual
    gdf = res.gdf_continental

    assert tuple(df_pob.columns) == COLUMNAS_POBLACION
    assert tuple(df_anual.columns) == COLUMNAS_TASAS_ANUAL
    assert tuple(df_mensual.columns) == COLUMNAS_TASAS_MENSUAL
    assert len(df_pob) == 5_746
    assert len(df_anual) == 3_270
    assert len(df_mensual) == 39_240
    assert res.validacion.max_error_aditivo_tasas <= 1e-9

    # Ceros estructurales explicitos
    cero_row = df_anual.loc[(df_anual["dpa_canton"] == "0101") & (df_anual["anio"] == 2010)].iloc[0]
    assert int(cero_row["homicidios"]) == 0
    assert float(cero_row["tasa_anual_100k"]) == 0.0

    # Tasa mensual sin factor 12 (Quito 2024-02 tiene 2 homicidios)
    q_feb = df_mensual.loc[
        (df_mensual["dpa_canton"] == "1701") & (df_mensual["periodo"] == "2024-02")
    ].iloc[0]
    assert int(q_feb["homicidios"]) == 2
    assert float(q_feb["tasa_mensual_no_anualizada_100k"]) == pytest.approx(
        (2 / int(q_feb["poblacion"])) * 100_000.0
    )

    # Etiquetas de serie poblacional y ventana de tesis
    assert set(df_pob.loc[df_pob["anio"] <= ANIO_FIN_ESTIMACION, "tipo_serie_poblacion"]) == {
        "estimacion"
    }
    assert set(df_pob.loc[df_pob["anio"] > ANIO_FIN_ESTIMACION, "tipo_serie_poblacion"]) == {
        "proyeccion"
    }
    assert set(df_anual.loc[df_anual["anio"] <= ANIO_FIN_VENTANA_PLAN, "ventana_tesis"]) == {
        "plan_2010_2023"
    }
    assert set(df_anual.loc[df_anual["anio"] > ANIO_FIN_VENTANA_PLAN, "ventana_tesis"]) == {
        "extension_2024"
    }

    # Cruce 1:N limpio sin colisiones _x/_y en columnas territoriales
    merged = gdf[["dpa_canton", "geometry"]].merge(
        df_anual, on="dpa_canton", how="inner", validate="one_to_many"
    )
    assert len(merged) == 3_270
    assert not any(col.endswith(("_x", "_y")) for col in merged.columns)


# =========================================================================
# Escenario 10: No sobrescritura ante error de validacion
# =========================================================================
def test_no_sobrescribe_salidas_previas_ante_error(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path
) -> None:
    out_dir = tmp_path / "out"
    rep_path = tmp_path / "rep.md"
    ejecutar_pipeline(
        excel_path=insumos_sinteticos_base["excel_path"],
        homi_path=insumos_sinteticos_base["homi_path"],
        shp_path=insumos_sinteticos_base["shp_path"],
        output_dir=out_dir,
        report_path=rep_path,
        escribir=True,
    )
    archivos = [
        out_dir / ARCHIVO_POBLACION,
        out_dir / ARCHIVO_TASAS_ANUAL,
        out_dir / ARCHIVO_TASAS_MENSUAL,
        out_dir / ARCHIVO_GPKG_CONTINENTAL,
        rep_path,
    ]
    hashes_antes = {a.name: _sha256(a) for a in archivos}

    excel_bad = _copiar_excel(insumos_sinteticos_base["excel_path"], tmp_path / "bad.xlsx")
    wb = openpyxl.load_workbook(excel_bad)
    wb["Azuay"]["C15"] = 1
    wb.save(excel_bad)
    wb.close()

    with pytest.raises(ValueError):
        ejecutar_pipeline(
            excel_path=excel_bad,
            homi_path=insumos_sinteticos_base["homi_path"],
            shp_path=insumos_sinteticos_base["shp_path"],
            output_dir=out_dir,
            report_path=rep_path,
            escribir=True,
        )

    hashes_despues = {a.name: _sha256(a) for a in archivos}
    assert hashes_despues == hashes_antes


# =========================================================================
# Escenario 11: Limpieza de temporales ante PermissionError en os.replace
# =========================================================================
def test_limpieza_temporales_ante_permission_error(
    insumos_sinteticos_base: dict[str, object],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out_dir = tmp_path / "out_perm"
    rep_path = tmp_path / "rep_perm.md"

    def _replace_falla(src: object, dst: object) -> None:
        if str(dst).endswith(ARCHIVO_GPKG_CONTINENTAL):
            raise PermissionError("bloqueado por QGIS")
        os.rename(src, dst)

    monkeypatch.setattr(ue.os, "replace", _replace_falla)

    with pytest.raises(PermissionError, match=ARCHIVO_GPKG_CONTINENTAL):
        ejecutar_pipeline(
            excel_path=insumos_sinteticos_base["excel_path"],
            homi_path=insumos_sinteticos_base["homi_path"],
            shp_path=insumos_sinteticos_base["shp_path"],
            output_dir=out_dir,
            report_path=rep_path,
            escribir=True,
        )

    assert not list(out_dir.glob("*.tmp.*"))
    assert not list(rep_path.parent.glob("*.tmp.*"))


# =========================================================================
# Escenario 12: Idempotencia y determinismo en dos corridas consecutivas del CLI
# =========================================================================
def test_idempotencia_y_determinismo_cli(
    insumos_sinteticos_base: dict[str, object], tmp_path: Path
) -> None:
    out_dir = tmp_path / "out_cli"
    rep_path = tmp_path / "reporte_cli.md"
    argv = [
        "--excel-path",
        str(insumos_sinteticos_base["excel_path"]),
        "--homi-path",
        str(insumos_sinteticos_base["homi_path"]),
        "--shp-path",
        str(insumos_sinteticos_base["shp_path"]),
        "--output-dir",
        str(out_dir),
        "--report-path",
        str(rep_path),
    ]

    assert main(argv) == 0
    md_1 = rep_path.read_bytes()
    pob_1 = pd.read_parquet(out_dir / ARCHIVO_POBLACION)
    anual_1 = pd.read_parquet(out_dir / ARCHIVO_TASAS_ANUAL)
    mensual_1 = pd.read_parquet(out_dir / ARCHIVO_TASAS_MENSUAL)
    gpkg_1 = gpd.read_file(out_dir / ARCHIVO_GPKG_CONTINENTAL)

    assert main(argv) == 0
    md_2 = rep_path.read_bytes()
    pob_2 = pd.read_parquet(out_dir / ARCHIVO_POBLACION)
    anual_2 = pd.read_parquet(out_dir / ARCHIVO_TASAS_ANUAL)
    mensual_2 = pd.read_parquet(out_dir / ARCHIVO_TASAS_MENSUAL)
    gpkg_2 = gpd.read_file(out_dir / ARCHIVO_GPKG_CONTINENTAL)

    assert md_1 == md_2
    texto_md = md_1.decode("utf-8")
    assert "<externo>/" in texto_md
    assert "C:\\Users\\" not in texto_md
    assert "C:/Users/" not in texto_md
    assert "UTC" not in texto_md

    pd.testing.assert_frame_equal(pob_1, pob_2)
    pd.testing.assert_frame_equal(anual_1, anual_2)
    pd.testing.assert_frame_equal(mensual_1, mensual_2)
    pd.testing.assert_frame_equal(
        gpkg_1.drop(columns="geometry"), gpkg_2.drop(columns="geometry")
    )
    assert bool(gpkg_1.geometry.geom_equals(gpkg_2.geometry).all())


# =========================================================================
# Escenario 13: Manejo de errores en CLI (exit code 1 y stderr ASCII)
# =========================================================================
def test_cli_manejo_errores(
    insumos_sinteticos_base: dict[str, object],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Caso A: --shp-path inexistente (FileNotFoundError)
    rc_missing = main(
        [
            "--excel-path",
            str(insumos_sinteticos_base["excel_path"]),
            "--homi-path",
            str(insumos_sinteticos_base["homi_path"]),
            "--shp-path",
            str(tmp_path / "no_existe.shp"),
            "--output-dir",
            str(tmp_path / "out1"),
            "--report-path",
            str(tmp_path / "rep1.md"),
        ]
    )
    err_missing = capsys.readouterr().err
    assert rc_missing == 1
    assert "[ERROR]" in err_missing
    assert err_missing.isascii()

    # Caso B: --shp-path corrupto existente en disco (pyogrio DataSourceError)
    shp_corrupto = tmp_path / "corrupto.shp"
    shp_corrupto.write_bytes(b"no es un shapefile valido")
    rc_corrupt_shp = main(
        [
            "--excel-path",
            str(insumos_sinteticos_base["excel_path"]),
            "--homi-path",
            str(insumos_sinteticos_base["homi_path"]),
            "--shp-path",
            str(shp_corrupto),
            "--output-dir",
            str(tmp_path / "out2"),
            "--report-path",
            str(tmp_path / "rep2.md"),
        ]
    )
    err_corrupt_shp = capsys.readouterr().err
    assert rc_corrupt_shp == 1
    assert "[ERROR]" in err_corrupt_shp
    assert err_corrupt_shp.isascii()

    # Caso C: --excel-path corrupto (BadZipFile / InvalidFileException)
    excel_corrupto = tmp_path / "corrupto.xlsx"
    excel_corrupto.write_bytes(b"archivo corrupto")
    rc_corrupt_xlsx = main(
        [
            "--excel-path",
            str(excel_corrupto),
            "--homi-path",
            str(insumos_sinteticos_base["homi_path"]),
            "--shp-path",
            str(insumos_sinteticos_base["shp_path"]),
            "--output-dir",
            str(tmp_path / "out3"),
            "--report-path",
            str(tmp_path / "rep3.md"),
        ]
    )
    err_corrupt_xlsx = capsys.readouterr().err
    assert rc_corrupt_xlsx == 1
    assert "[ERROR]" in err_corrupt_xlsx
    assert err_corrupt_xlsx.isascii()


# =========================================================================
# Escenario 14 (Integracion solo lectura sobre insumos reales -> tmp_path)
# =========================================================================
def test_integracion_insumos_reales_en_tmp_path(tmp_path: Path) -> None:
    out_dir = tmp_path / "fase6a_real"
    rep_path = tmp_path / "verificacion_real.md"

    assert ue.DEFAULT_OUTPUT_DIR.name == "fase6a"
    res = ejecutar_pipeline(output_dir=out_dir, report_path=rep_path, escribir=True)

    assert len(res.df_poblacion) == 5_746
    assert len(res.df_tasas_anual) == 3_270
    assert len(res.df_tasas_mensual) == 39_240
    assert len(res.gdf_continental) == 218

    assert res.validacion.total_homicidios == 38_565
    assert int(res.df_tasas_anual["homicidios"].sum()) == 38_565
    assert int(res.df_tasas_mensual["homicidios"].sum()) == 38_565
    assert res.validacion.max_error_aditivo_tasas <= 1e-9
    assert len(res.validacion.cantones_sin_homicidios) == 5
    assert res.validacion.homicidios_la_concordia == 193

    # Relectura desde disco de los 5 artefactos generados en tmp_path
    df_pob = pd.read_parquet(out_dir / ARCHIVO_POBLACION)
    df_anual = pd.read_parquet(out_dir / ARCHIVO_TASAS_ANUAL)
    df_mensual = pd.read_parquet(out_dir / ARCHIVO_TASAS_MENSUAL)
    gdf_cont = gpd.read_file(out_dir / ARCHIVO_GPKG_CONTINENTAL)

    assert tuple(df_pob.columns) == COLUMNAS_POBLACION
    assert tuple(df_anual.columns) == COLUMNAS_TASAS_ANUAL
    assert tuple(df_mensual.columns) == COLUMNAS_TASAS_MENSUAL
    assert tuple(gdf_cont.columns) == COLUMNAS_GPKG

    assert int(df_pob.isna().sum().sum()) == 0
    assert int(df_anual.isna().sum().sum()) == 0
    assert int(df_mensual.isna().sum().sum()) == 0
    assert int(gdf_cont.isna().sum().sum()) == 0

    assert gdf_cont.crs is not None and gdf_cont.crs.to_epsg() == EPSG_SALIDA
    assert bool(gdf_cont.geometry.is_valid.all())
    assert bool(gdf_cont.geometry.geom_type.isin({"Polygon", "MultiPolygon"}).all())

    # Verificar puente de La Concordia y presencia 218/218 en nxcantones.shp
    shp_real = gpd.read_file(ue.DEFAULT_SHP_PATH)
    codigos_shp_reales = set(shp_real["DPA_CANTON"].astype(str).str.strip().str.zfill(4))
    codigos_puente = set(gdf_cont["dpa_canton_shp"].astype(str))
    assert len(codigos_puente) == 218
    assert codigos_puente.issubset(codigos_shp_reales)

    lc_gpkg = gdf_cont.loc[gdf_cont["dpa_canton"].astype(str) == "2302"].iloc[0]
    assert str(lc_gpkg["dpa_canton_shp"]) == "0808"

    # Cruce 1:N directo entre .gpkg relectura y ambos paneles
    cruce_anual = gdf_cont[["dpa_canton", "geometry"]].merge(
        df_anual, on="dpa_canton", how="inner", validate="one_to_many"
    )
    cruce_mensual = gdf_cont[["dpa_canton", "geometry"]].merge(
        df_mensual, on="dpa_canton", how="inner", validate="one_to_many"
    )
    assert len(cruce_anual) == 3_270
    assert len(cruce_mensual) == 39_240
    assert int(cruce_anual["homicidios"].sum()) == 38_565
    assert int(cruce_mensual["homicidios"].sum()) == 38_565

    assert rep_path.exists()
    rep_texto = rep_path.read_text(encoding="utf-8")
    assert "38,565" in rep_texto
    assert "PASS" in rep_texto
