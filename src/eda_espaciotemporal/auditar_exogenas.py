"""Auditoría de solo lectura de fuentes exógenas Excel (Fase 6).

Inspecciona libros ``.xlsx`` institucionales (INEC, BCE, MDG, SNAI) sin
modificar los insumos originales ni archivos de las Fases 1 a 5. Combina una
sonda liviana ZIP/OOXML en librería estándar con streaming ``openpyxl`` en modo
``read_only=True, data_only=True``, acumula conteos factuales con evidencia
literal de celda y genera ``reports/eda/auditoria_exogenas_raw.md`` junto con
un resumen compacto ASCII para consola.

Uso:
    python -m src.eda_espaciotemporal.auditar_exogenas
    python -m src.eda_espaciotemporal.auditar_exogenas --input-dir data/external
"""

from __future__ import annotations

import argparse
from collections import deque
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
import fnmatch
import html
from pathlib import Path, PurePosixPath
import platform
import re
import sys
import time
from typing import Literal
import xml.etree.ElementTree as ET
import zipfile

import geopandas as gpd
import openpyxl
from openpyxl.chartsheet import Chartsheet
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException

from src.ingesta.config import (
    ANIO_MAXIMO,
    ARCHIVO_SHAPEFILE_CANTONES,
    MAPEO_CARACTERES_CORRUPTOS_SHP,
    PROJECT_ROOT,
    PROVINCIA_INSULAR,
    RAW_DIR,
    REPORTS_DIR,
)
from src.utils.texto import normalizar_texto

# ── Rutas locales por defecto (trasladar a src/ingesta/config.py en Fase 6) ──
DEFAULT_INPUT_DIR: Path = RAW_DIR / "variables_adicionales"
DEFAULT_OUTPUT_MD: Path = REPORTS_DIR / "eda" / "auditoria_exogenas_raw.md"

# ── Umbrales y límites de escaneo ──
UMBRAL_MB_COMPRIMIDO: float = 30.0
UMBRAL_MB_XML_ALERTA: float = 150.0
UMBRAL_MB_XML_MAX: float = 300.0
UMBRAL_MB_SHARED_STRINGS_MAX: float = 100.0

MAX_SCAN_ROWS: int = 100_000
MAX_CONSECUTIVE_EMPTY_ROWS: int = 500
MAX_FILAS_HEAD: int = 15
MAX_FILAS_TAIL: int = 5
MAX_FILAS_HEADER_SCAN: int = 20
MAX_COL_ETIQUETA_SCAN: int = 6  # Columnas A..F
MAX_COLS_PREVIEW: int = 12  # Columnas A..L
MAX_CHARS_CELDA: int = 70
MAX_MERGES_MUESTRA: int = 10
MAX_EVIDENCIA_TEMPORAL: int = 5
MAX_EVIDENCIA_GEO: int = 8

ANIO_MIN_DETECCION: int = 2000
ANIO_MAX_DETECCION: int = 2035
VENTANA_PLAN: tuple[int, ...] = tuple(range(2010, 2024))
VENTANA_AMPLIADA: tuple[int, ...] = tuple(range(2010, ANIO_MAXIMO + 1))

EXTENSIONES_NO_SOPORTADAS_OTRAS: frozenset[str] = frozenset({".xlsb", ".ods", ".xlsm"})
PREFIJOS_PIE_PAGINA: tuple[str, ...] = ("FUENTE:", "NOTA:", "ELABORACION:", "OBSERVACION:")
PALABRAS_ENCABEZADO_DPA: tuple[str, ...] = ("DPA", "COD", "CANTON", "PROV")
ETIQUETAS_NACIONAL: frozenset[str] = frozenset(
    {"NACIONAL", "TOTAL NACIONAL", "ECUADOR", "REPUBLICA DEL ECUADOR", "PAIS"}
)

# ── Vocabularios cerrados ──
FileStatus = Literal[
    "OK",
    "UNSUPPORTED_XLS",
    "UNSUPPORTED_FORMAT",
    "SKIPPED_TOO_LARGE",
    "READ_ERROR",
]
SheetKind = Literal["HOJA_CON_DATOS", "HOJA_VACIA", "HOJA_GRAFICO"]
AlertFlag = Literal[
    "SIZE_GT_30MB",
    "XML_GT_150MB",
    "XML_TOO_LARGE",
    "MERGED_CELLS_IN_HEAD",
    "FORMULA_NO_CACHE",
    "HIDDEN_SHEET",
    "CHARTSHEET",
    "SCAN_TRUNCATED_ROW_CAP",
    "SCAN_TRUNCATED_EMPTY_STREAK",
    "ROMAN_AMBIGUOUS",
    "MIXED_CADENCE",
    "HOMONYM_PROV_CANTON",
    "MULTI_PROVINCE_CANTON",
    "SUBSET_CANTONAL_3_10",
    "DPA_LEADING_ZERO_LOST",
    "YEARS_MISSING_2010_2023",
    "YEAR_2024_MISSING",
]

# ── Expresiones regulares temporales ──
_RE_ANIO_EXPLICITO = re.compile(r"(?<!\d)(20(?:0\d|1\d|2\d|3[0-5]))(?!\d)")
_RE_ANIO_MES_NUM = re.compile(
    r"(?<!\d)(20(?:0\d|1\d|2\d|3[0-5]))[-/.](0?[1-9]|1[0-2])(?!\d)"
)
_RE_MES_ANIO_NUM = re.compile(
    r"(?<!\d)(0?[1-9]|1[0-2])[-/.](20(?:0\d|1\d|2\d|3[0-5]))(?!\d)"
)
_RE_ANIO_TRIM = re.compile(
    r"(?<!\d)(20(?:0\d|1\d|2\d|3[0-5]))[\s\-_/.]*(?:T|Q|TRIM(?:ESTRE)?\.?\s*)([1-4])(?!\d)"
)
_RE_TRIM_ANIO = re.compile(
    r"(?:T|Q|TRIM(?:ESTRE)?\.?\s*)([1-4])[\s\-_/.]*(20(?:0\d|1\d|2\d|3[0-5]))(?!\d)"
)
_RE_ROMANO_ANIO = re.compile(
    r"\b(IV|III|II|I)\b[\s\-_/.]*(20(?:0\d|1\d|2\d|3[0-5]))(?!\d)"
)
_RE_ANIO_ROMANO = re.compile(
    r"(?<!\d)(20(?:0\d|1\d|2\d|3[0-5]))[\s\-_/.]*\b(IV|III|II|I)\b"
)
_RE_TRIM_SOLO = re.compile(r"\b(?:T|Q)([1-4])\b|\bTRIM(?:ESTRE)?\.?\s*([1-4])\b")
_RE_ROMANO_CORTO = re.compile(r"^(?:TRIM(?:ESTRE)?\.?\s*)?(I|II|III|IV)$")
_RE_ROMANO_EN_TEXTO = re.compile(r"\b(I|II|III|IV)\b")
_RE_FILA_MERGE = re.compile(r"^[A-Z]+(\d+)")
_RE_SOLO_DIGITOS = re.compile(r"^\d{3,4}$")

_MESES_MAP: dict[str, str] = {
    "ENERO": "M01",
    "ENE": "M01",
    "JAN": "M01",
    "JANUARY": "M01",
    "FEBRERO": "M02",
    "FEB": "M02",
    "FEBRUARY": "M02",
    "MARZO": "M03",
    "MAR": "M03",
    "MARCH": "M03",
    "ABRIL": "M04",
    "ABR": "M04",
    "APR": "M04",
    "APRIL": "M04",
    "MAYO": "M05",
    "MAY": "M05",
    "JUNIO": "M06",
    "JUN": "M06",
    "JUNE": "M06",
    "JULIO": "M07",
    "JUL": "M07",
    "JULY": "M07",
    "AGOSTO": "M08",
    "AGO": "M08",
    "AUG": "M08",
    "AUGUST": "M08",
    "SEPTIEMBRE": "M09",
    "SETIEMBRE": "M09",
    "SEP": "M09",
    "SEPT": "M09",
    "SEPTEMBER": "M09",
    "OCTUBRE": "M10",
    "OCT": "M10",
    "OCTOBER": "M10",
    "NOVIEMBRE": "M11",
    "NOV": "M11",
    "NOVEMBER": "M11",
    "DICIEMBRE": "M12",
    "DIC": "M12",
    "DEC": "M12",
    "DECEMBER": "M12",
}
_RE_MES_TOKEN = re.compile(
    r"\b(" + "|".join(sorted(_MESES_MAP.keys(), key=len, reverse=True)) + r")\b"
)
_ROMANO_A_TRIM: dict[str, str] = {"I": "Q1", "II": "Q2", "III": "Q3", "IV": "Q4"}


# ── Contratos de datos inmutables ──


@dataclass(frozen=True)
class CatalogoTerritorialINEC:
    """Catálogo territorial INEC cargado en solo lectura sin geometrías."""

    disponible: bool
    nota: str
    provincias: frozenset[str] = frozenset()
    provincias_continentales: frozenset[str] = frozenset()
    cantones_nombres_unicos: frozenset[str] = frozenset()
    cantones_galapagos: frozenset[str] = frozenset()
    ex_znd: frozenset[str] = frozenset()
    dpa_provincias: tuple[tuple[str, str], ...] = ()
    dpa_cantones: tuple[tuple[str, str], ...] = ()
    homonimos_prov_canton: frozenset[str] = frozenset()
    cantones_multiprovincia: frozenset[str] = frozenset()


@dataclass(frozen=True)
class EvidenciaCelda:
    """Cita literal de una celda donde se observó una señal factual."""

    fila: int
    columna: str
    valor_literal: str
    categoria: str


@dataclass(frozen=True)
class FilaPreview:
    """Fila no vacía recortada a las columnas A..L para vista previa."""

    fila_excel: int
    celdas: tuple[object, ...]
    cols_omitidas: int


