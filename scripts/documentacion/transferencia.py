"""Datos y protocolo de la prueba de transferencia de la API de reportes."""

LECTOR = ""
META = {"minutos": 30, "preguntas": 0}
CAUSAS = ("documentacion", "entorno", "expectativa", "producto")
ESTADOS = ("resuelta", "declarada")

TAREAS = (
    ("Arrancar el servicio", "GET /salud devuelve HTTP 200 y estado `ok`."),
    ("Consultar las ventas de noviembre de 2026", "Obtiene un total de 300, dos pedidos y la fuente del CSV."),
    ("Consultar la calidad del CSV", "Identifica dos filas procesadas y dos rechazadas."),
    ("Provocar un error", "Envía un cuerpo sin `pregunta` e identifica el 422 y el campo que debe corregir."),
    ("Hacer dos preguntas propias de ventas o calidad", "Contrasta los resultados con los casos de referencia."),
)

PREPARACION = (
    ("Campos de salud", "docs/api.md", "Campos de la respuesta"),
    ("Ejemplos compatibles con PowerShell", "docs/api.md", "En Windows PowerShell"),
    ("Diagnóstico del 503", "docs/api.md", "Si aparece un 503"),
    ("Resultado de calidad del CSV", "docs/api.md", "Reporte de calidad del CSV de prueba"),
    ("Alternativa para solicitudes JSON", "README.md", "los bloques de Python de la referencia para enviar JSON"),
)

# Tras cada sesión, registra numero, minutos hasta la primera respuesta del
# servicio (o hasta terminar si no llegó), preguntas_al_autor y llego_a_respuesta.
# Si participa otra persona, agrega lector a su pasada. Puedes guardar el commit
# probado con la clave commit y las tareas completadas con tareas_completadas.
PASADAS = []

# Cada observación registra id, pasada, momento, que_paso, pregunto, causa,
# arreglo y estado. Agrega verificacion=(archivo, frase) para una corrección,
# o ref="LIM-01" para una limitación declarada en docs/limitaciones.md.
OBSERVACIONES = []
