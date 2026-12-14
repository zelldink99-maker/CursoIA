"""Verifica una cuenta local y guarda sus datos para los scripts de demostración."""

import getpass
import json
import os

from verificar_demo import PREFIX, ROOT, Client


def main():
    cuenta = ROOT / ".env.demo"
    if cuenta.exists():
        print("Ya existe una cuenta de demo local.")
        return 0
    credenciales = {"email": input("Correo de la cuenta administradora: ").strip(),
                    "password": getpass.getpass("Contraseña local: ")}
    cliente = Client("http://127.0.0.1:8090")
    try:
        cliente.csrf = cliente.request(PREFIX + "/auth/login", "POST", credenciales)["csrf"]
        if cliente.request(PREFIX + "/auth/me").get("role") != "administrador":
            print("La verificación de la demo necesita una cuenta administradora.")
            return 1
        with os.fdopen(os.open(cuenta, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as archivo:
            json.dump(credenciales, archivo)
    except (AssertionError, OSError, KeyError):
        print("No se pudo validar o guardar la cuenta local. Revisa el arranque y el acceso.")
        return 1
    finally:
        if cliente.csrf:
            try:
                cliente.request(PREFIX + "/auth/logout", "POST")
            except (AssertionError, OSError):
                pass
    print("Cuenta de demo lista.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