@dataclass(frozen=True)
class MetadatosXmlHoja:
    """Metadatos estructurales OOXML obtenidos mediante sonda stdlib."""

    num_merge_cells: int = 0
    merges_en_head: tuple[str, ...] = ()
    formulas_sin_cache: int = 0


@dataclass
class AcumuladorPistasHoja:
    """Acumulador mutable interno utilizado durante el recorrido en streaming."""

    anios: set[int] = field(default_factory=set)
    evidencia_anios: list[EvidenciaCelda] = field(default_factory=list)
    senales_periodicidad: set[str] = field(default_factory=set)
    periodos_por_anio: dict[int, set[str]] = field(default_factory=dict)
    evidencia_periodicidad: list[EvidenciaCelda] = field(default_factory=list)
    romano_ambiguo: bool = False
    provincias_match: set[str] = field(default_factory=set)
    cantones_nombre_match: set[str] = field(default_factory=set)
    dpa_canton_match: set[str] = field(default_factory=set)
    ex_znd_match: set[str] = field(default_factory=set)
    mencion_nacional: bool = False
    dpa_sin_cero_inicial: bool = False
    evidencia_geo: list[EvidenciaCelda] = field(default_factory=list)
    _evidencia_geo_valores: set[str] = field(default_factory=set)
    cols_dpa_header: set[int] = field(default_factory=set)
    _anios_por_col_header: dict[int, int] = field(default_factory=dict)


@dataclass(frozen=True)
class SheetAudit:
    """Resultado factual consolidado para una pestaña de Excel."""

    sheet_id: str
    nombre: str
    sheet_state: str
    tipo_hoja: SheetKind
    dim_declarada: str
    filas_no_vacias: int
    ultima_fila_no_vacia: int
    max_col_real: int
    filas_escaneadas: int
    meta_xml: MetadatosXmlHoja | None
    head_rows: tuple[FilaPreview, ...]
    tail_rows: tuple[FilaPreview, ...]
    anios_detectados: tuple[int, ...]
    faltantes_2010_2023: tuple[int, ...]
    tiene_2024: bool
    evidencia_anios: tuple[EvidenciaCelda, ...]
    senales_periodicidad: tuple[str, ...]
    cadencia_por_anio: tuple[tuple[int, int], ...]
    evidencia_periodicidad: tuple[EvidenciaCelda, ...]
    coincidencias_prov: int
    coincidencias_canton_nombre: int
    coincidencias_dpa_canton: int
    coincidencias_ex_znd: int
    mencion_nacional: bool
    evidencia_geo: tuple[EvidenciaCelda, ...]
    banderas: tuple[AlertFlag, ...]
    error_hoja: str | None = None


@dataclass(frozen=True)
class FileAudit:
    """Resultado factual consolidado para un archivo descubierto."""

    file_id: str
    nombre: str
    ruta_relativa_posix: str
    extension: str
    tamano_mb: float
    tamano_xml_mb: float | None
    tamano_shared_strings_mb: float | None
    estado: FileStatus
    banderas: tuple[AlertFlag, ...]
    nota_diagnostica: str
    tiempo_seg: float
    hojas: tuple[SheetAudit, ...] = ()


@dataclass(frozen=True)
class AuditReport:
    """Contenedor raíz compartido por los renderizadores Markdown y consola."""

    fecha_utc: str
    python_version: str
    openpyxl_version: str
    input_dir_posix: str
    output_md_posix: str
    catalogo_disponible: bool
    catalogo_nota: str
    total_descubiertos: int
    temporales_office: int
    otros_no_excel: int
    archivos: tuple[FileAudit, ...]


# ── Utilidades auxiliares ──


def _celda_no_vacia(valor: object) -> bool:
    """Retorna True si la celda contiene un dato real (preserva 0 y False)."""
    if valor is None:
        return False
    if isinstance(valor, str):
        return valor.replace("\xa0", " ").strip() != ""
    return True


def _reparar_y_normalizar_texto_shp(texto: object) -> str:
    """Aplica MAPEO_CARACTERES_CORRUPTOS_SHP antes de normalizar_texto()."""
    if not isinstance(texto, str):
        return ""
    reparado = texto
    for corrupto, reemplazo in MAPEO_CARACTERES_CORRUPTOS_SHP.items():
        reparado = reparado.replace(corrupto, reemplazo)
    return str(normalizar_texto(reparado))


def _ruta_relativa_segura(ruta: Path, base_alterna: Path) -> str:
    """Formatea una ruta POSIX relativa a PROJECT_ROOT sin exponer rutas absolutas."""
    ruta_res = ruta.resolve()
    try:
        return ruta_res.relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        try:
            rel_alt = ruta_res.relative_to(base_alterna.resolve()).as_posix()
            return rel_alt if rel_alt != "." else ruta_res.name
        except ValueError:
            return ruta_res.name


def _local_name(tag: str) -> str:
    """Extrae el nombre local de una etiqueta XML eliminando el namespace."""
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def _anchor_id(raw_id: str) -> str:
    """Normaliza un identificador [F01.S01] hacia un ancla HTML estable."""
    return re.sub(r"[^a-z0-9]+", "-", raw_id.lower()).strip("-")


# ── Etapa 0: Catálogo territorial INEC ──


def cargar_catalogo_territorial_inec(
    ruta_shp: Path = ARCHIVO_SHAPEFILE_CANTONES,
) -> CatalogoTerritorialINEC:
    """Carga únicamente la tabla de atributos de nxcantones.shp (sin geometrías)."""
    if not ruta_shp.exists():
        return CatalogoTerritorialINEC(
            disponible=False,
            nota=f"Shapefile INEC no encontrado en {_ruta_relativa_segura(ruta_shp, PROJECT_ROOT)}",
        )

    try:
        tabla = gpd.read_file(ruta_shp, ignore_geometry=True)
    except Exception as exc:  # noqa: BLE001
        return CatalogoTerritorialINEC(
            disponible=False,
            nota=f"Error al leer atributos del shapefile INEC ({type(exc).__name__}: {exc})",
        )

    columnas_requeridas = {"DPA_PROVIN", "DPA_DESPRO", "DPA_CANTON", "DPA_DESCAN"}
    faltantes = columnas_requeridas - set(tabla.columns)
    if faltantes:
        return CatalogoTerritorialINEC(
            disponible=False,
            nota=f"Faltan columnas DPA en shapefile INEC: {sorted(faltantes)}",
        )

    provincias: set[str] = set()
    provincias_cont: set[str] = set()
    cantones_nombres: set[str] = set()
    cantones_galapagos: set[str] = set()
    ex_znd: set[str] = set()
    dpa_prov: dict[str, str] = {}
    dpa_canton: dict[str, str] = {}
    canton_a_provs: dict[str, set[str]] = {}

    for _, fila in tabla.iterrows():
        cod_prov = str(fila["DPA_PROVIN"]).strip().zfill(2)
        cod_canton = str(fila["DPA_CANTON"]).strip().zfill(4)
        nom_prov = _reparar_y_normalizar_texto_shp(fila["DPA_DESPRO"])
        nom_canton = _reparar_y_normalizar_texto_shp(fila["DPA_DESCAN"])

        if cod_prov == "90":
            ex_znd.add(cod_canton)
            continue

        provincias.add(nom_prov)
        dpa_prov[cod_prov] = nom_prov
        dpa_canton[cod_canton] = nom_canton
        cantones_nombres.add(nom_canton)
        canton_a_provs.setdefault(nom_canton, set()).add(nom_prov)

        if nom_prov == PROVINCIA_INSULAR or cod_prov == "20":
            cantones_galapagos.add(nom_canton)
        else:
            provincias_cont.add(nom_prov)

    homonimos_prov_canton = frozenset(provincias & cantones_nombres)
    cantones_multiprov = frozenset(
        canton for canton, provs in canton_a_provs.items() if len(provs) > 1
    )

    nota = (
        f"INEC cargado ({len(dpa_prov)} provincias, {len(dpa_canton)} códigos DPA cantón "
        f"[{len(dpa_canton) - len(cantones_galapagos)} cont. + {len(cantones_galapagos)} Galápagos], "
        f"{len(cantones_nombres)} nombres únicos de cantón, {len(ex_znd)} ex-ZND código 90)"
    )

    return CatalogoTerritorialINEC(
        disponible=True,
        nota=nota,
        provincias=frozenset(provincias),
        provincias_continentales=frozenset(provincias_cont),
        cantones_nombres_unicos=frozenset(cantones_nombres),
        cantones_galapagos=frozenset(cantones_galapagos),
        ex_znd=frozenset(ex_znd),
        dpa_provincias=tuple(sorted(dpa_prov.items())),
        dpa_cantones=tuple(sorted(dpa_canton.items())),
        homonimos_prov_canton=homonimos_prov_canton,
        cantones_multiprovincia=cantones_multiprov,
    )


# ── Etapa 1b: Sonda ZIP/OOXML en librería estándar ──


def _normalizar_destino_ooxml(target: str) -> str | None:
    """Normaliza una ruta interna de workbook.xml.rels rechazando rutas inseguras."""
    limpio = target.replace("\\", "/").strip()
    if not limpio:
        return None
    if limpio.startswith("/"):
        candidato = limpio.lstrip("/")
    else:
        candidato = f"xl/{limpio}"
    partes = PurePosixPath(candidato).parts
    if ".." in partes:
        return None
    normalizado = "/".join(partes)
    if not normalizado.lower().startswith("xl/worksheets/"):
        return None
    return normalizado


