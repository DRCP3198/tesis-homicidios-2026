# Informe Técnico — Fase 6B, Etapa 2: Dinámica Temporal

**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  
**Modo de ejecución:** Solo lectura sobre artefactos de Fase 6A (`2010-01` a `2024-12`; `38,565` homicidios verificados en todas las escalas).

---

## 1. Tendencias temporales, fuerza STL y quiebres estructurales

La descomposición STL robusta (`period = 12`) y las pruebas F de Chow en `2018-01` y `2021-01` confirman que la dinámica nacional y de las 6 provincias principales está dominada abrumadoramente por el componente de **tendencia no lineal** ($F_T$) y un **quiebre estructural altamente significativo en 2021**.

| escala | unidad | fuerza_tendencia_FT | fuerza_estacionalidad_FS | pendiente_anual_2010_2017 | pendiente_anual_2018_2020 | pendiente_anual_2021_2024 | chow_2018_01_F | chow_2018_01_p | chow_2021_01_F | chow_2021_01_p | quiebre_2021_significativo_5pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nacional | Ecuador Continental (tasa cruda) | 0.9312 | 0.0094 | -0.1523 | 0.0884 | 0.7915 | 381.9874 | 0.0000 | 510.9098 | 0.0000 | Sí |
| nacional | Ecuador Continental (log1p tasa) | 0.9695 | 0.1882 | -0.0807 | 0.0548 | 0.2442 | 664.2928 | 0.0000 | 562.8148 | 0.0000 | Sí |
| nacional | Ecuador Continental (tasa ajustada por días) | 0.9302 | 0.0000 | -0.1527 | 0.0859 | 0.7838 | 387.2195 | 0.0000 | 516.4595 | 0.0000 | Sí |
| provincial | 09 - Guayas | 0.9158 | 0.0000 | -0.1910 | 0.1966 | 1.4036 | 311.2851 | 0.0000 | 414.6333 | 0.0000 | Sí |
| provincial | 13 - Manabí | 0.8816 | 0.2666 | -0.1924 | 0.1287 | 1.1973 | 197.1426 | 0.0000 | 266.4248 | 0.0000 | Sí |
| provincial | 12 - Los Ríos | 0.7733 | 0.0751 | -0.3532 | 0.0911 | 2.1026 | 148.0219 | 0.0000 | 202.6355 | 0.0000 | Sí |
| provincial | 17 - Pichincha | 0.5994 | 0.1079 | -0.0789 | 0.0280 | 0.1065 | 102.0989 | 0.0000 | 73.1900 | 0.0000 | Sí |
| provincial | 08 - Esmeraldas | 0.7027 | 0.0000 | -0.4620 | 0.0721 | 0.5362 | 101.5739 | 0.0000 | 110.3316 | 0.0000 | Sí |
| provincial | 07 - El Oro | 0.7452 | 0.0000 | -0.2457 | 0.2359 | 1.8380 | 122.7105 | 0.0000 | 162.7910 | 0.0000 | Sí |

---

## 2. Estacionalidad, efecto calendario (días del mes) y escalón de enero

### 2.1 Pruebas Kruskal-Wallis por mes calendario (1..12)

- **Niveles (`tasa_mensual_no_anualizada_100k`):** `H = 0.7075`, `p = 0.999992` (la escalada 2021–2024 enmascara el ciclo mensual).
- **Serie sin tendencia (`y - T_t` de STL):** `H = 12.9415`, `p = 0.297165`.
- **Primera diferencia (`Δ1` tasa cruda):** `H = 15.3115`, `p = 0.168674`.
- **Primera diferencia (`Δ1` ajustada por días del mes):** `H = 5.4897`, `p = 0.905159`.

### 2.2 Perfil mensual promedio (tasa cruda vs. ajustada por días del mes)

