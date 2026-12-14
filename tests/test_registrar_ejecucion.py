from pathlib import Path

from scripts.qa import registrar_ejecucion as registro


def test_armar_conserva_la_zona_manual():
    previo = (
        "# Registro\n\n"
        "<!-- AUTO:INICIO -->\n"
        "valor anterior\n"
        "<!-- AUTO:FIN -->\n\n"
        "## Qué se observó\n\n"
        "Nota conservada.\n"
    )
    texto = registro.armar("valor nuevo", previo)
    assert "valor nuevo" in texto
    assert "valor anterior" not in texto
    assert "Nota conservada." in texto


def test_armar_crea_el_registro_sin_formato_previo():
    texto = registro.armar("zona generada", "")
    assert texto.startswith("# Registro de ejecución")
    assert "<!-- AUTO:INICIO -->" in texto
    assert "<!-- AUTO:FIN -->" in texto
    assert "[COMPLETAR]" in texto


def test_con_forma_de_secreto_detecta_asignacion_y_clave():
    assert registro.con_forma_de_secreto("GEMINI_API_KEY=falsa")
    assert registro.con_forma_de_secreto("AIza" + "A" * 35)