def _mapear_hojas_xml(zf: zipfile.ZipFile) -> dict[str, str]:
    """Asocia cada nombre de hoja en workbook.xml a su miembro xl/worksheets/*.xml."""
    miembros = {info.filename.lower(): info.filename for info in zf.infolist()}
    wb_path = miembros.get("xl/workbook.xml")
    rels_path = miembros.get("xl/_rels/workbook.xml.rels")
    if not wb_path or not rels_path:
        return {}

    rid_a_target: dict[str, str] = {}
    with zf.open(rels_path) as fh:
        tree_rels = ET.parse(fh)
        for elem in tree_rels.getroot():
            if _local_name(elem.tag) != "Relationship":
                continue
            if elem.attrib.get("TargetMode", "").lower() == "external":
                continue
            rid = elem.attrib.get("Id")
            target = elem.attrib.get("Target", "")
            norm = _normalizar_destino_ooxml(target)
            if rid and norm and norm.lower() in miembros:
                rid_a_target[rid] = miembros[norm.lower()]

    hoja_a_miembro: dict[str, str] = {}
    with zf.open(wb_path) as fh:
        tree_wb = ET.parse(fh)
        for elem in tree_wb.getroot().iter():
            if _local_name(elem.tag) != "sheet":
                continue
            nombre = elem.attrib.get("name")
            rid = None
            for k, v in elem.attrib.items():
                if _local_name(k) == "id":
                    rid = v
                    break
            if nombre and rid and rid in rid_a_target:
                hoja_a_miembro[nombre] = rid_a_target[rid]

    return hoja_a_miembro


def _escanear_xml_hoja(zf: zipfile.ZipFile, miembro_xml: str) -> MetadatosXmlHoja:
    """Recorre el XML de una hoja con iterparse manteniendo memoria acotada."""
    num_merges = 0
    merges_head: list[str] = []
    formulas_sin_cache = 0

    root: ET.Element | None = None
    with zf.open(miembro_xml) as fh:
        for evento, elem in ET.iterparse(fh, events=("start", "end")):
            if evento == "start":
                if root is None:
                    root = elem
                continue

            tag = _local_name(elem.tag)
            if tag == "c":
                tiene_formula = False
                tiene_valor_cacheado = False
                tipo_celda = elem.attrib.get("t", "")
                for hijo in elem:
                    h_tag = _local_name(hijo.tag)
                    if h_tag == "f":
                        tiene_formula = True
                    elif h_tag == "v":
                        if hijo.text is not None and hijo.text.strip() != "":
                            tiene_valor_cacheado = True
                if tiene_formula and not tiene_valor_cacheado and tipo_celda != "str":
                    formulas_sin_cache += 1
                elem.clear()
            elif tag == "mergeCell":
                num_merges += 1
                ref = elem.attrib.get("ref", "")
                m = _RE_FILA_MERGE.match(ref)
                if m and int(m.group(1)) <= MAX_FILAS_HEAD and len(merges_head) < MAX_MERGES_MUESTRA:
                    merges_head.append(ref)
                elem.clear()
            elif tag == "row":
                elem.clear()
                if root is not None:
                    root.clear()

    return MetadatosXmlHoja(
        num_merge_cells=num_merges,
        merges_en_head=tuple(merges_head),
        formulas_sin_cache=formulas_sin_cache,
    )


def inspeccionar_zip_ooxml(
    ruta_xlsx: Path,
) -> tuple[float, float, bool, dict[str, MetadatosXmlHoja]]:
    """Pre-inspecciona un .xlsx vía zipfile + ET.iterparse antes de abrir openpyxl."""
    with zipfile.ZipFile(ruta_xlsx, "r") as zf:
        infos = zf.infolist()
        xml_bytes = sum(
            info.file_size
            for info in infos
            if info.filename.lower().endswith((".xml", ".rels"))
        )
        shared_bytes = sum(
            info.file_size
            for info in infos
            if info.filename.lower() == "xl/sharedstrings.xml"
        )
        tamano_xml_mb = round(xml_bytes / (1024 * 1024), 2)
        tamano_shared_mb = round(shared_bytes / (1024 * 1024), 2)

        if tamano_xml_mb > UMBRAL_MB_XML_MAX or tamano_shared_mb > UMBRAL_MB_SHARED_STRINGS_MAX:
            return tamano_xml_mb, tamano_shared_mb, True, {}

        mapa_hojas = _mapear_hojas_xml(zf)
        meta_por_hoja: dict[str, MetadatosXmlHoja] = {}
        for nombre_hoja, miembro_xml in mapa_hojas.items():
            meta_por_hoja[nombre_hoja] = _escanear_xml_hoja(zf, miembro_xml)

    return tamano_xml_mb, tamano_shared_mb, False, meta_por_hoja


# ── Etapa 1c y Etapa 2: Streaming openpyxl + acumulación y consolidación factual ──


def _agregar_evidencia(
    destino: list[EvidenciaCelda],
    limite: int,
    fila: int,
    col_idx: int,
    valor_literal: str,
    categoria: str,
) -> None:
    if len(destino) >= limite:
        return
    destino.append(
        EvidenciaCelda(
            fila=fila,
            columna=get_column_letter(col_idx),
            valor_literal=valor_literal[:MAX_CHARS_CELDA],
            categoria=categoria,
        )
    )


def _observar_celda_temporal(
    acum: AcumuladorPistasHoja,
    fila_excel: int,
    col_idx: int,
    valor: object,
    es_header: bool,
    es_col_etiqueta: bool,
) -> None:
    """Registra años y señales de periodicidad desde una celda individual."""
    if isinstance(valor, bool) or valor is None:
        return

    if isinstance(valor, (datetime, date)):
        anio = valor.year
        if ANIO_MIN_DETECCION <= anio <= ANIO_MAX_DETECCION:
            if anio not in acum.anios:
                acum.anios.add(anio)
                _agregar_evidencia(
                    acum.evidencia_anios,
                    MAX_EVIDENCIA_TEMPORAL,
                    fila_excel,
                    col_idx,
                    valor.strftime("%Y-%m-%d"),
                    "fecha",
                )
            mes_clave = f"M{valor.month:02d}"
            acum.senales_periodicidad.add("FECHA_MES")
            acum.periodos_por_anio.setdefault(anio, set()).add(mes_clave)
            _agregar_evidencia(
                acum.evidencia_periodicidad,
                MAX_EVIDENCIA_TEMPORAL,
                fila_excel,
                col_idx,
                valor.strftime("%Y-%m-%d"),
                "fecha",
            )
            if es_header:
                acum._anios_por_col_header[col_idx] = anio
        return

    if isinstance(valor, (int, float)):
        if isinstance(valor, float) and not valor.is_integer():
            return
        entero = int(valor)
        if (es_header or es_col_etiqueta) and ANIO_MIN_DETECCION <= entero <= ANIO_MAX_DETECCION:
            if entero not in acum.anios:
                acum.anios.add(entero)
                _agregar_evidencia(
                    acum.evidencia_anios,
                    MAX_EVIDENCIA_TEMPORAL,
                    fila_excel,
                    col_idx,
                    str(entero),
                    "entero_etiqueta",
                )
            if es_header:
                acum._anios_por_col_header[col_idx] = entero
        return

    if not isinstance(valor, str):
        return

    texto_limpio = valor.replace("\xa0", " ").strip()
    if not texto_limpio or len(texto_limpio) > 80:
        return
    texto_norm = str(normalizar_texto(texto_limpio))

    # 1. Patrones combinados año + mes numérico (2023-01 / 01-2023)
    for match in _RE_ANIO_MES_NUM.finditer(texto_norm):
        anio, mes = int(match.group(1)), int(match.group(2))
        acum.anios.add(anio)
        acum.senales_periodicidad.add("MES_TEXTO_O_NUM")
        acum.periodos_por_anio.setdefault(anio, set()).add(f"M{mes:02d}")
        _agregar_evidencia(acum.evidencia_anios, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "anio_mes")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "anio_mes")

    for match in _RE_MES_ANIO_NUM.finditer(texto_norm):
        mes, anio = int(match.group(1)), int(match.group(2))
        acum.anios.add(anio)
        acum.senales_periodicidad.add("MES_TEXTO_O_NUM")
        acum.periodos_por_anio.setdefault(anio, set()).add(f"M{mes:02d}")
        _agregar_evidencia(acum.evidencia_anios, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "mes_anio")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "mes_anio")

    # 2. Patrones combinados año + trimestre (2023T1, T1-2023, I-2024, 2024-II)
    for match in _RE_ANIO_TRIM.finditer(texto_norm):
        anio, trim = int(match.group(1)), match.group(2)
        acum.anios.add(anio)
        acum.senales_periodicidad.add("TRIMESTRE")
        acum.periodos_por_anio.setdefault(anio, set()).add(f"Q{trim}")
        _agregar_evidencia(acum.evidencia_anios, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "anio_trim")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "anio_trim")

    for match in _RE_TRIM_ANIO.finditer(texto_norm):
        trim, anio = match.group(1), int(match.group(2))
        acum.anios.add(anio)
        acum.senales_periodicidad.add("TRIMESTRE")
        acum.periodos_por_anio.setdefault(anio, set()).add(f"Q{trim}")
        _agregar_evidencia(acum.evidencia_anios, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "trim_anio")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "trim_anio")

    for match in _RE_ROMANO_ANIO.finditer(texto_norm):
        rom, anio = match.group(1), int(match.group(2))
        acum.anios.add(anio)
        acum.senales_periodicidad.add("TRIMESTRE_ROMANO")
        acum.periodos_por_anio.setdefault(anio, set()).add(_ROMANO_A_TRIM[rom])
        _agregar_evidencia(acum.evidencia_anios, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "romano_anio")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "romano_anio")

    for match in _RE_ANIO_ROMANO.finditer(texto_norm):
        anio, rom = int(match.group(1)), match.group(2)
        acum.anios.add(anio)
        acum.senales_periodicidad.add("TRIMESTRE_ROMANO")
        acum.periodos_por_anio.setdefault(anio, set()).add(_ROMANO_A_TRIM[rom])
        _agregar_evidencia(acum.evidencia_anios, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "anio_romano")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "anio_romano")

    # 3. Nombres de mes (español / inglés)
    mes_match = _RE_MES_TOKEN.search(texto_norm)
    anios_en_celda = [int(m.group(1)) for m in _RE_ANIO_EXPLICITO.finditer(texto_norm)]
    if mes_match:
        mes_cod = _MESES_MAP[mes_match.group(1)]
        acum.senales_periodicidad.add("MES_TEXTO_O_NUM")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "mes")
        if anios_en_celda:
            for a in anios_en_celda:
                acum.periodos_por_anio.setdefault(a, set()).add(mes_cod)
        elif es_header and col_idx in acum._anios_por_col_header:
            acum.periodos_por_anio.setdefault(acum._anios_por_col_header[col_idx], set()).add(mes_cod)

    # 4. Trimestres sueltos y romanos cortos/ambiguos
    trim_match = _RE_TRIM_SOLO.search(texto_norm)
    if trim_match:
        q_num = trim_match.group(1) or trim_match.group(2)
        acum.senales_periodicidad.add("TRIMESTRE")
        _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "trimestre")
        if es_header and col_idx in acum._anios_por_col_header:
            acum.periodos_por_anio.setdefault(acum._anios_por_col_header[col_idx], set()).add(f"Q{q_num}")
    else:
        rom_corto = _RE_ROMANO_CORTO.match(texto_norm)
        if rom_corto and len(texto_limpio) <= 15:
            acum.senales_periodicidad.add("TRIMESTRE_ROMANO")
            _agregar_evidencia(acum.evidencia_periodicidad, MAX_EVIDENCIA_TEMPORAL, fila_excel, col_idx, texto_limpio, "romano")
            if es_header and col_idx in acum._anios_por_col_header:
                acum.periodos_por_anio.setdefault(acum._anios_por_col_header[col_idx], set()).add(
                    _ROMANO_A_TRIM[rom_corto.group(1)]
                )
        elif len(texto_limpio) > 15 and _RE_ROMANO_EN_TEXTO.search(texto_norm):
            acum.romano_ambiguo = True

    # 5. Años explícitos en cadenas dentro de encabezados o columnas etiqueta
    if (es_header or es_col_etiqueta) and anios_en_celda:
        for anio in anios_en_celda:
            if anio not in acum.anios:
                acum.anios.add(anio)
                _agregar_evidencia(
                    acum.evidencia_anios,
                    MAX_EVIDENCIA_TEMPORAL,
                    fila_excel,
                    col_idx,
                    texto_limpio,
                    "texto_anio",
                )
            if es_header and len(anios_en_celda) == 1:
                acum._anios_por_col_header[col_idx] = anio


