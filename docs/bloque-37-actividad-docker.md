# Bloque 37 — Actividad práctica: construye y verifica tu imagen

## Objetivo

Construir la imagen del servicio de reportes post-ETL y verificar tanto sus
reglas de configuración como el contenedor real: endpoint de salud, usuario
sin privilegios, ausencia de secretos, casos HTTP y `HEALTHCHECK`.

## Prerrequisitos

- Docker Desktop o Docker Engine instalado y en ejecución.
- El servicio local y sus 14 casos aprobados.
- El entorno del proyecto activado y sus dependencias instaladas con
  `python -m pip install -r requirements.txt`. Este archivo ya incluye
  `httpx2`, que usa el verificador de imagen.
- El puerto 8099 disponible para la verificación temporal.

Todos los comandos se ejecutan desde la raíz del repositorio. Comprueba que
el motor responde:

```console
docker ps
docker info --format "{{.ServerVersion}}"
```

Si aparece un error de conexión al motor, inicia Docker Desktop o el servicio
de Docker y repite la comprobación.

## Archivos de la actividad

- `Dockerfile`: instala las dependencias de ejecución antes de copiar el
  servicio, ejecuta como usuario `app`, declara `HEALTHCHECK` y enlaza Uvicorn
  a `0.0.0.0`.
- `.dockerignore`: excluye `.env`, `.git`, entornos virtuales, pruebas y otros
  archivos que no se necesitan en la imagen.
- `requirements-runtime.txt`: dependencias mínimas que necesita la API.
  `requirements.txt` conserva las dependencias completas del proyecto y las
  herramientas de prueba; no se reemplaza por los requisitos de runtime.
- `scripts/verificar_dockerfile.py`: comprueba siete reglas estáticas antes de
  construir la imagen.
- `scripts/verificar_imagen.py`: inicia un contenedor temporal en el puerto
  8099, comprueba seis criterios y lo elimina al finalizar.

## Paso 1: comprobar el Dockerfile

```console
python -m scripts.verificar_dockerfile
```

El resultado esperado es `7 de 7 reglas cumplidas`. El verificador comprueba:

1. Imagen base con etiqueta de versión, no `latest`.
2. Requisitos copiados e instalados antes del código.
3. Uvicorn escuchando en `0.0.0.0`.
4. Usuario final distinto de `root`.
5. Ausencia de variables `ENV` o `ARG` con nombres típicos de secretos.
6. `.dockerignore` excluye `.env`, `.git` y `.venv`.
7. Existe una instrucción `HEALTHCHECK`.

## Paso 2: construir y ejecutar la imagen

Construye una versión explícita de la imagen:

```console
docker build --progress=plain -t asistente-post-etl:1.0 .
docker images asistente-post-etl
```

Si quieres ejecutar el servicio de forma manual en el puerto 8000, primero
comprueba `docker ps -a`. Si ya existe un contenedor llamado `soporte` que
quieres reemplazar, elimínalo explícitamente con `docker rm -f soporte`. Luego:

```console
docker run -d --name soporte -p 8000:8000 asistente-post-etl:1.0
docker ps
curl http://127.0.0.1:8000/salud
```

Confirma que el estado muestre `(healthy)`. Para dejar libre el nombre y el
puerto al terminar la demostración:

```console
docker rm -f soporte
```

## Paso 3: verificar la imagen automáticamente

El verificador usa un nombre de contenedor único y el puerto `8099`; no borra
ni modifica el contenedor manual `soporte`. Asegúrate de que el puerto 8099
esté disponible:

```console
python -m scripts.verificar_imagen asistente-post-etl:1.0
```

Debe terminar con `6 de 6 comprobaciones cumplidas`. Comprueba que la imagen
existe, que `/salud` responde, que el usuario no es root, que no hay secretos
ni directorios sensibles bajo `/app`, que pasan los 14 casos HTTP y que el
estado del `HEALTHCHECK` es `healthy`. El contenedor temporal se elimina
automáticamente incluso si falla una comprobación.

## Errores frecuentes en esta actividad

- **Verificar solo que el contenedor responde:** Puede funcionar y seguir
  corriendo como `root`, con claves dentro o sin `HEALTHCHECK`. Ejecuta ambos
  verificadores.
- **Copiar todo el proyecto con `COPY . .`:** Puede incluir `.env`, `.git` o
  datos sensibles. Mantén copias explícitas de las carpetas necesarias y
  actualiza `.dockerignore`.
- **Escribir claves en el `Dockerfile`:** `ENV` o `ARG` pueden dejar secretos
  asociados a la imagen. No agregues claves; su entrega al arrancar se cubre
  en el Bloque 38.
- **Usar `latest` o etiquetas flotantes:** Dificulta reproducir y rastrear la
  imagen. Usa una etiqueta de versión explícita.
- **Dejar contenedores viejos:** Pueden ocupar nombres y puertos. Revisa
  `docker ps -a` y elimina solo el contenedor que quieras reemplazar mediante
  `docker rm -f <nombre>`.
- **No verificar después de un cambio:** Las imágenes no cambian al editar el
  código. Reconstruye y vuelve a ejecutar los verificadores después de cada
  modificación relevante.

## Problemas comunes

- **Falla DF-2:** Copia el archivo de requisitos antes de instalar y copia el
  código después.
- **Falla DF-3:** Agrega `--host 0.0.0.0` al comando de Uvicorn.
- **Falla DF-6:** Comprueba que `.dockerignore` exista en la raíz y excluya los
  archivos sensibles.
- **Falla IMG-1:** Construye la etiqueta indicada o pásale al verificador el
  nombre correcto de imagen.
- **Falla IMG-2:** Revisa `docker logs <contenedor>` y confirma el host y puerto
  internos.
- **Falla IMG-3 o IMG-6:** Asegura que `USER app` y `HEALTHCHECK` estén
  declarados en el Dockerfile; reconstruye la imagen.
- **El puerto 8099 está ocupado:** Detén únicamente el proceso o contenedor que
  lo esté usando, o libera el puerto antes de volver a ejecutar el verificador.
- **No se encuentra `httpx2`:** Activa el entorno virtual del proyecto e instala
  `requirements.txt`.
