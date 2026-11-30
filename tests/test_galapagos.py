r"""
test_galapagos.py — Pruebas unitarias y de integración para trazabilidad insular (Galápagos).

Verifica de forma aislada y sin contaminar el pipeline continental (`homi_final.parquet`):
  1. `cargar_mapa_galapagos()`: lectura de `nxcantones.shp` (y shapefiles sintéticos),
     proyección a `EPSG:4326`, reparación geométrica (`make_valid()`), normalización
     de nombres y retorno exclusivo de los 3 cantones insulares (`SAN CRISTOBAL`,
     `SANTA CRUZ`, `ISABELA`).
  2. `validar_registros_galapagos()` y `construir_resumen_galapagos()`: conversión a
     `float64`, puntos `EPSG:4326`, `sjoin` contra polígonos de Galápagos, manejo de
     casos borde (fuera de polígono, NaN, DataFrame vacío) y exportación limpia opcional
     a `homi_galapagos_referencia.parquet`.
  3. `generar_mapa_galapagos()`: renderizado desatendido (`Agg`), firma PNG válida,
     no mutación de datos de entrada y soporte para escenarios con eventos y sin eventos.
  4. Integración en auditoría (`metricas_pipeline.py`) y verificación de entregables
     reales sin alterar las 3 ecuaciones de balance continental ni los 38,565 registros
     de `homi_final.parquet`.
"""
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import MultiPolygon, box

from src.ingesta.config import (
    ARCHIVO_SHAPEFILE_CANTONES,
    CANTONES_GALAPAGOS,
    SALIDA_AUDITORIA_JSON,
    SALIDA_AUDITORIA_MD,
    SALIDA_MAPA_GALAPAGOS,
    SALIDA_PARQUET_FINAL,
    SALIDA_PARQUET_GALAPAGOS,
)
from src.reportes.metricas_pipeline import (
    calcular_metricas_pipeline,
    exportar_reporte_json,
    exportar_reporte_markdown,
)
from src.validacion_geo.cartografia import (
    cargar_mapa_cantonal,
    cargar_mapa_galapagos,
)
from src.validacion_geo.insular import (
    construir_resumen_galapagos,
    validar_registros_galapagos,
)
from src.visualizacion.mapa_diagnostico import generar_mapa_galapagos


# =========================================================================
# FIXTURES SINTÉTICOS AISLADOS
# =========================================================================
@pytest.fixture
def mapa_sintetico_galapagos() -> gpd.GeoDataFrame:
    """
    Construye una cartografía sintética de los 3 cantones de Galápagos en `EPSG:4326`
    (incluyendo un MultiPolygon para probar el anclaje de etiquetas sobre isla principal).
    """
    return gpd.GeoDataFrame(
        {
            "DPA_PROVIN": ["20", "20", "20"],
            "DPA_DESPRO": ["GALAPAGOS", "GALAPAGOS", "GALAPAGOS"],
            "DPA_CANTON": ["2002", "2003", "2001"],
            "DPA_DESCAN": ["ISABELA", "SANTA CRUZ", "SAN CRISTOBAL"],
            "CANTON_MAPA": ["ISABELA", "SANTA CRUZ", "SAN CRISTOBAL"],
        },
        geometry=[
            MultiPolygon(
                [
                    box(-91.6, -1.0, -90.8, 0.1),    # Isla principal Isabela
                    box(-92.0, 1.65, -91.95, 1.70),  # Islote norte simulado
                ]
            ),
            box(-90.55, -0.78, -90.16, -0.48),       # Santa Cruz simulado
            box(-89.63, -0.96, -89.24, -0.68),       # San Cristóbal simulado
        ],
        crs="EPSG:4326",
    )


