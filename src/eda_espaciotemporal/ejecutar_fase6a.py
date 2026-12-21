"""Orquestador CLI de la Fase 6A (unidades espaciales, tasas y series exogenas).

¿Qué hace este archivo explicado en sencillo?
---------------------------------------------
Imagina que para cocinar un plato grande de la Fase 6A tienes 3 cocineros especialistas
(3 programas separados de Python), cada uno experto en una tarea distinta:
  1. `auditar_exogenas.py` (OPCIONAL, solo si pides `--incluir-auditoria`): el
     "inspector de ingredientes" que revisa los archivos Excel crudos y anota qué trae
     cada hoja en un reporte Markdown.
  2. `unidades_espaciales.py`: el "cartógrafo y demógrafo" que limpia la población
     cantonal del INEC, une las ex-Zonas No Delimitadas en el mapa y calcula las tasas
     de homicidios por cada 100,000 habitantes.
  3. `series_exogenas.py`: el "economista" que toma el IPC del Banco Central (inflación)
     y los datos del REESS del INEC (empleo y salarios), los cruza con los resultados
     del paso anterior y arma los paneles finales mensuales (nacional y provincial).

Este archivo (`ejecutar_fase6a.py`) es el **director de orquesta** (orquestador CLI,
donde `CLI` = Command-Line Interface, interfaz de línea de comandos en la terminal):
  - Recibe un solo comando en la terminal y coordina a los 2 (o 3) cocineros en orden,
    uno detrás del otro, dentro del mismo proceso de Python ("en proceso", sin abrir
    ventanas ni subprocesos lentos).
  - Antes de tocar ni un solo archivo del disco hace una revisión "pre-flight"
    (literalmente "prevuelo", como el piloto que revisa combustible y puertas antes de
    despegar): si falta un Excel, el Parquet de homicidios o el shapefile, se detiene al
    instante sin manchar carpetas.
  - Propaga las rutas en cascada (si le cambias la carpeta de entrada o de salida, TODOS
    los cocineros usan esa nueva carpeta y nunca mezclan rutas viejas con nuevas).
  - Aplica "fail-fast" (fallar rápido): si una etapa falla, corta ahí mismo y devuelve
    código de salida `1` (señal estándar de error) sin ejecutar las etapas siguientes.
  - Libera memoria RAM entre etapa y etapa (`gc.collect()`) para que todo corra cómodo
    en laptops de 8 GB de RAM.
"""

# -------------------------------------------------------------------------
# IMPORTACIONES (las "cajas de herramientas" que traemos para no programar todo de cero)
# -------------------------------------------------------------------------
# `from __future__ import annotations`: los dobles guiones bajos `__` ("dunders",
# abreviatura de "double underscore") marcan utilidades internas especiales de Python.
# Esta línea hace que las pistas de tipos (ej. `-> ResultadoFase6A` o `Path | None`) se
# guarden como texto en vez de evaluarse al instante, evitando errores si una clase se
# define más abajo en el mismo archivo.
from __future__ import annotations

# ── Librería estándar de Python (ya viene incluida al instalar Python) ──
import argparse  # `arg` (argumento) + `parse` (analizar): lee las opciones `--banderas` escritas en la terminal.
from dataclasses import dataclass  # `@dataclass`: decorador (etiqueta especial) que crea "cajas de datos" ordenadas sin escribir código repetitivo.
import gc  # `gc` = Garbage Collector (recolector de basura): fuerza a Python a liberar memoria RAM que ya no se usa entre etapas.
from pathlib import Path  # `Path` (ruta): representa carpetas y archivos de forma segura tanto en Windows (`\`) como en Linux/Mac (`/`).
import sys  # `sys` = System (sistema Python): aquí usamos `sys.stderr` (canal exclusivo para mensajes de error/advertencia en la terminal).
import time  # Herramientas de reloj: usamos `time.perf_counter()` (cronómetro de alta precisión) para medir cuántos segundos tarda cada etapa.
from typing import Callable  # `Callable` ("invocable"): pista de tipo para indicar que una variable guarda una FUNCIÓN (algo a lo que se le pueden poner paréntesis `fn(...)`).
import unicodedata  # Biblioteca de caracteres Unicode: la usamos para quitar tildes (`á` -> `a`) y convertir texto a ASCII seguro para consolas Windows.

