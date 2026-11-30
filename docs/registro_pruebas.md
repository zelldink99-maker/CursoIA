# Registro de pruebas de la API
Fecha: 2026-11-30
Servicio probado: http://127.0.0.1:8000 (cliente: httpx2)
Resultado: 14 de 14 casos cumplidos

| Caso | Descripción | Petición | Esperado | Obtenido | Resultado |
|----|------|-------|----------|----------|--------|
| V-01 | CA-03: total de ventas de noviembre de 2026 | POST /consultas {"pregunta": "¿Cuánto se vendió en novie... | 200 | 200 | PASA |
| V-02 | CA-11: fuente del reporte de calidad | POST /consultas {"pregunta": "¿Qué problemas de calidad ... | 200 | 200 | PASA |
| V-03 | CA-06: periodo sin ventas, con m?tricas vac?as | POST /consultas {"pregunta": "Ventas de noviembre de 202... | 200 | 200 | PASA |
| V-04 | comprobación de salud | GET /salud | 200 | 200 | PASA |
| I-01 | falta el campo pregunta | POST /consultas {} | 422 | 422 | PASA |
| I-02 | pregunta vacía | POST /consultas {"pregunta": ""} | 422 | 422 | PASA |
| I-03 | pregunta de solo espacios | POST /consultas {"pregunta": "   "} | 422 | 422 | PASA |
| I-04 | pregunta de 600 caracteres | POST /consultas {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaa... | 422 | 422 | PASA |
| I-05 | pregunta con tipo incorrecto | POST /consultas {"pregunta": 123} | 422 | 422 | PASA |
| I-06 | JSON mal formado | POST /consultas {"pregunta": | 422 | 422 | PASA |
| I-07 | cuerpo enviado como formulario | POST /consultas {"pregunta":"hola"} | 422 | 422 | PASA |
| I-08 | cuerpo JSON con forma de lista | POST /consultas ["hola"] | 422 | 422 | PASA |
| I-09 | método no permitido | GET /consultas | 405 | 405 | PASA |
| I-10 | ruta inexistente | GET /ruta-inexistente | 404 | 404 | PASA |