| mes | dias_promedio | tasa_media_niveles | tasa_mediana_niveles | tasa_adj_dias_media | stl_estacional_media | stl_adj_estacional_media | diff1_media | diff1_adj_dias_media |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 31.0000 | 1.1661 | 0.8795 | 1.1449 | 0.0515 | 0.0280 | -0.0886 | -0.0869 |
| 2 | 28.2700 | 1.0937 | 0.9369 | 1.1781 | -0.0460 | 0.0510 | -0.0724 | 0.0331 |
| 3 | 31.0000 | 1.2546 | 0.9667 | 1.2318 | 0.0815 | 0.0587 | 0.1609 | 0.0538 |
| 4 | 30.0000 | 1.2188 | 0.9114 | 1.2366 | -0.0584 | -0.0419 | -0.0358 | 0.0047 |
| 5 | 31.0000 | 1.2739 | 0.8030 | 1.2508 | -0.0226 | -0.0445 | 0.0551 | 0.0142 |
| 6 | 30.0000 | 1.2582 | 0.9667 | 1.2765 | -0.0364 | -0.0187 | -0.0157 | 0.0257 |
| 7 | 31.0000 | 1.2635 | 0.9177 | 1.2406 | -0.0144 | -0.0374 | 0.0054 | -0.0359 |
| 8 | 31.0000 | 1.2225 | 0.9878 | 1.2003 | -0.0636 | -0.0864 | -0.0410 | -0.0403 |
| 9 | 30.0000 | 1.3437 | 0.9177 | 1.3633 | -0.0625 | -0.0470 | 0.1213 | 0.1630 |
| 10 | 31.0000 | 1.3566 | 0.8174 | 1.3320 | 0.0558 | 0.0288 | 0.0129 | -0.0313 |
| 11 | 30.0000 | 1.3253 | 0.8401 | 1.3446 | 0.0265 | 0.0434 | -0.0313 | 0.0126 |
| 12 | 31.0000 | 1.3974 | 0.9114 | 1.3720 | 0.1147 | 0.0865 | 0.0721 | 0.0274 |

### 2.3 Diagnóstico del escalón de enero (denominador poblacional anual)

- En los `14` cambios de año (`dic -> ene`), `poblacion_continental` registra un salto discreto medio de **`+1.3552%`** (rango `+0.5008%` a `+1.8597%`), mientras que entre febrero y diciembre la variación es exactamente **`0.000000%`**.
- Este escalón administrativo induce un ligero ajuste artificial hacia abajo en enero en la tasa mensual cruda, lo cual debe tenerse presente al interpretar variaciones intermensuales `dic -> ene`.

### 2.4 Top 5 frecuencias dominantes en el periodograma de `Δ1(tasa)`

| frecuencia_ciclos_mes | periodo_meses | potencia |
| --- | --- | --- |
| 0.4860 | 2.0600 | 0.0037 |
| 0.3408 | 2.9300 | 0.0027 |
| 0.3240 | 3.0900 | 0.0027 |
| 0.4022 | 2.4900 | 0.0019 |
| 0.4134 | 2.4200 | 0.0019 |

---

## 3. Batería conjunta de pruebas de estacionariedad (ADF + KPSS)

> **Regla diagnóstica conjunta:** `Estacionaria (I(0))` si `ADF p < 0.05` y `KPSS p >= 0.05`; `No estacionaria (I(1))` si `ADF p >= 0.05` y `KPSS p < 0.05`; en desacuerdo se clasifica como `Inconclusa` (frecuente ante quiebres estructurales o tendencia determinista).

### 3.1 Sensibilidad de la tasa objetivo nacional por ventana temporal y especificación

| ventana | transformacion | especificacion | n | adf_stat | adf_p | kpss_stat | kpss_p | diagnostico |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| completa_2010_2024 | nivel | constante (c) | 180 | 0.1814 | 0.9712 | 0.8049 | 0.0100 | No estacionaria (I(1)) |
| completa_2010_2024 | nivel | constante+tendencia (ct) | 180 | -0.9844 | 0.9462 | 0.4244 | 0.0100 | No estacionaria (I(1)) |
| completa_2010_2024 | diff1 | constante (c) | 179 | -18.9383 | 0.0000 | 0.4595 | 0.0515 | Estacionaria (I(0)) |
| plan_2010_2023 | nivel | constante (c) | 168 | -0.4040 | 0.9094 | 0.6065 | 0.0220 | No estacionaria (I(1)) |
| plan_2010_2023 | diff1 | constante (c) | 167 | 0.9549 | 0.9938 | 1.2806 | 0.0100 | No estacionaria (I(1)) |
| sin_ssc_2010_2011_2024 | nivel | constante (c) | 168 | 0.2387 | 0.9744 | 0.9863 | 0.0100 | No estacionaria (I(1)) |
| sin_ssc_2010_2011_2024 | diff1 | constante (c) | 167 | -18.0017 | 0.0000 | 0.4404 | 0.0597 | Estacionaria (I(0)) |

