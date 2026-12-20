# Informe Técnico — Fase 6B, Etapa 3: Relaciones Multivariables

**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  
**Advertencia metodológica:** Ninguna correlación (contemporánea, con rezagos o prueba de Granger) implica causalidad estructural. Los insumos de Fase 6A se consumen estrictamente en modo solo lectura sin replicar covariables macro sobre los 218 cantones.

---

## 1. Correlaciones Pearson y Spearman (Niveles vs. Primeras Diferencias `Δ1`)

### 1.1 Escala Nacional (`panel_nacional_mensual.parquet`, n = 180; ajuste FDR Benjamini-Hochberg)

| transformacion | variable | pearson_r | pearson_p_fdr | spearman_rho | spearman_p_fdr | sig_pearson_fdr_5pct |
| --- | --- | --- | --- | --- | --- | --- |
| nivel | ipc_general | 0.3418 | 0.0000 | 0.1590 | 0.0440 | Sí |
| nivel | ipc_general_var_mensual_pct | 0.0056 | 0.9405 | 0.2054 | 0.0094 | No |
| nivel | ipc_general_var_anual_pct | 0.1459 | 0.0824 | 0.3452 | 0.0000 | No |
| nivel | ipc_alimentos | 0.4488 | 0.0000 | 0.1021 | 0.1818 | Sí |
| nivel | ipc_alimentos_var_anual_pct | 0.3352 | 0.0000 | 0.4650 | 0.0000 | Sí |
| nivel | empleo_domestico | -0.7069 | 0.0000 | -0.8308 | 0.0000 | Sí |
| nivel | razon_empleo_formal_sin_ssc_poblacion_nac | -0.3012 | 0.0001 | -0.5693 | 0.0000 | Sí |
| nivel | participacion_empleo_joven_sin_ssc_pct | -0.3870 | 0.0000 | -0.1252 | 0.1107 | Sí |
| nivel | salario_promedio_real | 0.3547 | 0.0000 | 0.1961 | 0.0128 | Sí |
| nivel | masa_salarial_real | 0.1418 | 0.0824 | 0.0559 | 0.4559 | No |
| diff1 | ipc_general | -0.0259 | 0.9915 | -0.0045 | 0.9523 | No |
| diff1 | ipc_general_var_mensual_pct | -0.0184 | 0.9915 | -0.0065 | 0.9523 | No |
| diff1 | ipc_general_var_anual_pct | -0.0415 | 0.9915 | -0.0411 | 0.9523 | No |
| diff1 | ipc_alimentos | 0.0008 | 0.9915 | 0.0198 | 0.9523 | No |
| diff1 | ipc_alimentos_var_anual_pct | -0.0535 | 0.9915 | -0.0393 | 0.9523 | No |
| diff1 | empleo_domestico | -0.0939 | 0.9915 | -0.0782 | 0.9523 | No |
| diff1 | razon_empleo_formal_sin_ssc_poblacion_nac | 0.0380 | 0.9915 | -0.0254 | 0.9523 | No |
| diff1 | participacion_empleo_joven_sin_ssc_pct | 0.0768 | 0.9915 | 0.0502 | 0.9523 | No |
| diff1 | salario_promedio_real | 0.0416 | 0.9915 | -0.0152 | 0.9523 | No |
| diff1 | masa_salarial_real | 0.0454 | 0.9915 | -0.0257 | 0.9523 | No |

**Hallazgo central (riesgo de correlación espuria):**
- En **niveles**, varias variables macroeconómicas muestran correlaciones aparentemente significativas con la tasa de homicidios (ej. `empleo_domestico`, `ipc_alimentos`, `participacion_empleo_joven_sin_ssc_pct`, `salario_promedio_real`).
- Al diferenciar las series (**`Δ1`**) para remover la no estacionariedad `I(1)` demostrada en la Etapa 2, **todas las correlaciones contemporáneas colapsan cerca de cero y ninguna resulta significativa tras corrección FDR (`p_fdr >= 0.05`)**, confirmando que la asociación contemporánea en niveles responde primordialmente a tendencias compartidas.

### 1.2 Escala Provincial (`panel_provincial_mensual.parquet`, 23 × 180 = 4,140): Between vs. Within

**Descomposición de varianza:**

