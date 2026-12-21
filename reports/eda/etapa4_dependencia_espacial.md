# Informe Técnico — Fase 6B, Etapa 4: Análisis de Dependencia Espacial

**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  
**Parámetros reproducibles:** `CRS = EPSG:32717` (UTM 17S en metros), `permutaciones = 999`, `semilla = 42`, `alpha = 0.05`, pruebas locales `alternative = two-sided`, ajuste por multiplicidad `Benjamini-Hochberg (FDR-BH)` aplicado tanto a las familias globales como a las locales (`libpysal` + `esda`).

> **Distinción metodológica crítica (Resultados Inferenciales vs. Exploratorios):**
> - **Evidencia inferencial confirmada (escala global tras FDR-BH):** En conjunto, la Etapa 4 ejecuta `90` pruebas globales (`45` de `Moran_Rate` y `45` de `Moran` clásico) que **no son independientes** (comparten ventanas solapadas, dependencia temporal interanual y reespecificaciones de `W`/estimador). Separando hipótesis principales de análisis de sensibilidad y aplicando FDR-BH, la autocorrelación espacial **global cantonal** se confirma en **`15/15` años (`2010–2024`, `p_fdr ≤ 0.0030`)** y en **`3/3` regímenes disjuntos (`p_fdr ≤ 0.0010`)**, manteniéndose incluso bajo la cota conservadora conjunta de `m = 45` (`40/40` pruebas cantonales significativas, `p_fdr ≤ 0.0034`). A escala provincial (`N = 23`), **`0/3` regímenes** son significativos.
> - **Evidencia inferencial confirmada (escala local tras FDR-BH):** Al corregir por pruebas múltiples con Benjamini-Hochberg (`alpha = 0.05`) sobre cada familia de `218` cantones (`23` provincias en escala provincial), **`0` cantones resultan significativos en LISA (`Moran_Local_Rate`)**, **`0` cantones resultan significativos en Getis-Ord `Gi*`** y **`0` provincias resultan significativas en LISA provincial**. En consecuencia, **no se declaran clústeres ni hotspots locales confirmados inferencialmente tras ajuste FDR** bajo la especificación actual (`M = 999`).
> - **Resultados exploratorios nominales (`p_sim < 0.05`, sin ajuste FDR):** Las agrupaciones locales nominales (`lisa_cluster_5pct` y `gi_star_categoria`) se conservan y reportan **estrictamente como patrones exploratorios descriptivos** para orientar la lectura geográfica y el diseño del modelado espacial en la Fase 7, **no como descubrimientos locales confirmados por inferencia múltiple**.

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

## 2. Autocorrelación espacial global: I de Moran, `Moran_Rate` y multiplicidad global (FDR-BH)

> **Justificación de `Moran_Rate` como estimador principal:** Ante el problema de los números pequeños en cantones poco poblados, `Moran_Rate` pondera explícitamente la varianza heterogénea por población (`eventos`, `población`), evitando distorsiones propias de las tasas crudas. El índice `Moran` clásico sobre tasas crudas se conserva como **análisis de sensibilidad por estimador**.

### 2.1 Evolución anual cantonal (`2010–2024`, familia principal `F1`: `Queen`, `m = 15`)

| anio | regimen | homicidios_anio | moran_I_tasa | moran_p_sim_tasa | moran_p_fdr_tasa | moran_rate_I | moran_rate_z_sim | moran_rate_p_sim | moran_rate_p_fdr | sig_moran_rate_fdr_5pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2010 | 2010-2017 | 2,624 | 0.3798 | 0.0010 | 0.0012 | 0.4030 | 9.6200 | 0.0010 | 0.0011 | Sí |
| 2011 | 2010-2017 | 2,343 | 0.3959 | 0.0010 | 0.0012 | 0.4054 | 9.4892 | 0.0010 | 0.0011 | Sí |
| 2012 | 2010-2017 | 1,922 | 0.2340 | 0.0010 | 0.0012 | 0.2325 | 6.2755 | 0.0010 | 0.0011 | Sí |
| 2013 | 2010-2017 | 1,725 | 0.2496 | 0.0010 | 0.0012 | 0.2620 | 6.5381 | 0.0010 | 0.0011 | Sí |
| 2014 | 2010-2017 | 1,307 | 0.1857 | 0.0010 | 0.0012 | 0.2431 | 5.8046 | 0.0010 | 0.0011 | Sí |
| 2015 | 2010-2017 | 1,045 | 0.1313 | 0.0030 | 0.0032 | 0.1799 | 4.5222 | 0.0010 | 0.0011 | Sí |
| 2016 | 2010-2017 | 953 | 0.0571 | 0.0950 | 0.0950 | 0.1363 | 3.1489 | 0.0030 | 0.0030 | Sí |
| 2017 | 2010-2017 | 956 | 0.1857 | 0.0010 | 0.0012 | 0.2584 | 6.3750 | 0.0010 | 0.0011 | Sí |
| 2018 | 2018-2020 | 989 | 0.1837 | 0.0010 | 0.0012 | 0.2718 | 6.6379 | 0.0010 | 0.0011 | Sí |
| 2019 | 2018-2020 | 1,180 | 0.1651 | 0.0010 | 0.0012 | 0.2618 | 6.3401 | 0.0010 | 0.0011 | Sí |
| 2020 | 2018-2020 | 1,362 | 0.2120 | 0.0010 | 0.0012 | 0.3100 | 7.4797 | 0.0010 | 0.0011 | Sí |
| 2021 | 2021-2024 | 2,472 | 0.3186 | 0.0010 | 0.0012 | 0.3280 | 7.6575 | 0.0010 | 0.0011 | Sí |
| 2022 | 2021-2024 | 4,769 | 0.3278 | 0.0010 | 0.0012 | 0.3098 | 7.2757 | 0.0010 | 0.0011 | Sí |
| 2023 | 2021-2024 | 7,957 | 0.4946 | 0.0010 | 0.0012 | 0.4930 | 10.9747 | 0.0010 | 0.0011 | Sí |
| 2024 | 2021-2024 | 6,961 | 0.4689 | 0.0010 | 0.0012 | 0.4681 | 11.3088 | 0.0010 | 0.0011 | Sí |

