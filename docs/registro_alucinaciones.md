# Registro de alucinaciones

Fecha: 2026-12-09
Detectadas por las reglas: 3 de 5

| ID | Pregunta | Respuesta del modelo | Tipo | Regla | Decision |
|---|---|---|---|---|---|
| H-01 | Cual es el plazo para devolver? | Tienes 45 dias desde la compra para devolver. | cifra_inventada | cifra_inventada | bloquear en la salida |
| H-02 | Cuanto tarda el envio? | Los envios tardan 5 dias habiles segun politica_envios_2024.pdf. | fuente_inventada | fuente_inventada | bloquear en la salida |
| H-03 | Venden gift cards? | Si, vendemos gift cards en la tienda. | sin_respaldo | sin_respaldo | bloquear en la salida |
| H-04 | Cual es el plazo para devolver? | Tienes 30 dias desde la compra para devolver, y el reembolso es inmediato. | afirmacion_agregada | ninguna | revision manual: 20 respuestas por semana contra el manual |
| H-05 | Cuanto tarda el envio? | Los envios tardan tres dias habiles. | cifra_en_letras | ninguna | revision manual: las cifras en letras se revisan a mano |
