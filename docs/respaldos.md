# Componentes de respaldo ante piezas incompletas

| Componente | Estado | Respaldo |
|---|---|---|
| Interfaz y API | Implementadas | No aplica |
| Recuperación del manual y datos de pedidos | Simulados por diseño | No aplica |
| Cliente Gemini de la cadena de soporte | Pendiente de integración | `ModeloRespaldo` |

El respaldo permite verificar la integración de la cadena de soporte cuando Gemini no está disponible. `ModeloRespaldo` implementa el contrato `generar(prompt)` de la cadena, devuelve texto y usa `SIN_INFORMACION` cuando falta contexto.

| Configuración | Resultado en `/salud` |
|---|---|
| `MODELO=simulado` (predeterminado) | HTTP 200 y `modelo_activo: simulado` |
| `MODELO=real` con Gemini no disponible y `PERMITIR_RESPALDO=0` | HTTP 503 y `modelo_activo: ninguno`, con el motivo |
| `MODELO=real` con Gemini no disponible y `PERMITIR_RESPALDO=1` | HTTP 200 y `modelo_activo: respaldo` |
| `MODELO=real` con Gemini disponible tras su integración | HTTP 200 y `modelo_activo: real` |

Sin permiso, una consulta válida de soporte devuelve HTTP 503 con código `modelo_no_disponible`. El control de salud de Docker usa `/salud` de la API. La interfaz tiene su propio control de salud y propaga el estado de la API en `/soporte/preguntar`.

El registro consulta `/salud` y escribe el modelo activo en la tabla de componentes. Si generas el registro en modo respaldo, anota en «Qué no se probó» que Gemini quedó sin probar y que los escenarios aprobados corresponden al respaldo.

Retira el respaldo de la ejecución cuando el cliente Gemini esté integrado en la cadena de soporte, `/salud` publique `real` y las tres pruebas de contrato del modelo real pasen sin omisiones.

## Verificación en PowerShell

1. Ejecuta `python -m pytest -q -rs`. Las tres pruebas de contrato de Gemini quedan omitidas mientras el cliente esté indisponible.
2. Arranca con respaldo para comprobar ambos recorridos.

   ```powershell
   $env:MODELO = 'real'
   $env:PERMITIR_RESPALDO = '1'
   docker compose up -d --build --wait
   curl.exe -s http://127.0.0.1:8000/salud
   python -m scripts.qa.ejecutar_escenarios
   python -m scripts.qa.ejecutar_escenarios --destino api
   python -m scripts.qa.registrar_ejecucion
   ```

   Espera `modelo_activo: respaldo`, 14 de 14 por cada recorrido y la fila `Modelo | respaldo` en el registro.

3. Cambia `$env:PERMITIR_RESPALDO = '0'` y ejecuta `docker compose up -d --wait --wait-timeout 120`. Espera que Docker indique que la API no está sana. Comprueba el 503 con `curl.exe -i http://127.0.0.1:8000/salud` y ejecuta `python -m scripts.qa.ejecutar_escenarios --destino api`. Deben pasar los dos escenarios de entrada inválida con HTTP 422. Los otros doce deben devolver HTTP 503.
4. Restaura el modo normal con `$env:MODELO = 'simulado'` y `docker compose up -d --wait`. Comprueba que `/salud` publique `simulado`.

## ❌ Errores frecuentes

- **Un respaldo que se activa solo.** Convierte un fallo visible en una mentira silenciosa. Que el permiso sea explícito.
- **Un respaldo sin la prueba de contrato.** Si incumple el contrato, sustituir la pieza real puede romper el siguiente componente.
- **No mostrar el modelo activo.** Nadie sabrá qué se probó. La salud debe decirlo.
- **Dejar el respaldo para siempre.** Sin condición de retiro, lo temporal se vuelve permanente.
- **Declarar el 14 de 14 como logro del modelo real.** La cifra es del respaldo, y el registro debe decirlo.
- **Guardar la clave en el compose para «probar rápido».** El compose se sube a Git. La clave va en `.env`, que está excluido.

## 🧠 Autochequeo

- ¿Por qué pedir el modelo real sin clave y sin permiso falla, en lugar de usar el respaldo?
- ¿Qué le pasaría a los compañeros que usan tu servicio si el respaldo se activara sin avisar?
- ¿Qué tiene que ocurrir para que puedas retirar el respaldo, y cómo lo sabrías?
