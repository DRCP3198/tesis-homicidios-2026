# Análisis temporal y cambios de régimen (Fase 6B.1)

- **Insumo homicidios**: `data/processed/homi_final.parquet`
- **Insumo panel nacional**: `data/processed/fase6a/panel_nacional_mensual.parquet`
- **Directorio de Parquets**: `data/processed/fase6b`
- **Directorio de figuras**: `reports/figures/eda`
- **Reporte**: `reports/eda/analisis_temporal.md`
- **anio_max (entrenamiento)**: 2023
- **Parquets**: `catalogo_hitos_seguridad_mensual.parquet`, `series_temporales_eda_6b.parquet`, `quiebres_pelt_6b.parquet`, `composicion_temporal_6b.parquet`
- **Figuras**: `eda_6b_series_multirresolucion.png`, `eda_6b_stl_comparativo.png`, `eda_6b_quiebres_pelt_principal.png`, `eda_6b_pelt_sensibilidad_alcance.png`, `eda_6b_composicion_temporal.png`, `eda_6b_heatmap_dia_hora.png`

## 1. Multirresolución y descomposición STL

- Alcances: `completo` (2010-2024, `MS`/`QS`/`YS`) y `entrenamiento` (`anio <= 2023`, solo `MS`, 168 meses).
- `STL(period=12, seasonal=7, robust=True)` aplicada en niveles y en `log1p(y)`; el alcance `entrenamiento` se descompone sobre una copia recortada (sin fuga de `2024` en adelante).
- Total de homicidios conservado en `MS`/`QS`/`YS`: **38565**; diferencia mensual máxima contra Fase 6A: **0**.
- Error máximo de reconstrucción STL: niveles `5.684e-14`, `log1p` `8.882e-16`; cierre aditivo de tasas: `QS` `1.776e-15`, `YS` `1.776e-15`.

| Año | Homicidios | Población continental | Tasa anual por 100k |
| --- | --- | --- | --- |
| 2010 | 2624 | 14858227 | 17.6602 |
| 2011 | 2343 | 15134540 | 15.4811 |
| 2012 | 1922 | 15414104 | 12.4691 |
| 2013 | 1725 | 15690796 | 10.9937 |
| 2014 | 1307 | 15967368 | 8.1854 |
| 2015 | 1045 | 16241887 | 6.4340 |
| 2016 | 953 | 16504686 | 5.7741 |
| 2017 | 956 | 16764920 | 5.7024 |
| 2018 | 989 | 17049678 | 5.8007 |
| 2019 | 1180 | 17328350 | 6.8097 |
| 2020 | 1362 | 17497613 | 7.7839 |
| 2021 | 2472 | 17585248 | 14.0572 |
| 2022 | 4769 | 17685838 | 26.9651 |
| 2023 | 7957 | 17805023 | 44.6896 |
| 2024 | 6961 | 17936491 | 38.8092 |

## 2. Quiebres PELT y consenso entre alcances

- `PELT(jump=1, min_size=6)`: 24 configuraciones `{completo, entrenamiento} x {log1p, tasa} x {l2, rbf} x {0.5, 1.0, 2.0}`.
- Configuraciones `l2` con respaldo `std` (MAD = 0): 0; configuraciones con 0 quiebres (fila centinela `SIN_QUIEBRE`): 0.
- Contrato para consumidores: filtrar `orden_quiebre > 0` al contar o graficar quiebres.