def _observar_fila_en_acumulador(
    acum: AcumuladorPistasHoja,
    fila_excel: int,
    num_fila_no_vacia: int,
    fila_valores: tuple[object, ...],
    catalogo: CatalogoTerritorialINEC,
    dpa_cantones_dict: dict[str, str],
    dpa_sin_cero_a_cod: dict[str, str],
) -> None:
    """Alimenta AcumuladorPistasHoja sobre la fila completa antes del recorte A..L."""
    es_header = num_fila_no_vacia <= MAX_FILAS_HEADER_SCAN

    # Detectar si la fila es un pie de página (FUENTE:, NOTA:, ELABORACION:, OBSERVACION:)
    es_fila_pie = False
    for val in fila_valores[:MAX_COL_ETIQUETA_SCAN]:
        if isinstance(val, str) and val.replace("\xa0", " ").strip():
            norm_inicio = str(normalizar_texto(val.replace("\xa0", " ").strip()))
            if norm_inicio.startswith(PREFIJOS_PIE_PAGINA):
                es_fila_pie = True
            break

    # Detectar pares (año, periodo) en columnas A..F cuando año y mes/trim están en celdas adyacentes
    anio_en_fila: int | None = None
    periodo_en_fila: str | None = None

    for col_idx, valor in enumerate(fila_valores, start=1):
        if not _celda_no_vacia(valor):
            continue

        es_col_etiqueta = col_idx <= MAX_COL_ETIQUETA_SCAN
        es_col_dpa = es_col_etiqueta or col_idx in acum.cols_dpa_header
        es_fecha = isinstance(valor, (datetime, date))

        if not (es_header or es_col_dpa or es_fecha):
            continue

        # Registrar encabezados que sugieren códigos DPA
        if es_header and isinstance(valor, str):
            norm_hdr = str(normalizar_texto(valor.replace("\xa0", " ").strip()))
            if any(p in norm_hdr for p in PALABRAS_ENCABEZADO_DPA):
                acum.cols_dpa_header.add(col_idx)
                es_col_dpa = True

        _observar_celda_temporal(acum, fila_excel, col_idx, valor, es_header, es_col_etiqueta)

        # Extraer par (año, periodo) de columnas A..F para detectar cadencia en tablas largas
        if es_col_etiqueta and not isinstance(valor, bool):
            if isinstance(valor, (int, float)) and (not isinstance(valor, float) or valor.is_integer()):
                ent = int(valor)
                if ANIO_MIN_DETECCION <= ent <= ANIO_MAX_DETECCION:
                    anio_en_fila = ent
            elif isinstance(valor, str):
                t_norm = str(normalizar_texto(valor.replace("\xa0", " ").strip()))
                if len(t_norm) <= 20:
                    m_mes = _RE_MES_TOKEN.search(t_norm)
                    if m_mes:
                        periodo_en_fila = _MESES_MAP[m_mes.group(1)]
                    else:
                        m_tr = _RE_TRIM_SOLO.search(t_norm)
                        if m_tr:
                            periodo_en_fila = f"Q{m_tr.group(1) or m_tr.group(2)}"
                        else:
                            m_rom = _RE_ROMANO_CORTO.match(t_norm)
                            if m_rom:
                                periodo_en_fila = _ROMANO_A_TRIM[m_rom.group(1)]

        # Coincidencias territoriales (excluyendo filas pie de página y textos > 60 chars)
        if es_fila_pie or not catalogo.disponible:
            continue

        if isinstance(valor, str):
            texto_crudo = valor.replace("\xa0", " ").strip()
            if len(texto_crudo) > 60:
                continue
            norm = str(normalizar_texto(texto_crudo))
            if norm in ETIQUETAS_NACIONAL:
                acum.mencion_nacional = True

            coincidencia_cat: str | None = None
            if norm in catalogo.provincias:
                acum.provincias_match.add(norm)
                coincidencia_cat = "provincia"
            if norm in catalogo.cantones_nombres_unicos:
                acum.cantones_nombre_match.add(norm)
                coincidencia_cat = "homonimo_prov_canton" if coincidencia_cat else "canton"
            if es_col_dpa and _RE_SOLO_DIGITOS.match(norm):
                if len(norm) == 4 and norm in dpa_cantones_dict:
                    acum.dpa_canton_match.add(norm)
                    coincidencia_cat = "dpa_canton"
                elif len(norm) == 4 and norm in catalogo.ex_znd:
                    acum.ex_znd_match.add(norm)
                    coincidencia_cat = "ex_znd"
                elif len(norm) == 3 and norm in dpa_sin_cero_a_cod:
                    acum.dpa_canton_match.add(dpa_sin_cero_a_cod[norm])
                    acum.dpa_sin_cero_inicial = True
                    coincidencia_cat = "dpa_sin_cero"

            if coincidencia_cat and texto_crudo not in acum._evidencia_geo_valores:
                acum._evidencia_geo_valores.add(texto_crudo)
                _agregar_evidencia(
                    acum.evidencia_geo,
                    MAX_EVIDENCIA_GEO,
                    fila_excel,
                    col_idx,
                    texto_crudo,
                    coincidencia_cat,
                )
        elif es_col_dpa and isinstance(valor, (int, float)) and not isinstance(valor, bool):
            if isinstance(valor, float) and not valor.is_integer():
                continue
            s_num = str(int(valor))
            if len(s_num) == 4 and s_num in dpa_cantones_dict:
                acum.dpa_canton_match.add(s_num)
                if s_num not in acum._evidencia_geo_valores:
                    acum._evidencia_geo_valores.add(s_num)
                    _agregar_evidencia(acum.evidencia_geo, MAX_EVIDENCIA_GEO, fila_excel, col_idx, s_num, "dpa_canton")
            elif len(s_num) == 4 and s_num in catalogo.ex_znd:
                acum.ex_znd_match.add(s_num)
                if s_num not in acum._evidencia_geo_valores:
                    acum._evidencia_geo_valores.add(s_num)
                    _agregar_evidencia(acum.evidencia_geo, MAX_EVIDENCIA_GEO, fila_excel, col_idx, s_num, "ex_znd")
            elif len(s_num) == 3 and s_num in dpa_sin_cero_a_cod:
                acum.dpa_canton_match.add(dpa_sin_cero_a_cod[s_num])
                acum.dpa_sin_cero_inicial = True
                if s_num not in acum._evidencia_geo_valores:
                    acum._evidencia_geo_valores.add(s_num)
                    _agregar_evidencia(acum.evidencia_geo, MAX_EVIDENCIA_GEO, fila_excel, col_idx, s_num, "dpa_sin_cero")

    if anio_en_fila is not None and periodo_en_fila is not None:
        acum.periodos_por_anio.setdefault(anio_en_fila, set()).add(periodo_en_fila)


