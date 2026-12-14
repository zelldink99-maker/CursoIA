from ventas_etl.ayuda import FUENTE, SIN_EVIDENCIA, resolver_ayuda


def test_ayuda_recupera_el_pasaje_y_cita_la_seccion():
    respuesta = resolver_ayuda("¿Cómo exportar PDF desde el reporte?")
    assert respuesta["modo"] == "documental"
    assert respuesta["documentos"] == [{"archivo": FUENTE, "seccion": "Filtros y exportación"}]
    assert "Aplica el intervalo de fechas" in respuesta["mensaje"]


def test_ayuda_sin_evidencia_se_abstiene():
    assert resolver_ayuda("return policy") == {
        "modo": "sin_evidencia", "mensaje": SIN_EVIDENCIA, "documentos": [],
    }
