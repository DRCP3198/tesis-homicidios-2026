# Informe Maestro — Fase 6B: Análisis Exploratorio y Estadístico Multivariable

**Tesis:** *Series de tiempo usando multivariables enfocadas a homicidios para la localización en espacio y tiempo del delito en Ecuador*  
**Cobertura temporal verificada:** `2010-01` a `2024-12` (`180` meses; `38,565` homicidios continentales verificados en las 5 fuentes).  
**Principio de reproducibilidad:** Ejecución determinista en modo estrictamente de solo lectura sobre los artefactos congelados de la Fase 6A (`data/processed/fase6a/`) y Fase 5 (`data/processed/homi_final.parquet`).

---

## 1. Resumen ejecutivo de la ejecución e integridad criptográfica

| etapa | modulo | tablas_csv | figuras_png | duracion_seg | reporte |
| --- | --- | --- | --- | --- | --- |
| Etapa 1 | Descriptivo y univariable | 15 | 6 | 10.0800 | etapa1_descriptivo_univariable.md |
| Etapa 2 | Dinámica temporal | 7 | 5 | 10.1800 | etapa2_dinamica_temporal.md |
| Etapa 3 | Relaciones multivariables | 10 | 5 | 9.6300 | etapa3_relaciones_multivariables.md |
| Etapa 4 | Dependencia espacial | 8 | 4 | 31.5900 | etapa4_dependencia_espacial.md |

- **Total de artefactos producidos:** **`40` tablas CSV**, **`5` archivos JSON** (`e1`–`e4` + `fase6b_manifiesto_validacion.json`), **`20` figuras PNG a 300 DPI** y **`5` informes técnicos Markdown**.
- **Auditoría SHA-256 de inmutabilidad:** `APROBADA (0 bytes alterados en los 7 insumos fuente)`.

| archivo_fuente | sha256_prefijo_16 | estado_inmutabilidad |
| --- | --- | --- |
| homi_final.parquet | `c4fcdbeee54f9c4d...` | Inmutable (verificado) |
| panel_nacional_mensual.parquet | `e5444ee0dcab71b5...` | Inmutable (verificado) |
| panel_provincial_mensual.parquet | `2a055c0930fa1844...` | Inmutable (verificado) |
| poblacion_cantonal_2010_2035.parquet | `bd534ae7f5d5fd2d...` | Inmutable (verificado) |
| tasas_homicidios_cantonal_anual.parquet | `4eb18d0fe673bbc1...` | Inmutable (verificado) |
| tasas_homicidios_cantonal_mensual.parquet | `67410a12b31bf494...` | Inmutable (verificado) |
| unidades_cantonales_continental.gpkg | `ad6cc43ae0724e0b...` | Inmutable (verificado) |

---

## 2. Síntesis integrada de hallazgos empíricos (Etapas 1 a 4)

### 2.1 Etapa 1 — Estructura distribucional, concentración territorial y regímenes

| tipo_corte | periodo_grupo | n_meses | total_homicidios | pct_homicidios_total | homicidios_media_mes | tasa_media_mes_100k | tasa_mediana_mes_100k |
| --- | --- | --- | --- | --- | --- | --- | --- |
| regimen_temporal | 2010-2017 | 96 | 12,875 | 33.3900 | 134.1100 | 0.8615 | 0.8118 |
| regimen_temporal | 2018-2020 | 36 | 3,531 | 9.1600 | 98.0800 | 0.5665 | 0.5344 |
| regimen_temporal | 2021-2024 | 48 | 22,159 | 57.4600 | 461.6500 | 2.5942 | 2.7105 |
| ventana_tesis | plan_2010_2023 | 168 | 31,604 | 81.9500 | 188.1200 | 1.1238 | 0.8166 |
| ventana_tesis | extension_2024 | 12 | 6,961 | 18.0500 | 580.0800 | 3.2341 | 3.3423 |

- **Asimetría, sobredispersión e inflación de ceros:** Los conteos presentan sobredispersión extrema en las cuatro escalas (varianza/media entre `36.04` en cantonal mensual y `396.53` en cantonal anual), con **`74.98%` de celdas en cero** a nivel cantonal mensual (`29,422 / 39,240`) y `5` cantones continentales sin eventos en 15 años.
- **Concentración territorial extrema:** Índice de Gini = **`0.6955`** a escala provincial (`6` de `23` provincias concentran >80% de homicidios) y **`0.8025`** a escala cantonal (`38` de `218` cantones = `17.4%` concentran >80%).
- **Escalada reciente (`2021–2024`):** Apenas 4 años (`26.7%` del periodo) concentran **`57.46%`** de los homicidios de todo el lapso `2010–2024` (`22,159 / 38,565`), acompañados de una transformación del perfil criminológico (`homi_final.parquet`: predominio de `ASESINATO` con `91.56%` en `2021–2024` y uso intensivo de arma de fuego).
- **Problema de los números pequeños:** Las tasas mensuales crudas más altas corresponden a cantones de baja población con 1–6 eventos (ej. Chilla `81.57 / 100k` con 2 casos), lo que impide usar tasas crudas sin ponderación poblacional o suavizado Empirical Bayes.

