# Verificación cruzada del despliegue

Revisor:
Repositorio revisado:
Fecha:
Se siguió únicamente: [por confirmar]

Parte de un clon nuevo y registra cada criterio como PASA o FALLA. Si
un paso te bloquea, anota el punto exacto y la salida. El autor observa
y registra el atasco para resolverlo después de la revisión. Comparte
evidencias sin valores de variables sensibles.

Completa la identidad del revisor, la fecha y el repositorio con rama y commit.
Si todas las instrucciones salieron del README, reemplaza `[por confirmar]`
por `README.md`.

## Resultado por criterio

Reemplaza cada `Pendiente` por `PASA - evidencia` o `FALLA - evidencia`, con
el comando ejecutado y el resultado observado.

- VC-1 (clon limpio): Pendiente
- VC-2 (configuración documentada): Pendiente
- VC-3 (arranque con un comando): Pendiente
- VC-4 (servicios sanos y alcanzables): Pendiente
- VC-5 (comportamiento verificable): Pendiente
- VC-6 (sin secretos y apagado limpio): Pendiente

## Hallazgos

Registra al menos un hallazgo por cada criterio en FALLA. Usa este formato,
con dos espacios antes de la decisión:

```text
- Hallazgo 1 (VC-1): pasos para reproducir y resultado observado
  Decisión: aceptado - motivo y acción
```

Las decisiones válidas son `aceptado`, `rechazado` y `aplazado`. Si se
corrige, repite la comprobación en un clon nuevo y anota el resultado.
Si la revisión no produjo hallazgos, escribe `Sin hallazgos` en una línea
de esta sección.

## Evidencia de la verificación local

El 2 de diciembre de 2026 se probó el despliegue en Docker Desktop desde
un clon local con los cambios pendientes aplicados y sin copiar `.env`.
Estos resultados corresponden a la prueba local. Los campos de revisión
entre pares se completan cuando un revisor independiente haga su prueba.

| Criterio relacionado | Comando o acción | Resultado observado |
| --- | --- | --- |
| VC-1 | Clonar el repositorio localmente y aplicar los cambios pendientes. | La copia de prueba contenía los archivos de entrega y arrancó sin un `.env` local. |
| VC-2 | `docker compose --env-file .env.example config --quiet` | Configuración válida. La API informó `sin clave` al arrancar con la plantilla. |
| VC-3 | `docker compose --env-file .env.example up -d --build --wait` | Compose construyó y levantó los dos servicios. |
| VC-4 | `docker compose --env-file .env.example ps` y consulta a la interfaz. | Ambos servicios quedaron en `healthy`. La interfaz devolvió un total de 300 y la fuente de datos esperada. |
| VC-5 | `python scripts/verificar_stack.py` | 7 de 7 comprobaciones y 14 de 14 casos HTTP. La consulta inválida devolvió HTTP 422. |
| VC-6 | `python scripts/buscar_secretos.py asistente-soporte/api:0.3`, `python scripts/buscar_secretos.py asistente-soporte/interfaz:0.1` y `docker compose --env-file .env.example down` | 5 de 5 comprobaciones por imagen. Compose eliminó los contenedores y la red de prueba. |
