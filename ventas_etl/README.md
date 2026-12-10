# VentasETL AI

Demo local en español de Chile para cargar Excel, validar ventas, consultar métricas en CLP y exportar reportes. El repositorio original y su servicio CSV conservan su propia ejecución. El chat de VentasETL reutiliza el reconocimiento de períodos en español del servicio anterior y consulta los datos procesados desde Excel.

## Arranque desde PowerShell

Desde la raíz del repositorio, con Docker Desktop iniciado:

```powershell
python ventas_etl/preparar.py
docker compose --env-file ventas_etl/.env -f ventas_etl/compose.yaml up -d --build --wait
```

Abre [VentasETL AI](http://127.0.0.1:8090/). Compose inicia PostgreSQL 17 y la aplicación aplica los archivos SQL versionados de `migrations/`. La base utiliza un volumen persistente y el puerto de PostgreSQL se mantiene en la red privada de Compose.

En el equipo preparado para la presentación, las credenciales de la cuenta local generada están en `.env.demo`. Consúltalas localmente desde el editor. Para crear una cuenta en otra instalación, ejecuta:

```powershell
docker compose --env-file ventas_etl/.env -f ventas_etl/compose.yaml exec app python db.py
```

Selecciona `administrador` para la primera cuenta. Desde Configuración puedes crear cuentas de operador o analista. Las contraseñas se guardan con Argon2id. El primer archivo `.env` se genera en el equipo y conserva la contraseña propia de su base.

Para detener y volver a iniciar los servicios conservando sus volúmenes:

```powershell
docker compose --env-file ventas_etl/.env -f ventas_etl/compose.yaml stop
docker compose --env-file ventas_etl/.env -f ventas_etl/compose.yaml up -d --wait
```

## Guion de presentación

1. En Inicio, muestra las ventas precargadas en el equipo de presentación. Con la muestra válida se esperan **$121.000**, **11 órdenes** y **$11.000 de ticket promedio**. Si partes con una instalación nueva, sube y publica primero `fixtures/ventas_demo.xlsx`.
2. Filtra desde el 1 hasta el 30 de noviembre de 2026. Se esperan **$44.000** y **3 órdenes**. En Reportes, abre el detalle y descarga el Excel y PDF bajo el mismo filtro.
3. Abre Chatbot y pregunta «¿Cuánto se vendió por región en noviembre de 2026?». El resultado identifica las ejecuciones que aportaron los datos. En Análisis con IA, genera un resumen comparativo con el período que quieras mostrar.
4. En ETL de ventas, sube `ventas_con_errores.xlsx` y pulsa **Validar**. Se esperan **2 filas aceptadas y 4 rechazadas**. Si solo vas a explicar el diagnóstico, termina en ese paso para mantener los totales anteriores.
5. Usa `ventas_columnas_incompletas.xlsx` para mostrar cómo se indica la falta de la columna región. En `ventas_varias_hojas.xlsx` cambia a la hoja **Alias** y mapea las columnas para obtener 4 filas aceptadas.
6. En Programaciones, elige una ejecución publicada, cambia su frecuencia o páusala. El horario se calcula en la zona de Santiago y la tarea revalida el archivo aprobado sin duplicar las ventas.

Las copias CSV en `fixtures/` sirven para revisar los datos de prueba. Hay un CSV por hoja. El formulario de carga de VentasETL acepta Excel. La muestra CSV que usa el repositorio original sigue en `data/`.

## Verificación técnica

En una instalación preparada con la cuenta de demostración y dedicada a estas muestras:

```powershell
python ventas_etl/verificar_demo.py
```

La verificación publica la muestra válida si todavía no existe. Comprueba las siete rutas, las cuatro cargas, la conciliación, el reintento, los filtros, el chat, las exportaciones y el ciclo de una programación. Está diseñada para la instalación de presentación con los totales indicados arriba.

## Alcance de la demo

La publicación es síncrona y transaccional. Cada ejecución conserva la hoja, el mapeo, el actor y los rechazos. Un bloqueo por organización serializa las publicaciones y la clave de negocio evita duplicados. La cuenta administradora permite crear usuarios, la de operador carga y programa y la de analista consulta resultados. La aplicación sirve el frontend y la API en el mismo origen y valida sesión, organización, permisos y token CSRF en las operaciones autenticadas que cambian datos.

El chat y los hallazgos funcionan localmente sobre métricas filtradas. Para habilitar las explicaciones de Gemini, copia `GEMINI_API_KEY` y `modeloIA` del `.env` de la raíz a `ventas_etl/.env` y vuelve a ejecutar el arranque de Compose. VentasETL envía a Gemini la intención reconocida y los agregados numéricos. Los nombres comerciales, archivos, preguntas originales y referencias a ejecuciones quedan en VentasETL. Si Gemini falla, se muestran los resultados calculados localmente. La pantalla de configuración indica el modo habilitado.

La demo usa CLP enteros, precios sin IVA y admite ventas completadas o pagadas. Los casos de devoluciones y anulaciones quedan fuera del cálculo. El PDF exporta el resumen y el Excel incluye resumen, región, producto y detalle.

La guía también describe un alcance de producción. Quedan pendientes el trabajador ETL aislado con cola y cancelación, un pronóstico con incertidumbre, detección de malware, retención y recuperación operativa, la separación de cuentas PostgreSQL y la revisión de seguridad del despliegue. El acceso actual es HTTP en localhost. Para otro entorno, se requiere configurar HTTPS y las cookies seguras.

## Límites y recuperación local

- El área de carga valida tamaño, tipo y estructura. Para Excel moderno también limita la expansión del ZIP, rechaza macros y vínculos externos detectables y usa solo valores ya calculados de las fórmulas. La carga de Excel binario usa el lector de valores de xlrd. Para archivos externos en producción falta la inspección de malware y aislamiento del lector.
- Los objetos se consultan por organización o por dueño de sesión. Los detalles de venta, los reportes, los rechazos y las operaciones administrativas pasan por la API autenticada. La auditoría registra la acción y el actor, sin incluir el texto del chat o el contenido del Excel.
- El volumen `postgres` guarda ventas, ejecuciones, usuarios y auditoría. El volumen `archivos` guarda los Excel de origen. Para conservar la demo entre sesiones basta con detener los contenedores. Un respaldo completo requiere los dos volúmenes y la configuración local. Comprueba una restauración en un proyecto Compose separado antes de usarla para recuperación.