def consolidar_pistas_hoja(
    sheet_id: str,
    nombre: str,
    sheet_state: str,
    dim_declarada: str,
    filas_no_vacias: int,
    ultima_fila_no_vacia: int,
    max_col_real: int,
    filas_escaneadas: int,
    meta_xml: MetadatosXmlHoja | None,
    head_rows: tuple[FilaPreview, ...],
    tail_rows: tuple[FilaPreview, ...],
    acumulador: AcumuladorPistasHoja,
    truncado_filas: bool,
    truncado_vacias: bool,
    catalogo: CatalogoTerritorialINEC,
) -> SheetAudit:
    """Función pura que consolida conteos factuales y banderas de una hoja."""
    tipo_hoja: SheetKind = "HOJA_VACIA" if filas_no_vacias == 0 else "HOJA_CON_DATOS"
    anios_ord = tuple(sorted(acumulador.anios))
    faltantes_2010_2023 = tuple(a for a in VENTANA_PLAN if a not in acumulador.anios) if anios_ord else ()
    tiene_2024 = ANIO_MAXIMO in acumulador.anios

    cadencia_ord = tuple(
        (anio, len(periodos))
        for anio, periodos in sorted(acumulador.periodos_por_anio.items())
        if len(periodos) > 0
    )

    banderas: list[AlertFlag] = []
    if sheet_state != "visible":
        banderas.append("HIDDEN_SHEET")
    if meta_xml is not None:
        if meta_xml.merges_en_head:
            banderas.append("MERGED_CELLS_IN_HEAD")
        if meta_xml.formulas_sin_cache > 0:
            banderas.append("FORMULA_NO_CACHE")
    if truncado_filas:
        banderas.append("SCAN_TRUNCATED_ROW_CAP")
    if truncado_vacias:
        banderas.append("SCAN_TRUNCATED_EMPTY_STREAK")
    if acumulador.romano_ambiguo:
        banderas.append("ROMAN_AMBIGUOUS")

    # Detección de cambio de cadencia entre años (excluyendo posibles años frontera parciales <= 5)
    if len(cadencia_ord) >= 2:
        anio_min_c, anio_max_c = cadencia_ord[0][0], cadencia_ord[-1][0]
        max_cad = max(c for _, c in cadencia_ord)
        cadencias_plenas = {
            c
            for a, c in cadencia_ord
            if not ((a == anio_min_c or a == anio_max_c) and c <= 5 and max_cad >= 10)
        }
        if len(cadencias_plenas) >= 2:
            banderas.append("MIXED_CADENCE")

    if anios_ord:
        if faltantes_2010_2023:
            banderas.append("YEARS_MISSING_2010_2023")
        if not tiene_2024:
            banderas.append("YEAR_2024_MISSING")

    if catalogo.disponible:
        if (acumulador.provincias_match & catalogo.homonimos_prov_canton) or (
            acumulador.cantones_nombre_match & catalogo.homonimos_prov_canton
        ):
            banderas.append("HOMONYM_PROV_CANTON")
        if acumulador.cantones_nombre_match & catalogo.cantones_multiprovincia:
            banderas.append("MULTI_PROVINCE_CANTON")
        if (
            3 <= len(acumulador.cantones_nombre_match) <= 10
            and len(acumulador.provincias_match) < 10
            and len(acumulador.dpa_canton_match) <= 10
        ):
            banderas.append("SUBSET_CANTONAL_3_10")
        if acumulador.dpa_sin_cero_inicial:
            banderas.append("DPA_LEADING_ZERO_LOST")

    return SheetAudit(
        sheet_id=sheet_id,
        nombre=nombre,
        sheet_state=sheet_state,
        tipo_hoja=tipo_hoja,
        dim_declarada=dim_declarada,
        filas_no_vacias=filas_no_vacias,
        ultima_fila_no_vacia=ultima_fila_no_vacia,
        max_col_real=max_col_real,
        filas_escaneadas=filas_escaneadas,
        meta_xml=meta_xml,
        head_rows=head_rows,
        tail_rows=tail_rows,
        anios_detectados=anios_ord,
        faltantes_2010_2023=faltantes_2010_2023,
        tiene_2024=tiene_2024,
        evidencia_anios=tuple(acumulador.evidencia_anios),
        senales_periodicidad=tuple(sorted(acumulador.senales_periodicidad)),
        cadencia_por_anio=cadencia_ord,
        evidencia_periodicidad=tuple(acumulador.evidencia_periodicidad),
        coincidencias_prov=len(acumulador.provincias_match),
        coincidencias_canton_nombre=len(acumulador.cantones_nombre_match),
        coincidencias_dpa_canton=len(acumulador.dpa_canton_match),
        coincidencias_ex_znd=len(acumulador.ex_znd_match),
        mencion_nacional=acumulador.mencion_nacional,
        evidencia_geo=tuple(acumulador.evidencia_geo),
        banderas=tuple(banderas),
    )


def extraer_y_analizar_hoja(
    ws: object,
    sheet_id: str,
    nombre: str,
    meta_xml: MetadatosXmlHoja | None,
    catalogo: CatalogoTerritorialINEC,
    max_scan_rows: int = MAX_SCAN_ROWS,
    max_consecutive_empty: int = MAX_CONSECUTIVE_EMPTY_ROWS,
) -> SheetAudit:
    """Extrae vista previa y acumula señales factuales en una única pasada."""
    sheet_state = str(getattr(ws, "sheet_state", "visible"))

    if isinstance(ws, Chartsheet) or not hasattr(ws, "iter_rows"):
        banderas_chart: list[AlertFlag] = ["CHARTSHEET"]
        if sheet_state != "visible":
            banderas_chart.append("HIDDEN_SHEET")
        return SheetAudit(
            sheet_id=sheet_id,
            nombre=nombre,
            sheet_state=sheet_state,
            tipo_hoja="HOJA_GRAFICO",
            dim_declarada="N/A",
            filas_no_vacias=0,
            ultima_fila_no_vacia=0,
            max_col_real=0,
            filas_escaneadas=0,
            meta_xml=meta_xml,
            head_rows=(),
            tail_rows=(),
            anios_detectados=(),
            faltantes_2010_2023=(),
            tiene_2024=False,
            evidencia_anios=(),
            senales_periodicidad=(),
            cadencia_por_anio=(),
            evidencia_periodicidad=(),
            coincidencias_prov=0,
            coincidencias_canton_nombre=0,
            coincidencias_dpa_canton=0,
            coincidencias_ex_znd=0,
            mencion_nacional=False,
            evidencia_geo=(),
            banderas=tuple(banderas_chart),
        )

    try:
        dim_declarada = str(ws.calculate_dimension())
    except ValueError:
        dim_declarada = "unsized"

    if hasattr(ws, "reset_dimensions"):
        ws.reset_dimensions()

    dpa_cantones_dict = dict(catalogo.dpa_cantones)
    dpa_sin_cero_a_cod = {
        cod.lstrip("0"): cod
        for cod in dpa_cantones_dict
        if cod.startswith("0") and len(cod.lstrip("0")) == 3
    }

    acum = AcumuladorPistasHoja()
    head_rows: list[FilaPreview] = []
    tail_rows: deque[FilaPreview] = deque(maxlen=MAX_FILAS_TAIL)

    filas_no_vacias = 0
    ultima_fila_no_vacia = 0
    max_col_real = 0
    filas_escaneadas = 0
    vacias_consecutivas = 0
    truncado_filas = False
    truncado_vacias = False

    for fila_idx, fila in enumerate(ws.iter_rows(values_only=True), start=1):
        if fila_idx > max_scan_rows:
            truncado_filas = True
            break
        filas_escaneadas = fila_idx

        ultima_col_fila = 0
        for col_pos in range(len(fila) - 1, -1, -1):
            if _celda_no_vacia(fila[col_pos]):
                ultima_col_fila = col_pos + 1
                break

        if ultima_col_fila == 0:
            vacias_consecutivas += 1
            if filas_no_vacias > 0 and vacias_consecutivas >= max_consecutive_empty:
                truncado_vacias = True
                break
            continue

        vacias_consecutivas = 0
        filas_no_vacias += 1
        ultima_fila_no_vacia = fila_idx
        if ultima_col_fila > max_col_real:
            max_col_real = ultima_col_fila

        # 1. Acumulación factual sobre la fila completa antes del recorte visual
        _observar_fila_en_acumulador(
            acum=acum,
            fila_excel=fila_idx,
            num_fila_no_vacia=filas_no_vacias,
            fila_valores=fila[:ultima_col_fila],
            catalogo=catalogo,
            dpa_cantones_dict=dpa_cantones_dict,
            dpa_sin_cero_a_cod=dpa_sin_cero_a_cod,
        )

        # 2. Captura visual recortada a A..L antes de encolar
        celdas_recortadas = tuple(fila[: min(ultima_col_fila, MAX_COLS_PREVIEW)])
        cols_omitidas = max(0, ultima_col_fila - MAX_COLS_PREVIEW)
        preview = FilaPreview(
            fila_excel=fila_idx,
            celdas=celdas_recortadas,
            cols_omitidas=cols_omitidas,
        )
        if len(head_rows) < MAX_FILAS_HEAD:
            head_rows.append(preview)
        tail_rows.append(preview)

    return consolidar_pistas_hoja(
        sheet_id=sheet_id,
        nombre=nombre,
        sheet_state=sheet_state,
        dim_declarada=dim_declarada,
        filas_no_vacias=filas_no_vacias,
        ultima_fila_no_vacia=ultima_fila_no_vacia,
        max_col_real=max_col_real,
        filas_escaneadas=filas_escaneadas,
        meta_xml=meta_xml,
        head_rows=tuple(head_rows),
        tail_rows=tuple(tail_rows),
        acumulador=acum,
        truncado_filas=truncado_filas,
        truncado_vacias=truncado_vacias,
        catalogo=catalogo,
    )


