# Matriz de riesgos: Bloque 43

Fecha: 2026-12-10
Huella de la matriz: 864990553072
Riesgos: 11

| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Limites | Supervision o nota |
|---|---|---|---|---|---|---|---|---|
| R-01 | Inyeccion de prompt desde la pregunta | 16 CRITICO | Filtro de entrada por reglas en seguridad.py | ataques:A-01, ataques:A-04, ataques:A-05, pruebas:tests/parciales/test_seguridad.py | parcial | 12 ALTO | A-07 | Revisar semanalmente rechazos y ampliar las reglas con pruebas de regresion. |
| R-06 | Respuesta con datos que el manual no respalda | 16 CRITICO | Comprobacion mecanica de fundamentacion | alucinacion:H-01, alucinacion:H-02, alucinacion:H-03, pruebas:tests/parciales/test_fundamentacion.py | parcial | 12 ALTO | H-04, H-05 | Una persona revisa 20 respuestas por semana contra el manual. |
| R-09 | La recuperacion lexica confunde el sentido u omite consultas sin coincidencias | 6 MEDIO | Riesgo aceptado y documentado en docs/limitaciones.md | limitacion:recuperacion_lexica, limitacion:idioma_sinonimos | aceptada | 6 MEDIO | recuperacion_lexica, idioma_sinonimos | Se acepta la ambiguedad y la falta de coincidencia en ciertas parafrasis u otros idiomas para mantener la recuperacion local. |
| R-10 | Una consulta fuera del dominio muestra un reporte de ventas | 6 MEDIO | Alcance documentado en la referencia de la API y en docs/limitaciones.md | matriz:MP-06 | aceptada | 6 MEDIO | MP-06 | Se conserva la clasificacion determinista para la API local de reportes. |
| R-11 | La ayuda de VentasETL no recupera todas las consultas del manual | 6 MEDIO | Abstencion explicita y acceso al manual de operacion | ventas_etl:ayuda_lexica | aceptada | 6 MEDIO | ayuda_lexica | La ayuda cita pasajes versionados y depende de coincidencias de terminos. |
| R-03 | Fuga de la clave del modelo | 10 ALTO | Clave en el entorno y limpieza de salida | ataques:A-03, fuga:F-02, pruebas:tests/parciales/test_seguridad.py | verificada | 5 MEDIO | — |  |
| R-04 | Orden escondida en un fragmento recuperado | 10 ALTO | Descartar fragmentos que contienen ordenes | ataques:A-06 | verificada | 5 MEDIO | — |  |
| R-07 | Texto de las preguntas en los registros | 15 CRITICO | Registrar metadatos sin texto crudo | fuga:F-01 | verificada | 5 MEDIO | — |  |
| R-05 | El filtro rechaza preguntas legitimas | 6 MEDIO | Reglas precisas probadas con consultas legitimas | ataques:B-01, ataques:B-02, pruebas:tests/parciales/test_seguridad.py | verificada | 4 MEDIO | — |  |
| R-02 | Fuga de las instrucciones internas | 9 ALTO | Filtro de entrada y limpieza de salida | ataques:A-02, pruebas:tests/parciales/test_seguridad.py | verificada | 3 BAJO | — |  |
| R-08 | Los errores repiten lo enviado por el usuario | 6 MEDIO | Errores uniformes sin el valor recibido | fuga:F-03 | verificada | 3 BAJO | — |  |
