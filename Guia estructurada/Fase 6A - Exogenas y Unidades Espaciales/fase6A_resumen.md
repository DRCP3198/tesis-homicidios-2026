# ✅ FASE 6A — Auditoría de Fuentes Exógenas, Unidades Espaciales, Población y Tasas Base

> [!IMPORTANT]
> **¿Por qué existe la Fase 6A antes de la Fase 6B?**
> Antes de ejecutar el análisis exploratorio formal (malla H3, KDE, K de Ripley, Getis-Ord $G_i^*$, I de Moran/LISA y series temporales de la **Fase 6B**), incorporamos **3 libros Excel oficiales** (INEC y BCE) en `data/raw/variables_adicionales/`. Para trabajar sin errores ni supuestos ocultos dividimos esta preparación en dos bloques reproducibles que **no modifican ni un solo archivo de las Fases 1 a 5**:
> - **Subfase 6A.1 — Auditoría de solo lectura ([`fase6A_auditoria_exogenas.md`](./fase6A_auditoria_exogenas.md)):** radiografía factual de los 3 libros Excel (`96` pestañas) antes de escribir ningún *parser*.
> - **Subfase 6A.2 — Unidades espaciales, población y tasas ([`fase6A_unidades_espaciales.md`](./fase6A_unidades_espaciales.md)):** construcción y validación estricta de la población cantonal `2010–2035`, la capa continental continua de `218` cantones en `EPSG:32717` y los paneles balanceados de tasas anuales y mensuales `2010–2024`.

---

## 1. Resumen Ejecutivo y Matriz de Invariantes Verificados (Datos Reales)

| Componente / Invariante | Estado | Resultado verificado |
|---|---|---|
| **6A.1 Auditoría de libros Excel (`auditar_exogenas.py`)** | ✅ `PASS` | `3/3` archivos en estado `OK` (`96` pestañas inspeccionadas, `0` errores, `0` temporales `~$*`) |
| **Población cantonal INEC (`221 × 26`)** | ✅ `PASS` | **5,746 filas** exactas (`2010–2022` `estimacion`, `2023–2035` `proyeccion`, incluye Galápagos con bandera `es_galapagos`) |
| **Cuadre aritmético Excel (fila 15 vs. suma cantones)** | ✅ `PASS` | **0 descuadres** en `24` provincias × `26` años (`624` celdas verificadas) |
| **Panel continental anual balanceado (`218 × 15`)** | ✅ `PASS` | **3,270 filas** (`2010–2024`, ceros explícitos, `ventana_tesis`: `plan_2010_2023` / `extension_2024`) |
| **Panel continental mensual balanceado (`218 × 180`)** | ✅ `PASS` | **39,240 filas** (`2010-01` a `2024-12`, ceros explícitos, `tasa_mensual_no_anualizada_100k`) |
| **Conservación exacta de homicidios** | ✅ `PASS` | **38,565 eventos** idénticos en `homi_final.parquet`, panel anual y panel mensual (`0` sin emparejar) |
| **Cierre aditivo mensual vs. anual (`<= 1e-9`)** | ✅ `PASS` | Error absoluto máximo = **`5.684e-14`** |
| **Capa cartográfica continental (`EPSG:32717`)** | ✅ `PASS` | **218 polígonos válidos** (`1` geometría reparada en entrada, `0` post-`dissolve`, `3` ex-ZND disueltas, sin huecos) |
| **Homologación La Concordia + 6 alias Excel** | ✅ `PASS` | La Concordia `0808 → 2302` (`193` homicidios conciliados) + `6/6` discrepancias nominales cubiertas 1:1 |
| **Suite automatizada `pytest` (regresión completa)** | ✅ `PASS` | **`154 passed in 50.74s`** (`124` Fases 1–5 + `8` auditor + `22` unidades espaciales) |

---

## 2. Módulos y Pruebas Construidos en la Fase 6A

