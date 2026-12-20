# Informe Técnico — Fase 6B, Etapa 4: Análisis de Dependencia Espacial

**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  
**Parámetros reproducibles:** `CRS = EPSG:32717` (UTM 17S en metros), `permutaciones = 999`, `semilla = 42`, `alpha = 0.05`, pruebas locales `alternative = two-sided` (`libpysal` + `esda`).

---

## 1. Diagnóstico topológico de las matrices de pesos espaciales (`W`)

| matriz_w | n_unidades | n_islas | vecinos_min | vecinos_mediana | vecinos_media | vecinos_max | pct_no_ceros | transformacion |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| queen_cantonal | 218 | 0 | 1 | 5.0000 | 5.3900 | 13 | 2.4703 | R |
| knn6_cantonal | 218 | 0 | 6 | 6.0000 | 6.0000 | 6 | 2.7523 | R |
| queen_provincial | 23 | 0 | 2 | 5.0000 | 4.7000 | 8 | 20.4159 | R |

- Se confirma **`0` islas topológicas** en las tres matrices (`queen_cantonal`, `knn6_cantonal` y `queen_provincial`), todas estandarizadas por filas (`transform = R`).
- La contigüidad `Queen` se construye mediante intersección geométrica planar (`sindex` + `intersects` en `EPSG:32717`) para evitar islas artificiales derivadas de vértices no coincidentes bit a bit sobre bordes compartidos de la cartografía oficial.

---

## 2. Autocorrelación espacial global: I de Moran y `Moran_Rate` (Assunção–Reis)

> **Justificación de `Moran_Rate`:** Ante el problema de los números pequeños en cantones poco poblados, `Moran_Rate` pondera explícitamente la varianza heterogénea por población (`eventos`, `población`), evitando distorsiones propias de las tasas crudas.

### 2.1 Evolución anual cantonal (`2010–2024`, matriz `Queen`, 218 cantones)

| anio | regimen | homicidios_anio | moran_I_tasa | moran_p_sim_tasa | moran_rate_I | moran_rate_z_sim | moran_rate_p_sim | sig_moran_rate_5pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2010 | 2010-2017 | 2,624 | 0.3798 | 0.0010 | 0.4030 | 9.6200 | 0.0010 | Sí |
| 2011 | 2010-2017 | 2,343 | 0.3959 | 0.0010 | 0.4054 | 9.4892 | 0.0010 | Sí |
| 2012 | 2010-2017 | 1,922 | 0.2340 | 0.0010 | 0.2325 | 6.2755 | 0.0010 | Sí |
| 2013 | 2010-2017 | 1,725 | 0.2496 | 0.0010 | 0.2620 | 6.5381 | 0.0010 | Sí |
| 2014 | 2010-2017 | 1,307 | 0.1857 | 0.0010 | 0.2431 | 5.8046 | 0.0010 | Sí |
| 2015 | 2010-2017 | 1,045 | 0.1313 | 0.0030 | 0.1799 | 4.5222 | 0.0010 | Sí |
| 2016 | 2010-2017 | 953 | 0.0571 | 0.0950 | 0.1363 | 3.1489 | 0.0030 | Sí |
| 2017 | 2010-2017 | 956 | 0.1857 | 0.0010 | 0.2584 | 6.3750 | 0.0010 | Sí |
| 2018 | 2018-2020 | 989 | 0.1837 | 0.0010 | 0.2718 | 6.6379 | 0.0010 | Sí |
| 2019 | 2018-2020 | 1,180 | 0.1651 | 0.0010 | 0.2618 | 6.3401 | 0.0010 | Sí |
| 2020 | 2018-2020 | 1,362 | 0.2120 | 0.0010 | 0.3100 | 7.4797 | 0.0010 | Sí |
| 2021 | 2021-2024 | 2,472 | 0.3186 | 0.0010 | 0.3280 | 7.6575 | 0.0010 | Sí |
| 2022 | 2021-2024 | 4,769 | 0.3278 | 0.0010 | 0.3098 | 7.2757 | 0.0010 | Sí |
| 2023 | 2021-2024 | 7,957 | 0.4946 | 0.0010 | 0.4930 | 10.9747 | 0.0010 | Sí |
| 2024 | 2021-2024 | 6,961 | 0.4689 | 0.0010 | 0.4681 | 11.3088 | 0.0010 | Sí |

### 2.2 Resumen global por régimen temporal y escala (`Queen` y sensibilidad `KNN-6`)

