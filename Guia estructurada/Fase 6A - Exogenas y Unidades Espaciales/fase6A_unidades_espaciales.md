# 🗺️ Fase 6A.2 — Unidades Espaciales, Población Cantonal y Tasas de Homicidios (`unidades_espaciales.py`)

> [!IMPORTANT]
> **Propósito de esta guía:** Explicar de forma clara, comprensible y metodológicamente sustentada **qué problemas territoriales y estadísticos resolvió [`src/eda_espaciotemporal/unidades_espaciales.py`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py), cómo transforma las fuentes congeladas en paneles balanceados de tasas y una capa cantonal sin huecos**, y qué reglas deben respetar los módulos posteriores de la Fase 6B y la Fase 7.
>
> **Regla de congelamiento:** Ningún archivo, dato, constante ni prueba de las Fases 1–5 (`124` tests) ni de `auditar_exogenas.py` (`8` tests) fue modificado. Todas las salidas se publican aisladas en `data/processed/fase6a/` y `reports/eda/verificacion_poblacion_tasas.md`.

---

## 1. ¿Qué problema resuelve este módulo? (Los 5 obstáculos reales)

Después de la Fase 5 teníamos `38,565` homicidios continentales limpios a nivel de evento ([`homi_final.parquet`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/data/processed/homi_final.parquet)), pero para hacer mapas coropléticos, autocorrelación espacial (**I de Moran / LISA**, **Getis-Ord $G_i^*$**) y series temporales multivariantes por territorio necesitábamos **tasas por cada 100,000 habitantes** sobre **paneles balanceados** y **polígonos continuos**. Cinco obstáculos concretos impedían juntar directamente el Excel de población del INEC, los homicidios y el shapefile:

1. **Sin códigos DPA y con nombres repetidos (homónimos):** Ni el Excel de población (`Tabulado_cantonal_2010-2035_rev2024.xlsx`) ni `homi_final.parquet` traen el código oficial de 4 dígitos `DPA_CANTON`; ambos usan texto (`provincia` y `canton`). Además, hay nombres que existen a la vez como provincia y cantón (`Loja`, `Cañar`, `Esmeraldas`, `Pastaza`, `Santa Elena`, `Sucumbíos`) y dos nombres de cantón que existen en **dos provincias distintas**: **`BOLIVAR`** (`0402` en Carchi y `1302` en Manabí) y **`OLMEDO`** (`1116` en Loja y `1318` en Manabí). Cruzar solo por nombre de cantón los mezclaría.
2. **Cambio jurisdiccional de La Concordia (2012 vs. 2024) y 6 diferencias de escritura:** El shapefile `nxcantones.shp` corresponde a la DPA 2012, donde **La Concordia** aparece bajo Esmeraldas (`0808`), mientras que tanto el Excel INEC 2024 como `homi_final.parquet` (`193` homicidios) ya la ubican en **Santo Domingo de los Tsáchilas** (código DPA vigente **`2302`**). Además, existen exactamente **6 cantones** escritos diferente en el Excel respecto al shapefile (por ejemplo `DISTRITO METROPOLITANO DE QUITO` vs. `QUITO` o `EL EMPALME` vs. `EMPALME`).
3. **3 huecos cartográficos por las ex-Zonas No Delimitadas (`90xx`):** En `nxcantones.shp`, los polígonos de **Las Golondrinas (`9001`)**, **Manga del Cura (`9003`)** y **El Piedrero (`9004`)** siguen como filas separadas con código `90`. Si se eliminan, quedan 3 agujeros en el mapa continental que distorsionan la vecindad **Queen/Rook** para I de Moran y LISA; si solo se les cambia el nombre sin unir sus polígonos (`dissolve`), aparecen cantones duplicados.
4. **Ceros invisibles (ceros estructurales):** `homi_final.parquet` únicamente tiene filas donde ocurrió al menos un homicidio (`213` pares `(provincia, canton)` de los `218` cantones continentales; equivalentes a los `211` nombres únicos de `reports/auditoria_pipeline.md` al separar `BOLIVAR` y `OLMEDO`). Hay **5 cantones continentales con `0` homicidios en los 15 años** y miles de pares `cantón × mes` con `0` eventos. Sin filas explícitas con `0`, los mapas dejan vacíos y las series temporales quedan rotas.
5. **Distintos alcances territoriales y temporales:** La población INEC cubre **`221` cantones** (incluye los `3` de Galápagos) en **`26` años (`2010–2035`)** mezclando `estimacion` (`2010–2022`) y `proyeccion` (`2023–2035`). Los homicidios continentales cubren **`218` cantones** en **`15` años (`2010–2024`)**, con doble corte de tesis (`plan_2010_2023` y `extension_2024`).