| variable | std_total | std_between | std_within | pct_varianza_between | pct_varianza_within |
| --- | --- | --- | --- | --- | --- |
| tasa_mensual_no_anualizada_100k | 1.5055 | 0.7770 | 1.2895 | 26.6400 | 73.3600 |
| homicidios | 27.4391 | 17.6251 | 21.0300 | 41.2600 | 58.7400 |
| poblacion | 983,090.22 | 979,447.58 | 84,550.70 | 99.2600 | 0.7400 |
| empleo_formal_privado_publico | 231,414.81 | 230,051.29 | 25,084.22 | 98.8300 | 1.1700 |
| empleo_privado | 195,038.84 | 193,907.67 | 20,975.40 | 98.8400 | 1.1600 |
| empleo_publico | 37,492.75 | 37,181.16 | 4,823.69 | 98.3400 | 1.6600 |
| razon_empleo_formal_priv_pub_poblacion | 0.0552 | 0.0535 | 0.0135 | 93.9800 | 6.0200 |
| participacion_empleo_privado_pct | 15.4084 | 15.0117 | 3.4739 | 94.9200 | 5.0800 |

**Correlaciones contra `tasa_mensual_no_anualizada_100k` según vista de panel:**

| vista_panel | variable | n | pearson_r | pearson_p_fdr | spearman_rho | spearman_p_fdr |
| --- | --- | --- | --- | --- | --- | --- |
| pooled | poblacion | 4,140 | 0.1309 | 0.0000 | 0.2725 | 0.0000 |
| pooled | empleo_formal_privado_publico | 4,140 | 0.0371 | 0.0204 | 0.1737 | 0.0000 |
| pooled | empleo_privado | 4,140 | 0.0381 | 0.0204 | 0.1760 | 0.0000 |
| pooled | empleo_publico | 4,140 | 0.0307 | 0.0484 | 0.1816 | 0.0000 |
| pooled | razon_empleo_formal_priv_pub_poblacion | 4,140 | -0.1155 | 0.0000 | -0.1467 | 0.0000 |
| pooled | participacion_empleo_privado_pct | 4,140 | 0.0541 | 0.0010 | 0.1377 | 0.0000 |
| between_23_prov | poblacion | 23 | 0.2287 | 0.8309 | 0.2708 | 0.6344 |
| between_23_prov | empleo_formal_privado_publico | 23 | 0.0625 | 0.8309 | 0.1374 | 0.6384 |
| between_23_prov | empleo_privado | 23 | 0.0651 | 0.8309 | 0.1413 | 0.6384 |
| between_23_prov | empleo_publico | 23 | 0.0471 | 0.8309 | 0.1611 | 0.6384 |
| between_23_prov | razon_empleo_formal_priv_pub_poblacion | 23 | -0.2215 | 0.8309 | -0.3024 | 0.6344 |
| between_23_prov | participacion_empleo_privado_pct | 23 | 0.1163 | 0.8309 | 0.0968 | 0.6603 |
| within_efectos_fijos | poblacion | 4,140 | 0.1811 | 0.0000 | 0.0601 | 0.0002 |
| within_efectos_fijos | empleo_formal_privado_publico | 4,140 | 0.0542 | 0.0010 | -0.0636 | 0.0001 |
| within_efectos_fijos | empleo_privado | 4,140 | 0.0512 | 0.0015 | -0.0755 | 0.0000 |
| within_efectos_fijos | empleo_publico | 4,140 | 0.0595 | 0.0004 | -0.0126 | 0.4160 |
| within_efectos_fijos | razon_empleo_formal_priv_pub_poblacion | 4,140 | -0.0224 | 0.1490 | -0.1111 | 0.0000 |
| within_efectos_fijos | participacion_empleo_privado_pct | 4,140 | -0.0229 | 0.1490 | -0.0589 | 0.0002 |
| diff1_intra_provincia | poblacion | 4,117 | -0.0141 | 0.8228 | -0.0224 | 0.9064 |
| diff1_intra_provincia | empleo_formal_privado_publico | 4,117 | 0.0042 | 0.8228 | 0.0092 | 0.9419 |
| diff1_intra_provincia | empleo_privado | 4,117 | 0.0035 | 0.8228 | 0.0048 | 0.9419 |
| diff1_intra_provincia | empleo_publico | 4,117 | 0.0036 | 0.8228 | 0.0012 | 0.9419 |
| diff1_intra_provincia | razon_empleo_formal_priv_pub_poblacion | 4,117 | 0.0189 | 0.8228 | 0.0118 | 0.9419 |
| diff1_intra_provincia | participacion_empleo_privado_pct | 4,117 | 0.0053 | 0.8228 | -0.0011 | 0.9419 |

