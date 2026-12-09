import secrets
from pathlib import Path

env = Path(__file__).with_name(".env")
try:
    with env.open("x", encoding="ascii") as file:
        file.write(f"VENTAS_DB_PASSWORD={secrets.token_hex(32)}\n")
except FileExistsError:
    print("Configuración local existente.")
else:
    print("Configuración local creada.")