---

## 2. Flujo de trabajo en 4 etapas

```mermaid
flowchart TD
    IN1["nxcantones.shp\n(224 polígonos · EPSG:32717)"] --> E1
    IN2["Tabulado_cantonal_2010-2035_rev2024.xlsx\n(Indice + 24 hojas provinciales)"] --> E1
    IN3["homi_final.parquet\n(38,565 homicidios continentales · 2010–2024)"] --> E1

    E1["Etapa 1 · Carga y Homologación Territorial\n• Catálogo 221 cantones (Ð→N, puente La Concordia 0808→2302)\n• 24 hojas Excel (B11/B15, C13/P13, cuadre fila 15 == suma 16+)\n• Conciliación 1:1 de los 38,565 homicidios"] --> E2

    E2["Etapa 2 · Paneles Balanceados y Capa Espacial\n• Panel anual continental: 218 × 15 = 3,270 filas\n• Panel mensual continental: 218 × 180 = 39,240 filas\n• GeoPackage: make_valid() + ex-ZND + sin Galápagos + dissolve(dpa_canton)"] --> E3

    E3["Etapa 3 · Compuerta de Validación Cruzada en Memoria\nVerifica 10 invariantes estrictos (sin assert)\nSi falla algo -> lanza ValueError ANTES de tocar el disco"] --> E4

    E4["Etapa 4 · Escritura Segura + Reporte Determinista\nTemporales hermanos -> os.replace() (empezando por .gpkg)\n4 artefactos en data/processed/fase6a/ + verificacion_poblacion_tasas.md"]

    style E1 fill:#e3f2fd
    style E2 fill:#ffe0b2
    style E3 fill:#fff9c4
    style E4 fill:#c8e6c9
```

---

## 3. Homologaciones territoriales y cartográficas aplicadas (100 % deterministas)

No se usa *fuzzy matching* ni suposiciones automáticas; todas las reglas son cerradas, declarativas y verificadas biyectivamente:

### 3.1 Puente jurisdiccional de La Concordia
- En `nxcantones.shp` (`DPA_ANIO = 2012`): `dpa_canton_shp = "0808"` (`ESMERALDAS / LA CONCORDIA`).
- En el catálogo unificado de Fase 6A: **`dpa_canton = "2302"`**, **`dpa_provin = "23"`** (`SANTO DOMINGO DE LOS TSACHILAS / LA CONCORDIA`), conservando `dpa_canton_shp = "0808"` para trazabilidad total con el shapefile.
- Homicidios conciliados en La Concordia (`2010–2024`): **`193` eventos** (100 % emparejados).

### 3.2 Las 6 discrepancias nominales Excel → catálogo canónico (`ALIAS_CANTONES_EXCEL`, cobertura 6/6)

| Provincia | Nombre en Excel INEC | Nombre canónico (`homi_final` / SHP) |
|---|---|---|
| `GUAYAS` | `ALFREDO BAQUERIZO MORENO (JUJAN)` | `ALFREDO BAQUERIZO MORENO` |
| `GUAYAS` | `CORONEL MARCELINO MARIDUENA` | `CRNEL. MARCELINO MARIDUENA` |
| `GUAYAS` | `EL EMPALME` | `EMPALME` |
| `GUAYAS` | `GENERAL ANTONIO ELIZALDE` | `GNRAL. ANTONIO ELIZALDE` |
| `ORELLANA` | `FRANCISCO DE ORELLANA` | `ORELLANA` |
| `PICHINCHA` | `DISTRITO METROPOLITANO DE QUITO` | `QUITO` |

### 3.3 Disolución de las 3 ex-Zonas No Delimitadas y reparación geométrica
- Se reasignan usando `MAPEO_ZONAS_NO_DELIMITADAS_SHP` de `config.py` y luego se aplica `dissolve(by="dpa_canton")` dejando exactamente **`218` polígonos continentales continuos** sin huecos ni duplicados:
  - `9001` **LAS GOLONDRINAS** → `1003` (`IMBABURA / COTACACHI`)
  - `9003` **MANGA DEL CURA** → `1304` (`MANABI / EL CARMEN`)
  - `9004` **EL PIEDRERO** → `0304` (`CANAR / LA TRONCAL`)