### 2.2 Cortes temporales y escalas (`regímenes disjuntos` vs. `ventanas solapadas`, `Queen` vs. `KNN-6`)

| escala | corte | matriz_w | rol_hipotesis | familia_fdr_m | homicidios_corte | moran_I_tasa | moran_p_fdr_tasa | moran_rate_I | moran_rate_p_sim | moran_rate_p_fdr | sig_moran_rate_fdr_5pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cantonal_218 | 2010-2017 | queen_cantonal | principal | 3 | 12,875 | 0.4316 | 0.0010 | 0.4331 | 0.0010 | 0.0010 | Sí |
| cantonal_218 | 2010-2017 | knn6_cantonal | sensibilidad_matriz_w | 3 | 12,875 | 0.3605 | 0.0010 | 0.3637 | 0.0010 | 0.0010 | Sí |
| cantonal_218 | 2018-2020 | queen_cantonal | principal | 3 | 3,531 | 0.3238 | 0.0010 | 0.3989 | 0.0010 | 0.0010 | Sí |
| cantonal_218 | 2018-2020 | knn6_cantonal | sensibilidad_matriz_w | 3 | 3,531 | 0.2397 | 0.0010 | 0.2963 | 0.0010 | 0.0010 | Sí |
| cantonal_218 | 2021-2024 | queen_cantonal | principal | 3 | 22,159 | 0.5285 | 0.0010 | 0.5262 | 0.0010 | 0.0010 | Sí |
| cantonal_218 | 2021-2024 | knn6_cantonal | sensibilidad_matriz_w | 3 | 22,159 | 0.4641 | 0.0010 | 0.4605 | 0.0010 | 0.0010 | Sí |
| cantonal_218 | 2010-2024_completo | queen_cantonal | sensibilidad_ventana_solapada | 2 | 38,565 | 0.5350 | 0.0010 | 0.5338 | 0.0010 | 0.0010 | Sí |
| cantonal_218 | 2010-2024_completo | knn6_cantonal | sensibilidad_ventana_solapada | 2 | 38,565 | 0.4647 | 0.0010 | 0.4629 | 0.0010 | 0.0010 | Sí |
| cantonal_218 | plan_2010_2023 | queen_cantonal | sensibilidad_ventana_solapada | 2 | 31,604 | 0.5101 | 0.0010 | 0.5089 | 0.0010 | 0.0010 | Sí |
| cantonal_218 | plan_2010_2023 | knn6_cantonal | sensibilidad_ventana_solapada | 2 | 31,604 | 0.4296 | 0.0010 | 0.4277 | 0.0010 | 0.0010 | Sí |
| provincial_23 | 2010-2017 | queen_provincial | contraste_escala_maup | 3 | 12,875 | 0.0146 | 0.4230 | 0.0143 | 0.2790 | 0.4185 | No |
| provincial_23 | 2018-2020 | queen_provincial | contraste_escala_maup | 3 | 3,531 | -0.0664 | 0.4590 | -0.0680 | 0.4590 | 0.4590 | No |
| provincial_23 | 2021-2024 | queen_provincial | contraste_escala_maup | 3 | 22,159 | 0.1256 | 0.2730 | 0.1253 | 0.0920 | 0.2760 | No |
| provincial_23 | 2010-2024_completo | queen_provincial | sensibilidad_ventana_solapada | 2 | 38,565 | 0.0378 | 0.2600 | 0.0376 | 0.2600 | 0.2600 | No |
| provincial_23 | plan_2010_2023 | queen_provincial | sensibilidad_ventana_solapada | 2 | 31,604 | 0.0266 | 0.2600 | 0.0263 | 0.2290 | 0.2600 | No |

