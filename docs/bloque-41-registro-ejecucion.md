# Registro de una ejecución completa documentada (Bloque 41)

El registro separa hechos medibles de criterio manual. El script reescribe solo
la zona limitada por `<!-- AUTO:INICIO -->` y `<!-- AUTO:FIN -->`; las secciones
manuales posteriores a `AUTO:FIN` se conservan entre ejecuciones.

## Archivos

- `scripts/qa/registrar_ejecucion.py`: genera `docs/registro_ejecucion.md`.
- `docs/registro_ejecucion.md`: evidencia automática y notas manuales.
- `docs/bitacora_ajustes.md`: fuente resumida de las iteraciones.

## Uso

```powershell
git status --short
docker compose up -d --wait
python -m scripts.qa.registrar_ejecucion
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

## Verificación de la entrega

Con el código confirmado y la composición levantada en el modo que vayas a
registrar, ejecuta desde la raíz:

```powershell
python -m scripts.qa.verificar_ejecucion
python -m scripts.qa.registrar_ejecucion
python -m scripts.qa.verificar_registro
```

El primer verificador debe aprobar las cinco comprobaciones de la ejecución.
El generador actualiza la zona automática. Revisa después las tres secciones
manuales. Si se utilizó el [respaldo](respaldos.md), nombra el componente y
la palabra «respaldo» en «Qué no se probó».

El verificador del registro funciona con los servicios apagados. Devuelve
código de salida 0 si aprueba las seis reglas y 1 cuando alguna falla.
REG-3 permite cambios posteriores en `docs/` y detecta cambios de código
confirmados, preparados o pendientes.
