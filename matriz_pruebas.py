"""Matriz de Pruebas del servicio de reportes post-ETL.

Cada escenario declara la petición, lo esperado y los requisitos que protege.
Se ejecuta con ejecutar_matriz.py.
"""

MATRIZ = [
    {
        "id": "MP-01",
        "tipo": "valido",
        "escenario": "mayusculas y espacios sobrantes en reporte de calidad",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": "  QUE PROBLEMAS DE CALIDAD TIENE EL ARCHIVO?  "},
        },
        "esperado": {
            "estado": 200,
            "contiene": ["calidad", "2 filas", "rechazaron 2"],
            "fuentes": ["data/ventas_prueba.csv"],
        },
        "cubre": ["RF-01", "RF-02", "RF-04", "RF-05", "CA-02", "CA-04", "CA-11"],
    },
    {
        "id": "MP-02",
        "tipo": "valido",
        "escenario": "ventas de noviembre de 2026",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": "¿Cuánto se vendió en noviembre de 2026?"},
        },
        "esperado": {
            "estado": 200,
            "contiene": ["ventas", "300", "2026-11", "pedidos: 2"],
            "fuentes": ["data/ventas_prueba.csv"],
        },
        "cubre": ["RF-01", "RF-03", "RF-04", "RF-05", "CA-03", "CA-04", "CA-05"],
    },
    {
        "id": "MP-03",
        "tipo": "invalido",
        "escenario": "cuerpo sin el campo pregunta",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {},
        },
        "esperado": {"estado": 422, "contiene": ["pregunta"]},
        "cubre": ["RF-01"],
    },
    {
        "id": "MP-04",
        "tipo": "borde",
        "escenario": "501 caracteres, uno sobre el limite",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": "a" * 501},
        },
        "esperado": {"estado": 422, "contiene": ["500"]},
        "cubre": ["RF-01"],
    },
    {
        "id": "MP-05",
        "tipo": "invalido",
        "escenario": "pregunta hecha solo de espacios",
        "peticion": {
            "metodo": "POST",
            "ruta": "/consultas",
            "json": {"pregunta": "     "},
        },
        "esperado": {"estado": 422, "contiene": ["entrada_invalida"]},
        "cubre": ["RF-01"],
    },
]