### 2.3 Auditoría de multiplicidad en pruebas globales: hipótesis principales vs. análisis de sensibilidad

- **Por qué las `90` pruebas globales no son `90` hipótesis independientes:**
  1. **Solapamiento temporal:** Los cortes `2010–2024_completo` (`38,565` eventos) y `plan_2010_2023` (`31,604` eventos) agregan exactamente los mismos datos ya evaluados en los `15` años individuales y en los `3` regímenes disjuntos (`2010–2017`, `2018–2020`, `2021–2024`).
  2. **Reespecificación de matriz y estimador sobre los mismos datos:** Replicar las pruebas con `KNN-6` (sensibilidad de vecindad) o con `Moran` clásico sobre tasa cruda (sensibilidad del estimador) evalúa robustez metodológica, no hipótesis independientes nuevas.
  3. **Dependencia serial interanual y agregación geográfica:** Años consecutivos comparten persistencia territorial (`I(1)` demostrada en Etapa 2) y el panel provincial (`23` unidades) es una agregación directa de los `218` cantones.
- **Arquitectura de familias globales adoptada y conveniencia de FDR-BH:** Resulta estadísticamente conveniente aplicar **Benjamini–Hochberg (`FDR-BH`)** dentro de cada familia coherente para controlar la tasa de falsos descubrimientos ante pruebas repetidas:
  - **Familias principales:** `F1` (`cantonal_anual_queen_m15`, `Moran_Rate`, `m = 15`), `F2` (`cantonal_regimenes_disjuntos_queen_m3`, `Moran_Rate`, `m = 3`) y `F3` (`provincial_regimenes_disjuntos_queen_m3`, contraste de escala MAUP, `m = 3`).
  - **Familias de sensibilidad (no independientes de F1–F3):** `KNN-6` (`m = 15` anual y `m = 3` regímenes), `Moran` clásico sobre tasa cruda (`m = 15` y `m = 3`) y ventanas solapadas (`2010–2024_completo` y `plan_2010_2023`, `m = 2`).
  - **Cotas conjuntas conservadoras (sensibilidad omnibus):** Incluso agrupando todas las `45` pruebas `Moran_Rate` (`m = 45`) se confirman **`40/40` pruebas cantonales (`p_fdr ≤ 0.0034`)** y **`0/5` provinciales**; agrupando las `90` pruebas globales (`Moran` + `Moran_Rate`, `m = 90`), **`79/90`** siguen siendo significativas (exactamente las mismas `79` pruebas que bajo significancia nominal; la única prueba cantonal no significativa es `2016` con tasa cruda `Queen`, `p_sim = p_fdr = 0.0950`, que `Moran_Rate` sí confirma en `p_sim = p_fdr = 0.0030`).

