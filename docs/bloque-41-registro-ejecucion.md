# Registro de una ejecución completa documentada (Bloque 41)

El registro separa hechos medibles de criterio manual. El script reescribe solo
la zona limitada por `<!-- AUTO:INICIO -->` y `<!-- AUTO:FIN -->`; las secciones
manuales posteriores a `AUTO:FIN` se conservan entre ejecuciones.

## Archivos

- `registrar_ejecucion.py`: genera `docs/registro_ejecucion.md`.
- `docs/registro_ejecucion.md`: evidencia automática y notas manuales.
- `docs/bitacora_ajustes.md`: fuente resumida de las iteraciones.

## Uso

```powershell
git status --short
docker compose up -d --wait
python registrar_ejecucion.py
```

El registro identifica el commit actual, los cambios sin confirmar, las
imágenes, las pruebas, los escenarios y el modo declarado de cada componente.

Edita únicamente las secciones manuales bajo `AUTO:FIN`:

- Qué se observó.
- Qué no se probó.
- Siguiente paso.

Ejecuta el generador otra vez para comprobar que esas notas permanecen.
No ejecutes el registro si la solución no responde ni si el texto generado
parece contener una clave o una asignación secreta.
