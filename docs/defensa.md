# Defensa técnica de VentasETL AI

## 1. Problema (1 min)

Un equipo comercial recibe hojas con formatos distintos. Para publicar un reporte, debe verificar columnas, encontrar duplicados y contrastar que el total coincida con el detalle. Cuando ese trabajo se hace a mano, cuesta repetirlo y explicar por qué una fila quedó fuera.

VentasETL reúne la carga, la revisión y la publicación en un mismo flujo. La prueba concreta es conciliar el Excel de demostración con el panel y exportar el mismo período. La muestra de noviembre de 2026 produce tres órdenes por 44 mil pesos chilenos. El alcance cubre ventas completadas y pagadas en moneda local. Dejamos fuera del cálculo las devoluciones y las anulaciones.

## 2. Arquitectura (2 min)

El navegador usa React. FastAPI recibe la petición y comprueba la sesión, los permisos y, al cambiar datos, el token de formulario. Docker Compose inicia la aplicación y PostgreSQL con volúmenes separados para los archivos y la base. La publicación valida las filas antes de confirmar la transacción. La clave de negocio y el control de concurrencia permiten repetir una carga sin duplicar las ventas. Esa decisión está en D-08.

Una pregunta del chat atraviesa el contrato de entrada y el filtro de seguridad que reutilizamos del proyecto anterior. Luego pasa a una de dos rutas. Si pide ventas, el servicio aplica el período y consulta agregados en PostgreSQL. Gemini puede explicar esos agregados, y el modo local conserva las cifras si el proveedor falla. Si la pregunta empieza con ayuda, el sistema recupera un pasaje del manual versionado y devuelve el texto con su archivo y sección. Cuando no encuentra evidencia, se abstiene. D-09 registra ese recorrido y la traza que vincula la respuesta con el log técnico.

El repositorio conserva el código y la documentación del laboratorio Gate 2, incluido el trabajo de recuperación semántica. La ayuda desplegada usa la búsqueda léxica descrita en el diagrama. La referencia pública del servicio CSV se genera desde 9 ejemplos ejecutables, como establece D-06. La verificación del repositorio reúne 359 pruebas aprobadas y 3 pruebas omitidas.

## 3. Riesgos y límites (2 min)

La matriz tiene 11 riesgos registrados. Los 2 riesgos de mayor residual son R-01 y R-06, ambos con un puntaje de doce. R-01 es la inyección de instrucciones. El filtro compartido detiene casos comprobados, y LIM-03 documenta su cobertura parcial. R-06 es la posibilidad de una afirmación fuera de la fuente. Las sondas del asistente de soporte registran afirmaciones añadidas y cifras en letras en LIM-04 y LIM-05. La matriz prescribe revisión humana para los dos riesgos.

En VentasETL, enviamos al proveedor una intención reconocida y cifras agregadas. Las métricas oficiales salen de consultas deterministas y la narrativa es explicativa. La ayuda documental se limita al manual de operación. R-11 y LIM-07 registran que una pregunta sin términos coincidentes puede quedar sin respuesta. Para la falta de clave mostramos un 503 cuando se solicita explícitamente comprobar Gemini. El uso ordinario conserva la ruta local.

Hay 7 limitaciones declaradas, cada una con origen y riesgo. Podemos demostrar el arranque en frío. La autonomía de un compañero requiere una sesión observada y todavía carece de medición.

## 4. Demo (2 min)

1. **0–12 s.** Ejecutar salud y mostrar HTTP 200 y el modo de IA configurado.
2. **12–30 s.** Consultar `ayuda: exportar PDF` y mostrar el pasaje, la sección y su traza (D-09).
3. **30–51 s.** Aplicar el filtro de noviembre de 2026 y mostrar ventas, órdenes y ejecución de origen.
4. **51–65 s.** Enviar un cuerpo sin pregunta y señalar HTTP 422, el campo y la traza.
5. **65–80 s.** Mostrar el caso de rechazo equivalente a A-01 y el HTTP 400.
6. **80–95 s.** Consultar ayuda con términos fuera del manual y mostrar la abstención de LIM-07.
7. **95–120 s.** Consultar el diagnóstico explícito de Gemini en la instancia sin clave y mostrar HTTP 503.

Ejecutar `python ventas_etl/demo_gate3.py`. Si falla un paso, mostrar su resultado del [ensayo guardado](../ventas_etl/docs/demo_respaldo.json) y continuar con la siguiente acción. Si falla todo el entorno, usar `--solo-respaldo`.

## 5. Cierre (1 min)

Entrego una aplicación que carga Excel, explica rechazos, publica ventas y permite conciliar lo publicado contra el reporte. La demo cubre la respuesta normal y los casos en los que el servicio debe abstenerse o devolver un error. La decisión que sostengo es mantener las cifras vinculadas al cálculo y la ayuda vinculada a su fuente.

El registro contiene 9 decisiones vigentes. El siguiente paso es medir la transferencia con una persona nueva y priorizar las dudas que observe. Para producción, evaluaría el aislamiento del procesamiento y las pruebas de restauración con datos representativos. Quedo disponible para preguntas sobre el flujo, sus costos de operación y la evidencia.

## Diapositivas

| Nº | Parte | Contenido |
|---|---|---|
| 1 | Problema | VentasETL AI y la conciliación de ventas |
| 2 | Problema | La promesa verificable con el Excel de muestra |
| 3 | Arquitectura | El camino de una carga y de una consulta |
| 4 | Arquitectura | La respuesta documental conserva su fuente |
| 5 | Riesgos y límites | Riesgos de mayor residual y límites operativos |
| 6 | Demo | Siete pasos y plan B |
| 7 | Cierre | Evidencias, decisiones y siguiente validación |

Tecnologías verificadas: Python, FastAPI, Docker Compose, PostgreSQL, Gemini, React, pytest.