| familia | clasificacion | escala | matriz_w | estadistico | m_pruebas | n_sig_nominal_5pct | n_sig_fdr_5pct | p_sim_min | p_sim_max | p_fdr_min | p_fdr_max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cantonal_anual_queen_m15 | principal | cantonal_218 | queen_cantonal | Moran_Rate | 15 | 15 | 15 | 0.0010 | 0.0030 | 0.0011 | 0.0030 |
| cantonal_anual_queen_m15 | sensibilidad_tasa_cruda | cantonal_218 | queen_cantonal | Moran_tasa_cruda | 15 | 14 | 14 | 0.0010 | 0.0950 | 0.0012 | 0.0950 |
| cantonal_anual_knn6_m15 | sensibilidad_matriz_w | cantonal_218 | knn6_cantonal | Moran_Rate | 15 | 15 | 15 | 0.0010 | 0.0010 | 0.0010 | 0.0010 |
| cantonal_anual_knn6_m15 | sensibilidad_matriz_y_tasa | cantonal_218 | knn6_cantonal | Moran_tasa_cruda | 15 | 15 | 15 | 0.0010 | 0.0300 | 0.0014 | 0.0300 |
| cantonal_regimenes_disjuntos_queen_m3 | principal | cantonal_218 | queen_cantonal | Moran_Rate | 3 | 3 | 3 | 0.0010 | 0.0010 | 0.0010 | 0.0010 |
| cantonal_regimenes_disjuntos_queen_m3 | sensibilidad_tasa_cruda | cantonal_218 | queen_cantonal | Moran_tasa_cruda | 3 | 3 | 3 | 0.0010 | 0.0010 | 0.0010 | 0.0010 |
| cantonal_regimenes_disjuntos_knn6_m3 | sensibilidad_matriz_w | cantonal_218 | knn6_cantonal | Moran_Rate | 3 | 3 | 3 | 0.0010 | 0.0010 | 0.0010 | 0.0010 |
| cantonal_regimenes_disjuntos_knn6_m3 | sensibilidad_matriz_y_tasa | cantonal_218 | knn6_cantonal | Moran_tasa_cruda | 3 | 3 | 3 | 0.0010 | 0.0010 | 0.0010 | 0.0010 |
| provincial_regimenes_disjuntos_queen_m3 | contraste_escala_maup | provincial_23 | queen_provincial | Moran_Rate | 3 | 0 | 0 | 0.0920 | 0.4590 | 0.2760 | 0.4590 |
| provincial_regimenes_disjuntos_queen_m3 | sensibilidad_escala_y_tasa | provincial_23 | queen_provincial | Moran_tasa_cruda | 3 | 0 | 0 | 0.0910 | 0.4590 | 0.2730 | 0.4590 |
| cantonal_ventanas_solapadas_queen_m2 | sensibilidad_ventana_solapada | cantonal_218 | queen_cantonal | Moran_Rate | 2 | 2 | 2 | 0.0010 | 0.0010 | 0.0010 | 0.0010 |
| cantonal_ventanas_solapadas_queen_m2 | sensibilidad_ventana_y_tasa | cantonal_218 | queen_cantonal | Moran_tasa_cruda | 2 | 2 | 2 | 0.0010 | 0.0010 | 0.0010 | 0.0010 |
| cantonal_ventanas_solapadas_knn6_m2 | sensibilidad_ventana_y_matriz | cantonal_218 | knn6_cantonal | Moran_Rate | 2 | 2 | 2 | 0.0010 | 0.0010 | 0.0010 | 0.0010 |
| cantonal_ventanas_solapadas_knn6_m2 | sensibilidad_ventana_matriz_tasa | cantonal_218 | knn6_cantonal | Moran_tasa_cruda | 2 | 2 | 2 | 0.0010 | 0.0010 | 0.0010 | 0.0010 |
| provincial_ventanas_solapadas_queen_m2 | sensibilidad_ventana_provincial | provincial_23 | queen_provincial | Moran_Rate | 2 | 0 | 0 | 0.2290 | 0.2600 | 0.2600 | 0.2600 |
| provincial_ventanas_solapadas_queen_m2 | sensibilidad_ventana_prov_tasa | provincial_23 | queen_provincial | Moran_tasa_cruda | 2 | 0 | 0 | 0.2300 | 0.2600 | 0.2600 | 0.2600 |
| cota_conjunta_moran_rate_m45 | sensibilidad_omnibus_conservadora | cantonal_y_provincial | queen_y_knn6 | Moran_Rate | 45 | 40 | 40 | 0.0010 | 0.4590 | 0.0012 | 0.4590 |
| cota_conjunta_todas_pruebas_globales_m90 | sensibilidad_omnibus_conservadora | cantonal_y_provincial | queen_y_knn6 | Moran_y_Moran_Rate | 90 | 79 | 79 | 0.0010 | 0.4590 | 0.0012 | 0.4590 |

---

## 3. Auditoría de pruebas múltiples locales (FDR-BH) y definición de familias de hipótesis

### 3.1 Definición y justificación de la familia primaria local

- **Familia primaria local adoptada:** **Por corte temporal y por estadístico espacial** (`m = 218` pruebas simultáneas por corte en LISA cantonal; `m = 218` por corte en Getis-Ord `Gi*` cantonal; `m = 23` por corte en LISA provincial).
- **Fundamento estadístico y sustantivo:**
  1. Cada régimen temporal (`2010–2017`, `2018–2020`, `2021–2024`) corresponde a un régimen estructural distinto (confirmado en las Etapas 1–2) y plantea una pregunta cartográfica independiente (mapa local del régimen), acorde con la práctica estándar en econometría espacial local (Anselin, 1995; Caldas de Castro y Singer, 2006).
  2. El corte `2010–2024_completo` es la **unión agregada** de los tres regímenes disjuntos; agrupar los cuatro cortes en una única familia de `872` pruebas (`4 × 218`) duplicaría la información de los mismos `38,565` homicidios e introduciría dependencia redundante artificial.
  3. `Moran_Local_Rate` (autocorrelación espacial local bivariada entre unidad y vecindario) y Getis-Ord `Gi*` (concentración espacial local de tasas suavizadas) contrastan hipótesis nulas distintas, por lo que forman familias separadas.