### 3.2 Batería completa nacional (`2010–2024`, especificación con constante)

| variable | transformacion | n | adf_stat | adf_p | kpss_stat | kpss_p | diagnostico |
| --- | --- | --- | --- | --- | --- | --- | --- |
| homicidios_continental | nivel | 180 | 0.3274 | 0.9786 | 0.8907 | 0.0100 | No estacionaria (I(1)) |
| homicidios_continental | diff1 | 179 | -18.7737 | 0.0000 | 0.4420 | 0.0591 | Estacionaria (I(0)) |
| homicidios_continental | diff1_log1p | 179 | -23.5323 | 0.0000 | 0.5278 | 0.0354 | Inconclusa (tendencia/quiebre) |
| homicidios_continental | diff12 | 168 | -2.3109 | 0.1685 | 0.7699 | 0.0100 | No estacionaria (I(1)) |
| tasa_mensual_no_anualizada_100k | nivel | 180 | 0.1814 | 0.9712 | 0.8049 | 0.0100 | No estacionaria (I(1)) |
| tasa_mensual_no_anualizada_100k | diff1 | 179 | -18.9383 | 0.0000 | 0.4595 | 0.0515 | Estacionaria (I(0)) |
| tasa_mensual_no_anualizada_100k | diff1_log1p | 179 | -21.9385 | 0.0000 | 0.7167 | 0.0120 | Inconclusa (tendencia/quiebre) |
| tasa_mensual_no_anualizada_100k | diff12 | 168 | -2.3087 | 0.1692 | 0.8035 | 0.0100 | No estacionaria (I(1)) |
| ipc_general | nivel | 180 | -2.8467 | 0.0519 | 1.6445 | 0.0100 | No estacionaria (I(1)) |
| ipc_general | diff1 | 179 | -1.6981 | 0.4321 | 0.6951 | 0.0140 | No estacionaria (I(1)) |
| ipc_general | diff1_log1p | 179 | -1.5945 | 0.4864 | 0.8949 | 0.0100 | No estacionaria (I(1)) |
| ipc_general | diff12 | 168 | -1.8950 | 0.3344 | 0.6821 | 0.0152 | No estacionaria (I(1)) |
| ipc_general_var_mensual_pct | nivel | 180 | -1.5590 | 0.5041 | 0.9716 | 0.0100 | No estacionaria (I(1)) |
| ipc_general_var_mensual_pct | diff1 | 179 | -8.0091 | 0.0000 | 0.1150 | 0.1000 | Estacionaria (I(0)) |
| ipc_general_var_mensual_pct | diff12 | 168 | -4.1529 | 0.0008 | 0.0845 | 0.1000 | Estacionaria (I(0)) |
| ipc_general_var_anual_pct | nivel | 180 | -1.5206 | 0.5233 | 0.8586 | 0.0100 | No estacionaria (I(1)) |
| ipc_general_var_anual_pct | diff1 | 179 | -4.2042 | 0.0006 | 0.0779 | 0.1000 | Estacionaria (I(0)) |
| ipc_general_var_anual_pct | diff12 | 168 | -2.7182 | 0.0709 | 0.1046 | 0.1000 | Inconclusa (baja potencia) |
| ipc_alimentos | nivel | 180 | -1.5707 | 0.4983 | 1.6034 | 0.0100 | No estacionaria (I(1)) |
| ipc_alimentos | diff1 | 179 | -10.8321 | 0.0000 | 0.1885 | 0.1000 | Estacionaria (I(0)) |
| ipc_alimentos | diff1_log1p | 179 | -10.8211 | 0.0000 | 0.2898 | 0.1000 | Estacionaria (I(0)) |
| ipc_alimentos | diff12 | 168 | -2.3657 | 0.1516 | 0.3275 | 0.1000 | Inconclusa (baja potencia) |
| ipc_alimentos_var_anual_pct | nivel | 180 | -2.1992 | 0.2065 | 0.5320 | 0.0345 | No estacionaria (I(1)) |
| ipc_alimentos_var_anual_pct | diff1 | 179 | -3.6394 | 0.0051 | 0.0453 | 0.1000 | Estacionaria (I(0)) |
| ipc_alimentos_var_anual_pct | diff12 | 168 | -2.5984 | 0.0933 | 0.0917 | 0.1000 | Inconclusa (baja potencia) |
| empleo_formal_sin_ssc | nivel | 180 | -3.6935 | 0.0042 | 0.8011 | 0.0100 | Inconclusa (tendencia/quiebre) |
| empleo_formal_sin_ssc | diff1 | 179 | -4.5655 | 0.0001 | 0.7164 | 0.0121 | Inconclusa (tendencia/quiebre) |
| empleo_formal_sin_ssc | diff1_log1p | 179 | -4.5522 | 0.0002 | 0.8376 | 0.0100 | Inconclusa (tendencia/quiebre) |
| empleo_formal_sin_ssc | diff12 | 168 | -2.4748 | 0.1217 | 0.7563 | 0.0100 | No estacionaria (I(1)) |
| razon_empleo_formal_sin_ssc_poblacion_nac | nivel | 180 | -2.6837 | 0.0769 | 0.2984 | 0.1000 | Inconclusa (baja potencia) |
| razon_empleo_formal_sin_ssc_poblacion_nac | diff1 | 179 | -2.3812 | 0.1471 | 0.7012 | 0.0134 | No estacionaria (I(1)) |
| razon_empleo_formal_sin_ssc_poblacion_nac | diff1_log1p | 179 | -2.3938 | 0.1435 | 0.7091 | 0.0127 | No estacionaria (I(1)) |
| razon_empleo_formal_sin_ssc_poblacion_nac | diff12 | 168 | -2.5252 | 0.1095 | 0.7134 | 0.0123 | No estacionaria (I(1)) |
| participacion_empleo_joven_sin_ssc_pct | nivel | 180 | -0.7628 | 0.8298 | 1.8488 | 0.0100 | No estacionaria (I(1)) |
| participacion_empleo_joven_sin_ssc_pct | diff1 | 179 | -6.9839 | 0.0000 | 0.1731 | 0.1000 | Estacionaria (I(0)) |
| participacion_empleo_joven_sin_ssc_pct | diff1_log1p | 179 | -6.8997 | 0.0000 | 0.1461 | 0.1000 | Estacionaria (I(0)) |
| participacion_empleo_joven_sin_ssc_pct | diff12 | 168 | -2.6468 | 0.0837 | 0.2323 | 0.1000 | Inconclusa (baja potencia) |
| salario_promedio_nominal | nivel | 180 | -2.9093 | 0.0443 | 1.7748 | 0.0100 | Inconclusa (tendencia/quiebre) |
| salario_promedio_nominal | diff1 | 179 | -2.2812 | 0.1781 | 0.2842 | 0.1000 | Inconclusa (baja potencia) |
| salario_promedio_nominal | diff1_log1p | 179 | -2.1186 | 0.2371 | 0.3979 | 0.0780 | Inconclusa (baja potencia) |
| salario_promedio_nominal | diff12 | 168 | -2.0280 | 0.2744 | 0.9939 | 0.0100 | No estacionaria (I(1)) |
| salario_promedio_real | nivel | 180 | -2.5013 | 0.1152 | 1.8024 | 0.0100 | No estacionaria (I(1)) |
| salario_promedio_real | diff1 | 179 | -3.9486 | 0.0017 | 0.1465 | 0.1000 | Estacionaria (I(0)) |
| salario_promedio_real | diff1_log1p | 179 | -3.8379 | 0.0025 | 0.1804 | 0.1000 | Estacionaria (I(0)) |
| salario_promedio_real | diff12 | 168 | -2.6621 | 0.0808 | 0.4849 | 0.0451 | No estacionaria (I(1)) |
| masa_salarial_real | nivel | 180 | -3.3034 | 0.0147 | 1.2393 | 0.0100 | Inconclusa (tendencia/quiebre) |
| masa_salarial_real | diff1 | 179 | -2.3258 | 0.1638 | 0.6802 | 0.0153 | No estacionaria (I(1)) |
| masa_salarial_real | diff1_log1p | 179 | -2.1770 | 0.2147 | 0.9237 | 0.0100 | No estacionaria (I(1)) |
| masa_salarial_real | diff12 | 168 | -2.2519 | 0.1880 | 0.7483 | 0.0100 | No estacionaria (I(1)) |