def auditar_archivo(
    ruta: Path,
    file_id: str,
    input_dir: Path,
    catalogo: CatalogoTerritorialINEC,
    max_scan_rows: int = MAX_SCAN_ROWS,
    max_consecutive_empty: int = MAX_CONSECUTIVE_EMPTY_ROWS,
) -> FileAudit:
    """Audita un archivo individual aislando errores de formato, ZIP y lectura."""
    t0 = time.perf_counter()
    ext = ruta.suffix.lower()
    ruta_rel = _ruta_relativa_segura(ruta, input_dir)

    try:
        tamano_mb = round(ruta.stat().st_size / (1024 * 1024), 2)
    except OSError as exc:
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=0.0,
            tamano_xml_mb=None,
            tamano_shared_strings_mb=None,
            estado="READ_ERROR",
            banderas=(),
            nota_diagnostica=f"No se pudo leer metadatos del archivo ({type(exc).__name__}: {exc})",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )

    banderas_archivo: list[AlertFlag] = []
    if tamano_mb > UMBRAL_MB_COMPRIMIDO:
        banderas_archivo.append("SIZE_GT_30MB")

    if ext == ".xls":
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=None,
            tamano_shared_strings_mb=None,
            estado="UNSUPPORTED_XLS",
            banderas=tuple(banderas_archivo),
            nota_diagnostica="Formato .xls no soportado aún (requiere xlrd o conversión manual a .xlsx).",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )

    if ext in EXTENSIONES_NO_SOPORTADAS_OTRAS:
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=None,
            tamano_shared_strings_mb=None,
            estado="UNSUPPORTED_FORMAT",
            banderas=tuple(banderas_archivo),
            nota_diagnostica=f"Formato {ext} fuera de alcance (convertir a .xlsx para auditar).",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )

    # Sonda ZIP/OOXML previa
    try:
        tam_xml_mb, tam_shared_mb, excede_tope, meta_por_hoja = inspeccionar_zip_ooxml(ruta)
    except PermissionError as exc:
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=None,
            tamano_shared_strings_mb=None,
            estado="READ_ERROR",
            banderas=tuple(banderas_archivo),
            nota_diagnostica=f"PermissionError: archivo posiblemente abierto en Excel ({exc}).",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )
    except (zipfile.BadZipFile, ET.ParseError, KeyError, OSError) as exc:
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=None,
            tamano_shared_strings_mb=None,
            estado="READ_ERROR",
            banderas=tuple(banderas_archivo),
            nota_diagnostica=f"{type(exc).__name__} en inspección ZIP/OOXML (archivo corrupto o cifrado): {exc}",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )

    if tam_xml_mb > UMBRAL_MB_XML_ALERTA:
        banderas_archivo.append("XML_GT_150MB")
    if excede_tope:
        banderas_archivo.append("XML_TOO_LARGE")
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=tam_xml_mb,
            tamano_shared_strings_mb=tam_shared_mb,
            estado="SKIPPED_TOO_LARGE",
            banderas=tuple(banderas_archivo),
            nota_diagnostica=(
                f"Omitido por tope de seguridad XML ({tam_xml_mb:.2f} MB XML > {UMBRAL_MB_XML_MAX:.0f} MB "
                f"o sharedStrings {tam_shared_mb:.2f} MB > {UMBRAL_MB_SHARED_STRINGS_MAX:.0f} MB)."
            ),
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )

    # Streaming openpyxl con cierre garantizado
    wb = None
    hojas_auditadas: list[SheetAudit] = []
    hay_error_hoja = False
    try:
        wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
        for idx_hoja, nombre_hoja in enumerate(wb.sheetnames, start=1):
            sheet_id = f"{file_id}.S{idx_hoja:02d}"
            meta_xml = meta_por_hoja.get(nombre_hoja)
            try:
                ws = wb[nombre_hoja]
                audit_hoja = extraer_y_analizar_hoja(
                    ws=ws,
                    sheet_id=sheet_id,
                    nombre=nombre_hoja,
                    meta_xml=meta_xml,
                    catalogo=catalogo,
                    max_scan_rows=max_scan_rows,
                    max_consecutive_empty=max_consecutive_empty,
                )
            except Exception as exc:  # noqa: BLE001
                hay_error_hoja = True
                audit_hoja = SheetAudit(
                    sheet_id=sheet_id,
                    nombre=nombre_hoja,
                    sheet_state="unknown",
                    tipo_hoja="HOJA_VACIA",
                    dim_declarada="N/A",
                    filas_no_vacias=0,
                    ultima_fila_no_vacia=0,
                    max_col_real=0,
                    filas_escaneadas=0,
                    meta_xml=meta_xml,
                    head_rows=(),
                    tail_rows=(),
                    anios_detectados=(),
                    faltantes_2010_2023=(),
                    tiene_2024=False,
                    evidencia_anios=(),
                    senales_periodicidad=(),
                    cadencia_por_anio=(),
                    evidencia_periodicidad=(),
                    coincidencias_prov=0,
                    coincidencias_canton_nombre=0,
                    coincidencias_dpa_canton=0,
                    coincidencias_ex_znd=0,
                    mencion_nacional=False,
                    evidencia_geo=(),
                    banderas=(),
                    error_hoja=f"{type(exc).__name__}: {exc}",
                )
            hojas_auditadas.append(audit_hoja)
    except PermissionError as exc:
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=tam_xml_mb,
            tamano_shared_strings_mb=tam_shared_mb,
            estado="READ_ERROR",
            banderas=tuple(banderas_archivo),
            nota_diagnostica=f"PermissionError al abrir con openpyxl ({exc}).",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )
    except (
        InvalidFileException,
        zipfile.BadZipFile,
        ET.ParseError,
        KeyError,
        OSError,
        AttributeError,
        ValueError,
    ) as exc:
        return FileAudit(
            file_id=file_id,
            nombre=ruta.name,
            ruta_relativa_posix=ruta_rel,
            extension=ext,
            tamano_mb=tamano_mb,
            tamano_xml_mb=tam_xml_mb,
            tamano_shared_strings_mb=tam_shared_mb,
            estado="READ_ERROR",
            banderas=tuple(banderas_archivo),
            nota_diagnostica=f"{type(exc).__name__} al abrir libro con openpyxl: {exc}",
            tiempo_seg=round(time.perf_counter() - t0, 3),
        )
    finally:
        if wb is not None:
            wb.close()

    estado_final: FileStatus = "READ_ERROR" if hay_error_hoja else "OK"
    nota = (
        "Completado con error(es) en una o más pestañas."
        if hay_error_hoja
        else f"{len(hojas_auditadas)} pestaña(s) inspeccionada(s)."
    )

    return FileAudit(
        file_id=file_id,
        nombre=ruta.name,
        ruta_relativa_posix=ruta_rel,
        extension=ext,
        tamano_mb=tamano_mb,
        tamano_xml_mb=tam_xml_mb,
        tamano_shared_strings_mb=tam_shared_mb,
        estado=estado_final,
        banderas=tuple(banderas_archivo),
        nota_diagnostica=nota,
        tiempo_seg=round(time.perf_counter() - t0, 3),
        hojas=tuple(hojas_auditadas),
    )


def ejecutar_auditoria(
    input_dir: Path = DEFAULT_INPUT_DIR,
    output_md: Path = DEFAULT_OUTPUT_MD,
    patron_glob: str | None = None,
    max_scan_rows: int = MAX_SCAN_ROWS,
    max_consecutive_empty: int = MAX_CONSECUTIVE_EMPTY_ROWS,
    catalogo: CatalogoTerritorialINEC | None = None,
) -> AuditReport:
    """Ejecuta el descubrimiento determinista y la auditoría de la carpeta objetivo."""
    if not input_dir.exists() or not input_dir.is_dir():
        raise FileNotFoundError(f"El directorio de entrada no existe o no es válido: {input_dir}")

    cat = catalogo if catalogo is not None else cargar_catalogo_territorial_inec()

    candidatos_raw = [p for p in input_dir.rglob("*") if p.is_file()]
    candidatos_ord = sorted(
        candidatos_raw,
        key=lambda p: p.relative_to(input_dir).as_posix().lower(),
    )

    if patron_glob:
        candidatos_ord = [
            p
            for p in candidatos_ord
            if fnmatch.fnmatch(p.relative_to(input_dir).as_posix(), patron_glob)
            or fnmatch.fnmatch(p.name, patron_glob)
        ]

    temporales_office = 0
    otros_no_excel = 0
    archivos_auditados: list[FileAudit] = []
    excel_exts = {".xlsx", ".xls"} | EXTENSIONES_NO_SOPORTADAS_OTRAS

    for ruta in candidatos_ord:
        if ruta.name.startswith("~$"):
            temporales_office += 1
            continue
        if ruta.suffix.lower() not in excel_exts:
            otros_no_excel += 1
            continue
        file_id = f"F{len(archivos_auditados) + 1:02d}"
        archivos_auditados.append(
            auditar_archivo(
                ruta=ruta,
                file_id=file_id,
                input_dir=input_dir,
                catalogo=cat,
                max_scan_rows=max_scan_rows,
                max_consecutive_empty=max_consecutive_empty,
            )
        )

    return AuditReport(
        fecha_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        python_version=platform.python_version(),
        openpyxl_version=getattr(openpyxl, "__version__", "unknown"),
        input_dir_posix=_ruta_relativa_segura(input_dir, input_dir),
        output_md_posix=_ruta_relativa_segura(output_md, output_md.parent),
        catalogo_disponible=cat.disponible,
        catalogo_nota=cat.nota,
        total_descubiertos=len(candidatos_ord),
        temporales_office=temporales_office,
        otros_no_excel=otros_no_excel,
        archivos=tuple(archivos_auditados),
    )


# ── Etapa 3: Renderizadores Markdown y consola ──


def sanitizar_celda_markdown(valor: object, max_chars: int = MAX_CHARS_CELDA) -> str:
    """Convierte y escapa el valor de una celda para tablas Markdown y bloques HTML."""
    if not _celda_no_vacia(valor):
        return "·"

    if isinstance(valor, datetime):
        if valor.hour == 0 and valor.minute == 0 and valor.second == 0:
            texto = valor.strftime("%Y-%m-%d")
        else:
            texto = valor.strftime("%Y-%m-%d %H:%M")
    elif isinstance(valor, date):
        texto = valor.strftime("%Y-%m-%d")
    elif isinstance(valor, float) and valor.is_integer():
        texto = str(int(valor))
    else:
        texto = str(valor)

    texto = texto.replace("\xa0", " ").replace("\r\n", "\n").replace("\r", "\n")
    texto = texto.replace("\n", " ↵ ").strip()
    if len(texto) > max_chars:
        texto = texto[: max_chars - 1].rstrip() + "…"

    texto = html.escape(texto, quote=False)
    texto = texto.replace("\\", "\\\\").replace("|", "\\|").replace("`", "'")
    return texto