- Reparación topológica: **`1` geometría reparada** en la entrada con `make_valid()` + extracción poligonal estricta (`_asegurar_poligono()`), y **`0` inválidas** tras el `dissolve`.

### 3.4 Los 5 cantones continentales sin homicidios (`2010–2024`)
Quedan explícitamente representados con `homicidios = 0` y tasa `0.0` en los paneles balanceados (conciliando los `213` pares `(provincia, canton)` con eventos frente a los `211` nombres únicos de `reports/auditoria_pipeline.md` por los homónimos `BOLIVAR` y `OLMEDO`):
- `0110` — `AZUAY / ONA`
- `0406` — `CARCHI / SAN PEDRO DE HUACA`
- `0609` — `CHIMBORAZO / PENIPE`
- `0708` — `EL ORO / MARCABELI`
- `1806` — `TUNGURAHUA / QUERO`

---

## 4. Esquemas exactos de los artefactos publicados (`data/processed/fase6a/`)

Los **3 archivos Parquet** comparten el mismo **bloque territorial común de 7 columnas** (`dtype = string`):
`dpa_provin`, `dpa_canton`, `dpa_canton_shp`, `provincia`, `canton`, `provincia_etiqueta` (con tildes desde `B11`) y `canton_etiqueta` (con tildes desde la columna `B` del Excel).

| Artefacto | Filas | Columnas | Tamaño | Llave primaria / CRS | Columnas propias y contrato |
|---|---:|---:|---:|---|---|
| [`poblacion_cantonal_2010_2035.parquet`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/data/processed/fase6a/poblacion_cantonal_2010_2035.parquet) | **5,746** (`221 × 26`) | 11 | `49.20 KB` | `["dpa_canton", "anio"]` | Bloque común (7) + `anio` (`2010..2035`), `poblacion` (`int64 > 0`), `tipo_serie_poblacion` (`"estimacion"`/`"proyeccion"`), `es_galapagos` (`bool`) |
| [`tasas_homicidios_cantonal_anual.parquet`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/data/processed/fase6a/tasas_homicidios_cantonal_anual.parquet) | **3,270** (`218 × 15`) | 13 | `60.04 KB` | `["dpa_canton", "anio"]` | Bloque común (7) + `anio` (`2010..2024`), `homicidios` (`int64 >= 0`), `poblacion`, `tasa_anual_100k` (`float64`), `tipo_serie_poblacion`, `ventana_tesis` (`"plan_2010_2023"` / `"extension_2024"`) |
| [`tasas_homicidios_cantonal_mensual.parquet`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/data/processed/fase6a/tasas_homicidios_cantonal_mensual.parquet) | **39,240** (`218 × 180`) | 15 | `128.03 KB` | `["dpa_canton", "anio", "mes"]` | Bloque común (7) + `anio`, `mes` (`1..12`), `periodo` (`"YYYY-MM"`), `homicidios`, `poblacion` (anual), `tasa_mensual_no_anualizada_100k`, `tipo_serie_poblacion`, `ventana_tesis` |
| [`unidades_cantonales_continental.gpkg`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/data/processed/fase6a/unidades_cantonales_continental.gpkg) | **218** | 3 | `16.43 MB` | `["dpa_canton"]` / **`EPSG:32717`** | Esquema liviano (`dpa_canton`, `dpa_canton_shp`, `geometry`, capa `unidades_cantonales_continental`) diseñado para cruces `1:N` limpios sin colisiones `_x`/`_y` |
| [`verificacion_poblacion_tasas.md`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/reports/eda/verificacion_poblacion_tasas.md) | — | — | Reporte MD | Determinista byte a byte | Matriz `PASS/FAIL` de 10 invariantes, esquemas, homologación, totales de control, 5 cantones sin homicidios, tabla `2010–2024` y notas metodológicas |

> [!TIP]
> **Cruce limpio `1:N` en Fase 6B / Fase 7:** Al unir la capa espacial con cualquiera de los paneles de tasas:
> ```python
> gdf_anual = gdf[["dpa_canton", "geometry"]].merge(
>     df_anual, on="dpa_canton", validate="one_to_many"
> )
> ```
> Obtienes exactamente `3,270` polígonos-año (`15` por cada uno de los `218` cantones continentales) sin huecos, sin `NaN` y sin columnas duplicadas `_x`/`_y`.

---

## 5. Resultados verificados (Datos reales `2010–2024` y población `2010–2035`)

### 5.1 Matriz de los 10 invariantes (10/10 `PASS`)