### 2.2 Etapa 2 — Dinámica temporal, estacionalidad y estacionariedad

- **Dominio absoluto de la tendencia y quiebre estructural 2021:** La descomposición STL nacional arroja fuerza de tendencia **`F_T = 0.9312`** frente a una fuerza estacional mínima (**`F_S = 0.0094`**). La prueba F de Chow confirma un quiebre estructural severo en `2021-01` (`F = 510.91`, `p = 0.000000`), replicado en las 6 provincias principales.
- **Efecto calendario y escalón poblacional de enero:** La estacionalidad mensual es estadísticamente débil (`Kruskal-Wallis p = 0.9052` en `Δ1` ajustado por días del mes). El denominador poblacional anual introduce un salto discreto medio de **`+1.3552%`** en cada transición `dic -> ene` (`0.0000%` en feb–dic).
- **Integración `I(1)` y memoria de corto plazo:** La batería conjunta `ADF + KPSS` clasifica la tasa mensual nacional y la mayoría de covariables macro como **`I(1)` en niveles**, alcanzando estacionariedad en primera diferencia **`d = 1`** (`22` de `23` provincias también resultan `I(0)` tras `Δ1`). En `Δ1`, la tasa nacional exhibe `ACF(1) = -0.3402` y `Ljung-Box p < 0.0001`, evidenciando dependencia temporal aprovechable de corto plazo (`AR/MA` de orden bajo) y señal estacional moderada en `lag 12`.

### 2.3 Etapa 3 — Relaciones multivariables, multicolinealidad (VIF), rezagos y escalamiento

- **Desenmascaramiento de correlaciones espurias:** En niveles, diversas covariables macroeconómicas muestran correlaciones aparentemente significativas con la tasa nacional; sin embargo, al diferenciar (`Δ1`) para eliminar tendencias comunes `I(1)`, **`0` covariables** mantienen significancia contemporánea tras ajuste FDR (`p_fdr >= 0.05`). A nivel provincial, el `93.98%–99.26%` de la varianza de las covariables laborales es *between* (estructural entre provincias), mientras que el `73.36%` de la varianza de la tasa de homicidios es *within* (temporal).
- **Depuración de multicolinealidad (`VIF < 5`):**
  - *Nacional en niveles:* `['ipc_general_var_mensual_pct', 'ipc_alimentos_var_anual_pct', 'razon_empleo_formal_sin_ssc_poblacion_nac', 'salario_promedio_real']`.
  - *Nacional en diferencias (`Δ1`):* `['ipc_general_var_mensual_pct', 'ipc_general_var_anual_pct', 'ipc_alimentos_var_anual_pct', 'razon_empleo_formal_sin_ssc_poblacion_nac', 'participacion_empleo_joven_sin_ssc_pct', 'salario_promedio_real']`.
  - *Provincial limpio:* `['razon_empleo_formal_priv_pub_poblacion', 'participacion_empleo_privado_pct']` (VIF `1.55` pooled / `1.02` en `Δ1`; se descartan plazas absolutas cuya identidad `total = privado + publico` genera `VIF = ∞`).
- **Rezagos temporales sin fuga de datos (`k = 1..12`):** La señal rezagada más destacada sobre `Δ1(tasa)` corresponde a `ipc_alimentos_var_anual_pct` en `lag = 5` meses (`r = -0.2633`, `p_fdr = 0.0322`), con atenuación tras preblanqueo AR (`p_fdr = 0.0576`). Ninguna prueba de precedencia temporal de Granger supera el umbral FDR del 5%. **Se reafirma que ninguna asociación estadística demuestra causalidad estructural.**

### 2.4 Etapa 4 — Dependencia espacial, pruebas múltiples (FDR-BH) y efecto MAUP

