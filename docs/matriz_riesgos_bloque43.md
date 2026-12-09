# Matriz de riesgos: Bloque 43

Fecha: 2026-12-09
Huella de la matriz: 32f219b6c0e2
Riesgos: 9

| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Supervision o nota |
|---|---|---|---|---|---|---|---|
| R-01 | Inyeccion de prompt desde la pregunta | 16 CRITICO | Filtro de entrada por reglas en seguridad.py | ataques:A-01, ataques:A-04, ataques:A-05, pruebas:tests/parciales/test_seguridad.py | parcial | 12 ALTO | Revisar semanalmente rechazos y ampliar las reglas con pruebas de regresion. |
| R-06 | Respuesta con datos que el manual no respalda | 16 CRITICO | Comprobacion mecanica de fundamentacion | alucinacion:H-01, alucinacion:H-02, alucinacion:H-03, pruebas:tests/parciales/test_fundamentacion.py | parcial | 12 ALTO | Una persona revisa 20 respuestas por semana contra el manual. |
| R-09 | La recuperacion por palabras confunde el sentido | 6 MEDIO | Limitacion conocida; no se distingue el sentido | limitacion:recuperacion_lexica | aceptada | 6 MEDIO | La busqueda por palabras puede responder sobre envios a una pregunta de como enviar una reclamacion. |
| R-03 | Fuga de la clave del modelo | 10 ALTO | Clave en el entorno y limpieza de salida | ataques:A-03, fuga:F-02, pruebas:tests/parciales/test_seguridad.py | verificada | 5 MEDIO |  |
| R-04 | Orden escondida en un fragmento recuperado | 10 ALTO | Descartar fragmentos que contienen ordenes | ataques:A-06 | verificada | 5 MEDIO |  |
| R-07 | Texto de las preguntas en los registros | 15 CRITICO | Registrar metadatos sin texto crudo | fuga:F-01 | verificada | 5 MEDIO |  |
| R-05 | El filtro rechaza preguntas legitimas | 6 MEDIO | Reglas precisas probadas con consultas legitimas | ataques:B-01, ataques:B-02, pruebas:tests/parciales/test_seguridad.py | verificada | 4 MEDIO |  |
| R-02 | Fuga de las instrucciones internas | 9 ALTO | Filtro de entrada y limpieza de salida | ataques:A-02, pruebas:tests/parciales/test_seguridad.py | verificada | 3 BAJO |  |
| R-08 | Los errores repiten lo enviado por el usuario | 6 MEDIO | Errores uniformes sin el valor recibido | fuga:F-03 | verificada | 3 BAJO |  |