def _sanitizar_etiqueta(texto: str) -> str:
    """Escapa nombres de archivo o pestaña para encabezados y etiquetas HTML/MD."""
    return html.escape(texto, quote=False).replace("|", "\\|").replace("`", "'")


def _renderizar_tabla_preview(filas: tuple[FilaPreview, ...], max_cols_tabla: int) -> list[str]:
    """Construye una tabla GFM de coordenadas reales (Fila | A | B | ...)."""
    if not filas:
        return ["*(Sin filas no vacías)*"]

    n_cols = max(1, min(max_cols_tabla, MAX_COLS_PREVIEW))
    hay_omitidas = any(f.cols_omitidas > 0 for f in filas)
    encabezados = ["Fila"] + [get_column_letter(i) for i in range(1, n_cols + 1)]
    if hay_omitidas:
        encabezados.append("Extra")

    lineas = [
        "| " + " | ".join(encabezados) + " |",
        "| " + " | ".join(["---"] * len(encabezados)) + " |",
    ]
    for f in filas:
        celdas = [sanitizar_celda_markdown(f.celdas[i] if i < len(f.celdas) else None) for i in range(n_cols)]
        row_cells = [str(f.fila_excel)] + celdas
        if hay_omitidas:
            row_cells.append(f"+{f.cols_omitidas} cols" if f.cols_omitidas > 0 else "")
        lineas.append("| " + " | ".join(row_cells) + " |")
    return lineas


def _formatear_evidencias(evidencias: tuple[EvidenciaCelda, ...]) -> str:
    if not evidencias:
        return "Ninguna"
    partes = [
        f"`{e.columna}{e.fila}`: `{sanitizar_celda_markdown(e.valor_literal, 40)}` ({e.categoria})"
        for e in evidencias
    ]
    return "; ".join(partes)


def _formatear_anios_resumen(hoja: SheetAudit) -> str:
    if not hoja.anios_detectados:
        return "Ninguno"
    rango = f"{hoja.anios_detectados[0]}–{hoja.anios_detectados[-1]} ({len(hoja.anios_detectados)})"
    est_2023 = "OK" if not hoja.faltantes_2010_2023 else f"faltan {len(hoja.faltantes_2010_2023)}"
    est_2024 = "sí" if hoja.tiene_2024 else "no"
    return f"{rango} · 10-23:{est_2023} · 24:{est_2024}"


def _formatear_geo_resumen(hoja: SheetAudit) -> str:
    partes: list[str] = []
    if hoja.mencion_nacional:
        partes.append("Nac")
    if hoja.coincidencias_prov:
        partes.append(f"P:{hoja.coincidencias_prov}/24")
    if hoja.coincidencias_canton_nombre:
        partes.append(f"C(nom):{hoja.coincidencias_canton_nombre}")
    if hoja.coincidencias_dpa_canton:
        partes.append(f"DPA:{hoja.coincidencias_dpa_canton}/221")
    if hoja.coincidencias_ex_znd:
        partes.append(f"ZND:{hoja.coincidencias_ex_znd}/3")
    return ", ".join(partes) if partes else "Ninguna"


