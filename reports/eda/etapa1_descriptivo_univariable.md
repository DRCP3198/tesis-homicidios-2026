# Informe Técnico — Fase 6B, Etapa 1: Análisis Descriptivo y Univariable

**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  
**Rama:** `feat/fase6b-eda-multivariable`  
**Modo de ejecución:** Solo lectura sobre artefactos de Fase 6A (`data/processed/fase6a/`) y Fase 5 (`data/processed/homi_final.parquet`), sin modificar insumos ni eliminar valores atípicos.

---

## 1. Verificación de integridad, trazabilidad e inmutabilidad

- **Conservación exacta de homicidios (`2010-01` a `2024-12`):** **`38,565`** eventos idénticos en las cinco tablas (`panel_nacional_mensual`, `panel_provincial_mensual`, `tasas_homicidios_cantonal_mensual`, `tasas_homicidios_cantonal_anual` y `homi_final`).
- **Cobertura temporal verificada:** `2010-01` a `2024-12` (`180` meses).
- **Separación estricta de escalas:** Nacional (`180 × 30`), Provincial (`23 × 180 = 4,140 × 16`), Cantonal mensual (`218 × 180 = 39,240 × 15`) y Cantonal anual (`218 × 15 = 3,270 × 13`).

### Huellas criptográficas SHA-256 de los insumos (solo lectura)

| Archivo fuente | SHA-256 (prefijo 16 hex) |
| :--- | :--- |
| `homi_final.parquet` | `c4fcdbeee54f9c4d...` |
| `panel_nacional_mensual.parquet` | `e5444ee0dcab71b5...` |
| `panel_provincial_mensual.parquet` | `2a055c0930fa1844...` |
| `poblacion_cantonal_2010_2035.parquet` | `bd534ae7f5d5fd2d...` |
| `tasas_homicidios_cantonal_anual.parquet` | `4eb18d0fe673bbc1...` |
| `tasas_homicidios_cantonal_mensual.parquet` | `67410a12b31bf494...` |
| `unidades_cantonales_continental.gpkg` | `ad6cc43ae0724e0b...` |

---

## 2. Estadística descriptiva univariable por escala

> **Nota sobre la moda:** Cuando una variable continua en punto flotante no repite valores (`frecuencia_moda = 0`), la moda se reporta como `—` (`sin_repeticion`) para evitar asignar arbitrariamente el mínimo muestral. Las tablas completas con todas las columnas (incluyendo varianza, P90, P95 y P99) se exportan en `reports/eda/tablas_fase6b/`.

### 2.1 Escala Nacional Mensual (`panel_nacional_mensual.parquet`, n = 180)