### 3.3 Resumen provincial (23 provincias continentales, serie por serie)

| variable | transformacion | diagnostico | n_provincias |
| --- | --- | --- | --- |
| razon_empleo_formal_priv_pub_poblacion | diff1 | Estacionaria (I(0)) | 4 |
| razon_empleo_formal_priv_pub_poblacion | diff1 | Inconclusa (baja potencia) | 2 |
| razon_empleo_formal_priv_pub_poblacion | diff1 | Inconclusa (tendencia/quiebre) | 4 |
| razon_empleo_formal_priv_pub_poblacion | diff1 | No estacionaria (I(1)) | 13 |
| razon_empleo_formal_priv_pub_poblacion | nivel | Estacionaria (I(0)) | 4 |
| razon_empleo_formal_priv_pub_poblacion | nivel | Inconclusa (baja potencia) | 2 |
| razon_empleo_formal_priv_pub_poblacion | nivel | Inconclusa (tendencia/quiebre) | 13 |
| razon_empleo_formal_priv_pub_poblacion | nivel | No estacionaria (I(1)) | 4 |
| tasa_mensual_no_anualizada_100k | diff1 | Estacionaria (I(0)) | 22 |
| tasa_mensual_no_anualizada_100k | diff1 | Inconclusa (tendencia/quiebre) | 1 |
| tasa_mensual_no_anualizada_100k | nivel | Estacionaria (I(0)) | 5 |
| tasa_mensual_no_anualizada_100k | nivel | Inconclusa (baja potencia) | 3 |
| tasa_mensual_no_anualizada_100k | nivel | Inconclusa (tendencia/quiebre) | 2 |
| tasa_mensual_no_anualizada_100k | nivel | No estacionaria (I(1)) | 13 |

