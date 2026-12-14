# 📊 VentasETL AI — De Excel a reportes de ventas trazables

![Gate 3](https://img.shields.io/badge/entrega-Gate%203-blue)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![PostgreSQL 17](https://img.shields.io/badge/PostgreSQL-17-4169E1)

> Aplicación local en español de Chile para transformar planillas de ventas en datos validados, indicadores en pesos chilenos y reportes reproducibles.

[Entrega y rúbrica](../docs/entrega_gate3.md) · [Manual de operación](docs/manual_operacion.md) · [Video de puesta en marcha](docs/puesta_en_marcha.webm)

| 📥 Operación | 📊 Análisis | 🔎 Evidencia |
| --- | --- | --- |
| Importa Excel, corrige el mapeo y revisa los rechazos antes de publicar. | Consulta ventas en CLP por período, región o categoría y exporta Excel o PDF. | Rastreable por ejecución de carga, filtros, auditoría y citas del manual. |

**Importar → Validar → Publicar → Conciliar → Explicar**

## 1. Problema de negocio y propuesta de valor

Los operadores reciben planillas con distintos nombres de columnas, varias hojas y filas incompletas. Cuando el analista consolida esos archivos a mano, debe volver a revisar importes, duplicados y filtros cada vez que cambia el período.

VentasETL permite al operador seleccionar y mapear una hoja, revisar los rechazos y publicar las filas válidas. El analista puede aplicar el mismo filtro al panel, al detalle y a las exportaciones, y consultar las ejecuciones de origen. Así puede explicar tanto qué ventas integran un total como por qué ciertas filas quedaron fuera.

Una fila representa una línea de venta. Una orden puede contener varias líneas, así que el total de órdenes cuenta identificadores de venta distintos. Con la muestra completa, **12 filas publicadas producen 11 órdenes y CLP 121.000**. Al elegir noviembre de 2026 se obtienen **3 órdenes y CLP 44.000**. El mismo filtro sirve para abrir las líneas que componen esa cifra.

## 2. Arquitectura de la aplicación

### 🏗️ Del archivo al panel y al copiloto

```mermaid
flowchart TB
    Excel["Entrada · Excel .xlsx o .xls"] --> UI
    subgraph CORE["Docker Compose · VentasETL"]
        UI["React · carga, panel, reportes y copiloto"] --> API["FastAPI · sesión, roles, CSRF y traza"]
        API -->|Carga y publicación| ETL["ETL · hoja, mapeo, validación y publicación"]
        ETL --> Files[("Volumen · libros de origen")]
        ETL --> DB[("PostgreSQL 17 · ventas, ejecuciones y auditoría")]
        API -->|Consulta comercial| SQL["Filtros, agregados y comparación mensual"]
        DB --> SQL
        SQL --> Output["Panel, detalle, Excel y PDF"]
        SQL --> Chat["Copiloto · cifras y ejecuciones de origen"]
        API -->|Consulta de ayuda| Help["Recuperación por secciones del manual"]
        Manual["Manual versionado"] --> Help
        Help --> Cite["Respuesta citada o abstención"]
    end
    SQL -->|Intención y agregados| Gemini["Gemini · narrativa opcional"]
    Gemini -->|Explicación| Chat
    classDef ingress fill:#17304a,stroke:#60a5fa,color:#f8fafc
    classDef processing fill:#103d39,stroke:#5eead4,color:#f8fafc
    classDef data fill:#312e58,stroke:#a5b4fc,color:#f8fafc
    classDef output fill:#473016,stroke:#fbbf24,color:#f8fafc
    class Excel,UI,API ingress
    class ETL,SQL,Help processing
    class Files,DB,Manual data
    class Output,Chat,Cite,Gemini output
```

La **extracción** abre el libro y presenta una vista previa de la hoja. La **transformación** aplica el mapeo, valida fechas e importes y conserva el número de fila de cada rechazo. La **carga** ocurre cuando el operador publica. En ese punto, PostgreSQL registra las ventas aceptadas y la ejecución que permite rastrearlas. Las programaciones revalidan el archivo aprobado y conservan su historial.

| Componente | Responsabilidad |
| --- | --- |
| [web/](web/) | Interfaz React y TypeScript para panel, carga, reportes, copiloto y configuración. |
| [app.py](app.py) | API, sesiones, permisos, publicación, auditoría y programaciones. |
| [etl.py](etl.py) | Lectura de Excel, normalización de fechas e importes y validación por fila. |
| [db.py](db.py) y [migrations/](migrations/) | Conexión a PostgreSQL, migraciones versionadas y alta local de cuentas. |
| [analytics.py](analytics.py) | Agregados, comparación mensual y exportaciones Excel y PDF. |
| [generative.py](generative.py) y [ayuda.py](ayuda.py) | Narrativas opcionales con Gemini y recuperación léxica del manual con citas. |
| [compose.yaml](compose.yaml) y [Dockerfile](Dockerfile) | Imagen multietapa con Node.js 22 y Python 3.12, volúmenes persistentes y arranque con PostgreSQL 17. |

La publicación es síncrona y transaccional. Cada ejecución conserva hoja, mapeo, actor y rechazos. Un bloqueo por organización ordena las publicaciones concurrentes y la clave de venta y línea evita duplicados dentro de la organización. Repetir la misma publicación reutiliza la ejecución.

El rol **administrador** gestiona usuarios y auditoría. El **operador** carga, publica y configura programaciones. El **analista** consulta resultados, reportes y el copiloto. En las rutas correspondientes, FastAPI comprueba sesión, organización, rol y token CSRF. [Ficha funcional](docs/arquitectura_gate3.md) · [Decisiones D-08 y D-09](../docs/decisiones.md).

## 3. Instalación reproducible con Docker

Necesitas Git, Python 3.12 recomendado para los scripts locales, Docker con Compose y el puerto local `8090` libre. La primera compilación descarga imágenes y dependencias. Desde PowerShell, con Docker iniciado, ejecuta:

```powershell
git clone https://github.com/zelldink99-maker/CursoIA.git
cd CursoIA
python ventas_etl/preparar.py
docker compose --env-file ventas_etl/.env -f ventas_etl/compose.yaml up -d --build --wait
```

Si ya tienes el repositorio, ejecuta los dos últimos comandos desde su raíz. Abre [VentasETL AI](http://127.0.0.1:8090/) y comprueba que [la ruta de salud](http://127.0.0.1:8090/api/v1/salud) devuelve `estado: ok`. Al arrancar, la aplicación aplica las migraciones. PostgreSQL queda en la red privada de Compose.

Para crear la primera cuenta en una instalación vacía, ejecuta:

```powershell
docker compose --env-file ventas_etl/.env -f ventas_etl/compose.yaml exec app python db.py
```

Selecciona `administrador` para la primera cuenta. Desde Configuración puedes crear cuentas de operador o analista. Las contraseñas se guardan con Argon2id. El primer archivo `.env` se genera en el equipo y conserva la contraseña propia de su base.

Para ejecutar los verificadores de la demo en una instalación nueva, registra la cuenta recién creada. El asistente te pide la contraseña de forma interactiva:

```powershell
python ventas_etl/preparar_demo.py
```

Para detener y volver a iniciar los servicios conservando sus volúmenes:

```powershell
docker compose --env-file ventas_etl/.env -f ventas_etl/compose.yaml stop
docker compose --env-file ventas_etl/.env -f ventas_etl/compose.yaml up -d --wait
```

### Configuración

Consulta [la plantilla de VentasETL](.env.example) para ver las variables editables. Para una instalación nueva, `preparar.py` genera el archivo local con la contraseña de PostgreSQL. Los archivos de credenciales locales quedan excluidos de Git y del contexto Docker.

| Variable en `ventas_etl/.env` | Uso |
| --- | --- |
| `VENTAS_DB_PASSWORD` | Secreto local generado por `preparar.py`. El script conserva el archivo si ya existe. |
| `VENTAS_HTTP_PORT` | Puerto del equipo anfitrión. Compose usa `8090` por omisión. El asistente de la cuenta demo usa ese puerto. El verificador HTTP admite otra URL mediante `VENTAS_DEMO_URL`. |
| `GEMINI_API_KEY` y `modeloIA` | Credencial y modelo opcionales para las explicaciones. Agrega los valores al archivo local y vuelve a aplicar Compose. |

Compose configura `VENTAS_DB_HOST=db` y `VENTAS_DATA=/datos` dentro del contenedor. El verificador lee `VENTAS_DEMO_URL` del entorno desde el que se ejecuta. La demo local usa HTTP en loopback. Si se prepara un despliegue HTTPS, existe la opción `VENTAS_SECURE_COOKIE` en la aplicación, que requiere configurarse en el entorno del contenedor.

### Comprobar y diagnosticar el arranque

```powershell
docker compose --env-file ventas_etl/.env -f ventas_etl/compose.yaml ps
docker compose --env-file ventas_etl/.env -f ventas_etl/compose.yaml logs --tail 50 app db
Invoke-RestMethod -Uri http://127.0.0.1:8090/api/v1/salud
Invoke-RestMethod -Uri http://127.0.0.1:8090/openapi.json
```

`ps` muestra el estado de la aplicación y PostgreSQL. Si el puerto está ocupado, ajusta `VENTAS_HTTP_PORT` y usa ese puerto en la URL. FastAPI publica el contrato en `/openapi.json`. Las operaciones protegidas usan la sesión obtenida en `POST /api/v1/auth/login` y las mutaciones autenticadas requieren `X-CSRF-Token`. El [verificador HTTP](verificar_demo.py) muestra ese flujo completo con la cuenta sintética.

## 4. Entrada, salida y demostración

El formulario acepta libros `.xlsx` y `.xls` de hasta 20 MiB. La primera fila de la hoja contiene los encabezados. Puedes mapear nombres del archivo a los campos que espera el ETL.

| Campos | Regla |
| --- | --- |
| `id_venta`, `id_producto`, `categoria`, `region` | Obligatorios y con valor en cada fila. |
| `fecha` | Fecha de Excel, ISO `AAAA-MM-DD` o día, mes y año con barras o guiones. |
| `cantidad`, `precio_unitario_clp` | Enteros. Cantidad positiva y precio unitario desde cero. |
| `id_linea` | Opcional. Si se mapea, debe tener valor en cada fila. Permite distinguir varias líneas de una venta. |
| `descuento_clp`, `estado` | Opcionales. El descuento vacío equivale a cero. Se admiten estados vacíos, completada y pagada. |

La venta neta por línea se calcula como **cantidad × precio unitario − descuento**, en CLP enteros y con precios sin IVA en la demo. Las órdenes cuentan identificadores de venta distintos. Por ejemplo, la fila `D01` de la [muestra](fixtures/ventas_demo.csv) contiene 2 unidades a CLP 5.000 y descuento cero. Aporta **CLP 10.000** a su período, noviembre de 2025.

| Muestra sintética | Resultado esperado |
| --- | --- |
| [ventas_demo.xlsx](fixtures/ventas_demo.xlsx) | CLP 121.000 y 11 órdenes en todo el archivo. CLP 44.000 y 3 órdenes en noviembre de 2026. |
| [ventas_con_errores.xlsx](fixtures/ventas_con_errores.xlsx) | 2 filas aceptadas y 4 rechazadas en la revisión. |
| [ventas_columnas_incompletas.xlsx](fixtures/ventas_columnas_incompletas.xlsx) | La validación pide completar el campo región. |
| [ventas_varias_hojas.xlsx](fixtures/ventas_varias_hojas.xlsx) | La hoja Alias, con sus columnas mapeadas, devuelve 4 filas aceptadas. |

### Video de puesta en marcha y pruebas funcionales

El [video de VentasETL desde cero](docs/puesta_en_marcha.webm) dura aproximadamente 1 min 53 s. Empieza en una instalación aislada con la base recién creada y termina con una consulta real a Gemini en la instancia local configurada. Usa capturas de la aplicación en ejecución y explicaciones escritas en español.

1. **0:00 · Introducción.** Presenta el problema de las planillas de ventas y el objetivo del ETL.
2. **0:06 · Puesta en marcha.** Muestra los comandos para obtener el proyecto, iniciar Docker Compose y crear la primera cuenta administradora. El historial aparece vacío antes de la primera carga.
3. **0:38 · Camino feliz.** Carga, valida y publica un Excel sintético. Revisa el panel, el detalle, las opciones de exportación, la ayuda del copiloto y la pantalla de programaciones.
4. **1:12 · Casos de borde y fallas.** Revisa filas rechazadas y un archivo con una columna obligatoria ausente. El video registra la respuesta HTTP 503 del diagnóstico local sin Gemini y menciona los fallos del proveedor observados en el ensayo anterior.
5. **1:37 · Consulta real a Gemini.** El copiloto consulta noviembre de 2026, muestra **Generado por Gemini** y conserva los **CLP 44.000 y 3 órdenes** calculados por VentasETL.

### Recorrido ampliado de la aplicación

1. En **ETL de ventas**, sube, valida y publica `fixtures/ventas_demo.xlsx`. En una base dedicada a esa muestra, el resumen de **Reportes** sin filtros muestra **$121.000**, **11 órdenes** y **$11.000 de ticket promedio**.
2. Filtra desde el 1 hasta el 30 de noviembre de 2026. Se esperan **$44.000** y **3 órdenes**. En Reportes, abre el detalle y descarga el Excel y PDF bajo el mismo filtro.
3. Abre Chatbot y pregunta «¿Cuánto se vendió por región en noviembre de 2026?». El resultado identifica las ejecuciones que aportaron los datos. En Análisis con IA, genera un resumen comparativo con el período que quieras mostrar.
4. En ETL de ventas, sube `ventas_con_errores.xlsx` y pulsa **Validar**. Se esperan **2 filas aceptadas y 4 rechazadas**. Si solo vas a explicar el diagnóstico, termina en ese paso para mantener los totales anteriores.
5. Usa `ventas_columnas_incompletas.xlsx` para mostrar cómo se indica la falta de la columna región. En `ventas_varias_hojas.xlsx` cambia a la hoja **Alias** y mapea las columnas para obtener 4 filas aceptadas.
6. En Programaciones, elige una ejecución publicada, cambia su frecuencia o páusala. El horario se calcula en la zona de Santiago y la tarea revalida el archivo aprobado sin duplicar las ventas.

Las copias CSV en `fixtures/` sirven para revisar los datos de prueba. Hay un CSV por hoja. El formulario de carga de VentasETL acepta Excel. La muestra CSV que usa el repositorio original sigue en `data/`.

### Panel, copiloto y análisis

En **Inicio**, elige el mes analizado y el mes de comparación. Los indicadores y el ranking se calculan con los mismos filtros de región y categoría. Pulsa una barra diaria o una fila del ranking para abrir el detalle de las ventas correspondientes. **Explicar cambio** abre el copiloto con el resultado de la comparación. Una repregunta como «¿Y solo en Biobío?» conserva el período y ajusta la región si está disponible.

En **Análisis con IA**, **Generar informe ejecutivo** prepara un borrador editable que se descarga como texto con cifras y fuentes. En **ETL de ventas**, después de validar una hoja, **Explicar resultado de la carga** agrupa los rechazos y propone qué revisar. Las acciones muestran si Gemini generó el texto o si la aplicación respondió con los datos locales.

El flujo visual de ETL sigue la recepción, lectura, mapeo y validación del archivo. Si reconoce las columnas obligatorias, sugiere el mapeo y valida automáticamente. Puedes cambiar la selección y volver a validar. **Publicar ventas** confirma la última etapa. El flujo respeta la preferencia de movimiento reducido del sistema.

En **Copiloto** puedes elegir preguntas de ejemplo de ventas, comparación y uso del manual. Por ejemplo, «Compara noviembre de 2026 con octubre de 2026» activa una consulta comparativa y conserva las cifras calculadas junto a la explicación y la traza.

## 5. Manejo de errores, trazabilidad y API

| Escenario | Comportamiento observable |
| --- | --- |
| Archivo vacío o mayor que el límite | HTTP 413 en la carga. |
| Extensión incorrecta o libro inválido o restringido | HTTP 422 en la carga. |
| Mapeo incompleto o ambiguo | La validación pide completar o corregir las columnas. |
| Fila con fecha inválida, importe fuera de rango o clave duplicada | Se informa el número de fila y el motivo para corregir la planilla. |
| Sesión ausente o permiso insuficiente | HTTP 401 o 403 según el caso. Una mutación autenticada con token CSRF inválido recibe 403. |
| Gemini sin configurar | El diagnóstico autenticado con `requerir_gemini=true` devuelve 503. Las métricas y la operación local siguen disponibles. |
| Gemini configurado con fallo de proveedor o respuesta editorial inválida | La aplicación conserva la evidencia calculada y puede presentar el texto en modo respaldo. |

Los errores HTTP incluyen `codigo`, `mensaje` y `trace_id`. El encabezado `X-Trace-Id` permite correlacionar la petición con el log técnico. El historial de chat se guarda bajo la cuenta que lo creó y una sesión puede eliminarse desde la aplicación. Consulta el [contrato OpenAPI desplegado](http://127.0.0.1:8090/openapi.json) y la [referencia de rutas](docs/arquitectura_gate3.md#api-de-la-aplicación).

## 6. Copiloto, ayuda documental e IA

Las consultas de ventas reconocen períodos en español y usan agregados de PostgreSQL. El resultado conserva los filtros y la procedencia de las cifras. Si Gemini está habilitado, el proveedor recibe la intención reconocida y agregados numéricos para redactar la explicación. Los nombres comerciales, archivos, preguntas originales y referencias a ejecuciones permanecen en la aplicación.

El prefijo `ayuda:` activa la búsqueda léxica por secciones del manual. La salida cita archivo y sección cuando encuentra evidencia y se abstiene si la búsqueda queda sin respaldo. El texto generativo puede contener errores de interpretación. Para revisar una explicación, contrasta sus cifras con el panel o el reporte del mismo período. [Manual](docs/manual_operacion.md) · [Registro de riesgos](../docs/matriz_riesgos_bloque43.md).

Para probar la ayuda integrada, abre **Copiloto** en la aplicación y envía `ayuda: exportar PDF`. Despliega la evidencia de la respuesta para ver el archivo y la sección. Prueba después `ayuda: política de devoluciones internacionales` para observar la abstención cuando el manual carece de esa información.

### Laboratorio de LangChain y RAG semántico

El [laboratorio de Gate 2](../src/GATE_2) conserva las cadenas LCEL, el agente con herramientas y la recuperación semántica con Chroma. Desde la raíz y con las dependencias de desarrollo instaladas, estas pruebas usan dobles locales:

```powershell
python -m pytest tests/test_cadena_tres_pasos.py tests/test_orquestacion.py tests/test_indexar_corpus.py tests/test_recuperacion_citas.py -q
```

Para ejecutar los ejemplos conectados a Gemini, sigue las guías de [LangChain](../README.md#bloque-18--langchain-primera-chain-de-tres-pasos), [indexación](../docs/bloque-24-indexacion-corpus-rag.md) y [recuperación con citas](../docs/bloque-26-recuperacion-rag.md). Ese laboratorio usa la configuración de la raíz. La ayuda de VentasETL usa su manual local y funciona con el proveedor deshabilitado.

### 📈 Ensayo de modelos Gemini en VentasETL

La tabla resume los ensayos con cifras ficticias. La consulta exitosa de la demo confirma el uso del proveedor. La medición de latencia, tokens y costos por modelo sigue pendiente.

| Modo o modelo ensayado | Resultado observado | Latencia de respuesta exitosa | Consumo y costo | Comportamiento de VentasETL |
| --- | --- | --- | --- | --- |
| **Modo local** | El verificador completó el recorrido con Gemini deshabilitado. | Pendiente de medición por volumen. | Sin llamadas al proveedor. | Panel, reportes, consultas y ayuda documental disponibles. |
| `gemini-3.5-flash` | Tiempo de espera agotado. | Sin medición. | Sin medición. | Conservó las cifras y activó el respaldo local. |
| `gemini-3.5-flash` · video actualizado | Respuesta exitosa del copiloto. | Sin medición. | Sin medición. | Mostró el indicador **Generado por Gemini** junto a los agregados de PostgreSQL. |
| `gemini-3.6-flash` | Tiempo de espera agotado. | Sin medición. | Sin medición. | Conservó las cifras y activó el respaldo local. |
| `gemini-3.8-flash` | HTTP 503 del proveedor. | Sin medición. | Sin medición. | Conservó las cifras y activó el respaldo local. |

Para estimar un costo mensual con datos propios hacen falta llamadas exitosas, tokens de entrada y salida por modelo, sus tarifas vigentes y el volumen mensual de **explicaciones generativas**. Una carga Excel y una consulta de ayuda documental siguen rutas distintas y no se contabilizan como llamadas a Gemini. [Registro del ensayo](../docs/entrega_gate3.md#resultados-del-ensayo-técnico) · [Cliente de VentasETL](generative.py).

## 7. Pruebas automatizadas y verificación integral

En una instalación dedicada a las muestras sintéticas y preparada con una cuenta administradora local, ejecuta desde la raíz:

```powershell
python ventas_etl/verificar_demo.py
```

La verificación publica la muestra válida si todavía no existe. Comprueba las siete pantallas, las cuatro cargas, la conciliación, el reintento, sesión y CSRF, filtros, chat, exportaciones y el ciclo de una programación.

Para ejecutar las pruebas de ayuda documental sin levantar los contenedores, instala las dependencias de la raíz en un entorno virtual y ejecuta:

```powershell
python -m pip install -r requirements.txt
python -m pytest tests/test_ventas_etl_ayuda.py -q
```

La exportación PDF contiene el resumen y la de Excel incluye resumen, región, producto y detalle. La verificación HTTP usa el mismo filtro de noviembre de 2026 para contrastar el resultado. [Verificador de la demo](verificar_demo.py) · [Pruebas de ayuda](../tests/test_ventas_etl_ayuda.py).

### 🧪 Matriz de casos cubiertos

| Caso | Comprobación observable | Evidencia |
| --- | --- | --- |
| ✅ Carga válida y reintento | 12 filas aceptadas. Reenviar el archivo conserva su ID y repetir la publicación reutiliza la ejecución. | Verificador HTTP |
| ⚠️ Datos y estructura | La planilla con errores separa 2 filas aceptadas y 4 rechazadas. Se comprueba la columna región y se valida el mapeo de la hoja Alias. | Verificador HTTP |
| 📊 Cuadre comercial | El resumen de noviembre, la serie diaria y la suma del detalle coinciden en CLP 44.000. Excel y PDF responden con sus formatos esperados. | Verificador HTTP |
| 🔐 Sesión y CSRF | Una consulta protegida sin sesión devuelve 401 y una mutación sin el token CSRF devuelve 403. | Verificador HTTP |
| 💬 Copiloto y ayuda | La repregunta conserva el período con el filtro aplicado. La ayuda cita el manual cuando encuentra evidencia y se abstiene ante una consulta fuera del corpus. | Verificador HTTP y pytest |
| 📅 Programación y auditoría | Se crea una programación, se modifica su frecuencia, se pausa y se elimina. Se comprueba la auditoría de una exportación. | Verificador HTTP |
| 🛟 Gemini sin configuración | El diagnóstico explícito devuelve 503 mientras la aplicación sigue operando localmente. | Video y registro de la demo |

Para ejecutar la suite general del repositorio desde la raíz con las dependencias instaladas:

```powershell
python -m pytest tests/ -v
```

## 8. Progresión del proyecto

| Hito | Entregables y evidencias |
| --- | --- |
| Gate 1 · Fundamentos | Cliente modular, banco de prompts y verificaciones iniciales. [Resultados](../docs/resultados_gate1.png). |
| Gate 2 · Integración | Laboratorio de LangChain, agentes, recuperación, evaluación y trazas. [Código](../src/GATE_2) · [Checklist](../docs/checklist_gate2.md). |
| Gate 3 · Aplicación | VentasETL integra React, FastAPI, PostgreSQL, ETL, reportes y copiloto. Reutiliza el filtro de entrada y el reconocimiento de períodos del servicio anterior. [Entrega](../docs/entrega_gate3.md). |

## 9. Registro del ensayo y pendientes

El **14 de diciembre de 2026** se ejecutó el verificador HTTP desde la copia de trabajo con una compilación de Compose, volúmenes nuevos, una cuenta administradora temporal y Gemini deshabilitado. Pasaron las comprobaciones de las siete pantallas, sesión y CSRF, los cuatro Excel, idempotencia, comparación mensual, acciones del copiloto, reportes y programaciones. La muestra de noviembre de 2026 concilió **CLP 44.000 y 3 órdenes**. La verificación del README principal cumplió sus ocho reglas y la suite del repositorio registró **359 pruebas aprobadas y 3 omitidas**.

La [entrega Gate 3](../docs/entrega_gate3.md#resultados-del-ensayo-técnico) registra el ensayo previo contra contenedores locales. La [captura de respaldo del 10 de diciembre de 2026](docs/demo_respaldo.json) conserva siete pasos de la defensa y sus respuestas. Para reproducir esa evidencia sin contenedores, ejecuta `python ventas_etl/demo_gate3.py --solo-respaldo`.

### Límites operativos y recuperación

- El área de carga valida tamaño, tipo y estructura. Para Excel moderno también limita la expansión del ZIP, rechaza macros y vínculos externos detectables y usa solo valores ya calculados de las fórmulas. La carga de Excel binario usa el lector de valores de xlrd. Para archivos externos en producción falta la inspección de malware y aislamiento del lector.
- Los objetos se consultan por organización o por dueño de sesión. Los detalles de venta, los reportes, los rechazos y las operaciones administrativas pasan por la API autenticada. La auditoría registra la acción y el actor, sin incluir el texto del chat o el contenido del Excel.
- El volumen `postgres` guarda ventas, ejecuciones, usuarios y auditoría. El volumen `archivos` guarda los Excel de origen. Para conservar la demo entre sesiones basta con detener los contenedores. Un respaldo completo requiere los dos volúmenes y la configuración local. Comprueba una restauración en un proyecto Compose separado antes de usarla para recuperación.
- Las devoluciones y anulaciones quedan fuera del alcance de las métricas. Las programaciones revalidan un archivo aprobado en la zona de Santiago.

### Evidencias y trabajo por completar

- Registrar una instalación desde un clon nuevo y una revisión de transferencia con otra persona.
- Medir latencia con distintos volúmenes de filas y, si se habilita Gemini, registrar consumo y costo con solicitudes exitosas del modelo elegido.
- Para un despliegue productivo, definir HTTPS y cookies seguras, aislamiento y análisis de archivos, cola y cancelación de cargas, retención y restauración probada, cuentas separadas de PostgreSQL y revisión del despliegue.
- El pronóstico con incertidumbre queda como evolución funcional.

