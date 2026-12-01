# Auditoría de Fuentes Exógenas Excel (`auditoria_exogenas_raw`)

*   **Fecha UTC:** `2026-12-01T05:18:58Z`
*   **Entorno:** Python `3.13.17` · `openpyxl 3.1.5` · Modo solo lectura
*   **Directorio auditado:** `data/raw/variables_adicionales`
*   **Catálogo territorial INEC:** INEC cargado (24 provincias, 221 códigos DPA cantón [218 cont. + 3 Galápagos], 219 nombres únicos de cantón, 3 ex-ZND código 90)
*   **Inventario descubierto:** `3` archivos (`3` Excel registrados, `0` temporales `~$*`, `0` otros no-Excel)

## Índice Ejecutivo de Triaje

| ID | Archivo / Pestaña | Estado | MB (XML) | Dims reales (filas×cols) | Años (2000–2035) | Periodicidad | Territorio | Banderas |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [F01.S01](#f01-s01) | `BCEData-4.2.1-202611302213.xlsx` / `Cuadro` | `HOJA_CON_DATOS` | 0.90 (0.99) | 68×262 | 2005–2026 (22) · 10-23:OK · 24:sí | MES_TEXTO_O_NUM | Ninguna | MERGED_CELLS_IN_HEAD, MIXED_CADENCE |
| [F02.S01](#f02-s01) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `Índice` | `HOJA_CON_DATOS` | 11.74 (66.19) | 79×3 | Ninguno | — | Ninguna | MERGED_CELLS_IN_HEAD |
| [F02.S02](#f02-s02) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `Definiciones` | `HOJA_CON_DATOS` | 11.74 (66.19) | 46×2 | Ninguno | TRIMESTRE_ROMANO | Ninguna | MERGED_CELLS_IN_HEAD |
| [F02.S03](#f02-s03) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_1_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 42×212 | Ninguno | MES_TEXTO_O_NUM, TRIMESTRE_ROMANO | Ninguna | MERGED_CELLS_IN_HEAD |
| [F02.S04](#f02-s04) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_1_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 109×212 | 2000–2035 (8) · 10-23:faltan 11 · 24:no | MES_TEXTO_O_NUM | DPA:3/221, ZND:1/3 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S05](#f02-s05) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_1_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 259×212 | 2001–2001 (1) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | DPA:34/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S06](#f02-s06) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_1_4` | `HOJA_CON_DATOS` | 11.74 (66.19) | 443×212 | 2001–2035 (16) · 10-23:faltan 6 · 24:no | MES_TEXTO_O_NUM | DPA:71/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S07](#f02-s07) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_1_5` | `HOJA_CON_DATOS` | 11.74 (66.19) | 22×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S08](#f02-s08) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_1_6` | `HOJA_CON_DATOS` | 11.74 (66.19) | 25×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S09](#f02-s09) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_1_7` | `HOJA_CON_DATOS` | 11.74 (66.19) | 18×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S10](#f02-s10) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_1_8` | `HOJA_CON_DATOS` | 11.74 (66.19) | 46×212 | Ninguno | MES_TEXTO_O_NUM | P:24/24, C(nom):9 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON |
| [F02.S11](#f02-s11) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_2_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 41×212 | 2031–2031 (1) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM, TRIMESTRE_ROMANO | DPA:1/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S12](#f02-s12) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_2_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 442×212 | 2006–2035 (16) · 10-23:faltan 6 · 24:no | MES_TEXTO_O_NUM | DPA:59/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S13](#f02-s13) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_2_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 24×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S14](#f02-s14) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_2_4` | `HOJA_CON_DATOS` | 11.74 (66.19) | 18×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S15](#f02-s15) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_3_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 41×212 | 2009–2009 (1) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM, TRIMESTRE_ROMANO | DPA:4/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S16](#f02-s16) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_3_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 442×212 | 2011–2030 (8) · 10-23:faltan 8 · 24:no | MES_TEXTO_O_NUM | DPA:12/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S17](#f02-s17) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `1_3_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 24×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S18](#f02-s18) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_0_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 17×211 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S19](#f02-s19) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_0_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S20](#f02-s20) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_0_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | 2011–2011 (1) · 10-23:faltan 13 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S21](#f02-s21) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_0_4` | `HOJA_CON_DATOS` | 11.74 (66.19) | 45×212 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | P:24/24, C(nom):9 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON |
| [F02.S22](#f02-s22) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_1_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 17×211 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S23](#f02-s23) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_1_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S24](#f02-s24) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_1_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | 2018–2018 (1) · 10-23:faltan 13 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S25](#f02-s25) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_1_4` | `HOJA_CON_DATOS` | 11.74 (66.19) | 45×212 | 2009–2026 (4) · 10-23:faltan 13 · 24:sí | MES_TEXTO_O_NUM | P:24/24, C(nom):9, DPA:1/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON |
| [F02.S26](#f02-s26) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_2_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 17×211 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S27](#f02-s27) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_2_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S28](#f02-s28) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_2_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S29](#f02-s29) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_2_4` | `HOJA_CON_DATOS` | 11.74 (66.19) | 45×212 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | P:24/24, C(nom):9 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON |
| [F02.S30](#f02-s30) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_3_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 17×211 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S31](#f02-s31) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_3_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | 2009–2035 (4) · 10-23:faltan 13 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S32](#f02-s32) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_3_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | 2035–2035 (1) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S33](#f02-s33) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_4_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 17×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S34](#f02-s34) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_4_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | Ninguno | MES_TEXTO_O_NUM | DPA:3/221 | — |
| [F02.S35](#f02-s35) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `2_4_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S36](#f02-s36) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_1_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 67×213 | 2001–2024 (5) · 10-23:faltan 13 · 24:sí | MES_TEXTO_O_NUM, TRIMESTRE_ROMANO | DPA:1/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023 |
| [F02.S37](#f02-s37) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_1_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 869×213 | 2011–2032 (12) · 10-23:faltan 6 · 24:no | MES_TEXTO_O_NUM | DPA:57/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S38](#f02-s38) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_1_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×212 | Ninguno | MES_TEXTO_O_NUM | Ninguna | MERGED_CELLS_IN_HEAD |
| [F02.S39](#f02-s39) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_1_4` | `HOJA_CON_DATOS` | 11.74 (66.19) | 27×212 | Ninguno | MES_TEXTO_O_NUM | Ninguna | MERGED_CELLS_IN_HEAD |
| [F02.S40](#f02-s40) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_1_5` | `HOJA_CON_DATOS` | 11.74 (66.19) | 27×212 | 2008–2028 (3) · 10-23:faltan 13 · 24:no | MES_TEXTO_O_NUM | DPA:1/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S41](#f02-s41) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_1_6` | `HOJA_CON_DATOS` | 11.74 (66.19) | 87×213 | Ninguno | MES_TEXTO_O_NUM | Ninguna | MERGED_CELLS_IN_HEAD |
| [F02.S42](#f02-s42) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_1_7` | `HOJA_CON_DATOS` | 11.74 (66.19) | 87×213 | 2027–2035 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S43](#f02-s43) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_2_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 172×213 | 2000–2031 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM, TRIMESTRE_ROMANO | DPA:8/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S44](#f02-s44) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_2_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 2578×213 | 2005–2030 (14) · 10-23:faltan 6 · 24:no | MES_TEXTO_O_NUM | DPA:101/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S45](#f02-s45) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_2_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 33×212 | 2013–2013 (1) · 10-23:faltan 13 · 24:no | MES_TEXTO_O_NUM | DPA:1/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S46](#f02-s46) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_3_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 172×213 | Ninguno | MES_TEXTO_O_NUM, TRIMESTRE_ROMANO | DPA:9/221 | MERGED_CELLS_IN_HEAD, DPA_LEADING_ZERO_LOST |
| [F02.S47](#f02-s47) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_3_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 2578×213 | 2003–2030 (11) · 10-23:faltan 7 · 24:no | MES_TEXTO_O_NUM | DPA:90/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S48](#f02-s48) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `3_3_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 33×212 | 2001–2033 (7) · 10-23:faltan 12 · 24:no | MES_TEXTO_O_NUM | DPA:1/221 | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S49](#f02-s49) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `4_1_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 17×211 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S50](#f02-s50) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `4_1_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S51](#f02-s51) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `4_1_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S52](#f02-s52) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `4_2_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 41×212 | Ninguno | MES_TEXTO_O_NUM, TRIMESTRE_ROMANO | Ninguna | MERGED_CELLS_IN_HEAD |
| [F02.S53](#f02-s53) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `4_2_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 442×212 | 2011–2030 (8) · 10-23:faltan 8 · 24:no | MES_TEXTO_O_NUM | Ninguna | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S54](#f02-s54) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `4_2_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 22×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S55](#f02-s55) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `4_2_4` | `HOJA_CON_DATOS` | 11.74 (66.19) | 18×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S56](#f02-s56) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `4_2_5` | `HOJA_CON_DATOS` | 11.74 (66.19) | 24×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S57](#f02-s57) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `4_3_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 27×212 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S58](#f02-s58) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `4_3_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 51×212 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S59](#f02-s59) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `4_3_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 51×212 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S60](#f02-s60) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `5_1_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 41×212 | Ninguno | MES_TEXTO_O_NUM, TRIMESTRE_ROMANO | Ninguna | MERGED_CELLS_IN_HEAD |
| [F02.S61](#f02-s61) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `5_1_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 442×212 | 2011–2030 (8) · 10-23:faltan 8 · 24:no | MES_TEXTO_O_NUM | Ninguna | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S62](#f02-s62) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `5_1_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 21×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S63](#f02-s63) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `5_1_4` | `HOJA_CON_DATOS` | 11.74 (66.19) | 18×211 | Ninguno | MES_TEXTO_O_NUM | Ninguna | — |
| [F02.S64](#f02-s64) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `5_1_5` | `HOJA_CON_DATOS` | 11.74 (66.19) | 17×211 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S65](#f02-s65) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `5_1_6` | `HOJA_CON_DATOS` | 11.74 (66.19) | 27×212 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S66](#f02-s66) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `5_1_7` | `HOJA_CON_DATOS` | 11.74 (66.19) | 27×212 | Ninguno | MES_TEXTO_O_NUM | Ninguna | MERGED_CELLS_IN_HEAD |
| [F02.S67](#f02-s67) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `6_1_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 22×211 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S68](#f02-s68) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `6_1_2` | `HOJA_CON_DATOS` | 11.74 (66.19) | 22×211 | 2009–2026 (2) · 10-23:faltan 14 · 24:no | MES_TEXTO_O_NUM | Ninguna | YEARS_MISSING_2010_2023, YEAR_2024_MISSING |
| [F02.S69](#f02-s69) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `6_1_3` | `HOJA_CON_DATOS` | 11.74 (66.19) | 22×211 | 2009–2026 (3) · 10-23:faltan 13 · 24:no | MES_TEXTO_O_NUM | DPA:1/221 | YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST |
| [F02.S70](#f02-s70) | `Indicadores Laborales_Empleo_05_2026.xlsx` / `7_1_1` | `HOJA_CON_DATOS` | 11.74 (66.19) | 105×208 | Ninguno | MES_TEXTO_O_NUM, TRIMESTRE_ROMANO | Ninguna | MERGED_CELLS_IN_HEAD |
| [F03.S01](#f03-s01) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Indice` | `HOJA_CON_DATOS` | 0.43 (0.71) | 14×10 | Ninguno | — | P:23/24, C(nom):9 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON |
| [F03.S02](#f03-s02) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Azuay` | `HOJA_CON_DATOS` | 0.43 (0.71) | 24×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):15 | MERGED_CELLS_IN_HEAD |
| [F03.S03](#f03-s03) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Bolivar` | `HOJA_CON_DATOS` | 0.43 (0.71) | 16×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):8 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON, SUBSET_CANTONAL_3_10 |
| [F03.S04](#f03-s04) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Cañar` | `HOJA_CON_DATOS` | 0.43 (0.71) | 16×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):7 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10 |
| [F03.S05](#f03-s05) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Carchi` | `HOJA_CON_DATOS` | 0.43 (0.71) | 15×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:2/24, C(nom):6 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON, SUBSET_CANTONAL_3_10 |
| [F03.S06](#f03-s06) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Cotopaxi` | `HOJA_CON_DATOS` | 0.43 (0.71) | 16×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):7 | MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10 |
| [F03.S07](#f03-s07) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Chimborazo` | `HOJA_CON_DATOS` | 0.43 (0.71) | 19×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):10 | MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10 |
| [F03.S08](#f03-s08) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `El Oro` | `HOJA_CON_DATOS` | 0.43 (0.71) | 23×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):14 | MERGED_CELLS_IN_HEAD |
| [F03.S09](#f03-s09) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Esmeraldas` | `HOJA_CON_DATOS` | 0.43 (0.71) | 16×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):7 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10 |
| [F03.S10](#f03-s10) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Guayas` | `HOJA_CON_DATOS` | 0.43 (0.71) | 34×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):21 | MERGED_CELLS_IN_HEAD |
| [F03.S11](#f03-s11) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Imbabura` | `HOJA_CON_DATOS` | 0.43 (0.71) | 15×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):6 | MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10 |
| [F03.S12](#f03-s12) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Loja` | `HOJA_CON_DATOS` | 0.43 (0.71) | 25×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):16 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON |
| [F03.S13](#f03-s13) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Los Rios` | `HOJA_CON_DATOS` | 0.43 (0.71) | 22×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):13 | MERGED_CELLS_IN_HEAD |
| [F03.S14](#f03-s14) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Manabí` | `HOJA_CON_DATOS` | 0.43 (0.71) | 31×28 | 2010–2035 (26) · 10-23:OK · 24:sí | MES_TEXTO_O_NUM | P:3/24, C(nom):22 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON |
| [F03.S15](#f03-s15) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Morona` | `HOJA_CON_DATOS` | 0.43 (0.71) | 21×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):12, DPA:1/221 | MERGED_CELLS_IN_HEAD |
| [F03.S16](#f03-s16) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Napo` | `HOJA_CON_DATOS` | 0.43 (0.71) | 14×28 | 2010–2035 (26) · 10-23:OK · 24:sí | MES_TEXTO_O_NUM | P:1/24, C(nom):5 | MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10 |
| [F03.S17](#f03-s17) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Pastaza` | `HOJA_CON_DATOS` | 0.43 (0.71) | 13×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):4 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10 |
| [F03.S18](#f03-s18) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Pichincha` | `HOJA_CON_DATOS` | 0.43 (0.71) | 17×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):8 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10 |
| [F03.S19](#f03-s19) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Tungurahua` | `HOJA_CON_DATOS` | 0.43 (0.71) | 18×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):9 | MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10 |
| [F03.S20](#f03-s20) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Zamora` | `HOJA_CON_DATOS` | 0.43 (0.71) | 18×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):9 | MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10 |
| [F03.S21](#f03-s21) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Galapagos` | `HOJA_CON_DATOS` | 0.43 (0.71) | 12×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):3 | MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10 |
| [F03.S22](#f03-s22) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Sucumbios` | `HOJA_CON_DATOS` | 0.43 (0.71) | 16×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):7 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10 |
| [F03.S23](#f03-s23) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Orellana` | `HOJA_CON_DATOS` | 0.43 (0.71) | 13×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):4 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10 |
| [F03.S24](#f03-s24) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Santo Domingo` | `HOJA_CON_DATOS` | 0.43 (0.71) | 11×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):2 | MERGED_CELLS_IN_HEAD |
| [F03.S25](#f03-s25) | `Tabulado_cantonal_2010-2035_rev2024.xlsx` / `Santa Elena` | `HOJA_CON_DATOS` | 0.43 (0.71) | 12×28 | 2010–2035 (26) · 10-23:OK · 24:sí | — | P:1/24, C(nom):3 | MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10 |

### Leyenda de Estados y Banderas

*   **Estados de archivo:** `OK`, `UNSUPPORTED_XLS`, `UNSUPPORTED_FORMAT`, `SKIPPED_TOO_LARGE` (`>300 MB` XML o `>100 MB` `sharedStrings.xml`), `READ_ERROR`.
*   **Banderas clave:** `SIZE_GT_30MB` (alerta límite GitHub), `XML_GT_150MB`, `MERGED_CELLS_IN_HEAD` (combinadas en filas 1..15), `FORMULA_NO_CACHE` (`<f>` sin `<v>`), `HIDDEN_SHEET`, `CHARTSHEET`, `SCAN_TRUNCATED_ROW_CAP`, `SCAN_TRUNCATED_EMPTY_STREAK`, `MIXED_CADENCE` (cambio de frecuencia anual), `ROMAN_AMBIGUOUS`, `SUBSET_CANTONAL_3_10` (p. ej. 5 ciudades ENEMDU), `HOMONYM_PROV_CANTON`, `MULTI_PROVINCE_CANTON`, `DPA_LEADING_ZERO_LOST`.
*   **Convenciones de vista previa:** `·` indica celda vacía o continuada por combinación; `↵` indica salto de línea original; las filas se numeran desde `1` según Excel.

<a id="f01"></a>
### [F01] BCEData-4.2.1-202611302213.xlsx

| Campo | Valor |
| --- | --- |
| Ruta relativa (POSIX) | `data/raw/variables_adicionales/BCEData-4.2.1-202611302213.xlsx` |
| Formato / Estado | `.xlsx` · `OK` |
| Tamaño comprimido | `0.90 MB` |
| XML descomprimido / `sharedStrings.xml` | `0.99 MB` / `0.38 MB` |
| Banderas de archivo | `Ninguna` |
| Pestañas | `1` |
| Tiempo de auditoría | `0.26 s` |
| Nota diagnóstica | 1 pestaña(s) inspeccionada(s). |

| # | ID | Pestaña | Visibilidad | Tipo | Dim. declarada | Filas no vacías × Max col | Combinadas | Fórmulas sin caché |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | [F01.S01](#f01-s01) | `Cuadro` | `visible` | `HOJA_CON_DATOS` | `A1:JB74` | `68×262` | `3` | `0` |

<a id="f01-s01"></a>
#### [F01.S01] Cuadro

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:JB74` · Reales: `68` filas no vacías (última fila `74`), `262` cols · Escaneadas: `74` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 3 (en filas 1–15: `A1:R3`, `A11:IQ11`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2005–2026` (22 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `A7`: `Fecha de consulta: 30/11/2026 22:13 (UT…` (mes_anio); `B12`: `Ene 2006` (texto_anio); `N12`: `Ene 2007` (texto_anio); `Z12`: `Ene 2008` (texto_anio); `AL12`: `Ene 2009` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: `2005:5`, `2006:12`, `2007:12`, `2008:12`, `2009:12`, `2010:12`, `2011:12`, `2012:12`, `2013:12`, `2014:12`, `2015:12`, `2016:12`, `2017:12`, `2018:12`, `2019:12`, `2020:12`, `2021:12`, `2022:12`, `2023:12`, `2024:12`, `2025:12`, `2026:11` |
| Evidencia periodicidad | `A7`: `Fecha de consulta: 30/11/2026 22:13 (UT…` (mes_anio); `B12`: `Ene 2006` (mes); `C12`: `Feb 2006` (mes); `D12`: `Mar 2006` (mes); `E12`: `Abr 2006` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD, MIXED_CADENCE` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 68 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | BCEData Series Estadisticas y Datos - Banco Central del Ecuador | · | · | · | · | · | · | · | · | · | · | · |  |
| 5 | 4.2.1 Índice de Precios al Consumidor | · | · | · | · | · | · | · | · | · | · | · |  |
| 6 | Unidad del cuadro: Índice, julio 2025-junio 2026=100; variación anual… | · | · | · | · | · | · | · | · | · | · | · |  |
| 7 | Fecha de consulta: 30/11/2026 22:13 (UTC-05:00) | · | · | · | · | · | · | · | · | · | · | · |  |
| 9 | Frecuencia: Mensual | · | · | · | · | · | · | · | · | · | · | · |  |
| 11 | Unidad: Indice | · | · | · | · | · | · | · | · | · | · | · |  |
| 12 | Serie | Ene 2006 | Feb 2006 | Mar 2006 | Abr 2006 | May 2006 | Jun 2006 | Jul 2006 | Ago 2006 | Sep 2006 | Oct 2006 | Nov 2006 | +239 cols |
| 13 | Índice General - IPC | 60,319874884508 | 60,746823570896 | 61,142653315025 | 61,184520881439 | 61,100078875376 | 60,959575769638 | 60,977704748802 | 61,108583963409 | 61,458674478287 | 61,673023625782 | 61,775082780661 | +239 cols |
| 14 | Alimentos y bebidas no alcohólicas | 50,261081155377 | 51,188393327721 | 52,074741779804 | 51,537594963337 | 51,086331732556 | 50,635099407917 | 50,533736373501 | 50,839869033897 | 51,334563207951 | 51,70953895803 | 52,054747775574 | +239 cols |
| 15 | Bebidas alcohólicas, tabaco y estupefacientes | 27,605207251112 | 27,664079195949 | 27,836360123794 | 27,850276194571 | 27,71596613727 | 27,689517389952 | 27,700588495412 | 27,799077455897 | 28,473058756103 | 28,711382656187 | 28,984228788001 | +239 cols |
| 16 | Prendas de vestir y calzado | 100,10465724683 | 100,73261392308 | 101,13556729958 | 101,72541127992 | 101,85662134693 | 101,54462829707 | 101,68446702177 | 101,50555574597 | 101,99781947451 | 102,1521628875 | 101,92753034655 | +239 cols |
| 17 | Vivienda, agua, electricidad, gas y otros combustibles | 64,388326815066 | 65,043273401887 | 65,53056009096 | 65,818131902379 | 65,886029501307 | 66,097736287572 | 66,31709163472 | 66,408886859229 | 66,114232314441 | 66,387600688102 | 66,498660724845 | +239 cols |
| 18 | Muebles y artículos para el hogar y para conservación ordinaria del h… | 60,199604648886 | 60,333870649915 | 60,820865554609 | 60,963123952471 | 60,992843510574 | 60,954183104463 | 60,998210492381 | 61,145855188359 | 61,248946684051 | 61,384845512066 | 61,433286691267 | +239 cols |
| 19 | Salud | 58,192285943432 | 58,291117182587 | 58,545746210515 | 58,485651742435 | 58,912165048408 | 59,130572786084 | 59,222029728445 | 59,298959444875 | 59,064440281192 | 59,312974241147 | 59,286328306408 | +239 cols |
| 20 | Transporte | 65,940382016965 | 66,117384186469 | 66,249124602911 | 66,532883345394 | 66,599040838656 | 66,623813397832 | 66,829618579918 | 66,960835378627 | 67,121426302898 | 67,501634646958 | 67,544329510261 | +239 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 70 | Recreación, deporte y cultura | · | · | · | · | · | · | · | · | · | · | · | +250 cols |
| 71 | Servicios educativos | · | · | · | · | · | · | · | · | · | · | · | +250 cols |
| 72 | Servicios de restaurantes y alojamiento | · | · | · | · | · | · | · | · | · | · | · | +250 cols |
| 73 | Seguros y Servicios Financieros | · | · | · | · | · | · | · | · | · | · | · | +250 cols |
| 74 | Cuidado personal, revisión social y bienes y servicios diversos | · | · | · | · | · | · | · | · | · | · | · | +250 cols |

</details>

<a id="f02"></a>
### [F02] Indicadores Laborales_Empleo_05_2026.xlsx

| Campo | Valor |
| --- | --- |
| Ruta relativa (POSIX) | `data/raw/variables_adicionales/Indicadores Laborales_Empleo_05_2026.xlsx` |
| Formato / Estado | `.xlsx` · `OK` |
| Tamaño comprimido | `11.74 MB` |
| XML descomprimido / `sharedStrings.xml` | `66.19 MB` / `0.08 MB` |
| Banderas de archivo | `Ninguna` |
| Pestañas | `70` |
| Tiempo de auditoría | `13.73 s` |
| Nota diagnóstica | 70 pestaña(s) inspeccionada(s). |

| # | ID | Pestaña | Visibilidad | Tipo | Dim. declarada | Filas no vacías × Max col | Combinadas | Fórmulas sin caché |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | [F02.S01](#f02-s01) | `Índice` | `visible` | `HOJA_CON_DATOS` | `B1:C91` | `79×3` | `7` | `0` |
| 2 | [F02.S02](#f02-s02) | `Definiciones` | `visible` | `HOJA_CON_DATOS` | `A1:O55` | `46×2` | `24` | `0` |
| 3 | [F02.S03](#f02-s03) | `1_1_1` | `visible` | `HOJA_CON_DATOS` | `A1:HD45` | `42×212` | `8` | `0` |
| 4 | [F02.S04](#f02-s04) | `1_1_2` | `visible` | `HOJA_CON_DATOS` | `A1:HD112` | `109×212` | `8` | `0` |
| 5 | [F02.S05](#f02-s05) | `1_1_3` | `visible` | `HOJA_CON_DATOS` | `A1:HD262` | `259×212` | `8` | `0` |
| 6 | [F02.S06](#f02-s06) | `1_1_4` | `visible` | `HOJA_CON_DATOS` | `A1:HD446` | `443×212` | `8` | `0` |
| 7 | [F02.S07](#f02-s07) | `1_1_5` | `visible` | `HOJA_CON_DATOS` | `A1:HC25` | `22×211` | `0` | `0` |
| 8 | [F02.S08](#f02-s08) | `1_1_6` | `visible` | `HOJA_CON_DATOS` | `A1:HC28` | `25×211` | `0` | `0` |
| 9 | [F02.S09](#f02-s09) | `1_1_7` | `visible` | `HOJA_CON_DATOS` | `A1:HC21` | `18×211` | `0` | `0` |
| 10 | [F02.S10](#f02-s10) | `1_1_8` | `visible` | `HOJA_CON_DATOS` | `A1:HD49` | `46×212` | `8` | `0` |
| 11 | [F02.S11](#f02-s11) | `1_2_1` | `visible` | `HOJA_CON_DATOS` | `A1:HD44` | `41×212` | `7` | `0` |
| 12 | [F02.S12](#f02-s12) | `1_2_2` | `visible` | `HOJA_CON_DATOS` | `A1:HD445` | `442×212` | `7` | `0` |
| 13 | [F02.S13](#f02-s13) | `1_2_3` | `visible` | `HOJA_CON_DATOS` | `A1:HC27` | `24×211` | `0` | `0` |
| 14 | [F02.S14](#f02-s14) | `1_2_4` | `visible` | `HOJA_CON_DATOS` | `A1:HC21` | `18×211` | `0` | `0` |
| 15 | [F02.S15](#f02-s15) | `1_3_1` | `visible` | `HOJA_CON_DATOS` | `A1:HD44` | `41×212` | `7` | `0` |
| 16 | [F02.S16](#f02-s16) | `1_3_2` | `visible` | `HOJA_CON_DATOS` | `A1:HD445` | `442×212` | `7` | `0` |
| 17 | [F02.S17](#f02-s17) | `1_3_3` | `visible` | `HOJA_CON_DATOS` | `A1:HC27` | `24×211` | `0` | `0` |
| 18 | [F02.S18](#f02-s18) | `2_0_1` | `visible` | `HOJA_CON_DATOS` | `A1:HC20` | `17×211` | `0` | `0` |
| 19 | [F02.S19](#f02-s19) | `2_0_2` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 20 | [F02.S20](#f02-s20) | `2_0_3` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 21 | [F02.S21](#f02-s21) | `2_0_4` | `visible` | `HOJA_CON_DATOS` | `A1:HD48` | `45×212` | `7` | `0` |
| 22 | [F02.S22](#f02-s22) | `2_1_1` | `visible` | `HOJA_CON_DATOS` | `A1:HC20` | `17×211` | `0` | `0` |
| 23 | [F02.S23](#f02-s23) | `2_1_2` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 24 | [F02.S24](#f02-s24) | `2_1_3` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 25 | [F02.S25](#f02-s25) | `2_1_4` | `visible` | `HOJA_CON_DATOS` | `A1:HD48` | `45×212` | `7` | `0` |
| 26 | [F02.S26](#f02-s26) | `2_2_1` | `visible` | `HOJA_CON_DATOS` | `A1:HC20` | `17×211` | `0` | `0` |
| 27 | [F02.S27](#f02-s27) | `2_2_2` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 28 | [F02.S28](#f02-s28) | `2_2_3` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 29 | [F02.S29](#f02-s29) | `2_2_4` | `visible` | `HOJA_CON_DATOS` | `A1:HD48` | `45×212` | `7` | `0` |
| 30 | [F02.S30](#f02-s30) | `2_3_1` | `visible` | `HOJA_CON_DATOS` | `A1:HC20` | `17×211` | `0` | `0` |
| 31 | [F02.S31](#f02-s31) | `2_3_2` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 32 | [F02.S32](#f02-s32) | `2_3_3` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 33 | [F02.S33](#f02-s33) | `2_4_1` | `visible` | `HOJA_CON_DATOS` | `A1:HC20` | `17×211` | `0` | `0` |
| 34 | [F02.S34](#f02-s34) | `2_4_2` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 35 | [F02.S35](#f02-s35) | `2_4_3` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 36 | [F02.S36](#f02-s36) | `3_1_1` | `visible` | `HOJA_CON_DATOS` | `A1:HE70` | `67×213` | `49` | `0` |
| 37 | [F02.S37](#f02-s37) | `3_1_2` | `visible` | `HOJA_CON_DATOS` | `A1:HE872` | `869×213` | `851` | `0` |
| 38 | [F02.S38](#f02-s38) | `3_1_3` | `visible` | `HOJA_CON_DATOS` | `A1:HD24` | `21×212` | `5` | `0` |
| 39 | [F02.S39](#f02-s39) | `3_1_4` | `visible` | `HOJA_CON_DATOS` | `A1:HD30` | `27×212` | `8` | `0` |
| 40 | [F02.S40](#f02-s40) | `3_1_5` | `visible` | `HOJA_CON_DATOS` | `A1:HD30` | `27×212` | `8` | `0` |
| 41 | [F02.S41](#f02-s41) | `3_1_6` | `visible` | `HOJA_CON_DATOS` | `A1:HE90` | `87×213` | `44` | `0` |
| 42 | [F02.S42](#f02-s42) | `3_1_7` | `visible` | `HOJA_CON_DATOS` | `A1:HE90` | `87×213` | `44` | `0` |
| 43 | [F02.S43](#f02-s43) | `3_2_1` | `visible` | `HOJA_CON_DATOS` | `A1:HE175` | `172×213` | `50` | `0` |
| 44 | [F02.S44](#f02-s44) | `3_2_2` | `visible` | `HOJA_CON_DATOS` | `A1:HE2581` | `2578×213` | `852` | `0` |
| 45 | [F02.S45](#f02-s45) | `3_2_3` | `visible` | `HOJA_CON_DATOS` | `A1:HD36` | `33×212` | `5` | `0` |
| 46 | [F02.S46](#f02-s46) | `3_3_1` | `visible` | `HOJA_CON_DATOS` | `A1:HE175` | `172×213` | `50` | `0` |
| 47 | [F02.S47](#f02-s47) | `3_3_2` | `visible` | `HOJA_CON_DATOS` | `A1:HE2581` | `2578×213` | `852` | `0` |
| 48 | [F02.S48](#f02-s48) | `3_3_3` | `visible` | `HOJA_CON_DATOS` | `A1:HD36` | `33×212` | `5` | `0` |
| 49 | [F02.S49](#f02-s49) | `4_1_1` | `visible` | `HOJA_CON_DATOS` | `A1:HC20` | `17×211` | `0` | `0` |
| 50 | [F02.S50](#f02-s50) | `4_1_2` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 51 | [F02.S51](#f02-s51) | `4_1_3` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 52 | [F02.S52](#f02-s52) | `4_2_1` | `visible` | `HOJA_CON_DATOS` | `A1:HD44` | `41×212` | `7` | `0` |
| 53 | [F02.S53](#f02-s53) | `4_2_2` | `visible` | `HOJA_CON_DATOS` | `A1:HD445` | `442×212` | `7` | `0` |
| 54 | [F02.S54](#f02-s54) | `4_2_3` | `visible` | `HOJA_CON_DATOS` | `A1:HC25` | `22×211` | `0` | `0` |
| 55 | [F02.S55](#f02-s55) | `4_2_4` | `visible` | `HOJA_CON_DATOS` | `A1:HC21` | `18×211` | `0` | `0` |
| 56 | [F02.S56](#f02-s56) | `4_2_5` | `visible` | `HOJA_CON_DATOS` | `A1:HC27` | `24×211` | `0` | `0` |
| 57 | [F02.S57](#f02-s57) | `4_3_1` | `visible` | `HOJA_CON_DATOS` | `A1:HD30` | `27×212` | `8` | `0` |
| 58 | [F02.S58](#f02-s58) | `4_3_2` | `visible` | `HOJA_CON_DATOS` | `A1:HD54` | `51×212` | `8` | `0` |
| 59 | [F02.S59](#f02-s59) | `4_3_3` | `visible` | `HOJA_CON_DATOS` | `A1:HD54` | `51×212` | `8` | `0` |
| 60 | [F02.S60](#f02-s60) | `5_1_1` | `visible` | `HOJA_CON_DATOS` | `A1:HD44` | `41×212` | `7` | `0` |
| 61 | [F02.S61](#f02-s61) | `5_1_2` | `visible` | `HOJA_CON_DATOS` | `A1:HD445` | `442×212` | `7` | `0` |
| 62 | [F02.S62](#f02-s62) | `5_1_3` | `visible` | `HOJA_CON_DATOS` | `A1:HC24` | `21×211` | `0` | `0` |
| 63 | [F02.S63](#f02-s63) | `5_1_4` | `visible` | `HOJA_CON_DATOS` | `A1:HC21` | `18×211` | `0` | `0` |
| 64 | [F02.S64](#f02-s64) | `5_1_5` | `visible` | `HOJA_CON_DATOS` | `A1:HC20` | `17×211` | `0` | `0` |
| 65 | [F02.S65](#f02-s65) | `5_1_6` | `visible` | `HOJA_CON_DATOS` | `A1:HD30` | `27×212` | `8` | `0` |
| 66 | [F02.S66](#f02-s66) | `5_1_7` | `visible` | `HOJA_CON_DATOS` | `A1:HD30` | `27×212` | `8` | `0` |
| 67 | [F02.S67](#f02-s67) | `6_1_1` | `visible` | `HOJA_CON_DATOS` | `A1:HC25` | `22×211` | `0` | `0` |
| 68 | [F02.S68](#f02-s68) | `6_1_2` | `visible` | `HOJA_CON_DATOS` | `A1:HC25` | `22×211` | `0` | `0` |
| 69 | [F02.S69](#f02-s69) | `6_1_3` | `visible` | `HOJA_CON_DATOS` | `A1:HC25` | `22×211` | `0` | `0` |
| 70 | [F02.S70](#f02-s70) | `7_1_1` | `visible` | `HOJA_CON_DATOS` | `A1:GZ109` | `105×208` | `16` | `0` |

<a id="f02-s01"></a>
#### [F02.S01] Índice

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B1:C91` · Reales: `79` filas no vacías (última fila `82`), `3` cols · Escaneadas: `91` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B7:C7`, `B8:C8`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 79 filas no vacías (cols A..C)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C |
| --- | --- | --- | --- |
| 3 | · | · | Tabulados: Empleo registrado en la seguridad social (IESS) |
| 4 | · | · | Instituto Nacional de Estadística y Censos (INEC) |
| 6 | · | Cuadro.N° | Contenido |
| 7 | · | Definiciones | Definiciones |
| 8 | · | EMPLEO REGISTRADO POR CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR | EMPLEO REGISTRADO POR CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR |
| 9 | · | 1_1_1 | Características ocupacionales y del empleador - Total - por Rama de A… |
| 10 | · | 1_1_2 | Características ocupacionales y del empleador - Total - por Rama de A… |
| 11 | · | 1_1_3 | Características ocupacionales y del empleador - Total - por Rama de A… |
| 12 | · | 1_1_4 | Características ocupacionales y del empleador - Total - por Rama de A… |
| 13 | · | 1_1_5 | Características ocupacionales y del empleador - Total - por Sector de… |
| 14 | · | 1_1_6 | Características ocupacionales y del empleador - Total - por Tamaño de… |
| 15 | · | 1_1_7 | Características ocupacionales y del empleador - Total - por Condición… |
| 16 | · | 1_1_8 | Características ocupacionales y del empleador - Total - por Provincia |
| 17 | · | 1_2_1 | Características ocupacionales y del empleador - Sector Privado - por… |
| 18 | · | 1_2_2 | Características ocupacionales y del empleador - Sector Privado - por… |

**Últimas 5 filas no vacías**

| Fila | A | B | C |
| --- | --- | --- | --- |
| 78 | · | 6_1_1 | Nacionalidades - Total |
| 79 | · | 6_1_2 | Venezolanos - por Sector |
| 80 | · | 6_1_3 | Otras Nacionalidades - por Sector |
| 81 | · | ACTIVIDAD DE LA EMPRESA | · |
| 82 | · | 7_1_1 | Agregaciones Adicionales - Actividad de la empresa - por Rama de Acti… |

</details>

<a id="f02-s02"></a>
#### [F02.S02] Definiciones

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:O55` · Reales: `46` filas no vacías (última fila `55`), `2` cols · Escaneadas: `55` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 24 (en filas 1–15: `A8:O8`, `A3:O3`, `A4:O4`, `A5:O5`, `A6:O6`, `A7:O7`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `TRIMESTRE_ROMANO` · Cadencia/año: No observada |
| Evidencia periodicidad | `A38`: `I` (romano) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 46 filas no vacías (cols A..B)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B |
| --- | --- | --- |
| 2 | Registro Estadístico de Empleo en la Seguridad Social (REESS) | · |
| 3 | Instituto Nacional de Estadística y Censos (INEC) | · |
| 4 | Para mayor información sobre la metodología de cálculo de los indicad… | · |
| 5 | 1. ¿Qué es el empleo y las plazas de empleo registrado en la segurida… | · |
| 6 | Empleo registrado en la seguridad social: Se refiere al número de tra… | · |
| 7 | Plazas de empleo registrado en la seguridad social: Se refiere al núm… | · |
| 8 | 2. ¿Qué se incluye y que se excluye en estos indicadores? | · |
| 17 | No se incluye la información del ISSFA e ISSPOL, dado que no se dispo… | · |
| 18 | 3 . Fuentes de información | · |
| 19 | Instituto Ecuatoriano de Seguridad Social (IESS): Base de Afiliados | · |
| 20 | Registro Civil: Base de cedulados | · |
| 21 | INEC- Registro Estadístico de Empresas (REEM) | · |
| 22 | Servicio de Rentas Internas: Registro de contribuyentes | · |
| 23 | Ministerio de Educación, Deporte y Cultura: Base de Distritos e Insti… | · |
| 24 | 4. Clasificaciones y desagregaciones utilizadas en los tabulados | · |

**Últimas 5 filas no vacías**

| Fila | A | B |
| --- | --- | --- |
| 51 | 4.3. Ubicación Geográfica (domicilio fiscal) | · |
| 52 | La ubicación geográfica corresponde al domicilio fiscal registrado en… | · |
| 53 | 5. Otras alertas para el análisis | · |
| 54 | Los datos presentados en los tabulados están sujetos a variación, ya… | · |
| 55 | Para el  Seguro Social Campesino (SSC) se presenta la información ref… | · |

</details>

<a id="f02-s03"></a>
#### [F02.S03] 1_1_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD45` · Reales: `42` filas no vacías (última fila `45`), `212` cols · Escaneadas: `45` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 8 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM`, `TRIMESTRE_ROMANO` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 42 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 1 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - TOTAL - POR RAMA DE A… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripción | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 128105 | 127116 | 128203 | 128469 | 129459 | 131076 | 133839 | 136423 | 138526 | +200 cols |
| 8 | · | B | Explotación de minas y canteras. | 15910 | 15875 | 16020 | 16522 | 16767 | 16824 | 16803 | 16933 | 17485 | +200 cols |
| 9 | · | C | Industrias manufactureras. | 261019 | 260288 | 260511 | 261825 | 261300 | 264133 | 267926 | 270457 | 274477 | +200 cols |
| 10 | · | D | Suministro de electricidad, gas, vapor y aire acondicionado. | 14401 | 14451 | 14537 | 14601 | 14842 | 14828 | 15062 | 15186 | 15062 | +200 cols |
| 11 | · | E | Distribución de agua; alcantarillado, gestión de desechos y actividad… | 10881 | 10981 | 11134 | 11167 | 11236 | 11130 | 11129 | 10970 | 10978 | +200 cols |
| 12 | · | F | Construcción. | 50599 | 50615 | 51867 | 52060 | 53094 | 54244 | 56092 | 56961 | 58348 | +200 cols |
| 13 | · | G | Comercio al por mayor y al por menor; reparación de vehículos automot… | 278692 | 275895 | 277614 | 279054 | 278497 | 279994 | 283969 | 287160 | 292405 | +200 cols |
| 14 | · | H | Transporte y almacenamiento. | 60917 | 61327 | 61450 | 62026 | 62217 | 62841 | 63589 | 64252 | 65352 | +200 cols |
| 15 | · | I | Actividades de alojamiento y de servicio de comidas. | 49320 | 49271 | 49751 | 49947 | 50576 | 51356 | 52244 | 53163 | 54675 | +200 cols |
| 16 | · | J | Información y comunicación. | 32009 | 32220 | 32454 | 32469 | 32523 | 32905 | 32999 | 33223 | 33538 | +200 cols |
| 17 | · | K | Actividades financieras y de seguros. | 47582 | 47892 | 48044 | 47941 | 47712 | 47714 | 47942 | 47882 | 48063 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 41 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 42 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 43 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 44 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 45 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s04"></a>
#### [F02.S04] 1_1_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD112` · Reales: `109` filas no vacías (última fila `112`), `212` cols · Escaneadas: `112` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 8 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2000–2035` (8 años; faltantes 2010–2023: 2011, 2012, 2013, 2014, 2016, 2017, 2018, 2019, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `AV13`: `2030` (entero_etiqueta); `AW13`: `2002` (entero_etiqueta); `AX13`: `2020` (entero_etiqueta); `AZ13`: `2000` (entero_etiqueta); `BB13`: `2035` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`3/221`, Ex-ZND=`1/3` |
| Muestras territoriales (máx. 8) | `D10`: `106` (dpa_sin_cero); `E10`: `108` (dpa_sin_cero); `E14`: `9003` (ex_znd); `F35`: `1319` (dpa_canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 109 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 2 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - TOTAL - POR RAMA DE A… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripción | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | A01 | Agricultura, ganadería, caza y actividades de servicios conexas. | 112988 | 111610 | 112201 | 112434 | 113466 | 114971 | 117286 | 119066 | 120789 | +200 cols |
| 8 | · | A02 | Silvicultura y extracción de madera. | 1466 | 1456 | 1478 | 1541 | 1553 | 1651 | 1657 | 1696 | 1671 | +200 cols |
| 9 | · | A03 | Pesca y acuicultura. | 13651 | 14050 | 14524 | 14494 | 14440 | 14454 | 14896 | 15661 | 16066 | +200 cols |
| 10 | · | B05 | Extracción de carbón de piedra y lignito. | 106 | 108 | 108 | 108 | 105 | 106 | 107 | 111 | 111 | +200 cols |
| 11 | · | B06 | Extracción de petróleo crudo y gas natural. | 2985 | 2992 | 3228 | 3275 | 3261 | 3254 | 3271 | 3327 | 3375 | +200 cols |
| 12 | · | B07 | Extracción de minerales metalíferos. | 2395 | 2416 | 2434 | 2781 | 3042 | 3255 | 3344 | 3414 | 3426 | +200 cols |
| 13 | · | B08 | Explotación de otras minas y canteras. | 1356 | 1356 | 1334 | 1243 | 1263 | 1318 | 1339 | 1404 | 1451 | +200 cols |
| 14 | · | B09 | Actividades de servicios de apoyo para la explotación de minas y cant… | 9068 | 9003 | 8916 | 9115 | 9096 | 8891 | 8742 | 8677 | 9122 | +200 cols |
| 15 | · | C10 | Elaboración de productos alimenticios. | 89018 | 88158 | 87665 | 87761 | 87229 | 89022 | 91253 | 92505 | 93800 | +200 cols |
| 16 | · | C11 | Elaboración de bebidas. | 9494 | 9646 | 9680 | 9630 | 9787 | 9848 | 9773 | 9782 | 9957 | +200 cols |
| 17 | · | C12 | Elaboración de productos de tabaco. | 452 | 455 | 440 | 369 | 357 | 439 | 489 | 541 | 551 | +146 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 108 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 109 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 110 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 111 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 112 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s05"></a>
#### [F02.S05] 1_1_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD262` · Reales: `259` filas no vacías (última fila `262`), `212` cols · Escaneadas: `262` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 8 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2001–2001` (1 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `F182`: `2001` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`34/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `D58`: `1906` (dpa_canton); `F58`: `1904` (dpa_canton); `D60`: `1317` (dpa_canton); `E60`: `1321` (dpa_canton); `E64`: `303` (dpa_sin_cero); `D85`: `1503` (dpa_canton); `D93`: `1006` (dpa_canton); `D97`: `505` (dpa_sin_cero) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 259 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 3 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - TOTAL - POR RAMA DE A… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripción | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | A011 | Cultivo de plantas no perennes. | 53480 | 52029 | 50453 | 49570 | 49716 | 50999 | 52460 | 52670 | 52734 | +200 cols |
| 8 | · | A012 | Cultivo de plantas perennes. | 42388 | 42581 | 44599 | 45412 | 46053 | 46277 | 46948 | 48313 | 49555 | +200 cols |
| 9 | · | A013 | Propagación de plantas. | 871 | 894 | 897 | 882 | 866 | 855 | 894 | 888 | 907 | +200 cols |
| 10 | · | A014 | Ganadería. | 7801 | 7887 | 7985 | 8024 | 8182 | 8279 | 8456 | 8641 | 8841 | +200 cols |
| 11 | · | A015 | Cultivo de productos agrícolas en combinación con la cría de animales… | 3100 | 3119 | 3097 | 3266 | 3316 | 3344 | 3358 | 3373 | 3508 | +200 cols |
| 12 | · | A016 | Actividades de apoyo a la agricultura y la ganadería y actividades po… | 5348 | 5100 | 5170 | 5280 | 5333 | 5217 | 5170 | 5181 | 5244 | +200 cols |
| 13 | · | A017 | Caza ordinaria, mediante trampas y actividades de servicios conexas. | · | · | · | · | · | · | · | · | · | +200 cols |
| 14 | · | A021 | Silvicultura y otras actividades forestales. | 720 | 732 | 782 | 841 | 855 | 910 | 911 | 943 | 927 | +200 cols |
| 15 | · | A022 | Extracción de madera. | 509 | 476 | 448 | 459 | 461 | 504 | 534 | 536 | 530 | +200 cols |
| 16 | · | A023 | Recolección de productos forestales distintos de la madera. | 9 | 9 | 9 | 7 | 7 | 8 | 8 | 9 | 9 | +147 cols |
| 17 | · | A024 | Servicios de apoyo a la silvicultura. | 228 | 239 | 239 | 234 | 230 | 229 | 204 | 208 | 205 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 258 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 259 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 260 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 261 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 262 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s06"></a>
#### [F02.S06] 1_1_4

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD446` · Reales: `443` filas no vacías (última fila `446`), `212` cols · Escaneadas: `446` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 8 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2001–2035` (16 años; faltantes 2010–2023: 2010, 2015, 2016, 2017, 2019, 2020; 2024 presente: `no`) |
| Evidencia años | `H7`: `2035` (entero_etiqueta); `S9`: `2018` (entero_etiqueta); `U9`: `2007` (entero_etiqueta); `AS11`: `2014` (entero_etiqueta); `CC11`: `2031` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`71/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `E11`: `1906` (dpa_canton); `D18`: `112` (dpa_sin_cero); `E18`: `105` (dpa_sin_cero); `E21`: `102` (dpa_sin_cero); `F21`: `107` (dpa_sin_cero); `D22`: `702` (dpa_sin_cero); `D28`: `205` (dpa_sin_cero); `E28`: `202` (dpa_sin_cero) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 443 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 4 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - TOTAL - POR RAMA DE A… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripcion | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 1862 | 1882 | 1918 | 1951 | 2035 | 2103 | 2152 | 2303 | 2267 | +200 cols |
| 8 | · | A0112 | Cultivo de arroz. | 378 | 396 | 492 | 512 | 539 | 525 | 564 | 600 | 691 | +200 cols |
| 9 | · | A0113 | Cultivo de hortalizas y melones, raíces y tubérculos. | 1844 | 1863 | 1875 | 1881 | 1885 | 1879 | 1910 | 1893 | 1963 | +200 cols |
| 10 | · | A0114 | Cultivo de caña de azúcar. | 3195 | 3273 | 3330 | 2698 | 2768 | 3535 | 3683 | 3569 | 3854 | +200 cols |
| 11 | · | A0115 | Cultivo de tabaco. | 2379 | 1906 | 1680 | 1709 | 1954 | 2646 | 3937 | 4464 | 4418 | +200 cols |
| 12 | · | A0116 | Cultivo de plantas de fibras. | 27 | 24 | 23 | 25 | 30 | 29 | 29 | 29 | 36 | +200 cols |
| 13 | · | A0119 | Cultivo de otras plantas no perennes. | 43795 | 42685 | 41135 | 40794 | 40505 | 40282 | 40185 | 39812 | 39505 | +200 cols |
| 14 | · | A0121 | Cultivo de uvas. | · | · | · | · | · | · | · | · | · | +200 cols |
| 15 | · | A0122 | Cultivo de frutas tropicales y subtropicales. | 36366 | 36271 | 38026 | 38648 | 39198 | 39503 | 40360 | 41644 | 42831 | +200 cols |
| 16 | · | A0123 | Cultivo de cítricos. | 21 | 21 | 26 | 26 | 27 | 27 | 29 | 28 | 28 | +200 cols |
| 17 | · | A0124 | Cultivo de frutas con hueso y con pepa. | · | · | · | · | · | · | · | · | · | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 442 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 443 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 444 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 445 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 446 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s07"></a>
#### [F02.S07] 1_1_5

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC25` · Reales: `22` filas no vacías (última fila `25`), `211` cols · Escaneadas: `25` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 22 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 5 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - TOTAL - POR SECTOR DE… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Privado | 1259666 | 1255967 | 1263892 | 1272182 | 1276551 | 1287356 | 1299813 | 1312789 | 1333951 | 1346031 | +199 cols |
| 8 | · | 2_Público | 385246 | 387831 | 389572 | 401785 | 407981 | 411902 | 409382 | 406233 | 421416 | 424224 | +199 cols |
| 9 | · | 3_Empleo doméstico | 42843 | 42869 | 43056 | 43333 | 43630 | 44151 | 44931 | 46251 | 48438 | 49656 | +199 cols |
| 10 | · | 4_Seguro Social Campesino | 66344 | 66868 | 67244 | 67421 | 67823 | 68093 | 69378 | 69823 | 70384 | 70854 | +199 cols |
| 11 | · | Total Empleo registrado | 1754099 | 1753535 | 1763764 | 1784721 | 1795985 | 1811502 | 1823504 | 1835096 | 1874189 | 1890765 | +199 cols |
| 12 | · | 5_Semi contribuyente | · | · | · | · | · | · | · | · | · | · | +199 cols |
| 13 | · | 6_Voluntarios | 48577 | 48480 | 48305 | 48154 | 47939 | 47668 | 47710 | 47414 | 47128 | 46967 | +199 cols |
| 14 | · | Total afiliados IESS | 1802676 | 1802015 | 1812069 | 1832875 | 1843924 | 1859170 | 1871214 | 1882510 | 1921317 | 1937732 | +199 cols |
| 16 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 21 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 25 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s08"></a>
#### [F02.S08] 1_1_6

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC28` · Reales: `25` filas no vacías (última fila `28`), `211` cols · Escaneadas: `28` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 25 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 6 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - TOTAL - POR TAMAÑO DE… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Microempresa | 253709 | 257087 | 260650 | 262927 | 266046 | 270205 | 275131 | 279736 | 285049 | 290037 | +199 cols |
| 8 | · | 2_Pequeña | 324088 | 324327 | 325208 | 329318 | 332473 | 334657 | 338125 | 339842 | 345616 | 349594 | +199 cols |
| 9 | · | 3_Mediana A | 163826 | 160966 | 164698 | 164755 | 167128 | 169961 | 168057 | 168078 | 173418 | 174082 | +199 cols |
| 10 | · | 4_Mediana B | 163429 | 163085 | 163977 | 168923 | 171755 | 173649 | 170894 | 173864 | 178559 | 177605 | +199 cols |
| 11 | · | 5_Grande | 739860 | 738333 | 738931 | 748044 | 747130 | 750786 | 756988 | 757502 | 772725 | 778937 | +199 cols |
| 12 | · | Z1_Doméstico | 42843 | 42869 | 43056 | 43333 | 43630 | 44151 | 44931 | 46251 | 48438 | 49656 | +199 cols |
| 13 | · | Z2_Campesino | 66344 | 66868 | 67244 | 67421 | 67823 | 68093 | 69378 | 69823 | 70384 | 70854 | +199 cols |
| 14 | · | Total Empleo registrado | 1754099 | 1753535 | 1763764 | 1784721 | 1795985 | 1811502 | 1823504 | 1835096 | 1874189 | 1890765 | +199 cols |
| 15 | · | Z3_Semicontribuyente | · | · | · | · | · | · | · | · | · | · | +199 cols |
| 16 | · | Z4_Voluntario | 48577 | 48480 | 48305 | 48154 | 47939 | 47668 | 47710 | 47414 | 47128 | 46967 | +199 cols |
| 17 | · | Total afiliados IESS | 1802676 | 1802015 | 1812069 | 1832875 | 1843924 | 1859170 | 1871214 | 1882510 | 1921317 | 1937732 | +199 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 24 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 25 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 26 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 27 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 28 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s09"></a>
#### [F02.S09] 1_1_7

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC21` · Reales: `18` filas no vacías (última fila `21`), `211` cols · Escaneadas: `21` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa completa (18 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 7 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - TOTAL - POR CONDICIÓN… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Cuenta Propia | 82308 | 83254 | 84298 | 84868 | 85740 | 86593 | 88587 | 89686 | 90702 | 91901 | +199 cols |
| 8 | · | 2_Patronos | 21962 | 22367 | 22782 | 23206 | 23665 | 24134 | 24806 | 25376 | 26156 | 26911 | +199 cols |
| 9 | · | 3_Asalariados | 1649829 | 1647914 | 1656684 | 1676647 | 1686580 | 1700775 | 1710111 | 1720034 | 1757331 | 1771953 | +199 cols |
| 10 | · | Total Empleo registrado | 1754099 | 1753535 | 1763764 | 1784721 | 1795985 | 1811502 | 1823504 | 1835096 | 1874189 | 1890765 | +199 cols |
| 12 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | (3) La información sobre afiliaciones presentada en este cuadro, pued… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |  |
| 19 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |  |
| 20 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |  |
| 21 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |  |

</details>

<a id="f02-s10"></a>
#### [F02.S10] 1_1_8

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD49` · Reales: `46` filas no vacías (última fila `49`), `212` cols · Escaneadas: `49` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 8 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`24/24`, Cantones(nombre)=`9`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `C7`: `Azuay` (provincia); `C8`: `Bolívar` (homonimo_prov_canton); `C9`: `Cañar` (homonimo_prov_canton); `C10`: `Carchi` (provincia); `C11`: `Cotopaxi` (provincia); `C12`: `Chimborazo` (provincia); `C13`: `El Oro` (provincia); `C14`: `Esmeraldas` (homonimo_prov_canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 46 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 8 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - TOTAL - POR PROVINCIA… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (Provincia) | Descripcion | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 01 | Azuay | 88037 | 88219 | 90321 | 90751 | 91491 | 91715 | 91725 | 91342 | 93516 | +200 cols |
| 8 | · | 02 | Bolívar | 8718 | 8972 | 8923 | 9113 | 9240 | 9351 | 9086 | 9051 | 9413 | +200 cols |
| 9 | · | 03 | Cañar | 12960 | 13170 | 13308 | 13510 | 13676 | 13856 | 14351 | 14400 | 14897 | +200 cols |
| 10 | · | 04 | Carchi | 9557 | 9752 | 9840 | 9900 | 9948 | 10020 | 9811 | 9838 | 10225 | +200 cols |
| 11 | · | 05 | Cotopaxi | 24497 | 25005 | 24794 | 24845 | 24967 | 25095 | 24901 | 24742 | 25893 | +200 cols |
| 12 | · | 06 | Chimborazo | 27294 | 27883 | 28338 | 28564 | 28592 | 28524 | 27740 | 27649 | 29035 | +200 cols |
| 13 | · | 07 | El Oro | 43300 | 43291 | 43891 | 45145 | 46097 | 46951 | 48361 | 49131 | 50021 | +200 cols |
| 14 | · | 08 | Esmeraldas | 24060 | 23621 | 23655 | 24856 | 25379 | 25603 | 25827 | 25773 | 26129 | +200 cols |
| 15 | · | 09 | Guayas | 472742 | 466805 | 467926 | 474193 | 476113 | 482472 | 490344 | 496424 | 504716 | +200 cols |
| 16 | · | 10 | Imbabura | 32232 | 32087 | 31922 | 32383 | 32345 | 32359 | 32188 | 32171 | 32944 | +200 cols |
| 17 | · | 11 | Loja | 35045 | 34830 | 34930 | 35286 | 35593 | 35734 | 35335 | 35006 | 35953 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 45 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 46 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 47 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 48 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 49 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s11"></a>
#### [F02.S11] 1_2_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD44` · Reales: `41` filas no vacías (última fila `44`), `212` cols · Escaneadas: `44` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2031–2031` (1 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `Q21`: `2031` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM`, `TRIMESTRE_ROMANO` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`1/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `F27`: `307` (dpa_sin_cero) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 41 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 9 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - SECTOR PRIVADO - POR… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripción | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 126994 | 125974 | 127059 | 127327 | 128323 | 129932 | 132705 | 135292 | 137388 | +200 cols |
| 8 | · | B | Explotación de minas y canteras. | 14967 | 14925 | 14882 | 15386 | 15640 | 15688 | 15653 | 15778 | 16297 | +200 cols |
| 9 | · | C | Industrias manufactureras. | 255563 | 254762 | 255000 | 256321 | 255901 | 258648 | 262377 | 264896 | 268905 | +200 cols |
| 10 | · | D | Suministro de electricidad, gas, vapor y aire acondicionado. | 14288 | 14339 | 14426 | 14489 | 14730 | 14717 | 13226 | 13397 | 13308 | +200 cols |
| 11 | · | E | Distribución de agua; alcantarillado, gestión de desechos y actividad… | 4743 | 4747 | 4828 | 4883 | 4909 | 4825 | 4813 | 4738 | 4771 | +200 cols |
| 12 | · | F | Construcción. | 50189 | 50200 | 51425 | 51615 | 52643 | 53800 | 55652 | 56524 | 57608 | +200 cols |
| 13 | · | G | Comercio al por mayor y al por menor; reparación de vehículos automot… | 278541 | 275742 | 277459 | 278900 | 278342 | 279840 | 283818 | 287003 | 292250 | +200 cols |
| 14 | · | H | Transporte y almacenamiento. | 54314 | 54674 | 55039 | 55528 | 55779 | 56292 | 56722 | 57332 | 58330 | +200 cols |
| 15 | · | I | Actividades de alojamiento y de servicio de comidas. | 49272 | 49268 | 49748 | 49944 | 50573 | 51353 | 52241 | 53160 | 54672 | +200 cols |
| 16 | · | J | Información y comunicación. | 31968 | 32181 | 32414 | 32426 | 32473 | 32855 | 32948 | 33169 | 33500 | +200 cols |
| 17 | · | K | Actividades financieras y de seguros. | 44008 | 44240 | 44393 | 44303 | 44057 | 44057 | 44246 | 44198 | 44489 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 40 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 41 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 42 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 43 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 44 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s12"></a>
#### [F02.S12] 1_2_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD445` · Reales: `442` filas no vacías (última fila `445`), `212` cols · Escaneadas: `445` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2006–2035` (16 años; faltantes 2010–2023: 2010, 2015, 2016, 2017, 2019, 2020; 2024 presente: `no`) |
| Evidencia años | `H7`: `2035` (entero_etiqueta); `S9`: `2018` (entero_etiqueta); `U9`: `2007` (entero_etiqueta); `AS11`: `2014` (entero_etiqueta); `CC11`: `2031` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`59/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `E11`: `1906` (dpa_canton); `D18`: `112` (dpa_sin_cero); `E18`: `105` (dpa_sin_cero); `E21`: `102` (dpa_sin_cero); `F21`: `107` (dpa_sin_cero); `D22`: `702` (dpa_sin_cero); `F34`: `1001` (dpa_canton); `D41`: `2403` (dpa_canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 442 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 10 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - SECTOR PRIVADO - POR… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripcion | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 1862 | 1882 | 1918 | 1951 | 2035 | 2103 | 2152 | 2303 | 2267 | +200 cols |
| 8 | · | A0112 | Cultivo de arroz. | 378 | 396 | 492 | 512 | 539 | 525 | 564 | 600 | 691 | +200 cols |
| 9 | · | A0113 | Cultivo de hortalizas y melones, raíces y tubérculos. | 1844 | 1863 | 1875 | 1881 | 1885 | 1879 | 1910 | 1893 | 1963 | +200 cols |
| 10 | · | A0114 | Cultivo de caña de azúcar. | 3195 | 3273 | 3330 | 2698 | 2768 | 3535 | 3683 | 3569 | 3854 | +200 cols |
| 11 | · | A0115 | Cultivo de tabaco. | 2379 | 1906 | 1680 | 1709 | 1954 | 2646 | 3937 | 4464 | 4418 | +200 cols |
| 12 | · | A0116 | Cultivo de plantas de fibras. | 27 | 24 | 23 | 25 | 30 | 29 | 29 | 29 | 36 | +200 cols |
| 13 | · | A0119 | Cultivo de otras plantas no perennes. | 43795 | 42685 | 41135 | 40794 | 40505 | 40282 | 40185 | 39812 | 39505 | +200 cols |
| 14 | · | A0121 | Cultivo de uvas. | · | · | · | · | · | · | · | · | · | +200 cols |
| 15 | · | A0122 | Cultivo de frutas tropicales y subtropicales. | 36366 | 36271 | 38026 | 38648 | 39198 | 39503 | 40360 | 41644 | 42831 | +200 cols |
| 16 | · | A0123 | Cultivo de cítricos. | 21 | 21 | 26 | 26 | 27 | 27 | 29 | 28 | 28 | +200 cols |
| 17 | · | A0124 | Cultivo de frutas con hueso y con pepa. | · | · | · | · | · | · | · | · | · | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 441 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 442 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 443 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 444 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 445 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s13"></a>
#### [F02.S13] 1_2_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC27` · Reales: `24` filas no vacías (última fila `27`), `211` cols · Escaneadas: `27` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 24 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 11 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - SECTOR PRIVADO - POR… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Microempresa | 249109 | 252210 | 255723 | 258383 | 261743 | 266014 | 270680 | 274943 | 280723 | 285827 | +199 cols |
| 8 | · | 2_Pequeña | 282771 | 283450 | 284635 | 286945 | 289491 | 291706 | 294710 | 296805 | 302275 | 305907 | +199 cols |
| 9 | · | 3_Mediana A | 123849 | 121163 | 125005 | 123869 | 123909 | 125729 | 125663 | 126573 | 130216 | 130488 | +199 cols |
| 10 | · | 4_Mediana B | 122838 | 122457 | 122717 | 126239 | 127839 | 128283 | 126906 | 130193 | 131813 | 131780 | +199 cols |
| 11 | · | 5_Grande | 481099 | 476687 | 475812 | 476746 | 473569 | 475624 | 481854 | 484275 | 488924 | 492029 | +199 cols |
| 12 | · | Z1_Doméstico | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Z2_Campesino | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | Z3_Semicontribuyente | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | Z4_Voluntario | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Total Empleo registrado | 1259666 | 1255967 | 1263892 | 1272182 | 1276551 | 1287356 | 1299813 | 1312789 | 1333951 | 1346031 | +199 cols |
| 18 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 23 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 25 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 26 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 27 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s14"></a>
#### [F02.S14] 1_2_4

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC21` · Reales: `18` filas no vacías (última fila `21`), `211` cols · Escaneadas: `21` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa completa (18 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 12 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - SECTOR PRIVADO - POR… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Cuenta Propia | 15964 | 16386 | 17054 | 17447 | 17917 | 18500 | 19209 | 19863 | 20318 | 21047 | +199 cols |
| 8 | · | 2_Patronos | 21962 | 22367 | 22782 | 23206 | 23665 | 24134 | 24806 | 25376 | 26156 | 26911 | +199 cols |
| 9 | · | 3_Asalariados | 1221740 | 1217214 | 1224056 | 1231529 | 1234969 | 1244722 | 1255798 | 1267550 | 1287477 | 1298073 | +199 cols |
| 10 | · | Total Empleo registrado | 1259666 | 1255967 | 1263892 | 1272182 | 1276551 | 1287356 | 1299813 | 1312789 | 1333951 | 1346031 | +199 cols |
| 12 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | (3) La información sobre afiliaciones presentada en este cuadro, pued… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |  |
| 19 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |  |
| 20 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |  |
| 21 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |  |

</details>

<a id="f02-s15"></a>
#### [F02.S15] 1_3_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD44` · Reales: `41` filas no vacías (última fila `44`), `212` cols · Escaneadas: `44` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2009` (1 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `BP20`: `2009` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM`, `TRIMESTRE_ROMANO` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`4/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `D7`: `1111` (dpa_canton); `D10`: `113` (dpa_sin_cero); `E10`: `112` (dpa_sin_cero); `F10`: `111` (dpa_sin_cero) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 41 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 13 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - SECTOR PÚBLICO - POR… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripción | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 1111 | 1142 | 1144 | 1142 | 1136 | 1144 | 1134 | 1131 | 1138 | +200 cols |
| 8 | · | B | Explotación de minas y canteras. | 943 | 950 | 1138 | 1136 | 1127 | 1136 | 1150 | 1155 | 1188 | +135 cols |
| 9 | · | C | Industrias manufactureras. | 5456 | 5526 | 5511 | 5504 | 5399 | 5485 | 5549 | 5561 | 5572 | +200 cols |
| 10 | · | D | Suministro de electricidad, gas, vapor y aire acondicionado. | 113 | 112 | 111 | 112 | 112 | 111 | 1836 | 1789 | 1754 | +200 cols |
| 11 | · | E | Distribución de agua; alcantarillado, gestión de desechos y actividad… | 6138 | 6234 | 6306 | 6284 | 6327 | 6305 | 6316 | 6232 | 6207 | +200 cols |
| 12 | · | F | Construcción. | 410 | 415 | 442 | 445 | 451 | 444 | 440 | 437 | 740 | +200 cols |
| 13 | · | G | Comercio al por mayor y al por menor; reparación de vehículos automot… | 151 | 153 | 155 | 154 | 155 | 154 | 151 | 157 | 155 | +200 cols |
| 14 | · | H | Transporte y almacenamiento. | 6603 | 6653 | 6411 | 6498 | 6438 | 6549 | 6867 | 6920 | 7022 | +200 cols |
| 15 | · | I | Actividades de alojamiento y de servicio de comidas. | 48 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | +200 cols |
| 16 | · | J | Información y comunicación. | 41 | 39 | 40 | 43 | 50 | 50 | 51 | 54 | 38 | +200 cols |
| 17 | · | K | Actividades financieras y de seguros. | 3574 | 3652 | 3651 | 3638 | 3655 | 3657 | 3696 | 3684 | 3574 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 40 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 41 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 42 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 43 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 44 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s16"></a>
#### [F02.S16] 1_3_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD445` · Reales: `442` filas no vacías (última fila `445`), `212` cols · Escaneadas: `445` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2011–2030` (8 años; faltantes 2010–2023: 2010, 2014, 2015, 2016, 2017, 2018, 2019, 2020; 2024 presente: `no`) |
| Evidencia años | `B105`: `C2011` (texto_anio); `B106`: `C2012` (texto_anio); `B107`: `C2013` (texto_anio); `B108`: `C2021` (texto_anio); `B109`: `C2022` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`12/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `D196`: `113` (dpa_sin_cero); `E196`: `112` (dpa_sin_cero); `F196`: `111` (dpa_sin_cero); `D279`: `921` (dpa_sin_cero); `F334`: `305` (dpa_sin_cero); `D338`: `605` (dpa_sin_cero); `E338`: `604` (dpa_sin_cero); `E340`: `1104` (dpa_canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 442 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 14 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - SECTOR PÚBLICO - POR… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripcion | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | · | · | · | · | · | · | · | · | · |  |
| 8 | · | A0112 | Cultivo de arroz. | · | · | · | · | · | · | · | · | · |  |
| 9 | · | A0113 | Cultivo de hortalizas y melones, raíces y tubérculos. | · | · | · | · | · | · | · | · | · |  |
| 10 | · | A0114 | Cultivo de caña de azúcar. | · | · | · | · | · | · | · | · | · | +49 cols |
| 11 | · | A0115 | Cultivo de tabaco. | · | · | · | · | · | · | · | · | · |  |
| 12 | · | A0116 | Cultivo de plantas de fibras. | · | · | · | · | · | · | · | · | · |  |
| 13 | · | A0119 | Cultivo de otras plantas no perennes. | · | · | · | · | · | · | · | · | · |  |
| 14 | · | A0121 | Cultivo de uvas. | · | · | · | · | · | · | · | · | · |  |
| 15 | · | A0122 | Cultivo de frutas tropicales y subtropicales. | · | · | · | · | · | · | · | · | · | +99 cols |
| 16 | · | A0123 | Cultivo de cítricos. | · | · | · | · | · | · | · | · | · |  |
| 17 | · | A0124 | Cultivo de frutas con hueso y con pepa. | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 441 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 442 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 443 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 444 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 445 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s17"></a>
#### [F02.S17] 1_3_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC27` · Reales: `24` filas no vacías (última fila `27`), `211` cols · Escaneadas: `27` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 24 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 15 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - SECTOR PÚBLICO - POR… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Microempresa | 4600 | 4877 | 4927 | 4544 | 4303 | 4191 | 4451 | 4793 | 4326 | 4210 | +199 cols |
| 8 | · | 2_Pequeña | 41317 | 40877 | 40573 | 42373 | 42982 | 42951 | 43415 | 43037 | 43341 | 43687 | +199 cols |
| 9 | · | 3_Mediana A | 39977 | 39803 | 39693 | 40886 | 43219 | 44232 | 42394 | 41505 | 43202 | 43594 | +199 cols |
| 10 | · | 4_Mediana B | 40591 | 40628 | 41260 | 42684 | 43916 | 45366 | 43988 | 43671 | 46746 | 45825 | +199 cols |
| 11 | · | 5_Grande | 258761 | 261646 | 263119 | 271298 | 273561 | 275162 | 275134 | 273227 | 283801 | 286908 | +199 cols |
| 12 | · | Z1_Doméstico | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Z2_Campesino | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | Z3_Semicontribuyente | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | Z4_Voluntario | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Total Empleo registrado | 385246 | 387831 | 389572 | 401785 | 407981 | 411902 | 409382 | 406233 | 421416 | 424224 | +199 cols |
| 18 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 23 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 25 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 26 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 27 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s18"></a>
#### [F02.S18] 2_0_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC20` · Reales: `17` filas no vacías (última fila `20`), `211` cols · Escaneadas: `20` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - TO…` (texto_anio); `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - TO…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa completa (17 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 16 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - TOTAL - POR SEXO, 2009 - 2026 | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Hombre | 1085208 | 1086610 | 1094355 | 1103634 | 1108026 | 1117605 | 1127166 | 1134692 | 1154944 | 1164495 | +199 cols |
| 8 | · | 2_Mujer | 668891 | 666925 | 669409 | 681087 | 687959 | 693897 | 696338 | 700404 | 719245 | 726270 | +199 cols |
| 9 | · | Total Empleo registrado | 1754099 | 1753535 | 1763764 | 1784721 | 1795985 | 1811502 | 1823504 | 1835096 | 1874189 | 1890765 | +199 cols |
| 11 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | (3) La información sobre afiliaciones presentada en este cuadro, pued… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |  |
| 19 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |  |
| 20 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |  |

</details>

<a id="f02-s19"></a>
#### [F02.S19] 2_0_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - TO…` (texto_anio); `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - TO…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 17 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - TOTAL - POR GRUPO DE EDAD, 2009… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Entre 15 y 24 años | 257938 | 255711 | 256528 | 258372 | 257725 | 258372 | 260307 | 262306 | 269299 | 272125 | +199 cols |
| 9 | · | 2_Entre 25 y 34 años | 561040 | 560634 | 563926 | 571331 | 575162 | 580600 | 583364 | 586403 | 601983 | 609578 | +199 cols |
| 10 | · | 3_Entre 35 y 44 años | 419632 | 419331 | 421618 | 428061 | 431669 | 435842 | 438305 | 440881 | 449701 | 454636 | +199 cols |
| 11 | · | 4_Entre 45 y 64 años | 462958 | 465139 | 468579 | 473435 | 477566 | 482322 | 486475 | 489911 | 496947 | 499630 | +199 cols |
| 12 | · | 5_65 años y más | 52531 | 52720 | 53113 | 53522 | 53863 | 54366 | 55053 | 55595 | 56259 | 54796 | +199 cols |
| 13 | · | Total Empleo registrado | 1754099 | 1753535 | 1763764 | 1784721 | 1795985 | 1811502 | 1823504 | 1835096 | 1874189 | 1890765 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s20"></a>
#### [F02.S20] 2_0_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2011–2011` (1 años; faltantes 2010–2023: 2010, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `BT8`: `2011` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 18 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - TOTAL - POR GRUPO DE EDAD - 18 A… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Entre 15 y 17 años | 3087 | 3191 | 3214 | 3187 | 3157 | 3185 | 3315 | 3394 | 3360 | 3333 | +199 cols |
| 9 | · | 2_Entre 18 y 29 años | 551331 | 548357 | 550446 | 555621 | 556457 | 559691 | 562630 | 565691 | 581338 | 588167 | +199 cols |
| 10 | · | 3_Entre 30 y 44 años | 684192 | 684128 | 688412 | 698956 | 704942 | 711938 | 716031 | 720505 | 736285 | 744839 | +199 cols |
| 11 | · | 4_Entre 45 y 64 años | 462958 | 465139 | 468579 | 473435 | 477566 | 482322 | 486475 | 489911 | 496947 | 499630 | +199 cols |
| 12 | · | 5_65 años y más | 52531 | 52720 | 53113 | 53522 | 53863 | 54366 | 55053 | 55595 | 56259 | 54796 | +199 cols |
| 13 | · | Total Empleo registrado | 1754099 | 1753535 | 1763764 | 1784721 | 1795985 | 1811502 | 1823504 | 1835096 | 1874189 | 1890765 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s21"></a>
#### [F02.S21] 2_0_4

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD48` · Reales: `45` filas no vacías (última fila `48`), `212` cols · Escaneadas: `48` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - TO…` (texto_anio); `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - TO…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`24/24`, Cantones(nombre)=`9`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `C7`: `Azuay` (provincia); `C8`: `Bolívar` (homonimo_prov_canton); `C9`: `Cañar` (homonimo_prov_canton); `C10`: `Carchi` (provincia); `C11`: `Cotopaxi` (provincia); `C12`: `Chimborazo` (provincia); `C13`: `El Oro` (provincia); `C14`: `Esmeraldas` (homonimo_prov_canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 45 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 19 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - TOTAL - POR PROVINCIA, 2009 - 20… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (Provincia) | Descripcion | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 01 | Azuay | 88037 | 88219 | 90321 | 90751 | 91491 | 91715 | 91725 | 91342 | 93516 | +200 cols |
| 8 | · | 02 | Bolívar | 8718 | 8972 | 8923 | 9113 | 9240 | 9351 | 9086 | 9051 | 9413 | +200 cols |
| 9 | · | 03 | Cañar | 12960 | 13170 | 13308 | 13510 | 13676 | 13856 | 14351 | 14400 | 14897 | +200 cols |
| 10 | · | 04 | Carchi | 9557 | 9752 | 9840 | 9900 | 9948 | 10020 | 9811 | 9838 | 10225 | +200 cols |
| 11 | · | 05 | Cotopaxi | 24497 | 25005 | 24794 | 24845 | 24967 | 25095 | 24901 | 24742 | 25893 | +200 cols |
| 12 | · | 06 | Chimborazo | 27294 | 27883 | 28338 | 28564 | 28592 | 28524 | 27740 | 27649 | 29035 | +200 cols |
| 13 | · | 07 | El Oro | 43300 | 43291 | 43891 | 45145 | 46097 | 46951 | 48361 | 49131 | 50021 | +200 cols |
| 14 | · | 08 | Esmeraldas | 24060 | 23621 | 23655 | 24856 | 25379 | 25603 | 25827 | 25773 | 26129 | +200 cols |
| 15 | · | 09 | Guayas | 472742 | 466805 | 467926 | 474193 | 476113 | 482472 | 490344 | 496424 | 504716 | +200 cols |
| 16 | · | 10 | Imbabura | 32232 | 32087 | 31922 | 32383 | 32345 | 32359 | 32188 | 32171 | 32944 | +200 cols |
| 17 | · | 11 | Loja | 35045 | 34830 | 34930 | 35286 | 35593 | 35734 | 35335 | 35006 | 35953 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 44 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 45 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 46 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 47 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 48 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s22"></a>
#### [F02.S22] 2_1_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC20` · Reales: `17` filas no vacías (última fila `20`), `211` cols · Escaneadas: `20` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SE…` (texto_anio); `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SE…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa completa (17 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 20 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SECTOR PRIVADO - POR SEXO, 2009… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Hombre | 820918 | 818937 | 824864 | 829462 | 831881 | 839813 | 848703 | 857539 | 871410 | 878923 | +199 cols |
| 8 | · | 2_Mujer | 438748 | 437030 | 439028 | 442720 | 444670 | 447543 | 451110 | 455250 | 462541 | 467108 | +199 cols |
| 9 | · | Total Empleo registrado | 1259666 | 1255967 | 1263892 | 1272182 | 1276551 | 1287356 | 1299813 | 1312789 | 1333951 | 1346031 | +199 cols |
| 11 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | (3) La información sobre afiliaciones presentada en este cuadro, pued… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |  |
| 19 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |  |
| 20 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |  |

</details>

<a id="f02-s23"></a>
#### [F02.S23] 2_1_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 21 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SECTOR PRIVADO - POR GRUPO DE ED… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Entre 15 y 24 años | 237806 | 234448 | 234811 | 235284 | 234214 | 234465 | 237166 | 239729 | 244280 | 245872 | +199 cols |
| 9 | · | 2_Entre 25 y 34 años | 469853 | 468154 | 470516 | 473120 | 474359 | 478063 | 482564 | 486684 | 494296 | 498391 | +199 cols |
| 10 | · | 3_Entre 35 y 44 años | 296765 | 296686 | 298950 | 301725 | 303547 | 306726 | 309442 | 312462 | 316973 | 319999 | +199 cols |
| 11 | · | 4_Entre 45 y 64 años | 239407 | 240820 | 243625 | 245954 | 248248 | 251689 | 253997 | 257036 | 261204 | 264360 | +199 cols |
| 12 | · | 5_65 años y más | 15835 | 15859 | 15990 | 16099 | 16183 | 16413 | 16644 | 16878 | 17198 | 17409 | +199 cols |
| 13 | · | Total Empleo registrado | 1259666 | 1255967 | 1263892 | 1272182 | 1276551 | 1287356 | 1299813 | 1312789 | 1333951 | 1346031 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s24"></a>
#### [F02.S24] 2_1_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2018–2018` (1 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `BO8`: `2018` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 22 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SECTOR PRIVADO - POR GRUPO DE ED… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Entre 15 y 17 años | 2951 | 3049 | 3068 | 3025 | 3011 | 3043 | 3170 | 3247 | 3186 | 3145 | +199 cols |
| 9 | · | 2_Entre 18 y 29 años | 489577 | 484606 | 485689 | 487141 | 486241 | 488188 | 492988 | 497216 | 506114 | 509683 | +199 cols |
| 10 | · | 3_Entre 30 y 44 años | 511896 | 511633 | 515520 | 519963 | 522868 | 528023 | 533014 | 538412 | 546249 | 551434 | +199 cols |
| 11 | · | 4_Entre 45 y 64 años | 239407 | 240820 | 243625 | 245954 | 248248 | 251689 | 253997 | 257036 | 261204 | 264360 | +199 cols |
| 12 | · | 5_65 años y más | 15835 | 15859 | 15990 | 16099 | 16183 | 16413 | 16644 | 16878 | 17198 | 17409 | +199 cols |
| 13 | · | Total Empleo registrado | 1259666 | 1255967 | 1263892 | 1272182 | 1276551 | 1287356 | 1299813 | 1312789 | 1333951 | 1346031 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s25"></a>
#### [F02.S25] 2_1_4

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD48` · Reales: `45` filas no vacías (última fila `48`), `212` cols · Escaneadas: `48` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (4 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2023; 2024 presente: `sí`) |
| Evidencia años | `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SE…` (texto_anio); `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SE…` (texto_anio); `O8`: `2022` (entero_etiqueta); `L21`: `2024` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`24/24`, Cantones(nombre)=`9`, Códigos DPA cantón=`1/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `C7`: `Azuay` (provincia); `C8`: `Bolívar` (homonimo_prov_canton); `F8`: `1802` (dpa_canton); `C9`: `Cañar` (homonimo_prov_canton); `C10`: `Carchi` (provincia); `C11`: `Cotopaxi` (provincia); `C12`: `Chimborazo` (provincia); `C13`: `El Oro` (provincia) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 45 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 23 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SECTOR PRIVADO - POR PROVINCIA,… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (Provincia) | Descripcion | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 01 | Azuay | 70622 | 70608 | 72629 | 72926 | 73551 | 73731 | 74086 | 74233 | 75592 | +200 cols |
| 8 | · | 02 | Bolívar | 1784 | 1779 | 1802 | 1801 | 1807 | 1823 | 1843 | 1891 | 1911 | +200 cols |
| 9 | · | 03 | Cañar | 6148 | 6255 | 6368 | 6442 | 6582 | 6690 | 7433 | 7525 | 7780 | +200 cols |
| 10 | · | 04 | Carchi | 4052 | 4135 | 4211 | 4240 | 4262 | 4330 | 4342 | 4413 | 4504 | +200 cols |
| 11 | · | 05 | Cotopaxi | 15380 | 15362 | 15101 | 15000 | 15093 | 15216 | 15410 | 15538 | 15888 | +200 cols |
| 12 | · | 06 | Chimborazo | 13675 | 13748 | 13977 | 14041 | 14005 | 13912 | 13791 | 13933 | 14213 | +200 cols |
| 13 | · | 07 | El Oro | 28819 | 29186 | 29610 | 30245 | 30857 | 31340 | 32434 | 33125 | 33923 | +200 cols |
| 14 | · | 08 | Esmeraldas | 10163 | 10411 | 10091 | 10365 | 10437 | 10561 | 10563 | 10649 | 10846 | +200 cols |
| 15 | · | 09 | Guayas | 414762 | 408850 | 411010 | 413785 | 414090 | 419619 | 425023 | 430589 | 438195 | +200 cols |
| 16 | · | 10 | Imbabura | 21583 | 21394 | 21248 | 21678 | 21478 | 21445 | 21792 | 21870 | 22005 | +200 cols |
| 17 | · | 11 | Loja | 16456 | 16385 | 16609 | 16417 | 16449 | 16564 | 16480 | 16568 | 16712 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 44 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 45 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 46 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 47 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 48 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s26"></a>
#### [F02.S26] 2_2_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC20` · Reales: `17` filas no vacías (última fila `20`), `211` cols · Escaneadas: `20` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SE…` (texto_anio); `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SE…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa completa (17 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 24 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SECTOR PÚBLICO - POR SEXO, 2009… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Hombre | 203145 | 206059 | 207504 | 211973 | 213638 | 215021 | 214530 | 212736 | 218520 | 220099 | +199 cols |
| 8 | · | 2_Mujer | 182101 | 181772 | 182068 | 189812 | 194343 | 196881 | 194852 | 193497 | 202896 | 204125 | +199 cols |
| 9 | · | Total Empleo registrado | 385246 | 387831 | 389572 | 401785 | 407981 | 411902 | 409382 | 406233 | 421416 | 424224 | +199 cols |
| 11 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | (3) La información sobre afiliaciones presentada en este cuadro, pued… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |  |
| 19 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |  |
| 20 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |  |

</details>

<a id="f02-s27"></a>
#### [F02.S27] 2_2_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 25 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SECTOR PÚBLICO - POR GRUPO DE ED… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Entre 15 y 24 años | 15399 | 16503 | 16964 | 18333 | 18760 | 19064 | 18148 | 17383 | 19480 | 20469 | +199 cols |
| 9 | · | 2_Entre 25 y 34 años | 74484 | 75679 | 76475 | 81257 | 83685 | 85204 | 83124 | 81644 | 88928 | 92079 | +199 cols |
| 10 | · | 3_Entre 35 y 44 años | 99864 | 99542 | 99435 | 103019 | 104710 | 105536 | 104770 | 103907 | 107509 | 108988 | +199 cols |
| 11 | · | 4_Entre 45 y 64 años | 178581 | 179061 | 179481 | 181794 | 183292 | 184399 | 185514 | 185391 | 187455 | 186501 | +199 cols |
| 12 | · | 5_65 años y más | 16918 | 17046 | 17217 | 17382 | 17534 | 17699 | 17826 | 17908 | 18044 | 16187 | +199 cols |
| 13 | · | Total Empleo registrado | 385246 | 387831 | 389572 | 401785 | 407981 | 411902 | 409382 | 406233 | 421416 | 424224 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s28"></a>
#### [F02.S28] 2_2_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 26 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SECTOR PÚBLICO - POR GRUPO DE ED… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Entre 15 y 17 años | 44 | 54 | 61 | 74 | 65 | 58 | 53 | 47 | 54 | 62 | +191 cols |
| 9 | · | 2_Entre 18 y 29 años | 49844 | 51764 | 52725 | 56450 | 58128 | 59250 | 57076 | 55530 | 61595 | 64469 | +199 cols |
| 10 | · | 3_Entre 30 y 44 años | 139859 | 139906 | 140088 | 146085 | 148962 | 150496 | 148913 | 147357 | 154268 | 157005 | +199 cols |
| 11 | · | 4_Entre 45 y 64 años | 178581 | 179061 | 179481 | 181794 | 183292 | 184399 | 185514 | 185391 | 187455 | 186501 | +199 cols |
| 12 | · | 5_65 años y más | 16918 | 17046 | 17217 | 17382 | 17534 | 17699 | 17826 | 17908 | 18044 | 16187 | +199 cols |
| 13 | · | Total Empleo registrado | 385246 | 387831 | 389572 | 401785 | 407981 | 411902 | 409382 | 406233 | 421416 | 424224 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s29"></a>
#### [F02.S29] 2_2_4

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD48` · Reales: `45` filas no vacías (última fila `48`), `212` cols · Escaneadas: `48` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SE…` (texto_anio); `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SE…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`24/24`, Cantones(nombre)=`9`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `C7`: `Azuay` (provincia); `C8`: `Bolívar` (homonimo_prov_canton); `C9`: `Cañar` (homonimo_prov_canton); `C10`: `Carchi` (provincia); `C11`: `Cotopaxi` (provincia); `C12`: `Chimborazo` (provincia); `C13`: `El Oro` (provincia); `C14`: `Esmeraldas` (homonimo_prov_canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 45 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 27 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SECTOR PÚBLICO - POR PROVINCIA,… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (Provincia) | Descripcion | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 01 | Azuay | 17415 | 17611 | 17692 | 17825 | 17940 | 17984 | 17639 | 17109 | 17924 | +200 cols |
| 8 | · | 02 | Bolívar | 6934 | 7193 | 7121 | 7312 | 7433 | 7528 | 7243 | 7160 | 7502 | +200 cols |
| 9 | · | 03 | Cañar | 6812 | 6915 | 6940 | 7068 | 7094 | 7166 | 6918 | 6875 | 7117 | +200 cols |
| 10 | · | 04 | Carchi | 5505 | 5617 | 5629 | 5660 | 5686 | 5690 | 5469 | 5425 | 5721 | +200 cols |
| 11 | · | 05 | Cotopaxi | 9117 | 9643 | 9693 | 9845 | 9874 | 9879 | 9491 | 9204 | 10005 | +200 cols |
| 12 | · | 06 | Chimborazo | 13619 | 14135 | 14361 | 14523 | 14587 | 14612 | 13949 | 13716 | 14822 | +200 cols |
| 13 | · | 07 | El Oro | 14481 | 14105 | 14281 | 14900 | 15240 | 15611 | 15927 | 16006 | 16098 | +200 cols |
| 14 | · | 08 | Esmeraldas | 13897 | 13210 | 13564 | 14491 | 14942 | 15042 | 15264 | 15124 | 15283 | +200 cols |
| 15 | · | 09 | Guayas | 57980 | 57955 | 56916 | 60408 | 62023 | 62853 | 65321 | 65835 | 66521 | +200 cols |
| 16 | · | 10 | Imbabura | 10649 | 10693 | 10674 | 10705 | 10867 | 10914 | 10396 | 10301 | 10939 | +200 cols |
| 17 | · | 11 | Loja | 18589 | 18445 | 18321 | 18869 | 19144 | 19170 | 18855 | 18438 | 19241 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 44 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 45 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 46 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 47 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 48 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s30"></a>
#### [F02.S30] 2_3_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC20` · Reales: `17` filas no vacías (última fila `20`), `211` cols · Escaneadas: `20` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - EM…` (texto_anio); `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - EM…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa completa (17 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 28 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - EMPLEO DOMÉSTICO - POR SEXO, 200… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Hombre | 5840 | 5861 | 5886 | 5947 | 5974 | 6033 | 6117 | 6268 | 6401 | 6517 | +199 cols |
| 8 | · | 2_Mujer | 37003 | 37008 | 37170 | 37386 | 37656 | 38118 | 38814 | 39983 | 42037 | 43139 | +199 cols |
| 9 | · | Total Empleo registrado | 42843 | 42869 | 43056 | 43333 | 43630 | 44151 | 44931 | 46251 | 48438 | 49656 | +199 cols |
| 11 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | (3) La información sobre afiliaciones presentada en este cuadro, pued… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |  |
| 19 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |  |
| 20 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |  |

</details>

<a id="f02-s31"></a>
#### [F02.S31] 2_3_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2035` (4 años; faltantes 2010–2023: 2010, 2011, 2012, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `FZ8`: `2009` (entero_etiqueta); `GC8`: `2027` (entero_etiqueta); `GD8`: `2013` (entero_etiqueta); `V12`: `2035` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 29 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - EMPLEO DOMÉSTICO - POR GRUPO DE… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Entre 15 y 24 años | 3422 | 3440 | 3448 | 3459 | 3436 | 3486 | 3589 | 3807 | 4166 | 4407 | +199 cols |
| 9 | · | 2_Entre 25 y 34 años | 8934 | 8919 | 8993 | 9034 | 9127 | 9292 | 9457 | 9824 | 10511 | 10833 | +199 cols |
| 10 | · | 3_Entre 35 y 44 años | 10619 | 10606 | 10663 | 10715 | 10791 | 10942 | 11177 | 11535 | 12130 | 12530 | +199 cols |
| 11 | · | 4_Entre 45 y 64 años | 18068 | 18117 | 18175 | 18325 | 18489 | 18632 | 18872 | 19221 | 19758 | 20024 | +199 cols |
| 12 | · | 5_65 años y más | 1800 | 1787 | 1777 | 1800 | 1787 | 1799 | 1836 | 1864 | 1873 | 1862 | +199 cols |
| 13 | · | Total Empleo registrado | 42843 | 42869 | 43056 | 43333 | 43630 | 44151 | 44931 | 46251 | 48438 | 49656 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s32"></a>
#### [F02.S32] 2_3_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2035–2035` (1 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `V12`: `2035` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 30 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - EMPLEO DOMÉSTICO - POR GRUPO DE… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Entre 15 y 17 años | 80 | 76 | 76 | 77 | 71 | 70 | 81 | 91 | 110 | 118 | +199 cols |
| 9 | · | 2_Entre 18 y 29 años | 7522 | 7536 | 7560 | 7601 | 7613 | 7731 | 7924 | 8315 | 9019 | 9383 | +199 cols |
| 10 | · | 3_Entre 30 y 44 años | 15373 | 15353 | 15468 | 15530 | 15670 | 15919 | 16218 | 16760 | 17678 | 18269 | +199 cols |
| 11 | · | 4_Entre 45 y 64 años | 18068 | 18117 | 18175 | 18325 | 18489 | 18632 | 18872 | 19221 | 19758 | 20024 | +199 cols |
| 12 | · | 5_65 años y más | 1800 | 1787 | 1777 | 1800 | 1787 | 1799 | 1836 | 1864 | 1873 | 1862 | +199 cols |
| 13 | · | Total Empleo registrado | 42843 | 42869 | 43056 | 43333 | 43630 | 44151 | 44931 | 46251 | 48438 | 49656 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s33"></a>
#### [F02.S33] 2_4_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC20` · Reales: `17` filas no vacías (última fila `20`), `211` cols · Escaneadas: `20` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa completa (17 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 31 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - EMPLEO DEL SEGURO SOCIAL CAMPESI… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Hombre | 55305 | 55753 | 56101 | 56252 | 56533 | 56738 | 57816 | 58149 | 58613 | 58956 | +199 cols |
| 8 | · | 2_Mujer | 11039 | 11115 | 11143 | 11169 | 11290 | 11355 | 11562 | 11674 | 11771 | 11898 | +199 cols |
| 9 | · | Total Empleo registrado | 66344 | 66868 | 67244 | 67421 | 67823 | 68093 | 69378 | 69823 | 70384 | 70854 | +199 cols |
| 11 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | (3) La información sobre afiliaciones presentada en este cuadro, pued… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |  |
| 19 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |  |
| 20 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |  |

</details>

<a id="f02-s34"></a>
#### [F02.S34] 2_4_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`3/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `C8`: `1311` (dpa_canton); `D8`: `1320` (dpa_canton); `E8`: `1305` (dpa_canton) |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 32 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - EMPLEO DEL SEGURO SOCIAL CAMPESI… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Entre 15 y 24 años | 1311 | 1320 | 1305 | 1296 | 1315 | 1357 | 1404 | 1387 | 1373 | 1377 | +199 cols |
| 9 | · | 2_Entre 25 y 34 años | 7769 | 7882 | 7942 | 7920 | 7991 | 8041 | 8219 | 8251 | 8248 | 8275 | +199 cols |
| 10 | · | 3_Entre 35 y 44 años | 12384 | 12497 | 12570 | 12602 | 12621 | 12638 | 12916 | 12977 | 13089 | 13119 | +199 cols |
| 11 | · | 4_Entre 45 y 64 años | 26902 | 27141 | 27298 | 27362 | 27537 | 27602 | 28092 | 28263 | 28530 | 28745 | +199 cols |
| 12 | · | 5_65 años y más | 17978 | 18028 | 18129 | 18241 | 18359 | 18455 | 18747 | 18945 | 19144 | 19338 | +199 cols |
| 13 | · | Total Empleo registrado | 66344 | 66868 | 67244 | 67421 | 67823 | 68093 | 69378 | 69823 | 70384 | 70854 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s35"></a>
#### [F02.S35] 2_4_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 33 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - EMPLEO DEL SEGURO SOCIAL CAMPESI… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Entre 15 y 17 años | 12 | 12 | 9 | 11 | 10 | 14 | 11 | 9 | 10 | 8 | +199 cols |
| 9 | · | 2_Entre 18 y 29 años | 4388 | 4451 | 4472 | 4429 | 4475 | 4522 | 4642 | 4630 | 4610 | 4632 | +199 cols |
| 10 | · | 3_Entre 30 y 44 años | 17064 | 17236 | 17336 | 17378 | 17442 | 17500 | 17886 | 17976 | 18090 | 18131 | +199 cols |
| 11 | · | 4_Entre 45 y 64 años | 26902 | 27141 | 27298 | 27362 | 27537 | 27602 | 28092 | 28263 | 28530 | 28745 | +199 cols |
| 12 | · | 5_65 años y más | 17978 | 18028 | 18129 | 18241 | 18359 | 18455 | 18747 | 18945 | 19144 | 19338 | +199 cols |
| 13 | · | Total Empleo registrado | 66344 | 66868 | 67244 | 67421 | 67823 | 68093 | 69378 | 69823 | 70384 | 70854 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s36"></a>
#### [F02.S36] 3_1_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HE70` · Reales: `67` filas no vacías (última fila `70`), `213` cols · Escaneadas: `70` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 49 (en filas 1–15: `C15:C16`, `B6:D6`, `B7:B8`, `B9:B10`, `B11:B12`, `B13:B14`, `C7:C8`, `C9:C10`, `C11:C12`, `C13:C14`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2001–2024` (5 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `sí`) |
| Evidencia años | `J10`: `2001` (entero_etiqueta); `K10`: `2024` (entero_etiqueta); `U10`: `2007` (entero_etiqueta); `W16`: `2017` (entero_etiqueta); `AD16`: `2002` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM`, `TRIMESTRE_ROMANO` · Cadencia/año: No observada |
| Evidencia periodicidad | `E6`: `ene.-09` (mes); `F6`: `feb.-09` (mes); `G6`: `mar.-09` (mes); `H6`: `abr.-09` (mes); `I6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`1/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `E10`: `1903` (dpa_canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 67 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 34 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - S… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripción | genero | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | +201 cols |
| 7 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 1_Hombre | 92945 | 92646 | 94282 | 94527 | 95421 | 96778 | 98457 | 100626 | +201 cols |
| 8 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 2_Mujer | 35160 | 34470 | 33921 | 33942 | 34038 | 34298 | 35382 | 35797 | +201 cols |
| 9 | · | B | Explotación de minas y canteras. | 1_Hombre | 14007 | 13983 | 14111 | 14598 | 14814 | 14823 | 14779 | 14857 | +201 cols |
| 10 | · | B | Explotación de minas y canteras. | 2_Mujer | 1903 | 1892 | 1909 | 1924 | 1953 | 2001 | 2024 | 2076 | +201 cols |
| 11 | · | C | Industrias manufactureras. | 1_Hombre | 183192 | 182232 | 182469 | 183529 | 183015 | 185607 | 188507 | 190094 | +201 cols |
| 12 | · | C | Industrias manufactureras. | 2_Mujer | 77827 | 78056 | 78042 | 78296 | 78285 | 78526 | 79419 | 80363 | +201 cols |
| 13 | · | D | Suministro de electricidad, gas, vapor y aire acondicionado. | 1_Hombre | 11736 | 11773 | 11844 | 11882 | 12120 | 12094 | 12304 | 12395 | +201 cols |
| 14 | · | D | Suministro de electricidad, gas, vapor y aire acondicionado. | 2_Mujer | 2665 | 2678 | 2693 | 2719 | 2722 | 2734 | 2758 | 2791 | +201 cols |
| 15 | · | E | Distribución de agua; alcantarillado, gestión de desechos y actividad… | 1_Hombre | 9068 | 9148 | 9283 | 9320 | 9362 | 9248 | 9251 | 9109 | +201 cols |
| 16 | · | E | Distribución de agua; alcantarillado, gestión de desechos y actividad… | 2_Mujer | 1813 | 1833 | 1851 | 1847 | 1874 | 1882 | 1878 | 1861 | +201 cols |
| 17 | · | F | Construcción. | 1_Hombre | 44419 | 44359 | 45520 | 45622 | 46565 | 47596 | 49353 | 50167 | +201 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 66 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 67 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 68 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 69 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 70 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s37"></a>
#### [F02.S37] 3_1_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HE872` · Reales: `869` filas no vacías (última fila `872`), `213` cols · Escaneadas: `872` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 851 (en filas 1–15: `C7:C8`, `C9:C10`, `C11:C12`, `C13:C14`, `C15:C16`, `B6:D6`, `B7:B8`, `B9:B10`, `B11:B12`, `B13:B14`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2011–2032` (12 años; faltantes 2010–2023: 2010, 2014, 2015, 2018, 2019, 2020; 2024 presente: `no`) |
| Evidencia años | `AB7`: `2030` (entero_etiqueta); `BV15`: `2017` (entero_etiqueta); `CF15`: `2016` (entero_etiqueta); `B203`: `C2011` (texto_anio); `B205`: `C2012` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `E6`: `ene.-09` (mes); `F6`: `feb.-09` (mes); `G6`: `mar.-09` (mes); `H6`: `abr.-09` (mes); `I6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`57/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `F15`: `608` (dpa_sin_cero); `E34`: `102` (dpa_sin_cero); `F34`: `103` (dpa_sin_cero); `E61`: `1316` (dpa_canton); `F98`: `206` (dpa_sin_cero); `F109`: `203` (dpa_sin_cero); `E136`: `803` (dpa_sin_cero); `F139`: `909` (dpa_sin_cero) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 869 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 35 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - S… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripcion | genero | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | +201 cols |
| 7 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 1_Hombre | 1713 | 1732 | 1769 | 1798 | 1868 | 1928 | 1968 | 2086 | +201 cols |
| 8 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 2_Mujer | 149 | 150 | 149 | 153 | 167 | 175 | 184 | 217 | +201 cols |
| 9 | · | A0112 | Cultivo de arroz. | 1_Hombre | 317 | 341 | 436 | 454 | 482 | 464 | 498 | 531 | +201 cols |
| 10 | · | A0112 | Cultivo de arroz. | 2_Mujer | 61 | 55 | 56 | 58 | 57 | 61 | 66 | 69 | +201 cols |
| 11 | · | A0113 | Cultivo de hortalizas y melones, raíces y tubérculos. | 1_Hombre | 1122 | 1136 | 1128 | 1141 | 1143 | 1127 | 1136 | 1141 | +201 cols |
| 12 | · | A0113 | Cultivo de hortalizas y melones, raíces y tubérculos. | 2_Mujer | 722 | 727 | 747 | 740 | 742 | 752 | 774 | 752 | +201 cols |
| 13 | · | A0114 | Cultivo de caña de azúcar. | 1_Hombre | 2931 | 2988 | 3048 | 2433 | 2539 | 3297 | 3408 | 3265 | +201 cols |
| 14 | · | A0114 | Cultivo de caña de azúcar. | 2_Mujer | 264 | 285 | 282 | 265 | 229 | 238 | 275 | 304 | +201 cols |
| 15 | · | A0115 | Cultivo de tabaco. | 1_Hombre | 832 | 608 | 559 | 559 | 728 | 1028 | 1466 | 1702 | +201 cols |
| 16 | · | A0115 | Cultivo de tabaco. | 2_Mujer | 1547 | 1298 | 1121 | 1150 | 1226 | 1618 | 2471 | 2762 | +201 cols |
| 17 | · | A0116 | Cultivo de plantas de fibras. | 1_Hombre | 20 | 19 | 19 | 20 | 25 | 24 | 24 | 24 | +201 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 868 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 869 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 870 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 871 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 872 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s38"></a>
#### [F02.S38] 3_1_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD24` · Reales: `21` filas no vacías (última fila `24`), `212` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 5 (en filas 1–15: `B13:C13`, `B6:C6`, `B7:B8`, `B9:B10`, `B11:B12`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 36 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - S… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | genero | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 1_Cuenta Propia | 1_Hombre | 64198 | 64886 | 65711 | 66130 | 66683 | 67260 | 68756 | 69451 | 70245 | +200 cols |
| 8 | · | 1_Cuenta Propia | 2_Mujer | 18110 | 18368 | 18587 | 18738 | 19057 | 19333 | 19831 | 20235 | 20457 | +200 cols |
| 9 | · | 2_Patronos | 1_Hombre | 13786 | 14041 | 14279 | 14514 | 14805 | 15074 | 15472 | 15831 | 16317 | +200 cols |
| 10 | · | 2_Patronos | 2_Mujer | 8176 | 8326 | 8503 | 8692 | 8860 | 9060 | 9334 | 9545 | 9839 | +200 cols |
| 11 | · | 3_Asalariados | 1_Hombre | 1007224 | 1007683 | 1014365 | 1022990 | 1026538 | 1035271 | 1042938 | 1049410 | 1068382 | +200 cols |
| 12 | · | 3_Asalariados | 2_Mujer | 642605 | 640231 | 642319 | 653657 | 660042 | 665504 | 667173 | 670624 | 688949 | +200 cols |
| 13 | · | Total Empleo registrado | · | 1754099 | 1753535 | 1763764 | 1784721 | 1795985 | 1811502 | 1823504 | 1835096 | 1874189 | +200 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s39"></a>
#### [F02.S39] 3_1_4

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD30` · Reales: `27` filas no vacías (última fila `30`), `212` cols · Escaneadas: `30` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 8 (en filas 1–15: `B6:C6`, `B7:B8`, `B9:B10`, `B11:B12`, `B13:B14`, `B15:B16`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 27 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 37 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - S… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | genero | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 0_Menor a 15 años | 1_Hombre | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 0_Menor a 15 años | 2_Mujer | · | · | · | · | · | · | · | · | · |  |
| 9 | · | 1_Entre 15 y 24 años | 1_Hombre | 162892 | 161821 | 162846 | 163634 | 162976 | 163479 | 165346 | 166869 | 170440 | +200 cols |
| 10 | · | 1_Entre 15 y 24 años | 2_Mujer | 95046 | 93890 | 93682 | 94738 | 94749 | 94893 | 94961 | 95437 | 98859 | +200 cols |
| 11 | · | 2_Entre 25 y 34 años | 1_Hombre | 345190 | 345406 | 347802 | 351002 | 352379 | 355814 | 358566 | 360862 | 368707 | +200 cols |
| 12 | · | 2_Entre 25 y 34 años | 2_Mujer | 215850 | 215228 | 216124 | 220329 | 222783 | 224786 | 224798 | 225541 | 233276 | +200 cols |
| 13 | · | 3_Entre 35 y 44 años | 1_Hombre | 255729 | 256194 | 257994 | 260688 | 262258 | 264687 | 266564 | 268253 | 272669 | +200 cols |
| 14 | · | 3_Entre 35 y 44 años | 2_Mujer | 163903 | 163137 | 163624 | 167373 | 169411 | 171155 | 171741 | 172628 | 177032 | +200 cols |
| 15 | · | 4_Entre 45 y 64 años | 1_Hombre | 283279 | 284938 | 287119 | 289449 | 291358 | 294233 | 296817 | 298458 | 302396 | +200 cols |
| 16 | · | 4_Entre 45 y 64 años | 2_Mujer | 179679 | 180201 | 181460 | 183986 | 186208 | 188089 | 189658 | 191453 | 194551 | +200 cols |
| 17 | · | 5_65 años y más | 1_Hombre | 38118 | 38251 | 38594 | 38861 | 39055 | 39392 | 39873 | 40250 | 40732 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 26 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 27 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 28 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 29 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 30 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s40"></a>
#### [F02.S40] 3_1_5

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD30` · Reales: `27` filas no vacías (última fila `30`), `212` cols · Escaneadas: `30` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 8 (en filas 1–15: `B6:C6`, `B7:B8`, `B9:B10`, `B11:B12`, `B13:B14`, `B15:B16`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2008–2028` (3 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `BD9`: `2019` (entero_etiqueta); `BE9`: `2028` (entero_etiqueta); `BF9`: `2008` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`1/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `D10`: `1103` (dpa_canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 27 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 38 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - S… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | genero | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 0_Menor a 15 años | 1_Hombre | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 0_Menor a 15 años | 2_Mujer | · | · | · | · | · | · | · | · | · |  |
| 9 | · | 1_Entre 15 y 17 años | 1_Hombre | 1984 | 2088 | 2152 | 2130 | 2099 | 2141 | 2219 | 2274 | 2254 | +200 cols |
| 10 | · | 1_Entre 15 y 17 años | 2_Mujer | 1103 | 1103 | 1062 | 1057 | 1058 | 1044 | 1096 | 1120 | 1106 | +200 cols |
| 11 | · | 2_Entre 18 y 29 años | 1_Hombre | 342409 | 341160 | 343068 | 345216 | 345067 | 347302 | 350399 | 352837 | 360697 | +200 cols |
| 12 | · | 2_Entre 18 y 29 años | 2_Mujer | 208922 | 207197 | 207378 | 210405 | 211390 | 212389 | 212231 | 212854 | 220641 | +200 cols |
| 13 | · | 3_Entre 30 y 44 años | 1_Hombre | 419418 | 420173 | 423422 | 427978 | 430447 | 434537 | 437858 | 440873 | 448865 | +200 cols |
| 14 | · | 3_Entre 30 y 44 años | 2_Mujer | 264774 | 263955 | 264990 | 270978 | 274495 | 277401 | 278173 | 279632 | 287420 | +200 cols |
| 15 | · | 4_Entre 45 y 64 años | 1_Hombre | 283279 | 284938 | 287119 | 289449 | 291358 | 294233 | 296817 | 298458 | 302396 | +200 cols |
| 16 | · | 4_Entre 45 y 64 años | 2_Mujer | 179679 | 180201 | 181460 | 183986 | 186208 | 188089 | 189658 | 191453 | 194551 | +200 cols |
| 17 | · | 5_65 años y más | 1_Hombre | 38118 | 38251 | 38594 | 38861 | 39055 | 39392 | 39873 | 40250 | 40732 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 26 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 27 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 28 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 29 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 30 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s41"></a>
#### [F02.S41] 3_1_6

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HE90` · Reales: `87` filas no vacías (última fila `90`), `213` cols · Escaneadas: `90` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 44 (en filas 1–15: `B6:D6`, `B7:B18`, `C7:C8`, `C9:C10`, `C11:C12`, `C13:C14`, `C15:C16`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `E6`: `ene.-09` (mes); `F6`: `feb.-09` (mes); `G6`: `mar.-09` (mes); `H6`: `abr.-09` (mes); `I6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 87 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 39 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - S… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | edadc | genero | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | +201 cols |
| 7 | · | 1_Privado | 0_Menor a 15 años | 1_Hombre | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Privado | 0_Menor a 15 años | 2_Mujer | · | · | · | · | · | · | · | · |  |
| 9 | · | 1_Privado | 1_Entre 15 y 24 años | 1_Hombre | 152992 | 151077 | 151702 | 151861 | 151202 | 151600 | 153767 | 155735 | +201 cols |
| 10 | · | 1_Privado | 1_Entre 15 y 24 años | 2_Mujer | 84814 | 83371 | 83109 | 83423 | 83012 | 82865 | 83399 | 83994 | +201 cols |
| 11 | · | 1_Privado | 2_Entre 25 y 34 años | 1_Hombre | 299977 | 298993 | 300661 | 302087 | 302789 | 305630 | 308935 | 311799 | +201 cols |
| 12 | · | 1_Privado | 2_Entre 25 y 34 años | 2_Mujer | 169876 | 169161 | 169855 | 171033 | 171570 | 172433 | 173629 | 174885 | +201 cols |
| 13 | · | 1_Privado | 3_Entre 35 y 44 años | 1_Hombre | 193849 | 193916 | 195538 | 197112 | 198185 | 200369 | 202214 | 204236 | +201 cols |
| 14 | · | 1_Privado | 3_Entre 35 y 44 años | 2_Mujer | 102916 | 102770 | 103412 | 104613 | 105362 | 106357 | 107228 | 108226 | +201 cols |
| 15 | · | 1_Privado | 4_Entre 45 y 64 años | 1_Hombre | 162290 | 163143 | 165038 | 166413 | 167687 | 170026 | 171426 | 173238 | +201 cols |
| 16 | · | 1_Privado | 4_Entre 45 y 64 años | 2_Mujer | 77117 | 77677 | 78587 | 79541 | 80561 | 81663 | 82571 | 83798 | +201 cols |
| 17 | · | 1_Privado | 5_65 años y más | 1_Hombre | 11810 | 11808 | 11925 | 11989 | 12018 | 12188 | 12361 | 12531 | +201 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 86 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 87 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 88 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 89 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 90 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s42"></a>
#### [F02.S42] 3_1_7

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HE90` · Reales: `87` filas no vacías (última fila `90`), `213` cols · Escaneadas: `90` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 44 (en filas 1–15: `B6:D6`, `B7:B18`, `C7:C8`, `C9:C10`, `C11:C12`, `C13:C14`, `C15:C16`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2027–2035` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `F9`: `2035` (entero_etiqueta); `P9`: `2027` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `E6`: `ene.-09` (mes); `F6`: `feb.-09` (mes); `G6`: `mar.-09` (mes); `H6`: `abr.-09` (mes); `I6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 87 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 40 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - S… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | edadcj | genero | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | +201 cols |
| 7 | · | 1_Privado | 0_Menor a 15 años | 1_Hombre | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Privado | 0_Menor a 15 años | 2_Mujer | · | · | · | · | · | · | · | · |  |
| 9 | · | 1_Privado | 1_Entre 15 y 17 años | 1_Hombre | 1937 | 2035 | 2095 | 2065 | 2046 | 2090 | 2171 | 2231 | +201 cols |
| 10 | · | 1_Privado | 1_Entre 15 y 17 años | 2_Mujer | 1014 | 1014 | 973 | 960 | 965 | 953 | 999 | 1016 | +201 cols |
| 11 | · | 1_Privado | 2_Entre 18 y 29 años | 1_Hombre | 312178 | 309405 | 310500 | 311135 | 310639 | 312464 | 316225 | 319406 | +201 cols |
| 12 | · | 1_Privado | 2_Entre 18 y 29 años | 2_Mujer | 177399 | 175201 | 175189 | 176006 | 175602 | 175724 | 176763 | 177810 | +201 cols |
| 13 | · | 1_Privado | 3_Entre 30 y 44 años | 1_Hombre | 332703 | 332546 | 335306 | 337860 | 339491 | 343045 | 346520 | 350133 | +201 cols |
| 14 | · | 1_Privado | 3_Entre 30 y 44 años | 2_Mujer | 179193 | 179087 | 180214 | 182103 | 183377 | 184978 | 186494 | 188279 | +201 cols |
| 15 | · | 1_Privado | 4_Entre 45 y 64 años | 1_Hombre | 162290 | 163143 | 165038 | 166413 | 167687 | 170026 | 171426 | 173238 | +201 cols |
| 16 | · | 1_Privado | 4_Entre 45 y 64 años | 2_Mujer | 77117 | 77677 | 78587 | 79541 | 80561 | 81663 | 82571 | 83798 | +201 cols |
| 17 | · | 1_Privado | 5_65 años y más | 1_Hombre | 11810 | 11808 | 11925 | 11989 | 12018 | 12188 | 12361 | 12531 | +201 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 86 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 87 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 88 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 89 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 90 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s43"></a>
#### [F02.S43] 3_2_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HE175` · Reales: `172` filas no vacías (última fila `175`), `213` cols · Escaneadas: `175` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 50 (en filas 1–15: `B6:D6`, `B7:B12`, `C7:C12`, `B13:B18`, `C13:C18`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2000–2031` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `J14`: `2031` (entero_etiqueta); `K14`: `2000` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM`, `TRIMESTRE_ROMANO` · Cadencia/año: No observada |
| Evidencia periodicidad | `E6`: `ene.-09` (mes); `F6`: `feb.-09` (mes); `G6`: `mar.-09` (mes); `H6`: `abr.-09` (mes); `I6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`8/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `E72`: `202` (dpa_sin_cero); `F72`: `205` (dpa_sin_cero); `F113`: `2402` (dpa_canton); `E130`: `103` (dpa_sin_cero); `E131`: `104` (dpa_sin_cero); `E146`: `1311` (dpa_canton); `F146`: `1320` (dpa_canton); `F163`: `908` (dpa_sin_cero) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 172 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 41 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - G… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripción | edadc | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | +201 cols |
| 7 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 0_Menor a 15 años | · | · | · | · | · | · | · | · |  |
| 8 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 1_Entre 15 y 24 años | 30258 | 29664 | 29443 | 29310 | 29375 | 29535 | 30099 | 30691 | +201 cols |
| 9 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 2_Entre 25 y 34 años | 45233 | 44819 | 45164 | 45317 | 45622 | 45972 | 46930 | 47804 | +201 cols |
| 10 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 3_Entre 35 y 44 años | 28872 | 28768 | 29223 | 29381 | 29640 | 30123 | 30760 | 31372 | +201 cols |
| 11 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 4_Entre 45 y 64 años | 21631 | 21727 | 22167 | 22246 | 22605 | 23192 | 23718 | 24186 | +201 cols |
| 12 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 5_65 años y más | 2111 | 2138 | 2206 | 2215 | 2217 | 2254 | 2332 | 2370 | +201 cols |
| 13 | · | B | Explotación de minas y canteras. | 0_Menor a 15 años | · | · | · | · | · | · | · | · |  |
| 14 | · | B | Explotación de minas y canteras. | 1_Entre 15 y 24 años | 1860 | 1888 | 1948 | 2107 | 2096 | 2031 | 2000 | 2059 | +201 cols |
| 15 | · | B | Explotación de minas y canteras. | 2_Entre 25 y 34 años | 6134 | 6120 | 6140 | 6225 | 6325 | 6371 | 6324 | 6339 | +201 cols |
| 16 | · | B | Explotación de minas y canteras. | 3_Entre 35 y 44 años | 4632 | 4613 | 4624 | 4750 | 4814 | 4838 | 4834 | 4872 | +201 cols |
| 17 | · | B | Explotación de minas y canteras. | 4_Entre 45 y 64 años | 3132 | 3108 | 3164 | 3289 | 3377 | 3425 | 3485 | 3505 | +201 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 171 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 172 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 173 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 174 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 175 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s44"></a>
#### [F02.S44] 3_2_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HE2581` · Reales: `2578` filas no vacías (última fila `2581`), `213` cols · Escaneadas: `2581` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 852 (en filas 1–15: `B6:D6`, `B7:B12`, `C7:C12`, `B13:B18`, `C13:C18`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2005–2030` (14 años; faltantes 2010–2023: 2010, 2014, 2015, 2017, 2018, 2020; 2024 presente: `no`) |
| Evidencia años | `F224`: `2008` (entero_etiqueta); `B595`: `C2011` (texto_anio); `B601`: `C2012` (texto_anio); `B607`: `C2013` (texto_anio); `B613`: `C2021` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `E6`: `ene.-09` (mes); `F6`: `feb.-09` (mes); `G6`: `mar.-09` (mes); `H6`: `abr.-09` (mes); `I6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`101/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `F15`: `107` (dpa_sin_cero); `F16`: `108` (dpa_sin_cero); `E17`: `115` (dpa_sin_cero); `E27`: `803` (dpa_sin_cero); `E60`: `908` (dpa_sin_cero); `F83`: `1108` (dpa_canton); `E88`: `113` (dpa_sin_cero); `E104`: `204` (dpa_sin_cero) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 2578 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 42 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - G… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripcion | edadc | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | +201 cols |
| 7 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 0_Menor a 15 años | · | · | · | · | · | · | · | · |  |
| 8 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 1_Entre 15 y 24 años | 416 | 424 | 432 | 440 | 454 | 468 | 485 | 509 | +201 cols |
| 9 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 2_Entre 25 y 34 años | 589 | 599 | 615 | 630 | 670 | 692 | 714 | 765 | +201 cols |
| 10 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 3_Entre 35 y 44 años | 386 | 392 | 397 | 401 | 409 | 432 | 431 | 483 | +201 cols |
| 11 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 4_Entre 45 y 64 años | 426 | 422 | 428 | 433 | 451 | 458 | 467 | 489 | +201 cols |
| 12 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 5_65 años y más | 45 | 45 | 46 | 47 | 51 | 53 | 55 | 57 | +201 cols |
| 13 | · | A0112 | Cultivo de arroz. | 0_Menor a 15 años | · | · | · | · | · | · | · | · |  |
| 14 | · | A0112 | Cultivo de arroz. | 1_Entre 15 y 24 años | 48 | 44 | 64 | 67 | 76 | 65 | 66 | 72 | +201 cols |
| 15 | · | A0112 | Cultivo de arroz. | 2_Entre 25 y 34 años | 97 | 107 | 131 | 139 | 140 | 143 | 161 | 168 | +201 cols |
| 16 | · | A0112 | Cultivo de arroz. | 3_Entre 35 y 44 años | 98 | 108 | 130 | 131 | 135 | 132 | 136 | 145 | +201 cols |
| 17 | · | A0112 | Cultivo de arroz. | 4_Entre 45 y 64 años | 115 | 118 | 145 | 151 | 160 | 161 | 179 | 191 | +201 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2577 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 2578 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 2579 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 2580 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 2581 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s45"></a>
#### [F02.S45] 3_2_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD36` · Reales: `33` filas no vacías (última fila `36`), `212` cols · Escaneadas: `36` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 5 (en filas 1–15: `B6:C6`, `B7:B12`, `B13:B18`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2013–2013` (1 años; faltantes 2010–2023: 2010, 2011, 2012, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `S8`: `2013` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`1/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `D14`: `201` (dpa_sin_cero) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 33 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 43 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - G… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | edadc | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 1_Cuenta Propia | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Cuenta Propia | 1_Entre 15 y 24 años | 1525 | 1521 | 1516 | 1505 | 1531 | 1590 | 1643 | 1624 | 1602 | +200 cols |
| 9 | · | 1_Cuenta Propia | 2_Entre 25 y 34 años | 10015 | 10185 | 10296 | 10339 | 10492 | 10641 | 10965 | 11115 | 11149 | +200 cols |
| 10 | · | 1_Cuenta Propia | 3_Entre 35 y 44 años | 16511 | 16753 | 17004 | 17126 | 17235 | 17379 | 17795 | 18060 | 18238 | +200 cols |
| 11 | · | 1_Cuenta Propia | 4_Entre 45 y 64 años | 35655 | 36129 | 36700 | 36982 | 37432 | 37818 | 38679 | 39173 | 39779 | +200 cols |
| 12 | · | 1_Cuenta Propia | 5_65 años y más | 18602 | 18666 | 18782 | 18916 | 19050 | 19165 | 19505 | 19714 | 19934 | +200 cols |
| 13 | · | 2_Patronos | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · |  |
| 14 | · | 2_Patronos | 1_Entre 15 y 24 años | 201 | 210 | 216 | 227 | 235 | 240 | 245 | 263 | 274 | +200 cols |
| 15 | · | 2_Patronos | 2_Entre 25 y 34 años | 2776 | 2874 | 2953 | 2982 | 3041 | 3153 | 3242 | 3342 | 3426 | +200 cols |
| 16 | · | 2_Patronos | 3_Entre 35 y 44 años | 6572 | 6670 | 6797 | 6893 | 7027 | 7143 | 7369 | 7486 | 7723 | +200 cols |
| 17 | · | 2_Patronos | 4_Entre 45 y 64 años | 11571 | 11754 | 11946 | 12232 | 12476 | 12691 | 13017 | 13339 | 13751 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 32 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 33 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 34 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 35 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 36 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s46"></a>
#### [F02.S46] 3_3_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HE175` · Reales: `172` filas no vacías (última fila `175`), `213` cols · Escaneadas: `175` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 50 (en filas 1–15: `B6:D6`, `B7:B12`, `C7:C12`, `B13:B18`, `C13:C18`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM`, `TRIMESTRE_ROMANO` · Cadencia/año: No observada |
| Evidencia periodicidad | `E6`: `ene.-09` (mes); `F6`: `feb.-09` (mes); `G6`: `mar.-09` (mes); `H6`: `abr.-09` (mes); `I6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`9/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `E44`: `606` (dpa_sin_cero); `E56`: `106` (dpa_sin_cero); `F56`: `112` (dpa_sin_cero); `E72`: `202` (dpa_sin_cero); `F72`: `205` (dpa_sin_cero); `F113`: `2402` (dpa_canton); `E131`: `104` (dpa_sin_cero); `F131`: `103` (dpa_sin_cero) |
| Banderas | `MERGED_CELLS_IN_HEAD, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 172 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 44 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - G… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripción | edadcj | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | +201 cols |
| 7 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 0_Menor a 15 años | · | · | · | · | · | · | · | · |  |
| 8 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 1_Entre 15 y 17 años | 1034 | 1056 | 1041 | 970 | 997 | 1027 | 1037 | 1062 | +201 cols |
| 9 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 2_Entre 18 y 29 años | 53583 | 52579 | 52442 | 52447 | 52568 | 52763 | 53776 | 54827 | +201 cols |
| 10 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 3_Entre 30 y 44 años | 49746 | 49616 | 50347 | 50591 | 51072 | 51840 | 52976 | 53978 | +201 cols |
| 11 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 4_Entre 45 y 64 años | 21631 | 21727 | 22167 | 22246 | 22605 | 23192 | 23718 | 24186 | +201 cols |
| 12 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 5_65 años y más | 2111 | 2138 | 2206 | 2215 | 2217 | 2254 | 2332 | 2370 | +201 cols |
| 13 | · | B | Explotación de minas y canteras. | 0_Menor a 15 años | · | · | · | · | · | · | · | · |  |
| 14 | · | B | Explotación de minas y canteras. | 1_Entre 15 y 17 años | 3 | 3 | 3 | 4 | 4 | 5 | 6 | 5 | +201 cols |
| 15 | · | B | Explotación de minas y canteras. | 2_Entre 18 y 29 años | 4978 | 5010 | 5074 | 5247 | 5283 | 5231 | 5191 | 5251 | +201 cols |
| 16 | · | B | Explotación de minas y canteras. | 3_Entre 30 y 44 años | 7645 | 7608 | 7635 | 7831 | 7948 | 8004 | 7961 | 8014 | +201 cols |
| 17 | · | B | Explotación de minas y canteras. | 4_Entre 45 y 64 años | 3132 | 3108 | 3164 | 3289 | 3377 | 3425 | 3485 | 3505 | +201 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 171 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 172 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 173 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 174 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 175 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s47"></a>
#### [F02.S47] 3_3_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HE2581` · Reales: `2578` filas no vacías (última fila `2581`), `213` cols · Escaneadas: `2581` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 852 (en filas 1–15: `B6:D6`, `B7:B12`, `C7:C12`, `B13:B18`, `C13:C18`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2003–2030` (11 años; faltantes 2010–2023: 2010, 2014, 2015, 2017, 2018, 2019, 2020; 2024 presente: `no`) |
| Evidencia años | `B595`: `C2011` (texto_anio); `B601`: `C2012` (texto_anio); `B607`: `C2013` (texto_anio); `B613`: `C2021` (texto_anio); `B619`: `C2022` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `E6`: `ene.-09` (mes); `F6`: `feb.-09` (mes); `G6`: `mar.-09` (mes); `H6`: `abr.-09` (mes); `I6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`90/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `E17`: `115` (dpa_sin_cero); `E21`: `808` (dpa_sin_cero); `F34`: `925` (dpa_sin_cero); `E60`: `908` (dpa_sin_cero); `F82`: `1806` (dpa_canton); `F83`: `1108` (dpa_canton); `F154`: `1212` (dpa_canton); `E177`: `1002` (dpa_canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 2578 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 45 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - G… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripcion | edadcj | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | +201 cols |
| 7 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 0_Menor a 15 años | · | · | · | · | · | · | · | · |  |
| 8 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 1_Entre 15 y 17 años | · | · | 1 | 2 | 4 | 5 | 5 | 8 | +201 cols |
| 9 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 2_Entre 18 y 29 años | 727 | 736 | 755 | 769 | 804 | 830 | 859 | 902 | +201 cols |
| 10 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 3_Entre 30 y 44 años | 664 | 679 | 688 | 700 | 725 | 757 | 766 | 847 | +201 cols |
| 11 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 4_Entre 45 y 64 años | 426 | 422 | 428 | 433 | 451 | 458 | 467 | 489 | +201 cols |
| 12 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 5_65 años y más | 45 | 45 | 46 | 47 | 51 | 53 | 55 | 57 | +201 cols |
| 13 | · | A0112 | Cultivo de arroz. | 0_Menor a 15 años | · | · | · | · | · | · | · | · |  |
| 14 | · | A0112 | Cultivo de arroz. | 1_Entre 15 y 17 años | 2 | 1 | 1 | 2 | 5 | 4 | 2 | 3 | +201 cols |
| 15 | · | A0112 | Cultivo de arroz. | 2_Entre 18 y 29 años | 100 | 98 | 128 | 136 | 144 | 136 | 151 | 160 | +201 cols |
| 16 | · | A0112 | Cultivo de arroz. | 3_Entre 30 y 44 años | 141 | 160 | 196 | 199 | 202 | 200 | 210 | 222 | +201 cols |
| 17 | · | A0112 | Cultivo de arroz. | 4_Entre 45 y 64 años | 115 | 118 | 145 | 151 | 160 | 161 | 179 | 191 | +201 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2577 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 2578 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 2579 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 2580 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 2581 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s48"></a>
#### [F02.S48] 3_3_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD36` · Reales: `33` filas no vacías (última fila `36`), `212` cols · Escaneadas: `36` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 5 (en filas 1–15: `B6:C6`, `B7:B12`, `B13:B18`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2001–2033` (7 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `V15`: `2009` (entero_etiqueta); `GY15`: `2006` (entero_etiqueta); `GZ15`: `2018` (entero_etiqueta); `HA15`: `2007` (entero_etiqueta); `HB15`: `2001` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`1/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `F15`: `1109` (dpa_canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 33 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 46 - EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS, OCUPACIONALES Y DEL EMPLEADOR - G… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | edadcj | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 1_Cuenta Propia | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Cuenta Propia | 1_Entre 15 y 17 años | 13 | 13 | 10 | 12 | 11 | 15 | 12 | 10 | 10 | +200 cols |
| 9 | · | 1_Cuenta Propia | 2_Entre 18 y 29 años | 5428 | 5505 | 5538 | 5519 | 5595 | 5697 | 5879 | 5912 | 5900 | +200 cols |
| 10 | · | 1_Cuenta Propia | 3_Entre 30 y 44 años | 22610 | 22941 | 23268 | 23439 | 23652 | 23898 | 24512 | 24877 | 25079 | +200 cols |
| 11 | · | 1_Cuenta Propia | 4_Entre 45 y 64 años | 35655 | 36129 | 36700 | 36982 | 37432 | 37818 | 38679 | 39173 | 39779 | +200 cols |
| 12 | · | 1_Cuenta Propia | 5_65 años y más | 18602 | 18666 | 18782 | 18916 | 19050 | 19165 | 19505 | 19714 | 19934 | +200 cols |
| 13 | · | 2_Patronos | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · |  |
| 14 | · | 2_Patronos | 1_Entre 15 y 17 años | · | · | · | · | · | · | · | · | · | +188 cols |
| 15 | · | 2_Patronos | 2_Entre 18 y 29 años | 1059 | 1094 | 1109 | 1125 | 1151 | 1192 | 1245 | 1287 | 1326 | +200 cols |
| 16 | · | 2_Patronos | 3_Entre 30 y 44 años | 8490 | 8660 | 8857 | 8977 | 9152 | 9344 | 9611 | 9804 | 10097 | +200 cols |
| 17 | · | 2_Patronos | 4_Entre 45 y 64 años | 11571 | 11754 | 11946 | 12232 | 12476 | 12691 | 13017 | 13339 | 13751 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 32 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 33 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 34 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 35 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 36 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s49"></a>
#### [F02.S49] 4_1_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC20` · Reales: `17` filas no vacías (última fila `20`), `211` cols · Escaneadas: `20` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - PO…` (texto_anio); `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - PO…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa completa (17 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 47 - SALARIO PROMEDIO DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - POR SEXO, 2009 - 2026 | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Hombre | 489.462742193841 | 490.847961157134 | 495.199560787989 | 500.473042889215 | 498.983777728447 | 497.537288406328 | 503.966391274193 | 501.2350716673 | 498.204688499398 | 503.604646879611 | +199 cols |
| 8 | · | 2_Mujer | 434.525347849818 | 437.277966071601 | 440.283204035694 | 445.16065086804 | 441.47965066915 | 442.18993273474 | 444.333821970645 | 443.270657977606 | 439.688895242367 | 442.030150225124 | +199 cols |
| 9 | · | Total sueldo corriente medio | 468.04928186103 | 470.018871314834 | 473.891488679257 | 478.895702274272 | 476.467798235155 | 475.868881948178 | 480.687018938679 | 478.619968711268 | 475.254091112916 | 479.434730700161 | +199 cols |
| 11 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | (3) La información sobre afiliaciones presentada en este cuadro, pued… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |  |
| 19 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |  |
| 20 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |  |

</details>

<a id="f02-s50"></a>
#### [F02.S50] 4_1_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - PO…` (texto_anio); `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - PO…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 48 - SALARIO PROMEDIO DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - POR GRUPO DE EDAD, 2009 - 2026 | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Entre 15 y 24 años | 284.113854551713 | 285.496450013192 | 285.867234795632 | 289.045724451268 | 290.118551036921 | 288.26735222888 | 289.808865768126 | 290.101088670809 | 287.590827974983 | 292.336563584912 | +199 cols |
| 9 | · | 2_Entre 25 y 34 años | 420.617470796739 | 421.794736687452 | 424.940405656468 | 429.265415953953 | 427.722774097162 | 427.212557178025 | 431.789425814809 | 431.634102299862 | 427.478359785939 | 431.883448560426 | +199 cols |
| 10 | · | 3_Entre 35 y 44 años | 518.133356972557 | 520.115085494663 | 524.923635741238 | 530.499672905878 | 523.532135527377 | 522.284022402266 | 528.834854019208 | 525.934271613932 | 522.312074954483 | 527.149262320994 | +199 cols |
| 11 | · | 4_Entre 45 y 64 años | 580.691051467886 | 582.532739717704 | 588.188515374854 | 594.112058792546 | 590.955211275603 | 590.493341683961 | 595.707060291034 | 591.060359842623 | 589.480796041087 | 593.295323133943 | +199 cols |
| 12 | · | 5_65 años y más | 581.807379124731 | 583.449564516249 | 585.154613639625 | 590.397142398736 | 594.305285353712 | 595.885489202024 | 600.153268463711 | 593.1975715624 | 599.036400032294 | 608.239548478153 | +199 cols |
| 13 | · | Total sueldo corriente medio | 468.04928186103 | 470.018871314834 | 473.891488679257 | 478.895702274272 | 476.467798235155 | 475.868881948178 | 480.687018938679 | 478.619968711268 | 475.254091112916 | 479.434730700161 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s51"></a>
#### [F02.S51] 4_1_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 49 - SALARIO PROMEDIO DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - POR GRUPO DE EDAD - 18 A 29 AÑOS… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Entre 15 y 17 años | 208.518757651259 | 214.357467696966 | 209.906602078704 | 211.796549083904 | 215.480645027167 | 212.667647341906 | 214.008020468399 | 210.981725160841 | 210.875722283463 | 215.238908198937 | +199 cols |
| 9 | · | 2_Entre 18 y 29 años | 338.695763812821 | 340.078593103873 | 341.483204689136 | 345.133722291037 | 345.51719777762 | 344.517695823099 | 346.930323977218 | 347.13515799017 | 343.959937206391 | 348.642806023381 | +199 cols |
| 10 | · | 3_Entre 30 y 44 años | 495.777475792849 | 497.417696943943 | 501.918145278366 | 507.136126805646 | 501.77302407815 | 500.816778017608 | 507.121591769006 | 505.05276225133 | 501.022540478198 | 505.604403497389 | +199 cols |
| 11 | · | 4_Entre 45 y 64 años | 580.691051467886 | 582.532739717704 | 588.188515374854 | 594.112058792546 | 590.955211275603 | 590.493341683961 | 595.707060291034 | 591.060359842623 | 589.480796041087 | 593.295323133943 | +199 cols |
| 12 | · | 5_65 años y más | 581.807379124731 | 583.449564516249 | 585.154613639625 | 590.397142398736 | 594.305285353712 | 595.885489202024 | 600.153268463711 | 593.1975715624 | 599.036400032294 | 608.239548478153 | +199 cols |
| 13 | · | Total sueldo corriente medio | 468.04928186103 | 470.018871314834 | 473.891488679257 | 478.895702274272 | 476.467798235155 | 475.868881948178 | 480.687018938679 | 478.619968711268 | 475.254091112916 | 479.434730700161 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s52"></a>
#### [F02.S52] 4_2_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD44` · Reales: `41` filas no vacías (última fila `44`), `212` cols · Escaneadas: `44` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM`, `TRIMESTRE_ROMANO` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 41 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 50 - SALARIO PROMEDIO DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - POR RAMA DE ACTIVIDAD… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripción | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 295.773987570481 | 304.588214489027 | 298.412556248159 | 297.500263020879 | 303.630933471262 | 297.796853542635 | 300.562153835021 | 300.679739022467 | 296.47650872859 | +200 cols |
| 8 | · | B | Explotación de minas y canteras. | 1109.29110938389 | 1111.93342606468 | 1152.07369884159 | 1079.55409128668 | 1071.91457233894 | 1076.8290126214 | 1111.42076700033 | 1127.56177540841 | 1094.96394891845 | +200 cols |
| 9 | · | C | Industrias manufactureras. | 453.353332341031 | 455.33976417397 | 460.399067158881 | 469.859736866967 | 462.55337615403 | 462.866370280035 | 475.75799463234 | 467.966484999864 | 465.956019180869 | +200 cols |
| 10 | · | D | Suministro de electricidad, gas, vapor y aire acondicionado. | 841.45052960283 | 885.046596719471 | 919.448564372266 | 911.107630025115 | 1048.66994257032 | 1014.70176663706 | 1000.0359698184 | 1024.7236718895 | 1052.09448883852 | +200 cols |
| 11 | · | E | Distribución de agua; alcantarillado, gestión de desechos y actividad… | 656.899157722101 | 654.002637648732 | 646.015656929931 | 650.473923397841 | 655.061111116715 | 657.830043515705 | 668.763775057222 | 671.69203528519 | 691.644573458732 | +200 cols |
| 12 | · | F | Construcción. | 392.14335264242 | 398.593147456235 | 400.400856388701 | 405.963487809711 | 411.720750791953 | 406.8061105127 | 409.797997468941 | 414.516005698647 | 408.527617733748 | +200 cols |
| 13 | · | G | Comercio al por mayor y al por menor; reparación de vehículos automot… | 443.486170610314 | 432.695507930483 | 438.59220944979 | 441.003159179647 | 437.957154875979 | 438.299799634805 | 439.478700453762 | 438.618696178114 | 434.294572135452 | +200 cols |
| 14 | · | H | Transporte y almacenamiento. | 469.979853040182 | 470.864097833909 | 480.394318595239 | 502.19608059151 | 477.707623220313 | 472.311977308766 | 474.915926257067 | 476.232255866161 | 471.99181017025 | +200 cols |
| 15 | · | I | Actividades de alojamiento y de servicio de comidas. | 294.904926736259 | 291.881312279116 | 293.363494710135 | 298.632607440947 | 299.724913348336 | 294.775436493836 | 294.91366373747 | 296.98489693121 | 292.776921753449 | +200 cols |
| 16 | · | J | Información y comunicación. | 763.139612262708 | 777.025812237164 | 749.358424378872 | 773.529050420726 | 750.145398633285 | 750.066615494072 | 747.282412005481 | 757.725530041523 | 747.456098453351 | +200 cols |
| 17 | · | K | Actividades financieras y de seguros. | 719.704301862938 | 686.608175799023 | 719.61688791324 | 765.381914864091 | 717.364459515387 | 722.063752237268 | 753.891354747253 | 731.444337841015 | 724.30378023206 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 40 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 41 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 42 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 43 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 44 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s53"></a>
#### [F02.S53] 4_2_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD445` · Reales: `442` filas no vacías (última fila `445`), `212` cols · Escaneadas: `445` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2011–2030` (8 años; faltantes 2010–2023: 2010, 2014, 2015, 2016, 2017, 2018, 2019, 2020; 2024 presente: `no`) |
| Evidencia años | `B105`: `C2011` (texto_anio); `B106`: `C2012` (texto_anio); `B107`: `C2013` (texto_anio); `B108`: `C2021` (texto_anio); `B109`: `C2022` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 442 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 51 - SALARIO PROMEDIO DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - POR RAMA DE ACTIVIDAD… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripcion | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 323.710649982047 | 337.008480408493 | 325.428295129531 | 316.927719211285 | 361.602776469997 | 324.613689993769 | 364.009410217571 | 326.59714759861 | 325.639012206952 | +200 cols |
| 8 | · | A0112 | Cultivo de arroz. | 245.250502369391 | 248.124696989252 | 260.948841811196 | 257.167637322098 | 308.573951742424 | 282.007123950777 | 269.268014414091 | 259.747866867383 | 277.597380832722 | +200 cols |
| 9 | · | A0113 | Cultivo de hortalizas y melones, raíces y tubérculos. | 289.247738171296 | 293.096656028903 | 304.070447682953 | 286.412977830075 | 290.231697461207 | 285.180266113088 | 275.897984182398 | 292.765145312398 | 284.255313081639 | +200 cols |
| 10 | · | A0114 | Cultivo de caña de azúcar. | 259.274575742683 | 256.315096281007 | 278.199080871748 | 217.179462601999 | 286.485693819433 | 260.833810456909 | 274.125919140327 | 296.160260531173 | 284.78677733166 | +200 cols |
| 11 | · | A0115 | Cultivo de tabaco. | 235.308877649504 | 243.432874803653 | 273.700779919965 | 285.973148157054 | 272.916494312648 | 228.080199996901 | 233.74869404022 | 270.65006000562 | 267.342325955292 | +200 cols |
| 12 | · | A0116 | Cultivo de plantas de fibras. | 286.556294759115 | 297.108332316081 | 272.286955460258 | 261.890798950195 | 263.819999186198 | 264.264137004984 | 264.264137004984 | 264.264137004984 | 261.877777099609 | +200 cols |
| 13 | · | A0119 | Cultivo de otras plantas no perennes. | 297.359139794503 | 322.977535634043 | 292.556612307561 | 300.962789848423 | 313.428644026552 | 296.912777243527 | 292.83060265529 | 301.073460161967 | 298.222183453794 | +200 cols |
| 14 | · | A0121 | Cultivo de uvas. | · | · | · | · | · | · | · | · | · | +200 cols |
| 15 | · | A0122 | Cultivo de frutas tropicales y subtropicales. | 255.501591376916 | 250.482930815074 | 259.174894846841 | 262.014267801597 | 260.011020508291 | 253.160743398389 | 267.564187288887 | 259.296774860327 | 252.738182833531 | +200 cols |
| 16 | · | A0123 | Cultivo de cítricos. | 219.428571428571 | 219.428571428571 | 219.780769348145 | 219.780769348145 | 213.480740865072 | 220.159259372287 | 214.917931129192 | 219.5 | 219.5 | +200 cols |
| 17 | · | A0124 | Cultivo de frutas con hueso y con pepa. | · | · | · | · | · | · | · | · | · | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 441 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 442 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 443 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 444 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 445 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s54"></a>
#### [F02.S54] 4_2_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC25` · Reales: `22` filas no vacías (última fila `25`), `211` cols · Escaneadas: `25` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 22 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 52 - SALARIO PROMEDIO DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - POR SECTOR DE AFILIAC… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Privado | 431.834335165889 | 431.671888370931 | 435.490374705696 | 442.104751310456 | 438.585591012721 | 437.429031420281 | 441.128611608555 | 439.376574467557 | 436.01943523601 | 442.748381618669 | +199 cols |
| 8 | · | 2_Público | 615.962300310619 | 623.66501987104 | 628.357921349154 | 625.044467746927 | 624.123737454338 | 625.141580752011 | 636.613653193031 | 636.69461672768 | 630.616630566913 | 628.006341869402 | +199 cols |
| 9 | · | 3_Empleo doméstico | 202.797976818238 | 203.481412694442 | 203.524144620246 | 203.918291146906 | 204.126559945517 | 204.075469194108 | 204.373888197659 | 204.0995864094 | 204.079569355385 | 204.610338156463 | +199 cols |
| 10 | · | 4_Seguro Social Campesino | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | 4_Subtotal_Privado(1+3) | 424.30071758575 | 424.140300470861 | 427.848496067403 | 434.258900918582 | 430.837072040351 | 429.691337870155 | 433.218089994348 | 431.369601917317 | 427.892415111048 | 434.275864008231 | +199 cols |
| 12 | · | 5_Semi contribuyente | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | 6_Voluntarios | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | Total sueldo corriente medio | 468.04928186103 | 470.018871314834 | 473.891488679257 | 478.895702274272 | 476.467798235155 | 475.868881948178 | 480.687018938679 | 478.619968711268 | 475.254091112916 | 479.434730700161 | +199 cols |
| 16 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 21 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 25 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s55"></a>
#### [F02.S55] 4_2_4

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC21` · Reales: `18` filas no vacías (última fila `21`), `211` cols · Escaneadas: `21` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa completa (18 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 53 - SALARIO PROMEDIO DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - POR CONDICIÓN DE TRAB… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Cuenta Propia | 245.103304110652 | 246.016058040454 | 246.742270241285 | 247.572810049036 | 247.702240709788 | 247.469441449964 | 247.42156576687 | 248.249265315795 | 248.70964252964 | 249.10923537686 | +199 cols |
| 8 | · | 2_Patronos | 286.098117481999 | 287.156491977494 | 289.204474821929 | 290.246488202351 | 291.460563101447 | 292.17568889057 | 292.118232114463 | 292.429645177113 | 293.400237254765 | 293.276048686946 | +199 cols |
| 9 | · | 3_Asalariados | 472.628617695774 | 474.728214725322 | 478.769511477171 | 483.913863021529 | 481.493939131893 | 480.959879387857 | 486.042480318635 | 484.027198412278 | 480.580065279324 | 484.997732084355 | +199 cols |
| 10 | · | Total sueldo corriente medio | 468.04928186103 | 470.018871314834 | 473.891488679257 | 478.895702274272 | 476.467798235155 | 475.868881948178 | 480.687018938679 | 478.619968711268 | 475.254091112916 | 479.434730700161 | +199 cols |
| 12 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | (3) La información sobre afiliaciones presentada en este cuadro, pued… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |  |
| 19 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |  |
| 20 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |  |
| 21 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |  |

</details>

<a id="f02-s56"></a>
#### [F02.S56] 4_2_5

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC27` · Reales: `24` filas no vacías (última fila `27`), `211` cols · Escaneadas: `27` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 24 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 54 - SALARIO PROMEDIO DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - POR TAMAÑO DE EMPRESA… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Microempresa | 280.633585027181 | 282.161517678622 | 284.175103435466 | 285.191877698889 | 284.578377723576 | 285.576404680224 | 285.497787537169 | 286.049426362186 | 285.819745637812 | 286.431009895089 | +199 cols |
| 8 | · | 2_Pequeña | 386.454730286058 | 389.397837928503 | 391.629030103811 | 394.097919615155 | 391.431402670389 | 392.145495968215 | 395.694676278265 | 394.472511474597 | 389.816465803521 | 393.032480578607 | +199 cols |
| 9 | · | 3_Mediana A | 464.172644730795 | 473.671597062811 | 473.786861715766 | 472.777285474743 | 470.492495545512 | 470.252827995817 | 473.841928780768 | 472.935577161549 | 472.818576990574 | 468.809550034352 | +199 cols |
| 10 | · | 4_Mediana B | 531.278675149086 | 529.567972081074 | 539.464793184395 | 527.986863133498 | 526.54016506077 | 524.509811864267 | 535.157918867008 | 532.881551166616 | 529.00365597012 | 538.505673015421 | +199 cols |
| 11 | · | 5_Grande | 570.309984101482 | 572.370961674803 | 578.241745884323 | 590.501986696354 | 588.368575291872 | 587.677850516302 | 595.216291408549 | 593.053832898436 | 588.47254007456 | 596.503205335528 | +199 cols |
| 12 | · | Z1_Doméstico | 202.797976818238 | 203.481412694442 | 203.524144620246 | 203.918291146906 | 204.126559945517 | 204.075469194108 | 204.373888197659 | 204.0995864094 | 204.079569355385 | 204.610338156463 | +199 cols |
| 13 | · | Z2_Campesino | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | Z3_Semicontribuyente | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | Z4_Voluntario | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Total sueldo corriente medio | 468.04928186103 | 470.018871314834 | 473.891488679257 | 478.895702274272 | 476.467798235155 | 475.868881948178 | 480.687018938679 | 478.619968711268 | 475.254091112916 | 479.434730700161 | +199 cols |
| 18 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 23 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 25 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 26 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 27 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s57"></a>
#### [F02.S57] 4_3_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD30` · Reales: `27` filas no vacías (última fila `30`), `212` cols · Escaneadas: `30` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 8 (en filas 1–15: `B6:C6`, `B7:B8`, `B9:B10`, `B11:B12`, `B13:B14`, `B15:B16`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `OTROS - SECTOR - POR SEXO, 2009 - 2026` (texto_anio); `B4`: `OTROS - SECTOR - POR SEXO, 2009 - 2026` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 27 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 55 - SALARIO PROMEDIO DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | OTROS - SECTOR - POR SEXO, 2009 - 2026 | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | genero | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 1_Privado | 1_Hombre | 448.02697943315 | 448.604793483738 | 452.917947492421 | 459.365776108538 | 456.226718983105 | 454.46786961191 | 459.118289644287 | 457.241961579703 | 452.799635035508 | +200 cols |
| 8 | · | 1_Privado | 2_Mujer | 401.537141454256 | 399.941841201704 | 402.746728744278 | 409.765204529045 | 405.582871744206 | 405.455706358274 | 407.28344364961 | 405.724150088068 | 404.406164396709 | +200 cols |
| 9 | · | 2_Público | 1_Hombre | 664.664377717372 | 666.423633733226 | 671.043076452054 | 669.154628159805 | 673.213242497036 | 673.493342637849 | 689.418528751304 | 686.776533952064 | 687.299263275372 | +200 cols |
| 10 | · | 2_Público | 2_Mujer | 561.632101603335 | 575.193323384078 | 579.709392093755 | 575.784341763328 | 570.160467985862 | 572.334838646603 | 578.476041295199 | 581.633159740509 | 569.569153537043 | +200 cols |
| 11 | · | 3_Empleo doméstico | 1_Hombre | 219.604393829793 | 220.50936528453 | 221.388448840941 | 221.504494691909 | 222.242966195513 | 221.722779717707 | 222.402118696425 | 222.750564774511 | 224.10238556593 | +200 cols |
| 12 | · | 3_Empleo doméstico | 2_Mujer | 200.145503360748 | 200.784676039381 | 200.695269327187 | 201.120849524851 | 201.252451943141 | 201.282399662945 | 201.532679201911 | 201.175735462935 | 201.030682742075 | +200 cols |
| 13 | · | 4_Seguro Social Campesino | 1_Hombre | · | · | · | · | · | · | · | · | · |  |
| 14 | · | 4_Seguro Social Campesino | 2_Mujer | · | · | · | · | · | · | · | · | · |  |
| 15 | · | 5_Semi contribuyente | 1_Hombre | · | · | · | · | · | · | · | · | · |  |
| 16 | · | 5_Semi contribuyente | 2_Mujer | · | · | · | · | · | · | · | · | · |  |
| 17 | · | 6_Voluntarios | 1_Hombre | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 26 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 27 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 28 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 29 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 30 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s58"></a>
#### [F02.S58] 4_3_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD54` · Reales: `51` filas no vacías (última fila `54`), `212` cols · Escaneadas: `54` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 8 (en filas 1–15: `B6:C6`, `B7:B12`, `B13:B18`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `OTROS - SECTOR - POR GRUPO DE EDAD, 200…` (texto_anio); `B4`: `OTROS - SECTOR - POR GRUPO DE EDAD, 200…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 51 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 56 - SALARIO PROMEDIO DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | OTROS - SECTOR - POR GRUPO DE EDAD, 2009 - 2026 | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | edadc | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 1_Privado | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Privado | 1_Entre 15 y 24 años | 277.636126439346 | 277.497820929218 | 277.265763625021 | 280.802940588748 | 282.145212151428 | 280.139102263416 | 282.027094032742 | 282.603922944156 | 279.794421769986 | +200 cols |
| 9 | · | 1_Privado | 2_Entre 25 y 34 años | 408.059743924043 | 406.48739552437 | 409.186510275388 | 415.639218974152 | 412.758476991288 | 412.254255264186 | 416.230647310222 | 415.476512615849 | 411.881581696626 | +200 cols |
| 10 | · | 1_Privado | 3_Entre 35 y 44 años | 511.71189238628 | 511.236765847409 | 516.25550617661 | 525.21688287425 | 516.320644877183 | 514.740850515201 | 521.195074616642 | 517.414399234247 | 513.903294435661 | +200 cols |
| 11 | · | 1_Privado | 4_Entre 45 y 64 años | 529.660572757258 | 529.752906311297 | 536.992623536687 | 542.36931529971 | 537.068930941985 | 534.195074640838 | 536.07238911508 | 532.991194552725 | 529.621969710074 | +200 cols |
| 12 | · | 1_Privado | 5_65 años y más | 476.966820902082 | 476.464551734191 | 476.518942815412 | 487.79885810594 | 490.944010870364 | 488.950299770285 | 492.616875221415 | 484.911968994696 | 491.691828870693 | +200 cols |
| 13 | · | 2_Público | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · |  |
| 14 | · | 2_Público | 1_Entre 15 y 24 años | 403.187873744916 | 416.940374107005 | 422.410694033716 | 411.632862899656 | 406.139004927048 | 404.424473920941 | 409.26178755252 | 413.585776982315 | 404.132576282979 | +200 cols |
| 15 | · | 2_Público | 2_Entre 25 y 34 años | 526.074953990067 | 542.27551551963 | 547.952101988198 | 533.67800714975 | 536.978433891608 | 535.543491981969 | 548.023313381199 | 555.378630478328 | 540.679174513118 | +200 cols |
| 16 | · | 2_Público | 3_Entre 35 y 44 años | 570.645623109042 | 580.236488114956 | 585.374983165529 | 579.854137493129 | 577.223150967463 | 577.058946913577 | 585.850816135346 | 587.138682829768 | 582.84840722858 | +200 cols |
| 17 | · | 2_Público | 4_Entre 45 y 64 años | 687.270735501502 | 691.823289786951 | 696.594671545603 | 703.419578459449 | 702.942922422179 | 706.356933655684 | 717.169076723527 | 711.641189363247 | 713.463551854374 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 50 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 51 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 52 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 53 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 54 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s59"></a>
#### [F02.S59] 4_3_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD54` · Reales: `51` filas no vacías (última fila `54`), `212` cols · Escaneadas: `54` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 8 (en filas 1–15: `B6:C6`, `B7:B12`, `B13:B18`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `OTROS - SECTOR - POR GRUPO DE EDAD- 18…` (texto_anio); `B4`: `OTROS - SECTOR - POR GRUPO DE EDAD- 18…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 51 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 57 - SALARIO PROMEDIO DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | OTROS - SECTOR - POR GRUPO DE EDAD- 18 A 29 AÑOS, 2009 - 2026 | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | edadcj | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 1_Privado | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 1_Privado | 1_Entre 15 y 17 años | 208.53223307712 | 214.213263321799 | 209.275420332514 | 210.850700769661 | 214.392849523575 | 212.185353174438 | 213.67317969265 | 210.77390811934 | 210.690913263987 | +200 cols |
| 9 | · | 1_Privado | 2_Entre 18 y 29 años | 326.91852108238 | 326.171308221768 | 326.956035877171 | 331.665849765269 | 331.598425037112 | 330.442265736383 | 332.692122462566 | 332.846801956894 | 329.846626623406 | +200 cols |
| 10 | · | 1_Privado | 3_Entre 30 y 44 años | 486.314884027681 | 485.341233199867 | 489.849914191612 | 498.075580857553 | 490.990753379616 | 489.916336800966 | 495.923638222075 | 493.015249588568 | 489.194143635786 | +200 cols |
| 11 | · | 1_Privado | 4_Entre 45 y 64 años | 529.660572757258 | 529.752906311297 | 536.992623536687 | 542.36931529971 | 537.068930941985 | 534.195074640838 | 536.07238911508 | 532.991194552725 | 529.621969710074 | +200 cols |
| 12 | · | 1_Privado | 5_65 años y más | 476.966820902082 | 476.464551734191 | 476.518942815412 | 487.79885810594 | 490.944010870364 | 488.950299770285 | 492.616875221415 | 484.911968994696 | 491.691828870693 | +200 cols |
| 13 | · | 2_Público | 0_Menor a 15 años | · | · | · | · | · | · | · | · | · |  |
| 14 | · | 2_Público | 1_Entre 15 y 17 años | 227.707044428045 | 245.819813622369 | 256.028197992043 | 268.770946811985 | 292.774615111718 | 262.69103464587 | 264.851886704283 | 275.959574273292 | 263.963888662833 | +192 cols |
| 15 | · | 2_Público | 2_Entre 18 y 29 años | 475.288195184859 | 490.450474621415 | 495.399411997445 | 480.654668848648 | 480.750485396136 | 479.121361636464 | 490.060035860658 | 496.923843961017 | 480.78327637308 | +200 cols |
| 16 | · | 2_Público | 3_Entre 30 y 44 años | 562.563206774012 | 573.789427148217 | 579.218932003862 | 571.548669516659 | 570.837861638303 | 570.365405898906 | 580.043777720709 | 583.164440302821 | 576.836217956055 | +200 cols |
| 17 | · | 2_Público | 4_Entre 45 y 64 años | 687.270735501502 | 691.823289786951 | 696.594671545603 | 703.419578459449 | 702.942922422179 | 706.356933655684 | 717.169076723527 | 711.641189363247 | 713.463551854374 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 50 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 51 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 52 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 53 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 54 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s60"></a>
#### [F02.S60] 5_1_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD44` · Reales: `41` filas no vacías (última fila `44`), `212` cols · Escaneadas: `44` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM`, `TRIMESTRE_ROMANO` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 41 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 58 - MASA SALARIAL DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - POR RAMA DE ACTIVIDAD… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripción | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | A | Agricultura, ganadería,  silvicultura y pesca. | 37890126.6777165 | 38718035.4729872 | 38257384.9486828 | 38219561.2900293 | 39307757.0162561 | 39034020.3749545 | 40226938.1071254 | 41019632.036662 | 41069704.8481367 | +200 cols |
| 8 | · | B | Explotación de minas y canteras. | 17648821.5502977 | 17651943.1387768 | 18456220.6554422 | 17836392.6962385 | 17972791.634407 | 18116571.3083425 | 18675203.1479065 | 19093003.5429907 | 19145444.6468391 | +200 cols |
| 9 | · | C | Industrias manufactureras. | 118333833.454323 | 118519476.537314 | 119939021.384627 | 123021025.605194 | 120865197.189048 | 122258282.981176 | 127467936.469864 | 126564811.633608 | 127894210.276707 | +200 cols |
| 10 | · | D | Suministro de electricidad, gas, vapor y aire acondicionado. | 12117729.0768104 | 12789808.3691931 | 13366023.7802796 | 13303082.5059967 | 15564359.2876287 | 15045997.7956944 | 15062541.7774048 | 15561453.681314 | 15846647.1908858 | +200 cols |
| 11 | · | E | Distribución de agua; alcantarillado, gestión de desechos y actividad… | 7147719.73517418 | 7181602.96402073 | 7192738.32425785 | 7263842.30258369 | 7360266.64450741 | 7321648.3843298 | 7442672.05261183 | 7368461.62707853 | 7592874.12742996 | +200 cols |
| 12 | · | F | Construcción. | 19842061.5003538 | 20174792.1584973 | 20767591.2183127 | 21134459.1753736 | 21859901.5425479 | 22066790.6586509 | 22986389.2740278 | 23611246.2006006 | 23836769.4395287 | +200 cols |
| 13 | · | G | Comercio al por mayor y al por menor; reparación de vehículos automot… | 123596047.85973 | 119378527.16048 | 121759337.634194 | 123063695.581717 | 121969753.761496 | 122721314.098948 | 124798327.089154 | 125953744.794507 | 126989904.365267 | +200 cols |
| 14 | · | H | Transporte y almacenamiento. | 28629762.7076488 | 28876682.5278602 | 29520230.8776774 | 31149214.094769 | 29721535.1938982 | 29680556.9660602 | 30199428.8347607 | 30598874.9039126 | 30845608.7782462 | +200 cols |
| 15 | · | I | Actividades de alojamiento y de servicio de comidas. | 14544710.9866323 | 14381284.1373043 | 14595127.2253239 | 14915802.843853 | 15158887.2175055 | 15138487.3165774 | 15407469.4483004 | 15788608.0755539 | 16007578.1968699 | +200 cols |
| 16 | · | J | Información y comunicación. | 24427335.848917 | 25035771.6702814 | 24319678.3047919 | 25115714.7381105 | 24396978.7997503 | 24680941.9828324 | 24659572.3137689 | 25173915.2845695 | 25068182.6299285 | +200 cols |
| 17 | · | K | Actividades financieras y de seguros. | 34244970.0912423 | 32883038.7553668 | 34573273.7629037 | 36693174.3804994 | 34226893.0923982 | 34452549.874249 | 36143059.3292928 | 35023017.7845035 | 34812212.5892935 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 40 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 41 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 42 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 43 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 44 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s61"></a>
#### [F02.S61] 5_1_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD445` · Reales: `442` filas no vacías (última fila `445`), `212` cols · Escaneadas: `445` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B6:C6`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2011–2030` (8 años; faltantes 2010–2023: 2010, 2014, 2015, 2016, 2017, 2018, 2019, 2020; 2024 presente: `no`) |
| Evidencia años | `B105`: `C2011` (texto_anio); `B106`: `C2012` (texto_anio); `B107`: `C2013` (texto_anio); `B108`: `C2021` (texto_anio); `B109`: `C2022` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 442 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 59 - MASA SALARIAL DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - POR RAMA DE ACTIVIDAD… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones (CIIU Rev. 4.1) | Descripcion | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | A0111 | Cultivo de cereales (excepto arroz), legumbres y semillas oleaginosas. | 602749.230266571 | 634249.960128784 | 624171.470058441 | 618325.980181217 | 735861.650116444 | 682662.590056896 | 783348.250788212 | 752153.2309196 | 738223.640673161 | +200 cols |
| 8 | · | A0112 | Cultivo de arroz. | 92704.6898956299 | 98257.3800077438 | 128386.830171108 | 131669.830308914 | 166321.359989166 | 148053.740074158 | 151867.160129547 | 155848.72012043 | 191819.790155411 | +200 cols |
| 9 | · | A0113 | Cultivo de hortalizas y melones, raíces y tubérculos. | 533372.82918787 | 546039.070181847 | 570132.089405537 | 538742.81129837 | 547086.749714375 | 535853.720026493 | 526965.14978838 | 554204.42007637 | 557993.179579258 | +200 cols |
| 10 | · | A0114 | Cultivo de caña de azúcar. | 828382.269497871 | 838919.310127735 | 926402.939302921 | 585950.190100193 | 792992.400492191 | 922047.519965172 | 1009605.76019382 | 1056995.96983576 | 1097568.23983622 | +200 cols |
| 11 | · | A0115 | Cultivo de tabaco. | 559799.819928169 | 463983.059375763 | 459817.310265541 | 488728.110200405 | 533278.829886913 | 603500.209191799 | 920268.608436346 | 1208181.86786509 | 1181118.39607048 | +200 cols |
| 12 | · | A0116 | Cultivo de plantas de fibras. | 7737.01995849609 | 7130.59997558594 | 6262.59997558594 | 6547.26997375488 | 7914.59997558594 | 7663.65997314453 | 7663.65997314453 | 7663.65997314453 | 9427.59997558594 | +200 cols |
| 13 | · | A0119 | Cultivo de otras plantas no perennes. | 13022843.5273002 | 13786296.1085391 | 12034316.2472715 | 12277476.0490766 | 12695427.2262955 | 11960240.4929237 | 11767397.7677028 | 11986336.5959682 | 11781267.3573421 | +200 cols |
| 14 | · | A0121 | Cultivo de uvas. | · | · | · | · | · | · | · | · | · | +200 cols |
| 15 | · | A0122 | Cultivo de frutas tropicales y subtropicales. | 9291570.87201291 | 9085266.38359356 | 9855384.55144596 | 10126327.4219961 | 10191911.981884 | 10000608.8464665 | 10798890.5989795 | 10798154.8922834 | 10825029.108943 | +200 cols |
| 16 | · | A0123 | Cultivo de cítricos. | 4608 | 4608 | 5714.30000305176 | 5714.30000305176 | 5763.98000335693 | 5944.30000305176 | 6232.62000274658 | 6146 | 6146 | +200 cols |
| 17 | · | A0124 | Cultivo de frutas con hueso y con pepa. | · | · | · | · | · | · | · | · | · | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 441 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 442 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 443 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 444 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 445 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s62"></a>
#### [F02.S62] 5_1_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC24` · Reales: `21` filas no vacías (última fila `24`), `211` cols · Escaneadas: `24` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 60 - MASA SALARIAL DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - POR SECTOR DE AFILIAC… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Privado | 543967029.641074 | 542165646.621573 | 550412800.667531 | 562437706.731639 | 559876874.79288 | 563126888.173088 | 573384704.040751 | 576808733.818689 | 581628561.652511 | 595953046.858559 | +199 cols |
| 8 | · | 2_Público | 237297012.345465 | 241876628.321605 | 244790652.135833 | 251133491.473699 | 254630626.530358 | 257497067.394915 | 260618170.571469 | 258646364.237135 | 265751937.986986 | 266415362.373205 | +199 cols |
| 9 | · | 3_Empleo doméstico | 8688473.72082376 | 8723044.68079805 | 8762935.57076931 | 8836391.31026888 | 8906041.8104229 | 9010136.04038906 | 9182723.170609 | 9439809.97102118 | 9885206.18043613 | 10160130.9514973 | +199 cols |
| 10 | · | 4_Seguro Social Campesino | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | 5_Semi contribuyente | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | 6_Voluntarios | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Total masa salarial | 789952515.707363 | 792765319.623976 | 803966388.374133 | 822407589.515607 | 823413543.133661 | 829634091.608392 | 843185597.782829 | 844894908.026846 | 857265705.819933 | 872528540.183261 | +199 cols |
| 15 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 21 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s63"></a>
#### [F02.S63] 5_1_4

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC21` · Reales: `18` filas no vacías (última fila `21`), `211` cols · Escaneadas: `21` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `Ninguna` |

<details><summary>Vista previa completa (18 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 61 - MASA SALARIAL DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS OCUPACIONALES Y DEL EMPLEADOR - POR CONDICIÓN DE TRAB… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Cuenta Propia | 3912829.14682245 | 4031219.12705088 | 4207942.67669487 | 4319402.81692553 | 4438081.04679728 | 4578184.66682434 | 4752720.85681581 | 4930975.15696764 | 5053282.51691723 | 5243002.07697678 | +199 cols |
| 8 | · | 2_Patronos | 6283286.85613966 | 6422829.2560606 | 6588656.34539318 | 6735460.00522375 | 6897414.22579575 | 7051368.07568502 | 7246284.86583138 | 7420694.67601442 | 7674176.60563564 | 7892351.74621439 | +199 cols |
| 9 | · | 3_Asalariados | 779756399.704401 | 782311271.240865 | 793169789.352045 | 811352726.693458 | 812078047.861068 | 818004538.865882 | 831186592.060182 | 832543238.193864 | 844538246.69738 | 859393186.36007 | +199 cols |
| 10 | · | Total masa salarial | 789952515.707363 | 792765319.623976 | 803966388.374133 | 822407589.515607 | 823413543.133661 | 829634091.608392 | 843185597.782829 | 844894908.026846 | 857265705.819933 | 872528540.183261 | +199 cols |
| 12 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | (3) La información sobre afiliaciones presentada en este cuadro, pued… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |  |
| 19 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |  |
| 20 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |  |
| 21 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |  |

</details>

<a id="f02-s64"></a>
#### [F02.S64] 5_1_5

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC20` · Reales: `17` filas no vacías (última fila `20`), `211` cols · Escaneadas: `20` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - PO…` (texto_anio); `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - PO…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa completa (17 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 62 - MASA SALARIAL DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - POR SEXO, 2009 - 2026 | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Hombre | 504099146.573664 | 505994056.69456 | 514142924.786373 | 524186456.607392 | 524677949.395018 | 527820890.539757 | 538916460.509058 | 539601107.75793 | 546197244.347234 | 556754577.706639 | +199 cols |
| 8 | · | 2_Mujer | 285853369.133699 | 286771262.929417 | 289823463.58776 | 298221132.908215 | 298735593.738643 | 301813201.068635 | 304269137.273771 | 305293800.268917 | 311068461.472699 | 315773962.476622 | +199 cols |
| 9 | · | Total masa salarial | 789952515.707363 | 792765319.623976 | 803966388.374133 | 822407589.515607 | 823413543.133661 | 829634091.608392 | 843185597.782829 | 844894908.026846 | 857265705.819933 | 872528540.183261 | +199 cols |
| 11 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |
| 14 | · | (2) Para el  Seguro Social Campesino (SSC) se presenta la información… | · | · | · | · | · | · | · | · | · | · |  |
| 15 | · | (3) La información sobre afiliaciones presentada en este cuadro, pued… | · | · | · | · | · | · | · | · | · | · |  |
| 16 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |  |
| 19 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |  |
| 20 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |  |

</details>

<a id="f02-s65"></a>
#### [F02.S65] 5_1_6

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD30` · Reales: `27` filas no vacías (última fila `30`), `212` cols · Escaneadas: `30` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 8 (en filas 1–15: `B6:C6`, `B7:B8`, `B9:B10`, `B11:B12`, `B13:B14`, `B15:B16`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SE…` (texto_anio); `B4`: `CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SE…` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD, YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 27 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 63 - MASA SALARIAL DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SEXO - POR GRUPO DE EDAD, 2009 -… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | genero | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 0_Menor a 15 años | 1_Hombre | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 0_Menor a 15 años | 2_Mujer | · | · | · | · | · | · | · | · | · |  |
| 9 | · | 1_Entre 15 y 24 años | 1_Hombre | 45875376.8136155 | 45726431.2266295 | 46088539.168721 | 46828608.5599136 | 46818999.2158572 | 46671185.1318047 | 47700174.7617902 | 48118300.7211607 | 48794697.8987859 | +200 cols |
| 10 | · | 1_Entre 15 y 24 años | 2_Mujer | 27035909.338427 | 26901296.1886764 | 26871354.0975246 | 27478110.0991206 | 27570298.4555197 | 27417848.4013009 | 27332210.0121749 | 27574585.2337382 | 28258362.2772394 | +200 cols |
| 11 | · | 2_Entre 25 y 34 años | 1_Hombre | 143699267.706579 | 143754428.0579 | 145682877.983508 | 148830915.823792 | 149074353.494617 | 150291201.142404 | 153228656.274536 | 154143010.534911 | 156164160.6454 | +200 cols |
| 12 | · | 2_Entre 25 y 34 años | 2_Mujer | 89016180.9786036 | 89393456.2355623 | 90577188.5149972 | 93021941.4442405 | 93517600.0128447 | 94313193.382889 | 95112873.035722 | 95407108.9779583 | 97644703.3021041 | +200 cols |
| 13 | · | 3_Entre 35 y 44 años | 1_Hombre | 134557938.540382 | 135137937.852994 | 137373648.671193 | 140474807.023855 | 139750312.497486 | 140492553.422163 | 143645351.088852 | 143713066.923589 | 145280005.47191 | +200 cols |
| 14 | · | 3_Entre 35 y 44 años | 2_Mujer | 76450834.8199783 | 76462562.8391414 | 77345314.681489 | 79926056.5819483 | 79634781.8309906 | 80540133.9945657 | 81315178.6275253 | 81336311.6370988 | 82767714.1981163 | +200 cols |
| 15 | · | 4_Entre 45 y 64 años | 1_Hombre | 164794320.704145 | 166107434.578806 | 169520714.013418 | 172323988.872709 | 173133210.968719 | 174242644.855688 | 177906479.715143 | 177258783.52589 | 179176636.049603 | +200 cols |
| 16 | · | 4_Entre 45 y 64 años | 2_Mujer | 88419496.434736 | 89040740.352069 | 90035702.2397132 | 92693359.529058 | 92813771.8064295 | 94266487.4748424 | 95155509.7022425 | 95603049.4747377 | 96946189.9895753 | +200 cols |
| 17 | · | 5_65 años y más | 1_Hombre | 15172242.8089433 | 15267824.97823 | 15477144.9495325 | 15728136.3271217 | 15901073.2183394 | 16123305.9876971 | 16435798.6687377 | 16367946.0523784 | 16781744.2815349 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 26 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 27 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 28 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 29 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 30 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s66"></a>
#### [F02.S66] 5_1_7

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HD30` · Reales: `27` filas no vacías (última fila `30`), `212` cols · Escaneadas: `30` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 8 (en filas 1–15: `B6:C6`, `B7:B8`, `B9:B10`, `B11:B12`, `B13:B14`, `B15:B16`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `D6`: `ene.-09` (mes); `E6`: `feb.-09` (mes); `F6`: `mar.-09` (mes); `G6`: `abr.-09` (mes); `H6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 27 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 64 - MASA SALARIAL DEL EMPLEO REGISTRADO | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | CARACTERÍSTICAS SOCIO-DEMOGRÁFICAS - SEXO - POR GRUPO DE EDAD - 18 A… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | genero | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | +200 cols |
| 7 | · | 0_Menor a 15 años | 1_Hombre | · | · | · | · | · | · | · | · | · |  |
| 8 | · | 0_Menor a 15 años | 2_Mujer | · | · | · | · | · | · | · | · | · |  |
| 9 | · | 1_Entre 15 y 17 años | 1_Hombre | 410837.899907112 | 443631.989888668 | 453023.659947872 | 447128.929853439 | 453927.919884682 | 457369.789720535 | 479130.839850903 | 477870.509952575 | 476453.699798107 | +200 cols |
| 10 | · | 1_Entre 15 y 17 años | 2_Mujer | 230357.27987051 | 237810.399919987 | 219726.999714375 | 225536.910037041 | 224189.670015812 | 216999.320000648 | 227951.659776688 | 236302.629716873 | 229979.969851494 | +200 cols |
| 11 | · | 2_Entre 18 y 29 años | 1_Hombre | 114119762.684342 | 113897790.109185 | 114884638.693306 | 116966599.257103 | 117169754.142472 | 117573495.759129 | 119750406.517068 | 120599923.215546 | 122289446.380972 | +200 cols |
| 12 | · | 2_Entre 18 y 29 años | 2_Mujer | 71127514.4627339 | 71072997.1515699 | 71556312.5036401 | 73268347.399938 | 73549519.7212139 | 73692048.913285 | 73832551.098332 | 74164075.6615762 | 76081880.2841955 | +200 cols |
| 13 | · | 3_Entre 30 y 44 años | 1_Hombre | 209601982.476327 | 210277375.03845 | 213807403.470168 | 218720603.220604 | 218019983.145603 | 219424074.147521 | 224344644.768259 | 224896584.454163 | 227472963.935326 | +200 cols |
| 14 | · | 3_Entre 30 y 44 años | 2_Mujer | 121145053.394405 | 121446507.71189 | 123017817.790656 | 126932223.815334 | 126948970.908125 | 128362127.54547 | 129699758.917314 | 129917627.557502 | 132358919.523413 | +200 cols |
| 15 | · | 4_Entre 45 y 64 años | 1_Hombre | 164794320.704145 | 166107434.578806 | 169520714.013418 | 172323988.872709 | 173133210.968719 | 174242644.855688 | 177906479.715143 | 177258783.52589 | 179176636.049603 | +200 cols |
| 16 | · | 4_Entre 45 y 64 años | 2_Mujer | 88419496.434736 | 89040740.352069 | 90035702.2397132 | 92693359.529058 | 92813771.8064295 | 94266487.4748424 | 95155509.7022425 | 95603049.4747377 | 96946189.9895753 | +200 cols |
| 17 | · | 5_65 años y más | 1_Hombre | 15172242.8089433 | 15267824.97823 | 15477144.9495325 | 15728136.3271217 | 15901073.2183394 | 16123305.9876971 | 16435798.6687377 | 16367946.0523784 | 16781744.2815349 | +200 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 26 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 27 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 28 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 29 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 30 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s67"></a>
#### [F02.S67] 6_1_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC25` · Reales: `22` filas no vacías (última fila `25`), `211` cols · Escaneadas: `25` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `NACIONALIDADES - TOTAL, 2009 - 2026` (texto_anio); `B4`: `NACIONALIDADES - TOTAL, 2009 - 2026` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 22 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 65 - EMPLEO REGISTRADO POR NACIONALIDAD | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | NACIONALIDADES - TOTAL, 2009 - 2026 | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Ecuatoriano | 1741046 | 1740465 | 1750608 | 1771375 | 1782492 | 1797849 | 1809367 | 1820864 | 1859622 | 1876007 | +199 cols |
| 8 | · | 2_Venezolano | 133 | 135 | 136 | 137 | 137 | 142 | 139 | 140 | 148 | 149 | +199 cols |
| 9 | · | 3_Otra nacionalidad | 8078 | 8141 | 8262 | 8365 | 8435 | 8520 | 8658 | 8704 | 8880 | 8994 | +199 cols |
| 10 | · | 4_No registrado | 4842 | 4794 | 4758 | 4844 | 4921 | 4991 | 5340 | 5388 | 5539 | 5615 | +199 cols |
| 11 | · | Total Empleo registrado | 1754099 | 1753535 | 1763764 | 1784721 | 1795985 | 1811502 | 1823504 | 1835096 | 1874189 | 1890765 | +199 cols |
| 12 | · | Z3_Semicontribuyente | · | · | · | · | · | · | · | · | · | · | +199 cols |
| 13 | · | Z4_Voluntario | 48577 | 48480 | 48305 | 48154 | 47939 | 47668 | 47710 | 47414 | 47128 | 46967 | +199 cols |
| 14 | · | Total afiliados IESS | 1802676 | 1802015 | 1812069 | 1832875 | 1843924 | 1859170 | 1871214 | 1882510 | 1921317 | 1937732 | +199 cols |
| 16 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 21 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 25 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s68"></a>
#### [F02.S68] 6_1_2

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC25` · Reales: `22` filas no vacías (última fila `25`), `211` cols · Escaneadas: `25` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (2 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `VENEZOLANOS - POR SECTOR, 2009 - 2026` (texto_anio); `B4`: `VENEZOLANOS - POR SECTOR, 2009 - 2026` (texto_anio) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 22 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 66 - EMPLEO REGISTRADO POR NACIONALIDAD | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | VENEZOLANOS - POR SECTOR, 2009 - 2026 | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Privado | 132 | 134 | 135 | 135 | 135 | 140 | 137 | 137 | 145 | 146 | +199 cols |
| 8 | · | 2_Público | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 2 | +199 cols |
| 9 | · | 3_Empleo doméstico | · | · | · | 1 | 1 | 1 | 1 | 1 | 1 | 1 | +199 cols |
| 10 | · | 4_Seguro Social Campesino | · | · | · | · | · | · | · | · | · | · | +199 cols |
| 11 | · | Total Empleo registrado | 133 | 135 | 136 | 137 | 137 | 142 | 139 | 140 | 148 | 149 | +199 cols |
| 12 | · | Z3_Semicontribuyente | · | · | · | · | · | · | · | · | · | · | +199 cols |
| 13 | · | Z4_Voluntario | · | · | · | · | · | · | · | · | · | · | +199 cols |
| 14 | · | Total afiliados IESS | 133 | 135 | 136 | 137 | 137 | 142 | 139 | 140 | 148 | 149 | +199 cols |
| 16 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 21 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 25 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s69"></a>
#### [F02.S69] 6_1_3

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:HC25` · Reales: `22` filas no vacías (última fila `25`), `211` cols · Escaneadas: `25` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 0 · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2009–2026` (3 años; faltantes 2010–2023: 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2023; 2024 presente: `no`) |
| Evidencia años | `B4`: `OTRAS NACIONALIDADES - POR SECTOR, 2009…` (texto_anio); `B4`: `OTRAS NACIONALIDADES - POR SECTOR, 2009…` (texto_anio); `CR13`: `2022` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `C6`: `ene.-09` (mes); `D6`: `feb.-09` (mes); `E6`: `mar.-09` (mes); `F6`: `abr.-09` (mes); `G6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`1/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `E13`: `201` (dpa_sin_cero) |
| Banderas | `YEARS_MISSING_2010_2023, YEAR_2024_MISSING, DPA_LEADING_ZERO_LOST` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 22 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 67 - EMPLEO REGISTRADO POR NACIONALIDAD | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | OTRAS NACIONALIDADES - POR SECTOR, 2009 - 2026 | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | sep.-09 | oct.-09 | +199 cols |
| 7 | · | 1_Privado | 7533 | 7589 | 7711 | 7812 | 7877 | 7971 | 8106 | 8150 | 8327 | 8440 | +199 cols |
| 8 | · | 2_Público | 287 | 287 | 287 | 288 | 288 | 291 | 295 | 294 | 289 | 286 | +199 cols |
| 9 | · | 3_Empleo doméstico | 213 | 218 | 217 | 218 | 223 | 224 | 223 | 225 | 229 | 233 | +199 cols |
| 10 | · | 4_Seguro Social Campesino | 45 | 47 | 47 | 47 | 47 | 34 | 34 | 35 | 35 | 35 | +199 cols |
| 11 | · | Total Empleo registrado | 8078 | 8141 | 8262 | 8365 | 8435 | 8520 | 8658 | 8704 | 8880 | 8994 | +199 cols |
| 12 | · | Z3_Semicontribuyente | · | · | · | · | · | · | · | · | · | · | +199 cols |
| 13 | · | Z4_Voluntario | 196 | 197 | 201 | 200 | 198 | 202 | 203 | 201 | 204 | 205 | +199 cols |
| 14 | · | Total afiliados IESS | 8274 | 8338 | 8463 | 8565 | 8633 | 8722 | 8861 | 8905 | 9084 | 9199 | +199 cols |
| 16 | · | Fuente: Registro Estadístico de Empleo en la Seguridad Social (REESS)… | · | · | · | · | · | · | · | · | · | · |  |
| 17 | · | Notas: | · | · | · | · | · | · | · | · | · | · |  |
| 18 | · | (1)  Los datos presentados en estos tabulados están sujetos a variaci… | · | · | · | · | · | · | · | · | · | · |  |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 21 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 22 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 23 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 24 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 25 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f02-s70"></a>
#### [F02.S70] 7_1_1

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `A1:GZ109` · Reales: `105` filas no vacías (última fila `109`), `208` cols · Escaneadas: `109` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 16 (en filas 1–15: `B6:D6`, `B7:B26`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | `MES_TEXTO_O_NUM`, `TRIMESTRE_ROMANO` · Cadencia/año: No observada |
| Evidencia periodicidad | `E6`: `ene.-09` (mes); `F6`: `feb.-09` (mes); `G6`: `mar.-09` (mes); `H6`: `abr.-09` (mes); `I6`: `may.-09` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`0/24`, Cantones(nombre)=`0`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | Ninguna |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 105 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | Índice | · | · | · | · | · | · | · | · | · | · | · |  |
| 3 | · | CUADRO N° 68 - ACTIVIDAD DE LA EMPRESA | · | · | · | · | · | · | · | · | · | · |  |
| 4 | · | AGREGACIONES ADICIONALES  - POR RAMA DE ACTIVIDAD ECONÓMICA CIIU 4.1… | · | · | · | · | · | · | · | · | · | · |  |
| 6 | · | Desagregaciones | ciiu4_1 | Descripción | ene.-09 | feb.-09 | mar.-09 | abr.-09 | may.-09 | jun.-09 | jul.-09 | ago.-09 | +196 cols |
| 7 | · | Activas | A | Agricultura, ganadería,  silvicultura y pesca. | 128105 | 127116 | 128203 | 128469 | 129459 | 131076 | 133839 | 136423 | +196 cols |
| 8 | · | Activas | B | Explotación de minas y canteras. | 15910 | 15875 | 16020 | 16522 | 16767 | 16824 | 16803 | 16933 | +196 cols |
| 9 | · | Activas | C | Industrias manufactureras. | 261019 | 260288 | 260511 | 261825 | 261300 | 264133 | 267926 | 270457 | +196 cols |
| 10 | · | Activas | D | Suministro de electricidad, gas, vapor y aire acondicionado. | 14401 | 14451 | 14537 | 14601 | 14842 | 14828 | 15062 | 15186 | +196 cols |
| 11 | · | Activas | E | Distribución de agua; alcantarillado, gestión de desechos y actividad… | 10881 | 10981 | 11134 | 11167 | 11236 | 11130 | 11129 | 10970 | +196 cols |
| 12 | · | Activas | F | Construcción. | 50599 | 50615 | 51867 | 52060 | 53094 | 54244 | 56092 | 56961 | +196 cols |
| 13 | · | Activas | G | Comercio al por mayor y al por menor; reparación de vehículos automot… | 278692 | 275895 | 277614 | 279054 | 278497 | 279994 | 283969 | 287160 | +196 cols |
| 14 | · | Activas | H | Transporte y almacenamiento. | 60917 | 61327 | 61450 | 62026 | 62217 | 62841 | 63589 | 64252 | +196 cols |
| 15 | · | Activas | I | Actividades de alojamiento y de servicio de comidas. | 49320 | 49271 | 49751 | 49947 | 50576 | 51356 | 52244 | 53163 | +196 cols |
| 16 | · | Activas | J | Información y comunicación. | 32009 | 32220 | 32454 | 32469 | 32523 | 32905 | 32999 | 33223 | +196 cols |
| 17 | · | Activas | K | Actividades financieras y de seguros. | 47582 | 47892 | 48044 | 47941 | 47712 | 47714 | 47942 | 47882 | +196 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 105 | · | (4) La ubicación geográfica corresponde al domicilio fiscal registrad… | · | · | · | · | · | · | · | · | · | · |
| 106 | · | (5) El empleo no clasificado CIIU incrementa en las desagregaciones a… | · | · | · | · | · | · | · | · | · | · |
| 107 | · | (6) En los tabulados que incluya la variable Condición de trabajo, se… | · | · | · | · | · | · | · | · | · | · |
| 108 | · | (7) En el cuadro N° 68 no se reprocesa, se actualiza el número de emp… | · | · | · | · | · | · | · | · | · | · |
| 109 | · | (8) El cuadro N° 68 el periodo 2025 está sujeto a modificación debido… | · | · | · | · | · | · | · | · | · | · |

</details>

<a id="f03"></a>
### [F03] Tabulado_cantonal_2010-2035_rev2024.xlsx

| Campo | Valor |
| --- | --- |
| Ruta relativa (POSIX) | `data/raw/variables_adicionales/Tabulado_cantonal_2010-2035_rev2024.xlsx` |
| Formato / Estado | `.xlsx` · `OK` |
| Tamaño comprimido | `0.43 MB` |
| XML descomprimido / `sharedStrings.xml` | `0.71 MB` / `0.01 MB` |
| Banderas de archivo | `Ninguna` |
| Pestañas | `25` |
| Tiempo de auditoría | `0.14 s` |
| Nota diagnóstica | 25 pestaña(s) inspeccionada(s). |

| # | ID | Pestaña | Visibilidad | Tipo | Dim. declarada | Filas no vacías × Max col | Combinadas | Fórmulas sin caché |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | [F03.S01](#f03-s01) | `Indice` | `visible` | `HOJA_CON_DATOS` | `D5:J19` | `14×10` | `3` | `0` |
| 2 | [F03.S02](#f03-s02) | `Azuay` | `visible` | `HOJA_CON_DATOS` | `B6:AB30` | `24×28` | `7` | `0` |
| 3 | [F03.S03](#f03-s03) | `Bolivar` | `visible` | `HOJA_CON_DATOS` | `B6:AB22` | `16×28` | `7` | `0` |
| 4 | [F03.S04](#f03-s04) | `Cañar` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `16×28` | `7` | `0` |
| 5 | [F03.S05](#f03-s05) | `Carchi` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `15×28` | `7` | `0` |
| 6 | [F03.S06](#f03-s06) | `Cotopaxi` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `16×28` | `7` | `0` |
| 7 | [F03.S07](#f03-s07) | `Chimborazo` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `19×28` | `7` | `0` |
| 8 | [F03.S08](#f03-s08) | `El Oro` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `23×28` | `7` | `0` |
| 9 | [F03.S09](#f03-s09) | `Esmeraldas` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `16×28` | `7` | `0` |
| 10 | [F03.S10](#f03-s10) | `Guayas` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `34×28` | `7` | `0` |
| 11 | [F03.S11](#f03-s11) | `Imbabura` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `15×28` | `7` | `0` |
| 12 | [F03.S12](#f03-s12) | `Loja` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `25×28` | `7` | `0` |
| 13 | [F03.S13](#f03-s13) | `Los Rios` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `22×28` | `7` | `0` |
| 14 | [F03.S14](#f03-s14) | `Manabí` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `31×28` | `7` | `0` |
| 15 | [F03.S15](#f03-s15) | `Morona` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `21×28` | `7` | `0` |
| 16 | [F03.S16](#f03-s16) | `Napo` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `14×28` | `7` | `0` |
| 17 | [F03.S17](#f03-s17) | `Pastaza` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `13×28` | `7` | `0` |
| 18 | [F03.S18](#f03-s18) | `Pichincha` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `17×28` | `7` | `0` |
| 19 | [F03.S19](#f03-s19) | `Tungurahua` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `18×28` | `7` | `0` |
| 20 | [F03.S20](#f03-s20) | `Zamora` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `18×28` | `7` | `0` |
| 21 | [F03.S21](#f03-s21) | `Galapagos` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `12×28` | `7` | `0` |
| 22 | [F03.S22](#f03-s22) | `Sucumbios` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `16×28` | `7` | `0` |
| 23 | [F03.S23](#f03-s23) | `Orellana` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `13×28` | `7` | `0` |
| 24 | [F03.S24](#f03-s24) | `Santo Domingo` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `11×28` | `7` | `0` |
| 25 | [F03.S25](#f03-s25) | `Santa Elena` | `visible` | `HOJA_CON_DATOS` | `B6:AB42` | `12×28` | `7` | `0` |

<a id="f03-s01"></a>
#### [F03.S01] Indice

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `D5:J19` · Reales: `14` filas no vacías (última fila `19`), `10` cols · Escaneadas: `19` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 3 (en filas 1–15: `D6:J6`, `D7:J7`, `D8:F19`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | Ninguno |
| Evidencia años | Ninguna |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`23/24`, Cantones(nombre)=`9`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `H8`: `Azuay` (provincia); `J8`: `Manabí` (provincia); `H9`: `Bolívar` (homonimo_prov_canton); `J9`: `Morona Santiago` (provincia); `H10`: `Cañar` (homonimo_prov_canton); `J10`: `Napo` (provincia); `H11`: `Carchi` (provincia); `J11`: `Pastaza` (homonimo_prov_canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON` |

<details><summary>Vista previa completa (14 filas no vacías, cols A..J)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | · | · | Contenido | · | · | · | · | · | · |
| 7 | · | · | · | Estimaciones y Proyecciones | · | · | · | · | · | · |
| 8 | · | · | · | Estimaciones y Proyecciones por provincia y cantón | · | · | 1.1 | Azuay | 1.13 | Manabí |
| 9 | · | · | · | · | · | · | 1.2 | Bolívar | 1.14 | Morona Santiago |
| 10 | · | · | · | · | · | · | 1.3 | Cañar | 1.15 | Napo |
| 11 | · | · | · | · | · | · | 1.4 | Carchi | 1.16 | Pastaza |
| 12 | · | · | · | · | · | · | 1.5 | Cotopaxi | 1.17 | Pichincha |
| 13 | · | · | · | · | · | · | 1.6 | Chimborazo | 1.18 | Tungurahua |
| 14 | · | · | · | · | · | · | 1.7 | El Oro | 1.19 | Zamora Chinchipe |
| 15 | · | · | · | · | · | · | 1.8 | Esmeraldas | 1.20 | Galápagos |
| 16 | · | · | · | · | · | · | 1.9 | Guayas | 1.21 | Sucumbíos |
| 17 | · | · | · | · | · | · | 1.10 | Imbabura | 1.22 | Orellana |
| 18 | · | · | · | · | · | · | 1.11 | Loja | 1.23 | Santo Domingo de Tsáchilas |
| 19 | · | · | · | · | · | · | 1.12 | Los Ríos | 1.24 | Santa Elena |

</details>

<a id="f03-s02"></a>
#### [F03.S02] Azuay

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB30` · Reales: `24` filas no vacías (última fila `30`), `28` cols · Escaneadas: `30` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`15`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Azuay` (provincia); `B16`: `Cuenca` (canton); `B17`: `Girón` (canton); `B18`: `Gualaceo` (canton); `B19`: `Nabón` (canton); `B20`: `Paute` (canton); `B21`: `Pucará` (canton); `B22`: `San Fernando` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 24 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.1 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Azuay | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Azuay | 713534 | 726056 | 738618 | 750773 | 762789 | 774638 | 785615 | 796212 | 808420 | 820239 | +16 cols |
| 16 | · | Cuenca | 508534 | 518981 | 529589 | 540036 | 550509 | 560977 | 570912 | 580647 | 591612 | 602324 | +16 cols |
| 17 | · | Girón | 12612 | 12700 | 12779 | 12843 | 12897 | 12941 | 12965 | 12979 | 13016 | 13046 | +16 cols |
| 18 | · | Gualaceo | 42994 | 43406 | 43803 | 44160 | 44494 | 44806 | 45058 | 45279 | 45583 | 45858 | +16 cols |
| 19 | · | Nabón | 15735 | 15813 | 15873 | 15908 | 15926 | 15929 | 15903 | 15864 | 15855 | 15837 | +16 cols |
| 20 | · | Paute | 25413 | 25716 | 26017 | 26299 | 26573 | 26838 | 27070 | 27285 | 27552 | 27801 | +16 cols |
| 21 | · | Pucará | 10099 | 10190 | 10270 | 10331 | 10378 | 10409 | 10418 | 10412 | 10418 | 10413 | +16 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 26 | · | Chordeleg | 12658 | 12741 | 12814 | 12871 | 12915 | 12950 | 12966 | 12970 | 12998 | 13018 | +16 cols |
| 27 | · | El Pan | 3031 | 3046 | 3056 | 3059 | 3057 | 3050 | 3035 | 3016 | 3003 | 2988 | +16 cols |
| 28 | · | Sevilla De Oro | 5687 | 5712 | 5720 | 5703 | 5664 | 5602 | 5516 | 5414 | 5316 | 5215 | +16 cols |
| 29 | · | Guachapala | 3385 | 3433 | 3478 | 3516 | 3551 | 3581 | 3604 | 3624 | 3652 | 3679 | +16 cols |
| 30 | · | Camilo Ponce Enríquez | 16380 | 16926 | 17514 | 18136 | 18794 | 19485 | 20185 | 20899 | 21669 | 22435 | +16 cols |

</details>

<a id="f03-s03"></a>
#### [F03.S03] Bolivar

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB22` · Reales: `16` filas no vacías (última fila `22`), `28` cols · Escaneadas: `22` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`8`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Bolívar` (homonimo_prov_canton); `B16`: `Guaranda` (canton); `B17`: `Chillanes` (canton); `B18`: `Chimbo` (canton); `B19`: `Echeandía` (canton); `B20`: `San Miguel` (canton); `B21`: `Caluma` (canton); `B22`: `Las Naves` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (16 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.2 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Bolívar | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Bolívar | 206027 | 207184 | 208221 | 209135 | 209857 | 210330 | 210502 | 210337 | 209822 | 209046 | +16 cols |
| 16 | · | Guaranda | 103174 | 103594 | 103955 | 104257 | 104467 | 104558 | 104506 | 104291 | 103908 | 103400 | +16 cols |
| 17 | · | Chillanes | 19400 | 19571 | 19733 | 19887 | 20026 | 20144 | 20234 | 20295 | 20322 | 20323 | +16 cols |
| 18 | · | Chimbo | 17157 | 17207 | 17240 | 17253 | 17240 | 17196 | 17116 | 16997 | 16839 | 16653 | +16 cols |
| 19 | · | Echeandía | 14269 | 14430 | 14588 | 14742 | 14886 | 15016 | 15126 | 15213 | 15277 | 15319 | +16 cols |
| 20 | · | San Miguel | 30357 | 30450 | 30514 | 30552 | 30554 | 30512 | 30425 | 30290 | 30106 | 29894 | +16 cols |
| 21 | · | Caluma | 15206 | 15377 | 15545 | 15707 | 15859 | 15996 | 16112 | 16203 | 16269 | 16313 | +16 cols |
| 22 | · | Las Naves | 6464 | 6555 | 6646 | 6737 | 6825 | 6908 | 6983 | 7048 | 7101 | 7144 | +16 cols |

</details>

<a id="f03-s04"></a>
#### [F03.S04] Cañar

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `16` filas no vacías (última fila `22`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`7`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Cañar` (homonimo_prov_canton); `B16`: `Azogues` (canton); `B17`: `Biblián` (canton); `B19`: `La Troncal` (canton); `B20`: `El Tambo` (canton); `B21`: `Déleg` (canton); `B22`: `Suscal` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (16 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.3 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Cañar | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Cañar | 228397 | 229942 | 231463 | 232919 | 234252 | 235419 | 236406 | 237181 | 237689 | 237967 | +16 cols |
| 16 | · | Azogues | 71284 | 71992 | 72714 | 73438 | 74143 | 74809 | 75425 | 75974 | 76429 | 76796 | +16 cols |
| 17 | · | Biblián | 21528 | 21473 | 21396 | 21291 | 21155 | 20991 | 20802 | 20589 | 20357 | 20111 | +16 cols |
| 18 | · | Cañar | 59989 | 59824 | 59588 | 59272 | 58871 | 58384 | 57823 | 57199 | 56518 | 55809 | +16 cols |
| 19 | · | La Troncal | 54551 | 55544 | 56598 | 57702 | 58834 | 59972 | 61097 | 62186 | 63203 | 64142 | +16 cols |
| 20 | · | El Tambo | 9654 | 9696 | 9738 | 9777 | 9809 | 9833 | 9849 | 9855 | 9850 | 9833 | +16 cols |
| 21 | · | Déleg | 6227 | 6257 | 6285 | 6312 | 6336 | 6354 | 6369 | 6376 | 6375 | 6368 | +16 cols |
| 22 | · | Suscal | 5164 | 5156 | 5144 | 5127 | 5104 | 5076 | 5041 | 5002 | 4957 | 4908 | +16 cols |

</details>

<a id="f03-s05"></a>
#### [F03.S05] Carchi

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `15` filas no vacías (última fila `21`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`2/24`, Cantones(nombre)=`6`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Carchi` (provincia); `B16`: `Tulcán` (canton); `B17`: `Bolívar` (homonimo_prov_canton); `B18`: `Espejo` (canton); `B19`: `Mira` (canton); `B20`: `Montúfar` (canton); `B21`: `San Pedro De Huaca` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (15 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.4 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Carchi | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Carchi | 171394 | 171128 | 171217 | 171853 | 173227 | 175302 | 177819 | 180357 | 182430 | 183616 | +16 cols |
| 16 | · | Tulcán | 90250 | 90260 | 90455 | 90935 | 91805 | 93044 | 94516 | 95999 | 97232 | 97989 | +16 cols |
| 17 | · | Bolívar | 14502 | 14578 | 14684 | 14838 | 15055 | 15335 | 15656 | 15978 | 16260 | 16463 | +16 cols |
| 18 | · | Espejo | 14210 | 14188 | 14194 | 14245 | 14357 | 14525 | 14729 | 14935 | 15101 | 15192 | +16 cols |
| 19 | · | Mira | 12945 | 12872 | 12829 | 12831 | 12889 | 13003 | 13152 | 13303 | 13423 | 13479 | +16 cols |
| 20 | · | Montúfar | 31544 | 31324 | 31169 | 31110 | 31185 | 31384 | 31659 | 31937 | 32131 | 32172 | +16 cols |
| 21 | · | San Pedro De Huaca | 7943 | 7906 | 7886 | 7894 | 7936 | 8011 | 8107 | 8205 | 8283 | 8321 | +16 cols |

</details>

<a id="f03-s06"></a>
#### [F03.S06] Cotopaxi

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `16` filas no vacías (última fila `22`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`7`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Cotopaxi` (provincia); `B16`: `Latacunga` (canton); `B17`: `La Maná` (canton); `B18`: `Pangua` (canton); `B19`: `Pujilí` (canton); `B20`: `Salcedo` (canton); `B21`: `Saquisilí` (canton); `B22`: `Sigchos` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (16 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.5 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Cotopaxi | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Cotopaxi | 413190 | 418810 | 424778 | 431025 | 437423 | 443863 | 450184 | 456171 | 461715 | 466924 | +16 cols |
| 16 | · | Latacunga | 171689 | 175605 | 179769 | 184139 | 188645 | 193219 | 197771 | 202183 | 206381 | 210394 | +16 cols |
| 17 | · | La Maná | 42689 | 43689 | 44753 | 45873 | 47029 | 48207 | 49380 | 50520 | 51609 | 52650 | +16 cols |
| 18 | · | Pangua | 22445 | 22364 | 22276 | 22194 | 22129 | 22090 | 22080 | 22093 | 22123 | 22174 | +16 cols |
| 19 | · | Pujilí | 70173 | 70102 | 70064 | 70051 | 70046 | 70034 | 69996 | 69904 | 69750 | 69557 | +16 cols |
| 20 | · | Salcedo | 58491 | 59394 | 60350 | 61343 | 62352 | 63358 | 64333 | 65244 | 66072 | 66832 | +16 cols |
| 21 | · | Saquisilí | 25335 | 25341 | 25355 | 25375 | 25393 | 25404 | 25402 | 25376 | 25326 | 25259 | +16 cols |
| 22 | · | Sigchos | 22368 | 22315 | 22211 | 22050 | 21829 | 21551 | 21222 | 20851 | 20454 | 20058 | +16 cols |

</details>

<a id="f03-s07"></a>
#### [F03.S07] Chimborazo

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `19` filas no vacías (última fila `25`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`10`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Chimborazo` (provincia); `B16`: `Riobamba` (canton); `B17`: `Alausí` (canton); `B18`: `Colta` (canton); `B19`: `Chambo` (canton); `B20`: `Chunchi` (canton); `B21`: `Guamote` (canton); `B22`: `Guano` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (19 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.6 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Chimborazo | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Chimborazo | 476054 | 479597 | 483513 | 487594 | 491540 | 495036 | 497820 | 499658 | 500340 | 499939 | +16 cols |
| 16 | · | Riobamba | 234916 | 238325 | 242141 | 246270 | 250555 | 254810 | 258852 | 262489 | 265530 | 267926 | +16 cols |
| 17 | · | Alausí | 45931 | 45778 | 45613 | 45416 | 45162 | 44826 | 44393 | 43855 | 43205 | 42469 | +16 cols |
| 18 | · | Colta | 45715 | 45175 | 44519 | 43722 | 42764 | 41644 | 40381 | 39013 | 37586 | 36163 | +16 cols |
| 19 | · | Chambo | 12073 | 12237 | 12421 | 12619 | 12825 | 13028 | 13219 | 13389 | 13529 | 13637 | +16 cols |
| 20 | · | Chunchi | 13478 | 13430 | 13375 | 13308 | 13220 | 13103 | 12954 | 12768 | 12544 | 12291 | +16 cols |
| 21 | · | Guamote | 48007 | 47758 | 47458 | 47077 | 46583 | 45952 | 45173 | 44248 | 43194 | 42051 | +16 cols |
| 22 | · | Guano | 43532 | 44110 | 44756 | 45454 | 46176 | 46888 | 47556 | 48149 | 48631 | 48997 | +16 cols |
| 23 | · | Pallatanga | 11965 | 12033 | 12116 | 12209 | 12304 | 12393 | 12469 | 12522 | 12546 | 12540 | +16 cols |
| 24 | · | Penipe | 6960 | 6990 | 7028 | 7073 | 7118 | 7160 | 7193 | 7214 | 7217 | 7203 | +16 cols |
| 25 | · | Cumandá | 13477 | 13761 | 14086 | 14446 | 14833 | 15232 | 15630 | 16011 | 16358 | 16662 | +16 cols |

</details>

<a id="f03-s08"></a>
#### [F03.S08] El Oro

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `23` filas no vacías (última fila `29`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`14`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `El Oro` (provincia); `B16`: `Machala` (canton); `B17`: `Arenillas` (canton); `B18`: `Atahualpa` (canton); `B19`: `Balsas` (canton); `B20`: `Chilla` (canton); `B21`: `El Guabo` (canton); `B22`: `Huaquillas` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 23 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.7 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | El Oro | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | El Oro | 623388 | 634041 | 645847 | 658347 | 670987 | 683445 | 695673 | 707579 | 718677 | 728281 | +16 cols |
| 16 | · | Machala | 254805 | 260058 | 265834 | 271946 | 278166 | 284355 | 290490 | 296526 | 302252 | 307370 | +16 cols |
| 17 | · | Arenillas | 27341 | 27862 | 28438 | 29047 | 29665 | 30279 | 30884 | 31476 | 32034 | 32526 | +16 cols |
| 18 | · | Atahualpa | 6041 | 6087 | 6138 | 6193 | 6243 | 6288 | 6328 | 6364 | 6390 | 6402 | +16 cols |
| 19 | · | Balsas | 7351 | 7438 | 7537 | 7641 | 7746 | 7847 | 7944 | 8034 | 8115 | 8177 | +16 cols |
| 20 | · | Chilla | 2591 | 2590 | 2588 | 2583 | 2572 | 2555 | 2533 | 2510 | 2482 | 2452 | +16 cols |
| 21 | · | El Guabo | 51338 | 52316 | 53393 | 54534 | 55692 | 56840 | 57973 | 59083 | 60128 | 61049 | +16 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 25 | · | Piñas | 26627 | 26976 | 27369 | 27787 | 28207 | 28614 | 29007 | 29383 | 29720 | 29993 | +16 cols |
| 26 | · | Portovelo | 12719 | 12860 | 13022 | 13195 | 13365 | 13530 | 13685 | 13831 | 13960 | 14056 | +16 cols |
| 27 | · | Santa Rosa | 72980 | 74040 | 75231 | 76499 | 77781 | 79037 | 80264 | 81449 | 82537 | 83449 | +16 cols |
| 28 | · | Zaruma | 25418 | 25548 | 25695 | 25840 | 25965 | 26059 | 26126 | 26168 | 26172 | 26122 | +16 cols |
| 29 | · | Las Lajas | 4972 | 5053 | 5143 | 5239 | 5335 | 5430 | 5523 | 5613 | 5697 | 5769 | +16 cols |

</details>

<a id="f03-s09"></a>
#### [F03.S09] Esmeraldas

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `16` filas no vacías (última fila `22`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`7`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Esmeraldas` (homonimo_prov_canton); `B17`: `Eloy Alfaro` (canton); `B18`: `Muisne` (canton); `B19`: `Quinindé` (canton); `B20`: `San Lorenzo` (canton); `B21`: `Atacames` (canton); `B22`: `Rioverde` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (16 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.8 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Esmeraldas | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Esmeraldas | 534870 | 541579 | 548360 | 555119 | 561698 | 567967 | 573816 | 579132 | 583774 | 587721 | +16 cols |
| 16 | · | Esmeraldas | 209362 | 211720 | 214096 | 216453 | 218730 | 220877 | 222851 | 224610 | 226101 | 227318 | +16 cols |
| 17 | · | Eloy Alfaro | 44392 | 45058 | 45733 | 46408 | 47071 | 47709 | 48316 | 48879 | 49386 | 49835 | +16 cols |
| 18 | · | Muisne | 31066 | 31672 | 32292 | 32924 | 33553 | 34174 | 34776 | 35353 | 35893 | 36391 | +16 cols |
| 19 | · | Quinindé | 129821 | 130705 | 131571 | 132397 | 133151 | 133804 | 134335 | 134725 | 134947 | 135005 | +16 cols |
| 20 | · | San Lorenzo | 44108 | 44980 | 45877 | 46789 | 47701 | 48600 | 49476 | 50314 | 51099 | 51826 | +16 cols |
| 21 | · | Atacames | 46315 | 47106 | 47911 | 48721 | 49522 | 50303 | 51051 | 51756 | 52406 | 52995 | +16 cols |
| 22 | · | Rioverde | 29806 | 30338 | 30880 | 31427 | 31970 | 32500 | 33011 | 33495 | 33942 | 34351 | +16 cols |

</details>

<a id="f03-s10"></a>
#### [F03.S10] Guayas

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `34` filas no vacías (última fila `40`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`21`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Guayas` (provincia); `B16`: `Guayaquil` (canton); `B18`: `Balao` (canton); `B19`: `Balzar` (canton); `B20`: `Colimes` (canton); `B21`: `Daule` (canton); `B22`: `Durán` (canton); `B24`: `El Triunfo` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 34 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.9 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Guayas | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Guayas | 3757390 | 3838066 | 3919413 | 3999190 | 4078939 | 4158440 | 4235294 | 4315276 | 4410700 | 4509756 | +16 cols |
| 16 | · | Guayaquil | 2417957 | 2466082 | 2514005 | 2560232 | 2605723 | 2650353 | 2692662 | 2736445 | 2789639 | 2844903 | +16 cols |
| 17 | · | Alfredo Baquerizo Moreno (Juján) | 25729 | 25983 | 26202 | 26372 | 26507 | 26608 | 26670 | 26734 | 26882 | 27048 | +16 cols |
| 18 | · | Balao | 20450 | 21003 | 21565 | 22119 | 22675 | 23232 | 23774 | 24337 | 24991 | 25670 | +16 cols |
| 19 | · | Balzar | 57317 | 58057 | 58749 | 59365 | 59930 | 60444 | 60881 | 61334 | 61983 | 62668 | +16 cols |
| 20 | · | Colimes | 24053 | 24437 | 24814 | 25166 | 25504 | 25829 | 26127 | 26435 | 26829 | 27240 | +16 cols |
| 21 | · | Daule | 120797 | 126458 | 132897 | 140123 | 148226 | 157180 | 166795 | 177124 | 188479 | 200147 | +16 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 36 | · | Coronel Marcelino Maridueña | 12526 | 12716 | 12901 | 13071 | 13234 | 13389 | 13529 | 13673 | 13862 | 14059 | +16 cols |
| 37 | · | Lomas De Sargentillo | 19325 | 19754 | 20184 | 20602 | 21016 | 21425 | 21817 | 22223 | 22707 | 23211 | +16 cols |
| 38 | · | Nobol | 20806 | 21277 | 21748 | 22208 | 22664 | 23115 | 23548 | 23996 | 24530 | 25084 | +16 cols |
| 39 | · | General Antonio Elizalde | 11397 | 11570 | 11737 | 11892 | 12040 | 12180 | 12307 | 12438 | 12610 | 12789 | +16 cols |
| 40 | · | Isidro Ayora | 10970 | 11304 | 11647 | 11991 | 12339 | 12691 | 13039 | 13401 | 13814 | 14244 | +16 cols |

</details>

<a id="f03-s11"></a>
#### [F03.S11] Imbabura

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `15` filas no vacías (última fila `21`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`6`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Imbabura` (provincia); `B16`: `Ibarra` (canton); `B17`: `Antonio Ante` (canton); `B18`: `Cotacachi` (canton); `B19`: `Otavalo` (canton); `B20`: `Pimampiro` (canton); `B21`: `San Miguel De Urcuquí` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (15 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.10 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Imbabura | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Imbabura | 420326 | 426549 | 432916 | 439391 | 445695 | 451794 | 457639 | 463284 | 468835 | 474152 | +16 cols |
| 16 | · | Ibarra | 187250 | 190527 | 193891 | 197325 | 200703 | 204007 | 207213 | 210342 | 213440 | 216440 | +16 cols |
| 17 | · | Antonio Ante | 44073 | 44971 | 45898 | 46850 | 47795 | 48731 | 49648 | 50552 | 51451 | 52331 | +16 cols |
| 18 | · | Cotacachi | 46686 | 47459 | 48253 | 49062 | 49856 | 50629 | 51377 | 52105 | 52824 | 53517 | +16 cols |
| 19 | · | Otavalo | 112055 | 113055 | 114062 | 115069 | 116003 | 116859 | 117626 | 118323 | 118980 | 119565 | +16 cols |
| 20 | · | Pimampiro | 13827 | 13909 | 13986 | 14059 | 14120 | 14168 | 14203 | 14228 | 14249 | 14261 | +16 cols |
| 21 | · | San Miguel De Urcuquí | 16435 | 16628 | 16826 | 17026 | 17218 | 17400 | 17572 | 17734 | 17891 | 18038 | +16 cols |

</details>

<a id="f03-s12"></a>
#### [F03.S12] Loja

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `25` filas no vacías (última fila `31`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`16`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Loja` (homonimo_prov_canton); `B17`: `Calvas` (canton); `B18`: `Catamayo` (canton); `B19`: `Celica` (canton); `B20`: `Chaguarpamba` (canton); `B21`: `Espíndola` (canton); `B22`: `Gonzanamá` (canton); `B23`: `Macará` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 25 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.11 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Loja | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Loja | 479779 | 483442 | 486872 | 489889 | 492523 | 494669 | 496260 | 497317 | 497863 | 497948 | +16 cols |
| 16 | · | Loja | 230305 | 233248 | 236180 | 239005 | 241718 | 244243 | 246520 | 248526 | 250245 | 251676 | +16 cols |
| 17 | · | Calvas | 30482 | 30422 | 30314 | 30145 | 29923 | 29647 | 29321 | 28958 | 28570 | 28171 | +16 cols |
| 18 | · | Catamayo | 31771 | 32221 | 32672 | 33112 | 33539 | 33942 | 34312 | 34646 | 34940 | 35193 | +16 cols |
| 19 | · | Celica | 14997 | 15052 | 15103 | 15143 | 15173 | 15189 | 15187 | 15167 | 15129 | 15075 | +16 cols |
| 20 | · | Chaguarpamba | 7369 | 7379 | 7382 | 7378 | 7366 | 7346 | 7316 | 7277 | 7230 | 7176 | +16 cols |
| 21 | · | Espíndola | 16399 | 16370 | 16318 | 16234 | 16122 | 15982 | 15816 | 15630 | 15430 | 15223 | +16 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 27 | · | Sozoranga | 7714 | 7709 | 7696 | 7671 | 7636 | 7590 | 7532 | 7465 | 7391 | 7311 | +16 cols |
| 28 | · | Zapotillo | 12631 | 12854 | 13082 | 13312 | 13540 | 13763 | 13976 | 14175 | 14358 | 14524 | +16 cols |
| 29 | · | Pindal | 8989 | 9150 | 9318 | 9485 | 9654 | 9818 | 9975 | 10124 | 10260 | 10385 | +16 cols |
| 30 | · | Quilanga | 4653 | 4640 | 4617 | 4584 | 4541 | 4489 | 4428 | 4362 | 4293 | 4222 | +16 cols |
| 31 | · | Olmedo | 5158 | 5135 | 5098 | 5045 | 4977 | 4896 | 4804 | 4705 | 4605 | 4508 | +16 cols |

</details>

<a id="f03-s13"></a>
#### [F03.S13] Los Rios

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `22` filas no vacías (última fila `28`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`13`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Los Ríos` (provincia); `B16`: `Babahoyo` (canton); `B17`: `Baba` (canton); `B18`: `Montalvo` (canton); `B19`: `Puebloviejo` (canton); `B20`: `Quevedo` (canton); `B21`: `Urdaneta` (canton); `B22`: `Ventanas` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 22 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.12 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Los Ríos | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Los Ríos | 790954 | 805905 | 821167 | 836329 | 851841 | 867790 | 883393 | 899364 | 917992 | 936316 | +16 cols |
| 16 | · | Babahoyo | 156980 | 159920 | 162921 | 165901 | 168950 | 172085 | 175149 | 178286 | 181947 | 185546 | +16 cols |
| 17 | · | Baba | 40051 | 40748 | 41459 | 42162 | 42880 | 43618 | 44337 | 45071 | 45936 | 46783 | +16 cols |
| 18 | · | Montalvo | 24269 | 24753 | 25247 | 25740 | 26245 | 26764 | 27273 | 27794 | 28399 | 28996 | +16 cols |
| 19 | · | Puebloviejo | 36999 | 37702 | 38420 | 39134 | 39864 | 40614 | 41348 | 42100 | 42976 | 43838 | +16 cols |
| 20 | · | Quevedo | 176589 | 180397 | 184295 | 188192 | 192188 | 196303 | 200360 | 204518 | 209302 | 214036 | +16 cols |
| 21 | · | Urdaneta | 29841 | 30326 | 30821 | 31307 | 31803 | 32313 | 32806 | 33311 | 33909 | 34493 | +16 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 24 | · | Palenque | 22581 | 22897 | 23218 | 23530 | 23846 | 24170 | 24479 | 24794 | 25178 | 25548 | +16 cols |
| 25 | · | Buena Fe | 64811 | 66226 | 67675 | 69124 | 70610 | 72141 | 73651 | 75200 | 76979 | 78741 | +16 cols |
| 26 | · | Valencia | 42988 | 43971 | 44979 | 45990 | 47029 | 48100 | 49159 | 50246 | 51489 | 52723 | +16 cols |
| 27 | · | Mocache | 38874 | 39396 | 39923 | 40432 | 40948 | 41474 | 41975 | 42484 | 43110 | 43714 | +16 cols |
| 28 | · | Quinsaloma | 16382 | 16713 | 17050 | 17387 | 17732 | 18087 | 18435 | 18792 | 19205 | 19612 | +16 cols |

</details>

<a id="f03-s14"></a>
#### [F03.S14] Manabí

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `31` filas no vacías (última fila `37`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `B31`: `24 De Mayo` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`3/24`, Cantones(nombre)=`22`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Manabí` (provincia); `B16`: `Portoviejo` (canton); `B17`: `Bolívar` (homonimo_prov_canton); `B18`: `Chone` (canton); `B19`: `El Carmen` (canton); `B20`: `Flavio Alfaro` (canton); `B21`: `Jipijapa` (canton); `B22`: `Junín` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, MULTI_PROVINCE_CANTON` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 31 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.13 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Manabí | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Manabí | 1407769 | 1430513 | 1454264 | 1478110 | 1502715 | 1527909 | 1552094 | 1576190 | 1604308 | 1633131 | +16 cols |
| 16 | · | Portoviejo | 284151 | 288771 | 293576 | 298379 | 303314 | 308347 | 313158 | 317935 | 323513 | 329229 | +16 cols |
| 17 | · | Bolívar | 40728 | 41194 | 41675 | 42148 | 42630 | 43116 | 43564 | 44001 | 44542 | 45094 | +16 cols |
| 18 | · | Chone | 129058 | 130077 | 131102 | 132051 | 132990 | 133913 | 134688 | 135410 | 136441 | 137508 | +16 cols |
| 19 | · | El Carmen | 110225 | 111940 | 113723 | 115503 | 117333 | 119196 | 120971 | 122731 | 124798 | 126913 | +16 cols |
| 20 | · | Flavio Alfaro | 25821 | 26119 | 26429 | 26733 | 27042 | 27356 | 27645 | 27926 | 28274 | 28630 | +16 cols |
| 21 | · | Jipijapa | 73136 | 73974 | 74840 | 75689 | 76556 | 77432 | 78238 | 79024 | 79996 | 80992 | +16 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 33 | · | Olmedo | 10208 | 10276 | 10343 | 10403 | 10460 | 10515 | 10557 | 10595 | 10656 | 10721 | +16 cols |
| 34 | · | Puerto López | 20262 | 20784 | 21334 | 21899 | 22490 | 23100 | 23706 | 24319 | 25003 | 25704 | +16 cols |
| 35 | · | Jama | 23430 | 23370 | 23243 | 23031 | 22742 | 22381 | 21935 | 21435 | 20956 | 20471 | +16 cols |
| 36 | · | Jaramijó | 18284 | 18980 | 19773 | 20656 | 21640 | 22720 | 23858 | 25052 | 26344 | 27661 | +16 cols |
| 37 | · | San Vicente | 21980 | 22329 | 22692 | 23054 | 23427 | 23806 | 24169 | 24528 | 24949 | 25380 | +16 cols |

</details>

<a id="f03-s15"></a>
#### [F03.S15] Morona

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `21` filas no vacías (última fila `27`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`12`, Códigos DPA cantón=`1/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Morona Santiago` (provincia); `B16`: `Morona` (canton); `B17`: `Gualaquiza` (canton); `B18`: `Limón Indanza` (canton); `B19`: `Palora` (canton); `B20`: `Santiago` (canton); `B21`: `Sucúa` (canton); `B22`: `Huamboya` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa: primeras 15 y últimas 5 de 21 filas no vacías (cols A..L)</summary>

**Primeras 15 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.14 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Morona Santiago | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Morona Santiago | 154863 | 158445 | 162242 | 166198 | 170152 | 174078 | 177950 | 181784 | 185624 | 189402 | +16 cols |
| 16 | · | Morona | 42683 | 43792 | 44964 | 46183 | 47405 | 48621 | 49825 | 51020 | 52220 | 53405 | +16 cols |
| 17 | · | Gualaquiza | 17958 | 18337 | 18738 | 19155 | 19567 | 19974 | 20370 | 20758 | 21144 | 21521 | +16 cols |
| 18 | · | Limón Indanza | 10407 | 10471 | 10528 | 10574 | 10601 | 10605 | 10591 | 10562 | 10522 | 10473 | +16 cols |
| 19 | · | Palora | 7011 | 7307 | 7639 | 8004 | 8395 | 8811 | 9246 | 9696 | 10159 | 10623 | +16 cols |
| 20 | · | Santiago | 9653 | 9728 | 9800 | 9868 | 9920 | 9959 | 9984 | 10000 | 10010 | 10015 | +16 cols |
| 21 | · | Sucúa | 19465 | 19850 | 20257 | 20678 | 21095 | 21502 | 21896 | 22282 | 22664 | 23033 | +16 cols |

**Últimas 5 filas no vacías**

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 23 | · | San Juan Bosco | 4095 | 4143 | 4192 | 4239 | 4282 | 4318 | 4350 | 4377 | 4404 | 4428 | +16 cols |
| 24 | · | Taisha | 19257 | 19915 | 20623 | 21372 | 22142 | 22928 | 23724 | 24529 | 25345 | 26163 | +16 cols |
| 25 | · | Logroño | 6231 | 6357 | 6489 | 6627 | 6763 | 6896 | 7025 | 7152 | 7278 | 7400 | +16 cols |
| 26 | · | Pablo Sexto | 1802 | 1843 | 1886 | 1932 | 1976 | 2021 | 2065 | 2108 | 2151 | 2193 | +16 cols |
| 27 | · | Tiwintza | 7497 | 7688 | 7891 | 8101 | 8312 | 8521 | 8728 | 8933 | 9139 | 9342 | +16 cols |

</details>

<a id="f03-s16"></a>
#### [F03.S16] Napo

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `14` filas no vacías (última fila `20`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | `MES_TEXTO_O_NUM` · Cadencia/año: No observada |
| Evidencia periodicidad | `B20`: `Carlos Julio Arosemena Tola` (mes) |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`5`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Napo` (provincia); `B16`: `Tena` (canton); `B17`: `Archidona` (canton); `B18`: `El Chaco` (canton); `B19`: `Quijos` (canton); `B20`: `Carlos Julio Arosemena Tola` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (14 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.15 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Napo | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Napo | 107920 | 110129 | 112423 | 114834 | 117286 | 119718 | 122096 | 124453 | 126836 | 129165 | +16 cols |
| 16 | · | Tena | 63467 | 64974 | 66544 | 68196 | 69884 | 71571 | 73237 | 74900 | 76587 | 78249 | +16 cols |
| 17 | · | Archidona | 26481 | 26930 | 27394 | 27883 | 28379 | 28866 | 29335 | 29794 | 30256 | 30701 | +16 cols |
| 18 | · | El Chaco | 8077 | 8194 | 8316 | 8443 | 8569 | 8693 | 8810 | 8924 | 9037 | 9144 | +16 cols |
| 19 | · | Quijos | 6112 | 6173 | 6232 | 6293 | 6351 | 6402 | 6447 | 6487 | 6527 | 6563 | +16 cols |
| 20 | · | Carlos Julio Arosemena Tola | 3783 | 3858 | 3937 | 4019 | 4103 | 4186 | 4267 | 4348 | 4429 | 4508 | +16 cols |

</details>

<a id="f03-s17"></a>
#### [F03.S17] Pastaza

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `13` filas no vacías (última fila `19`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`4`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Pastaza` (homonimo_prov_canton); `B17`: `Mera` (canton); `B18`: `Santa Clara` (canton); `B19`: `Arajuno` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (13 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.16 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Pastaza | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Pastaza | 84980 | 87631 | 90291 | 92987 | 95685 | 98370 | 101047 | 103642 | 105998 | 108179 | +16 cols |
| 16 | · | Pastaza | 62819 | 64780 | 66747 | 68741 | 70735 | 72719 | 74696 | 76613 | 78353 | 79963 | +16 cols |
| 17 | · | Mera | 11609 | 11945 | 12280 | 12617 | 12954 | 13287 | 13617 | 13934 | 14217 | 14476 | +16 cols |
| 18 | · | Santa Clara | 3716 | 3806 | 3895 | 3983 | 4068 | 4151 | 4232 | 4308 | 4372 | 4428 | +16 cols |
| 19 | · | Arajuno | 6836 | 7100 | 7369 | 7646 | 7928 | 8213 | 8502 | 8787 | 9056 | 9312 | +16 cols |

</details>

<a id="f03-s18"></a>
#### [F03.S18] Pichincha

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `17` filas no vacías (última fila `23`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`8`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Pichincha` (homonimo_prov_canton); `B17`: `Cayambe` (canton); `B18`: `Mejía` (canton); `B19`: `Pedro Moncayo` (canton); `B20`: `Rumiñahui` (canton); `B21`: `San Miguel De Los Bancos` (canton); `B22`: `Pedro Vicente Maldonado` (canton); `B23`: `Puerto Quito` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (17 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.17 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Pichincha | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Pichincha | 2637329 | 2697956 | 2757228 | 2814805 | 2872795 | 2931254 | 2987359 | 3043523 | 3107396 | 3170064 | +16 cols |
| 16 | · | Distrito Metropolitano De Quito | 2292804 | 2345150 | 2396342 | 2446079 | 2496183 | 2546687 | 2595123 | 2643569 | 2698654 | 2752623 | +16 cols |
| 17 | · | Cayambe | 89248 | 91401 | 93515 | 95578 | 97660 | 99763 | 101789 | 103821 | 106119 | 108378 | +16 cols |
| 18 | · | Mejía | 82185 | 84386 | 86564 | 88706 | 90879 | 93082 | 95226 | 97385 | 99804 | 102197 | +16 cols |
| 19 | · | Pedro Moncayo | 33210 | 34091 | 34961 | 35817 | 36685 | 37565 | 38420 | 39281 | 40245 | 41200 | +16 cols |
| 20 | · | Rumiñahui | 87960 | 90231 | 92471 | 94668 | 96891 | 99143 | 101326 | 103521 | 105989 | 108424 | +16 cols |
| 21 | · | San Miguel De Los Bancos | 18098 | 18015 | 17848 | 17601 | 17303 | 16970 | 16609 | 16253 | 15961 | 15701 | +16 cols |
| 22 | · | Pedro Vicente Maldonado | 13423 | 13724 | 14018 | 14303 | 14589 | 14879 | 15155 | 15432 | 15747 | 16054 | +16 cols |
| 23 | · | Puerto Quito | 20401 | 20958 | 21509 | 22053 | 22605 | 23165 | 23711 | 24261 | 24877 | 25487 | +16 cols |

</details>

<a id="f03-s19"></a>
#### [F03.S19] Tungurahua

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `18` filas no vacías (última fila `24`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`9`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Tungurahua` (provincia); `B16`: `Ambato` (canton); `B17`: `Baños De Agua Santa` (canton); `B18`: `Cevallos` (canton); `B19`: `Mocha` (canton); `B20`: `Patate` (canton); `B21`: `Quero` (canton); `B22`: `San Pedro De Pelileo` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (18 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.18 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Tungurahua | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Tungurahua | 513731 | 520490 | 527377 | 534101 | 540609 | 546729 | 552241 | 557286 | 562196 | 566737 | +16 cols |
| 16 | · | Ambato | 336431 | 340981 | 345619 | 350154 | 354552 | 358697 | 362447 | 365891 | 369248 | 372363 | +16 cols |
| 17 | · | Baños De Agua Santa | 19988 | 20262 | 20542 | 20816 | 21081 | 21332 | 21559 | 21768 | 21972 | 22162 | +16 cols |
| 18 | · | Cevallos | 8413 | 8605 | 8805 | 9009 | 9214 | 9419 | 9616 | 9809 | 10001 | 10187 | +16 cols |
| 19 | · | Mocha | 6854 | 6924 | 6995 | 7062 | 7127 | 7186 | 7236 | 7280 | 7322 | 7359 | +16 cols |
| 20 | · | Patate | 13501 | 13606 | 13712 | 13812 | 13903 | 13981 | 14042 | 14090 | 14133 | 14165 | +16 cols |
| 21 | · | Quero | 19320 | 19428 | 19531 | 19621 | 19696 | 19751 | 19780 | 19788 | 19790 | 19779 | +16 cols |
| 22 | · | San Pedro De Pelileo | 57161 | 57997 | 58849 | 59685 | 60499 | 61272 | 61979 | 62635 | 63277 | 63879 | +16 cols |
| 23 | · | Santiago De Píllaro | 39891 | 40324 | 40766 | 41192 | 41600 | 41974 | 42300 | 42588 | 42864 | 43110 | +16 cols |
| 24 | · | Tisaleo | 12172 | 12363 | 12558 | 12750 | 12937 | 13117 | 13282 | 13437 | 13589 | 13733 | +16 cols |

</details>

<a id="f03-s20"></a>
#### [F03.S20] Zamora

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `18` filas no vacías (última fila `24`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`9`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Zamora Chinchipe` (provincia); `B16`: `Zamora` (canton); `B17`: `Chinchipe` (canton); `B18`: `Nangaritza` (canton); `B19`: `Yacuambi` (canton); `B20`: `Yantzaza` (canton); `B21`: `El Pangui` (canton); `B22`: `Centinela Del Cóndor` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (18 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.19 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Zamora Chinchipe | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Zamora Chinchipe | 95129 | 96698 | 98526 | 100449 | 102330 | 104161 | 105922 | 107662 | 109489 | 111300 | +16 cols |
| 16 | · | Zamora | 26527 | 26914 | 27368 | 27843 | 28300 | 28739 | 29154 | 29559 | 29985 | 30405 | +16 cols |
| 17 | · | Chinchipe | 9284 | 9405 | 9548 | 9698 | 9843 | 9979 | 10106 | 10230 | 10361 | 10488 | +16 cols |
| 18 | · | Nangaritza | 5486 | 5597 | 5725 | 5858 | 5988 | 6116 | 6240 | 6364 | 6493 | 6622 | +16 cols |
| 19 | · | Yacuambi | 6093 | 6143 | 6204 | 6266 | 6322 | 6371 | 6412 | 6449 | 6490 | 6529 | +16 cols |
| 20 | · | Yantzaza | 20013 | 20354 | 20747 | 21158 | 21558 | 21945 | 22318 | 22683 | 23067 | 23448 | +16 cols |
| 21 | · | El Pangui | 8898 | 9186 | 9518 | 9880 | 10257 | 10646 | 11042 | 11450 | 11873 | 12299 | +16 cols |
| 22 | · | Centinela Del Cóndor | 6584 | 6696 | 6826 | 6962 | 7093 | 7222 | 7345 | 7465 | 7592 | 7718 | +16 cols |
| 23 | · | Palanda | 8241 | 8319 | 8413 | 8510 | 8600 | 8680 | 8752 | 8819 | 8890 | 8959 | +16 cols |
| 24 | · | Paquisha | 4003 | 4084 | 4177 | 4274 | 4369 | 4463 | 4553 | 4643 | 4738 | 4832 | +16 cols |

</details>

<a id="f03-s21"></a>
#### [F03.S21] Galapagos

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `12` filas no vacías (última fila `18`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`3`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Galápagos` (provincia); `B16`: `San Cristóbal` (canton); `B17`: `Isabela` (canton); `B18`: `Santa Cruz` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (12 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.20 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Galápagos | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Galápagos | 25434 | 26047 | 26446 | 26718 | 26998 | 27284 | 27579 | 27883 | 28205 | 28530 | +16 cols |
| 16 | · | San Cristóbal | 7756 | 7924 | 8026 | 8088 | 8152 | 8217 | 8284 | 8353 | 8427 | 8501 | +16 cols |
| 17 | · | Isabela | 2314 | 2395 | 2459 | 2513 | 2570 | 2629 | 2690 | 2753 | 2818 | 2885 | +16 cols |
| 18 | · | Santa Cruz | 15364 | 15728 | 15961 | 16117 | 16276 | 16438 | 16605 | 16777 | 16960 | 17144 | +16 cols |

</details>

<a id="f03-s22"></a>
#### [F03.S22] Sucumbios

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `16` filas no vacías (última fila `22`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`7`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Sucumbíos` (homonimo_prov_canton); `B16`: `Lago Agrio` (canton); `B17`: `Gonzalo Pizarro` (canton); `B18`: `Putumayo` (canton); `B19`: `Shushufindi` (canton); `B21`: `Cascales` (canton); `B22`: `Cuyabeno` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (16 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.21 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Sucumbíos | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Sucumbíos | 177907 | 182295 | 186604 | 190537 | 193781 | 196773 | 199696 | 202373 | 204827 | 206756 | +16 cols |
| 16 | · | Lago Agrio | 93939 | 96333 | 98690 | 100850 | 102641 | 104288 | 105884 | 107332 | 108641 | 109651 | +16 cols |
| 17 | · | Gonzalo Pizarro | 8793 | 9046 | 9300 | 9535 | 9737 | 9927 | 10114 | 10287 | 10448 | 10580 | +16 cols |
| 18 | · | Putumayo | 10332 | 10359 | 10358 | 10319 | 10232 | 10130 | 10030 | 9929 | 9833 | 9732 | +16 cols |
| 19 | · | Shushufindi | 43458 | 44732 | 45998 | 47183 | 48203 | 49164 | 50107 | 50985 | 51803 | 52482 | +16 cols |
| 20 | · | Sucumbíos | 3507 | 3522 | 3531 | 3527 | 3508 | 3484 | 3460 | 3435 | 3410 | 3382 | +16 cols |
| 21 | · | Cascales | 11069 | 11252 | 11429 | 11586 | 11705 | 11812 | 11919 | 12018 | 12107 | 12169 | +16 cols |
| 22 | · | Cuyabeno | 6809 | 7051 | 7298 | 7537 | 7755 | 7968 | 8182 | 8387 | 8585 | 8760 | +16 cols |

</details>

<a id="f03-s23"></a>
#### [F03.S23] Orellana

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `13` filas no vacías (última fila `19`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`4`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Orellana` (homonimo_prov_canton); `B17`: `Aguarico` (canton); `B18`: `La Joya De Los Sachas` (canton); `B19`: `Loreto` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (13 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.22 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Orellana | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Orellana | 137128 | 141565 | 146050 | 150562 | 155007 | 159355 | 163582 | 167616 | 171519 | 175338 | +16 cols |
| 16 | · | Francisco De Orellana | 73245 | 75470 | 77710 | 79954 | 82152 | 84290 | 86353 | 88306 | 90181 | 92005 | +16 cols |
| 17 | · | Aguarico | 5004 | 5186 | 5371 | 5559 | 5746 | 5929 | 6110 | 6285 | 6457 | 6625 | +16 cols |
| 18 | · | La Joya De Los Sachas | 37274 | 38626 | 40003 | 41397 | 42784 | 44154 | 45500 | 46801 | 48074 | 49332 | +16 cols |
| 19 | · | Loreto | 21605 | 22283 | 22966 | 23652 | 24325 | 24982 | 25619 | 26224 | 26807 | 27376 | +16 cols |

</details>

<a id="f03-s24"></a>
#### [F03.S24] Santo Domingo

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `11` filas no vacías (última fila `17`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`2`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Santo Domingo de los Tsáchilas` (provincia); `B16`: `Santo Domingo` (canton); `B17`: `La Concordia` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD` |

<details><summary>Vista previa completa (11 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.23 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Santo Domingo de los Tsáchilas | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Santo Domingo de los Tsáchilas | 415122 | 426014 | 437329 | 448690 | 459607 | 469484 | 478160 | 485919 | 492964 | 499418 | +16 cols |
| 16 | · | Santo Domingo | 370938 | 380615 | 390667 | 400757 | 410447 | 419206 | 426890 | 433753 | 439977 | 445672 | +16 cols |
| 17 | · | La Concordia | 44184 | 45399 | 46662 | 47933 | 49160 | 50278 | 51270 | 52166 | 52987 | 53746 | +16 cols |

</details>

<a id="f03-s25"></a>
#### [F03.S25] Santa Elena

| Diagnóstico | Valor |
| --- | --- |
| Tipo / Visibilidad | `HOJA_CON_DATOS` · `visible` |
| Dimensiones | Declarada: `B6:AB42` · Reales: `12` filas no vacías (última fila `18`), `28` cols · Escaneadas: `42` |
| Celdas combinadas / Fórmulas sin caché | Combinadas: 7 (en filas 1–15: `B8:AB8`, `B9:AB9`, `B10:AB10`, `B11:AB11`, `B13:B14`, `C13:O13`, `P13:AB13`) · Sin caché: `0` |
| Años (2000–2035) y cobertura | `2010–2035` (26 años; faltantes 2010–2023: ninguno; 2024 presente: `sí`) |
| Evidencia años | `B10`: `2010 - 2035` (texto_anio); `B10`: `2010 - 2035` (texto_anio); `D14`: `2011` (entero_etiqueta); `E14`: `2012` (entero_etiqueta); `F14`: `2013` (entero_etiqueta) |
| Señales de periodicidad | No detectada · Cadencia/año: No observada |
| Evidencia periodicidad | Ninguna |
| Coincidencias territoriales (INEC) | Nacional=`no`, Provincias=`1/24`, Cantones(nombre)=`3`, Códigos DPA cantón=`0/221`, Ex-ZND=`0/3` |
| Muestras territoriales (máx. 8) | `B11`: `Santa Elena` (homonimo_prov_canton); `B17`: `La Libertad` (canton); `B18`: `Salinas` (canton) |
| Banderas | `MERGED_CELLS_IN_HEAD, HOMONYM_PROV_CANTON, SUBSET_CANTONAL_3_10` |

<details><summary>Vista previa completa (12 filas no vacías, cols A..L)</summary>

| Fila | A | B | C | D | E | F | G | H | I | J | K | L | Extra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | · | Índice | · | · | · | · | · | · | · | · | · | · |  |
| 8 | · | Cuadro N° 1.24 | · | · | · | · | · | · | · | · | · | · |  |
| 9 | · | Provincia y cantón | · | · | · | · | · | · | · | · | · | · |  |
| 10 | · | 2010 - 2035 | · | · | · | · | · | · | · | · | · | · |  |
| 11 | · | Santa Elena | · | · | · | · | · | · | · | · | · | · |  |
| 12 | · | Nota: Los valores provinciales y cantonales se encuentran al 30 de ju… | · | · | · | · | · | · | · | · | · | · |  |
| 13 | · | Año ↵                            Cantón | Estimación | · | · | · | · | · | · | · | · | · | +4 cols |
| 14 | · | · | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | +16 cols |
| 15 | · | Santa Elena | 311046 | 320505 | 329385 | 337959 | 346630 | 355363 | 364118 | 372604 | 380264 | 386955 | +16 cols |
| 16 | · | Santa Elena | 145605 | 150424 | 154996 | 159449 | 163970 | 168544 | 173151 | 177652 | 181779 | 185459 | +16 cols |
| 17 | · | La Libertad | 96145 | 98703 | 101058 | 103295 | 105541 | 107783 | 110011 | 112137 | 113997 | 115550 | +16 cols |
| 18 | · | Salinas | 69296 | 71378 | 73331 | 75215 | 77119 | 79036 | 80956 | 82815 | 84488 | 85946 | +16 cols |

</details>
