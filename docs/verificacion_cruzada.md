# Verificación cruzada del despliegue

- Revisor y fecha:
- Repositorio, rama y commit:
- Instrucciones seguidas: README.md

Parte de un clon nuevo y registra cada criterio como PASA o FALLA. Si
un paso te bloquea, anota el punto exacto y la salida. El autor observa
y registra el atasco para resolverlo después de la revisión. Comparte
evidencias sin valores de variables sensibles.

| Criterio | Qué verificar | Resultado | Comando y evidencia |
| --- | --- | --- | --- |
| VC-1 Clon limpio | Ambas imágenes construyen desde el clon nuevo. | Pendiente | |
| VC-2 Configuración documentada | La plantilla y el README explican las variables y sus valores por defecto. | Pendiente | |
| VC-3 Arranque con un comando | Compose levanta la API y la interfaz siguiendo el README. | Pendiente | |
| VC-4 Servicios sanos y alcanzables | Ambos están sanos y responden en las direcciones documentadas. | Pendiente | |
| VC-5 Comportamiento verificable | El verificador ejecuta la tabla de casos y comprueba la comunicación entre servicios. | Pendiente | |
| VC-6 Secretos y apagado | El verificador de secretos pasa para ambas imágenes y el apagado limpia el proyecto. | Pendiente | |

## Hallazgos

Por cada hallazgo, registra el criterio, los pasos para reproducirlo, la
evidencia y la decisión del autor (aceptado, rechazado o aplazado) con su
motivo. Si se corrige, repite la comprobación en un clon nuevo y anota el resultado.
