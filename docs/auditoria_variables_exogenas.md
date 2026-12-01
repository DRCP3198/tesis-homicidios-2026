# 🔎 Auditoría de las Variables Exógenas — Guía Explicada

> **Para quién es este documento:** cualquier persona del equipo (o del tribunal) que quiera entender, sin saber programar, **qué datos extra se agregaron al proyecto, cómo se revisaron y qué falta hacer con ellos**.
>
> **Alcance:** solo la parte de *variables exógenas*. Las Fases 1 a 5 (limpieza y georreferenciación de homicidios) ya están cerradas y verificadas; aquí **no se tocan**.

---

## 1. La idea en 30 segundos

Hasta la Fase 5 tenemos **una sola tabla**: los homicidios (`homi_final.parquet`, 38,565 filas).
Para la tesis necesitamos explicar y predecir homicidios usando **otras variables que vienen de afuera** (por eso se llaman *exógenas*): población, precios (inflación) y empleo.

Se descargaron **3 archivos Excel oficiales**. Pero los Excel de las instituciones son desordenados (portadas, títulos, celdas combinadas, 96 pestañas en total). Antes de escribir el código que los convierta en tablas limpias, se creó una **herramienta de inspección** que los lee **sin modificarlos** y escribe un **reporte** de lo que contienen.

```mermaid
flowchart LR
    A["3 Excel oficiales<br/>(INEC · BCE)"] --> B["🔎 Auditor<br/>(solo lee, no cambia nada)"]
    B --> C["📄 Reporte<br/>reports/eda/auditoria_exogenas_raw.md"]
    C --> D["👩‍💻 Persona del equipo<br/>lee el reporte"]
    D --> E["⏭️ SIGUIENTE PASO (aún no hecho)<br/>Escribir los 'parsers' que<br/>producen tablas limpias"]
    style B fill:#bbdefb
    style C fill:#fff9c4
    style E fill:#ffcdd2
```

> [!IMPORTANT]
> **La auditoría es el paso 0.** Todavía **no se ha extraído ninguna variable exógena a una tabla utilizable**. El auditor solo dice *qué hay y dónde está*. Los datos limpios son el siguiente paso (ver sección 8).

---

## 2. ¿Qué se agregó exactamente? (el commit `53f3301`)

Revisando el último commit se encontró esto. Lo único que **ya existía y se modificó** fue `requirements.txt` (se añadió `openpyxl`, la librería que lee Excel). Todo lo demás es nuevo.

| # | Archivo / carpeta | Qué es | ¿Lo necesita el proyecto? |
|---|---|---|---|
| 1-3 | `data/raw/variables_adicionales/` (3 `.xlsx`) | **Los 3 datos exógenos** (ver sección 3) | ✅ Sí, es la materia prima |
| 4 | `src/eda_espaciotemporal/auditar_exogenas.py` | **El auditor** (código, ~1,900 líneas) | ✅ Sí, es el paso 0 |
| 5 | `src/eda_espaciotemporal/__init__.py` | Marca la carpeta como paquete Python | ✅ Técnico |
| 6 | `tests/test_auditar_exogenas.py` | **8 pruebas automáticas** del auditor | ✅ Sí |
| 7 | `reports/eda/auditoria_exogenas_raw.md` | **El reporte** que genera el auditor (4,740 líneas) | ✅ Salida del auditor |
| 8 | `docs/designs/auditar_exogenas.md` | Documento de **diseño** del auditor (muy técnico) | ℹ️ Referencia |
| 9 | `requirements.txt` (+4 líneas) | Añade `openpyxl>=3.1,<4.0` | ✅ Dependencia |
| 10 | `EGM.md` (raíz + 8 subcarpetas de `src/`) y `2026-11-30_DRIFT_REPORT.md` | Fichas de documentación generadas por el plugin *Elephant–Goldfish* (describen el código de Fases 1-5 y verifican que el texto coincida con el código) | ℹ️ Documentación, **no afecta la ejecución** |

**Verificación:** `main.py` y los archivos de las Fases 1 a 5 **no fueron modificados**. La suite completa de pruebas pasa (ver sección 9).

---

## 3. Los 3 archivos de datos, explicados uno por uno