| escala | corte | matriz_w | homicidios_corte | moran_I_tasa | moran_z_sim_tasa | moran_p_sim_tasa | sig_moran_tasa_5pct | moran_rate_I | moran_rate_z_sim | moran_rate_p_sim | sig_moran_rate_5pct | esperado_EI |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cantonal_218 | 2010-2017 | queen_cantonal | 12,875 | 0.4316 | 10.3594 | 0.0010 | Sí | 0.4331 | 10.3883 | 0.0010 | Sí | -0.0046 |
| cantonal_218 | 2010-2017 | knn6_cantonal | 12,875 | 0.3605 | 10.1542 | 0.0010 | Sí | 0.3637 | 10.2048 | 0.0010 | Sí | -0.0046 |
| cantonal_218 | 2018-2020 | queen_cantonal | 3,531 | 0.3238 | 7.9344 | 0.0010 | Sí | 0.3989 | 9.7408 | 0.0010 | Sí | -0.0046 |
| cantonal_218 | 2018-2020 | knn6_cantonal | 3,531 | 0.2397 | 7.0543 | 0.0010 | Sí | 0.2963 | 8.6888 | 0.0010 | Sí | -0.0046 |
| cantonal_218 | 2021-2024 | queen_cantonal | 22,159 | 0.5285 | 12.5070 | 0.0010 | Sí | 0.5262 | 12.4531 | 0.0010 | Sí | -0.0046 |
| cantonal_218 | 2021-2024 | knn6_cantonal | 22,159 | 0.4641 | 12.8548 | 0.0010 | Sí | 0.4605 | 12.7649 | 0.0010 | Sí | -0.0046 |
| cantonal_218 | 2010-2024_completo | queen_cantonal | 38,565 | 0.5350 | 13.0523 | 0.0010 | Sí | 0.5338 | 13.0205 | 0.0010 | Sí | -0.0046 |
| cantonal_218 | 2010-2024_completo | knn6_cantonal | 38,565 | 0.4647 | 13.5601 | 0.0010 | Sí | 0.4629 | 13.5205 | 0.0010 | Sí | -0.0046 |
| cantonal_218 | plan_2010_2023 | queen_cantonal | 31,604 | 0.5101 | 12.1585 | 0.0010 | Sí | 0.5089 | 12.1196 | 0.0010 | Sí | -0.0046 |
| cantonal_218 | plan_2010_2023 | knn6_cantonal | 31,604 | 0.4296 | 12.4308 | 0.0010 | Sí | 0.4277 | 12.3559 | 0.0010 | Sí | -0.0046 |
| provincial_23 | 2010-2017 | queen_provincial | 12,875 | 0.0146 | 0.4953 | 0.2820 | No | 0.0143 | 0.4929 | 0.2790 | No | -0.0455 |
| provincial_23 | 2018-2020 | queen_provincial | 3,531 | -0.0664 | -0.2119 | 0.4590 | No | -0.0680 | -0.2245 | 0.4590 | No | -0.0455 |
| provincial_23 | 2021-2024 | queen_provincial | 22,159 | 0.1256 | 1.4151 | 0.0910 | No | 0.1253 | 1.4126 | 0.0920 | No | -0.0455 |
| provincial_23 | 2010-2024_completo | queen_provincial | 38,565 | 0.0378 | 0.6396 | 0.2600 | No | 0.0376 | 0.6378 | 0.2600 | No | -0.0455 |
| provincial_23 | plan_2010_2023 | queen_provincial | 31,604 | 0.0266 | 0.6587 | 0.2300 | No | 0.0263 | 0.6566 | 0.2290 | No | -0.0455 |

---

## 3. Clústeres espaciales locales: LISA (`Moran_Local_Rate`) y Getis-Ord `Gi*`

### 3.1 Evolución de la distribución de cantones y homicidios por clúster LISA (`p_sim < 0.05`)