---

## 2. Diagnóstico de multicolinealidad (VIF) y selección parsimoniosa

| escala | escenario | paso_depuracion | variable | vif | clasificacion_vif | eliminada_en_este_paso |
| --- | --- | --- | --- | --- | --- | --- |
| nacional | 01_redundante_niveles | 0 | salario_promedio_nominal | 12,554.64 | severa (>=10) | No |
| nacional | 01_redundante_niveles | 0 | masa_salarial_real | 4,807.22 | severa (>=10) | No |
| nacional | 01_redundante_niveles | 0 | ipc_general | 3,975.48 | severa (>=10) | No |
| nacional | 01_redundante_niveles | 0 | empleo_formal_sin_ssc | 2,638.18 | severa (>=10) | No |
| nacional | 01_redundante_niveles | 0 | salario_promedio_real | 884.7200 | severa (>=10) | No |
| nacional | 01_redundante_niveles | 0 | ipc_alimentos | 99.7900 | severa (>=10) | No |
| nacional | 01_redundante_niveles | 0 | empleo_joven_18_29_sin_ssc | 40.6000 | severa (>=10) | No |
| nacional | 02_nucleo_niveles_iterativo | 0 | participacion_empleo_joven_sin_ssc_pct | 14.9300 | severa (>=10) | Sí |
| nacional | 02_nucleo_niveles_iterativo | 0 | salario_promedio_real | 13.0500 | severa (>=10) | No |
| nacional | 02_nucleo_niveles_iterativo | 0 | ipc_general_var_anual_pct | 8.7600 | moderada (5-10) | No |
| nacional | 02_nucleo_niveles_iterativo | 0 | ipc_alimentos_var_anual_pct | 5.6900 | moderada (5-10) | No |
| nacional | 02_nucleo_niveles_iterativo | 0 | razon_empleo_formal_sin_ssc_poblacion_nac | 1.9400 | aceptable (<5) | No |
| nacional | 02_nucleo_niveles_iterativo | 0 | ipc_general_var_mensual_pct | 1.2800 | aceptable (<5) | No |
| nacional | 02_nucleo_niveles_iterativo | 1 | ipc_general_var_anual_pct | 7.3900 | moderada (5-10) | Sí |
| nacional | 02_nucleo_niveles_iterativo | 1 | ipc_alimentos_var_anual_pct | 5.1800 | moderada (5-10) | No |
| nacional | 02_nucleo_niveles_iterativo | 1 | salario_promedio_real | 1.9900 | aceptable (<5) | No |
| nacional | 02_nucleo_niveles_iterativo | 1 | razon_empleo_formal_sin_ssc_poblacion_nac | 1.2900 | aceptable (<5) | No |
| nacional | 02_nucleo_niveles_iterativo | 1 | ipc_general_var_mensual_pct | 1.2800 | aceptable (<5) | No |
| nacional | 02_nucleo_niveles_iterativo | 2 | ipc_alimentos_var_anual_pct | 1.3500 | aceptable (<5) | No |
| nacional | 02_nucleo_niveles_iterativo | 2 | salario_promedio_real | 1.3100 | aceptable (<5) | No |
| nacional | 02_nucleo_niveles_iterativo | 2 | ipc_general_var_mensual_pct | 1.2000 | aceptable (<5) | No |
| nacional | 02_nucleo_niveles_iterativo | 2 | razon_empleo_formal_sin_ssc_poblacion_nac | 1.0400 | aceptable (<5) | No |
| nacional | 03_nucleo_diff1_iterativo | 0 | ipc_general_var_anual_pct | 3.3000 | aceptable (<5) | No |
| nacional | 03_nucleo_diff1_iterativo | 0 | ipc_alimentos_var_anual_pct | 2.8600 | aceptable (<5) | No |
| nacional | 03_nucleo_diff1_iterativo | 0 | razon_empleo_formal_sin_ssc_poblacion_nac | 2.5700 | aceptable (<5) | No |
| nacional | 03_nucleo_diff1_iterativo | 0 | participacion_empleo_joven_sin_ssc_pct | 2.3700 | aceptable (<5) | No |
| nacional | 03_nucleo_diff1_iterativo | 0 | ipc_general_var_mensual_pct | 1.3100 | aceptable (<5) | No |
| nacional | 03_nucleo_diff1_iterativo | 0 | salario_promedio_real | 1.2200 | aceptable (<5) | No |
| provincial | 04_todas_pooled_colineal | 0 | empleo_formal_privado_publico | ∞ | colinealidad_exacta | No |
| provincial | 04_todas_pooled_colineal | 0 | empleo_privado | ∞ | colinealidad_exacta | No |
| provincial | 04_todas_pooled_colineal | 0 | empleo_publico | ∞ | colinealidad_exacta | No |
| provincial | 04_todas_pooled_colineal | 0 | razon_empleo_formal_priv_pub_poblacion | 3.4900 | aceptable (<5) | No |
| provincial | 04_todas_pooled_colineal | 0 | participacion_empleo_privado_pct | 1.6500 | aceptable (<5) | No |
| provincial | 05_limpias_pooled | 0 | razon_empleo_formal_priv_pub_poblacion | 1.5500 | aceptable (<5) | No |
| provincial | 05_limpias_pooled | 0 | participacion_empleo_privado_pct | 1.5500 | aceptable (<5) | No |
| provincial | 06_limpias_within | 0 | razon_empleo_formal_priv_pub_poblacion | 1.5100 | aceptable (<5) | No |
| provincial | 06_limpias_within | 0 | participacion_empleo_privado_pct | 1.5100 | aceptable (<5) | No |
| provincial | 07_limpias_diff1_intra | 0 | razon_empleo_formal_priv_pub_poblacion | 1.0200 | aceptable (<5) | No |
| provincial | 07_limpias_diff1_intra | 0 | participacion_empleo_privado_pct | 1.0200 | aceptable (<5) | No |