# ── Importaciones propias de nuestro proyecto (los 3 módulos de Fase 6A + config base) ──
# Del módulo 1 (`auditar_exogenas.py`, el inspector de archivos crudos):
from src.eda_espaciotemporal.auditar_exogenas import (
    DEFAULT_INPUT_DIR,  # Carpeta por defecto donde viven los Excel crudos (`data/raw/variables_adicionales`).
    DEFAULT_OUTPUT_MD,  # Ruta por defecto del reporte de auditoría (`reports/eda/auditoria_variables_exogenas.md`); de aquí sacamos su nombre de archivo `.name`.
    cargar_catalogo_territorial_inec,  # Función que lee el shapefile oficial INEC (`nxcantones.shp`) para conocer los cantones/provincias válidos.
    ejecutar_auditoria,  # Función que inspecciona los Excel en memoria RAM y construye el objeto `AuditReport` (sin escribir todavía en disco).
    escribir_reporte_markdown,  # Función que guarda el `AuditReport` ya validado en un archivo `.md` en disco.
    renderizar_resumen_consola,  # Función que arma un texto corto con el resumen de auditoría para imprimirlo en pantalla.
)
# Del módulo 3 (`series_exogenas.py`, el economista del IPC y REESS):
from src.eda_espaciotemporal.series_exogenas import (
    DEFAULT_REPORT_PATH as DEFAULT_REPORT_EXOGENAS_PATH,  # Le ponemos alias (`as ...`) para que NO choque con el `DEFAULT_REPORT_PATH` de `unidades_espaciales.py`.
    NOMBRE_EXCEL_IPC,  # Nombre exacto del Excel del Banco Central (IPC mensual).
    NOMBRE_EXCEL_REESS,  # Nombre exacto del Excel del INEC (REESS: empleo y remuneraciones).
    main as series_main,  # Función `main(argv)` de `series_exogenas.py`, renombrada como `series_main` para no chocar con el `main` de este archivo.
)
# Del módulo 2 (`unidades_espaciales.py`, el cartógrafo/demógrafo de población y tasas):
from src.eda_espaciotemporal.unidades_espaciales import (
    ARCHIVO_POBLACION,  # Nombre del Parquet de población (`poblacion_cantonal_2010_2035.parquet`) generado por Etapa 2 y leído por Etapa 3.
    ARCHIVO_TASAS_MENSUAL,  # Nombre del Parquet de tasas mensuales (`tasas_homicidios_cantonal_mensual.parquet`) generado por Etapa 2 y leído por Etapa 3.
    DEFAULT_EXCEL_PATH,  # Ruta por defecto del Excel de población INEC (`Tabulado_cantonal_2010-2035_rev2024.xlsx`).
    DEFAULT_HOMI_PATH,  # Ruta por defecto de los homicidios continentales limpios (`data/processed/homi_final.parquet`).
    DEFAULT_OUTPUT_DIR,  # Carpeta por defecto donde se guardan los 6 artefactos de datos (`data/processed/fase6a`).
    DEFAULT_REPORT_PATH,  # Ruta por defecto del reporte de población y tasas (`reports/eda/verificacion_poblacion_tasas.md`).
    DEFAULT_SHP_PATH,  # Ruta por defecto del shapefile cantonal oficial (`data/raw/cartografia/nxcantones.shp`).
    main as unidades_main,  # Función `main(argv)` de `unidades_espaciales.py`, renombrada como `unidades_main`.
)
# De la configuración general del proyecto (`src/ingesta/config.py`, solo lectura):
from src.ingesta.config import (
    PROJECT_ROOT,  # Carpeta raíz del proyecto (`tesis-homicidios-2026/`), usada para calcular rutas relativas limpias.
    REPORTS_EDA_DIR,  # Carpeta de reportes de Fase 6A (`reports/eda/`).
)

# -------------------------------------------------------------------------
# CONSTANTES Y ALIAS DE TIPOS (etiquetas para que el código sea más fácil de leer)
# -------------------------------------------------------------------------
# Carpeta por defecto donde se guardan los 3 reportes Markdown de Fase 6A (`reports/eda/`).
DEFAULT_REPORTS_DIR = REPORTS_EDA_DIR

# Alias de tipos (`Type Alias`): nombres cortos para describir la "forma" de las funciones
# que se pueden inyectar (reemplazar por versiones falsas/"simuladores") en las pruebas unitarias.
# - `RunnerAuditoria` ("ejecutor de auditoría"): cualquier función que recibe un objeto
#   `RutasResueltasFase6A` y devuelve una tupla `(codigo_int, tupla_de_advertencias_str)`.
RunnerAuditoria = Callable[["RutasResueltasFase6A"], tuple[int, tuple[str, ...]]]
# - `RunnerCli` ("ejecutor de CLI"): cualquier función que recibe una lista de argumentos
#   de consola (`list[str]`, como `["--output-dir", "..."]`) y devuelve un entero (`0` o `1`).
RunnerCli = Callable[[list[str]], int]


# -------------------------------------------------------------------------
# ESTRUCTURAS DE DATOS ("CAJAS SELLADAS" CON `@dataclass(frozen=True)`)
# -------------------------------------------------------------------------
# Una `class` (clase) es como un molde o plano para fabricar objetos con campos fijos.
# El decorador `@dataclass(frozen=True)` le dice a Python:
#   - Crea automáticamente la caja con estos atributos (sin escribir `__init__` a mano).
#   - `frozen=True` ("congelada" / inmutable): una vez creada, nadie puede modificar sus
#     valores por accidente (si alguien intenta cambiar un campo, Python lanza un error).
@dataclass(frozen=True)
class RutasResueltasFase6A:
    """Rutas canonicas resueltas en cascada para una ejecucion de Fase 6A.

    Es la "hoja de ruta" única que comparten las 3 etapas: aquí quedan congeladas todas
    las rutas de entrada (los 3 Excel, homicidios y shapefile) y todas las rutas de salida
    (carpeta de Parquets/GeoPackage y los 3 archivos Markdown de reportes).
    """

    raw_exogenas_dir: Path  # Carpeta base donde se buscan los 3 Excel crudos.
    excel_poblacion_path: Path  # Ruta final exacta del Excel de población INEC.
    excel_ipc_path: Path  # Ruta final exacta del Excel de inflación (IPC del BCE).
    excel_reess_path: Path  # Ruta final exacta del Excel de empleo y salarios (REESS INEC).
    homi_path: Path  # Ruta del Parquet de homicidios continentales (`homi_final.parquet`).
    shp_path: Path  # Ruta del mapa shapefile cantonal oficial (`nxcantones.shp`).
    output_dir: Path  # Carpeta donde Etapa 2 y Etapa 3 guardan los 6 artefactos de datos.
    reports_dir: Path  # Carpeta donde se escriben los reportes `.md`.
    report_auditoria_path: Path  # Ruta final del reporte `.md` de Etapa 1 (`auditoria_variables_exogenas.md`).
    report_unidades_path: Path  # Ruta final del reporte `.md` de Etapa 2 (`verificacion_poblacion_tasas.md`).
    report_series_path: Path  # Ruta final del reporte `.md` de Etapa 3 (`verificacion_series_exogenas.md`).
    usa_raw_dir_por_defecto: bool  # `True` si al menos 1 de los 3 Excel se dedujo automáticamente desde `raw_exogenas_dir`.


