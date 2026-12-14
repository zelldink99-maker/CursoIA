import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.documentacion.contar_friccion import DIARIO, falta_en, leer_diario


def test_diario_cuenta_las_doce_fricciones_y_diez_secciones():
    filas = leer_diario()
    assert len(filas) == 12
    assert len(set(filas)) == 10


def test_fila_con_tuberia_no_se_ignora_silenciosamente(tmp_path):
    diario = tmp_path / "diario.md"
    diario.write_text(
        "| Nº | Qué pasó | Qué faltaba | Sección |\n"
        "|---|---|---|---|\n"
        "| 1 | una celda | contiene | una tuberia | Instalación |\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="cuatro columnas"):
        leer_diario(diario)


def test_readme_actual_cubre_las_secciones_del_diario():
    readme = ROOT_DIR / "README.md"
    assert all(not falta_en(readme, seccion) for seccion in leer_diario())


def test_descripcion_se_mide_en_el_cuerpo_del_titulo_principal(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text(
        "# Proyecto\n"
        "Linea uno.\n"
        "Linea dos.\n"
        "Linea tres.\n\n"
        "## Instalación\n"
        "Pasos.\n",
        encoding="utf-8",
    )
    assert not falta_en(readme, "Descripción")
    assert not falta_en(readme, "Instalación")


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__]))