@pytest.fixture
def df_insular_sintetico() -> pd.DataFrame:
    """Simula registros de Galápagos en formato crudo tipo Fase 3 (strings + anio Int64)."""
    return pd.DataFrame(
        {
            "codigo_caso": ["GAL-001", "GAL-002"],
            "tipo_delito": ["ASESINATO", "FEMICIDIO"],
            "fecha_hecho": ["2017-04-19", "2020-05-11"],
            "anio_hecho": pd.Series([2017, 2020], dtype="Int64"),
            "mes_hecho": ["ABRIL", "MAYO"],
            "dia_semana": ["MIERCOLES", "LUNES"],
            "hora_aproximada": ["4.25", "7.5"],
            "provincia": ["GALAPAGOS", "GALAPAGOS"],
            "canton": ["SANTA CRUZ", "SANTA CRUZ"],
            "zona_tipo": ["RURAL", "URBANO"],
            "lugar_especifico": ["HOGAR", "OTRO"],
            "tipo_arma": ["OTRAS", "BLANCA"],
            "motivacion_detalle": ["DELINCUENCIA COMUN", "OTRO"],
            "causa_especifica": ["ROBO A PERSONAS", "OTRO"],
            "edad_victima": ["33", "31"],
            "sexo_victima": ["HOMBRE", "MUJER"],
            "nacionalidad_victima": ["ECUATORIANA", "ECUATORIANA"],
            "latitud": ["-0.6393592", "-0.7382225"],
            "longitud": ["-90.3371889", "-90.3174905"],
            "AUX_HORA_SISTEMA": ["4", "7"],
            "AUX_MINUTO_SISTEMA": ["15", "30"],
        }
    )


# =========================================================================
# 1. TESTS UNITARIOS PARA `cargar_mapa_galapagos()`
# =========================================================================
class TestCargarMapaGalapagos:
    """Pruebas unitarias y sobre shapefile real para `cargar_mapa_galapagos()`."""

    def test_filtra_solo_galapagos_reproyecta_y_normaliza_desde_shapefile_sintetico(
        self, tmp_path: Path
    ) -> None:
        """
        Verifica reproyección desde UTM 17S (`EPSG:32717`) a `EPSG:4326`, normalización
        de tildes (`Galápagos`, `San Cristóbal`) y exclusión de provincias continentales.
        """
        gdf_mixto = gpd.GeoDataFrame(
            {
                "DPA_DESPRO": ["Pichincha", "Galápagos", "Galápagos", "Galápagos"],
                "DPA_DESCAN": ["Quito", "San Cristóbal", "Santa Cruz", "Isabela"],
            },
            geometry=[
                box(-78.6, -0.3, -78.3, 0.0),
                box(-89.6, -0.95, -89.25, -0.7),
                box(-90.5, -0.75, -90.2, -0.5),
                box(-91.5, -0.9, -90.9, -0.1),
            ],
            crs="EPSG:4326",
        ).to_crs(epsg=32717)

        ruta_shp = tmp_path / "cantones_prueba.shp"
        gdf_mixto.to_file(ruta_shp)

        mapa_gal = cargar_mapa_galapagos(ruta_shp=str(ruta_shp))

        assert len(mapa_gal) == 3
        assert mapa_gal.crs.to_epsg() == 4326
        assert bool(mapa_gal.is_valid.all()) is True
        assert set(mapa_gal["DPA_DESPRO"]) == {"GALAPAGOS"}
        assert set(mapa_gal["CANTON_MAPA"]) == {"SAN CRISTOBAL", "SANTA CRUZ", "ISABELA"}

    def test_error_si_shapefile_no_contiene_galapagos(self, tmp_path: Path) -> None:
        """Debe lanzar `ValueError` claro si no hay polígonos de `GALAPAGOS`."""
        gdf_solo_cont = gpd.GeoDataFrame(
            {"DPA_DESPRO": ["GUAYAS"], "DPA_DESCAN": ["GUAYAQUIL"]},
            geometry=[box(-80.1, -2.3, -79.8, -2.0)],
            crs="EPSG:4326",
        )
        ruta_shp = tmp_path / "solo_continental.shp"
        gdf_solo_cont.to_file(ruta_shp)

        with pytest.raises(ValueError, match="GALAPAGOS"):
            cargar_mapa_galapagos(ruta_shp=str(ruta_shp))

    @pytest.mark.skipif(
        not ARCHIVO_SHAPEFILE_CANTONES.exists(),
        reason="Shapefile `nxcantones.shp` no disponible en disco.",
    )
    def test_carga_real_nxcantones_devuelve_exactamente_3_cantones_insulares(self) -> None:
        """Sobre `nxcantones.shp` real, devuelve solo los 3 cantones válidos en WGS84."""
        mapa_gal = cargar_mapa_galapagos()

        assert len(mapa_gal) == 3
        assert mapa_gal.crs.to_epsg() == 4326
        assert bool(mapa_gal.is_valid.all()) is True
        assert set(mapa_gal["DPA_DESPRO"]) == {"GALAPAGOS"}
        assert set(mapa_gal["CANTON_MAPA"]) == {"SAN CRISTOBAL", "SANTA CRUZ", "ISABELA"}

        # Garantizar que `cargar_mapa_cantonal()` sigue excluyendo Galápagos.
        mapa_cont = cargar_mapa_cantonal()
        assert "GALAPAGOS" not in set(mapa_cont["DPA_DESPRO"].unique())


