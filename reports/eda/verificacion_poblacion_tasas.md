# Verificacion de Unidades Espaciales, Poblacion Cantonal y Tasas de Homicidios (Fase 6A)

## 1. Fuentes y artefactos

- **Excel INEC poblacion**: `data/raw/variables_adicionales/Tabulado_cantonal_2010-2035_rev2024.xlsx`
- **Homicidios continentales**: `data/processed/homi_final.parquet`
- **Shapefile cantonal**: `data/raw/cartografia/nxcantones.shp`
- **Directorio de salida**: `data/processed/fase6a`
- **Reporte de verificacion**: `reports/eda/verificacion_poblacion_tasas.md`

## 2. Matriz de invariantes (PASS/FAIL)

| Invariante | Estado | Detalle verificado |
| :--- | :--- | :--- |
| Cardinalidad poblacion (`221 x 26`) | PASS | 5,746 filas exactas |
| Cardinalidad tasas anuales (`218 x 15`) | PASS | 3,270 filas continentales balanceadas |
| Cardinalidad tasas mensuales (`218 x 180`) | PASS | 39,240 filas continentales balanceadas |
| Cardinalidad GeoPackage continental | PASS | 218 poligonos validos en `EPSG:32717` |
| Cierre fila 15 provincial vs. suma cantones Excel | PASS | 0 descuadres en 24 provincias x 26 anios (624 celdas) |
| Conservacion exacta de homicidios | PASS | 38,565 eventos en entrada, panel anual y panel mensual (0 sin emparejar) |
| Cierre aditivo mensual vs. anual (`<= 1e-9`) | PASS | Error absoluto maximo = `5.684e-14` |
| Llaves primarias sin duplicados ni nulos | PASS | 0 duplicados y 0 nulos en los 4 artefactos; toda `poblacion > 0` |
| Integridad `dpa_canton` y puente `dpa_canton_shp` | PASS | 218/218 codigos continentales alineados entre `.gpkg`, paneles y shapefile |
| Validez geometrica y tipo poligonal | PASS | `is_valid.all() == True`, `~is_empty.all() == True`, solo `Polygon`/`MultiPolygon` |

## 3. Resumen de esquemas publicados

| Artefacto | Filas | Columnas | Llave / CRS |
| :--- | ---: | ---: | :--- |
| `poblacion_cantonal_2010_2035.parquet` | 5,746 | 11 | `['dpa_canton', 'anio']` |
| `tasas_homicidios_cantonal_anual.parquet` | 3,270 | 13 | `['dpa_canton', 'anio']` |
| `tasas_homicidios_cantonal_mensual.parquet` | 39,240 | 15 | `['dpa_canton', 'anio', 'mes']` |
| `unidades_cantonales_continental.gpkg` | 218 | 3 | `['dpa_canton']` / `EPSG:32717` |

## 4. Registro de homologacion territorial y cartografica

- **La Concordia**: `dpa_canton_shp = '0808'` -> `dpa_canton = '2302'`, `dpa_provin = '23'` (`SANTO DOMINGO DE LOS TSACHILAS` / `LA CONCORDIA`); homicidios conciliados = **193**.
- **Reparacion geometrica**: 1 geometria(s) reparada(s) en entrada y 0 post-disolucion.

### 4.1 Discrepancias nominales Excel -> catalogo canonico (6/6 biyectivas)

| Provincia | Nombre en Excel | Nombre canonico |
| :--- | :--- | :--- |
| GUAYAS | `ALFREDO BAQUERIZO MORENO (JUJAN)` | `ALFREDO BAQUERIZO MORENO` |
| GUAYAS | `CORONEL MARCELINO MARIDUENA` | `CRNEL. MARCELINO MARIDUENA` |
| GUAYAS | `EL EMPALME` | `EMPALME` |
| GUAYAS | `GENERAL ANTONIO ELIZALDE` | `GNRAL. ANTONIO ELIZALDE` |
| ORELLANA | `FRANCISCO DE ORELLANA` | `ORELLANA` |
| PICHINCHA | `DISTRITO METROPOLITANO DE QUITO` | `QUITO` |

### 4.2 Ex-Zonas No Delimitadas disueltas en la capa continental

| Codigo original (`90xx`) | Zona No Delimitada | `dpa_canton` destino |
| :--- | :--- | :--- |
| `9001` | LAS GOLONDRINAS | `1003` |
| `9003` | MANGA DEL CURA | `1304` |
| `9004` | EL PIEDRERO | `0304` |

## 5. Totales poblacionales de control

