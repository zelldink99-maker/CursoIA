# Matriz de riesgos de gobernanza y seguridad

La matriz cubre la API post-ETL y el flujo RAG. Las valoraciones iniciales son estimaciones del proyecto. La probabilidad (P) y el impacto (I) se puntúan de 1 (mínimo) a 5 (máximo). Según el [Bloque 32](bloque-32-supervision-matriz.md), el nivel resulta de P × I: bajo (1–3), medio (4–8), alto (9–14) y crítico (15–25).

| Riesgo | Consecuencia | P | I | Nivel | Mitigación y criterio de revisión | Responsable propuesto |
| --- | --- | ---: | ---: | --- | --- | --- |
| Inyección de instrucciones en documentos RAG | El modelo sigue instrucciones del corpus y genera una respuesta indebida. | 4 | 5 | Crítico (20) | Filtrar documentos sospechosos y validar citas. Seguridad aprueba la reincorporación de fuentes descartadas antes de reindexar. | Seguridad y mantenimiento RAG |
| Exposición de datos sensibles en registros | Los registros exportados revelan preguntas, respuestas o credenciales. | 3 | 5 | Crítico (15) | Registrar métricas y eventos sin texto crudo. Privacidad revisa una muestra del JSONL antes de autorizar su exportación. | Privacidad |
| Publicación de un prompt sin revisión | Un cambio degrada la calidad o elude restricciones del asistente. | 3 | 4 | Alto (12) | Versionar por huella y exigir aprobación humana antes de activar una versión. Revisar el diff y las pruebas de regresión. | Responsable del producto |
| Respuesta con citas inválidas o fuentes desactualizadas | Se toman decisiones a partir de afirmaciones sin respaldo vigente. | 3 | 4 | Alto (12) | Validar las citas y la vigencia de las fuentes indexadas. El responsable del corpus revisa los resultados de recuperación antes del despliegue. | Responsable del corpus |
| Mezcla de trazas entre consultas simultáneas | Los eventos se atribuyen a otra consulta y dificultan la auditoría. | 2 | 4 | Medio (8) | Aislar el identificador con `ContextVar`. Verificar la correlación durante ejecuciones simultáneas y la restauración del contexto tras un fallo. | Mantenimiento RAG |
| Agotamiento de cuota o indisponibilidad del proveedor | Aumentan los costos o el servicio pierde disponibilidad. | 2 | 4 | Medio (8) | Supervisar latencia y consumo cuando el proveedor informe tokens. Verificar el comportamiento de respaldo y la respuesta ante indisponibilidad. | Operaciones |
| Datos post-ETL incompletos o duplicados | Los reportes pueden mostrar agregados incorrectos. | 2 | 3 | Medio (6) | Verificar conteos de filas procesadas y rechazadas, duplicados y valores faltantes con casos de prueba del reporte de calidad. | Responsable de datos |

Los responsables revisan las estimaciones con evidencia de pruebas o incidentes. Los riesgos altos y críticos requieren revisión humana antes de cerrar la evaluación o desplegar su mitigación.

Los riesgos de funcionamiento enlazados por identificador a las limitaciones del Bloque 45 se mantienen en la [matriz de riesgos verificada](matriz_riesgos_bloque43.md).