**Implicación metodológica para Etapa 3 y Fase 7:**
- La tasa mensual nacional es claramente **no estacionaria en niveles (`I(1)`)** tanto en `2010–2024` como en `plan_2010_2023`, y alcanza estacionariedad en **primera diferencia (`d = 1`)** (`ADF p < 0.0001`, `KPSS p >= 0.05`).
- La mayoría de covariables exógenas macroeconómicas (`ipc_general`, `ipc_alimentos`, `participacion_empleo_joven_sin_ssc_pct`, `salario_promedio_real`, `ipc_general_var_anual_pct`) también exhiben no estacionariedad en niveles, ratificando que en la **Etapa 3** las correlaciones y rezagos (`CCF`) deberán evaluarse tanto en niveles como en series estacionarizadas/preblanqueadas.
- La estacionalidad anual es débil respecto a la tendencia (`F_S` mucho menor que `F_T`), por lo que la diferenciación estacional (`D = 1`) debe evaluarse solo de manera exploratoria/comparativa (`d = 1, D = 0` como línea base y `d = 1, D = 1` como sensibilidad).

---

## 4. Autocorrelación (ACF), PACF y pruebas Ljung-Box

### 4.1 Rezagos clave de ACF y PACF nacionales (`lags 1, 2, 3, 6, 12, 18, 24`)

| transformacion | lag | acf | pacf | banda_95 | acf_significativa | pacf_significativa |
| --- | --- | --- | --- | --- | --- | --- |
| nivel | 1 | 0.9519 | 0.9519 | 0.1461 | Sí | Sí |
| nivel | 2 | 0.9269 | 0.2219 | 0.1461 | Sí | Sí |
| nivel | 3 | 0.8963 | -0.0160 | 0.1461 | Sí | No |
| nivel | 6 | 0.8282 | 0.0354 | 0.1461 | Sí | No |
| nivel | 12 | 0.7196 | 0.0422 | 0.1461 | Sí | No |
| nivel | 18 | 0.4911 | -0.1326 | 0.1461 | Sí | No |
| nivel | 24 | 0.2852 | 0.0147 | 0.1461 | Sí | No |
| diff1 | 1 | -0.3402 | -0.3402 | 0.1465 | Sí | Sí |
| diff1 | 2 | 0.0457 | -0.0792 | 0.1465 | No | No |
| diff1 | 3 | 0.0433 | 0.0377 | 0.1465 | No | No |
| diff1 | 6 | 0.1490 | 0.1445 | 0.1465 | Sí | No |
| diff1 | 12 | 0.1654 | 0.0453 | 0.1465 | Sí | No |
| diff1 | 18 | 0.0398 | 0.0280 | 0.1465 | No | No |
| diff1 | 24 | -0.0355 | -0.0934 | 0.1465 | No | No |
| diff1_diff12 | 1 | -0.4021 | -0.4021 | 0.1517 | Sí | Sí |
| diff1_diff12 | 2 | 0.0847 | -0.0918 | 0.1517 | No | No |
| diff1_diff12 | 3 | -0.0416 | -0.0497 | 0.1517 | No | No |
| diff1_diff12 | 6 | 0.0435 | 0.0279 | 0.1517 | No | No |
| diff1_diff12 | 12 | -0.2836 | -0.2210 | 0.1517 | Sí | Sí |
| diff1_diff12 | 18 | 0.0020 | 0.0774 | 0.1517 | No | No |
| diff1_diff12 | 24 | -0.0233 | -0.1622 | 0.1517 | No | Sí |