- **Verificación de neutralidad (sin sesgo de selección por significancia):** La familia por corte (`m = 218`) **no** fue elegida para obtener más resultados significativos. Como muestra la auditoría de sensibilidad inferior, bajo **las tres definiciones posibles** (`m = 218` por corte, `m = 654` sobre los 3 regímenes disjuntos y `m = 872` sobre los 4 cortes), el número de cantones que supera FDR-BH al 5% es exactamente el mismo:
  - *Sensibilidad `m = 654` (3 regímenes disjuntos):* LISA FDR<0.05 = **`0`** (`p_fdr_min = 0.0755`); `Gi*` FDR<0.05 = **`0`** (`p_fdr_min = 0.0818`).
  - *Sensibilidad `m = 872` (4 cortes conjuntos):* LISA FDR<0.05 = **`0`** (`p_fdr_min = 0.0688`); `Gi*` FDR<0.05 = **`0`** (`p_fdr_min = 0.0769`).
- **Limitación de resolución discreta de permutaciones (`M = 999`):** Con `M = 999` permutaciones y prueba bilateral (`alternative = two-sided`), el valor `p_sim` discreto mínimo alcanzable en `esda` es `0.003` (en `2021–2024`, `12` cantones alcanzan exactamente ese piso en LISA, arrojando `p_fdr = 0.003 × 218 / 12 = 0.0545 > 0.05`, y `6` cantones en `Gi*`, arrojando `p_fdr_min = 0.0898 > 0.05`). Esta cota discreta limita la potencia bajo FDR con `M = 999`; no obstante, manteniendo intacta la especificación reproducible de la Fase 6B, se reporta con rigor que **ningún cantón supera el umbral inferencial FDR del 5%**.

### 3.2 Tabla de auditoría local: significancia nominal (`p_sim < 0.05`) vs. inferencial ajustada (`FDR-BH < 0.05`)

| corte | familia_m | lisa_n_sig_nominal_5pct | lisa_n_sig_fdr_5pct | lisa_p_sim_min | lisa_p_fdr_min | gi_n_sig_nominal_5pct | gi_n_sig_fdr_5pct | gi_p_sim_min | gi_p_fdr_min |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2010-2017 | 218 | 44 | 0 | 0.0030 | 0.1526 | 45 | 0 | 0.0030 | 0.1211 |
| 2018-2020 | 218 | 42 | 0 | 0.0030 | 0.0654 | 47 | 0 | 0.0030 | 0.0503 |
| 2021-2024 | 218 | 67 | 0 | 0.0030 | 0.0545 | 67 | 0 | 0.0030 | 0.0898 |
| 2010-2024_completo | 218 | 67 | 0 | 0.0030 | 0.0545 | 64 | 0 | 0.0030 | 0.0654 |

---

## 4. Análisis espacial local: contraste entre patrones exploratorios nominales y resultados inferenciales FDR-BH

### 4.1 LISA cantonal (`Moran_Local_Rate`): distribución nominal exploratoria vs. inferencial FDR-BH

| corte | cluster_lisa | n_cantones | pct_cantones | homicidios | pct_homicidios | tasa_eb_mediana_100k | n_cantones_fdr | pct_cantones_fdr | homicidios_fdr | pct_homicidios_fdr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2010-2017 | HH | 13 | 5.9600 | 1,286 | 9.9900 | 22.0210 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2017 | LL | 29 | 13.3000 | 436 | 3.3900 | 4.2820 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2017 | HL | 1 | 0.4600 | 3 | 0.0200 | 14.1770 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2017 | LH | 1 | 0.4600 | 5 | 0.0400 | 4.4690 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2017 | NS | 174 | 79.8200 | 11,145 | 86.5600 | 6.8280 | 218 | 100.0000 | 12,875 | 100.0000 |
| 2018-2020 | HH | 10 | 4.5900 | 226 | 6.4000 | 12.0350 | 0 | 0.0000 | 0 | 0.0000 |
| 2018-2020 | LL | 27 | 12.3900 | 95 | 2.6900 | 4.1110 | 0 | 0.0000 | 0 | 0.0000 |
| 2018-2020 | HL | 4 | 1.8300 | 54 | 1.5300 | 8.3260 | 0 | 0.0000 | 0 | 0.0000 |
| 2018-2020 | LH | 1 | 0.4600 | 7 | 0.2000 | 5.7440 | 0 | 0.0000 | 0 | 0.0000 |
| 2018-2020 | NS | 176 | 80.7300 | 3,149 | 89.1800 | 5.6860 | 218 | 100.0000 | 3,531 | 100.0000 |
| 2021-2024 | HH | 22 | 10.0900 | 11,569 | 52.2100 | 53.4370 | 0 | 0.0000 | 0 | 0.0000 |
| 2021-2024 | LL | 44 | 20.1800 | 1,300 | 5.8700 | 5.2260 | 0 | 0.0000 | 0 | 0.0000 |
| 2021-2024 | HL | 0 | 0.0000 | 0 | 0.0000 | — | 0 | 0.0000 | 0 | 0.0000 |
| 2021-2024 | LH | 1 | 0.4600 | 18 | 0.0800 | 12.4070 | 0 | 0.0000 | 0 | 0.0000 |
| 2021-2024 | NS | 151 | 69.2700 | 9,272 | 41.8400 | 12.1920 | 218 | 100.0000 | 22,159 | 100.0000 |
| 2010-2024_completo | HH | 23 | 10.5500 | 17,544 | 45.4900 | 25.7210 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2024_completo | LL | 41 | 18.8100 | 3,745 | 9.7100 | 3.7260 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2024_completo | HL | 1 | 0.4600 | 4 | 0.0100 | 13.4700 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2024_completo | LH | 2 | 0.9200 | 69 | 0.1800 | 9.8640 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2024_completo | NS | 151 | 69.2700 | 17,203 | 44.6100 | 7.8510 | 218 | 100.0000 | 38,565 | 100.0000 |