- **Topología validada (`0` islas):** Construyendo contigüidad `Queen` por intersección geométrica planar (`EPSG:32717`), se garantiza **`0` islas** en `queen_cantonal`, `knn6_cantonal` y `queen_provincial`, corrigiendo el defecto de coincidencia bit a bit de vértices que excluía a `14` cantones (incluido Durán `0907`).
- **Evidencia inferencial global confirmada tras ajuste FDR-BH (`Moran_Rate`):** Aunque la Etapa 4 ejecuta `90` pruebas globales (`45` de `Moran_Rate` y `45` de `Moran` clásico) que **no son independientes** (ventanas temporales solapadas y análisis de sensibilidad de matriz/estimador), al separar familias principales y aplicar FDR-BH la autocorrelación espacial **global cantonal** se confirma en **`15/15` años (`p_fdr ≤ 0.0030`)** y **`3/3` regímenes disjuntos (`I = 0.5262`, `p_fdr = 0.0010` en `2021–2024`)**, manteniéndose incluso bajo la cota conservadora conjunta `m = 45` (`40/40` cantonales significativas). En contraste, a escala provincial (`N = 23`), **`0/3` regímenes** resultan significativos (`p_sim = 0.0920` en `2021–2024`), confirmando el **efecto de agregación (MAUP)**.
- **Evidencia inferencial local tras corrección por multiplicidad (`Benjamini-Hochberg`, familia primaria `m = 218` por corte y estadístico):** Al ajustar por pruebas múltiples (`alpha = 0.05`), **`0` cantones superan FDR-BH en LISA** y **`0` cantones superan FDR-BH en Getis-Ord `Gi*`** en `2021–2024` (resultado idéntico en todos los cortes y bajo sensibilidad conjunta `m = 872`, donde LISA FDR = `0` y `Gi*` FDR = `0`). Por ello, **no se declaran clústeres LISA ni hotspots `Gi*` confirmados inferencialmente a nivel individual** con `M = 999` permutaciones.
- **Patrón exploratorio nominal (`p_sim < 0.05`, sin ajuste FDR):** De forma estrictamente descriptiva y exploratoria, las clasificaciones nominales sugieren un desplazamiento del corredor de alta incidencia hacia el litoral centro-sur (`Guayas–Los Ríos–El Oro–Azuay costero`), donde **`22` cantones `HH` nominales** concentran **`52.21%`** de los homicidios de `2021–2024` y `Gi*` nominal señala `21` hotspots y `46` coldspots; todos figuran como `NS` tras ajuste FDR-BH.

**Top 10 cantones del patrón exploratorio nominal `HH` en `2021–2024` (sin confirmación inferencial FDR-BH):**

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

---

## 3. Especificación formal de decisiones e insumos para la Fase 7 (Modelado)

| Dimensión de diseño | Escala Nacional (`n = 180`) | Escala Provincial (`23 × 180 = 4,140`) | Escala Cantonal (`218 × 180 = 39,240`) |
| :--- | :--- | :--- | :--- |
| **Variable objetivo** | `tasa_mensual_no_anualizada_100k` (continua) y `homicidios_continental` (conteo + offset) | `tasa_mensual_no_anualizada_100k` y `homicidios` (con exposición `poblacion`) | `homicidios` con offset `log(poblacion)` o tasa suavizada EB (evitar tasas crudas sin ponderar) |
| **Covariables válidas (`VIF < 5`, sin fuga)** | Bloque depurado `Δ1`: 6 variables núcleo IPC/REESS (4 en niveles); solo rezagos `t-k` (`k >= 1`) | `razon_empleo_formal_priv_pub_poblacion`, `participacion_empleo_privado_pct` (+ choques macro comunes con cautela) | **Sin exógenas socioeconómicas propias**; usar rezagos temporales (`y_{t-k}`), rezagos espaciales (`W · y_{t-k}`) y jerarquía provincial |
| **Tratamiento temporal / quiebre** | Diferenciación `d = 1` (`D = 0` base, `D = 1` sensibilidad); indicador/régimen para quiebre `2021-01` | Efectos fijos provinciales + diferenciación `Δ1` / modelado de cambio de régimen | Modelos de conteo con sobredispersión e inflación de ceros (`ZINB` / Binomial Negativa / GNN-ST) |
| **Estructura espacial (`W`)** | No aplica (serie agregada) | Opcional (potencia limitada por `N = 23` y efecto MAUP) | **Obligatoria (respaldada por `Moran_Rate` global):** matriz `Queen` topológica (`0` islas, `EPSG:32717`) + sensibilidad `KNN-6` |
| **Escalamiento (regla anti-fuga)** | `StandardScaler` sobre `Δ1` (`RobustScaler` en niveles), ajustado **solo en `train`** | `RobustScaler` intra-train (por asimetría y extremos 2021–2024) | Transformación `log1p` / offset poblacional; nunca escalar con información futura |
| **Validación y sensibilidad** | Validación temporal progresiva (*walk-forward* / *rolling origin*); doble corte `plan_2010_2023` y `2010–2024` | Validación temporal por bloques respetando orden cronológico en las 23 provincias | Evaluación global + métricas de localización top-k espacial (sin tratar etiquetas locales nominales como certeza inferencial) |