**Conjuntos depurados (`VIF < 5.0`):**
- **Nacional en niveles (tras depuración iterativa):** `['ipc_general_var_mensual_pct', 'ipc_alimentos_var_anual_pct', 'razon_empleo_formal_sin_ssc_poblacion_nac', 'salario_promedio_real']`.
- **Nacional en primeras diferencias (`Δ1`):** `['ipc_general_var_mensual_pct', 'ipc_general_var_anual_pct', 'ipc_alimentos_var_anual_pct', 'razon_empleo_formal_sin_ssc_poblacion_nac', 'participacion_empleo_joven_sin_ssc_pct', 'salario_promedio_real']` (al remover tendencias comunes, el bloque completo queda libre de colinealidad severa).
- **Provincial limpio (`pooled`, `within` y `Δ1`):** `['razon_empleo_formal_priv_pub_poblacion', 'participacion_empleo_privado_pct']` (se excluyen las plazas absolutas `empleo_formal_privado_publico = privado + publico` cuya identidad contable produce `VIF = ∞`).

---

## 3. Análisis de rezagos temporales (`lags k = 1..12`, sin *data leakage*)

### 3.1 Mejor rezago CCF por covariable nacional (`X_{t-k}` → `Δ1 Tasa_t`)

| metodo | variable_x | rezago_k_meses | ccf_pearson | p_pearson | p_pearson_fdr | supera_banda_95 | sig_fdr_5pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| diff1 | ipc_alimentos_var_anual_pct | 5 | -0.2633 | 0.0004 | 0.0322 | Sí | Sí |
| diff1 | ipc_general_var_anual_pct | 12 | 0.1418 | 0.0676 | 0.9293 | No | No |
| diff1 | ipc_general_var_mensual_pct | 7 | -0.1236 | 0.1062 | 0.9293 | No | No |
| diff1 | participacion_empleo_joven_sin_ssc_pct | 11 | 0.1015 | 0.1905 | 0.9293 | No | No |
| diff1 | razon_empleo_formal_sin_ssc_poblacion_nac | 8 | -0.0801 | 0.2977 | 0.9293 | No | No |
| diff1 | salario_promedio_real | 2 | -0.1328 | 0.0781 | 0.9293 | No | No |
| preblanqueo_ar | ipc_alimentos_var_anual_pct | 5 | -0.2562 | 0.0008 | 0.0576 | Sí | No |
| preblanqueo_ar | ipc_general_var_anual_pct | 12 | 0.1646 | 0.0346 | 0.8244 | Sí | No |
| preblanqueo_ar | ipc_general_var_mensual_pct | 3 | 0.1389 | 0.0708 | 0.8244 | No | No |
| preblanqueo_ar | participacion_empleo_joven_sin_ssc_pct | 11 | 0.1168 | 0.1341 | 0.8244 | No | No |
| preblanqueo_ar | razon_empleo_formal_sin_ssc_poblacion_nac | 8 | -0.0938 | 0.2238 | 0.8244 | No | No |
| preblanqueo_ar | salario_promedio_real | 2 | -0.1319 | 0.0854 | 0.8244 | No | No |