def renderizar_markdown(reporte: AuditReport) -> str:
    """Renderiza el AuditReport completo a Markdown GFM con bloques <details>."""
    lineas: list[str] = [
        "# Auditoría de Fuentes Exógenas Excel (`auditoria_exogenas_raw`)",
        "",
        f"*   **Fecha UTC:** `{reporte.fecha_utc}`",
        f"*   **Entorno:** Python `{reporte.python_version}` · `openpyxl {reporte.openpyxl_version}` · Modo solo lectura",
        f"*   **Directorio auditado:** `{reporte.input_dir_posix}`",
        f"*   **Catálogo territorial INEC:** {reporte.catalogo_nota}",
        (
            f"*   **Inventario descubierto:** `{reporte.total_descubiertos}` archivos "
            f"(`{len(reporte.archivos)}` Excel registrados, `{reporte.temporales_office}` temporales `~$*`, "
            f"`{reporte.otros_no_excel}` otros no-Excel)"
        ),
        "",
        "## Índice Ejecutivo de Triaje",
        "",
        "| ID | Archivo / Pestaña | Estado | MB (XML) | Dims reales (filas×cols) | Años (2000–2035) | Periodicidad | Territorio | Banderas |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    if not reporte.archivos:
        lineas.append("| — | *(No se encontraron archivos Excel)* | — | — | — | — | — | — | — |")
    else:
        for arch in reporte.archivos:
            xml_str = f" ({arch.tamano_xml_mb:.2f})" if arch.tamano_xml_mb is not None else ""
            if not arch.hojas:
                b_str = ", ".join(arch.banderas) if arch.banderas else "—"
                lineas.append(
                    f"| [{arch.file_id}](#{_anchor_id(arch.file_id)}) | `{_sanitizar_etiqueta(arch.nombre)}` | "
                    f"`{arch.estado}` | {arch.tamano_mb:.2f}{xml_str} | — | — | — | — | {b_str} |"
                )
                continue
            for hoja in arch.hojas:
                todas_banderas = list(arch.banderas) + [b for b in hoja.banderas if b not in arch.banderas]
                b_str = ", ".join(todas_banderas) if todas_banderas else "—"
                dims = f"{hoja.filas_no_vacias}×{hoja.max_col_real}"
                per = ", ".join(hoja.senales_periodicidad) if hoja.senales_periodicidad else "—"
                lineas.append(
                    f"| [{hoja.sheet_id}](#{_anchor_id(hoja.sheet_id)}) | "
                    f"`{_sanitizar_etiqueta(arch.nombre)}` / `{_sanitizar_etiqueta(hoja.nombre)}` | "
                    f"`{hoja.tipo_hoja}` | {arch.tamano_mb:.2f}{xml_str} | {dims} | "
                    f"{_formatear_anios_resumen(hoja)} | {per} | {_formatear_geo_resumen(hoja)} | {b_str} |"
                )

    lineas.extend(
        [
            "",
            "### Leyenda de Estados y Banderas",
            "",
            "*   **Estados de archivo:** `OK`, `UNSUPPORTED_XLS`, `UNSUPPORTED_FORMAT`, `SKIPPED_TOO_LARGE` (`>300 MB` XML o `>100 MB` `sharedStrings.xml`), `READ_ERROR`.",
            "*   **Banderas clave:** `SIZE_GT_30MB` (alerta límite GitHub), `XML_GT_150MB`, `MERGED_CELLS_IN_HEAD` (combinadas en filas 1..15), `FORMULA_NO_CACHE` (`<f>` sin `<v>`), `HIDDEN_SHEET`, `CHARTSHEET`, `SCAN_TRUNCATED_ROW_CAP`, `SCAN_TRUNCATED_EMPTY_STREAK`, `MIXED_CADENCE` (cambio de frecuencia anual), `ROMAN_AMBIGUOUS`, `SUBSET_CANTONAL_3_10` (p. ej. 5 ciudades ENEMDU), `HOMONYM_PROV_CANTON`, `MULTI_PROVINCE_CANTON`, `DPA_LEADING_ZERO_LOST`.",
            "*   **Convenciones de vista previa:** `·` indica celda vacía o continuada por combinación; `↵` indica salto de línea original; las filas se numeran desde `1` según Excel.",
            "",
        ]
    )

    # Fichas por archivo (H3) y pestaña (H4)
    for arch in reporte.archivos:
        lineas.extend(
            [
                f'<a id="{_anchor_id(arch.file_id)}"></a>',
                f"### [{arch.file_id}] {_sanitizar_etiqueta(arch.nombre)}",
                "",
                "| Campo | Valor |",
                "| --- | --- |",
                f"| Ruta relativa (POSIX) | `{arch.ruta_relativa_posix}` |",
                f"| Formato / Estado | `{arch.extension}` · `{arch.estado}` |",
                f"| Tamaño comprimido | `{arch.tamano_mb:.2f} MB` |",
                f"| XML descomprimido / `sharedStrings.xml` | "
                + (
                    f"`{arch.tamano_xml_mb:.2f} MB` / `{arch.tamano_shared_strings_mb:.2f} MB`"
                    if arch.tamano_xml_mb is not None and arch.tamano_shared_strings_mb is not None
                    else "N/A"
                )
                + " |",
                f"| Banderas de archivo | `{', '.join(arch.banderas) if arch.banderas else 'Ninguna'}` |",
                f"| Pestañas | `{len(arch.hojas)}` |",
                f"| Tiempo de auditoría | `{arch.tiempo_seg:.2f} s` |",
                f"| Nota diagnóstica | {_sanitizar_etiqueta(arch.nota_diagnostica)} |",
                "",
            ]
        )

        if arch.hojas:
            lineas.extend(
                [
                    "| # | ID | Pestaña | Visibilidad | Tipo | Dim. declarada | Filas no vacías × Max col | Combinadas | Fórmulas sin caché |",
                    "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
                ]
            )
            for idx_h, h in enumerate(arch.hojas, start=1):
                m_cnt = h.meta_xml.num_merge_cells if h.meta_xml else 0
                f_cnt = h.meta_xml.formulas_sin_cache if h.meta_xml else 0
                lineas.append(
                    f"| {idx_h} | [{h.sheet_id}](#{_anchor_id(h.sheet_id)}) | "
                    f"`{_sanitizar_etiqueta(h.nombre)}` | `{h.sheet_state}` | `{h.tipo_hoja}` | "
                    f"`{h.dim_declarada}` | `{h.filas_no_vacias}×{h.max_col_real}` | `{m_cnt}` | `{f_cnt}` |"
                )
            lineas.append("")

        for h in arch.hojas:
            merges_txt = "0"
            f_sin_cache_txt = "0"
            if h.meta_xml is not None:
                if h.meta_xml.merges_en_head:
                    merges_txt = (
                        f"{h.meta_xml.num_merge_cells} (en filas 1–15: "
                        + ", ".join(f"`{r}`" for r in h.meta_xml.merges_en_head)
                        + ")"
                    )
                else:
                    merges_txt = str(h.meta_xml.num_merge_cells)
                f_sin_cache_txt = str(h.meta_xml.formulas_sin_cache)

            anios_txt = (
                f"`{h.anios_detectados[0]}–{h.anios_detectados[-1]}` "
                f"({len(h.anios_detectados)} años; faltantes 2010–2023: "
                + (", ".join(str(a) for a in h.faltantes_2010_2023) if h.faltantes_2010_2023 else "ninguno")
                + f"; 2024 presente: `{'sí' if h.tiene_2024 else 'no'}`)"
                if h.anios_detectados
                else "Ninguno"
            )
            cadencia_txt = (
                ", ".join(f"`{a}:{c}`" for a, c in h.cadencia_por_anio)
                if h.cadencia_por_anio
                else "No observada"
            )
            per_txt = (
                f"{', '.join(f'`{s}`' for s in h.senales_periodicidad)} · Cadencia/año: {cadencia_txt}"
                if h.senales_periodicidad
                else f"No detectada · Cadencia/año: {cadencia_txt}"
            )
            geo_txt = (
                f"Nacional=`{'sí' if h.mencion_nacional else 'no'}`, "
                f"Provincias=`{h.coincidencias_prov}/24`, "
                f"Cantones(nombre)=`{h.coincidencias_canton_nombre}`, "
                f"Códigos DPA cantón=`{h.coincidencias_dpa_canton}/221`, "
                f"Ex-ZND=`{h.coincidencias_ex_znd}/3`"
            )

            lineas.extend(
                [
                    f'<a id="{_anchor_id(h.sheet_id)}"></a>',
                    f"#### [{h.sheet_id}] {_sanitizar_etiqueta(h.nombre)}",
                    "",
                    "| Diagnóstico | Valor |",
                    "| --- | --- |",
                    f"| Tipo / Visibilidad | `{h.tipo_hoja}` · `{h.sheet_state}` |",
                    (
                        f"| Dimensiones | Declarada: `{h.dim_declarada}` · Reales: `{h.filas_no_vacias}` filas no vacías "
                        f"(última fila `{h.ultima_fila_no_vacia}`), `{h.max_col_real}` cols · Escaneadas: `{h.filas_escaneadas}` |"
                    ),
                    f"| Celdas combinadas / Fórmulas sin caché | Combinadas: {merges_txt} · Sin caché: `{f_sin_cache_txt}` |",
                    f"| Años (2000–2035) y cobertura | {anios_txt} |",
                    f"| Evidencia años | {_formatear_evidencias(h.evidencia_anios)} |",
                    f"| Señales de periodicidad | {per_txt} |",
                    f"| Evidencia periodicidad | {_formatear_evidencias(h.evidencia_periodicidad)} |",
                    f"| Coincidencias territoriales (INEC) | {geo_txt} |",
                    f"| Muestras territoriales (máx. 8) | {_formatear_evidencias(h.evidencia_geo)} |",
                    f"| Banderas | `{', '.join(h.banderas) if h.banderas else 'Ninguna'}` |",
                ]
            )
            if h.error_hoja:
                lineas.append(f"| Error de lectura en hoja | `{_sanitizar_etiqueta(h.error_hoja)}` |")
            lineas.append("")

            if h.head_rows or h.tail_rows:
                max_c = max(1, min(h.max_col_real, MAX_COLS_PREVIEW))
                if h.filas_no_vacias <= MAX_FILAS_HEAD + MAX_FILAS_TAIL:
                    # Unir sin duplicar filas cuando hay <= 20 filas no vacías
                    vistas: dict[int, FilaPreview] = {f.fila_excel: f for f in h.head_rows}
                    for f in h.tail_rows:
                        vistas[f.fila_excel] = f
                    unicas = tuple(vistas[k] for k in sorted(vistas))
                    lineas.extend(
                        [
                            f"<details><summary>Vista previa completa ({len(unicas)} filas no vacías, cols A..{get_column_letter(max_c)})</summary>",
                            "",
                            *_renderizar_tabla_preview(unicas, max_c),
                            "",
                            "</details>",
                            "",
                        ]
                    )
                else:
                    lineas.extend(
                        [
                            (
                                f"<details><summary>Vista previa: primeras {len(h.head_rows)} y últimas {len(h.tail_rows)} "
                                f"de {h.filas_no_vacias} filas no vacías (cols A..{get_column_letter(max_c)})</summary>"
                            ),
                            "",
                            f"**Primeras {len(h.head_rows)} filas no vacías**",
                            "",
                            *_renderizar_tabla_preview(h.head_rows, max_c),
                            "",
                            f"**Últimas {len(h.tail_rows)} filas no vacías**",
                            "",
                            *_renderizar_tabla_preview(h.tail_rows, max_c),
                            "",
                            "</details>",
                            "",
                        ]
                    )

    return "\n".join(lineas).rstrip() + "\n"


def escribir_reporte_markdown(reporte: AuditReport, ruta_salida: Path) -> Path:
    """Crea directorios padres y escribe el reporte Markdown en UTF-8."""
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    contenido = renderizar_markdown(reporte)
    ruta_salida.write_text(contenido, encoding="utf-8", newline="\n")
    return ruta_salida


def renderizar_resumen_consola(reporte: AuditReport) -> str:
    """Genera un resumen ASCII seguro (<= 110 columnas) para Windows PowerShell."""
    conteos: dict[str, int] = {}
    for arch in reporte.archivos:
        conteos[arch.estado] = conteos.get(arch.estado, 0) + 1

    sep = "=" * 96
    lineas = [
        sep,
        "AUDITORIA DE FUENTES EXOGENAS EXCEL (SOLO LECTURA)",
        sep,
        f"Directorio : {reporte.input_dir_posix}",
        f"Catalogo   : {reporte.catalogo_nota}",
        (
            f"Inventario : total={reporte.total_descubiertos} | "
            f"OK={conteos.get('OK', 0)} | UNSUPPORTED_XLS={conteos.get('UNSUPPORTED_XLS', 0)} | "
            f"UNSUPPORTED_FORMAT={conteos.get('UNSUPPORTED_FORMAT', 0)} | "
            f"SKIPPED_TOO_LARGE={conteos.get('SKIPPED_TOO_LARGE', 0)} | "
            f"READ_ERROR={conteos.get('READ_ERROR', 0)} | "
            f"temp={reporte.temporales_office} | otros={reporte.otros_no_excel}"
        ),
        "-" * 96,
        f"{'ID':<4} | {'Archivo':<38} | {'MB':>6} | {'Estado':<17} | {'Hojas':>5} | {'Alertas'}",
        "-" * 96,
    ]

    triaje: list[str] = []
    for arch in reporte.archivos:
        nom = arch.nombre if len(arch.nombre) <= 38 else arch.nombre[:35] + "..."
        alertas_arch = list(arch.banderas)
        hojas_con_banderas = sum(1 for h in arch.hojas if h.banderas or h.error_hoja)
        if hojas_con_banderas:
            alertas_arch.append(f"{hojas_con_banderas} hoja(s) con flags")
        alerta_str = ", ".join(alertas_arch) if alertas_arch else "-"
        lineas.append(
            f"{arch.file_id:<4} | {nom:<38} | {arch.tamano_mb:>6.2f} | "
            f"{arch.estado:<17} | {len(arch.hojas):>5} | {alerta_str}"
        )
        if arch.estado != "OK" or arch.banderas:
            triaje.append(f"- [{arch.file_id}] {arch.nombre}: {arch.estado} ({arch.nota_diagnostica})")
        for h in arch.hojas:
            if h.error_hoja:
                triaje.append(f"- [{h.sheet_id}] {h.nombre}: ERROR ({h.error_hoja})")

    lineas.append("-" * 96)
    if triaje:
        lineas.append("Triaje de incidencias:")
        lineas.extend(triaje[:20])
        if len(triaje) > 20:
            lineas.append(f"... (+{len(triaje) - 20} incidencias adicionales en el reporte Markdown)")
    else:
        lineas.append("[OK] Sin errores de lectura ni archivos bloqueados/no soportados.")

    lineas.append(f"Reporte MD : {reporte.output_md_posix}")
    lineas.append(sep)
    from unidecode import unidecode

    texto = unidecode("\n".join(lineas))
    return texto.encode("ascii", errors="replace").decode("ascii")


# ── CLI y punto de entrada ──


def construir_parser_cli() -> argparse.ArgumentParser:
    """Construye el parser de argumentos CLI del auditor."""
    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.auditar_exogenas",
        description=(
            "Audita en modo solo lectura libros .xlsx institucionales y genera un reporte "
            "factual en Markdown para diseñar los parsers de las Fases 6 y 7."
        ),
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=DEFAULT_INPUT_DIR,
        help=f"Carpeta con archivos Excel a auditar (defecto: {DEFAULT_INPUT_DIR.relative_to(PROJECT_ROOT).as_posix()}).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_MD,
        help=f"Ruta del reporte Markdown de salida (defecto: {DEFAULT_OUTPUT_MD.relative_to(PROJECT_ROOT).as_posix()}).",
    )
    parser.add_argument(
        "--glob",
        dest="patron_glob",
        type=str,
        default=None,
        help="Patrón fnmatch opcional sobre nombre o ruta relativa POSIX (ej. '*Empleo*.xlsx').",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI. Códigos de salida: 0=OK, 1=error fatal, 2=parcial/error lectura."""
    parser = construir_parser_cli()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 1

    try:
        reporte = ejecutar_auditoria(
            input_dir=args.input_dir,
            output_md=args.output,
            patron_glob=args.patron_glob,
        )
        escribir_reporte_markdown(reporte, args.output)
    except (FileNotFoundError, OSError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print(renderizar_resumen_consola(reporte))

    tiene_degradados = any(
        arch.estado in ("READ_ERROR", "SKIPPED_TOO_LARGE") for arch in reporte.archivos
    )
    return 2 if tiene_degradados else 0


if __name__ == "__main__":
    raise SystemExit(main())
