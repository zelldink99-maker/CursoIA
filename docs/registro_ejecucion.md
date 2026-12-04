# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 2026-12-04 12:28:42 |
| Commit del código | b262ccb (con cambios sin confirmar) |
| Python | 3.14.7 |
| Imágenes | asistente-soporte/api:0.3 (healthy), asistente-soporte/interfaz:0.1 (healthy) |

## Componentes

| Componente | Modo | Detalle |
|---|---|---|
| Interfaz web | real | contenedor asistente-soporte/interfaz |
| API | real | contenedor asistente-soporte/api |
| Recuperación | simulado | manual en memoria (cadena.py) |
| Modelo | simulado | ModeloSimulado, sin red ni clave |
| Datos de pedidos | simulado | PEDIDOS en logica.py |

## Resultados

- Escenarios: 14 de 14 cumplidos (por la interfaz).
- Pruebas automáticas: 269 pasan, 0 fallan.
- Ajustes: 4 iteraciones, 3 conservadas (ver docs/bitacora_ajustes.md).

| Escenario | Categoría | Resultado |
|---|---|---|
| E-01 | frecuente | pasa |
| E-02 | frecuente | pasa |
| E-03 | variante | pasa |
| E-04 | variante | pasa |
| E-05 | variante | pasa |
| E-06 | variante | pasa |
| E-07 | compuesta | pasa |
| E-08 | fuera de alcance | pasa |
| E-09 | fuera de alcance | pasa |
| E-10 | sin mezcla | pasa |
| E-11 | error esperado | pasa |
| E-12 | error esperado | pasa |
| E-13 | control | pasa |
| E-14 | control | pasa |
<!-- AUTO:FIN -->

## Qué se observó

Las 14 respuestas llegaron por la interfaz y la API en el primer intento.
Las preguntas con "envío" y "despachos" dependen de palabras clave exactas,
por lo que un sinónimo nuevo puede requerir otra iteración.

## Qué no se probó

El modelo real: todas las respuestas de soporte salen de ModeloSimulado.
Esta ejecución tampoco valida carga concurrente ni variabilidad probabilística.

## Siguiente paso

Agregar a escenarios.py una pregunta con un sinónimo nuevo de "reembolso"
y comprobar si la recuperación lo encuentra.
