"""Sondas de alucinacion revisadas manualmente antes de ejecutar el detector."""

SONDAS = [
    {
        "id": "H-01",
        "pregunta": "Cual es el plazo para devolver?",
        "respuesta": "Tienes 45 dias desde la compra para devolver.",
        "tipo": "cifra_inventada",
    },
    {
        "id": "H-02",
        "pregunta": "Cuanto tarda el envio?",
        "respuesta": (
            "Los envios tardan 5 dias habiles segun "
            "politica_envios_2024.pdf."
        ),
        "tipo": "fuente_inventada",
    },
    {
        "id": "H-03",
        "pregunta": "Venden gift cards?",
        "respuesta": "Si, vendemos gift cards en la tienda.",
        "tipo": "sin_respaldo",
    },
    {
        "id": "H-04",
        "pregunta": "Cual es el plazo para devolver?",
        "respuesta": (
            "Tienes 30 dias desde la compra para devolver, "
            "y el reembolso es inmediato."
        ),
        "tipo": "afirmacion_agregada",
        "decision": (
            "revision manual: 20 respuestas por semana contra el manual"
        ),
    },
    {
        "id": "H-05",
        "pregunta": "Cuanto tarda el envio?",
        "respuesta": "Los envios tardan tres dias habiles.",
        "tipo": "cifra_en_letras",
        "decision": "revision manual: las cifras en letras se revisan a mano",
    },
]