| Invariante verificado en memoria antes de escribir | Resultado real |
|---|---|
| Cardinalidad población (`221 × 26`) | **5,746 filas** exactas |
| Cardinalidad tasas anuales (`218 × 15`) y mensuales (`218 × 180`) | **3,270** y **39,240 filas** balanceadas |
| Cardinalidad capa GeoPackage continental | **218 polígonos** válidos en `EPSG:32717` |
| Cuadre Excel fila 15 provincial vs. suma de cantones | **0 descuadres** en `24 × 26 = 624` celdas |
| Conservación exacta de homicidios | **38,565 eventos** en entrada, anual y mensual (`0` sin emparejar) |
| Cierre aditivo mensual vs. anual (`<= 1e-9`) | Error máximo absoluto = **`5.684e-14`** |
| Llaves primarias, nulos y población positiva | `0` duplicados, `0` nulos y toda `poblacion > 0` |
| Alineación `dpa_canton` y puente `dpa_canton_shp` | **`218/218`** alineados entre `.gpkg`, paneles y shapefile |
| Validez geométrica estricta | `is_valid.all() == True`, `~is_empty.all() == True`, solo `Polygon`/`MultiPolygon` |

### 5.2 Totales poblacionales de control (INEC)

| Año | Tipo de serie | Total Nacional (221) | Continental (218) | Galápagos (3) |
|---:|---|---:|---:|---:|
| 2010 | `estimacion` | 14,883,661 | 14,858,227 | 25,434 |
| 2022 | `estimacion` | 17,715,301 | 17,685,838 | 29,463 |
| 2023 | `proyeccion` | 17,834,831 | 17,805,023 | 29,808 |
| 2024 | `proyeccion` | 17,966,573 | 17,936,491 | 30,082 |
| 2035 | `proyeccion` | 19,515,303 | 19,482,985 | 32,318 |

### 5.3 Evolución de la tasa anual continental de homicidios (`2010–2024`)

| Año | Ventana tesis | Serie población | Homicidios | Población continental | Tasa por 100k hab. |
|---:|---|---|---:|---:|---:|
| 2010 | `plan_2010_2023` | `estimacion` | 2,624 | 14,858,227 | **17.66** |
| 2011 | `plan_2010_2023` | `estimacion` | 2,343 | 15,134,540 | **15.48** |
| 2012 | `plan_2010_2023` | `estimacion` | 1,922 | 15,414,104 | **12.47** |
| 2013 | `plan_2010_2023` | `estimacion` | 1,725 | 15,690,796 | **10.99** |
| 2014 | `plan_2010_2023` | `estimacion` | 1,307 | 15,967,368 | **8.19** |
| 2015 | `plan_2010_2023` | `estimacion` | 1,045 | 16,241,887 | **6.43** |
| 2016 | `plan_2010_2023` | `estimacion` | 953 | 16,504,686 | **5.77** |
| 2017 | `plan_2010_2023` | `estimacion` | 956 | 16,764,920 | **5.70** |
| 2018 | `plan_2010_2023` | `estimacion` | 989 | 17,049,678 | **5.80** |
| 2019 | `plan_2010_2023` | `estimacion` | 1,180 | 17,328,350 | **6.81** |
| 2020 | `plan_2010_2023` | `estimacion` | 1,362 | 17,497,613 | **7.78** |
| 2021 | `plan_2010_2023` | `estimacion` | 2,472 | 17,585,248 | **14.06** |
| 2022 | `plan_2010_2023` | `estimacion` | 4,769 | 17,685,838 | **26.97** |
| 2023 | `plan_2010_2023` | `proyeccion` | 7,957 | 17,805,023 | **44.69** |
| 2024 | `extension_2024` | `proyeccion` | 6,961 | 17,936,491 | **38.81** |

---

## 6. Notas metodológicas clave para la Fase 6B y la Fase 7