| variable | media | mediana | moda | desv_std | minimo | q25 | q75 | maximo | iqr | cv | asimetria | curtosis | pct_ceros |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| homicidios_continental | 214.2500 | 143.5000 | 82.0000 | 184.3742 | 55.0000 | 89.7500 | 221.5000 | 807.0000 | 131.7500 | 0.8606 | 1.6521 | 1.6199 | 0.0000 |
| poblacion_continental | 16,630,984.60 | 16,764,920.00 | 14,858,227.00 | 999,144.59 | 14,858,227.00 | 15,690,796.00 | 17,585,248.00 | 17,936,491.00 | 1,894,452.00 | 0.0601 | -0.3369 | -1.2572 | 0.0000 |
| tasa_mensual_no_anualizada_100k | 1.2645 | 0.9043 | 0.4362 | 1.0201 | 0.3332 | 0.5359 | 1.4352 | 4.5324 | 0.8993 | 0.8067 | 1.5547 | 1.4295 | 0.0000 |
| ipc_general | 88.6847 | 91.2770 | — | 6.8160 | 73.0357 | 83.8100 | 91.8761 | 99.0919 | 8.0661 | 0.0769 | -0.7800 | -0.2681 | 0.0000 |
| ipc_general_var_mensual_pct | 0.1666 | 0.1528 | — | 0.3421 | -0.9855 | -0.0099 | 0.3533 | 1.2731 | 0.3632 | 2.0538 | 0.0308 | 1.4797 | 0.0000 |
| ipc_general_var_anual_pct | 2.1766 | 2.3111 | — | 1.8701 | -1.6014 | 0.5209 | 3.6685 | 6.1184 | 3.1475 | 0.8592 | -0.0546 | -1.0471 | 0.0000 |
| ipc_alimentos_var_anual_pct | 2.8242 | 3.1256 | — | 2.9150 | -4.3545 | 0.3122 | 5.2405 | 8.5725 | 4.9282 | 1.0321 | -0.1700 | -0.8491 | 0.0000 |
| empleo_formal_sin_ssc | 2,756,820.54 | 2,861,073.50 | — | 280,057.71 | 1,837,290.00 | 2,694,497.50 | 2,935,152.25 | 3,028,953.00 | 240,654.75 | 0.1016 | -1.8342 | 2.6133 | 0.0000 |
| razon_empleo_formal_sin_ssc_poblacion_nac | 0.1654 | 0.1680 | — | 0.0138 | 0.1234 | 0.1585 | 0.1731 | 0.1894 | 0.0145 | 0.0834 | -0.8033 | 0.8011 | 0.0000 |
| participacion_empleo_joven_sin_ssc_pct | 27.2276 | 26.6386 | — | 3.1743 | 22.9294 | 23.7662 | 30.4025 | 31.7911 | 6.6363 | 0.1166 | 0.1289 | -1.5643 | 0.0000 |
| salario_promedio_nominal | 701.7832 | 725.2573 | — | 87.3868 | 511.3157 | 637.9499 | 760.9976 | 838.3775 | 123.0477 | 0.1245 | -0.6329 | -0.5046 | 0.0000 |
| salario_promedio_real | 788.3673 | 790.1171 | — | 42.2930 | 694.4785 | 764.4574 | 825.3864 | 858.7214 | 60.9290 | 0.0536 | -0.4810 | -0.6578 | 0.0000 |
| masa_salarial_real | 2,181,568,436.34 | 2,272,350,860.04 | — | 297,826,538.58 | 1,286,269,238.14 | 2,161,636,693.16 | 2,375,790,706.15 | 2,535,173,070.51 | 214,154,013.00 | 0.1365 | -1.6079 | 1.7430 | 0.0000 |

### 2.2 Escala Provincial Mensual (`panel_provincial_mensual.parquet`, n = 4,140)

| variable | media | mediana | moda | desv_std | minimo | q25 | q75 | maximo | iqr | cv | asimetria | curtosis | pct_ceros |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| homicidios | 9.3152 | 2.0000 | 0.0000 | 27.4391 | 0.0000 | 1.0000 | 8.0000 | 390.0000 | 7.0000 | 2.9456 | 8.0290 | 80.2628 | 22.6329 |
| poblacion | 723,086.29 | 466,924.00 | 84,980.00 | 983,090.22 | 84,980.00 | 189,568.00 | 658,347.00 | 4,739,771.00 | 468,779.00 | 1.3596 | 2.6546 | 6.3790 | 0.0000 |
| tasa_mensual_no_anualizada_100k | 1.0203 | 0.5474 | 0.0000 | 1.5055 | 0.0000 | 0.2002 | 1.1407 | 15.0030 | 0.9404 | 1.4754 | 3.1927 | 13.5195 | 22.6329 |
| empleo_formal_privado_publico | 115,812.90 | 40,949.50 | 11,107.00 | 231,414.81 | 7,031.00 | 15,951.25 | 73,339.50 | 1,075,803.00 | 57,388.25 | 1.9982 | 2.9235 | 7.1540 | 0.0000 |
| empleo_privado | 89,749.03 | 23,659.50 | 4,990.00 | 195,038.84 | 1,870.00 | 8,065.75 | 55,137.75 | 880,897.00 | 47,072.00 | 2.1732 | 2.9061 | 6.9327 | 0.0000 |
| empleo_publico | 26,063.87 | 13,014.50 | 8,540.00 | 37,492.75 | 4,720.00 | 8,376.50 | 22,321.25 | 198,557.00 | 13,944.75 | 1.4385 | 3.0660 | 8.8900 | 0.0000 |
| razon_empleo_formal_priv_pub_poblacion | 0.1136 | 0.0974 | 0.0688 | 0.0552 | 0.0409 | 0.0817 | 0.1244 | 0.3745 | 0.0427 | 0.4863 | 2.3228 | 6.2717 | 0.0000 |
| participacion_empleo_privado_pct | 60.1035 | 59.6410 | — | 15.4084 | 21.1493 | 47.8480 | 72.5252 | 88.8813 | 24.6772 | 0.2564 | -0.0499 | -0.9798 | 0.0000 |

