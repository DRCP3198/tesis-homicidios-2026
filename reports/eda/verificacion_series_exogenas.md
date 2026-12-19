# Verificacion de Series Exogenas Mensuales (Fase 6A)

## 1. Fuentes y artefactos

- **Excel BCE IPC (`Cuadro`)**: `data/raw/variables_adicionales/BCEData-4.2.1-202611302213.xlsx`
- **Excel INEC REESS (`8` hojas)**: `data/raw/variables_adicionales/Indicadores Laborales_Empleo_05_2026.xlsx`
- **Poblacion cantonal (221)**: `data/processed/fase6a/poblacion_cantonal_2010_2035.parquet`
- **Tasas cantonales mensuales (218)**: `data/processed/fase6a/tasas_homicidios_cantonal_mensual.parquet`
- **Directorio de salida**: `data/processed/fase6a`
- **Reporte de verificacion**: `reports/eda/verificacion_series_exogenas.md`

## 2. Matriz de invariantes (PASS/FAIL)

| Invariante | Estado | Detalle verificado |
| :--- | :--- | :--- |
| Cardinalidad panel nacional (`180 x 30`) | PASS | 180 filas x 30 columnas (`2010-01` a `2024-12`) |
| Cardinalidad panel provincial (`23 x 180 x 16`) | PASS | 4,140 filas x 16 columnas (excluye Galapagos `20`) |
| Llaves unicas sin nulos ni no finitos | PASS | 0 nulos, 0 `NaN`/`inf` y 0 duplicados en `periodo` y `(dpa_provin, periodo)` |
| Conservacion exacta de homicidios | PASS | 38,565 eventos identicos en `tasas_mensual`, panel nacional y panel provincial |
| Variaciones IPC BCE (`<= 1e-6 pp`) | PASS | Error max mensual = `1.114e-12` pp; anual = `1.265e-12` pp |
| Cierre sectorial REESS `1_1_5` y juvenil `2_0_3`/`2_4_3` | PASS | `priv+pub+dom+ssc == total`, `2_0_3[Total] == 1_1_5[Total]`, `2_4_3[Total] == 1_1_5[SSC]` (`diff = 0`) |
| Masa salarial `5_1_3` (`rel_tol <= 1e-9`) | PASS | Error relativo maximo = `5.281e-15` |
| Identidad salarial `4_2_3 == 5_1_3 / empleo_formal_sin_ssc` (`<= 1e-6` USD) | PASS | Error absoluto maximo = `2.728e-12` USD |
| Cierre provincial `1_1_8 == 2_1_4 + 2_2_4` (`24` provincias) | PASS | Descuadre maximo = `0` |
| Conciliacion provincial + residuos vs. nacional `1_1_5` | PASS | Descuadre maximo = `0` en los 180 meses |

## 3. Resumen de esquemas publicados

| Artefacto | Filas | Columnas | Llave | Escalas clave |
| :--- | ---: | ---: | :--- | :--- |
| `panel_nacional_mensual.parquet` | 180 | 30 | `['periodo']` | Tasas por 100k no anualizadas; `razon_*` en `[0, 1]`; `*_pct` en `0-100` |
| `panel_provincial_mensual.parquet` | 4,140 | 16 | `['dpa_provin', 'periodo']` | Tasas por 100k no anualizadas; `razon_*` en `[0, 1]`; `*_pct` en `0-100` |

## 4. Conciliacion de universos territoriales y cobertura provincial REESS

| Capa analitica | Alcance territorial | Cobertura sectorial / estadistica | Notas de conciliacion |
| :--- | :--- | :--- | :--- |
| Homicidios y poblacion continental | 218 cantones / 23 provincias (sin Galapagos `20`) | 100% homicidios continentales (`38,565` eventos) | Base exacta de `tasa_mensual_no_anualizada_100k` |
| Poblacion nacional y IPC/REESS nacional | 221 cantones / 24 provincias (incl. Galapagos `20`) | IPC nacional + REESS `1_1_5`, `2_0_3`, `2_4_3`, `4_2_3`, `5_1_3` | Galapagos representa `0.16%` a `0.17%` de `poblacion_nacional_221` |
| REESS provincial publicado | 23 provincias continentales (sin Galapagos `20`) | Solo `Privado + Publico` (`1_1_8 == 2_1_4 + 2_2_4`) | Excluye empleo domestico (`Z1`), SSC (`Z2`), ZND (`90`), no clasificados (`Z0`), ISSFA/ISSPOL e informalidad |