| | **A. Población** | **B. Precios (IPC)** | **C. Empleo registrado** |
|---|---|---|---|
| **Archivo** | `Tabulado_cantonal_2010-2035_rev2024.xlsx` | `BCEData-4.2.1-202611302213.xlsx` | `Indicadores Laborales_Empleo_05_2026.xlsx` |
| **Institución** | INEC | Banco Central del Ecuador (BCE) | INEC (a partir de registros del IESS) |
| **¿Qué mide?** | Habitantes estimados/proyectados | Índice de Precios al Consumidor (inflación) | Trabajadores afiliados a la seguridad social (REESS) |
| **Frecuencia** | **Anual** | **Mensual** | **Mensual** |
| **Cobertura real** | 2010 → 2035 (los años recientes son *proyecciones*) | Ene 2006 → Oct 2026 (250 meses) | Ene 2009 → May 2026 (209 meses) |
| **Nivel territorial** | **Cantón** y provincia (24 hojas, una por provincia) | **Nacional** (sin territorio) | **Provincia** (hoja `1_1_8`) y por actividad económica |
| **Pestañas** | 25 (Índice + 24 provincias) | 1 (`Cuadro`) | 70 (Índice, Definiciones y 68 cuadros) |
| **Llave para unirlo con homicidios** | Por **nombre** de provincia/cantón (no trae código) | Solo por **mes** | Por **código de provincia** `01`…`24` + mes |
| **¿Para qué sirve en la tesis?** | Calcular **tasas por 100,000 habitantes** y comparar territorios de forma justa | Variable macroeconómica (costo de vida) | Variable laboral (empleo formal) |

### 3.1 Cómo se ve cada Excel por dentro

**A. Población** — una hoja por provincia. La fila de la provincia va primero y luego sus cantones; los años van en columnas:

| (fila) | 2010 | 2011 | … | 2035 |
|---|---:|---:|---|---:|
| Guayas | 3,757,390 | 3,838,066 | … | 5,223,660 |
| Guayaquil | 2,417,957 | 2,466,082 | … | 3,218,450 |
| Alfredo Baquerizo… | 25,729 | 25,983 | … | 27,587 |

Galápagos también viene en este archivo (San Cristóbal, Isabela, Santa Cruz).

**B. IPC (BCE)** — una sola hoja con **4 bloques** apilados; cada bloque tiene 14 series (Índice General + 13 divisiones de gasto: alimentos, transporte, salud, etc.):

1. Índice (nivel del IPC)
2. Variación **mensual**
3. Variación **anual**
4. Variación **acumulada**

Los meses van en columnas (`Ene 2006`, `Feb 2006`, …).

**C. Empleo (IESS/REESS)** — 68 cuadros distintos. Para este proyecto, el más útil es el **`1_1_8`: empleo registrado por provincia**, con meses en columnas (`ene.-09`, `feb.-09`, …):

| Código | Provincia | ene.-09 | … | may.-26 |
|---|---|---:|---|---:|
| 01 | Azuay | 88,037 | … | 170,236 |
| 09 | Guayas | … | … | 884,908 |
| 90 | Zonas no delimitadas | … | … | … |

Al final de esa hoja hay **filas que no son provincias** (categorías `Z0…Z4`, "Total empleo registrado", "Total afiliados IESS") que habrá que descartar.

---

## 4. ¿Cómo funciona el auditor? (arquitectura simple)

### 4.1 Qué entra y qué sale

| | Detalle |
|---|---|
| **ENTRA** | Una carpeta con Excel (por defecto `data/raw/variables_adicionales/`) + la tabla de atributos del shapefile `nxcantones.shp` (para saber cuáles son las 24 provincias y 221 cantones oficiales) |
| **SALE** | 1) El reporte `reports/eda/auditoria_exogenas_raw.md` · 2) Un resumen corto en la consola · 3) Un código de salida: `0` todo bien, `1` error fatal (carpeta no existe), `2` hubo archivos dañados o demasiado grandes |
| **NO HACE** | No modifica ningún Excel, no crea tablas de datos, no toca Fases 1-5 |

### 4.2 Las 4 etapas

```mermaid
flowchart TD
    S0["Etapa 0 · Preparación<br/>Carga el catálogo oficial INEC<br/>(24 provincias · 221 cantones)"] --> S1
    S1["Etapa 1 · Lectura de cada Excel<br/>a) Sonda rápida del .zip: tamaño, celdas combinadas<br/>b) Lectura fila por fila de cada pestaña"] --> S2
    S2["Etapa 2 · Consolidación<br/>Convierte los conteos en 'banderas' de alerta<br/>(función pura: no lee ni escribe archivos)"] --> S3
    S3["Etapa 3 · Salida<br/>Escribe el reporte .md y el resumen en consola"]
```