### 3.2 Mejor rezago CCF en panel provincial (`Δ1` intra-provincia, sin cruzar provincias)

| variable_x | rezago_k_meses | ccf_pearson | p_pearson | p_pearson_fdr | supera_banda_95 | sig_fdr_5pct |
| --- | --- | --- | --- | --- | --- | --- |
| participacion_empleo_privado_pct | 5 | 0.0444 | 0.0049 | 0.1182 | Sí | No |
| razon_empleo_formal_priv_pub_poblacion | 4 | -0.0265 | 0.0931 | 0.5180 | No | No |

### 3.3 Prueba exploratoria de precedencia temporal de Granger (nacional sobre `Δ1`)

> **Nota:** La prueba de Granger evalúa únicamente precedencia predictiva lineal en el tiempo (*predictive precedence*), **no causalidad**.

| variable_x | rezago_k | f_stat | p_valor | p_valor_fdr | precedencia_cruda_5pct | precedencia_fdr_5pct |
| --- | --- | --- | --- | --- | --- | --- |
| ipc_general_var_mensual_pct | 1 | 1.0373 | 0.3099 | 0.6550 | No | No |
| ipc_general_var_mensual_pct | 3 | 0.9392 | 0.4231 | 0.7051 | No | No |
| ipc_general_var_mensual_pct | 6 | 1.5521 | 0.1646 | 0.6550 | No | No |
| ipc_general_var_anual_pct | 1 | 0.0826 | 0.7741 | 0.8601 | No | No |
| ipc_general_var_anual_pct | 3 | 1.9278 | 0.1270 | 0.6550 | No | No |
| ipc_general_var_anual_pct | 6 | 1.7179 | 0.1200 | 0.6550 | No | No |
| ipc_alimentos_var_anual_pct | 1 | 0.0021 | 0.9634 | 0.9780 | No | No |
| ipc_alimentos_var_anual_pct | 3 | 1.1226 | 0.3415 | 0.6550 | No | No |
| ipc_alimentos_var_anual_pct | 6 | 2.9178 | 0.0100 | 0.1496 | Sí | No |
| ipc_alimentos_var_anual_pct | 12 | 2.4677 | 0.0059 | 0.1496 | Sí | No |
| razon_empleo_formal_sin_ssc_poblacion_nac | 1 | 0.8814 | 0.3491 | 0.6550 | No | No |
| razon_empleo_formal_sin_ssc_poblacion_nac | 3 | 1.2308 | 0.3002 | 0.6550 | No | No |
| razon_empleo_formal_sin_ssc_poblacion_nac | 6 | 0.5855 | 0.7416 | 0.8601 | No | No |
| participacion_empleo_joven_sin_ssc_pct | 1 | 2.0298 | 0.1560 | 0.6550 | No | No |
| participacion_empleo_joven_sin_ssc_pct | 3 | 1.4094 | 0.2418 | 0.6550 | No | No |
| participacion_empleo_joven_sin_ssc_pct | 6 | 0.6345 | 0.7025 | 0.8601 | No | No |
| salario_promedio_real | 1 | 0.0910 | 0.7632 | 0.8601 | No | No |
| salario_promedio_real | 3 | 1.1035 | 0.3493 | 0.6550 | No | No |
| salario_promedio_real | 6 | 0.6721 | 0.6723 | 0.8601 | No | No |

---

## 4. Evaluación exploratoria de normalización (Z-score, Min-Max y RobustScaler)

- **Disparidad original de escalas (Nacional):** `max(std) / min(std) = 2.16e+10` (`masa_salarial_real` vs. `razon_empleo_formal_sin_ssc_poblacion_nac`).
- **Disparidad original de escalas (Provincial):** `max(std) / min(std) = 1.78e+07` (`poblacion` vs. `razon_empleo_formal_priv_pub_poblacion`).

