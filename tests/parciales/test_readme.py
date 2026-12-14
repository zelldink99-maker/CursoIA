import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.entrega import probar_en_frio as frio
from scripts.documentacion import verificar_readme as v

BASE = """# Proyecto

## Requisitos
x
## Instalación
x
## Configuración
x
## Cómo arrancar
x
## Cómo comprobar
x
## Pruebas
x
## Decisiones técnicas
x
## Limitaciones
x
## Estructura del repositorio
x
## Problemas frecuentes
x
"""


def test_secciones_completas_pasan():
    ok, _ = v.secciones_presentes(BASE)
    assert ok


def test_secciones_dice_cuales_faltan():
    texto = BASE.replace("## Decisiones técnicas\nx\n", "")
    ok, evidencia = v.secciones_presentes(texto)
    assert not ok
    assert "Decisiones" in evidencia


def test_normal_ignora_tildes_y_mayusculas():
    assert v.normal("Cómo ARRANCAR") == "como arrancar"


def test_ruta_inexistente_se_nombra(tmp_path):
    ok, evidencia = v.rutas_validas("Mira `docs/no_existe.md`.", tmp_path)
    assert not ok
    assert "docs/no_existe.md" in evidencia


def test_nombre_de_archivo_se_resuelve_bajo_un_subdirectorio(tmp_path):
    carpeta = tmp_path / "src" / "GATE_2"
    carpeta.mkdir(parents=True)
    (carpeta / "costo.py").write_text("", encoding="utf-8")
    assert v.rutas_validas("El módulo `costo.py`.", tmp_path)[0]


def test_sin_rutas_no_pasa_en_vacio():
    ok, _ = v.rutas_validas("Sin nada que citar.")
    assert not ok


def test_sin_comandos_no_pasa_en_vacio():
    ok, evidencia = v.comandos_validos("No hay comandos en este texto.")
    assert not ok
    assert "ningun comando" in evidencia


def test_comando_a_archivo_inexistente_falla(tmp_path):
    ok, evidencia = v.comandos_validos(
        "```\npython no_existe.py\n```", tmp_path
    )
    assert not ok
    assert "no_existe.py" in evidencia


def test_secreto_en_el_readme_se_detecta():
    ok, _ = v.sin_secretos("GEMINI_API_KEY=abcdefgh1234")
    assert not ok


def test_variables_declaradas_y_leidas_deben_documentarse(tmp_path):
    (tmp_path / ".env.example").write_text("REGION=local\n", encoding="utf-8")
    servicio = tmp_path / "servicio"
    servicio.mkdir()
    (servicio / "config.py").write_text(
        'import os\nos.environ.get("REGION")\n', encoding="utf-8"
    )
    texto = "## Configuración\n`REGION` (configuración) controla el entorno."
    assert v.variables(texto, tmp_path) == (
        True, "1 variables, todas documentadas"
    )

    ok, evidencia = v.variables(
        "## Configuración\nNo se documenta la variable.", tmp_path
    )
    assert not ok
    assert "REGION no esta documentada" in evidencia


def test_puertos_se_contrastan_con_compose(tmp_path):
    (tmp_path / "compose.yaml").write_text(
        'ports:\n  - "127.0.0.1:8000:8000"\n', encoding="utf-8"
    )
    assert v.puertos("http://127.0.0.1:8000/salud", tmp_path)[0]
    ok, evidencia = v.puertos("http://127.0.0.1:8080/salud", tmp_path)
    assert not ok
    assert "8000" in evidencia
    assert "8080" in evidencia


def test_prueba_en_frio_extrae_los_comandos_del_readme_actual():
    texto = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
    instalacion = frio._comandos_instalacion(texto)
    assert instalacion[0] == "python -m venv .venv"
    assert any(
        "pip install -r requirements.txt" in linea for linea in instalacion
    )
    assert frio._comando_pruebas(texto) == "python -m pytest -q"
    arranque = frio.lineas_de_codigo(texto, "arrancar", "uvicorn")
    assert any("uvicorn" in linea for linea in arranque)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__]))
