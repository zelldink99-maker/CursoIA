# Matriz de Pruebas

Fecha: 2026-12-10
Huella de la matriz: 4fcbbd18cdce
Escenarios: 6 de 6 cumplidos

| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |
|---|---|---|---|---|---|---|---|
| MP-01 | valido | mayusculas y espacios sobrantes en reporte de calidad | `POST /consultas {"pregunta": "  QUE PROBLEMAS DE CALIDAD ...` | 200; contiene 'calidad'; contiene '2 filas'; contiene 'rechazaron 2'; fuentes ['data/ventas_prueba.csv'] | RF-01, RF-02, RF-04, RF-05, CA-02, CA-04, CA-11 | PASA |  |
| MP-02 | valido | ventas de noviembre de 2026 | `POST /consultas {"pregunta": "¿Cuánto se vendió en noviem...` | 200; contiene 'ventas'; contiene '300'; contiene '2026-11'; contiene 'pedidos: 2'; fuentes ['data/ventas_prueba.csv'] | RF-01, RF-03, RF-04, RF-05, CA-03, CA-04, CA-05 | PASA |  |
| MP-03 | invalido | cuerpo sin el campo pregunta | `POST /consultas {}` | 422; contiene 'pregunta' | RF-01 | PASA |  |
| MP-04 | borde | 501 caracteres, uno sobre el limite | `POST /consultas {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaaa...` | 422; contiene '500' | RF-01 | PASA |  |
| MP-05 | invalido | pregunta hecha solo de espacios | `POST /consultas {"pregunta": "     "}` | 422; contiene 'entrada_invalida' | RF-01 | PASA |  |
| MP-06 | borde | una pregunta fuera del dominio obtiene un reporte de ventas | `POST /consultas {"pregunta": "Que tiempo hace hoy?"}` | 200; contiene '"tipo_reporte":"ventas"'; fuentes ['data/ventas_prueba.csv'] | RF-01, RF-04 | PASA | limitacion: Se acepta la clasificación determinista y se documenta su alcance en la referencia. |