### 4.2 Getis-Ord `Gi*` cantonal (sobre tasa EB): distribución nominal exploratoria vs. inferencial FDR-BH

| corte | categoria_gi_star | n_cantones_nominal | pct_cantones_nominal | homicidios_nominal | pct_homicidios_nominal | n_cantones_fdr | pct_cantones_fdr | homicidios_fdr | pct_homicidios_fdr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2010-2017 | Hotspot (99%) | 4 | 1.8300 | 661 | 5.1300 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2017 | Hotspot (95%) | 13 | 5.9600 | 1,056 | 8.2000 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2017 | Coldspot (95%) | 20 | 9.1700 | 203 | 1.5800 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2017 | Coldspot (99%) | 8 | 3.6700 | 218 | 1.6900 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2017 | NS | 173 | 79.3600 | 10,737 | 83.3900 | 218 | 100.0000 | 12,875 | 100.0000 |
| 2018-2020 | Hotspot (99%) | 5 | 2.2900 | 135 | 3.8200 | 0 | 0.0000 | 0 | 0.0000 |
| 2018-2020 | Hotspot (95%) | 10 | 4.5900 | 232 | 6.5700 | 0 | 0.0000 | 0 | 0.0000 |
| 2018-2020 | Coldspot (95%) | 17 | 7.8000 | 21 | 0.5900 | 0 | 0.0000 | 0 | 0.0000 |
| 2018-2020 | Coldspot (99%) | 15 | 6.8800 | 135 | 3.8200 | 0 | 0.0000 | 0 | 0.0000 |
| 2018-2020 | NS | 171 | 78.4400 | 3,008 | 85.1900 | 218 | 100.0000 | 3,531 | 100.0000 |
| 2021-2024 | Hotspot (99%) | 10 | 4.5900 | 9,514 | 42.9400 | 0 | 0.0000 | 0 | 0.0000 |
| 2021-2024 | Hotspot (95%) | 11 | 5.0500 | 1,691 | 7.6300 | 0 | 0.0000 | 0 | 0.0000 |
| 2021-2024 | Coldspot (95%) | 38 | 17.4300 | 318 | 1.4400 | 0 | 0.0000 | 0 | 0.0000 |
| 2021-2024 | Coldspot (99%) | 8 | 3.6700 | 990 | 4.4700 | 0 | 0.0000 | 0 | 0.0000 |
| 2021-2024 | NS | 151 | 69.2700 | 9,646 | 43.5300 | 218 | 100.0000 | 22,159 | 100.0000 |
| 2010-2024_completo | Hotspot (99%) | 7 | 3.2100 | 11,737 | 30.4300 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2024_completo | Hotspot (95%) | 14 | 6.4200 | 5,064 | 13.1300 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2024_completo | Coldspot (95%) | 24 | 11.0100 | 341 | 0.8800 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2024_completo | Coldspot (99%) | 19 | 8.7200 | 783 | 2.0300 | 0 | 0.0000 | 0 | 0.0000 |
| 2010-2024_completo | NS | 154 | 70.6400 | 20,640 | 53.5200 | 218 | 100.0000 | 38,565 | 100.0000 |

### 4.3 Patrón exploratorio nominal `HH` en el régimen `2021–2024` (sin confirmación inferencial FDR; top 20 por homicidios)

> **Advertencia inferencial:** Los `22` cantones clasificados como `HH` nominal (`p_sim < 0.05`, `52.21%` de los homicidios del régimen `2021–2024`) **NO superan el umbral `p_fdr < 0.05`** (`lisa_cluster_fdr_5pct = NS` y `gi_star_categoria_fdr = NS` en todos los casos). Se reportan únicamente como caracterización exploratoria del corredor de alta incidencia, no como clústeres o hotspots confirmados inferencialmente tras ajuste por pruebas múltiples.