**¿Por qué así, separado en etapas?** Para que cada pieza haga *una sola cosa*, sea fácil de probar y se pueda reutilizar. Por ejemplo, la Etapa 2 no toca archivos, así que se prueba con datos inventados.

### 4.3 ¿Por qué hace cada cosa? (las decisiones de diseño)

| Decisión | Razón en palabras simples |
|---|---|
| **Solo lectura** | No arriesgar los datos oficiales originales (y en Windows, no bloquear un archivo abierto en Excel). |
| **Revisar el `.xlsx` como si fuera un `.zip`** | Un `.xlsx` es en realidad un zip de XML. Mirar su tamaño *antes* de abrirlo evita que un archivo gigante llene la memoria (laptops de 8 GB). |
| **Leer "en streaming" (fila por fila)** | El archivo de empleo pesa 11.7 MB comprimido y **66 MB descomprimido**; así no se carga todo a RAM. |
| **Reportar hechos, no "adivinar"** | El auditor cuenta y muestra evidencia (`fila, columna, valor`), pero **no decide** "esto es mensual". Las decisiones las toma una persona al leer el reporte. |
| **Comparar con el shapefile oficial** | Para saber si una hoja habla de provincias/cantones reales del INEC. |
| **Aislar errores** | Si una pestaña falla, el resto se sigue auditando. |

---

## 5. Las funciones, explicadas

Todas están en [`src/eda_espaciotemporal/auditar_exogenas.py`](../src/eda_espaciotemporal/auditar_exogenas.py).

### 5.1 Las "cajas de datos" (dataclasses)

Son contenedores inmutables (no se pueden modificar una vez creados) que van pasando información de una etapa a otra.

| Caja | Contiene | Analogía |
|---|---|---|
| `CatalogoTerritorialINEC` | 24 provincias, 221 cantones (218 continentales + 3 de Galápagos), 3 antiguas Zonas No Delimitadas | La "lista oficial" contra la que se compara |
| `EvidenciaCelda` | `(fila, columna, valor_literal)` | Una "prueba": *"encontré esto en la celda D12"* |
| `FilaPreview` | Una fila de vista previa | Una foto de una fila |
| `MetadatosXmlHoja` | Cuántas celdas combinadas y fórmulas sin valor hay | Datos "de rayos X" de la pestaña |
| `AcumuladorPistasHoja` | Conteos que se van sumando mientras se lee (años, meses, provincias…) | La libreta donde se anota |
| `SheetAudit` | Resultado final **de una pestaña** | Ficha de una pestaña |
| `FileAudit` | Resultado final **de un archivo** (con sus fichas de pestañas) | Ficha de un archivo |
| `AuditReport` | Resultado **de toda la carpeta** | El informe completo |

### 5.2 Etapa 0 — Catálogo territorial

| Función | Qué hace | Por qué |
|---|---|---|
| `cargar_catalogo_territorial_inec()` | Lee **solo la tabla de atributos** del shapefile (sin los polígonos pesados) y arma el catálogo oficial. Arregla la `Ð` dañada (`RUMIÐAHUI` → `RUMINAHUI`), separa Galápagos y las 3 ex-ZND. Si el shapefile falla, el auditor sigue sin el cruce territorial. | Es rápido (no carga 17 MB de geometría) y reutiliza la misma lógica de nombres de la Fase 4. |
| `_reparar_y_normalizar_texto_shp()` | Aplica la corrección `Ð→N` y luego pasa el texto a MAYÚSCULAS sin tildes. | Que `Bolívar` del Excel y `BOLIVAR` del shapefile se reconozcan como iguales. |

### 5.3 Etapa 1 — Lectura