| Archivo | Subfase | Responsabilidad Principal |
|---|---|---|
| [`src/eda_espaciotemporal/__init__.py`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/__init__.py) | 6A | Marcador limpio del paquete Python `src.eda_espaciotemporal` |
| [`src/eda_espaciotemporal/auditar_exogenas.py`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/auditar_exogenas.py) | 6A.1 | Auditor CLI de solo lectura: catálogo DPA desde `.dbf` (Etapa 0), sonda ZIP/OOXML (Etapa 1b), streaming `openpyxl` (Etapa 1c), consolidación pura de banderas (Etapa 2) y renderizado Markdown/consola (Etapa 3) |
| [`src/eda_espaciotemporal/unidades_espaciales.py`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py) | 6A.2 | Homologación territorial 221/218, parseo estricto de población INEC, conciliación de `38,565` homicidios, disolución de ex-ZND en `EPSG:32717`, paneles balanceados de tasas, compuerta de 10 invariantes y escritura segura |
| [`tests/test_auditar_exogenas.py`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/tests/test_auditar_exogenas.py) | QA 6A.1 | **8 pruebas** aisladas en `tmp_path` (libros sintéticos + 1 chequeo solo lectura de `nxcantones.shp`) |
| [`tests/test_unidades_espaciales.py`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/tests/test_unidades_espaciales.py) | QA 6A.2 | **22 pruebas** aisladas (esqueleto sintético `24/221/218` + integración E2E solo lectura sobre insumos reales) |
| [`requirements.txt`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/requirements.txt) | Entorno | Única dependencia añadida: `openpyxl>=3.1,<4.0` |

---

## 3. Artefactos y Reportes Generados

| Ruta del Entregable | Formato | Tamaño | Contenido y uso posterior |
|---|---|---:|---|
| [`reports/eda/auditoria_exogenas_raw.md`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/reports/eda/auditoria_exogenas_raw.md) | Markdown (`UTF-8`) | `4,740` líneas | Triaje completo de los 3 libros Excel (`96` pestañas) con vistas previas `A..L` y banderas |
| [`data/processed/fase6a/poblacion_cantonal_2010_2035.parquet`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/data/processed/fase6a/poblacion_cantonal_2010_2035.parquet) | Parquet (`snappy`) | `49.20 KB` | `5,746` filas × `11` cols (`221` cantones × `26` años, con `es_galapagos` y `tipo_serie_poblacion`) |
| [`data/processed/fase6a/tasas_homicidios_cantonal_anual.parquet`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/data/processed/fase6a/tasas_homicidios_cantonal_anual.parquet) | Parquet (`snappy`) | `60.04 KB` | `3,270` filas × `13` cols (`218` cantones × `15` años, ceros explícitos, `tasa_anual_100k`) |
| [`data/processed/fase6a/tasas_homicidios_cantonal_mensual.parquet`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/data/processed/fase6a/tasas_homicidios_cantonal_mensual.parquet) | Parquet (`snappy`) | `128.03 KB` | `39,240` filas × `15` cols (`218` cantones × `180` meses, `tasa_mensual_no_anualizada_100k`) |
| [`data/processed/fase6a/unidades_cantonales_continental.gpkg`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/data/processed/fase6a/unidades_cantonales_continental.gpkg) | GeoPackage (`GPKG`) | `16.43 MB` | `218` polígonos continentales válidos en `EPSG:32717` (`dpa_canton`, `dpa_canton_shp`, `geometry`) |
| [`reports/eda/verificacion_poblacion_tasas.md`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/reports/eda/verificacion_poblacion_tasas.md) | Markdown (`UTF-8`) | `104` líneas | Reporte determinista byte a byte con matriz `PASS/FAIL`, homologación, totales y serie `2010–2024` |

---

## 4. Flujo Completo de la Fase 6A y Puente hacia la Fase 6B

```mermaid
flowchart TD
    RAW["data/raw/variables_adicionales/\n• F01: BCEData (IPC mensual nacional)\n• F02: REESS/IESS (Empleo mensual provincial)\n• F03: Tabulado_cantonal (Población 2010–2035)"] --> S6A1["Fase 6A.1 · auditar_exogenas.py\nSolo lectura: ZIP/XML + streaming openpyxl"]
    SHP["nxcantones.shp\n(224 polígonos · EPSG:32717)"] --> S6A1
    S6A1 --> R1["reports/eda/auditoria_exogenas_raw.md\n(96 pestañas auditadas · 3/3 OK)"]

    RAW -->|"F03 Población INEC"| S6A2["Fase 6A.2 · unidades_espaciales.py\nHomologación 221/218 + La Concordia 0808→2302\n+ dissolve ex-ZND + 10 invariantes"]
    HOMI["data/processed/homi_final.parquet\n(38,565 eventos continentales)"] --> S6A2
    SHP --> S6A2

    S6A2 --> OUT["data/processed/fase6a/\n• poblacion_cantonal_2010_2035.parquet\n• tasas_homicidios_cantonal_anual.parquet\n• tasas_homicidios_cantonal_mensual.parquet\n• unidades_cantonales_continental.gpkg (EPSG:32717)"]
    S6A2 --> R2["reports/eda/verificacion_poblacion_tasas.md\n(10/10 invariantes PASS)"]

    OUT --> S6B["⏭️ Fase 6B · EDA Espacio-Temporal Formal\nMalla H3 · STL/Quiebres · KDE · Ripley\nGetis-Ord Gi* · I de Moran/LISA · CCF"]
    RAW -.->|"F01 (IPC) + F02 (REESS 1_1_8)\nAuditados · parser dedicado pendiente"| S6B

    style S6A1 fill:#e3f2fd
    style S6A2 fill:#c8e6c9
    style OUT fill:#fff9c4
    style S6B fill:#f3e5f5
```