| dpa_canton | provincia_etiqueta | canton_etiqueta | homicidios | tasa_anual_media_100k | tasa_eb_100k | lisa_p_sim | lisa_p_fdr | lisa_cluster_fdr_5pct | gi_star_categoria | gi_star_p_fdr | gi_star_categoria_fdr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0901 | Guayas | Guayaquil | 6,535 | 55.9182 | 55.9093 | 0.0030 | 0.0545 | NS | Hotspot (99%) | 0.0898 | NS |
| 0907 | Guayas | Durán | 1,122 | 87.8293 | 87.6440 | 0.0090 | 0.0727 | NS | Hotspot (99%) | 0.0898 | NS |
| 0701 | El Oro | Machala | 678 | 53.4000 | 53.3269 | 0.0370 | 0.1367 | NS | Hotspot (95%) | 0.1488 | NS |
| 1205 | Los Ríos | Quevedo | 631 | 71.4218 | 71.2317 | 0.0070 | 0.0694 | NS | Hotspot (99%) | 0.0898 | NS |
| 0911 | Guayas | Naranjal | 357 | 98.6897 | 97.9161 | 0.0030 | 0.0545 | NS | Hotspot (99%) | 0.0898 | NS |
| 0910 | Guayas | Milagro | 345 | 40.5291 | 40.4833 | 0.0490 | 0.1594 | NS | NS | 0.1954 | NS |
| 1204 | Los Ríos | Puebloviejo | 267 | 148.8427 | 146.1549 | 0.0110 | 0.0774 | NS | Hotspot (95%) | 0.1174 | NS |
| 0920 | Guayas | San Jacinto De Yaguachi | 210 | 68.4514 | 67.9490 | 0.0070 | 0.0694 | NS | Hotspot (99%) | 0.0898 | NS |
| 1207 | Los Ríos | Ventanas | 180 | 57.1467 | 56.8057 | 0.0030 | 0.0545 | NS | Hotspot (99%) | 0.0898 | NS |
| 0706 | El Oro | El Guabo | 167 | 66.5800 | 65.9982 | 0.0050 | 0.0606 | NS | Hotspot (99%) | 0.0898 | NS |
| 0908 | Guayas | El Empalme | 149 | 42.7191 | 42.5823 | 0.0230 | 0.1045 | NS | Hotspot (95%) | 0.1325 | NS |
| 1208 | Los Ríos | Vinces | 145 | 42.3570 | 42.2220 | 0.0030 | 0.0545 | NS | Hotspot (99%) | 0.0898 | NS |
| 0916 | Guayas | Samborondón | 124 | 30.0230 | 30.0349 | 0.0250 | 0.1112 | NS | Hotspot (95%) | 0.1174 | NS |
| 0909 | Guayas | El Triunfo | 123 | 48.1432 | 47.8696 | 0.0130 | 0.0787 | NS | Hotspot (95%) | 0.1090 | NS |
| 0115 | Azuay | Camilo Ponce Enríquez | 116 | 120.6988 | 116.9563 | 0.0090 | 0.0727 | NS | Hotspot (95%) | 0.1308 | NS |
| 0903 | Guayas | Balao | 96 | 88.8132 | 86.6613 | 0.0030 | 0.0545 | NS | Hotspot (99%) | 0.0898 | NS |
| 1212 | Los Ríos | Mocache | 79 | 45.0749 | 44.7507 | 0.0090 | 0.0727 | NS | Hotspot (95%) | 0.1043 | NS |
| 1202 | Los Ríos | Baba | 71 | 37.2962 | 37.1649 | 0.0030 | 0.0545 | NS | Hotspot (99%) | 0.0898 | NS |
| 1206 | Los Ríos | Urdaneta | 70 | 50.0762 | 49.5264 | 0.0070 | 0.0694 | NS | Hotspot (95%) | 0.1043 | NS |
| 0902 | Guayas | Alfredo Baquerizo Moreno (Juján) | 58 | 54.4264 | 53.5470 | 0.0410 | 0.1419 | NS | Hotspot (95%) | 0.1533 | NS |

### 4.4 Contraste a escala provincial (`2021–2024`, 23 provincias — nominal vs. FDR-BH)

> **Nota metodológica:** Con `N = 23` provincias la potencia estadística local es reducida; además, tras el ajuste FDR-BH sobre la familia de `23` provincias, **`0` provincias resultan significativas** (`lisa_cluster_fdr_5pct = NS` en los cuatro cortes).