| Función | Qué hace | Por qué |
|---|---|---|
| `inspeccionar_zip_ooxml()` | Abre el `.xlsx` como zip y mide: tamaño comprimido, tamaño descomprimido, tamaño de textos compartidos; cuenta **celdas combinadas** y **fórmulas sin valor guardado**. Si es descomunal (XML > 300 MB), lo salta. | Protege la memoria y detecta trampas que `openpyxl` no ve en modo lectura. |
| `_normalizar_destino_ooxml()`, `_mapear_hojas_xml()`, `_escanear_xml_hoja()` | Ayudantes: encuentran qué archivo XML corresponde a cada pestaña y lo recorren sin cargarlo entero. | Detalle interno del zip. |
| `extraer_y_analizar_hoja()` | Recorre una pestaña **fila por fila**: guarda las **15 primeras** y **5 últimas** filas no vacías (columnas `A..L`) para la vista previa, y a la vez va contando años, meses, trimestres, provincias, cantones y códigos. Tiene topes de seguridad (100,000 filas / 500 filas vacías seguidas). | Una sola pasada por la hoja: rápido y con memoria acotada. |
| `_observar_celda_temporal()` | La "lupa" para fechas: reconoce `2023`, `2023-01`, `ene-2023`, `2023T1`, `I-2024`, etc., y registra el año y el periodo. | Saber qué años y qué frecuencia cubre la hoja. |
| `_observar_fila_en_acumulador()` | La "lupa" para territorio: busca nombres de provincias/cantones y códigos DPA en las columnas `A..F`. Ignora pies de página (`FUENTE:`, `NOTA:`…). | Evitar falsos positivos (p. ej. "Quito" en una nota al pie). |
| `_agregar_evidencia()` | Guarda hasta 5–8 ejemplos literales por hallazgo. | Que cada afirmación del reporte se pueda comprobar. |
| `auditar_archivo()` | Orquesta **un archivo**: decide si es `.xlsx` / `.xls` / otro, abre el libro, audita cada pestaña, y aísla errores. | Un archivo malo no detiene a los demás. |
| `ejecutar_auditoria()` | Orquesta **la carpeta**: ordena los archivos, ignora temporales de Office (`~$*`), cuenta no-Excel y devuelve el `AuditReport`. **No imprime nada.** | Así se puede probar sin ruido de consola. |

### 5.4 Etapa 2 — Consolidación

| Función | Qué hace | Por qué |
|---|---|---|
| `consolidar_pistas_hoja()` | **Función pura** (sin leer ni escribir archivos): toma los conteos y construye la ficha `SheetAudit` con las **banderas** de alerta. | Es lo más fácil de probar y de cambiar sin riesgo. |

### 5.5 Etapa 3 — Salida y línea de comandos

| Función | Qué hace |
|---|---|
| `renderizar_markdown()` | Arma el texto del reporte: portada, **tabla de triaje** (una línea por pestaña) y una ficha desplegable (`<details>`) por pestaña con su vista previa. |
| `escribir_reporte_markdown()` | Guarda el reporte en disco (UTF-8). Crea `reports/eda/` si no existe. |
| `renderizar_resumen_consola()` | Resumen corto en pantalla. |
| `sanitizar_celda_markdown()`, `_sanitizar_etiqueta()`, `_renderizar_tabla_preview()`, `_formatear_*()` | Limpian el texto para que el contenido del Excel no rompa el formato del reporte (escapan `\|`, `<`, saltos de línea; recortan a 70 caracteres). |
| `construir_parser_cli()` y `main()` | Definen las opciones del comando (`--input-dir`, `--output`, `--glob`) y los códigos de salida `0/1/2`. |

---

## 6. Cómo leer el reporte (guía de banderas)

El reporte tiene una **tabla de triaje** al inicio. Las banderas que verás más seguido:

| Bandera | Significa | ¿Es grave? |
|---|---|---|
| `MERGED_CELLS_IN_HEAD` | Hay celdas combinadas en los encabezados (títulos que ocupan varias columnas). | ⚠️ Hay que saltar esas filas al leer. |
| `YEARS_MISSING_2010_2023` / `YEAR_2024_MISSING` | No se detectaron todos los años 2010–2023 / el 2024 en esa hoja. | ⚠️ Ver nota en la sección 7: a veces es una **falsa alarma**. |
| `MIXED_CADENCE` | Años con distinta cantidad de periodos (p. ej. años parciales). | ℹ️ Revisar bordes de la serie. |
| `DPA_LEADING_ZERO_LOST` | Un código como `0101` aparece como `101` (Excel borró el cero). | ⚠️ Hay que rellenar con ceros al unir. |
| `HOMONYM_PROV_CANTON` | Existe un cantón que se llama igual que su provincia. | ⚠️ Riesgo de unir mal. |
| `MULTI_PROVINCE_CANTON` | Un nombre de cantón existe en varias provincias (p. ej. **Bolívar**, **Olmedo**). | ⚠️ Unir por nombre solo es ambiguo. |
| `SUBSET_CANTONAL_3_10` | Solo aparecen 3 a 10 cantones (hoja de una provincia, no del país). | ℹ️ Normal en el archivo de población. |
| `FORMULA_NO_CACHE` | Fórmulas sin resultado guardado (se leerían como vacío). | ⚠️ Pedir que se guarde el archivo con valores. |
| `HIDDEN_SHEET`, `CHARTSHEET` | Pestaña oculta / hoja que solo tiene un gráfico. | ℹ️ Informativo. |