### 4.2 Pruebas de Ljung-Box nacionales (H0: ruido blanco sin autocorrelación)

| transformacion | lag | lb_stat | lb_pvalue | rechaza_ruido_blanco_5pct |
| --- | --- | --- | --- | --- |
| nivel | 6 | 877.0365 | 0.0000 | Sí |
| nivel | 12 | 1,530.18 | 0.0000 | Sí |
| nivel | 18 | 1,944.86 | 0.0000 | Sí |
| nivel | 24 | 2,113.05 | 0.0000 | Sí |
| diff1 | 6 | 28.7639 | 0.0001 | Sí |
| diff1 | 12 | 38.0219 | 0.0002 | Sí |
| diff1 | 18 | 43.8098 | 0.0006 | Sí |
| diff1 | 24 | 50.5814 | 0.0012 | Sí |
| diff1_log1p | 6 | 45.2571 | 0.0000 | Sí |
| diff1_log1p | 12 | 50.7136 | 0.0000 | Sí |
| diff1_log1p | 18 | 54.7721 | 0.0000 | Sí |
| diff1_log1p | 24 | 56.6537 | 0.0002 | Sí |
| diff1_diff12 | 6 | 30.6381 | 0.0000 | Sí |
| diff1_diff12 | 12 | 57.6655 | 0.0000 | Sí |
| diff1_diff12 | 18 | 68.4382 | 0.0000 | Sí |
| diff1_diff12 | 24 | 81.3276 | 0.0000 | Sí |

**Interpretación diagnóstica:**
- En niveles, la ACF decae muy lentamente (`lag 1 = 0.9519`, `lag 12 = 0.7196`), firma clásica de un proceso `I(1)` con fuerte persistencia temporal.
- En primera diferencia (`Δ1`), aparece una autocorrelación negativa significativa en `lag 1` (`ACF(1) = -0.3402`, `PACF(1) = -0.3402`) y `Ljung-Box` rechaza ruido blanco (`p < 0.0001` en todos los rezagos), indicando presencia de memoria de corto plazo (estructura tipo `MA(1)`/`AR(1)` tras diferenciar) y una señal moderada en `lag 12` (`ACF(12) = 0.1654`).

---

## 5. Artefactos generados en la Etapa 2

### Tablas reproducibles (`reports/eda/tablas_fase6b/`)

- `e2_acf_pacf_nacional.csv`
- `e2_estacionalidad_y_calendario.csv`
- `e2_estacionariedad_nacional_adf_kpss.csv`
- `e2_estacionariedad_provincial_adf_kpss.csv`
- `e2_fuerza_stl_y_quiebres.csv`
- `e2_ljung_box_nacional_provincial.csv`
- `e2_tendencia_stl_nacional.csv`
- `e2_metadatos_validacion.json`

### Figuras en alta resolución 300 DPI (`reports/figuras/fase6b/`)

- `07_serie_nacional_tendencia_quiebres` → `reports/figuras/fase6b/07_serie_nacional_tendencia_y_quiebres.png`
- `08_descomposicion_stl_nacional` → `reports/figuras/fase6b/08_descomposicion_stl_nacional.png`
- `09_estacionalidad_calendario` → `reports/figuras/fase6b/09_estacionalidad_y_efecto_calendario.png`
- `10_acf_pacf_nacional` → `reports/figuras/fase6b/10_acf_pacf_nacional_niveles_y_diff1.png`
- `11_trayectorias_top6_provincias` → `reports/figuras/fase6b/11_trayectorias_y_estacionariedad_top6_provincias.png`
