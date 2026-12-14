# Bloque 44: verificar el README técnico

Esta actividad comprueba dos cosas distintas: que el README concuerde con los
archivos del repositorio y que sus instrucciones funcionen en un clon limpio.
La primera validación usa la carpeta de trabajo; la prueba en frío usa lo que
Git tiene guardado en el último commit.

## Comprobaciones locales

Desde la raíz, con el entorno virtual activo:

```console
python -m scripts.documentacion.verificar_readme
python -m scripts.documentacion.contar_friccion --readme README.md
python -m pytest tests/parciales/test_readme.py -q
```

`scripts/documentacion/verificar_readme.py` evalúa ocho reglas:

1. Están las diez secciones que pide el diario de fricción.
2. Las variables leídas por el servicio y Gate 2 están declaradas en
   `.env.example`, documentadas y etiquetadas como secreto o configuración.
3. Los comandos Python, las instalaciones y las copias de archivos apuntan a
   módulos o archivos existentes.
4. Las rutas citadas en código existen en el proyecto; no se acepta una lista
   vacía.
5. Los puertos de loopback del README coinciden con `compose.yaml`.
6. El README no contiene una clave reconocible ni un valor de secreto.
7. La versión de Python descrita coincide con la imagen del `Dockerfile`.
8. La suite termina bien cuando se ejecuta con `python -m pytest -q`.

El número de pruebas no se fija en la documentación: puede cambiar al añadir
casos. La salida de pytest es la evidencia vigente.

## Prueba en frío

`scripts/entrega/probar_en_frio.py` clona el último commit en una carpeta temporal, sigue los
comandos de instalación del README, ejecuta las pruebas indicadas, inicia
Uvicorn y consulta el endpoint local de reportes. La prueba configura el modo
simulado y no necesita Docker, Gemini ni una clave.

Antes de ejecutarla, guarda en un commit los cambios que quieres probar. El
clon no incluye archivos modificados o nuevos que solo estén en tu carpeta.
Comprueba también que el puerto 8000 esté libre:

```console
git status --short
python -m scripts.entrega.probar_en_frio
```

Si la regla local da 8 de 8 pero la prueba en frío falla al instalar, compara el
README del clon con el de trabajo. Una diferencia suele indicar que el README o
los requisitos no llegaron al commit. No crees un commit solo para hacer pasar
la prueba: guarda los cambios que realmente deben formar parte de la entrega.

## Fallos que deben detectarse

- Si una variable aparece en el código pero no en `.env.example` o en la
  sección de configuración, falla README-2.
- Si un comando apunta a un script que no existe, falla README-3.
- Si una ruta citada no existe —o el README no cita ninguna—, falla README-4.
- Si cambia un puerto publicado en `compose.yaml` y no se actualiza el README,
  falla README-5.
- Una clave pegada en la documentación hace fallar README-6.
- Si cambia la versión base del `Dockerfile` y el README queda desactualizado,
  falla README-7.
- Si el README no incluye comandos o rutas, las reglas 3 y 4 fallan en lugar de
  aprobar una comprobación vacía.

## Errores frecuentes y autochequeo

- **El verificador pasa y el clon falla:** el primero lee el directorio de
  trabajo; el segundo lee el commit. Revisa si los cambios que validaste están
  guardados en Git.
- **Un README copiado de otro proyecto no pasa:** sus variables, puertos,
  versión y rutas no corresponden a este repositorio. Corrige el contenido
  usando las fuentes reales, no los resultados esperados de otro ejemplo.
- **No pegues una clave real para ilustrar la configuración:** deja el nombre
  de la variable y un valor vacío en `.env.example`.
- **No publiques cifras de pruebas que envejecen:** describe el comando y usa
  su salida para registrar el recuento actual.

La regla de puertos es README-5. Los cambios de nombre o alcance de variables
se comprueban en README-2, que compara `.env.example`, las lecturas en el código
y la sección de configuración.

Estas herramientas validan consistencia y ejecución básica; no juzgan si el
README se entiende, no sustituyen una revisión por otra persona y no ejecutan
Docker.