| Alcance | Serie/modelo | Mult. | N quiebres | sigma_hat | gamma_rbf | pen_efectiva | Quiebres [hito más cercano, distancia] |
| --- | --- | --- | --- | --- | --- | --- | --- |
| completo | log1p/l2 | 0.5 | 17 | 0.1007 | NaN | 0.0527 | 2010-07, 2011-08, 2012-06, 2014-02, 2014-09, 2015-07, 2017-06, 2017-12, 2019-04, 2020-08, 2021-02 [CRISIS_CARCELARIA +0], 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2], 2022-09 [ESTADO_EXCEPCION_SEGURIDAD +1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0], 2024-01 [ESTADO_EXCEPCION_SEGURIDAD +0], 2024-07 [ESTADO_EXCEPCION_SEGURIDAD +2] |
| completo | log1p/l2 | 1.0 | 13 | 0.1007 | NaN | 0.1053 | 2010-07, 2012-04, 2014-02, 2015-07, 2019-04, 2020-08, 2021-02 [CRISIS_CARCELARIA +0], 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2], 2022-09 [ESTADO_EXCEPCION_SEGURIDAD +1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0], 2024-01 [ESTADO_EXCEPCION_SEGURIDAD +0], 2024-07 [ESTADO_EXCEPCION_SEGURIDAD +2] |
| completo | log1p/l2 | 2.0 | 8 | 0.1007 | NaN | 0.2106 | 2012-04, 2014-02, 2015-07, 2019-04, 2020-10, 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2], 2022-12 [ESTADO_EXCEPCION_SEGURIDAD +1] |
| completo | log1p/rbf | 0.5 | 5 | NaN | 2.516259 | 2.5965 | 2012-04, 2014-05, 2020-10, 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-12 [ESTADO_EXCEPCION_SEGURIDAD +1] |
| completo | log1p/rbf | 1.0 | 3 | NaN | 2.516259 | 5.1930 | 2014-02, 2020-10, 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2] |
| completo | log1p/rbf | 2.0 | 3 | NaN | 2.516259 | 10.3859 | 2014-02, 2020-10, 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2] |
| completo | tasa/l2 | 0.5 | 15 | 0.0948 | NaN | 0.0467 | 2010-07, 2011-08, 2012-04, 2012-10, 2014-02, 2015-07, 2019-04, 2020-08, 2021-02 [CRISIS_CARCELARIA +0], 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2], 2022-09 [ESTADO_EXCEPCION_SEGURIDAD +1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0], 2024-01 [ESTADO_EXCEPCION_SEGURIDAD +0], 2024-07 [ESTADO_EXCEPCION_SEGURIDAD +2] |
| completo | tasa/l2 | 1.0 | 14 | 0.0948 | NaN | 0.0934 | 2010-07, 2011-08, 2012-04, 2014-02, 2015-07, 2019-04, 2020-08, 2021-02 [CRISIS_CARCELARIA +0], 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2], 2022-09 [ESTADO_EXCEPCION_SEGURIDAD +1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0], 2024-01 [ESTADO_EXCEPCION_SEGURIDAD +0], 2024-07 [ESTADO_EXCEPCION_SEGURIDAD +2] |
| completo | tasa/l2 | 2.0 | 11 | 0.0948 | NaN | 0.1868 | 2010-07, 2012-04, 2014-02, 2015-02, 2020-10, 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2], 2022-09 [ESTADO_EXCEPCION_SEGURIDAD +1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0], 2024-01 [ESTADO_EXCEPCION_SEGURIDAD +0], 2024-07 [ESTADO_EXCEPCION_SEGURIDAD +2] |
| completo | tasa/rbf | 0.5 | 6 | NaN | 2.699738 | 2.5965 | 2012-04, 2014-02, 2020-10, 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-09 [ESTADO_EXCEPCION_SEGURIDAD +1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0] |
| completo | tasa/rbf | 1.0 | 5 | NaN | 2.699738 | 5.1930 | 2012-04, 2014-02, 2021-02 [CRISIS_CARCELARIA +0], 2022-01 [ESTADO_EXCEPCION_SEGURIDAD +3], 2022-12 [ESTADO_EXCEPCION_SEGURIDAD +1] |
| completo | tasa/rbf | 2.0 | 2 | NaN | 2.699738 | 10.3859 | 2014-02, 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1] |
| entrenamiento | log1p/l2 | 0.5 | 15 | 0.1027 | NaN | 0.0541 | 2010-07, 2011-08, 2012-06, 2014-02, 2014-09, 2015-07, 2017-06, 2017-12, 2019-04, 2020-08, 2021-02 [CRISIS_CARCELARIA +0], 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2], 2022-09 [ESTADO_EXCEPCION_SEGURIDAD +1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0] |
| entrenamiento | log1p/l2 | 1.0 | 11 | 0.1027 | NaN | 0.1081 | 2010-07, 2012-04, 2014-02, 2015-07, 2019-04, 2020-08, 2021-02 [CRISIS_CARCELARIA +0], 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2], 2022-09 [ESTADO_EXCEPCION_SEGURIDAD +1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0] |
| entrenamiento | log1p/l2 | 2.0 | 8 | 0.1027 | NaN | 0.2163 | 2012-04, 2014-02, 2015-07, 2019-04, 2020-10, 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-04 [ESTADO_EXCEPCION_SEGURIDAD -1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0] |
| entrenamiento | log1p/rbf | 0.5 | 6 | NaN | 3.211161 | 2.5620 | 2012-04, 2014-07, 2019-04, 2021-02 [CRISIS_CARCELARIA +0], 2022-01 [ESTADO_EXCEPCION_SEGURIDAD +3], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0] |
| entrenamiento | log1p/rbf | 1.0 | 5 | NaN | 3.211161 | 5.1240 | 2012-04, 2014-05, 2020-10, 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-12 [ESTADO_EXCEPCION_SEGURIDAD +1] |
| entrenamiento | log1p/rbf | 2.0 | 2 | NaN | 3.211161 | 10.2479 | 2014-02, 2021-02 [CRISIS_CARCELARIA +0] |
| entrenamiento | tasa/l2 | 0.5 | 14 | 0.0854 | NaN | 0.0373 | 2010-07, 2011-08, 2012-04, 2012-10, 2014-02, 2014-09, 2015-07, 2019-04, 2020-08, 2021-02 [CRISIS_CARCELARIA +0], 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2], 2022-09 [ESTADO_EXCEPCION_SEGURIDAD +1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0] |
| entrenamiento | tasa/l2 | 1.0 | 12 | 0.0854 | NaN | 0.0747 | 2010-07, 2011-08, 2012-04, 2014-02, 2015-07, 2019-04, 2020-08, 2021-02 [CRISIS_CARCELARIA +0], 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2], 2022-09 [ESTADO_EXCEPCION_SEGURIDAD +1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0] |
| entrenamiento | tasa/l2 | 2.0 | 10 | 0.0854 | NaN | 0.1493 | 2010-07, 2012-04, 2014-02, 2015-07, 2019-04, 2021-02 [CRISIS_CARCELARIA +0], 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-03 [ESTADO_EXCEPCION_SEGURIDAD -2], 2022-09 [ESTADO_EXCEPCION_SEGURIDAD +1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0] |
| entrenamiento | tasa/rbf | 0.5 | 6 | NaN | 3.858021 | 2.5620 | 2012-04, 2014-02, 2020-10, 2021-09 [ESTADO_EXCEPCION_SEGURIDAD -1], 2022-09 [ESTADO_EXCEPCION_SEGURIDAD +1], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0] |
| entrenamiento | tasa/rbf | 1.0 | 5 | NaN | 3.858021 | 5.1240 | 2012-04, 2014-02, 2020-11 [CRISIS_CARCELARIA -3], 2022-01 [ESTADO_EXCEPCION_SEGURIDAD +3], 2023-03 [ESTADO_EXCEPCION_SEGURIDAD +0] |
| entrenamiento | tasa/rbf | 2.0 | 2 | NaN | 3.858021 | 10.2479 | 2014-02, 2021-02 [CRISIS_CARCELARIA +0] |