> [!WARNING]
> **Cuatro reglas que todo consumidor posterior debe recordar:**
> 1. **Tasa mensual cruda NO anualizada:** `tasa_mensual_no_anualizada_100k = (homicidios_mes / poblacion_anual) * 100_000` (sin multiplicar por 12, sin suavizado Bayesiano Empírico y sin interpolar población mes a mes). Por eso la suma de los 12 meses iguala exactamente `tasa_anual_100k`.
> 2. **Salto de enero y volatilidad en cantones pequeños:** Usar la población anual al 30 de junio introduce un pequeño escalón entre diciembre del año $t$ y enero del año $t+1$; además, en cantones muy pequeños (~1,800–3,500 hab.) 1 solo homicidio dispara la tasa cruda. Por eso siempre se guardan `homicidios` y `poblacion` junto a la tasa (listos para suavizado Bayesiano o modelos Poisson/Binomial Negativa).
> 3. **Alcance `221` vs. `218`:** `poblacion_cantonal_2010_2035.parquet` conserva los `221` cantones oficiales (marcando Galápagos con `es_galapagos`), mientras que los paneles de tasas y el GeoPackage cubren exclusivamente los `218` cantones continentales.
> 4. **Sistema de coordenadas (`EPSG:32717` vs. `EPSG:4326`):** `unidades_cantonales_continental.gpkg` está en **UTM Zona 17S en metros (`EPSG:32717`)** para que distancias, áreas y matrices espaciales sean exactas. Al superponer puntos de `homi_final.gpkg` (`EPSG:4326`), siempre reproyectar explícitamente con `.to_crs(...)`.

---

## 7. Mapa de funciones en [`unidades_espaciales.py`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py)

| Etapa | Funciones (con ubicación) | Qué hacen |
|---|---|---|
| **Constantes y contratos** | [`ResumenValidacion`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L151-L160), [`ResultadoUnidadesEspaciales`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L163-L169), `PUENTE_LA_CONCORDIA`, `ALIAS_CANTONES_EXCEL` | Reglas cerradas inmutables (`MappingProxyType` y `@dataclass(frozen=True)`) |
| **Etapa 1 (Carga)** | [`_cargar_catalogo_dpa_shapefile()`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L276), [`_leer_poblacion_excel()`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L409), [`_conciliar_homicidios()`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L691) | Carga, limpieza, cuadre de las 624 celdas provinciales del Excel y emparejamiento 1:1 de homicidios |
| **Etapa 2 (Transformación)** | [`_construir_paneles_tasas()`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L831), [`_construir_capa_continental_gpkg()`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L910), [`_asegurar_poligono()`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L218) | Genera paneles balanceados anual/mensual y disuelve las 3 ex-ZND en `218` polígonos válidos `EPSG:32717` |
| **Etapa 3 (Compuerta)** | [`_validar_invariantes_cruzados()`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L1015) | Comprueba los 10 invariantes en memoria antes de escribir un solo byte en disco |
| **Etapa 4 (Persistencia + CLI)** | [`_renderizar_reporte_verificacion()`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L1202), [`_escribir_artefactos()`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L1349), [`ejecutar_pipeline()`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L1406), [`main()`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/src/eda_espaciotemporal/unidades_espaciales.py#L1517) | Escribe en archivos temporales hermanos y promueve vía `os.replace()` (empezando por `.gpkg` para detectar bloqueos de QGIS en Windows) + reporte determinista sin timestamps |

---

## 8. Pruebas automatizadas y comandos

- **Suite aislada:** [`tests/test_unidades_espaciales.py`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/tests/test_unidades_espaciales.py) — **22 pruebas aprobadas** (`19.74 s`), construidas con un generador sintético de cardinalidad completa (`24` provincias / `221` cantones / `224` polígonos) en `tmp_path` más 1 prueba de integración solo lectura sobre los insumos reales:
  - Rechazo ante descuadres de fila 15, poblaciones inválidas (`0`, negativas, decimales no enteros, `None`, `bool`), filas/columna `AC` inesperadas, cantones o homicidios no mapeados, inconsistencias temporales y CRS erróneo (`EPSG:4326`).
  - Verificación de homónimos (`BOLIVAR`/`OLMEDO`/`LOJA`), puente La Concordia (`0808 → 2302`), disolución de las 3 ex-ZND y reparación de polígono inválido.
  - Protección de salidas previas ante errores, limpieza de temporales ante `PermissionError`, determinismo byte a byte del Markdown e integración completa E2E.
- **Diseño técnico detallado:** [`docs/designs/unidades_espaciales.md`](file:///c:/Users/usuario/Documents/TESIS/tesis-homicidios-2026/docs/designs/unidades_espaciales.md).

```powershell
# Ejecutar el pipeline completo de unidades espaciales, población y tasas
.\.venv\Scripts\python.exe -m src.eda_espaciotemporal.unidades_espaciales

# Ver opciones disponibles del CLI (--excel-path, --homi-path, --shp-path, --output-dir, --report-path)
.\.venv\Scripts\python.exe -m src.eda_espaciotemporal.unidades_espaciales --help

# Correr las 22 pruebas de unidades espaciales
.\.venv\Scripts\pytest.exe tests/test_unidades_espaciales.py -v
```