---

## 5. Estado Transparente de las 3 Fuentes Exógenas

| Fuente exógena | Auditoría (6A.1) | Limpieza y exportación a Parquet | Observación para la Fase 6B / 7 |
|---|---|---|---|
| **Población cantonal INEC** (`F03`, `2010–2035`) | ✅ Completada | ✅ **Completada en 6A.2** (`data/processed/fase6a/`) | Lista para mapas coropléticos, I de Moran, LISA, Getis-Ord $G_i^*$ y denominadores de tasa |
| **IPC mensual nacional BCE** (`F01`, hoja `Cuadro`) | ✅ Completada | ⏳ **Pendiente de parser dedicado** | Requiere separar 4 bloques y convertir coma decimal (`60,3198`) a punto flotante |
| **Empleo registrado REESS/IESS** (`F02`, hoja `1_1_8`) | ✅ Completada | ⏳ **Pendiente de parser dedicado** | Cubre `24/24` provincias (`ene.-09 → may.-26`); requiere descartar filas finales `Z0…Z4`/totales y parsear fechas de 2 dígitos |

> [!NOTE]
> **Síntesis de hallazgos demográficos y delictivos verificados en 6A.2:**
> - La población continental creció de `14,858,227` (2010) a `17,936,491` (2024), mientras que la tasa continental de homicidios por 100,000 habitantes descendió de **`17.66`** (2010) a un mínimo de **`5.70`** (2017), escaló hasta **`44.69`** en **2023** (`7,957` homicidios) y se ubicó en **`38.81`** en **2024** (`6,961` homicidios).
> - Se conciliaron exactamente **`213`** cantones continentales con homicidios más **`5`** cantones con `0` eventos (`0110 OÑA`, `0406 SAN PEDRO DE HUACA`, `0609 PENIPE`, `0708 MARCABELÍ`, `1806 QUERO`) = **`218`** cantones continentales completos sin huecos cartográficos.

---

## 6. Documentación Relacionada y Comandos de Ejecución

- **Guías detalladas de esta carpeta:**
  - [`fase6A_auditoria_exogenas.md`](./fase6A_auditoria_exogenas.md) — Explicación completa de `auditar_exogenas.py` y los 3 libros Excel.
  - [`fase6A_unidades_espaciales.md`](./fase6A_unidades_espaciales.md) — Explicación completa de `unidades_espaciales.py`, homologación, esquemas y notas metodológicas.
- **Documentos técnicos de diseño y guía del repositorio:** [`docs/auditoria_variables_exogenas.md`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/docs/auditoria_variables_exogenas.md), [`docs/designs/auditar_exogenas.md`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/docs/designs/auditar_exogenas.md) y [`docs/designs/unidades_espaciales.md`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/docs/designs/unidades_espaciales.md).

```powershell
# 1. Ejecutar la auditoría de solo lectura sobre los Excel exógenos (Subfase 6A.1)
.\.venv\Scripts\python.exe -m src.eda_espaciotemporal.auditar_exogenas

# 2. Generar y verificar población, tasas balanceadas y capa continental (Subfase 6A.2)
.\.venv\Scripts\python.exe -m src.eda_espaciotemporal.unidades_espaciales

# 3. Ejecutar las pruebas de Fase 6A (30 tests) o la batería completa del proyecto (154 tests)
.\.venv\Scripts\pytest.exe tests/test_auditar_exogenas.py tests/test_unidades_espaciales.py -v
.\.venv\Scripts\pytest.exe tests/ -q
```
