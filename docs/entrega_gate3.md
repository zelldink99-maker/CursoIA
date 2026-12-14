# Entrega Gate 3 de VentasETL AI

Puntos de entrada para el jurado. [Aplicación y arranque](../ventas_etl/README.md). [Video de puesta en marcha y pruebas](../ventas_etl/docs/puesta_en_marcha.webm). [Inventario completo del repositorio](inventario_gate3.md).

| Criterio de la rúbrica | Peso | Evidencia verificable |
|---|---:|---|
| Funcionamiento de punta a punta | 25 | [Verificador HTTP de VentasETL](../ventas_etl/verificar_demo.py), cuatro Excel de prueba, conciliación, idempotencia, exportaciones y programación. |
| IA, orquestación y RAG | 15 | [Proveedor Gemini](../ventas_etl/generative.py), [recuperación y citas](../ventas_etl/ayuda.py), [manual](../ventas_etl/docs/manual_operacion.md) y [código Gate 2](../src/GATE_2). El video muestra la ayuda documental y una consulta real en modo Gemini. |
| Backend con FastAPI y Docker | 15 | [API](../ventas_etl/app.py), [Compose](../ventas_etl/compose.yaml), [Dockerfile](../ventas_etl/Dockerfile) y [migraciones](../ventas_etl/migrations). |
| Problema, requerimientos y arquitectura | 10 | [Ficha funcional y diagrama ETL](../ventas_etl/docs/arquitectura_gate3.md), [decisiones](decisiones.md) y [ficha funcional de bloques anteriores](ficha_diseno_funcional.md). |
| QA y pruebas | 10 | [Matriz de pruebas](matriz_pruebas.md), [pruebas automatizadas](../tests), [pruebas de ayuda](../tests/test_ventas_etl_ayuda.py) y [pruebas del guion](../tests/parciales/test_guion.py). |
| Seguridad, riesgos y trazabilidad | 10 | [Registro de riesgos](matriz_riesgos_bloque43.md), [casos de entrada](../scripts/qa/ataques.py), [limitaciones](limitaciones.md) y [respaldo con identificadores de traza](../ventas_etl/docs/demo_respaldo.json). |
| Documentación técnica | 5 | [README de VentasETL](../ventas_etl/README.md), [referencia de API de bloques anteriores](api.md), [inventario](inventario_gate3.md) y [registro de transferencia](prueba_transferencia.md). |
| Demo y defensa | 10 | [Video desde una base vacía](../ventas_etl/docs/puesta_en_marcha.webm), [muestras Excel](../ventas_etl/fixtures) y [verificador HTTP](../ventas_etl/verificar_demo.py). |

Los pesos suman 100 puntos y el umbral de las imágenes es 60 puntos, equivalente a nota 4,0. La evidencia disponible cubre los ocho criterios ponderados. El material señala que las cuatro condiciones no compensables son una propuesta por confirmar. Los puntajes ilustrativos de la segunda imagen corresponden a su ejemplo y la nota de VentasETL queda a cargo del evaluador.

## Condiciones no compensables

| Condición | Evidencia de VentasETL | Estado |
| --- | --- | --- |
| **NC-1 · Punta a punta en contenedor** | Docker Compose con FastAPI y PostgreSQL, base vacía, cuatro Excel y verificación HTTP. | Ensayo técnico disponible. |
| **NC-2 · Endpoints funcionales y validados** | Salud, inicio de sesión, CSRF, carga, validación, publicación, reportes, chat y programaciones. [Contrato y rutas](../ventas_etl/docs/arquitectura_gate3.md). | Verificación HTTP disponible. |
| **NC-3 · Demo en vivo** | El video registra un recorrido reproducible. Si la condición se confirma, el evaluador debe observar el recorrido en vivo o autorizar expresamente el video como evidencia equivalente. | Pendiente de confirmación del evaluador. |
| **NC-4 · Sin credenciales ni datos reales** | Escáner de secretos, configuración de ejemplo y archivos de prueba sintéticos. La caracterización de los datos queda abierta a la revisión del evaluador. | Evidencia técnica disponible. |

Para la máxima calificación quedan por confirmar la defensa en vivo o su equivalencia, la revisión de datos por el evaluador y la transferencia de VentasETL a una persona nueva. La [prueba de transferencia](prueba_transferencia.md) documenta el protocolo del servicio CSV. Para VentasETL, la persona puede usar el README para iniciar Compose, comprobar salud, cargar la muestra, conciliar noviembre de 2026 y explicar los cuatro rechazos de la muestra con errores. Registra fecha, tiempos, preguntas y resultado cuando se realice.

## Resultados del ensayo técnico

- El video actualizado registra una respuesta exitosa de `gemini-3.5-flash` en el copiloto sobre los datos sintéticos de noviembre de 2026. La interfaz conserva los CLP 44.000 y las 3 órdenes calculadas localmente y muestra el indicador **Generado por Gemini**.
- El 14 de diciembre de 2026 se extrajo el ZIP de entrega y se inició desde esa copia con configuración generada, base vacía y Gemini deshabilitado. Pasó el verificador HTTP con los cuatro Excel. El escaneo de secretos de los archivos e imagen pasó sus cinco controles.
- Ese mismo día, la composición del servicio CSV pasó sus 14 escenarios de extremo a extremo y los 10 controles de API. El registro se regeneró con 359 pruebas aprobadas y 3 omitidas. La regla de vigencia del registro sigue pendiente porque el ensayo se ejecutó desde una copia de trabajo con cambios sin confirmar. El verificador de despliegue pasó 6 de 7 reglas y la revisión cruzada sigue pendiente.
- La suite reúne 359 pruebas aprobadas y 3 omitidas. El medidor aprueba sus ocho reglas.
- Los siete pasos pasaron contra los contenedores locales. Se provocó un fallo en el cuarto paso y el ejecutor mostró su respaldo antes de continuar.
- El verificador HTTP recorrió carga, validación, publicación, autenticación, filtros, exportaciones y programaciones. Cuatro identificadores de la captura HTTP coinciden con los eventos estructurados del contenedor.
- Los verificadores de decisiones, riesgos, matriz de pruebas y README completaron sus reglas. La revisión de secretos incluyó los archivos del repositorio y la imagen de la aplicación.
- En las pruebas con cifras ficticias, `gemini-3.5-flash` y `gemini-3.6-flash` agotaron el tiempo de espera y `gemini-3.8-flash` devolvió HTTP 503. La aplicación conservó las métricas y activó el respaldo local. La captura de la defensa incluye el 503 controlado por falta de configuración en una instancia aparte.

## Comprobaciones desde la raíz

```powershell
python -m scripts.documentacion.verificar_readme
python -m scripts.buscar_secretos
python -m scripts.entrega.medir_guion
python -m scripts.documentacion.verificar_decisiones
python -m scripts.qa.verificar_riesgos
python -m scripts.qa.verificar_matriz
python -m scripts.documentacion.generar_api_md --comprobar
python ventas_etl/demo_gate3.py --solo-respaldo
```

Para regenerar el inventario y el ZIP local, ejecuta `python -m scripts.entrega.preparar_entrega_gate3`. El archivo se genera en `entrega/VentasETL-Gate3.zip`. El paquete incluye las plantillas y excluye los archivos de entorno locales.

## Evidencia humana

El ensayo ejecutado por herramientas deja tiempos y respuestas reales de las instancias locales. La lectura cronometrada en voz alta, la revisión por otra persona y la sesión de transferencia se registran cuando participen sus lectores. El registro de transferencia conserva ese estado.