### 2.3 Escala Cantonal Mensual (`n = 39,240`) y Cantonal Anual (`n = 3,270`)

**Cantonal mensual:**

| variable | media | mediana | moda | desv_std | minimo | q25 | q75 | maximo | iqr | cv | asimetria | curtosis | pct_ceros |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| homicidios | 0.9828 | 0.0000 | 0.0000 | 5.9514 | 0.0000 | 0.0000 | 1.0000 | 232.0000 | 1.0000 | 6.0555 | 22.5795 | 661.5009 | 74.9796 |
| poblacion | 76,288.92 | 26,435.50 | 4,428.00 | 261,199.47 | 1,802.00 | 12,637.00 | 59,394.00 | 2,957,527.00 | 46,757.00 | 3.4238 | 9.1750 | 88.9479 | 0.0000 |
| tasa_mensual_no_anualizada_100k | 0.9815 | 0.0000 | 0.0000 | 2.9567 | 0.0000 | 0.0000 | 0.1632 | 81.5661 | 0.1632 | 3.0124 | 7.2335 | 95.2907 | 74.9796 |

**Cantonal anual:**

| variable | media | mediana | moda | desv_std | minimo | q25 | q75 | maximo | iqr | cv | asimetria | curtosis | pct_ceros |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| homicidios | 11.7936 | 2.0000 | 0.0000 | 68.3853 | 0.0000 | 0.0000 | 6.0000 | 2,315.00 | 6.0000 | 5.7985 | 22.6914 | 650.8069 | 32.7217 |
| poblacion | 76,288.92 | 26,435.50 | 4,428.00 | 261,236.09 | 1,802.00 | 12,642.25 | 59,386.75 | 2,957,527.00 | 46,744.50 | 3.4243 | 9.1789 | 89.0744 | 0.0000 |
| tasa_anual_100k | 11.7782 | 5.0528 | 0.0000 | 21.0082 | 0.0000 | 0.0000 | 13.3027 | 269.1760 | 13.3027 | 1.7836 | 4.3438 | 27.7852 | 32.7217 |

### 2.4 Referencia demográfica (`poblacion_cantonal_2010_2035.parquet`)

| anio | tipo_serie_poblacion | poblacion_nacional_221 | poblacion_continental_218 | poblacion_galapagos_3 | pct_galapagos | canton_min_pob_cont | canton_mediana_pob_cont | canton_max_pob_cont |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2010 | estimacion | 14,883,661 | 14,858,227 | 25,434 | 0.1709 | 1,802 | 25,374.00 | 2,417,957 |
| 2017 | estimacion | 16,792,803 | 16,764,920 | 27,883 | 0.1660 | 2,108 | 26,329.50 | 2,736,445 |
| 2020 | estimacion | 17,526,455 | 17,497,613 | 28,842 | 0.1646 | 2,232 | 27,218.50 | 2,874,750 |
| 2022 | estimacion | 17,715,301 | 17,685,838 | 29,463 | 0.1663 | 2,303 | 27,268.00 | 2,908,589 |
| 2023 | proyeccion | 17,834,831 | 17,805,023 | 29,808 | 0.1671 | 2,301 | 27,469.00 | 2,932,225 |
| 2024 | proyeccion | 17,966,573 | 17,936,491 | 30,082 | 0.1674 | 2,275 | 27,686.50 | 2,957,527 |
| 2030 | proyeccion | 18,815,497 | 18,784,276 | 31,221 | 0.1659 | 2,234 | 28,527.00 | 3,104,767 |
| 2035 | proyeccion | 19,515,303 | 19,482,985 | 32,318 | 0.1656 | 2,269 | 29,515.50 | 3,218,450 |

---

## 3. Distribución de ceros, conteos y sobredispersión