### Consenso (±1 mes) y concordancia entre alcances (multiplicador 1.0x)

**completo** (T=180):

| Periodo ancla | Configuraciones coincidentes |
| --- | --- |
| 2010-07 | 2: log1p/l2, tasa/l2 |
| 2012-04 | 3: log1p/l2, tasa/l2, tasa/rbf |
| 2014-02 | 4: log1p/l2, log1p/rbf, tasa/l2, tasa/rbf |
| 2015-07 | 2: log1p/l2, tasa/l2 |
| 2019-04 | 2: log1p/l2, tasa/l2 |
| 2020-08 | 2: log1p/l2, tasa/l2 |
| 2021-02 | 3: log1p/l2, tasa/l2, tasa/rbf |
| 2021-09 | 2: log1p/l2, tasa/l2 |
| 2022-03 | 3: log1p/l2, log1p/rbf, tasa/l2 |
| 2022-09 | 2: log1p/l2, tasa/l2 |
| 2023-03 | 2: log1p/l2, tasa/l2 |
| 2024-01 | 2: log1p/l2, tasa/l2 |
| 2024-07 | 2: log1p/l2, tasa/l2 |

**entrenamiento** (T=168):

| Periodo ancla | Configuraciones coincidentes |
| --- | --- |
| 2010-07 | 2: log1p/l2, tasa/l2 |
| 2012-04 | 4: log1p/l2, log1p/rbf, tasa/l2, tasa/rbf |
| 2014-02 | 3: log1p/l2, tasa/l2, tasa/rbf |
| 2015-07 | 2: log1p/l2, tasa/l2 |
| 2019-04 | 2: log1p/l2, tasa/l2 |
| 2020-08 | 2: log1p/l2, tasa/l2 |
| 2020-10 | 2: log1p/rbf, tasa/rbf |
| 2021-02 | 2: log1p/l2, tasa/l2 |
| 2021-09 | 3: log1p/l2, log1p/rbf, tasa/l2 |
| 2022-03 | 2: log1p/l2, tasa/l2 |
| 2022-09 | 2: log1p/l2, tasa/l2 |
| 2023-03 | 3: log1p/l2, tasa/l2, tasa/rbf |