### 4.1 Peso de filas residuales en REESS `1_1_8` (sobre `empleo_registrado_total`, 180 meses)

| Categoria residual (`1_1_8`) | Meses no nulos | Min (%) | Mediana (%) | Max (%) | Valor min | Valor max |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `20_Galapagos` | 180 | 0.1969% | 0.2296% | 0.2888% | 4,379 | 9,575 |
| `90_Zonas_no_delimitadas` | 156 | 0.0000% | 0.0052% | 0.0087% | 0 | 256 |
| `Z0_Nocla_ubicacion` | 180 | 0.0000% | 0.0004% | 0.0012% | 1 | 31 |
| `Z1_Domestico` | 180 | 2.0059% | 2.9058% | 3.1610% | 51,651 | 105,080 |
| `Z2_Campesino` | 180 | 3.8766% | 11.1873% | 12.5454% | 74,969 | 395,103 |

- Nota sobre `90_Zonas_no_delimitadas`: las celdas vacias (`None`) registradas desde `2023-01` hasta `2024-12` (y en todos los meses de `2_2_4`) se tratan como `0` para la conciliacion contable y el calculo de `Min/Mediana/Max` sobre los `180` meses.

## 5. Verificacion del IPC BCE y deflactor salarial

- **Base oficial verificada**: `JULIO 2025-JUNIO 2026=100` (conservada sin rebasar).
- **Formula de deflactacion**: `salario_promedio_real = salario_promedio_nominal / (ipc_general / 100.0)` y `masa_salarial_real = masa_salarial_nominal / (ipc_general / 100.0)`.
- **Referencia `2010-01`**: `ipc_general = 73.0357`, `ipc_alimentos = 67.6211`, `salario_promedio_nominal = 511.32` USD, `salario_promedio_real = 700.09` USD constantes.
- **Referencia `2024-12`**: `ipc_general = 97.6309`, `ipc_alimentos = 97.9419`, `salario_promedio_nominal = 838.38` USD, `salario_promedio_real = 858.72` USD constantes.
- **Cruce contra bloques publicados BCE**: error maximo mensual = `1.114e-12` pp; error maximo anual = `1.265e-12` pp (umbral `<= 1.000e-06` pp).

## 6. Evidencia del quiebre administrativo del SSC en 2010 y serie juvenil

| Periodo | Alerta 2010 | `empleo_ssc` | `empleo_formal_sin_ssc` | `empleo_joven_18_29_sin_ssc` | `participacion_empleo_joven_sin_ssc_pct` |
| :--- | :---: | ---: | ---: | ---: | ---: |
| `2010-01` | `True` | 75,004 | 1,837,290 | 582,539 | 31.71% |
| `2010-03` | `True` | 75,511 | 1,872,340 | 593,016 | 31.67% |
| `2010-06` | `True` | 200,666 | 1,954,910 | 619,333 | 31.68% |
| `2010-12` | `True` | 223,010 | 2,090,682 | 661,355 | 31.63% |
| `2011-01` | `False` | 224,997 | 2,097,753 | 658,538 | 31.39% |
| `2024-12` | `False` | 356,636 | 2,952,265 | 686,802 | 23.26% |

## 7. Resumen anual de series nacionales (2010-2024)