| escala | n_observaciones | suma_homicidios | media_conteo | varianza_conteo | indice_dispersion_var_media | n_ceros | pct_ceros | n_uno | pct_uno | n_2_a_5 | pct_2_a_5 | n_6_a_10 | pct_6_a_10 | n_11_a_50 | pct_11_a_50 | n_mayor_50 | pct_mayor_50 | max_conteo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nacional_mensual | 180 | 38,565 | 214.2500 | 33,993.83 | 158.6643 | 0 | 0.0000 | 0 | 0.0000 | 0 | 0.0000 | 0 | 0.0000 | 0 | 0.0000 | 180 | 100.0000 | 807 |
| provincial_mensual | 4,140 | 38,565 | 9.3152 | 752.9064 | 80.8254 | 937 | 22.6300 | 827 | 19.9800 | 1,157 | 27.9500 | 392 | 9.4700 | 687 | 16.5900 | 140 | 3.3800 | 390 |
| cantonal_mensual | 39,240 | 38,565 | 0.9828 | 35.4187 | 36.0386 | 29,422 | 74.9800 | 5,022 | 12.8000 | 3,492 | 8.9000 | 675 | 1.7200 | 571 | 1.4600 | 58 | 0.1500 | 232 |
| cantonal_anual | 3,270 | 38,565 | 11.7936 | 4,676.55 | 396.5340 | 1,070 | 32.7200 | 544 | 16.6400 | 766 | 23.4300 | 318 | 9.7200 | 442 | 13.5200 | 130 | 3.9800 | 2,315 |

**Hallazgos clave:**
- En las cuatro escalas el índice de dispersión (`varianza / media`) supera ampliamente `1.0` (desde `36.04` en cantonal mensual hasta `396.53` en cantonal anual y `158.66` en nacional mensual), evidenciando **sobredispersión severa** respecto a una distribución de Poisson simple.
- El porcentaje de ceros crece drásticamente al aumentar la granularidad espacial: `0.00%` nacional, `22.63%` provincial mensual, `32.72%` cantonal anual y **`74.98%` cantonal mensual** (`29,422 / 39,240`).
- Existen **5 cantones continentales** sin ningún homicidio registrado en todo el periodo `2010–2024`:

- `0110` — Azuay / Oña
- `0406` — Carchi / San Pedro De Huaca
- `0609` — Chimborazo / Penipe
- `0708` — El Oro / Marcabelí
- `1806` — Tungurahua / Quero

---

## 4. Identificación de valores atípicos (IQR y MAD, sin eliminación)

> **Principio metodológico:** Ningún valor atípico es eliminado ni imputado. Los extremos superiores corresponden tanto a la escalada real de violencia (2021–2024) como al **problema de los números pequeños** en cantones con escasa población. En series cantonales mensuales donde más del 50% de observaciones son `0`, `mediana = 0` y `MAD = 0`; por ello se reporta también el criterio MAD condicional sobre observaciones estrictamente positivas (`x > 0`).

| escala | variable | iqr | limite_iqr_sup | n_atipicos_iqr_total | pct_atipicos_iqr | mad | mad_es_cero | n_atipicos_mad_total | pct_atipicos_mad | n_atipicos_mad_positivos_sup |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nacional_mensual | homicidios_continental | 131.7500 | 419.1250 | 27 | 15.0000 | 58.0000 | No | 26.0000 | 14.4444 | 26 |
| nacional_mensual | tasa_mensual_no_anualizada_100k | 0.8993 | 2.7842 | 23 | 12.7778 | 0.3908 | No | 20.0000 | 11.1111 | 20 |
| nacional_mensual | ipc_general_var_mensual_pct | 0.3632 | 0.8982 | 11 | 6.1111 | 0.1861 | No | 4.0000 | 2.2222 | 5 |
| nacional_mensual | ipc_general_var_anual_pct | 3.1475 | 8.3897 | 0 | 0.0000 | 1.4620 | No | 0.0000 | 0.0000 | 0 |
| nacional_mensual | ipc_alimentos_var_anual_pct | 4.9282 | 12.6328 | 0 | 0.0000 | 2.5103 | No | 0.0000 | 0.0000 | 0 |
| nacional_mensual | razon_empleo_formal_sin_ssc_poblacion_nac | 0.0145 | 0.1949 | 9 | 5.0000 | 0.0070 | No | 6.0000 | 3.3333 | 0 |
| nacional_mensual | participacion_empleo_joven_sin_ssc_pct | 6.6363 | 40.3570 | 0 | 0.0000 | 3.0572 | No | 0.0000 | 0.0000 | 0 |
| nacional_mensual | salario_promedio_real | 60.9290 | 916.7798 | 0 | 0.0000 | 31.3575 | No | 0.0000 | 0.0000 | 0 |
| provincial_mensual | homicidios | 7.0000 | 18.5000 | 484 | 11.6908 | 2.0000 | No | 714.0000 | 17.2464 | 652 |
| provincial_mensual | tasa_mensual_no_anualizada_100k | 0.9404 | 2.5513 | 421 | 10.1691 | 0.4843 | No | 327.0000 | 7.8986 | 403 |
| provincial_mensual | razon_empleo_formal_priv_pub_poblacion | 0.0427 | 0.1884 | 334 | 8.0676 | 0.0202 | No | 271.0000 | 6.5459 | 271 |
| provincial_mensual | participacion_empleo_privado_pct | 24.6772 | 109.5410 | 0 | 0.0000 | 12.4002 | No | 0.0000 | 0.0000 | 0 |
| cantonal_mensual | homicidios | 1.0000 | 2.5000 | 3,053 | 7.7803 | 0.0000 | Sí | — | — | 0 |
| cantonal_mensual | tasa_mensual_no_anualizada_100k | 0.1632 | 0.4081 | 9,373 | 23.8863 | 0.0000 | Sí | — | — | 772 |
| cantonal_mensual | poblacion | 46,757.00 | 129,529.50 | 3,768 | 9.6024 | 18,148.00 | No | 3,900.00 | 9.9388 | 3,900 |
| cantonal_anual | homicidios | 6.0000 | 15.0000 | 411 | 12.5688 | 2.0000 | No | 492.0000 | 15.0459 | 345 |
| cantonal_anual | tasa_anual_100k | 13.3027 | 33.2567 | 275 | 8.4098 | 5.0528 | No | 297.0000 | 9.0826 | 226 |
| cantonal_anual | poblacion | 46,744.50 | 129,503.50 | 314 | 9.6024 | 18,148.00 | No | 325.0000 | 9.9388 | 325 |