@dataclass(frozen=True)
class ResultadoEtapa:
    """Resumen de ejecucion de una etapa individual de Fase 6A.

    Funciona como una "ficha de control" que registra cómo le fue a una etapa específica
    (su nombre, si terminó bien o con error, cuántos segundos tardó y si hubo alertas).
    """

    nombre: str  # Nombre de la etapa (`"auditar_exogenas"`, `"unidades_espaciales"` o `"series_exogenas"`).
    codigo_salida: int  # Convención universal de sistemas operativos: `0` = éxito, `1` = error.
    duracion_seg: float  # Tiempo exacto que tardó la etapa en segundos (número decimal).
    advertencias: tuple[str, ...] = ()  # Tupla de avisos no bloqueantes (por defecto `()`, vacía).


@dataclass(frozen=True)
class ResultadoFase6A:
    """Resumen consolidado de ejecucion del orquestador de Fase 6A.

    Es el "informe final" que devuelve `ejecutar_fase6a(...)` a quien lo llamó (ya sea la
    función `main()` de consola o una prueba unitaria en `pytest`).
    """

    exit_code: int  # Código global del orquestador: `0` si todo pasó bien; `1` si falló pre-flight o alguna etapa.
    etapas: tuple[ResultadoEtapa, ...]  # Tupla ordenada con las fichas de las etapas que alcanzaron a ejecutarse.
    rutas: RutasResueltasFase6A  # Copia de la hoja de ruta exacta con la que corrió el orquestador.