# =========================================================================
# 2. TESTS UNITARIOS PARA VALIDACIÓN GEOESPACIAL LIGERA INSULAR
# =========================================================================
class TestValidacionInsular:
    """Pruebas para `validar_registros_galapagos()` y `construir_resumen_galapagos()`."""

    def test_validacion_sjoin_y_exportacion_parquet_referencia(
        self,
        df_insular_sintetico: pd.DataFrame,
        mapa_sintetico_galapagos: gpd.GeoDataFrame,
        tmp_path: Path,
    ) -> None:
        """Valida conversión float, sjoin en EPSG:4326 y escritura Parquet limpia."""
        ruta_pq = tmp_path / "homi_galapagos_referencia.parquet"

        gdf_val = validar_registros_galapagos(
            df_insular=df_insular_sintetico,
            mapa_galapagos=mapa_sintetico_galapagos,
            ruta_salida=ruta_pq,
        )

        assert isinstance(gdf_val, gpd.GeoDataFrame)
        assert gdf_val.crs.to_epsg() == 4326
        assert len(gdf_val) == 2
        assert str(gdf_val["latitud"].dtype) == "float64"
        assert str(gdf_val["longitud"].dtype) == "float64"
        assert list(gdf_val["canton_poligono_mapa"]) == ["SANTA CRUZ", "SANTA CRUZ"]
        assert bool(gdf_val["en_poligono_galapagos"].all()) is True
        assert bool(gdf_val["coincide_canton_mapa"].all()) is True

        # Verifica lectura estándar con `pd.read_parquet` (sin columna WKB geometry)
        assert ruta_pq.exists()
        df_leido = pd.read_parquet(ruta_pq)
        assert len(df_leido) == 2
        assert "geometry" not in df_leido.columns
        assert "canton_poligono_mapa" in df_leido.columns
        assert bool(df_leido["en_poligono_galapagos"].all()) is True

    def test_detecta_punto_en_oceano_y_coordenada_nan(
        self,
        df_insular_sintetico: pd.DataFrame,
        mapa_sintetico_galapagos: gpd.GeoDataFrame,
    ) -> None:
        """Un punto en el océano y uno con NaN deben marcarse fuera de polígono sin fallar."""
        df_mix = df_insular_sintetico.copy()
        df_mix.loc[0, "latitud"] = "-2.5000"     # Océano fuera de los 3 polígonos
        df_mix.loc[0, "longitud"] = "-93.0000"
        df_mix.loc[1, "latitud"] = "NO_NUM"      # Coordenada corrupta -> NaN

        gdf_val = validar_registros_galapagos(
            df_insular=df_mix,
            mapa_galapagos=mapa_sintetico_galapagos,
            ruta_salida=None,
        )

        assert len(gdf_val) == 2
        assert bool(gdf_val["en_poligono_galapagos"].any()) is False
        assert bool(gdf_val["coincide_canton_mapa"].any()) is False

        resumen = construir_resumen_galapagos(
            datos_galapagos=gdf_val,
            mapa_galapagos=mapa_sintetico_galapagos,
            ruta_referencia=None,
            ruta_mapa=None,
            ruta_interim=None,
        )
        assert resumen["incluido_en_base_continental"] is False
        assert resumen["registros_insulares_total"] == 2
        assert resumen["registros_con_coordenadas_validas"] == 1
        assert resumen["registros_validados_en_poligono"] == 0
        assert resumen["registros_fuera_poligono"] == 2

    def test_dataframe_insular_vacio_sin_error(
        self,
        df_insular_sintetico: pd.DataFrame,
        mapa_sintetico_galapagos: gpd.GeoDataFrame,
    ) -> None:
        """Un DataFrame vacío debe devolver un GeoDataFrame vacío con columnas de auditoría."""
        gdf_vacio = validar_registros_galapagos(
            df_insular=df_insular_sintetico.iloc[0:0],
            mapa_galapagos=mapa_sintetico_galapagos,
            ruta_salida=None,
        )
        assert len(gdf_vacio) == 0
        assert "canton_poligono_mapa" in gdf_vacio.columns
        assert "en_poligono_galapagos" in gdf_vacio.columns