| variable | metodo | media | mediana | desv_std | iqr | minimo | maximo | razon_iqr_sobre_rango |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tasa_mensual_no_anualizada_100k | original | 1.2645 | 0.9043 | 1.0201 | 0.8993 | 0.3332 | 4.5324 | 0.2142 |
| tasa_mensual_no_anualizada_100k | zscore | -0.0000 | -0.3541 | 1.0028 | 0.8840 | -0.9155 | 3.2123 | 0.2142 |
| tasa_mensual_no_anualizada_100k | minmax | 0.2218 | 0.1360 | 0.2429 | 0.2142 | 0.0000 | 1.0000 | 0.2142 |
| tasa_mensual_no_anualizada_100k | robust | 0.4005 | 0.0000 | 1.1344 | 1.0000 | -0.6350 | 4.0343 | 0.2142 |
| razon_empleo_formal_sin_ssc_poblacion_nac | original | 0.1654 | 0.1680 | 0.0138 | 0.0145 | 0.1234 | 0.1894 | 0.2205 |
| razon_empleo_formal_sin_ssc_poblacion_nac | zscore | 0.0000 | 0.1879 | 1.0028 | 1.0571 | -3.0516 | 1.7428 | 0.2205 |
| razon_empleo_formal_sin_ssc_poblacion_nac | minmax | 0.6365 | 0.6757 | 0.2092 | 0.2205 | 0.0000 | 1.0000 | 0.2205 |
| razon_empleo_formal_sin_ssc_poblacion_nac | robust | -0.1778 | -0.0000 | 0.9486 | 1.0000 | -3.0646 | 1.4709 | 0.2205 |
| masa_salarial_real | original | 2,181,568,436.34 | 2,272,350,860.04 | 297,826,538.58 | 214,154,013.00 | 1,286,269,238.14 | 2,535,173,070.51 | 0.1715 |
| masa_salarial_real | zscore | 0.0000 | 0.3057 | 1.0028 | 0.7211 | -3.0145 | 1.1906 | 0.1715 |
| masa_salarial_real | minmax | 0.7169 | 0.7896 | 0.2385 | 0.1715 | 0.0000 | 1.0000 | 0.1715 |
| masa_salarial_real | robust | -0.4239 | 0.0000 | 1.3907 | 1.0000 | -4.6045 | 1.2273 | 0.1715 |

**Recomendación de escalamiento para la Fase 7 (regla anti-fuga):**
- Para modelos sensibles a la escala (redes neuronales, regularización Ridge/Lasso, SVM), se recomienda **`RobustScaler`** en series con colas pesadas/atípicos (como tasas provinciales) y **`StandardScaler` (Z-score)** en series diferenciadas (`Δ1`), evitando `MinMaxScaler` cuando existan extremos marcados que compriman el IQR (`razon_iqr_sobre_rango` baja).
- Todo escalador en la Fase 7 deberá ajustarse (`fit`) **exclusivamente sobre el bloque temporal de entrenamiento (`train`)** y aplicarse (`transform`) sobre validación/prueba.

---

## 5. Artefactos generados en la Etapa 3

### Tablas reproducibles (`reports/eda/tablas_fase6b/`)

- `e3_ccf_rezagos_nacional.csv`
- `e3_ccf_rezagos_provincial.csv`
- `e3_comparativa_normalizacion_escalas.csv`
- `e3_correlaciones_nacional_matriz_diff1.csv`
- `e3_correlaciones_nacional_matriz_niveles.csv`
- `e3_correlaciones_nacional_objetivo.csv`
- `e3_correlaciones_provincial_panel.csv`
- `e3_descomposicion_varianza_provincial.csv`
- `e3_granger_exploratorio_nacional.csv`
- `e3_vif_diagnostico_y_seleccion.csv`
- `e3_metadatos_validacion.json`

### Figuras en alta resolución 300 DPI (`reports/figuras/fase6b/`)

- `12_correlaciones_nacional` → `reports/figuras/fase6b/12_correlaciones_nacional_niveles_vs_diff1.png`
- `13_panel_provincial` → `reports/figuras/fase6b/13_panel_provincial_between_within_y_correlaciones.png`
- `14_vif_comparativo` → `reports/figuras/fase6b/14_multicolinealidad_vif_comparativo.png`
- `15_rezagos_ccf` → `reports/figuras/fase6b/15_rezagos_ccf_nacional_y_provincial.png`
- `16_normalizacion_comparativa` → `reports/figuras/fase6b/16_comparativa_normalizacion_zscore_minmax_robust.png`
