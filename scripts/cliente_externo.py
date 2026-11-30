"""Ejecuta la tabla de casos contra la API post-ETL en ejecución."""

import argparse

import httpx2

if __package__:
    from .casos import CASOS, ejecutar_caso
else:
    from casos import CASOS, ejecutar_caso


def ejecutar(base_url: str) -> int:
    cumplidos = 0
    try:
        with httpx2.Client(base_url=base_url, timeout=10) as cliente:
            salud = next(caso for caso in CASOS if caso["id"] == "V-04")
            ok, estado, detalle = ejecutar_caso(cliente, salud)
            if not ok:
                print(f"Falló GET /salud en {base_url} (HTTP {estado}): {detalle}")
                return 1

            for caso in CASOS:
                ok, estado, detalle = ejecutar_caso(cliente, caso)
                veredicto = "PASA" if ok else "FALLA"
                print(
                    f"{veredicto} {caso['id']} {caso['metodo']} {caso['ruta']} "
                    f"({caso['descripcion']}) -> esperado {caso['estado']}, obtenido {estado}"
                )
                if not ok:
                    print(f"  Se esperaba {caso['contiene']!r}. Respuesta: {detalle}")
                cumplidos += int(ok)
    except httpx2.ConnectError:
        print(f"No se pudo conectar a {base_url}. Arranca el servicio y comprueba el puerto.")
        return 1
    except (httpx2.RequestError, httpx2.InvalidURL) as error:
        print(f"No se pudo completar la petición a {base_url}: {error}")
        return 1

    print(f"\n{cumplidos} de {len(CASOS)} casos cumplidos")
    return 0 if cumplidos == len(CASOS) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url", nargs="?", default="http://127.0.0.1:8000")
    return ejecutar(parser.parse_args().base_url)


if __name__ == "__main__":
    raise SystemExit(main())
