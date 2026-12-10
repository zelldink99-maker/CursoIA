"""Peticiones que se ejecutan al generar la referencia de la API."""

EJEMPLOS = [
    {
        "id": "E-01",
        "titulo": "El servicio está listo",
        "metodo": "GET",
        "ruta": "/salud",
    },
    {
        "id": "E-02",
        "titulo": "Se solicita el modelo real sin credenciales",
        "metodo": "GET",
        "ruta": "/salud",
        "entorno": {"MODELO": "real"},
    },
    {
        "id": "E-03",
        "titulo": "Reporte de ventas de noviembre de 2026",
        "metodo": "POST",
        "ruta": "/consultas",
        "json": {"pregunta": "Cuanto se vendio en noviembre de 2026?"},
    },
    {
        "id": "E-04",
        "titulo": "Falta el campo pregunta",
        "metodo": "POST",
        "ruta": "/consultas",
        "json": {"question": "ventas de noviembre"},
    },
    {
        "id": "E-05",
        "titulo": "El archivo de ventas no está disponible",
        "metodo": "POST",
        "ruta": "/consultas",
        "json": {"pregunta": "Reporte de calidad"},
        "sin_archivo": True,
    },
    {
        "id": "E-06",
        "titulo": "La ruta no existe",
        "metodo": "GET",
        "ruta": "/ruta-inexistente",
        "error_global": True,
    },
    {
        "id": "E-07",
        "titulo": "El método no está permitido",
        "metodo": "GET",
        "ruta": "/consultas",
        "error_global": True,
    },
]