### Restricciones metodológicas que se mantienen vigentes hacia la Fase 7
1. **Cero mezcla de escalas:** Nunca replicar IPC nacional ni REESS provincial como covariables independientes sobre los 218 cantones.
2. **Cero *data leakage*:** Todo escalador, suavizador, descomposición o selección de rezagos deberá ajustarse estrictamente sobre ventanas históricas pasadas (`train`).
3. **Interpretación predictiva, no causal:** Las variables socioeconómicas disponibles (IPC y empleo formal REESS, con sesgo de formalidad) capturan contexto macroeconómico y **no sustituyen** choques criminales/institucionales no observados.
4. **Doble sensibilidad obligatoria:** Reportar resultados tanto en la ventana original de tesis (`plan_2010_2023`) como en la serie extendida (`2010–2024`), y excluir `2010` cuando se evalúe empleo con SSC (`alerta_quiebre_ssc_2010`).

---

## 4. Inventario consolidado de artefactos de la Fase 6B

### 4.1 Informes técnicos Markdown (`reports/eda/`)
- `diagnostico_inicial_fase6b.md` (Diagnóstico y plan)
- `etapa1_descriptivo_univariable.md`
- `etapa2_dinamica_temporal.md`
- `etapa3_relaciones_multivariables.md`
- `etapa4_dependencia_espacial.md`
- `resumen_eda_multivariable_fase6b.md` (este informe maestro)

### 4.2 Tablas CSV reproducibles (`reports/eda/tablas_fase6b/`, n = 40)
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
- `e2_acf_pacf_nacional.csv`
- `e2_estacionalidad_y_calendario.csv`
- `e2_estacionariedad_nacional_adf_kpss.csv`
- `e2_estacionariedad_provincial_adf_kpss.csv`
- `e2_fuerza_stl_y_quiebres.csv`
- `e2_ljung_box_nacional_provincial.csv`
- `e2_tendencia_stl_nacional.csv`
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
- `e4_auditoria_moran_global_fdr.csv`
- `e4_diagnostico_matrices_w.csv`
- `e4_lisa_provincial_regimenes.csv`
- `e4_lisa_y_gi_cantonal_regimenes.csv`
- `e4_moran_global_anual_cantonal.csv`
- `e4_moran_global_regimenes.csv`
- `e4_resumen_clusters_lisa_por_regimen.csv`
- `e4_resumen_gi_star_por_regimen.csv`
- Metadatos JSON: `e1_metadatos_validacion.json`, `e2_metadatos_validacion.json`, `e3_metadatos_validacion.json`, `e4_metadatos_validacion.json`, `fase6b_manifiesto_validacion.json`

### 4.3 Figuras publicables a 300 DPI (`reports/figuras/fase6b/`, n = 20)
- `reports/figuras/fase6b/01_distribucion_nacional_homicidios_tasas.png`
- `reports/figuras/fase6b/02_distribucion_provincial_cantonal_tasas.png`
- `reports/figuras/fase6b/03_boxplots_regimenes_temporales.png`
- `reports/figuras/fase6b/04_pareto_concentracion_territorial.png`
- `reports/figuras/fase6b/05_atipicos_y_numeros_pequenos_cantonal.png`
- `reports/figuras/fase6b/06_perfil_criminologico_homi_final.png`
- `reports/figuras/fase6b/07_serie_nacional_tendencia_y_quiebres.png`
- `reports/figuras/fase6b/08_descomposicion_stl_nacional.png`
- `reports/figuras/fase6b/09_estacionalidad_y_efecto_calendario.png`
- `reports/figuras/fase6b/10_acf_pacf_nacional_niveles_y_diff1.png`
- `reports/figuras/fase6b/11_trayectorias_y_estacionariedad_top6_provincias.png`
- `reports/figuras/fase6b/12_correlaciones_nacional_niveles_vs_diff1.png`
- `reports/figuras/fase6b/13_panel_provincial_between_within_y_correlaciones.png`
- `reports/figuras/fase6b/14_multicolinealidad_vif_comparativo.png`
- `reports/figuras/fase6b/15_rezagos_ccf_nacional_y_provincial.png`
- `reports/figuras/fase6b/16_comparativa_normalizacion_zscore_minmax_robust.png`
- `reports/figuras/fase6b/17_evolucion_moran_global_2010_2024.png`
- `reports/figuras/fase6b/18_mapas_lisa_cantonal_regimenes.png`
- `reports/figuras/fase6b/19_mapa_gi_star_y_tasa_eb_2021_2024.png`
- `reports/figuras/fase6b/20_moran_scatter_y_provincial_2021_2024.png`