Los **estados de archivo**: `OK`, `READ_ERROR` (no se pudo leer), `SKIPPED_TOO_LARGE` (demasiado grande), `UNSUPPORTED_XLS` (formato antiguo `.xls`), `UNSUPPORTED_FORMAT` (otro formato).

---

## 7. Qué se descubrió (hallazgos) — y dos cosas a corregir

### 7.1 Hallazgos útiles

1. **Los 3 archivos se leen bien**: sin errores, sin hojas dañadas.
2. **Población (A)** cubre **todo 2010–2035** en las 24 provincias → sirve para calcular tasas por 100,000 en todo el periodo de estudio (2010–2023 y 2010–2024).
3. **IPC (B)** es **mensual y nacional**: encaja directo con las series mensuales de homicidios.
4. **Empleo (C)** tiene la hoja `1_1_8` **por provincia y mensual**, con **código de provincia** (`01`…`24`) → es la mejor opción de unión directa.
5. **Ojo con los números del IPC:** vienen con **coma decimal** (`60,3198…`), o sea como **texto**. Habrá que convertirlos antes de usarlos.
6. **Ojo con la población:** no trae códigos DPA, solo **nombres**; hay nombres repetidos entre provincias (Bolívar, Olmedo…) → hay que unir usando *provincia + cantón* y la hoja de cada provincia.
7. **Galápagos** viene incluido en el archivo de población y en el de empleo (código `20`). Recordar que en este proyecto Galápagos se maneja en un **flujo aparte**.

### 7.2 Dos cosas que conviene corregir o tener presentes

> [!WARNING]
> **1. Falsas alarmas de años en el archivo de empleo.** El reporte marca `YEARS_MISSING_2010_2023` en muchas pestañas de empleo, pero la cobertura **real** es **ene-2009 → may-2026**. El motivo: sus encabezados usan años de 2 dígitos (`ene.-09`) y el auditor solo reconoce años de 4 dígitos. **No significa que falten datos.** (Verificado leyendo directamente la hoja `1_1_8`: 209 meses).
>
> **2. Error de nombre en el documento de diseño.** `docs/designs/auditar_exogenas.md` describe el archivo de empleo como **ENEMDU** (encuesta) con "5 ciudades". En realidad es el **REESS** (*Registro Estadístico de Empleo en la Seguridad Social*): un **registro administrativo del IESS**, no una encuesta, y cubre **todas las provincias**. La definición está en la pestaña `Definiciones` del propio archivo. Conviene corregir ese texto para no confundir a futuros lectores.

### 7.3 ¿Cuánto del reporte importa realmente?

El reporte tiene **96 pestañas** y 4,740 líneas, pero para el proyecto solo se necesitan **~3 a 6**:

| Archivo | Pestañas útiles | Para qué |
|---|---|---|
| Población | Las **24 hojas** de provincias | Población por cantón y año |
| IPC (BCE) | `Cuadro` (bloque Índice General y/o variación anual) | Inflación mensual |
| Empleo (REESS) | `1_1_8` (por provincia) y, opcional, `2_0_1` (por sexo) | Empleo registrado mensual |

El resto (por rama de actividad CIIU, salarios, masa salarial, nacionalidad…) queda **fuera de alcance por ahora**.

---

## 8. El siguiente paso: ¿qué debería producirse? (propuesta)

Esto **todavía no está implementado**. Es lo que sigue después de esta auditoría (Fase 6 → entrada a la Fase 7). Propuesta de *contrato* (entra / sale):

```mermaid
flowchart LR
    A["Población .xlsx<br/>(24 hojas)"] --> P1["parser población"] --> T1["exog_poblacion<br/>(anual · cantón/provincia)"]
    B["IPC .xlsx<br/>(1 hoja)"] --> P2["parser IPC"] --> T2["exog_ipc<br/>(mensual · nacional)"]
    C["Empleo .xlsx<br/>(hoja 1_1_8)"] --> P3["parser empleo"] --> T3["exog_empleo<br/>(mensual · provincia)"]
    H["homi_final.parquet<br/>(38,565)"] --> M["Panel mes × provincia<br/>(homicidios + exógenas con rezago)"]
    T1 --> M
    T2 --> M
    T3 --> M
```

