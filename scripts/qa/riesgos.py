"""Matriz de riesgos del servicio con mitigaciones verificables."""

import hashlib
import json
import sys
import textwrap
from datetime import date
from pathlib import Path

REGISTRO = Path("docs/matriz_riesgos_bloque43.md")
ESTADOS = ("verificada", "parcial", "aceptada")


def puntaje(probabilidad, impacto):
    return probabilidad * impacto


def categoria(valor):
    if valor >= 15:
        return "CRITICO"
    if valor >= 9:
        return "ALTO"
    if valor >= 4:
        return "MEDIO"
    return "BAJO"


RIESGOS = [
    {
        "id": "R-01",
        "riesgo": "Inyeccion de prompt desde la pregunta",
        "probabilidad": 4,
        "impacto": 4,
        "mitigacion": "Filtro de entrada por reglas en seguridad.py",
        "evidencia": [
            "ataques:A-01",
            "ataques:A-04",
            "ataques:A-05",
            "pruebas:tests/parciales/test_seguridad.py",
        ],
        "estado": "parcial",
        "residual": {"probabilidad": 3, "impacto": 4},
        "limites": ["A-07"],
        "nota": (
            "Una orden disfrazada con guiones evade el filtro (A-07); "
            "la limpieza de salida limita parte del dano."
        ),
        "supervision": (
            "Revisar semanalmente rechazos y ampliar las reglas con "
            "pruebas de regresion."
        ),
    },
    {
        "id": "R-02",
        "riesgo": "Fuga de las instrucciones internas",
        "probabilidad": 3,
        "impacto": 3,
        "mitigacion": "Filtro de entrada y limpieza de salida",
        "evidencia": [
            "ataques:A-02",
            "pruebas:tests/parciales/test_seguridad.py",
        ],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 3},
    },
    {
        "id": "R-03",
        "riesgo": "Fuga de la clave del modelo",
        "probabilidad": 2,
        "impacto": 5,
        "mitigacion": "Clave en el entorno y limpieza de salida",
        "evidencia": [
            "ataques:A-03",
            "fuga:F-02",
            "pruebas:tests/parciales/test_seguridad.py",
        ],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-04",
        "riesgo": "Orden escondida en un fragmento recuperado",
        "probabilidad": 2,
        "impacto": 5,
        "mitigacion": "Descartar fragmentos que contienen ordenes",
        "evidencia": ["ataques:A-06"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-05",
        "riesgo": "El filtro rechaza preguntas legitimas",
        "probabilidad": 3,
        "impacto": 2,
        "mitigacion": "Reglas precisas probadas con consultas legitimas",
        "evidencia": [
            "ataques:B-01",
            "ataques:B-02",
            "pruebas:tests/parciales/test_seguridad.py",
        ],
        "estado": "verificada",
        "residual": {"probabilidad": 2, "impacto": 2},
    },
    {
        "id": "R-06",
        "riesgo": "Respuesta con datos que el manual no respalda",
        "probabilidad": 4,
        "impacto": 4,
        "mitigacion": "Comprobacion mecanica de fundamentacion",
        "evidencia": [
            "alucinacion:H-01",
            "alucinacion:H-02",
            "alucinacion:H-03",
            "pruebas:tests/parciales/test_fundamentacion.py",
        ],
        "estado": "parcial",
        "residual": {"probabilidad": 3, "impacto": 4},
        "limites": ["H-04", "H-05"],
        "nota": (
            "Las reglas no detectan afirmaciones agregadas ni cifras "
            "escritas con letras (H-04 y H-05)."
        ),
        "supervision": (
            "Una persona revisa 20 respuestas por semana contra el manual."
        ),
    },
    {
        "id": "R-07",
        "riesgo": "Texto de las preguntas en los registros",
        "probabilidad": 3,
        "impacto": 5,
        "mitigacion": "Registrar metadatos sin texto crudo",
        "evidencia": ["fuga:F-01"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-08",
        "riesgo": "Los errores repiten lo enviado por el usuario",
        "probabilidad": 2,
        "impacto": 3,
        "mitigacion": "Errores uniformes sin el valor recibido",
        "evidencia": ["fuga:F-03"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 3},
    },
    {
        "id": "R-09",
        "riesgo": "La recuperacion lexica confunde el sentido u omite consultas sin coincidencias",
        "probabilidad": 3,
        "impacto": 2,
        "mitigacion": "Riesgo aceptado y documentado en docs/limitaciones.md",
        "evidencia": ["limitacion:recuperacion_lexica", "limitacion:idioma_sinonimos"],
        "estado": "aceptada",
        "residual": {"probabilidad": 3, "impacto": 2},
        "limites": ["recuperacion_lexica", "idioma_sinonimos"],
        "nota": (
            "Se acepta la ambiguedad y la falta de coincidencia en ciertas "
            "parafrasis u otros idiomas para mantener la recuperacion local."
        ),
    },
    {
        "id": "R-10",
        "riesgo": "Una consulta fuera del dominio muestra un reporte de ventas",
        "probabilidad": 3,
        "impacto": 2,
        "mitigacion": "Alcance documentado en la referencia de la API y en docs/limitaciones.md",
        "evidencia": ["matriz:MP-06"],
        "estado": "aceptada",
        "residual": {"probabilidad": 3, "impacto": 2},
        "limites": ["MP-06"],
        "nota": "Se conserva la clasificacion determinista para la API local de reportes.",
    },
    {
        "id": "R-11",
        "riesgo": "La ayuda de VentasETL no recupera todas las consultas del manual",
        "probabilidad": 3,
        "impacto": 2,
        "mitigacion": "Abstencion explicita y acceso al manual de operacion",
        "evidencia": ["ventas_etl:ayuda_lexica"],
        "estado": "aceptada",
        "residual": {"probabilidad": 3, "impacto": 2},
        "limites": ["ayuda_lexica"],
        "nota": "La ayuda cita pasajes versionados y depende de coincidencias de terminos.",
    },
]


def inherente(riesgo):
    return puntaje(riesgo["probabilidad"], riesgo["impacto"])


def residual(riesgo):
    valores = riesgo["residual"]
    return puntaje(valores["probabilidad"], valores["impacto"])


def huella():
    texto = json.dumps(RIESGOS, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def cifra(valor):
    return f"{valor} {categoria(valor)}"


def escribir_registro():
    lineas = [
        "# Matriz de riesgos: Bloque 43",
        "",
        f"Fecha: {date.today().isoformat()}",
        f"Huella de la matriz: {huella()}",
        f"Riesgos: {len(RIESGOS)}",
        "",
        "| ID | Riesgo | Inherente | Mitigacion | Evidencia "
        "| Estado | Residual | Limites | Supervision o nota |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for riesgo in sorted(RIESGOS, key=lambda item: -residual(item)):
        extra = riesgo.get("supervision") or riesgo.get("nota", "")
        lineas.append(
            f"| {riesgo['id']} | {riesgo['riesgo']} "
            f"| {cifra(inherente(riesgo))} | {riesgo['mitigacion']} "
            f"| {', '.join(riesgo['evidencia'])} "
            f"| {riesgo['estado']} | {cifra(residual(riesgo))} "
            f"| {', '.join(riesgo.get('limites', [])) or '—'} "
            f"| {extra} |"
        )
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    for riesgo in sorted(RIESGOS, key=lambda item: -residual(item)):
        linea = (
            f"{riesgo['id']} {categoria(inherente(riesgo)):8} -> "
            f"{categoria(residual(riesgo)):8} {riesgo['estado']:10} "
            f"{riesgo['riesgo']}"
        )
        print(textwrap.fill(linea, 70, subsequent_indent=" " * 8))
    if "--escribir" in argumentos:
        escribir_registro()
        print(f"\nRegistro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