### Top 10 tasas mensuales cantonales más extremas (evidencia del problema de números pequeños)

| dpa_canton | provincia_etiqueta | canton_etiqueta | periodo | homicidios | poblacion | tasa_mensual_no_anualizada_100k | atipico_iqr | z_mod_positivos |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0705 | El Oro | Chilla | 2019-08 | 2 | 2,452 | 81.5661 | Sí | 37.5260 |
| 2107 | Sucumbíos | Cuyabeno | 2010-04 | 5 | 6,809 | 73.4322 | Sí | 33.6730 |
| 0115 | Azuay | Camilo Ponce Enríquez | 2024-06 | 18 | 24,624 | 73.0994 | Sí | 33.5150 |
| 0207 | Bolívar | Las Naves | 2023-11 | 5 | 7,255 | 68.9180 | Sí | 31.5350 |
| 0106 | Azuay | Pucará | 2024-08 | 6 | 9,825 | 61.0687 | Sí | 27.8170 |
| 0115 | Azuay | Camilo Ponce Enríquez | 2024-07 | 15 | 24,624 | 60.9162 | Sí | 27.7440 |
| 2105 | Sucumbíos | Sucumbíos | 2020-08 | 2 | 3,344 | 59.8086 | Sí | 27.2200 |
| 1411 | Morona Santiago | Pablo Sexto | 2010-05 | 1 | 1,802 | 55.4939 | Sí | 25.1760 |
| 0207 | Bolívar | Las Naves | 2024-03 | 4 | 7,297 | 54.8170 | Sí | 24.8550 |
| 1411 | Morona Santiago | Pablo Sexto | 2013-05 | 1 | 1,932 | 51.7598 | Sí | 23.4070 |

---

## 5. Concentración territorial y análisis de Pareto

- **Concentración provincial:** Índice de Gini = **`0.6955`**. Solo **`6` de las 23 provincias** concentran al menos el 80% de todos los homicidios continentales (`2010–2024`).
- **Concentración cantonal:** Índice de Gini = **`0.8025`**. Apenas **`38` de los 218 cantones (`17.4%`)** concentran el 80% de los eventos del país.

### Top 10 provincias por homicidios acumulados (Pareto)

