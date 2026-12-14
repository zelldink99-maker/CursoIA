"""Muestra la respuesta del servicio a una petición, sin red.

Uso:
    python -m scripts.qa.mirar GET /envios/PED-1001
    python -m scripts.qa.mirar POST /consultas '{"pregunta": "Hola?"}'
"""

import json
import sys

from fastapi.testclient import TestClient

from servicio.main import app


def main(argumentos):
    if len(argumentos) < 2:
        print(__doc__)
        return 2
    metodo, ruta = argumentos[0].upper(), argumentos[1]
    cuerpo = None
    if len(argumentos) > 2:
        cuerpo = json.loads(argumentos[2])
    respuesta = TestClient(app).request(metodo, ruta, json=cuerpo)
    print(f"estado {respuesta.status_code}")
    print(json.dumps(respuesta.json(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