| corte | cluster_lisa | n_cantones | pct_cantones | homicidios | pct_homicidios | tasa_eb_mediana_100k |
| --- | --- | --- | --- | --- | --- | --- |
| 2010-2017 | HH | 13 | 5.9600 | 1,286 | 9.9900 | 22.0210 |
| 2010-2017 | LL | 29 | 13.3000 | 436 | 3.3900 | 4.2820 |
| 2010-2017 | HL | 1 | 0.4600 | 3 | 0.0200 | 14.1770 |
| 2010-2017 | LH | 1 | 0.4600 | 5 | 0.0400 | 4.4690 |
| 2010-2017 | NS | 174 | 79.8200 | 11,145 | 86.5600 | 6.8280 |
| 2018-2020 | HH | 10 | 4.5900 | 226 | 6.4000 | 12.0350 |
| 2018-2020 | LL | 27 | 12.3900 | 95 | 2.6900 | 4.1110 |
| 2018-2020 | HL | 4 | 1.8300 | 54 | 1.5300 | 8.3260 |
| 2018-2020 | LH | 1 | 0.4600 | 7 | 0.2000 | 5.7440 |
| 2018-2020 | NS | 176 | 80.7300 | 3,149 | 89.1800 | 5.6860 |
| 2021-2024 | HH | 22 | 10.0900 | 11,569 | 52.2100 | 53.4370 |
| 2021-2024 | LL | 44 | 20.1800 | 1,300 | 5.8700 | 5.2260 |
| 2021-2024 | HL | 0 | 0.0000 | 0 | 0.0000 | — |
| 2021-2024 | LH | 1 | 0.4600 | 18 | 0.0800 | 12.4070 |
| 2021-2024 | NS | 151 | 69.2700 | 9,272 | 41.8400 | 12.1920 |
| 2010-2024_completo | HH | 23 | 10.5500 | 17,544 | 45.4900 | 25.7210 |
| 2010-2024_completo | LL | 41 | 18.8100 | 3,745 | 9.7100 | 3.7260 |
| 2010-2024_completo | HL | 1 | 0.4600 | 4 | 0.0100 | 13.4700 |
| 2010-2024_completo | LH | 2 | 0.9200 | 69 | 0.1800 | 9.8640 |
| 2010-2024_completo | NS | 151 | 69.2700 | 17,203 | 44.6100 | 7.8510 |

### 3.2 Focos críticos `HH` (Alto-Alto) en el régimen de escalada (`2021–2024`, top 20 por homicidios)

| dpa_canton | provincia_etiqueta | canton_etiqueta | homicidios | tasa_anual_media_100k | tasa_eb_100k | lisa_p_sim | lisa_p_fdr | gi_star_categoria |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0901 | Guayas | Guayaquil | 6,535 | 55.9182 | 55.9093 | 0.0030 | 0.0545 | Hotspot (99%) |
| 0907 | Guayas | Durán | 1,122 | 87.8293 | 87.6440 | 0.0090 | 0.0727 | Hotspot (99%) |
| 0701 | El Oro | Machala | 678 | 53.4000 | 53.3269 | 0.0370 | 0.1367 | Hotspot (95%) |
| 1205 | Los Ríos | Quevedo | 631 | 71.4218 | 71.2317 | 0.0070 | 0.0694 | Hotspot (99%) |
| 0911 | Guayas | Naranjal | 357 | 98.6897 | 97.9161 | 0.0030 | 0.0545 | Hotspot (99%) |
| 0910 | Guayas | Milagro | 345 | 40.5291 | 40.4833 | 0.0490 | 0.1594 | NS |
| 1204 | Los Ríos | Puebloviejo | 267 | 148.8427 | 146.1549 | 0.0110 | 0.0774 | Hotspot (95%) |
| 0920 | Guayas | San Jacinto De Yaguachi | 210 | 68.4514 | 67.9490 | 0.0070 | 0.0694 | Hotspot (99%) |
| 1207 | Los Ríos | Ventanas | 180 | 57.1467 | 56.8057 | 0.0030 | 0.0545 | Hotspot (99%) |
| 0706 | El Oro | El Guabo | 167 | 66.5800 | 65.9982 | 0.0050 | 0.0606 | Hotspot (99%) |
| 0908 | Guayas | El Empalme | 149 | 42.7191 | 42.5823 | 0.0230 | 0.1045 | Hotspot (95%) |
| 1208 | Los Ríos | Vinces | 145 | 42.3570 | 42.2220 | 0.0030 | 0.0545 | Hotspot (99%) |
| 0916 | Guayas | Samborondón | 124 | 30.0230 | 30.0349 | 0.0250 | 0.1112 | Hotspot (95%) |
| 0909 | Guayas | El Triunfo | 123 | 48.1432 | 47.8696 | 0.0130 | 0.0787 | Hotspot (95%) |
| 0115 | Azuay | Camilo Ponce Enríquez | 116 | 120.6988 | 116.9563 | 0.0090 | 0.0727 | Hotspot (95%) |
| 0903 | Guayas | Balao | 96 | 88.8132 | 86.6613 | 0.0030 | 0.0545 | Hotspot (99%) |
| 1212 | Los Ríos | Mocache | 79 | 45.0749 | 44.7507 | 0.0090 | 0.0727 | Hotspot (95%) |
| 1202 | Los Ríos | Baba | 71 | 37.2962 | 37.1649 | 0.0030 | 0.0545 | Hotspot (99%) |
| 1206 | Los Ríos | Urdaneta | 70 | 50.0762 | 49.5264 | 0.0070 | 0.0694 | Hotspot (95%) |
| 0902 | Guayas | Alfredo Baquerizo Moreno (Juján) | 58 | 54.4264 | 53.5470 | 0.0410 | 0.1419 | Hotspot (95%) |