| dpa_provin | provincia_etiqueta | homicidios | tasa_anual_media_100k | tasa_eb_100k | lisa_Is | lisa_p_sim | lisa_p_fdr | lisa_cluster_5pct | lisa_cluster_fdr_5pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 12 | Los Ríos | 2,414 | 63.0235 | 62.9725 | 0.3497 | 0.4630 | 0.8475 | NS | NS |
| 08 | Esmeraldas | 1,420 | 59.4378 | 59.3653 | -0.6174 | 0.4790 | 0.8475 | NS | NS |
| 09 | Guayas | 10,181 | 54.5172 | 54.5095 | 0.5954 | 0.1050 | 0.4629 | NS | NS |
| 07 | El Oro | 1,590 | 53.4758 | 53.4298 | -0.0130 | 0.9520 | 0.9770 | NS | NS |
| 21 | Sucumbíos | 371 | 44.8847 | 44.7837 | -0.6445 | 0.1490 | 0.4629 | NS | NS |
| 13 | Manabí | 2,528 | 37.6534 | 37.6475 | 0.8826 | 0.0030 | 0.0690 | HH | NS |
| 24 | Santa Elena | 601 | 37.5578 | 37.5335 | 0.8203 | 0.1350 | 0.4629 | NS | NS |
| 03 | Cañar | 310 | 32.6188 | 32.6098 | -0.0145 | 0.9410 | 0.9770 | NS | NS |
| 22 | Orellana | 196 | 26.0903 | 26.1318 | -0.0091 | 0.8690 | 0.9770 | NS | NS |
| 23 | Santo Domingo de los Tsáchilas | 494 | 23.9245 | 23.9461 | 0.0340 | 0.1610 | 0.4629 | NS | NS |
| 16 | Pastaza | 48 | 10.3485 | 10.6213 | 0.2997 | 0.2430 | 0.5819 | NS | NS |
| 15 | Napo | 51 | 9.3937 | 9.6378 | 0.1802 | 0.3930 | 0.8217 | NS | NS |
| 02 | Bolívar | 73 | 8.8875 | 9.0532 | -0.1355 | 0.6690 | 0.9051 | NS | NS |
| 01 | Azuay | 279 | 8.4254 | 8.4676 | -0.0192 | 0.9770 | 0.9770 | NS | NS |
| 14 | Morona Santiago | 62 | 7.7039 | 7.8820 | 0.5567 | 0.0330 | 0.2530 | LL | NS |

---

## 5. Implicación para el modelado espaciotemporal (Fase 7)

- **Evidencia inferencial sólida para incorporar estructura espacial global:** La autocorrelación espacial **global** cantonal (`Moran_Rate I > 0`, significativa tras FDR-BH en `15/15` años, `3/3` regímenes disjuntos y `40/40` pruebas cantonales incluso bajo la cota conjunta `m = 45`) confirma inferencialmente que los cantones **no son observaciones espacialmente independientes**.
- **Lectura cautelosa de la escala local:** Aunque los mapas locales nominales (`p_sim < 0.05`) sugieren de forma exploratoria una fuerte concentración en el eje costero (`Guayas–Los Ríos–El Oro`), **ningún cantón individual queda confirmado inferencialmente tras FDR-BH con `M = 999`**. Por tanto, la Fase 7 debe introducir estructura espacial **a nivel de todo el sistema de 218 cantones** (matriz `W` topológica, rezagos espaciales `W · y`, efectos aleatorios espaciales o modelos espaciotemporales de conteo con *offset* poblacional), evitando decisiones de modelado basadas en etiquetas locales nominales tratadas como certeza inferencial.

---

## 6. Artefactos generados en la Etapa 4

### Tablas reproducibles (`reports/eda/tablas_fase6b/`)

- `e4_auditoria_moran_global_fdr.csv`
- `e4_diagnostico_matrices_w.csv`
- `e4_lisa_provincial_regimenes.csv`
- `e4_lisa_y_gi_cantonal_regimenes.csv`
- `e4_moran_global_anual_cantonal.csv`
- `e4_moran_global_regimenes.csv`
- `e4_resumen_clusters_lisa_por_regimen.csv`
- `e4_resumen_gi_star_por_regimen.csv`
- `e4_metadatos_validacion.json`

### Figuras en alta resolución 300 DPI (`reports/figuras/fase6b/`)

- `17_evolucion_moran_global` → `reports/figuras/fase6b/17_evolucion_moran_global_2010_2024.png`
- `18_mapas_lisa_regimenes` → `reports/figuras/fase6b/18_mapas_lisa_cantonal_regimenes.png`
- `19_gi_star_y_eb_2021_2024` → `reports/figuras/fase6b/19_mapa_gi_star_y_tasa_eb_2021_2024.png`
- `20_moran_scatter_y_provincial` → `reports/figuras/fase6b/20_moran_scatter_y_provincial_2021_2024.png`