| ranking | dpa_provin | provincia_etiqueta | homicidios | pct_homicidios | pct_acumulado_homicidios | tasa_anual_media_15a_100k | pct_periodos_cero |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 09 | Guayas | 15,324 | 39.7355 | 39.7355 | 23.7707 | 0.0000 |
| 2 | 13 | Manabí | 4,177 | 10.8311 | 50.5666 | 17.7509 | 0.0000 |
| 3 | 12 | Los Ríos | 4,018 | 10.4188 | 60.9853 | 30.0139 | 0.0000 |
| 4 | 17 | Pichincha | 2,930 | 7.5976 | 68.5829 | 6.4828 | 0.0000 |
| 5 | 08 | Esmeraldas | 2,839 | 7.3616 | 75.9445 | 32.9580 | 0.0000 |
| 6 | 07 | El Oro | 2,626 | 6.8093 | 82.7538 | 25.0708 | 0.0000 |
| 7 | 23 | Santo Domingo de los Tsáchilas | 1,172 | 3.0390 | 85.7928 | 16.3181 | 2.7800 |
| 8 | 21 | Sucumbíos | 891 | 2.3104 | 88.1032 | 29.9413 | 2.2200 |
| 9 | 24 | Santa Elena | 754 | 1.9551 | 90.0583 | 13.7152 | 25.0000 |
| 10 | 01 | Azuay | 680 | 1.7633 | 91.8216 | 5.7559 | 4.4400 |

### Top 15 cantones por homicidios acumulados (Pareto)

| ranking | dpa_canton | provincia_etiqueta | canton_etiqueta | homicidios | pct_homicidios | pct_acumulado_homicidios | tasa_anual_media_15a_100k | pct_periodos_cero |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0901 | Guayas | Guayaquil | 9,887 | 25.6372 | 25.6372 | 24.2094 | 0.0000 |
| 2 | 1701 | Pichincha | Distrito Metropolitano De Quito | 2,642 | 6.8508 | 32.4880 | 6.7311 | 0.0000 |
| 3 | 0801 | Esmeraldas | Esmeraldas | 1,437 | 3.7262 | 36.2142 | 43.0248 | 5.5600 |
| 4 | 0907 | Guayas | Durán | 1,430 | 3.7080 | 39.9222 | 33.5901 | 11.1100 |
| 5 | 0701 | El Oro | Machala | 1,108 | 2.8731 | 42.7953 | 25.2240 | 7.2200 |
| 6 | 1205 | Los Ríos | Quevedo | 1,073 | 2.7823 | 45.5776 | 35.2217 | 7.7800 |
| 7 | 1308 | Manabí | Manta | 1,050 | 2.7227 | 48.3003 | 26.9185 | 11.6700 |
| 8 | 2301 | Santo Domingo de los Tsáchilas | Santo Domingo | 979 | 2.5386 | 50.8388 | 15.2709 | 4.4400 |
| 9 | 1301 | Manabí | Portoviejo | 887 | 2.3000 | 53.1389 | 18.6921 | 16.6700 |
| 10 | 1201 | Los Ríos | Babahoyo | 802 | 2.0796 | 55.2185 | 30.2230 | 10.5600 |
| 11 | 2101 | Sucumbíos | Lago Agrio | 564 | 1.4625 | 56.6809 | 35.7879 | 10.0000 |
| 12 | 0911 | Guayas | Naranjal | 553 | 1.4339 | 58.1149 | 44.4079 | 21.6700 |
| 13 | 0910 | Guayas | Milagro | 529 | 1.3717 | 59.4866 | 17.7910 | 23.8900 |
| 14 | 0805 | Esmeraldas | San Lorenzo | 440 | 1.1409 | 60.6275 | 58.7329 | 21.1100 |
| 15 | 0804 | Esmeraldas | Quinindé | 439 | 1.1383 | 61.7658 | 21.9232 | 18.3300 |

---

## 6. Comparación de regímenes temporales (`2010–2017`, `2018–2020` y `2021–2024`)

### 6.1 Nivel Nacional (incluye sensibilidad `plan_2010_2023` vs. `extension_2024`)

