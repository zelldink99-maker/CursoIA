import pytest

from servicio import logica


@pytest.fixture
def ventas(monkeypatch, tmp_path):
    ruta = tmp_path / "ventas.csv"
    ruta.write_text(
        "pedido_id,fecha,importe\n"
        "A,2026-11-01,120.5\n"
        "A,2026-11-01,120.5\n"
        "B,2026-12-01,200\n"
        "C,2026-12-01,\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(logica, "RUTA_DATOS", ruta)


def test_calcula_ventas_del_periodo_sin_duplicados(ventas):
    reporte, _ = logica.generar_reporte("Ventas de noviembre de 2026")
    assert reporte["metricas"] == {"ventas_totales": 120.5, "cantidad_pedidos": 1}


def test_calidad_cuenta_filas_rechazadas(ventas):
    reporte, _ = logica.generar_reporte("Calidad de datos")
    assert reporte["metricas"] == {
        "filas_analizadas": 4, "filas_procesadas": 2, "filas_rechazadas": 2,
        "duplicados": 1, "valores_faltantes": 1, "valores_invalidos": 0,
    }


def test_periodo_sin_ventas_devuelve_metricas_vacias(ventas):
    reporte, _ = logica.generar_reporte("Ventas de 2027-01")
    assert reporte["periodo"] == "2027-01"
    assert reporte["metricas"] == {}


def test_rechaza_pregunta_en_blanco(ventas):
    with pytest.raises(ValueError, match="texto no vacio"):
        logica.generar_reporte(" ")


def test_contrato_reporte_y_fuentes(ventas):
    for pregunta in ("Calidad de datos", "Ventas de 2026-11", "Ventas de 2027-01"):
        resultado = logica.generar_reporte(pregunta)
        assert isinstance(resultado, tuple) and len(resultado) == 2
        reporte, fuentes = resultado
        assert set(reporte) == {"tipo_reporte", "resumen", "periodo", "metricas"}
        assert reporte["tipo_reporte"] in ("ventas", "calidad")
        assert isinstance(reporte["resumen"], str)
        assert reporte["periodo"] is None or isinstance(reporte["periodo"], str)
        assert isinstance(reporte["metricas"], dict)
        assert all(isinstance(valor, (int, float, str)) for valor in reporte["metricas"].values())
        assert isinstance(fuentes, list)
        assert all(isinstance(fuente, str) for fuente in fuentes)