# =========================================================================
# 3. TESTS UNITARIOS PARA `generar_mapa_galapagos()`
# =========================================================================
class TestGenerarMapaGalapagos:
    """Pruebas unitarias para el renderizado desatendido del mapa de Galápagos."""

    def test_genera_png_valido_sin_mutar_eventos(
        self,
        df_insular_sintetico: pd.DataFrame,
        mapa_sintetico_galapagos: gpd.GeoDataFrame,
        tmp_path: Path,
    ) -> None:
        """Debe exportar un PNG válido (magic bytes) manteniendo intactos los datos de entrada."""
        gdf_val = validar_registros_galapagos(
            df_insular=df_insular_sintetico,
            mapa_galapagos=mapa_sintetico_galapagos,
            ruta_salida=None,
        )
        lat_original = gdf_val["latitud"].copy()
        ruta_png = tmp_path / "figuras" / "mapa_galapagos_test.png"

        salida = generar_mapa_galapagos(
            eventos=gdf_val,
            mapa_galapagos=mapa_sintetico_galapagos,
            ruta_salida=ruta_png,
            dpi=150,
        )

        assert salida == ruta_png
        assert salida.exists()
        assert salida.stat().st_size > 0
        assert salida.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
        pd.testing.assert_series_equal(gdf_val["latitud"], lat_original)

    def test_genera_png_valido_con_cero_eventos(
        self,
        df_insular_sintetico: pd.DataFrame,
        mapa_sintetico_galapagos: gpd.GeoDataFrame,
        tmp_path: Path,
    ) -> None:
        """Incluso con 0 eventos insulares debe renderizar el archipiélago etiquetado sin fallar."""
        ruta_png = tmp_path / "mapa_galapagos_vacio.png"
        salida = generar_mapa_galapagos(
            eventos=df_insular_sintetico.iloc[0:0],
            mapa_galapagos=mapa_sintetico_galapagos,
            ruta_salida=ruta_png,
            dpi=120,
        )
        assert salida.exists()
        assert salida.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    def test_error_si_mapa_galapagos_vacio(
        self,
        df_insular_sintetico: pd.DataFrame,
        mapa_sintetico_galapagos: gpd.GeoDataFrame,
        tmp_path: Path,
    ) -> None:
        """Debe lanzar `ValueError` si `mapa_galapagos` está vacío."""
        with pytest.raises(ValueError, match="vacío"):
            generar_mapa_galapagos(
                eventos=df_insular_sintetico,
                mapa_galapagos=mapa_sintetico_galapagos.iloc[0:0],
                ruta_salida=tmp_path / "fallo.png",
            )


# =========================================================================
# 4. TESTS DE AUDITORÍA INSULAR SIN ALTERAR BALANCE CONTINENTAL
# =========================================================================
class TestAuditoriaInsularSinAlterarBalance:
    """Verifica el registro de Galápagos en JSON/MD conservando las 3 ecuaciones continentales."""

    def test_registra_trazabilidad_galapagos_manteniendo_cuadre_continental(
        self,
        df_insular_sintetico: pd.DataFrame,
        mapa_sintetico_galapagos: gpd.GeoDataFrame,
        tmp_path: Path,
    ) -> None:
        """Las 3 ecuaciones de balance continental permanecen intactas al adjuntar Galápagos."""
        df_cont_min = pd.DataFrame(
            {
                "codigo_caso": ["C1", "C2", "C3"],
                "anio_hecho": pd.Series([2020, 2021, 2022], dtype="Int64"),
                "fecha_hecho": pd.to_datetime(["2020-01-01", "2021-01-01", "2022-01-01"]),
                "provincia": ["GUAYAS", "PICHINCHA", "AZUAY"],
                "canton": ["GUAYAQUIL", "QUITO", "CUENCA"],
            }
        )
        gdf_gal = validar_registros_galapagos(
            df_insular=df_insular_sintetico,
            mapa_galapagos=mapa_sintetico_galapagos,
            ruta_salida=tmp_path / "homi_galapagos_referencia.parquet",
        )
        traza_gal = construir_resumen_galapagos(
            datos_galapagos=gdf_gal,
            mapa_galapagos=mapa_sintetico_galapagos,
            ruta_referencia=tmp_path / "homi_galapagos_referencia.parquet",
            ruta_mapa=tmp_path / "mapa_diagnostico_galapagos.png",
        )

        # Balance continental: 10 brutos = 5 temporal + 2 insular + 3 continental
        #                      3 continental = 2 geo_correctos + 0 rescatados + 1 limbo + 0 descartados
        resumen = calcular_metricas_pipeline(
            df_final=df_cont_min,
            n_brutos_iniciales=10,
            n_excluidos_temporal=5,
            n_excluidos_insular=2,
            n_universo_filtrado=3,
            n_geo_correctos=2,
            n_rescatados_algoritmo=0,
            n_limbo_retenidos=1,
            n_descartados_irreversibles=0,
            trazabilidad_galapagos=traza_gal,
        )

        assert resumen.integridad_contable_ok is True
        assert resumen.registros_finales_etiquetados == 3
        assert resumen.trazabilidad_insular_galapagos["incluido_en_base_continental"] is False
        assert resumen.trazabilidad_insular_galapagos["registros_validados_en_poligono"] == 2

        ruta_json = exportar_reporte_json(resumen, ruta_salida=tmp_path / "auditoria.json")
        ruta_md = exportar_reporte_markdown(resumen, ruta_salida=tmp_path / "auditoria.md")

        datos_json = json.loads(ruta_json.read_text(encoding="utf-8"))
        assert datos_json["integridad_contable_ok"] is True
        assert datos_json["trazabilidad_insular_galapagos"]["registros_insulares_total"] == 2
        assert "mapa_diagnostico_galapagos.png" in datos_json["trazabilidad_insular_galapagos"]["ruta_mapa_diagnostico"]

        texto_md = ruta_md.read_text(encoding="utf-8")
        assert "Región Insular (Galápagos)" in texto_md
        assert "mapa_diagnostico_galapagos.png" in texto_md
        assert "homi_galapagos_referencia.parquet" in texto_md