| Config. 1.0x | Quiebres completo | Quiebres entrenamiento | Concordantes (completo < T_train) |
| --- | --- | --- | --- |
| log1p/l2 | 2010-07, 2012-04, 2014-02, 2015-07, 2019-04, 2020-08, 2021-02, 2021-09, 2022-03, 2022-09, 2023-03, 2024-01, 2024-07 | 2010-07, 2012-04, 2014-02, 2015-07, 2019-04, 2020-08, 2021-02, 2021-09, 2022-03, 2022-09, 2023-03 | 11/11 |
| log1p/rbf | 2014-02, 2020-10, 2022-03 | 2012-04, 2014-05, 2020-10, 2021-09, 2022-12 | 1/3 |
| tasa/l2 | 2010-07, 2011-08, 2012-04, 2014-02, 2015-07, 2019-04, 2020-08, 2021-02, 2021-09, 2022-03, 2022-09, 2023-03, 2024-01, 2024-07 | 2010-07, 2011-08, 2012-04, 2014-02, 2015-07, 2019-04, 2020-08, 2021-02, 2021-09, 2022-03, 2022-09, 2023-03 | 12/12 |
| tasa/rbf | 2012-04, 2014-02, 2021-02, 2022-01, 2022-12 | 2012-04, 2014-02, 2020-11, 2022-01, 2023-03 | 3/5 |

**Límites metodológicos**:

- *Efecto escalera*: `PELT` con modelos constantes por tramos (`l2`/`rbf`) aproxima la rampa 2021-2023 con saltos escalonados; los quiebres múltiples sucesivos son esperables y no equivalen a múltiples shocks.
- *Puntos ciegos* por `min_size=6`: inicial `2010-01..2010-06` y terminal (últimos 5 meses): `2024-08..2024-12` en `completo` y `2023-08..2023-12` en `entrenamiento`.
- `alerta_quiebre_ssc_2010` no es un quiebre en homicidios (ver sección 4).

## 3. Catálogo de hitos y auditoría de colinealidad

| Dummy | Meses activos (completo) | Varianza (completo) | Meses activos (anio <= 2023) | Varianza (entrenamiento) | Elegible |
| --- | --- | --- | --- | --- | --- |
| hito_covid_confinamiento | 7 | 0.037585 | 7 | 0.040170 | sí |
| hito_crisis_carcelaria | 35 | 0.157511 | 35 | 0.165918 | sí |
| hito_estado_excepcion_seguridad | 25 | 0.120267 | 14 | 0.076846 | sí |
| hito_conflicto_armado_interno | 12 | 0.062570 | 0 | 0.000000 | no (varianza cero) |

- Rango de `[1, X_elegibles]`: completo = 5 (colinealidad exacta: no); entrenamiento = 4 (colinealidad exacta: no).
- Dummies excluidas en entrenamiento: `hito_conflicto_armado_interno`.
- `6B.3` y Fase 7 deben recalcular `var(ddof=1) == 0.0` sobre su ventana y excluir las dummies constantes.

| Hito | Inicio | Fin | Meses |
| --- | --- | --- | --- |
| COVID_CONFINAMIENTO | 2020-03 | 2020-09 | 7 |
| CRISIS_CARCELARIA | 2021-02 | 2023-12 | 35 |
| ESTADO_EXCEPCION_SEGURIDAD | 2021-10 | 2021-12 | 3 |
| ESTADO_EXCEPCION_SEGURIDAD | 2022-05 | 2022-06 | 2 |
| ESTADO_EXCEPCION_SEGURIDAD | 2022-08 | 2022-09 | 2 |
| ESTADO_EXCEPCION_SEGURIDAD | 2022-11 | 2022-12 | 2 |
| ESTADO_EXCEPCION_SEGURIDAD | 2023-03 | 2023-05 | 3 |
| ESTADO_EXCEPCION_SEGURIDAD | 2023-08 | 2023-09 | 2 |
| ESTADO_EXCEPCION_SEGURIDAD | 2024-01 | 2024-03 | 3 |
| CONFLICTO_ARMADO_INTERNO | 2024-01 | 2024-12 | 12 |
| ESTADO_EXCEPCION_SEGURIDAD | 2024-05 | 2024-12 | 8 |