# -------------------------------------------------------------------------
# FUNCIONES AUXILIARES (pequeñas piezas internas; el guion bajo `_` inicial indica uso interno)
# -------------------------------------------------------------------------
def _a_ascii_seguro(texto: str) -> str:
    """Convierte texto a ASCII seguro para consolas Windows `cp1252`.

    ¿Por qué existe esta función?
    En Windows, muchas terminales (PowerShell/CMD antiguos) usan la tabla de caracteres
    `cp1252` y se rompen con `UnicodeEncodeError` si intentas imprimir símbolos raros o
    flechas Unicode (`→`, `—`, emojis). Esta función quita tildes y reemplaza cualquier
    carácter fuera del alfabeto básico inglés (ASCII, códigos 0..127) por `?` para que
    un simple `print(...)` jamás haga caer el programa.
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_a_ascii_seguro(texto)`
    # ==============================================================================
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    # - `ASCII`: American Standard Code for Information Interchange (juego básico de
    #   128 letras, números y signos en inglés, sin tildes ni símbolos especiales).
    # - `cp1252`: "Code Page 1252", codificación clásica de la consola de Windows.
    # - `unicodedata.normalize("NFKD", texto)`: `NFKD` = Normalization Form Compatibility
    #   Decomposition (forma de descomposición compatible). Parte letras acentuadas en
    #   dos piezas separadas: por ejemplo `"ó"` se divide en `"o"` + el acento flotante `´`.
    # - `unicodedata.category(ch) != "Mn"`: `"Mn"` significa "Mark, Nonspacing" (marca
    #   diacrítica que no ocupa espacio, como tildes `´`, diéresis `¨` o la virgulilla `~`
    #   de la `ñ`). Al filtrarlas, `"ó"` queda convertida en `"o"` y `"ñ"` en `"n"`.
    # - `.encode("ascii", errors="replace").decode("ascii")`: convierte el texto a bytes
    #   ASCII puro reemplazando cualquier símbolo que aún no sea ASCII (ej. `→`) por `"?"`,
    #   y luego lo vuelve a transformar en texto (`str`) listo para imprimir.
    #
    # B. EJEMPLO MAESTRO (todo ocurre en RAM; NO toca el disco ni imprime nada):
    #    1. LO QUE ENTRA: `"Auditoría Fase 6A → Población: 100%"`
    #    2. PASO A PASO:
    #       - `descompuesto`: separa `"í"` -> `"i"+"´"` y `"ó"` -> `"o"+"´"`.
    #       - `sin_diacriticos`: borra los acentos -> `"Auditoria Fase 6A → Poblacion: 100%"`.
    #       - `.encode(...).decode(...)`: cambia `"→"` por `"?"`.
    #    3. LO QUE DEVUELVE (`str`): `"Auditoria Fase 6A ? Poblacion: 100%"`
    # ==============================================================================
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
    """Resuelve en cascada los 3 Excel desde `raw_exogenas_dir` y los 3 reportes en `reports_dir`.

    Explicación en sencillo:
    Si el usuario solo indica una carpeta nueva (`--raw-exogenas-dir C:/mis_datos`), no
    tiene que escribir 3 rutas gigantes una por una: esta función deduce automáticamente
    los 3 Excel dentro de esa carpeta usando sus nombres oficiales. Pero si el usuario sí
    dio una ruta explícita para alguno de los 3 Excel, se respeta esa ruta exacta.
    Lo mismo hace con los 3 reportes Markdown: los coloca todos juntos dentro de `reports_dir`.
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_resolver_rutas(...)`
    # ==============================================================================
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    # - `*` (asterisco solo en la lista de parámetros): obliga a pasar TODOS los parámetros
    #   por su nombre (`raw_exogenas_dir=...`), evitando errores de mezclar el orden.
    # - `Path | None`: significa "o viene una ruta (`Path`), o viene vacía (`None` = ninguno)".
    # - "en cascada": regla de herencia donde cambiar la carpeta padre (`raw_exogenas_dir`
    #   o `reports_dir`) actualiza automáticamente las rutas hijas derivadas de ella.
    # - `any(p is None for p in (...))`: `any` ("alguno") devuelve `True` si al menos uno
    #   de los 3 parámetros de Excel vino como `None` (es decir, necesitó usar `raw_exogenas_dir`).
    # - `DEFAULT_EXCEL_PATH.name`: `.name` extrae SOLO el nombre del archivo sin carpetas
    #   (de `data/raw/.../Tabulado_cantonal_2010-2035_rev2024.xlsx` saca solo
    #   `"Tabulado_cantonal_2010-2035_rev2024.xlsx"`). Lo mismo con `DEFAULT_OUTPUT_MD.name`,
    #   `DEFAULT_REPORT_PATH.name` y `DEFAULT_REPORT_EXOGENAS_PATH.name`.
    # - `NOMBRE_EXCEL_IPC` / `NOMBRE_EXCEL_REESS`: constantes importadas de `series_exogenas.py`
    #   que ya son solo el nombre de cada archivo Excel.
    #
    # B. EJEMPLO MAESTRO (solo calcula rutas en RAM; NO verifica ni crea archivos en disco):
    #    1. LO QUE ENTRA:
    #       - `raw_exogenas_dir = Path("C:/prueba/raw")`
    #       - `excel_poblacion_path = None` (se derivará en cascada)
    #       - `excel_ipc_path = Path("C:/otro/mi_ipc.xlsx")` (explícita: se respeta)
    #       - `excel_reess_path = None` (se derivará en cascada)
    #       - `reports_dir = Path("C:/prueba/reportes")`
    #    2. LO QUE DEVUELVE (`RutasResueltasFase6A` congelada en RAM):
    #       - `excel_poblacion_path`  -> `Path("C:/prueba/raw/Tabulado_cantonal_2010-2035_rev2024.xlsx")`
    #       - `excel_ipc_path`        -> `Path("C:/otro/mi_ipc.xlsx")`
    #       - `excel_reess_path`      -> `Path("C:/prueba/raw/<NOMBRE_EXCEL_REESS>")`
    #       - `report_auditoria_path` -> `Path("C:/prueba/reportes/auditoria_variables_exogenas.md")`
    #       - `report_unidades_path`  -> `Path("C:/prueba/reportes/verificacion_poblacion_tasas.md")`
    #       - `report_series_path`    -> `Path("C:/prueba/reportes/verificacion_series_exogenas.md")`
    #       - `usa_raw_dir_por_defecto` -> `True` (porque Población y REESS eran `None`).
    # ==============================================================================
    usa_raw_dir = any(
        p is None for p in (excel_poblacion_path, excel_ipc_path, excel_reess_path)
    )
    # Expresión condicional en una línea (`A if condicion else B`):
    # si el usuario dio la ruta explícita, úsala; si no (`None`), une `raw_exogenas_dir / nombre`.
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
    """Valida existencia de todos los insumos obligatorios antes de ejecutar cualquier etapa.

    Analogía ("checklist prevuelo"):
    Antes de encender motores (y antes de crear o modificar ningún archivo en disco),
    revisamos la lista completa de ingredientes obligatorios:
      1. Que exista la carpeta `--raw-exogenas-dir` (si se necesita).
      2. Que existan físicamente los 5 archivos obligatorios (3 Excel + homicidios + mapa).
      3. Si se activó `--incluir-auditoria`, que los 3 Excel estén DENTRO de
         `--raw-exogenas-dir` (porque `auditar_exogenas` escanea esa carpeta; si un Excel
         estuviera fuera, nunca aparecería en la auditoría).
    En lugar de detenerse en el primer faltante, junta TODOS los errores en una sola lista
    y lanza un único `ValueError` con el diagnóstico completo.
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_validar_preflight(rutas, incluir_auditoria=...)`
    # ==============================================================================
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    # - `preflight` ("prevuelo"): chequeo rápido antes de ejecutar trabajo pesado.
    # - `-> None`: si todo está en orden, la función NO devuelve ningún valor (termina en
    #   silencio). Si algo falta, interrumpe lanzando (`raise`) un `ValueError`.
    # - `.is_dir()` ("is directory"): consulta al disco si la ruta existe Y es una carpeta.
    # - `.is_file()`: consulta al disco si la ruta existe Y es un archivo real (no carpeta).
    # - `.resolve()`: convierte una ruta relativa (ej. `data/raw/...`) en la ruta absoluta
    #   completa desde el disco (`C:\Users\...\data\raw\...`) resolviendo accesos directos.
    # - `ruta.resolve().relative_to(raw_dir_res)`: pregunta a Python "¿esta ruta vive dentro
    #   de `raw_dir_res`?". Si SÍ vive adentro, devuelve el tramo relativo; si está FUERA
    #   (en otra carpeta), Python lanza `ValueError` y nuestro `except ValueError` registra
    #   el problema en `errores`.
    # - `"; ".join(errores)`: pega todos los mensajes de error en una sola frase separados
    #   por punto y coma.
    #
    # B. EJEMPLO MAESTRO (SOLO consulta al disco si existen archivos; NUNCA escribe nada):
    #    - Caso éxito: los 5 archivos existen -> termina sin devolver nada (`None`).
    #    - Caso fallo (faltan IPC y shapefile):
    #      lanza `ValueError("Insumo obligatorio no encontrado (Excel BCE IPC): ...; "
    #                        "Insumo obligatorio no encontrado (Shapefile cantonal): ...")`.
    # ==============================================================================
    errores: list[str] = []  # Acumulador de todos los problemas encontrados.

    # Chequeo 1: solo exigimos que exista la carpeta `raw_exogenas_dir` si vamos a auditarla
    # o si al menos un Excel se dedujo automáticamente desde ella (`usa_raw_dir_por_defecto`).
    if (incluir_auditoria or rutas.usa_raw_dir_por_defecto) and not rutas.raw_exogenas_dir.is_dir():
        errores.append(
            f"Directorio --raw-exogenas-dir inexistente o no es carpeta: {rutas.raw_exogenas_dir}"
        )

    # Chequeo 2: lista fija (tupla) con los 5 archivos obligatorios de toda la Fase 6A.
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

    # Chequeo 3: coherencia con `--incluir-auditoria`. Como `auditar_exogenas` escanea solo
    # `raw_exogenas_dir`, ningún Excel de Fase 6A puede quedar apuntando fuera de esa carpeta.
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

    # Si `errores` tiene al menos 1 texto (en Python una lista no vacía equivale a `True`), abortamos.
    if errores:
        raise ValueError("; ".join(errores))


