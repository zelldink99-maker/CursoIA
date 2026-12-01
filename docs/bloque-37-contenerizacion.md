# Bloque 37 — Contenerizacion del servicio FastAPI

## Objetivo

Empaquetar el servicio de reportes post-ETL con su interprete, librerias y datos
en una imagen Docker reproducible. El contenedor no debe incluir secretos,
entornos virtuales, pruebas ni archivos generados.

## Archivos principales

- `Dockerfile`: receta que construye la imagen.
- `.dockerignore`: excluye archivos que no necesita el servicio en tiempo de ejecucion.
- `requirements-runtime.txt`: dependencias necesarias para iniciar la API.

La imagen usa `python:3.11-slim`, fija las versiones principales y ejecuta
Uvicorn como usuario sin privilegios.

## Construir y ejecutar

Con Docker Desktop abierto, desde la raiz del repositorio:

```console
docker build -t asistente-post-etl:1.0 .
docker run --rm --name asistente-post-etl -p 8000:8000 asistente-post-etl:1.0
```

Comprueba el servicio en otra terminal:

```console
curl http://127.0.0.1:8000/salud
python -m scripts.cliente_externo
```

El cliente externo debe obtener 14 de 14 casos. Para detener y eliminar el
contenedor:

```console
docker stop asistente-post-etl
```

Como se usa `--rm`, Docker elimina el contenedor al detenerlo.

## Comprobaciones

```console
docker --version
docker ps
docker images
docker ps -a
docker logs asistente-post-etl
```

Si Docker no encuentra el motor, inicia Docker Desktop y vuelve a ejecutar
`docker ps`. La imagen no debe contener `.env`, claves ni el directorio `venv`.

## Errores frecuentes a evitar

- **Escuchar en `127.0.0.1` dentro del contenedor:** El servicio arranca, pero
  nadie desde fuera puede llegar a él. Configura Uvicorn para escuchar en
  `0.0.0.0`, como en el `CMD` del [Dockerfile](../Dockerfile).
- **Copiar todo el proyecto antes de instalar las librerías:** Cada cambio de
  código invalida la caché y reinstala las dependencias. Copia primero
  `requirements-runtime.txt`, instala las librerías y copia el código después.
- **Olvidar `.dockerignore`:** El entorno virtual, el historial de Git y las
  claves pueden terminar dentro del contexto de construcción y de la imagen.
  Exclúyelos en `.dockerignore`.
- **Ejecutar como administrador:** Si no declaras otro usuario, el proceso
  puede ejecutarse como `root`. Crea y selecciona un usuario sin privilegios
  con `USER app`.
- **Confundir `EXPOSE` con publicar el puerto:** `EXPOSE` documenta el puerto
  que usa la imagen, pero no lo abre en el equipo. Publica el puerto al ejecutar
  el contenedor con `-p`, por ejemplo `-p 8000:8000`.
- **Usar la etiqueta `latest` en la imagen base:** La imagen puede cambiar con
  el tiempo. Fija una versión concreta en `FROM`, como `python:3.11-slim`.
