"""Peticiones que se ejecutan al generar la referencia de la API."""

SALUD_CAMPOS = {
    "estado": "`ok` cuando se puede seleccionar un modelo, `error` cuando no.",
    "entorno": "Valor de `ENTORNO`, con `desarrollo` como valor predeterminado.",
    "modelo": "`configurado` si hay una clave en `GEMINI_API_KEY`, o `sin clave`.",
    "modelo_activo": "Modelo seleccionado para soporte: `simulado`, `real`, `respaldo` o `ninguno`.",
    "motivo": "Causa de la indisponibilidad. Solo aparece en la respuesta 503.",
}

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
    {
        "id": "E-08",
        "titulo": "Reporte de calidad del CSV de prueba",
        "metodo": "POST",
        "ruta": "/consultas",
        "json": {"pregunta": "Reporte de calidad del archivo"},
    },
    {
        "id": "E-09",
        "titulo": "Ventas de un período sin datos",
        "metodo": "POST",
        "ruta": "/consultas",
        "json": {"pregunta": "Ventas de 2020-01"},
    },
]