def _clave_relativa_auditoria(ruta: Path, input_dir: Path) -> str:
    """Replica la regla de `auditar_exogenas` para `FileAudit.ruta_relativa_posix`.

    ¿Para qué sirve esta función?
    Cuando `auditar_exogenas.py` audita una carpeta, guarda cada archivo usando una "clave"
    (etiqueta única) escrita con barras inclinadas hacia adelante (`/`, estilo POSIX/Linux,
    incluso en Windows). Para buscar nuestros 3 Excel exactos dentro del reporte de auditoría,
    necesitamos fabricar la MISMA clave usando exactamente las mismas 3 reglas de prioridad:
      1. Primero intenta hacerla relativa a la raíz del proyecto (`PROJECT_ROOT`).
      2. Si el archivo está fuera del proyecto (por ejemplo en una carpeta temporal de tests),
         intenta hacerla relativa a `input_dir`.
      3. Si tampoco encaja en ninguna, devuelve simplemente el nombre del archivo (`ruta.name`).
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_clave_relativa_auditoria(ruta, input_dir)`
    # ==============================================================================
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    # - `POSIX`: estándar de sistemas tipo Unix/Linux donde las carpetas se separan siempre
    #   con `/` (ej. `"data/raw/archivo.xlsx"`) en lugar de la barra invertida `\` de Windows.
    # - `.as_posix()`: método de `Path` que convierte todas las barras `\` en `/`.
    # - `PROJECT_ROOT`: constante importada de `src/ingesta/config.py` (raíz del repositorio).
    # - `FileAudit.ruta_relativa_posix`: campo del resultado de `auditar_exogenas.py` con el
    #   cual compararemos el resultado de esta función.
    # - `continue`: si `relative_to(base)` falla con `ValueError` (la ruta no cuelga de esa
    #   base), salta a probar la siguiente base del bucle `for`.
    #
    # B. EJEMPLO MAESTRO (cálculo en RAM; no modifica el disco):
    #    - Archivo dentro del proyecto:
    #      `ruta = Path("C:/.../tesis-homicidios-2026/data/raw/variables_adicionales/ipc.xlsx")`
    #      -> devuelve `"data/raw/variables_adicionales/ipc.xlsx"`.
    #    - Archivo en carpeta temporal de pruebas (`C:/Temp/pytest_1/raw/ipc.xlsx`, fuera del repo):
    #      falla con `PROJECT_ROOT`, acierta con `input_dir = C:/Temp/pytest_1/raw`
    #      -> devuelve `"ipc.xlsx"`.
    # ==============================================================================
    ruta_res = ruta.resolve()
    for base in (PROJECT_ROOT.resolve(), input_dir.resolve()):
        try:
            return ruta_res.relative_to(base).as_posix()
        except ValueError:
            continue
    return ruta.name


def _ejecutar_etapa_auditoria(rutas: RutasResueltasFase6A) -> tuple[int, tuple[str, ...]]:
    """Ejecuta Etapa 1 (`auditar_exogenas` via API publica) con fail-fast selectivo en 4 pasos.

    ¿Por qué se llama "fail-fast selectivo"?
    En la carpeta `data/raw/variables_adicionales/` pueden existir otros archivos extra
    que NO usa la Fase 6A (por ejemplo un borrador viejo o un `.xlsx` ajeno dañado).
    Esta función es estricta SOLO con lo que importa para Fase 6A:
      - Si falla el catálogo territorial (shapefile INEC) o cualquiera de los 3 Excel de
        Fase 6A (Población, IPC, REESS) -> ABORTA (devuelve código `1`) ANTES de escribir
        el reporte `.md` en disco.
      - Si los 3 Excel de Fase 6A están `"OK"`, pero algún archivo AJENO salió dañado
        (`READ_ERROR`) o demasiado grande (`SKIPPED_TOO_LARGE`) -> NO bloquea el pipeline:
        guarda el reporte, imprime una advertencia `[WARN]` y devuelve éxito (`0`) junto
        con la tupla de advertencias.
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_ejecutar_etapa_auditoria(rutas)`
    # ==============================================================================
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    # - `API pública`: funciones oficiales importables de `auditar_exogenas.py` (en vez de
    #   lanzar su comando por consola a ciegas, controlamos paso por paso qué pasa en RAM).
    # - `fail-fast` ("fallar rápido"): detenerse en cuanto se detecta un defecto crítico.
    # - `sys.stderr` ("standard error"): canal de salida de la terminal reservado para
    #   mensajes de error (`[ERROR]`) y advertencias (`[WARN]`), separado del canal normal
    #   `sys.stdout` (donde van los resúmenes normales).
    # - `mapa_archivos = {a.ruta_relativa_posix: a for a in reporte.archivos}`: comprensión
    #   de diccionario (crea una "agenda rápida" donde buscas por ruta POSIX y obtienes el
    #   objeto `FileAudit` en tiempo instantáneo).
    # - `set[str]` ("conjunto"): bolsa sin duplicados donde guardamos las 3 claves de Fase 6A
    #   para saber luego cuáles archivos son "nuestros" y cuáles son "ajenos".
    # - `READ_ERROR` / `SKIPPED_TOO_LARGE`: estados de `auditar_exogenas.py` que significan
    #   "error al abrir/leer archivo" y "omitido por superar el límite de tamaño".
    # - `# noqa: BLE001`: instrucción silenciosa para el analizador de estilo Ruff ("no te
    #   quejes de atrapar `Exception` genérico aquí", porque en una frontera de orquestación
    #   queremos atrapar cualquier fallo inesperado y convertirlo ordenadamente en código `1`).
    #
    # B. EJEMPLO MAESTRO (RAM vs. Disco vs. Pantalla vs. Retorno):
    #    - Escenario 1 (éxito con 1 archivo ajeno corrupto `extra_roto.xlsx`):
    #        * Paso 1 (RAM): lee shapefile -> `catalogo.disponible == True`.
    #        * Paso 2 (RAM): audita la carpeta -> 3 Excel de Fase 6A `"OK"`, `extra_roto.xlsx` `"READ_ERROR"`.
    #        * Paso 3 (RAM): revisa los 3 Excel -> `fallas_fase6a == []` (todo bien).
    #        * Paso 4 (DISCO + PANTALLA): escribe `auditoria_variables_exogenas.md`,
    #          imprime resumen en `stdout` e imprime `[WARN] ... extra_roto.xlsx (READ_ERROR)` en `stderr`.
    #        * RETORNO: `(0, ("extra_roto.xlsx (READ_ERROR)",))`.
    #    - Escenario 2 (fallo en Excel IPC corrupto):
    #        * Paso 3 detecta `aud.estado != "OK"` -> imprime `[ERROR]` en `stderr`,
    #          NO escribe el `.md` en disco y devuelve `(1, ())`.
    # ==============================================================================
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
            aud = mapa_archivos.get(clave)  # `.get(...)` devuelve `None` si la clave no existe (no rompe el script).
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
            # Saltamos los 3 Excel de Fase 6A (ya comprobamos que están `"OK"`).
            if aud.ruta_relativa_posix in claves_requeridas:
                continue
            # Cualquier otro archivo ajeno con error solo genera advertencia, no aborto.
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
    """Invoca un `main(argv)` en proceso normalizando `SystemExit` y excepciones a 0/1.

    Analogía ("adaptador / colchón de seguridad"):
    Cuando llamamos a `unidades_espaciales.main(argv)` o `series_exogenas.main(argv)`,
    ese programa puede terminar de 4 maneras distintas:
      1. Devuelve `0` (todo perfecto) -> devolvemos `0`.
      2. Devuelve otro número (ej. `1` o `2`) -> imprimimos `[ERROR]` y devolvemos `1`.
      3. Llama a `sys.exit(...)` (lo cual lanza la señal especial `SystemExit`, por ejemplo
         si `argparse` rechaza un parámetro) -> la atrapamos para que NO mate al orquestador
         de golpe; si `code` era `0` o `None` es éxito (`0`), si era otro valor es error (`1`).
      4. Explota con cualquier `Exception` (ej. `RuntimeError`, `ValueError`) -> imprimimos
         `[ERROR]` en `stderr` y devolvemos `1`.
    Así el orquestador SIEMPRE recibe una respuesta limpia: `0` (éxito) o `1` (fallo).
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_invocar_cli_etapa(nombre, fn_main, argv)`
    # ==============================================================================
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    # - `fn_main`: función principal (`main`) de la etapa que vamos a ejecutar.
    # - `argv`: abreviatura de "argument vector" (lista de palabras que normalmente se
    #   escriben en la terminal, ej. `["--output-dir", "data/processed/fase6a"]`).
    # - `rc`: abreviatura de "return code" (código de retorno: `0` = bien, distinto de `0` = error).
    # - `SystemExit`: clase especial de Python que se dispara cuando un programa ejecuta
    #   `sys.exit(codigo)`. OJO: `SystemExit` NO hereda de `Exception`, por eso necesita
    #   su propio bloque `except SystemExit:` separado.
    # - `isinstance(code, int)`: pregunta si `exc.code` es un número entero (ej. `2`) o si
    #   por el contrario alguien hizo `sys.exit("mensaje de texto")` (caso en que `code` es `str`).
    #
    # B. EJEMPLO MAESTRO (en RAM + salida en `stderr` solo si hay error):
    #    - `fn_main` devuelve `0` -> retorna `0` (silencioso).
    #    - `fn_main` lanza `SystemExit(2)` -> imprime `[ERROR] Etapa unidades_espaciales fallo con codigo 2 (SystemExit).`
    #      en `stderr` y retorna `1`.
    #    - `fn_main` lanza `RuntimeError("boom")` -> imprime `[ERROR] Etapa ... fallo con excepcion: boom`
    #      en `stderr` y retorna `1`.
    # ==============================================================================
    try:
        rc = fn_main(argv)
    except SystemExit as exc:
        code = exc.code
        # En Python, `sys.exit()` sin argumento deja `code = None`, que también significa éxito (`0`).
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
        # Caso menos común: `sys.exit("algún mensaje de texto")`.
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


# -------------------------------------------------------------------------
# FUNCIÓN PRINCIPAL DE ORQUESTACIÓN (API pública invocable desde Python o CLI)
# -------------------------------------------------------------------------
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
    """Orquesta la ejecucion completa de Fase 6A en 2 o 3 etapas con pre-flight y fail-fast.

    Flujo paso a paso:
      0. Resuelve todas las rutas en cascada (`_resolver_rutas`) y valida pre-flight
         (`_validar_preflight`). Si algo falta, retorna `exit_code=1` con `etapas=()`
         sin haber tocado el disco.
      1. (Opcional, solo si `incluir_auditoria=True`): corre `auditar_exogenas`, mide
         su tiempo, limpia RAM con `gc.collect()` y corta si falla.
      2. Corre `unidades_espaciales` pasándole explícitamente sus 5 flags de ruta,
         mide su tiempo, limpia RAM y corta si falla.
      3. Corre `series_exogenas` pasándole sus 6 flags de ruta —fíjate que los 2 Parquets
         que recibe (`poblacion` y `tasas_mensual`) se construyen desde `rutas.output_dir`,
         garantizando que consuma EXACTAMENTE lo que acaba de producir la Etapa 2—.
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `ejecutar_fase6a(...)`
    # ==============================================================================
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    # - `incluir_auditoria`: interruptor booleano (`False` por defecto = 2 etapas rápidas;
    #   `True` = 3 etapas incluyendo la auditoría previa de los Excel crudos).
    # - `runner_auditoria`, `runner_unidades`, `runner_series` ("inyección de dependencias"):
    #   parámetros opcionales que por defecto son `None` (en cuyo caso se usan las funciones
    #   reales `_ejecutar_etapa_auditoria`, `unidades_main` y `series_main`). En los tests
    #   unitarios pasamos aquí funciones simuladas ("dobles de prueba") para probar el
    #   orquestador en milisegundos sin tener que leer archivos reales de varios megabytes.
    # - `time.perf_counter()` ("performance counter", contador de rendimiento): reloj de
    #   máxima precisión en segundos usado para medir duraciones (`dur = fin - inicio`).
    # - `gc.collect()`: llama manualmente al recolector de basura de Python para liberar
    #   tablas pesadas en RAM antes de arrancar la siguiente etapa.
    # - `ARCHIVO_POBLACION` / `ARCHIVO_TASAS_MENSUAL`: constantes importadas de
    #   `unidades_espaciales.py` con los nombres exactos de los 2 Parquets que Etapa 2
    #   escribe en `output_dir` y Etapa 3 lee desde ese mismo `output_dir`.
    #
    # B. EJEMPLO MAESTRO (RAM + Disco + Pantalla + Retorno):
    #    1. LLAMADA POR DEFECTO (`ejecutar_fase6a()`, `incluir_auditoria=False`):
    #       - Pre-flight verifica los 5 archivos reales del repositorio.
    #       - Pantalla (`stdout`):
    #           `[1/2] unidades_espaciales: iniciando...`
    #           `[1/2] unidades_espaciales: rc=0 (2.15 s)`
    #           `[2/2] series_exogenas: iniciando...`
    #           `[2/2] series_exogenas: rc=0 (1.84 s)`
    #       - Disco: escribe los 4 artefactos de Etapa 2 + 2 artefactos de Etapa 3 en
    #         `output_dir` y los 2 reportes `.md` en `reports_dir`.
    #       - Retorno (`ResultadoFase6A`): `exit_code=0`, `etapas=(ResultadoEtapa("unidades_espaciales", 0, ...),
    #         ResultadoEtapa("series_exogenas", 0, ...))`, `rutas=...`.
    #    2. CASO FAIL-FAST (falla Etapa 2 con `rc=1`):
    #       - Etapa 3 (`series_exogenas`) NI SIQUIERA se invoca.
    #       - Retorno: `exit_code=1`, `etapas=(ResultadoEtapa("unidades_espaciales", 1, ...),)`.
    # ==============================================================================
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

    # Revisión prevuelo: si falta cualquier archivo o hay ruta incoherente, abortamos aquí mismo.
    try:
        _validar_preflight(rutas, incluir_auditoria=incluir_auditoria)
    except ValueError as exc:
        print(_a_ascii_seguro(f"[ERROR] Pre-flight Fase 6A: {exc}"), file=sys.stderr)
        return ResultadoFase6A(exit_code=1, etapas=(), rutas=rutas)

    # Elegimos las funciones reales por defecto, o los "simuladores" si un test los inyectó.
    fn_auditoria = runner_auditoria if runner_auditoria is not None else _ejecutar_etapa_auditoria
    fn_unidades = runner_unidades if runner_unidades is not None else unidades_main
    fn_series = runner_series if runner_series is not None else series_main

    total_etapas = 3 if incluir_auditoria else 2
    idx_etapa = 0  # Contador visual: 1/2, 2/2 (o 1/3, 2/3, 3/3).
    etapas_ejecutadas: list[ResultadoEtapa] = []

    # Etapa 1 (opcional): auditar_exogenas
    if incluir_auditoria:
        idx_etapa += 1
        print(_a_ascii_seguro(f"[{idx_etapa}/{total_etapas}] auditar_exogenas: iniciando..."))
        t0 = time.perf_counter()
        rc_aud, adv_aud = fn_auditoria(rutas)
        dur_aud = time.perf_counter() - t0
        rc_norm = 0 if rc_aud == 0 else 1  # Normalizamos cualquier código no-cero a `1`.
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
        gc.collect()  # Limpieza de memoria RAM antes de arrancar la Etapa 2.
        if rc_norm != 0:
            # Fail-fast: cortamos aquí; ni Etapa 2 ni Etapa 3 se ejecutan.
            return ResultadoFase6A(exit_code=1, etapas=tuple(etapas_ejecutadas), rutas=rutas)

    # Etapa 2: unidades_espaciales
    idx_etapa += 1
    # Construimos la lista `argv` de texto tal como si el usuario la escribiera en la terminal.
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
    gc.collect()  # Limpieza de memoria RAM antes de arrancar la Etapa 3.
    if rc_uni != 0:
        # Fail-fast: cortamos aquí; Etapa 3 no se ejecuta con datos incompletos.
        return ResultadoFase6A(exit_code=1, etapas=tuple(etapas_ejecutadas), rutas=rutas)

    # Etapa 3: series_exogenas
    idx_etapa += 1
    # Encadenamiento de salidas -> entradas: los Parquets de población y tasas mensuales se
    # toman desde `rutas.output_dir`, que es exactamente donde Etapa 2 acaba de guardarlos.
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


