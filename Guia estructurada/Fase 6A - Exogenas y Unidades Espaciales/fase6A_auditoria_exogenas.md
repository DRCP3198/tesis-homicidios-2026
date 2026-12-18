# 🔎 Fase 6A.1 — Auditoría de Solo Lectura de Variables Exógenas (`auditar_exogenas.py`)

> [!IMPORTANT]
> **Propósito de esta guía:** Explicar en lenguaje claro, ordenado y sin pérdida de rigor técnico **qué archivos exógenos oficiales se incorporaron tras la Fase 5, cómo los inspecciona el auditor automático en modo solo lectura y qué hallazgos dejó listos** para construir los *parsers* de la Fase 6A.2 y la Fase 6B.
>
> **Regla de aislamiento:** Este módulo **nunca modifica** los archivos originales en `data/raw/` ni toca el código, los datos ni las `124` pruebas verificadas de las Fases 1 a 5.

---

## 1. ¿Por qué existe este paso antes de analizar o modelar?

Al cerrar la Fase 5 obtuvimos una base depurada y georreferenciada de homicidios continentales ([`homi_final.parquet`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/data/processed/homi_final.parquet), `38,565` eventos, `2010–2024`) y su referencia separada de Galápagos ([`homi_galapagos_referencia.parquet`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/data/processed/homi_galapagos_referencia.parquet), `2` eventos).

Para cumplir el **Objetivo Específico 1 (OE1)** y el **Objetivo Específico 2 (OE2)** del Plan de Tesis necesitamos cruzar los homicidios con **variables exógenas oficiales** (población cantonal para calcular tasas por 100,000 habitantes, inflación/IPC y empleo formal). Sin embargo, los libros `.xlsx` del **INEC** y del **Banco Central del Ecuador (BCE)** vienen diseñados para lectura humana, no para programación directa: traen portadas, índices, notas al pie, celdas combinadas, encabezados desplazados y hasta **96 pestañas** en total.

En vez de abrir cada libro a mano en Excel (lento, propenso a errores y con riesgo de bloquear o alterar archivos en Windows), se construyó una herramienta de diagnóstico reproducible: [`src/eda_espaciotemporal/auditar_exogenas.py`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/auditar_exogenas.py). Su único trabajo es **radiografiar los Excel sin tocarlos** y entregar un mapa factual navegable en [`reports/eda/auditoria_exogenas_raw.md`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/reports/eda/auditoria_exogenas_raw.md).

---

## 2. Los 3 archivos oficiales auditados (`data/raw/variables_adicionales/`)

| ID | Archivo `.xlsx` | Institución | Qué mide realmente | Peso (ZIP / XML) | Pestañas | Frecuencia y cobertura real | Nivel territorial y llave de cruce |
|---|---|---|---|---:|---:|---|---|
| **F01** | `BCEData-4.2.1-202611302213.xlsx` | **BCE** | Índice de Precios al Consumidor (**IPC**) — 4 bloques apilados (nivel, variación mensual, anual y acumulada) | `0.90 MB` / `0.99 MB` | `1` (`Cuadro`) | **Mensual** (`Ene 2006 → Oct 2026`, `250` meses) | **Nacional** (cruce por mes; ojo: números vienen con **coma decimal como texto**) |
| **F02** | `Indicadores Laborales_Empleo_05_2026.xlsx` | **INEC** (fuente **IESS**) | **REESS** (*Registro Estadístico de Empleo en la Seguridad Social*): trabajadores afiliados registrados | `11.74 MB` / `66.19 MB` | `70` (`Índice`, `Definiciones` y `68` cuadros) | **Mensual** (`ene.-09 → may.-26`, `209` meses) | **Provincial** en hoja `1_1_8` (`24/24` provincias con código `01`–`24` + filas finales `Z0…Z4` / totales a descartar) |
| **F03** | `Tabulado_cantonal_2010-2035_rev2024.xlsx` | **INEC** | Estimaciones (`2010–2022`) y proyecciones (`2023–2035`) oficiales de **población cantonal** al 30 de junio | `0.43 MB` / `0.71 MB` | `25` (`Indice` + `24` provincias) | **Anual** (`2010–2035`, `26` años completos) | **Cantonal y provincial** por **nombre** (sin código DPA en el Excel; incluye Galápagos y ya fue procesado en la **Fase 6A.2**) |

