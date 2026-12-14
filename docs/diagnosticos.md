# Diagnóstico en vivo de una interfaz que no calza

La cadena simulada se consulta en `/soporte/consultas` de la API y
`/soporte/preguntar` de la interfaz. Las rutas de reportes post-ETL
conservan su contrato.

## Fallo 1 — Error 500 al consultar el manual

- **Síntoma.** La interfaz y la API devuelven el código `error_interno`.
- **Dónde se rompió.** `recuperar` entregó `contenido` donde el contrato exige `texto`.
- **Causa.** Se renombró un campo en el productor sin actualizar el contrato.
- **Arreglo.** Restaurar la clave `texto` en el recuperador.
- **Qué lo evita.** La validación en `ejecutar` y las pruebas en `test_contratos.py`.

## Pasos para reproducirlo

Haz el ejercicio en una copia de trabajo. En el diccionario devuelto por
`recuperar`, cambia solo la clave de salida `texto` por `contenido`.

1. Levanta la composición y comprueba la salud de ambos servicios.

   ```powershell
   docker compose up -d --build
   curl.exe -fsS http://localhost:8080/salud
   curl.exe -fsS http://localhost:8000/salud
   ```

2. Repite la pregunta por la interfaz y directamente por la API.

   ```powershell
   curl.exe -siG http://localhost:8080/soporte/preguntar --data-urlencode 'texto=Cual es el plazo para devolver?'
   $cuerpo = @{ pregunta = 'Cual es el plazo para devolver?' } | ConvertTo-Json -Compress
   $cuerpo | curl.exe -si http://localhost:8000/soporte/consultas -H 'Content-Type: application/json' --data-binary '@-'
   ```

3. Lee el registro de la API. El cliente recibe un 500 genérico. La guardia
   identifica a `recuperar` y describe el campo que falta y el que sobra.

   ```powershell
   docker compose logs --no-log-prefix api | Select-String 'no cumple su contrato'
   ```

4. Ejecuta el diagnóstico y las pruebas desde la raíz, sin Docker.

   ```powershell
   python -m scripts.qa.diagnostico
   python -m pytest tests/parciales -q --tb=no
   ```

   El script llama a las etapas por separado. Mostrará que `recuperar`
   entrega las claves `contenido` y `fuente`, y luego se detendrá en
   `construir_prompt` porque busca `texto`. La prueba de contrato del
   recuperador confirma quién se apartó del contrato.

5. Restaura `texto`, comprueba los cuatro pasos del diagnóstico y ejecuta
   la suite completa. Reconstruye la composición y repite la pregunta
   original por la interfaz. Debe devolver el plazo de 30 días y
   `["manual.pdf"]` como fuente.

## Errores frecuentes

- **Arreglar donde salta la excepción.** Compara la salida del productor
  con el contrato antes de modificar al consumidor.
- **Reiniciar antes de leer el registro.** Localiza la excepción y revisa
  qué componente produjo el dato que la disparó.
- **Depurar cada componente en Docker.** Desde el diagnóstico paso a
  paso, usa el script y pytest en tu máquina.
- **Cambiar un contrato en silencio.** Actualiza el productor, todos sus
  consumidores, la documentación y las pruebas en el mismo cambio.
- **Registrar el valor recibido.** Incluye el componente, la ubicación y
  el motivo del incumplimiento. Mantén fuera el contenido recibido.
- **Dar por resuelto tras la prueba parcial.** Repite la pregunta original
  por la interfaz después de reconstruir la composición.

## Autochequeo

- ¿Por qué la excepción aparece en `construir_prompt` si el defecto está
  en `recuperar`? ¿Qué salida te permitió identificarlo?
- ¿Qué regla usas para decidir si arreglas al productor o al consumidor?
- ¿Por qué `ContratoIncumplido` omite el valor recibido?