| Anio | Ventana tesis | Homicidios cont. | Tasa anual cont. (100k) | Inflacion dic-dic (%) | Empleo formal sin SSC prom. | Salario real prom. (USD const.) |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| 2010 | `plan_2010_2023` | 2,624 | 17.66 | 3.33% | 1,963,841.3 | 701.11 |
| 2011 | `plan_2010_2023` | 2,343 | 15.48 | 5.41% | 2,295,278.8 | 729.82 |
| 2012 | `plan_2010_2023` | 1,922 | 12.47 | 4.16% | 2,597,965.0 | 738.48 |
| 2013 | `plan_2010_2023` | 1,725 | 10.99 | 2.70% | 2,819,613.8 | 762.11 |
| 2014 | `plan_2010_2023` | 1,307 | 8.19 | 3.67% | 2,951,671.9 | 774.09 |
| 2015 | `plan_2010_2023` | 1,045 | 6.43 | 3.38% | 3,000,587.4 | 773.79 |
| 2016 | `plan_2010_2023` | 953 | 5.77 | 1.12% | 2,858,071.1 | 775.96 |
| 2017 | `plan_2010_2023` | 956 | 5.70 | -0.20% | 2,855,101.3 | 791.78 |
| 2018 | `plan_2010_2023` | 989 | 5.80 | 0.27% | 2,928,704.1 | 809.65 |
| 2019 | `plan_2010_2023` | 1,180 | 6.81 | -0.07% | 2,945,039.0 | 816.39 |
| 2020 | `plan_2010_2023` | 1,362 | 7.78 | -0.93% | 2,743,368.3 | 815.28 |
| 2021 | `plan_2010_2023` | 2,472 | 14.06 | 1.94% | 2,716,507.8 | 832.90 |
| 2022 | `plan_2010_2023` | 4,769 | 26.97 | 3.74% | 2,827,495.7 | 828.16 |
| 2023 | `plan_2010_2023` | 7,957 | 44.69 | 1.35% | 2,910,435.3 | 838.70 |
| 2024 | `extension_2024` | 6,961 | 38.81 | 0.53% | 2,938,627.2 | 837.29 |

## 8. Limitaciones del REESS y notas metodologicas para Fases 6B y 7

- **Domicilio fiscal matriz (SRI) en el panel provincial**: el INEC asigna cada trabajador al domicilio fiscal de la empresa matriz en el SRI (Nota 4 del REESS), concentrando empleo registrado en Pichincha y Guayas respecto al lugar efectivo de trabajo.
- **Exclusiones estructurales del REESS**: el registro cubre afiliados IESS y excluye explicitamente al personal de las Fuerzas Armadas (ISSFA), Policia Nacional (ISSPOL) y al empleo informal. Ademas, `5_Semi contribuyente` y `6_Voluntarios` se excluyen por no constituir empleo registrado.
- **Cobertura sectorial restringida del panel provincial**: `empleo_formal_privado_publico` (`1_1_8`) cubre exclusivamente `Privado + Publico`; el empleo domestico (`Z1_Domestico`) y el Seguro Social Campesino (`Z2_Campesino`) solo existen a escala nacional.
- **Quiebre administrativo del SSC en 2010**: antes de 2011 existio un cambio de sistema de registro del SSC (Nota 2 del REESS). Use `empleo_formal_sin_ssc`, `empleo_joven_18_29_sin_ssc`, `participacion_empleo_joven_sin_ssc_pct` y analisis de sensibilidad con `alerta_quiebre_ssc_2010`.
- **Revisiones retroactivas de planillas y riesgo de *look-ahead bias***: el REESS es un registro transaccional sujeto a reprocesamientos historicos (Nota 1). En la Fase 7, emplear rezagos contextuales conservadores (`t-1` o mayores con validacion temporal estricta) y documentar que la serie corresponde al corte publicado en `05_2026`.
- **Base futura del IPC (`julio 2025 - junio 2026 = 100`)**: al estar la base oficial por encima de `2010-2024`, `ipc_general < 100` en toda la ventana y por ello `salario_promedio_real > salario_promedio_nominal` (dolares constantes de poder adquisitivo `julio 2025 - junio 2026`).
- **Escalon de enero en razones sobre poblacion anual**: como la poblacion INEC es anual al 30 de junio y constante dentro de cada anio, las razones `razon_empleo_formal_*` presentan un escalon mecanico entre diciembre del anio `t` y enero del anio `t+1`. Conservar numerador y denominador crudos para controles en Fases 6B y 7.
