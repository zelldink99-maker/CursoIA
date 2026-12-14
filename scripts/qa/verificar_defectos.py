"""Ejecuta pytest antes y después de una mutación en una copia temporal."""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def main(archivo, viejo, nuevo, prueba):
    raiz = Path.cwd()
    origen = (raiz / archivo).resolve()
    pruebas = (raiz / prueba).resolve()
    if (
        not origen.is_relative_to(raiz / "servicio")
        or not pruebas.is_relative_to(raiz / "tests/parciales")
        or origen.suffix != ".py"
        or pruebas.suffix != ".py"
        or not origen.is_file()
        or not pruebas.is_file()
    ):
        print("ERROR se requiere un archivo de servicio/ y una prueba de tests/parciales/")
        return 2

    texto = origen.read_text(encoding="utf-8")
    if not viejo or viejo == nuevo or texto.count(viejo) != 1:
        print("ERROR el fragmento original debe aparecer exactamente una vez y cambiar")
        return 2

    with tempfile.TemporaryDirectory() as temporal:
        copia = Path(temporal)
        ignorar = shutil.ignore_patterns("__pycache__", ".pytest_cache", ".env*")
        for carpeta in ("servicio", "tests/parciales"):
            shutil.copytree(raiz / carpeta, copia / carpeta, ignore=ignorar)

        comando = [
            sys.executable, "-B", "-m", "pytest", pruebas.relative_to(raiz).as_posix(),
            "-q", "--tb=no", "-p", "no:cacheprovider",
        ]
        base = subprocess.run(
            [*comando, "--basetemp", str(copia / "pytest-base")],
            cwd=copia, capture_output=True, text=True,
        )
        if base.returncode:
            print("ERROR la prueba de referencia falla antes del cambio")
            print(base.stdout + base.stderr)
            return 2

        destino = copia / origen.relative_to(raiz)
        destino.write_text(texto.replace(viejo, nuevo), encoding="utf-8")
        resultado = subprocess.run(
            [*comando, "--basetemp", str(copia / "pytest-defecto")],
            cwd=copia, capture_output=True, text=True,
        )

    fallos = re.findall(r"^FAILED (\S+)", resultado.stdout, re.MULTILINE)
    if resultado.returncode == 1 and fallos and not re.search(
        r"^ERROR\b", resultado.stdout, re.MULTILINE
    ):
        print(f"DETECTADO: {len(fallos)} prueba(s) de {prueba}")
        for nombre in fallos:
            print(f"  {nombre}")
        return 0
    if resultado.returncode == 0:
        print(f"NO DETECTADO: las pruebas de {prueba} siguen pasando")
        return 1
    print("ERROR pytest no pudo completar la comprobación del defecto")
    print(resultado.stdout + resultado.stderr)
    return 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argumento in ("archivo", "viejo", "nuevo", "prueba"):
        parser.add_argument(argumento)
    sys.exit(main(**vars(parser.parse_args())))
