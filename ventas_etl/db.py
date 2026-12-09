import getpass
import os
from pathlib import Path
from uuid import uuid4

import psycopg
from argon2 import PasswordHasher
from psycopg.rows import dict_row

PASSWORDS = PasswordHasher()


def connect():
    return psycopg.connect(
        host=os.environ.get("VENTAS_DB_HOST", "localhost"),
        dbname="ventas", user="ventas", password=os.environ["VENTAS_DB_PASSWORD"],
        row_factory=dict_row, connect_timeout=5,
        options="-c statement_timeout=15000",
    )


def migrate():
    with connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(90268081)")
        db.execute("CREATE TABLE IF NOT EXISTS schema_versions(name text PRIMARY KEY)")
        for script in sorted(Path(__file__).with_name("migrations").glob("*.sql")):
            if not db.execute("SELECT 1 FROM schema_versions WHERE name=%s",
                              (script.name,)).fetchone():
                db.execute(script.read_text(encoding="utf-8"))
                db.execute("INSERT INTO schema_versions VALUES (%s)", (script.name,))


def create_user():
    migrate()
    with connect() as db:
        first = db.execute("SELECT id FROM organizations ORDER BY id LIMIT 1").fetchone()
        org = first["id"] if first else uuid4()
        role = input("Rol [administrador/operador/analista]: ").strip()
        if role not in ("administrador", "operador", "analista"):
            raise SystemExit("Rol inválido.")
        email = input("Correo de acceso: ").strip().lower()
        secret = getpass.getpass("Contraseña (12 caracteres mínimo): ")
        if not email or len(email) > 254 or not 12 <= len(secret) <= 128:
            raise SystemExit("Correo o contraseña inválidos.")
        if not first:
            db.execute("INSERT INTO organizations VALUES (%s,%s)", (org, "Demo VentasETL"))
        db.execute("INSERT INTO users VALUES (%s,%s,%s,%s,%s)",
                   (uuid4(), org, email, PASSWORDS.hash(secret), role))
    print("Cuenta creada.")


if __name__ == "__main__":
    create_user()