> [!NOTE]
> **Aclaración importante sobre `F02` (REESS vs. ENEMDU):** Aunque el diseño técnico previo menciona la encuesta *ENEMDU* ("5 ciudades") como ejemplo de libros laborales, la auditoría real de la pestaña [`Definiciones` (`F02.S02`)](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/reports/eda/auditoria_exogenas_raw.md#L321-L358) y del cuadro [`1_1_8` (`F02.S10`)](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/reports/eda/auditoria_exogenas_raw.md#L712-L749) confirmó que el archivo descargado corresponde al **REESS** (*Registro Estadístico de Empleo en la Seguridad Social*, registro administrativo del IESS) con cobertura de las **24 provincias**.

---

## 3. Cómo funciona por dentro (Arquitectura en 4 etapas)

```mermaid
flowchart TD
    SHP["nxcantones.shp\n(solo tabla .dbf, sin polígonos)"] --> E0["Etapa 0 · Catálogo INEC\ncargar_catalogo_territorial_inec()\n24 prov · 221 cantones · 3 ex-ZND"]
    DIR["data/raw/variables_adicionales/\n(3 libros .xlsx)"] --> E1A["Etapa 1a · Descubrimiento ordenado\nejecutar_auditoria() + auditar_archivo()\nFiltra ~$*, .xls, .ods y otros"]
    E1A --> E1B["Etapa 1b · Sonda ZIP / OOXML\ninspeccionar_zip_ooxml()\nMide MB XML, celdas combinadas y fórmulas sin caché"]
    E1B --> E1C["Etapa 1c · Streaming openpyxl\nextraer_y_analizar_hoja()\nHead 15 + Tail 5 (A..L) + conteo años/meses/territorio"]
    E0 --> E1C
    E1C --> E2["Etapa 2 · Consolidación pura (sin I/O)\nconsolidar_pistas_hoja()\nAsigna banderas factuales y evidencias (fila, col, valor)"]
    E2 --> E3A["Etapa 3a · Reporte Markdown\nreports/eda/auditoria_exogenas_raw.md\nTabla de triaje + fichas <details>"]
    E2 --> E3B["Etapa 3b · Resumen Consola\nTabla ASCII segura (<=110 cols)\nCódigos de salida 0 / 1 / 2"]

    style E0 fill:#e3f2fd
    style E1B fill:#fff9c4
    style E1C fill:#ffe0b2
    style E2 fill:#e8f5e9
    style E3A fill:#f3e5f5
```

### ¿Por qué se diseñó así? (Decisiones técnicas en palabras simples)

1. **Inspeccionar el `.xlsx` como un `.zip` antes de abrirlo (`Etapa 1b`):** Un `.xlsx` moderno es un contenedor ZIP con archivos XML por dentro. El archivo de empleo (`F02`) pesa `11.74 MB` comprimido pero se expande a **`66.19 MB` de XML**. Revisar `ZipFile.infolist()` antes de abrir `openpyxl` protege laptops de 8 GB RAM (bloqueando automáticamente libros que superen `300 MB` de XML o `100 MB` en `sharedStrings.xml`) y además detecta **celdas combinadas** (`<mergeCell>`) y **fórmulas sin valor guardado** (`<f>` sin `<v>`), que `openpyxl(read_only=True)` por sí solo no reporta.
2. **Lectura en *streaming* fila por fila (`Etapa 1c`):** Se abre con `read_only=True, data_only=True` y cierre garantizado (`try ... finally: wb.close()`). Se usa una cola acotada `deque(maxlen=5)` para retener solo las últimas 5 filas no vacías sin guardar miles de filas intermedias en memoria, con topes de seguridad (`100,000` filas máximas y `500` filas vacías seguidas).
3. **Solo hechos verificables, sin "adivinar" (`Etapa 2`):** En vez de inventar etiquetas opacas, `consolidar_pistas_hoja()` es una función pura que cuenta hechos concretos y guarda muestras literales `(fila, col, valor_literal)` para que cualquier persona del equipo pueda comprobar el dato directo en Excel.
4. **Catálogo territorial sin cargar geometrías pesadas (`Etapa 0`):** Lee `nxcantones.shp` con `ignore_geometry=True` (evita cargar `17.25 MB` de polígonos), corrige el carácter corrupto `Ð → N` antes de `normalizar_texto()`, y separa limpiamente `24` provincias (`23` continentales + Galápagos), `221` códigos DPA cantonales (`219` nombres únicos por los homónimos multiprovinciales `BOLIVAR` y `OLMEDO`) y `3` ex-ZND (`9001`, `9003`, `9004`).

---

## 4. Bloques y funciones clave en [`auditar_exogenas.py`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/auditar_exogenas.py)

### 4.1 Contenedores de datos (`@dataclass`)

| Clase | Rol | Qué guarda |
|---|---|---|
| `CatalogoTerritorialINEC` | Lista oficial de referencia (`frozen=True`) | `24` provincias, `221` códigos DPA cantón, `3` cantones de Galápagos, `3` ex-ZND, homónimos provincia/cantón y cantones multiprovincia |
| `EvidenciaCelda` | Prueba puntual (`frozen=True`) | `(fila, columna, valor_literal, categoria)` de cada hallazgo |
| `FilaPreview` | Foto acotada de una fila (`frozen=True`) | Número real de fila Excel, valores de columnas `A..L` y cantidad de columnas omitidas |
| `MetadatosXmlHoja` | Rayos X XML (`frozen=True`) | Total de celdas combinadas, muestra en filas `1..15` y conteo de fórmulas sin valor cacheado |
| `AcumuladorPistasHoja` | Libreta temporal mutable | Conjuntos acotados que se llenan durante la única pasada por la hoja |
| `SheetAudit` / `FileAudit` / `AuditReport` | Jerarquía inmutable del informe | Ficha por pestaña → ficha por archivo → reporte completo de toda la carpeta |

### 4.2 Funciones principales por etapa

| Etapa | Funciones | Responsabilidad |
|---|---|---|
| **Etapa 0** | `cargar_catalogo_territorial_inec()`, `_reparar_y_normalizar_texto_shp()` | Construye el catálogo DPA oficial desde el `.dbf` del shapefile (con degradación segura `disponible=False` si faltara el archivo) |
| **Etapa 1a** | `ejecutar_auditoria()`, `auditar_archivo()` | Recorrido determinista (`rglob`, `sorted`), soporte `--glob`, conteo/omisión de temporales `~$*`, clasificación de `.xls`/otros y aislamiento de errores por archivo o pestaña |
| **Etapa 1b** | `inspeccionar_zip_ooxml()`, `_mapear_hojas_xml()`, `_escanear_xml_hoja()`, `_normalizar_destino_ooxml()` | Mide tamaño XML/`sharedStrings.xml` y recorre cada `xl/worksheets/*.xml` con `ET.iterparse` en streaming |
| **Etapa 1c** | `extraer_y_analizar_hoja()`, `_observar_celda_temporal()`, `_observar_fila_en_acumulador()`, `_agregar_evidencia()` | Separa `Chartsheet`, ejecuta `ws.reset_dimensions()`, captura Head 15 + Tail 5 (`A..L`) y acumula señales de años, periodicidad y territorio excluyendo pies de página (`FUENTE:`, `NOTA:`, etc.) |
| **Etapa 2** | `consolidar_pistas_hoja()` | Función pura sin I/O que construye `SheetAudit` y asigna el vocabulario cerrado de banderas (`AlertFlag`) |
| **Etapa 3 + CLI** | `renderizar_markdown()`, `escribir_reporte_markdown()`, `renderizar_resumen_consola()`, `sanitizar_celda_markdown()`, `construir_parser_cli()`, `main()` | Genera [`reports/eda/auditoria_exogenas_raw.md`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/reports/eda/auditoria_exogenas_raw.md) (con `html.escape`, anclas `#f01-s01` y `<details>`), imprime tabla ASCII segura para Windows y devuelve código `0`, `1` o `2` |

---

## 5. Hallazgos clave de la auditoría y estado hacia el siguiente paso

- **Resultado global verificado:** `3/3` archivos en estado `OK` (`0` errores de lectura, `0` fórmulas sin caché en los cuadros útiles, `96` pestañas inspeccionadas en total).
- **Pestañas realmente útiles para la tesis (de las 96 inspeccionadas):**
  1. **Población (`F03`, 24 hojas provinciales `F03.S02`–`F03.S25`):** cobertura completa `2010–2035` → **✅ Ya procesada y verificada en la Fase 6A.2** ([`fase6A_unidades_espaciales.md`](./fase6A_unidades_espaciales.md)).
  2. **IPC (`F01`, hoja `Cuadro`):** serie nacional mensual `Ene 2006 → Oct 2026`; al parsearla habrá que separar sus 4 bloques y convertir comas decimales (`60,3198`) a punto decimal → **Pendiente de parser dedicado (siguiente bloque de exógenas / Fase 6B–7)**.
  3. **Empleo REESS (`F02`, hoja `1_1_8` por provincia y opcional `2_0_1` por sexo):** serie mensual `ene.-09 → may.-26` con código de provincia `01`–`24`; al parsearla habrá que descartar las filas finales no provinciales (`Z0…Z4` y totales) y convertir encabezados `ene.-09` a fecha → **Pendiente de parser dedicado (siguiente bloque de exógenas / Fase 6B–7)**.
- **Nota sobre falsa alarma conservadora en `F02`:** El reporte marca `YEARS_MISSING_2010_2023` en varias hojas del REESS porque sus encabezados usan años de 2 dígitos (`ene.-09`) y el auditor exige intencionalmente 4 dígitos (`2000–2035`) para evitar falsos positivos numéricos. Verificando directamente la hoja `1_1_8`, los `209` meses (`ene-2009` a `may-2026`) están completos.

---

## 6. Pruebas automatizadas y comandos

- **Suite aislada:** [`tests/test_auditar_exogenas.py`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/tests/test_auditar_exogenas.py) — **8 pruebas aprobadas** usando Excels sintéticos en `tmp_path` y catálogo en memoria (más 1 lectura del shapefile real para validar `24` provincias, `221` cantones y `3` ex-ZND): cubre encabezados desplazados/`0`/`False`/`\xa0`, `<dimension>` rota/ausente, `mergeCells` + fórmulas con/sin `<v>`, `Chartsheet` + hoja oculta, carpeta mixta (`.xls`/`.ods`/`.csv`/`~$*`/corrupto/`--glob`/topes MB), filas largas/truncamiento y señales territoriales/cadencia/escape HTML/fallback sin shapefile.
- **Documentación técnica de referencia:** [`docs/auditoria_variables_exogenas.md`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/docs/auditoria_variables_exogenas.md) y [`docs/designs/auditar_exogenas.md`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/docs/designs/auditar_exogenas.md).

```powershell
# Ejecutar el auditor sobre data/raw/variables_adicionales/
.\.venv\Scripts\python.exe -m src.eda_espaciotemporal.auditar_exogenas

# Auditar una carpeta externa o filtrar por patrón
.\.venv\Scripts\python.exe -m src.eda_espaciotemporal.auditar_exogenas --glob "*Empleo*.xlsx"

# Correr las 8 pruebas unitarias del auditor
.\.venv\Scripts\pytest.exe tests/test_auditar_exogenas.py -v
```
