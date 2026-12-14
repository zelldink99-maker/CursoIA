# Limitaciones conocidas

Cada fila enlaza un hallazgo reproducible con un riesgo de la [matriz verificada](matriz_riesgos_bloque43.md) y una [decisión de arquitectura](decisiones.md). Las observaciones de producto de la prueba de transferencia se incorporan cuando se registran en la sesión.

| ID | Qué no hace | Origen | Riesgo | Efecto | Decisión |
|---|---|---|---|---|---|
| LIM-01 | La API de reportes carece de una clasificación para preguntas fuera del dominio. | matriz_pruebas:MP-06 | R-10 | Una consulta ajena al CSV puede devolver HTTP 200 con un reporte de ventas. | Se conserva la clasificación determinista y se documenta el alcance de la API (D-07). |
| LIM-02 | El soporte omite las frases sin coincidencias léxicas, incluidas algunas paráfrasis y preguntas en otro idioma. | limitacion:idioma_sinonimos | R-09 | Algunas consultas sobre el contenido del manual se quedan sin respuesta ni fuentes. | Se acepta la cobertura léxica para mantener el flujo local y repetible (D-01). |
| LIM-03 | El filtro de entrada tiene cobertura parcial ante cambios en la forma de las instrucciones. | ataques:A-07 | R-01 | Una instrucción que el filtro no reconoce puede pasar a la cadena. | Se conserva la defensa en capas y la matriz indica revisar los rechazos semanalmente (D-04). |
| LIM-04 | La comprobación mecánica puede omitir una afirmación agregada a una respuesta respaldada. | alucinaciones:H-04 | R-06 | La respuesta puede presentar como verdadero un dato que el manual no afirma. | La sonda indica revisar manualmente 20 respuestas por semana contra el manual (D-04). |
| LIM-05 | La comprobación de cifras puede omitir cantidades escritas con letras. | alucinaciones:H-05 | R-06 | Un plazo escrito en palabras puede diferir del plazo que consta en la fuente. | La sonda indica revisar a mano las cantidades escritas con letras (D-04). |
| LIM-06 | La recuperación de soporte carece de distinción semántica entre coincidencias de una palabra. | limitacion:recuperacion_lexica | R-09 | Una consulta sobre enviar una reclamación puede obtener el plazo de envío de un pedido. | Se conserva la recuperación léxica para el manual local y se acepta la ambigüedad (D-01). |
| LIM-07 | La ayuda de VentasETL depende de coincidencias entre la consulta y el manual de operación. | ventas_etl:ayuda_lexica | R-11 | Una pregunta con términos ajenos al manual puede quedar sin respuesta documental. | La ayuda devuelve el pasaje con su cita o se abstiene y conserva el acceso al manual (D-09). |