| tipo_corte | periodo_grupo | n_meses | total_homicidios | pct_homicidios_total | homicidios_media_mes | homicidios_mediana_mes | homicidios_std_mes | tasa_media_mes_100k | tasa_mediana_mes_100k | tasa_iqr_mes_100k | tasa_min_mes_100k | tasa_max_mes_100k | ipc_var_anual_media_pct | razon_empleo_formal_media | salario_real_media_usd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regimen_temporal | 2010-2017 | 96 | 12,875 | 33.3900 | 134.1100 | 127.0000 | 53.2700 | 0.8615 | 0.8118 | 0.6241 | 0.3332 | 1.7835 | 3.1960 | 0.1679 | 755.8900 |
| regimen_temporal | 2018-2020 | 36 | 3,531 | 9.1600 | 98.0800 | 93.5000 | 20.4500 | 0.5665 | 0.5344 | 0.1586 | 0.4164 | 0.8973 | -0.0980 | 0.1659 | 813.7700 |
| regimen_temporal | 2021-2024 | 48 | 22,159 | 57.4600 | 461.6500 | 481.0000 | 193.5400 | 2.5942 | 2.7105 | 1.6793 | 0.6938 | 4.5324 | 1.8440 | 0.1601 | 834.2600 |
| ventana_tesis | plan_2010_2023 | 168 | 31,604 | 81.9500 | 188.1200 | 131.5000 | 160.1600 | 1.1238 | 0.8166 | 0.7716 | 0.3332 | 4.5324 | 2.2210 | 0.1655 | 784.8700 |
| ventana_tesis | extension_2024 | 12 | 6,961 | 18.0500 | 580.0800 | 599.5000 | 85.3700 | 3.2341 | 3.3423 | 0.5408 | 2.1409 | 3.8246 | 1.5490 | 0.1636 | 837.2900 |

### 6.2 Nivel Provincial

| regimen | n_obs_prov_mes | total_homicidios | pct_homicidios_total | homicidios_media | homicidios_mediana | tasa_media_100k | tasa_mediana_100k | tasa_iqr_100k | tasa_max_100k | pct_ceros | razon_empleo_prov_media |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2010-2017 | 2,208 | 12,875 | 33.3900 | 5.8310 | 2.0000 | 0.7845 | 0.5157 | 0.8394 | 10.1176 | 23.6900 | 0.1118 |
| 2018-2020 | 828 | 3,531 | 9.1600 | 4.2640 | 1.0000 | 0.4906 | 0.4192 | 0.7668 | 3.4982 | 28.6200 | 0.1165 |
| 2021-2024 | 1,104 | 22,159 | 57.4600 | 20.0720 | 3.0000 | 1.8893 | 0.8698 | 2.2880 | 15.0030 | 16.0300 | 0.1149 |

### 6.3 Nivel Cantonal

| regimen | n_obs_canton_mes | total_homicidios | pct_homicidios_total | cantones_con_eventos | pct_cantones_con_eventos | pct_ceros_mensual | pct_ceros_anual | tasa_mensual_media_100k | tasa_mensual_p95_100k | tasa_anual_media_100k | tasa_anual_mediana_100k | tasa_anual_max_100k |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2010-2017 | 20,928 | 12,875 | 33.3900 | 208 | 95.4100 | 77.2100 | 34.0000 | 0.7485 | 4.2965 | 8.9821 | 4.6886 | 205.6102 |
| 2018-2020 | 7,848 | 3,531 | 9.1600 | 181 | 83.0300 | 80.1000 | 34.4000 | 0.5180 | 3.1081 | 6.2155 | 3.9608 | 81.5661 |
| 2021-2024 | 10,464 | 22,159 | 57.4600 | 196 | 89.9100 | 66.6900 | 28.9000 | 1.7952 | 9.4227 | 21.5425 | 8.2039 | 269.1760 |

---

## 7. Perfil criminológico complementario (`homi_final.parquet`, n = 38,565)

### 7.1 Variables continuas de eventos

| variable | media | mediana | moda | desv_std | minimo | q25 | q75 | maximo | iqr | cv | asimetria | curtosis | pct_ceros |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| edad_victima | 32.9848 | 30.0000 | 30.0000 | 13.2673 | 0.0000 | 24.0000 | 40.0000 | 102.0000 | 16.0000 | 0.4022 | 0.9264 | 1.5151 | 0.6147 |
| hora_aproximada | 13.7013 | 15.5000 | 20.0000 | 7.4265 | 0.0000 | 7.0000 | 20.0000 | 23.9833 | 13.0000 | 0.5420 | -0.4637 | -1.1452 | 1.7140 |

> **Nota de calidad en eventos:** `edad_victima` presenta `337` valores nulos (`0.8738%`) y `sexo_victima` distingue dos categorías administrativas de dato faltante (`SD` y `SIN DATO`), conservadas sin alteración.

### 7.2 Frecuencias categóricas principales (global y evolución por régimen)