# =========================================================================
# 5. TEST DE INTEGRACIÓN SOBRE ARTEFACTOS REALES DEL PIPELINE
# =========================================================================
@pytest.mark.skipif(
    not SALIDA_PARQUET_FINAL.exists(),
    reason="Entregables finales aún no generados por `main.py`.",
)
class TestIntegracionTrazabilidadGalapagosReal:
    """Verifica aislamiento continental y trazabilidad real de Galápagos tras ejecutar `main.py`."""

    def test_artefactos_galapagos_y_aislamiento_continental(self) -> None:
        """
        Comprueba que:
          • `homi_final.parquet` conserva exactamente 38,565 registros y 0 de Galápagos.
          • `homi_galapagos_referencia.parquet` existe con los 2 registros validados en `SANTA CRUZ`.
          • `mapa_diagnostico_galapagos.png` existe y es un PNG válido.
          • `auditoria_pipeline.json` y `.md` documentan Galápagos con cuadre continental OK.
        """
        df_cont = pd.read_parquet(SALIDA_PARQUET_FINAL)
        assert len(df_cont) == 38_565
        assert not df_cont["canton"].astype(str).isin(CANTONES_GALAPAGOS).any()

        assert SALIDA_PARQUET_GALAPAGOS.exists()
        df_gal = pd.read_parquet(SALIDA_PARQUET_GALAPAGOS)
        assert len(df_gal) == 2
        assert bool(df_gal["en_poligono_galapagos"].all()) is True
        assert bool(df_gal["coincide_canton_mapa"].all()) is True
        assert set(df_gal["canton_poligono_mapa"]) == {"SANTA CRUZ"}

        assert SALIDA_MAPA_GALAPAGOS.exists()
        assert SALIDA_MAPA_GALAPAGOS.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

        auditoria = json.loads(SALIDA_AUDITORIA_JSON.read_text(encoding="utf-8"))
        assert auditoria["integridad_contable_ok"] is True
        assert auditoria["registros_finales_etiquetados"] == 38_565
        traza = auditoria["trazabilidad_insular_galapagos"]
        assert traza["incluido_en_base_continental"] is False
        assert traza["registros_insulares_total"] == 2
        assert traza["registros_validados_en_poligono"] == 2
        assert traza["ruta_mapa_diagnostico"] == "reports/figuras/mapa_diagnostico_galapagos.png"
        assert traza["archivo_referencia_procesado"] == "data/processed/homi_galapagos_referencia.parquet"

        texto_md = SALIDA_AUDITORIA_MD.read_text(encoding="utf-8")
        assert "mapa_diagnostico_galapagos.png" in texto_md
        assert "homi_galapagos_referencia.parquet" in texto_md
