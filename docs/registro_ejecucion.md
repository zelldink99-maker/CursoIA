# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 2026-12-04 12:45:56 |
| Commit del código | 0c29bee (sin cambios) |
| Python | 3.14.7 |
| Imágenes | asistente-soporte/api:0.4 (healthy), sha256:6e3ebce0828675fcfc0c68682cd36b1bdf23e88048548ffa0ca1b485d592933d (healthy) |

## Componentes

| Componente | Modo | Detalle |
|---|---|---|
| Interfaz web | real | contenedor asistente-soporte/interfaz |
| API | real | contenedor asistente-soporte/api |
| Recuperación | simulado | manual en memoria (cadena.py) |
| Datos de pedidos | simulado | PEDIDOS en logica.py |
| Modelo | respaldo | ModeloRespaldo, porque el modelo real no está disponible |

## Resultados

- Escenarios: 14 de 14 cumplidos (por la interfaz).
- Pruebas automáticas: 283 pasan, 0 fallan, 3 omitidas.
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

La API publicó el modelo activo en su endpoint de salud. La interfaz propagó
los dos errores de validación esperados y los resultados de dos corridas
consecutivas coincidieron con la última iteración conservada en la bitácora.

## Qué no se probó

El modelo real de Gemini sigue pendiente de integración en soporte. Los 14
escenarios se ejecutaron con el respaldo del modelo (`ModeloRespaldo`).
La recuperación y los datos de pedidos son simulados. Quedó fuera de alcance
la carga con usuarios concurrentes.

## Siguiente paso

Integrar el cliente de Gemini en la cadena de soporte y ejecutar las tres
pruebas de contrato del modelo real para comprobar la condición de retiro
del respaldo.