| variable | categoria | frecuencia | pct_total | pct_2010-2017 | pct_2018-2020 | pct_2021-2024 |
| --- | --- | --- | --- | --- | --- | --- |
| tipo_delito | ASESINATO | 30,609 | 79.3700 | 59.8800 | 73.9200 | 91.5600 |
| tipo_delito | HOMICIDIO | 6,948 | 18.0200 | 37.6600 | 19.6300 | 6.3500 |
| tipo_delito | FEMICIDIO | 779 | 2.0200 | 1.9100 | 5.6900 | 1.5000 |
| tipo_delito | SICARIATO | 229 | 0.5900 | 0.5400 | 0.7600 | 0.6000 |
| tipo_arma | FUEGO | 28,312 | 73.4100 | 59.5400 | 53.9200 | 84.5800 |
| tipo_arma | BLANCA | 6,442 | 16.7000 | 25.4300 | 29.9900 | 9.5200 |
| tipo_arma | OTRAS | 3,811 | 9.8800 | 15.0300 | 16.0900 | 5.9000 |
| zona_tipo | URBANO | 28,667 | 74.3300 | 65.7200 | 69.8700 | 80.0500 |
| zona_tipo | RURAL | 9,663 | 25.0600 | 32.4600 | 30.1300 | 19.9500 |
| zona_tipo | SD | 235 | 0.6100 | 1.8300 | 0.0000 | 0.0000 |
| motivacion_detalle | DELINCUENCIA COMUN | 23,874 | 61.9100 | 25.2700 | 53.1300 | 84.5900 |
| motivacion_detalle | VIOLENCIA COMUNITARIA | 8,051 | 20.8800 | 33.2900 | 35.4000 | 11.3500 |
| motivacion_detalle | OTRO | 6,257 | 16.2200 | 41.1500 | 10.9900 | 2.5800 |
| motivacion_detalle | TRANSNACIONAL | 383 | 0.9900 | 0.2900 | 0.4800 | 1.4800 |
| sexo_victima | HOMBRE | 34,600 | 89.7200 | 86.7700 | 87.0600 | 91.8500 |
| sexo_victima | MUJER | 3,878 | 10.0600 | 13.2000 | 12.8000 | 7.7900 |
| sexo_victima | SD | 46 | 0.1200 | 0.0300 | 0.1400 | 0.1700 |
| sexo_victima | SIN DATO | 41 | 0.1100 | 0.0000 | 0.0000 | 0.1900 |

---

## 8. Artefactos generados en la Etapa 1

### Tablas reproducibles (`reports/eda/tablas_fase6b/`)

- `e1_atipicos_iqr_mad.csv`
- `e1_comparacion_regimenes_cantonal.csv`
- `e1_comparacion_regimenes_nacional.csv`
- `e1_comparacion_regimenes_provincial.csv`
- `e1_concentracion_cantonal_pareto.csv`
- `e1_concentracion_provincial_pareto.csv`
- `e1_descriptivo_cantonal_anual.csv`
- `e1_descriptivo_cantonal_mensual.csv`
- `e1_descriptivo_nacional.csv`
- `e1_descriptivo_poblacion_demografia.csv`
- `e1_descriptivo_provincial.csv`
- `e1_distribucion_ceros_conteos.csv`
- `e1_perfil_criminologico_eventos.csv`
- `e1_perfil_criminologico_numerico.csv`
- `e1_top_atipicos_tasas_cantonales.csv`
- `e1_metadatos_validacion.json`

### Figuras en alta resolución 300 DPI (`reports/figuras/fase6b/`)

- `01_distribucion_nacional` → `reports/figuras/fase6b/01_distribucion_nacional_homicidios_tasas.png`
- `02_distribucion_provincial_cantonal` → `reports/figuras/fase6b/02_distribucion_provincial_cantonal_tasas.png`
- `03_boxplots_regimenes` → `reports/figuras/fase6b/03_boxplots_regimenes_temporales.png`
- `04_pareto_concentracion` → `reports/figuras/fase6b/04_pareto_concentracion_territorial.png`
- `05_atipicos_numeros_pequenos` → `reports/figuras/fase6b/05_atipicos_y_numeros_pequenos_cantonal.png`
- `06_perfil_criminologico` → `reports/figuras/fase6b/06_perfil_criminologico_homi_final.png`