| Tabla de salida (propuesta) | Columnas mínimas | Llave de unión | Regla importante |
|---|---|---|---|
| `exog_poblacion` | `provincia_dpa`, `canton_dpa`, `anio`, `poblacion`, `es_proyeccion` | Año + código DPA | Convertir nombres → códigos DPA con el shapefile (resolver homónimos). Sirve para **tasa por 100,000 = homicidios / población × 100,000**. |
| `exog_ipc` | `fecha_mes`, `ipc_general`, `var_mensual`, `var_anual` | Mes | Convertir coma decimal → punto; pasar `Ene 2006` → fecha. |
| `exog_empleo` | `provincia_dpa`, `fecha_mes`, `empleo_registrado` | Mes + código provincia | Descartar filas de totales/categorías `Z0…Z4`; convertir `ene.-09` → fecha. |

**Reglas de oro para no hacer trampa (sin *data leakage*):**

1. **Rezago:** para predecir el mes *t* solo se pueden usar exógenas hasta el mes *t-1* (el IPC y el empleo se publican con retraso).
2. **Población anual → mensual:** asignar el valor del año (no inventar valores futuros).
3. **Galápagos aparte:** no mezclarlo con el panel continental.
4. **Corte temporal:** respetar `ANIO_TEST` (2023 del Plan o 2024 ampliado).

---

## 9. Cómo ejecutarlo y comprobar que funciona

```powershell
# 1) Generar (o regenerar) el reporte de auditoría
python -m src.eda_espaciotemporal.auditar_exogenas

# 2) Auditar otra carpeta o filtrar archivos
python -m src.eda_espaciotemporal.auditar_exogenas --input-dir data/external --output reports/eda/otro.md
python -m src.eda_espaciotemporal.auditar_exogenas --glob "*Empleo*.xlsx"

# 3) Pruebas del auditor (8) y de todo el proyecto
python -m pytest tests/test_auditar_exogenas.py -v
python -m pytest tests/ -q
```

**Qué cubren las 8 pruebas** (con Excel inventados, sin depender de los archivos reales):

| # | Qué comprueban |
|---|---|
| 1 | El catálogo real del shapefile tiene la cantidad correcta (24 provincias, 221 cantones, 3 ex-ZND). |
| 2 | Encabezados desplazados, celdas especiales y que no se dupliquen filas en hojas cortas. |
| 3 | Hojas con dimensión rota o sin dimensión declarada. |
| 4 | Celdas combinadas y fórmulas con/sin valor guardado. |
| 5 | Hoja de gráfico y hoja oculta. |
| 6 | Carpeta mixta: `.xls`, archivos temporales `~$`, filtro `--glob`, topes de tamaño y códigos de salida. |
| 7 | Filas muy largas, columnas `A..F` y topes de escaneo. |
| 8 | Geografía, cadencia, sanitización de HTML y funcionamiento **sin shapefile**. |

**Resultado verificado hoy:** `8 passed` para el auditor y **`132 passed`** en toda la suite (124 de las Fases 1-5 + 8 del auditor).

---

## 10. Glosario rápido

| Término | Significado simple |
|---|---|
| **Variable exógena** | Dato que viene de *fuera* del conjunto de homicidios y que puede ayudar a explicarlos (población, inflación, empleo). |
| **IPC** | Índice de Precios al Consumidor: mide cuánto suben los precios (inflación). |
| **REESS / IESS** | Registro de empleo de la seguridad social: cuenta trabajadores afiliados. |
| **DPA** | División Político-Administrativa: los códigos oficiales de provincia (2 dígitos) y cantón (4 dígitos). |
| **ex-ZND** | Antiguas *Zonas No Delimitadas* (código 90): Las Golondrinas, Manga del Cura, El Piedrero. |
| **Parser** | Programa que "traduce" un Excel desordenado a una tabla limpia. |
| **Streaming** | Leer un archivo poco a poco en vez de cargarlo completo en memoria. |
| **Triaje** | Primera revisión rápida para decidir qué merece atención. |
| **Data leakage (fuga de información)** | Usar sin querer datos del futuro al predecir; invalida los resultados. |
| **Rezago (lag)** | Usar el valor de un periodo anterior (mes *t-1*) como variable. |
| **EGM / Elephant–Goldfish** | Plugin que genera las fichas `EGM.md` de documentación y verifica que coincidan con el código. |
