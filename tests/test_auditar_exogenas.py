"""Pruebas unitarias aisladas para casos borde de src.eda_espaciotemporal.auditar_exogenas.

Usa únicamente libros sintéticos en tmp_path y un catálogo territorial sintético
(más una prueba de solo lectura sobre nxcantones.shp), sin modificar archivos
ni pruebas de las Fases 1 a 5.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
import re
import zipfile

import openpyxl
import pytest

from src.eda_espaciotemporal import auditar_exogenas as mod


def _catalogo_sintetico() -> mod.CatalogoTerritorialINEC:
    """Construye un catálogo INEC compacto en memoria para aislar las pruebas."""
    dpa_prov = (
        ("01", "AZUAY"),
        ("02", "BOLIVAR"),
        ("04", "CARCHI"),
        ("07", "EL ORO"),
        ("09", "GUAYAS"),
        ("11", "LOJA"),
        ("13", "MANABI"),
        ("17", "PICHINCHA"),
        ("18", "TUNGURAHUA"),
        ("20", "GALAPAGOS"),
    )
    dpa_canton = (
        ("0101", "CUENCA"),
        ("0402", "BOLIVAR"),
        ("0701", "MACHALA"),
        ("0901", "GUAYAQUIL"),
        ("1101", "LOJA"),
        ("1116", "OLMEDO"),
        ("1302", "BOLIVAR"),
        ("1318", "OLMEDO"),
        ("1701", "QUITO"),
        ("1801", "AMBATO"),
        ("2001", "SAN CRISTOBAL"),
        ("2002", "ISABELA"),
        ("2003", "SANTA CRUZ"),
    )
    provs = frozenset(p for _, p in dpa_prov)
    cantones = frozenset(c for _, c in dpa_canton)
    return mod.CatalogoTerritorialINEC(
        disponible=True,
        nota="Catalogo sintetico de prueba",
        provincias=provs,
        provincias_continentales=provs - {"GALAPAGOS"},
        cantones_nombres_unicos=cantones,
        cantones_galapagos=frozenset({"SAN CRISTOBAL", "ISABELA", "SANTA CRUZ"}),
        ex_znd=frozenset({"9001", "9003", "9004"}),
        dpa_provincias=dpa_prov,
        dpa_cantones=dpa_canton,
        homonimos_prov_canton=frozenset({"BOLIVAR", "LOJA"}),
        cantones_multiprovincia=frozenset({"BOLIVAR", "OLMEDO"}),
    )


def _reescribir_sheet_xml(ruta_xlsx: Path, transformador) -> None:
    """Reescribe xl/worksheets/sheet1.xml dentro de un .xlsx temporal."""
    tmp_zip = ruta_xlsx.with_suffix(".tmp.xlsx")
    with zipfile.ZipFile(ruta_xlsx, "r") as zin, zipfile.ZipFile(tmp_zip, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "xl/worksheets/sheet1.xml":
                texto = data.decode("utf-8")
                data = transformador(texto).encode("utf-8")
            zout.writestr(item, data)
    tmp_zip.replace(ruta_xlsx)


def test_catalogo_real_nxcantones_cardinalidad():
    """Verifica la partición 24 provincias, 221 códigos DPA cantón y 3 ex-ZND."""
    cat = mod.cargar_catalogo_territorial_inec()
    assert cat.disponible is True
    assert len(cat.dpa_provincias) == 24
    assert len(cat.provincias_continentales) == 23
    assert len(cat.dpa_cantones) == 221
    assert len(cat.cantones_galapagos) == 3
    assert cat.ex_znd == frozenset({"9001", "9003", "9004"})
    assert "BOLIVAR" in cat.cantones_multiprovincia
    assert "OLMEDO" in cat.cantones_multiprovincia
    assert "LOJA" in cat.homonimos_prov_canton


def test_caso_1_encabezados_desplazados_celdas_especiales_y_deduplicacion(tmp_path: Path):
    """Prueba 0/False/\\xa0, >12 cols y deduplicación <=20 vs separación >20 filas."""
    wb = openpyxl.Workbook()

    # Hoja corta (<=20 filas no vacías) con margen A vacío, 0, False, \xa0 y 15 columnas
    ws_corta = wb.active
    ws_corta.title = "Corta"
    ws_corta.cell(row=1, column=1, value="   \xa0  ")  # Fila visualmente vacía
    ws_corta.cell(row=3, column=2, value="Indicador")
    for idx in range(3, 16):
        ws_corta.cell(row=3, column=idx, value=2010 + (idx - 3))
    ws_corta.cell(row=4, column=2, value=0)
    ws_corta.cell(row=4, column=3, value=False)
    ws_corta.cell(row=4, column=15, value=99)

    # Hoja larga (>20 filas no vacías)
    ws_larga = wb.create_sheet("Larga")
    ws_larga.append(["Anio", "Valor"])
    for i in range(1, 26):
        ws_larga.append([2000 + (i % 15), i * 10])

    ruta = tmp_path / "prueba_basica.xlsx"
    wb.save(ruta)

    reporte = mod.ejecutar_auditoria(
        input_dir=tmp_path,
        output_md=tmp_path / "out.md",
        catalogo=_catalogo_sintetico(),
    )
    assert len(reporte.archivos) == 1
    arch = reporte.archivos[0]
    assert arch.estado == "OK"

    h_corta, h_larga = arch.hojas
    assert h_corta.filas_no_vacias == 2
    assert h_corta.max_col_real == 15
    assert h_corta.head_rows[0].fila_excel == 3
    assert h_corta.head_rows[0].cols_omitidas == 3
    assert h_corta.head_rows[1].celdas[1] == 0
    assert h_corta.head_rows[1].celdas[2] is False
    # Años hasta 2022 presentes incluso en columnas M..O (>12)
    assert 2022 in h_corta.anios_detectados

    md = mod.renderizar_markdown(reporte)
    assert "Vista previa completa (2 filas no vacías" in md
    assert "+3 cols" in md
    assert "Primeras 15 filas no vacías" in md
    assert "Últimas 5 filas no vacías" in md
    assert h_larga.filas_no_vacias == 26


def test_caso_2_dimension_rota_y_sin_dimension(tmp_path: Path):
    """Prueba recuperación con ws.reset_dimensions() ante A1:A1 y ausencia de <dimension>."""
    # Caso 2a: <dimension ref="A1:A1"/>
    ruta_trunc = tmp_path / "dim_truncada.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    for r in range(1, 12):
        ws.cell(row=r, column=1, value=f"Fila {r}")
        ws.cell(row=r, column=4, value=2010 + r)
    wb.save(ruta_trunc)
    _reescribir_sheet_xml(
        ruta_trunc,
        lambda xml: re.sub(r'<dimension\s+ref="[^"]+"\s*/>', '<dimension ref="A1:A1"/>', xml),
    )

    # Caso 2b: sin etiqueta <dimension>
    ruta_sin = tmp_path / "sin_dim.xlsx"
    wb2 = openpyxl.Workbook()
    ws2 = wb2.active
    ws2.append(["Anio", "Valor"])
    ws2.append([2024, 123])
    wb2.save(ruta_sin)
    _reescribir_sheet_xml(
        ruta_sin,
        lambda xml: re.sub(r'<dimension\s+ref="[^"]+"\s*/>', "", xml),
    )

    reporte = mod.ejecutar_auditoria(
        input_dir=tmp_path,
        output_md=tmp_path / "out.md",
        catalogo=_catalogo_sintetico(),
    )
    por_nombre = {a.nombre: a for a in reporte.archivos}
    assert por_nombre["dim_truncada.xlsx"].hojas[0].filas_no_vacias == 11
    assert por_nombre["dim_truncada.xlsx"].hojas[0].dim_declarada == "A1:A1"
    assert por_nombre["sin_dim.xlsx"].hojas[0].filas_no_vacias == 2
    assert por_nombre["sin_dim.xlsx"].hojas[0].dim_declarada == "unsized"


def test_caso_3_merge_cells_y_formulas_con_y_sin_cache(tmp_path: Path):
    """Verifica <mergeCells> en filas 1..15 y distinción entre <f> con <v> y sin <v>."""
    ruta = tmp_path / "merges_formulas.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Datos"
    ws.merge_cells("A1:D1")
    ws["A1"] = "Encabezado combinado"
    ws["A2"] = "=SUM(B2:C2)"  # Sin valor cacheado tras guardar con openpyxl
    ws["B2"] = 10
    ws["C2"] = 20
    ws["A3"] = "=B2+C2"  # Inyectaremos <v>30</v> para comprobar que NO cuenta como sin caché
    ws["A4"] = "=B2*2"   # Inyectaremos <v/> vacío para comprobar que SÍ cuenta como sin caché
    wb.save(ruta)

    def inyectar_valores_formula(xml: str) -> str:
        xml = xml.replace("<f>B2+C2</f>", "<f>B2+C2</f><v>30</v>")
        xml = xml.replace("<f>B2*2</f>", "<f>B2*2</f><v/>")
        return xml

    _reescribir_sheet_xml(ruta, inyectar_valores_formula)

    tam_xml, tam_ss, excede, meta_map = mod.inspeccionar_zip_ooxml(ruta)
    assert excede is False
    assert tam_xml >= 0.0
    assert tam_ss >= 0.0
    meta = meta_map["Datos"]
    assert meta.num_merge_cells == 1
    assert "A1:D1" in meta.merges_en_head
    # A2 (sin <v>) y A4 (<v/> vacío) = 2; A3 (<v>30</v>) NO cuenta
    assert meta.formulas_sin_cache == 2

    reporte = mod.ejecutar_auditoria(
        input_dir=tmp_path,
        output_md=tmp_path / "out.md",
        catalogo=_catalogo_sintetico(),
    )
    banderas = reporte.archivos[0].hojas[0].banderas
    assert "MERGED_CELLS_IN_HEAD" in banderas
    assert "FORMULA_NO_CACHE" in banderas


def test_caso_4_chartsheet_y_hoja_oculta(tmp_path: Path):
    """Verifica manejo seguro de Chartsheet y etiquetado de hojas ocultas."""
    from openpyxl.chart import BarChart, Reference

    ruta = tmp_path / "chart_y_oculta.xlsx"
    wb = openpyxl.Workbook()
    ws_vis = wb.active
    ws_vis.title = "Visible"
    ws_vis.append(["Anio", "Dato"])
    ws_vis.append([2023, 5])

    ws_hid = wb.create_sheet("Oculta")
    ws_hid.sheet_state = "hidden"
    ws_hid.append(["Nota interna"])

    cs = wb.create_chartsheet("Grafico1")
    chart = BarChart()
    chart.add_data(Reference(ws_vis, min_col=2, min_row=1, max_row=2))
    cs.add_chart(chart)
    wb.save(ruta)

    reporte = mod.ejecutar_auditoria(
        input_dir=tmp_path,
        output_md=tmp_path / "out.md",
        catalogo=_catalogo_sintetico(),
    )
    arch = reporte.archivos[0]
    assert arch.estado == "OK"
    por_hoja = {h.nombre: h for h in arch.hojas}
    assert por_hoja["Oculta"].sheet_state == "hidden"
    assert "HIDDEN_SHEET" in por_hoja["Oculta"].banderas
    assert por_hoja["Grafico1"].tipo_hoja == "HOJA_GRAFICO"
    assert "CHARTSHEET" in por_hoja["Grafico1"].banderas


def test_caso_5_carpeta_mixta_codigos_salida_glob_y_topes_tamano(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Prueba .xls, .ods, .csv, ~$*, corrupto, --glob, carpeta vacía, inexistente y topes MB."""
    # 5a. Carpeta vacía -> código 0
    vacia = tmp_path / "vacia"
    vacia.mkdir()
    assert mod.main(["--input-dir", str(vacia), "--output", str(tmp_path / "vacia.md")]) == 0

    # 5b. Carpeta inexistente -> código 1
    assert mod.main(["--input-dir", str(tmp_path / "no_existe"), "--output", str(tmp_path / "err.md")]) == 1

    # 5c. Carpeta mixta
    mixta = tmp_path / "mixta"
    mixta.mkdir()
    wb = openpyxl.Workbook()
    wb.active.append(["Anio", "Valor"])
    wb.active.append([2024, 1])
    wb.save(mixta / "valido.xlsx")
    (mixta / "legado.xls").write_bytes(b"fake xls")
    (mixta / "otro.ods").write_bytes(b"fake ods")
    (mixta / "notas.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (mixta / "~$borrador.xlsx").write_bytes(b"lock")
    (mixta / "corrupto.xlsx").write_bytes(b"not a zip archive")

    out_md = tmp_path / "mixta.md"
    exit_code = mod.main(["--input-dir", str(mixta), "--output", str(out_md)])
    assert exit_code == 2
    assert out_md.exists()

    reporte = mod.ejecutar_auditoria(mixta, out_md, catalogo=_catalogo_sintetico())
    assert reporte.total_descubiertos == 6
    assert reporte.temporales_office == 1
    assert reporte.otros_no_excel == 1
    estados = {a.nombre: a.estado for a in reporte.archivos}
    assert estados == {
        "corrupto.xlsx": "READ_ERROR",
        "legado.xls": "UNSUPPORTED_XLS",
        "otro.ods": "UNSUPPORTED_FORMAT",
        "valido.xlsx": "OK",
    }

    # 5d. Filtro --glob solo sobre valido.xlsx -> código 0
    assert mod.main(["--input-dir", str(mixta), "--output", str(tmp_path / "glob.md"), "--glob", "valido*"]) == 0

    # 5e. Monkeypatch seguro de UMBRAL_MB_COMPRIMIDO y UMBRAL_MB_XML_MAX (sin tocar Path.stat)
    monkeypatch.setattr(mod, "UMBRAL_MB_COMPRIMIDO", -1.0)
    rep_30 = mod.ejecutar_auditoria(mixta, out_md, patron_glob="valido.xlsx", catalogo=_catalogo_sintetico())
    assert "SIZE_GT_30MB" in rep_30.archivos[0].banderas

    monkeypatch.setattr(mod, "UMBRAL_MB_XML_MAX", -1.0)
    rep_xml = mod.ejecutar_auditoria(mixta, out_md, patron_glob="valido.xlsx", catalogo=_catalogo_sintetico())
    assert rep_xml.archivos[0].estado == "SKIPPED_TOO_LARGE"
    assert "XML_TOO_LARGE" in rep_xml.archivos[0].banderas


def test_caso_6_acumulacion_filas_largas_cols_A_F_y_topes_escaneo(tmp_path: Path):
    """Verifica acumulación más allá de fila 20 (en cols D..F) y banderas de truncamiento."""
    ruta = tmp_path / "larga_df.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Cantones"
    # Encabezado ancho en fila 2 (años 2010..2024 extendidos más allá de columna L)
    ws.cell(row=2, column=4, value="DPA_CANTON")
    ws.cell(row=2, column=5, value="Canton")
    for idx, anio in enumerate(range(2010, 2025), start=6):
        ws.cell(row=2, column=idx, value=anio)

    # 30 filas de datos; fila 28 tiene QUITO en col E y 1701 en col D (fuera de head 15 y tail 5)
    for r in range(3, 33):
        ws.cell(row=r, column=4, value="0901" if r < 25 else "1701")
        ws.cell(row=r, column=5, value="GUAYAQUIL" if r < 25 else "QUITO")
        ws.cell(row=r, column=6, value=r)
    wb.save(ruta)

    cat = _catalogo_sintetico()
    rep = mod.ejecutar_auditoria(tmp_path, tmp_path / "out.md", catalogo=cat)
    hoja = rep.archivos[0].hojas[0]
    assert hoja.faltantes_2010_2023 == ()
    assert hoja.tiene_2024 is True
    assert hoja.coincidencias_canton_nombre == 2
    assert hoja.coincidencias_dpa_canton == 2

    # Tope de filas escaneadas
    rep_cap = mod.ejecutar_auditoria(tmp_path, tmp_path / "out.md", max_scan_rows=10, catalogo=cat)
    assert "SCAN_TRUNCATED_ROW_CAP" in rep_cap.archivos[0].hojas[0].banderas

    # Tope de filas vacías consecutivas
    ruta_vac = tmp_path / "vacias_consecutivas.xlsx"
    wb2 = openpyxl.Workbook()
    ws2 = wb2.active
    ws2.cell(row=1, column=1, value="Inicio")
    ws2.cell(row=30, column=1, value="Cola")
    wb2.save(ruta_vac)
    rep_vac = mod.ejecutar_auditoria(
        tmp_path,
        tmp_path / "out.md",
        patron_glob="vacias_consecutivas.xlsx",
        max_consecutive_empty=5,
        catalogo=cat,
    )
    assert "SCAN_TRUNCATED_EMPTY_STREAK" in rep_vac.archivos[0].hojas[0].banderas


def test_caso_7_geografia_cadencia_sanitizacion_html_y_sin_shapefile(tmp_path: Path):
    """Verifica 5 ciudades ENEMDU, homónimos, pie excluido, DPA sin cero, cadencia mixta, HTML escape y fallback."""
    ruta = tmp_path / "senales.xlsx"
    wb = openpyxl.Workbook()

    # Hoja 1: 5 ciudades ENEMDU + homónimos + pie con Quito + DPA sin cero en col D (y 101 ignorado en col H)
    ws1 = wb.active
    ws1.title = "ENEMDU<tag>"
    ws1.append(["", "Periodo", "Nota", "Cod_DPA", "Ciudad", "Provincia", "Medida", "Conteo"])
    ciudades = ["Guayaquil", "Cuenca", "Machala", "Ambato", "Loja", "Bolívar"]
    for idx, c in enumerate(ciudades, start=2):
        ws1.cell(row=idx, column=2, value=date(2020, idx, 1))
        ws1.cell(row=idx, column=3, value="Capítulo II de metodología institucional extensa")
        ws1.cell(row=idx, column=4, value=101 if idx == 2 else 901)
        ws1.cell(row=idx, column=5, value=c)
        ws1.cell(row=idx, column=8, value=101)
    # Pie de página con Quito que debe excluirse y cierre </details> para probar html.escape
    ws1.cell(row=10, column=1, value="Fuente: INEC, Quito | </details><script>alert(1)</script>\nSegunda línea")

    # Hoja 2: Cambio de cadencia trimestral (2019-2020: 4) -> mensual (2021-2022: 12) + frontera parcial 2023 (3)
    ws2 = wb.create_sheet("Cadencia")
    ws2.append(["Anio", "Periodo", "Tasa"])
    for anio in (2019, 2020):
        for t in ("T1", "T2", "T3", "T4"):
            ws2.append([anio, t, 5.0])
    meses = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
    for anio in (2021, 2022):
        for m in meses:
            ws2.append([anio, m, 6.0])
    for m in meses[:3]:
        ws2.append([2023, m, 7.0])

    wb.save(ruta)

    cat = _catalogo_sintetico()
    rep = mod.ejecutar_auditoria(tmp_path, tmp_path / "out.md", catalogo=cat)
    h1, h2 = rep.archivos[0].hojas

    assert "HOMONYM_PROV_CANTON" in h1.banderas
    assert "MULTI_PROVINCE_CANTON" in h1.banderas
    assert "SUBSET_CANTONAL_3_10" in h1.banderas
    assert "DPA_LEADING_ZERO_LOST" in h1.banderas
    assert "ROMAN_AMBIGUOUS" in h1.banderas
    # Quito solo estaba en la fila "Fuente: INEC, Quito", por lo que NO debe haberse contado
    assert all("Quito" not in e.valor_literal for e in h1.evidencia_geo)

    assert "MIXED_CADENCE" in h2.banderas
    cad_dict = dict(h2.cadencia_por_anio)
    assert cad_dict[2019] == 4
    assert cad_dict[2021] == 12

    # Sanitización Markdown y HTML escape
    md = mod.renderizar_markdown(rep)
    assert "ENEMDU&lt;tag&gt;" in md
    assert "&lt;/details&gt;&lt;script&gt;" in md
    assert "\\|" in md
    assert "↵" in md

    # Verificación de que 101 en col H (fuera de A..F y sin encabezado DPA) NO activa DPA_LEADING_ZERO_LOST
    ruta_num = tmp_path / "solo_num.xlsx"
    wb_num = openpyxl.Workbook()
    ws_n = wb_num.active
    ws_n.cell(row=1, column=8, value="Total_Casos")
    ws_n.cell(row=2, column=8, value=101)
    wb_num.save(ruta_num)
    rep_num = mod.ejecutar_auditoria(
        tmp_path, tmp_path / "num.md", patron_glob="solo_num.xlsx", catalogo=cat
    )
    assert "DPA_LEADING_ZERO_LOST" not in rep_num.archivos[0].hojas[0].banderas

    # Fallback sin shapefile
    cat_faltante = mod.cargar_catalogo_territorial_inec(tmp_path / "no_existe.shp")
    assert cat_faltante.disponible is False
    rep_fb = mod.ejecutar_auditoria(
        tmp_path, tmp_path / "fb.md", patron_glob="solo_num.xlsx", catalogo=cat_faltante
    )
    assert rep_fb.catalogo_disponible is False