Notas de transición del catálogo:

- `2023-12`: Cierre de régimen penitenciario (CRISIS_CARCELARIA) previo al relevo normativo de 2024-01.
- `2024-01`: Relevo normativo desde CRISIS_CARCELARIA (2023-12) hacia CONFLICTO_ARMADO_INTERNO (D.E. 111).
- `2024-04`: hito_estado_excepcion_seguridad = 0 por regla >= 10 días: D.E. 193 expiró el 07-abr-2024 y D.E. 250 se emitió el 30-abr-2024 (8 días < 10).

Quiebres `PELT` 1.0x sobre mes con hito activo:

| Alcance | Quiebres 1.0x | En hito activo | Con inicio de hito a ±3 meses |
| --- | --- | --- | --- |
| completo | 35 | 20 | 18 |
| entrenamiento | 33 | 16 | 15 |

## 4. Advertencia exógena REESS/IESS 2010

- `alerta_quiebre_ssc_2010` marca 12 meses del panel de Fase 6A y corresponde a un corte administrativo del Seguro Social Campesino (SSC) dentro del REESS/IESS en 2010, no a un quiebre en homicidios policiales.
- Debe tratarse como advertencia de covariable exógena en `6B.3`/Fase 7 y mantenerse separada de los quiebres `PELT`.

## 5. Composición delictiva

Totales acumulados 2010-2024 (`YS`); la figura 5 agrupa en `OTRAS_CATEGORIAS` tras el Top-5 por variable.

**tipo_arma** (3 categorías):

| Categoría | Homicidios | Porcentaje |
| --- | --- | --- |
| FUEGO | 28312 | 73.41 |
| BLANCA | 6442 | 16.70 |
| OTRAS | 3811 | 9.88 |

**zona_tipo** (3 categorías):

| Categoría | Homicidios | Porcentaje |
| --- | --- | --- |
| URBANO | 28667 | 74.33 |
| RURAL | 9663 | 25.06 |
| SD | 235 | 0.61 |

**lugar_especifico** (5 categorías):

| Categoría | Homicidios | Porcentaje |
| --- | --- | --- |
| VIA PUBLICA | 23547 | 61.06 |
| HOGAR | 8024 | 20.81 |
| OTRO | 5698 | 14.78 |
| CENTRO DE REHABILITACION SOCIAL | 806 | 2.09 |
| VEHICULO | 490 | 1.27 |

**tipo_delito** (4 categorías):

| Categoría | Homicidios | Porcentaje |
| --- | --- | --- |
| ASESINATO | 30609 | 79.37 |
| HOMICIDIO | 6948 | 18.02 |
| FEMICIDIO | 779 | 2.02 |
| SICARIATO | 229 | 0.59 |

## 6. Perfil semanal/circadiano 7×24 y diagnóstico AUX_HORA_SISTEMA

| Indicador | Valor |
| --- | --- |
| n_total_homi | 38565 |
| n_incluidos_heatmap | 38565 |
| n_excluidos_heatmap | 0 |
| n_hora_valida | 38565 |
| n_aux_nulo | 0 |
| n_aux_en_rango | 38565 |
| n_aux_fuera_rango | 0 |
| n_discrepancias_exactas | 0 |
| n_discrepancias_circulares_gt_1h | 0 |

- `hora_aproximada` inválida se excluye sin imputar desde `AUX_HORA_SISTEMA`, que se usa solo como diagnóstico (`0-23`).

| Día | Homicidios incluidos |
| --- | --- |
| LUNES | 5002 |
| MARTES | 4623 |
| MIERCOLES | 4489 |
| JUEVES | 4618 |
| VIERNES | 5293 |
| SABADO | 6720 |
| DOMINGO | 7820 |

Celdas más frecuentes (día, hora):

| Día | Hora | Homicidios |
| --- | --- | --- |
| SABADO | 20 | 554 |
| SABADO | 23 | 549 |
| SABADO | 21 | 533 |
| DOMINGO | 01 | 513 |
| DOMINGO | 21 | 512 |