# -------------------------------------------------------------------------
# INTERFAZ DE LÍNEA DE COMANDOS (CLI: cómo ejecutar este archivo desde la terminal)
# -------------------------------------------------------------------------
def _construir_parser_cli() -> argparse.ArgumentParser:
    """Construye el parser CLI de `ejecutar_fase6a.py` con los 9 flags de contrato.

    Piensa en el `ArgumentParser` como un "recepcionista de terminal": sabe qué opciones
    (`--flags` o banderas) acepta el programa, convierte las rutas de texto a objetos `Path`,
    rellena los valores por defecto si no escribes nada y genera automáticamente el menú de
    ayuda cuando ejecutas `python -m src.eda_espaciotemporal.ejecutar_fase6a --help`.
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `_construir_parser_cli()`
    # ==============================================================================
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    # - `parser` ("analizador sintáctico"): objeto de `argparse` que lee las palabras de
    #   la terminal y las guarda como atributos ordenados (ej. `args.output_dir`).
    # - `prog`: nombre del comando mostrado en la pantalla de ayuda (`--help`).
    # - `flags` ("banderas"): opciones que empiezan con `--` (ej. `--incluir-auditoria`).
    #   Internamente `argparse` convierte los guiones `-` en guiones bajos `_` para formar
    #   el nombre de la variable Python (`--output-dir` -> `args.output_dir`).
    # - `action="store_true"` ("guardar Verdadero"): convierte el flag en un interruptor
    #   sí/no que NO recibe valor detrás: si NO lo escribes vale `False`; si lo escribes
    #   vale `True`.
    # - `type=Path`: le dice a `argparse` que convierta el texto de la consola en un objeto
    #   `Path` automáticamente.
    #
    # B. EJEMPLO MAESTRO:
    #    Si en la terminal escribes:
    #      `python -m src.eda_espaciotemporal.ejecutar_fase6a --incluir-auditoria --output-dir tmp_out`
    #    El parser produce un objeto `args` en RAM con:
    #      - `args.incluir_auditoria == True`
    #      - `args.output_dir == Path("tmp_out")`
    #      - `args.raw_exogenas_dir == DEFAULT_INPUT_DIR` (valor por defecto)
    #      - `args.excel_ipc_path == None` (se derivará de `raw_exogenas_dir`).
    # ==============================================================================
    parser = argparse.ArgumentParser(
        prog="python -m src.eda_espaciotemporal.ejecutar_fase6a",
        description=(
            "Orquestador CLI reproducible de Fase 6A: encadena opcionalmente "
            "auditar_exogenas (--incluir-auditoria), unidades_espaciales y series_exogenas."
        ),
    )
    # Flag 1: interruptor booleano para encender la Etapa 1 opcional (`auditar_exogenas`).
    parser.add_argument(
        "--incluir-auditoria",
        action="store_true",
        default=False,
        help="Ejecuta auditar_exogenas via API publica antes de unidades_espaciales y series_exogenas.",
    )
    # Flag 2: carpeta raíz de los 3 Excel crudos (default: `data/raw/variables_adicionales`).
    parser.add_argument(
        "--raw-exogenas-dir",
        type=Path,
        default=DEFAULT_INPUT_DIR,
        help="Directorio base de los 3 libros Excel crudos de Fase 6A.",
    )
    # Flags 3, 4 y 5: overrides ("sobrescrituras") opcionales por si algún Excel está en otra ruta.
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
    # Flags 6 y 7: insumos heredados de Fases 1–5 (`homi_final.parquet` y `nxcantones.shp`).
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
    # Flags 8 y 9: carpetas donde se escriben datos y reportes (útiles para pruebas aisladas).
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
    """Punto de entrada CLI de `ejecutar_fase6a.py`.

    Lee los argumentos de la terminal (o la lista `argv` que le pase una prueba en
    `pytest`), llama a `ejecutar_fase6a(...)` y devuelve solo el código numérico de
    salida (`0` si todo salió bien, `1` si ocurrió algún error).
    """
    # ==============================================================================
    # GLOSARIO Y EJEMPLO MAESTRO DE `main(argv=None)`
    # ==============================================================================
    # A. GLOSARIO COMPACTO (traducción literal, significado en contexto y función):
    # - `argv: list[str] | None = None`: cuando ejecutas el script desde la terminal,
    #   `argv` vale `None` y `parser.parse_args(None)` lee automáticamente lo que escribiste
    #   en la consola (`sys.argv[1:]`). Cuando una prueba llama a `main(["--output-dir", "..."])`,
    #   lee esa lista en lugar de la consola real.
    # - `resultado.exit_code`: número entero (`0` o `1`) que el sistema operativo usa para
    #   saber si el comando tuvo éxito o falló.
    #
    # B. EJEMPLO MAESTRO:
    #    - En consola: `.venv\Scripts\python.exe -m src.eda_espaciotemporal.ejecutar_fase6a`
    #      -> ejecuta Etapas 2 y 3 con rutas por defecto y devuelve `0` si todo pasó.
    #    - Desde test: `rc = main(["--incluir-auditoria", "--output-dir", str(tmp_path)])`
    #      -> ejecuta Etapas 1, 2 y 3 redirigidas a `tmp_path` y devuelve `0` o `1`.
    # ==============================================================================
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


# Bloque de arranque directo: `__name__` vale `"__main__"` SOLO cuando ejecutas este archivo
# directamente (`python -m src.eda_espaciotemporal.ejecutar_fase6a`). Si otro archivo solo lo
# importa (como `pytest`), esta condición es `False` y NO arranca el pipeline automáticamente.
# `raise SystemExit(main())` cierra el programa devolviendo al sistema operativo el `0` o `1`.
if __name__ == "__main__":
    raise SystemExit(main())