| Anio | Serie | Total Nacional (221) | Continental (218) | Galapagos (3) |
| ---: | :--- | ---: | ---: | ---: |
| 2010 | `estimacion` | 14,883,661 | 14,858,227 | 25,434 |
| 2022 | `estimacion` | 17,715,301 | 17,685,838 | 29,463 |
| 2023 | `proyeccion` | 17,834,831 | 17,805,023 | 29,808 |
| 2024 | `proyeccion` | 17,966,573 | 17,936,491 | 30,082 |
| 2035 | `proyeccion` | 19,515,303 | 19,482,985 | 32,318 |

## 6. Cantones continentales sin homicidios (2010-2024)

Se registran **5** cantones continentales con `0` homicidios en todo el periodo (213 pares `(provincia, canton)` con al menos un homicidio de 218 cantones continentales; conciliado frente a los `211` nombres unicos de canton reportados en `reports/auditoria_pipeline.md` al distinguir los 2 homonimos interprovinciales `BOLIVAR` [Carchi/Manabi] y `OLMEDO` [Loja/Manabi]):

- `0110 - AZUAY / ONA`
- `0406 - CARCHI / SAN PEDRO DE HUACA`
- `0609 - CHIMBORAZO / PENIPE`
- `0708 - EL ORO / MARCABELI`
- `1806 - TUNGURAHUA / QUERO`

## 7. Resumen anual continental (2010-2024)

| Anio | Ventana tesis | Serie poblacion | Homicidios | Poblacion continental | Tasa continental por 100k |
| ---: | :--- | :--- | ---: | ---: | ---: |
| 2010 | `plan_2010_2023` | `estimacion` | 2,624 | 14,858,227 | 17.66 |
| 2011 | `plan_2010_2023` | `estimacion` | 2,343 | 15,134,540 | 15.48 |
| 2012 | `plan_2010_2023` | `estimacion` | 1,922 | 15,414,104 | 12.47 |
| 2013 | `plan_2010_2023` | `estimacion` | 1,725 | 15,690,796 | 10.99 |
| 2014 | `plan_2010_2023` | `estimacion` | 1,307 | 15,967,368 | 8.19 |
| 2015 | `plan_2010_2023` | `estimacion` | 1,045 | 16,241,887 | 6.43 |
| 2016 | `plan_2010_2023` | `estimacion` | 953 | 16,504,686 | 5.77 |
| 2017 | `plan_2010_2023` | `estimacion` | 956 | 16,764,920 | 5.70 |
| 2018 | `plan_2010_2023` | `estimacion` | 989 | 17,049,678 | 5.80 |
| 2019 | `plan_2010_2023` | `estimacion` | 1,180 | 17,328,350 | 6.81 |
| 2020 | `plan_2010_2023` | `estimacion` | 1,362 | 17,497,613 | 7.78 |
| 2021 | `plan_2010_2023` | `estimacion` | 2,472 | 17,585,248 | 14.06 |
| 2022 | `plan_2010_2023` | `estimacion` | 4,769 | 17,685,838 | 26.97 |
| 2023 | `plan_2010_2023` | `proyeccion` | 7,957 | 17,805,023 | 44.69 |
| 2024 | `extension_2024` | `proyeccion` | 6,961 | 17,936,491 | 38.81 |

## 8. Notas metodologicas para consumidores de Fases 6 y 7

- **Tasa mensual cruda no anualizada**: `tasa_mensual_no_anualizada_100k` corresponde a `(homicidios_mes / poblacion_anual) * 100_000` sin multiplicar por 12, sin suavizado Bayesiano Empirico, sin interpolacion mensual de poblacion y sin ajuste por dias del mes. La suma de los 12 meses coincide exactamente con `tasa_anual_100k`.
- **Salto de enero y volatilidad en cantones pequenos**: mantener constante el denominador poblacional anual al 30 de junio introduce un escalon entre diciembre del anio `t` y enero del anio `t+1`; ademas, cantones con baja poblacion presentan picos de tasa cruda ante pocos eventos. Por ello siempre se persisten `homicidios` y `poblacion` junto a las tasas.
- **Alcance territorial (221 vs. 218)**: `poblacion_cantonal_2010_2035.parquet` conserva los 221 cantones oficiales (con bandera `es_galapagos`), mientras que los paneles de tasas y `unidades_cantonales_continental.gpkg` cubren exclusivamente los 218 cantones continentales.
- **Sistema de referencia espacial**: `unidades_cantonales_continental.gpkg` usa `EPSG:32717` (UTM 17S en metros) con esquema liviano `('dpa_canton', 'dpa_canton_shp', 'geometry')`. Al superponer puntos de `data/processed/homi_final.gpkg` (`EPSG:4326`), reproyectar explicitamente mediante `.to_crs(...)`.