### 3.3 Contraste a escala provincial (`2021–2024`, 23 provincias)

> **Nota metodológica:** Con `N = 23` provincias la potencia estadística de las pruebas locales LISA es limitada; se reporta como referencia macro-regional complementaria a la granularidad cantonal (`218` unidades).

| dpa_provin | provincia_etiqueta | homicidios | tasa_anual_media_100k | tasa_eb_100k | lisa_Is | lisa_p_sim | lisa_cluster_5pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 12 | Los Ríos | 2,414 | 63.0235 | 62.9725 | 0.3497 | 0.4630 | NS |
| 08 | Esmeraldas | 1,420 | 59.4378 | 59.3653 | -0.6174 | 0.4790 | NS |
| 09 | Guayas | 10,181 | 54.5172 | 54.5095 | 0.5954 | 0.1050 | NS |
| 07 | El Oro | 1,590 | 53.4758 | 53.4298 | -0.0130 | 0.9520 | NS |
| 21 | Sucumbíos | 371 | 44.8847 | 44.7837 | -0.6445 | 0.1490 | NS |
| 13 | Manabí | 2,528 | 37.6534 | 37.6475 | 0.8826 | 0.0030 | HH |
| 24 | Santa Elena | 601 | 37.5578 | 37.5335 | 0.8203 | 0.1350 | NS |
| 03 | Cañar | 310 | 32.6188 | 32.6098 | -0.0145 | 0.9410 | NS |
| 22 | Orellana | 196 | 26.0903 | 26.1318 | -0.0091 | 0.8690 | NS |
| 23 | Santo Domingo de los Tsáchilas | 494 | 23.9245 | 23.9461 | 0.0340 | 0.1610 | NS |
| 16 | Pastaza | 48 | 10.3485 | 10.6213 | 0.2997 | 0.2430 | NS |
| 15 | Napo | 51 | 9.3937 | 9.6378 | 0.1802 | 0.3930 | NS |
| 02 | Bolívar | 73 | 8.8875 | 9.0532 | -0.1355 | 0.6690 | NS |
| 01 | Azuay | 279 | 8.4254 | 8.4676 | -0.0192 | 0.9770 | NS |
| 14 | Morona Santiago | 62 | 7.7039 | 7.8820 | 0.5567 | 0.0330 | LL |

---

## 4. Implicación para el modelado espaciotemporal (Fase 7)

- La presencia sostenida y estadísticamente significativa de **autocorrelación espacial positiva (`Moran_Rate I > 0`, `p_sim = 0.001`)** y la concentración de una fracción dominante de los homicidios en un corredor espacial contiguo de clústeres `HH` confirman que los cantones **no son observaciones espacialmente independientes**.
- En consecuencia, el modelado de la Fase 7 deberá incorporar explícitamente estructura espacial (rezagos espaciales `W · y`, efectos aleatorios espaciales o arquitecturas espaciotemporales / panel espacial) y considerar tasas suavizadas o modelos de conteo con *offset* poblacional para proteger las estimaciones frente a la inflación de ceros y los números pequeños.

---

## 5. Artefactos generados en la Etapa 4

### Tablas reproducibles (`reports/eda/tablas_fase6b/`)

- `e4_diagnostico_matrices_w.csv`
- `e4_lisa_provincial_regimenes.csv`
- `e4_lisa_y_gi_cantonal_regimenes.csv`
- `e4_moran_global_anual_cantonal.csv`
- `e4_moran_global_regimenes.csv`
- `e4_resumen_clusters_lisa_por_regimen.csv`
- `e4_metadatos_validacion.json`

### Figuras en alta resolución 300 DPI (`reports/figuras/fase6b/`)

- `17_evolucion_moran_global` → `reports/figuras/fase6b/17_evolucion_moran_global_2010_2024.png`
- `18_mapas_lisa_regimenes` → `reports/figuras/fase6b/18_mapas_lisa_cantonal_regimenes.png`
- `19_gi_star_y_eb_2021_2024` → `reports/figuras/fase6b/19_mapa_gi_star_y_tasa_eb_2021_2024.png`
- `20_moran_scatter_y_provincial` → `reports/figuras/fase6b/20_moran_scatter_y_provincial_2021_2024.png`
