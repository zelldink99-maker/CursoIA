# 📊 VentasETL AI — De Excel a reportes de ventas trazables

> Proyecto de la Especialización en Desarrollo con IA Generativa (Accenture).
> Carga planillas Excel, revisa errores fila a fila, publica ventas en PostgreSQL
> y concilia el panel, el detalle y las exportaciones bajo los mismos filtros.

![Entrega Gate 3](https://img.shields.io/badge/Entrega-Gate%203-2563eb?style=flat-square)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?style=flat-square)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169e1?style=flat-square)

## VentasETL AI · aplicación Gate 3

| Desde aquí | Qué encontrarás |
| --- | --- |
| 📘 [README de VentasETL](ventas_etl/README.md) | Flujo de negocio, arquitectura por capas, arranque, evaluación de Gemini y matriz de pruebas. |
| 🎬 [Video desde una base vacía](ventas_etl/docs/puesta_en_marcha.webm) | Puesta en marcha, primera publicación y casos de borde con datos sintéticos. |
| [Ficha funcional y arquitectura](ventas_etl/docs/arquitectura_gate3.md) | Requisitos observables, persistencia, integración con IA y rutas de la API. |
| [Entrega Gate 3](docs/entrega_gate3.md) | Rúbrica, condiciones de aprobación, resultados e inventario. |

### Mapa del repositorio

| Área | Cómo empezar |
| --- | --- |
| Aplicación Excel y PostgreSQL | [Arranque Docker de VentasETL](ventas_etl/README.md#3-instalación-reproducible-con-docker) y [contratos de FastAPI](ventas_etl/docs/arquitectura_gate3.md). |
| LangChain y RAG semántico | [Laboratorio Gate 2](src/GATE_2), [cadena y pruebas](#bloque-18--langchain-primera-chain-de-tres-pasos) e [indexación en Chroma](#bloque-24--rag-indexación-del-corpus-y-embeddings). |
| API CSV y soporte | [Arranque local](#cómo-arrancar), [API documentada](docs/api.md) y [composición Docker](#arrancar-con-docker-compose). |
| Pruebas, herramientas y evidencias | [Suite](tests), [scripts de verificación](scripts), [inventario por áreas](docs/inventario_gate3.md) y [changelog](CHANGELOG.md). |

Para ver el flujo completo, sigue el [arranque con Docker](ventas_etl/README.md#3-instalación-reproducible-con-docker)
y publica [la muestra de ventas](ventas_etl/fixtures/ventas_demo.xlsx).
En noviembre de 2026, esa muestra da **CLP 44.000 y 3 órdenes**. El copiloto
consulta las ventas publicadas y ofrece ayuda con citas del manual.

<p align="center">
  <img src="docs/IA.jpg" alt="Inteligencia artificial aplicada al desarrollo" width="800">
</p>

## Guía del servicio CSV y laboratorio del curso

Las secciones siguientes documentan el servicio local de reportes desde CSV,
el flujo de soporte con recuperación simulada y los ejercicios de Gemini.
Los comandos de Docker ejecutados desde la raíz en esta guía corresponden a
esa composición. Para la aplicación Excel, usa los comandos del README de VentasETL.

## Requisitos

- Python 3.11 o superior para ejecutar la API, los scripts y las pruebas.
- Docker con Compose solo si vas a ejecutar la composición de contenedores.
- Para Compose, los puertos locales 8000 y 8080 deben estar disponibles.

Comprueba las versiones con `python --version` y, si usarás Docker,
`docker compose version`. Los valores de Python y puertos se contrastan con
[Dockerfile](Dockerfile) y [compose.yaml](compose.yaml).

## Instalación

Usa Python 3.11 o superior. Abre una terminal en la raíz del repositorio y crea
un entorno virtual antes de instalar las dependencias. Para desarrollo local,
instala `requirements.txt` (incluye las herramientas de prueba); la imagen
Docker instala el conjunto mínimo `requirements-runtime.txt`.

### Windows (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### macOS

Comprueba que `python3` esté disponible. Si no lo está, instálalo desde
[python.org](https://www.python.org/downloads/macos/) o con Homebrew
(`brew install python`). Después ejecuta:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

### Linux

En Debian o Ubuntu, si falta el módulo `venv`, instálalo con
`sudo apt install python3-venv`. Después ejecuta:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

En otras distribuciones, instala el paquete `venv` correspondiente a tu
versión de Python si fuera necesario.

En Windows, si PowerShell bloquea `Activate.ps1`, permite scripts firmados
localmente solo en esa ventana y vuelve a activar el entorno:

```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
.venv\Scripts\Activate.ps1
```

Como alternativa, activa el entorno desde CMD con
`.venv\Scripts\activate.bat`.

> **Importante:** no instales paquetes con `pip install dotenv` ni directamente
> en el Python del sistema. El proyecto necesita `python-dotenv`, declarado en
> `requirements.txt`; instala con el entorno virtual activado para evitar
> problemas de entornos administrados por el sistema.

## Configuración

La fuente de verdad de las variables es `.env.example` y el código que las
lee:

- `GEMINI_API_KEY` (secreto): vacía por defecto; no hace falta para reportes
  locales. Se usa en las actividades que llaman a Gemini.
- `ENTORNO` (configuración): `desarrollo` por defecto.
- `MODELO` (configuración; soporte): `simulado` por defecto; `real` solicita
  el modelo real.
- `PERMITIR_RESPALDO` (configuración; soporte): `0` por defecto; `1` permite usar el respaldo
  cuando el modelo real no está disponible.
- `modeloIA` (configuración; Gate 2): modelo Gemini de los ejercicios; por defecto
  `gemini-3.8-flash`. La plantilla admite `gemini-3.5-flash` y
  `gemini-3.8-flash`.

La API de reportes no necesita clave. Para usar Gemini en los ejercicios,
edita `.env` y agrega tu clave. No compartas ni subas `.env`: `.gitignore` lo
excluye. Al terminar, puedes salir del entorno virtual con `deactivate`.

## Cómo arrancar

La composición de la raíz sirve la API en http://127.0.0.1:8000 y la interfaz de soporte en http://127.0.0.1:8080.

Desde la raíz, con el entorno virtual activado, inicia la API de reportes:

```powershell
python -m uvicorn servicio.main:app --host 127.0.0.1 --port 8000
```

Para ejecutar con Docker Compose, consulta
[Arrancar con Docker Compose](#arrancar-con-docker-compose).

## Cómo comprobar que funciona

Con Uvicorn en ejecución, `GET /salud` debe devolver `estado: ok`,
`modelo_activo: simulado` y `modelo: sin clave`. La API de reportes publica
`GET /salud` y `POST /consultas`; prueba un reporte con:

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/consultas `
  -ContentType "application/json" `
  -Body '{"pregunta":"¿Cuánto se vendió en noviembre de 2026?"}'
```

La respuesta debe incluir ventas totales `300`, periodo `2026-11` y la fuente
`data/ventas_prueba.csv`. En Windows PowerShell puedes usar `curl.exe` para
consultar `GET /salud` y los bloques de Python de la referencia para enviar JSON.
El [reporte de calidad de ejemplo](docs/api.md#e-08-reporte-de-calidad-del-csv-de-prueba)
permite contrastar las filas procesadas y rechazadas.

La cadena de soporte es independiente y tiene la ruta
`POST /soporte/consultas`; usa el modelo `simulado` por defecto y no aparece en
la documentación OpenAPI. Puedes probarla directamente con:

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/soporte/consultas `
  -ContentType "application/json" `
  -Body '{"pregunta":"¿Cuánto tarda el envío?"}'
```

## Pruebas

Desde la raíz, ejecuta toda la suite local:

```console
python -m pytest -q
```

Para verificar por separado la matriz, las mitigaciones y sus riesgos, sigue
los comandos de las secciones correspondientes más adelante.

## Decisiones técnicas

- **D-01** Recuperación de soporte por coincidencias léxicas.
- **D-02** Modelo simulado por omisión y respaldo explícito.
- **D-03** Contratos de entrada, salida y errores HTTP comunes.
- **D-04** Seguridad en capas y fundamentación por reglas.
- **D-05** API e interfaz en contenedores separados.
- **D-06** Referencia de API generada con ejemplos ejecutados.
- **D-07** Reportes deterministas a partir del CSV.
- **D-08** Publicación transaccional en VentasETL con explicación opcional de Gemini.
- **D-09** Ayuda documental con citas y trazas por petición.

El contexto, las alternativas y los costos están en
[docs/decisiones.md](docs/decisiones.md).

## Limitaciones conocidas

- **LIM-01** Las consultas fuera del dominio pueden devolver ventas.
- **LIM-02** Algunas paráfrasis y otros idiomas quedan sin coincidencias.
- **LIM-03** El filtro de entrada tiene cobertura parcial.
- **LIM-04** Una afirmación agregada puede pasar el control de respaldo.
- **LIM-05** Las cifras en letras requieren revisión manual.
- **LIM-06** Una coincidencia léxica puede recuperar un sentido distinto.
- **LIM-07** La ayuda de VentasETL se abstiene al quedar sin evidencia del manual.

Consulta [docs/limitaciones.md](docs/limitaciones.md) para ver el origen,
el efecto y el riesgo de cada límite. Después de editar la matriz de riesgos,
regenera su registro y ejecuta las comprobaciones:

```console
python -m scripts.qa.riesgos --escribir
python -m scripts.qa.verificar_riesgos
python -m scripts.documentacion.verificar_decisiones
```

## Estructura del proyecto

| Carpeta | Contenido |
| --- | --- |
| `src/GATE_2/` | Actividades, módulos y rúbrica del Gate 2 |
| `servicio/` | API de reportes, cadena de soporte, seguridad y fundamentación |
| `scripts/` | Clientes y verificadores de API, Docker, secretos y ficha |
| `tests/` | Pruebas automatizadas y autochequeo del Gate 2 |
| `docs/` | Guías por bloque, ficha de diseño, matrices y registros |
| `data/` | Datos de prueba para los reportes |
| `presupuesto/` y `prompts/` | Presupuesto del MVP y banco de prompts |
| `ventas_etl/` | Aplicación Excel, frontend, migraciones, muestras y Compose de VentasETL |
| `scripts/qa/` | Escenarios, matrices, riesgos y verificadores de ejecución |
| `scripts/documentacion/` | Generación de la referencia API, validación del README y transferencia |
| `scripts/entrega/` | Instalación en frío, comprobación del guion y empaquetado Gate 3 |

## Fundamentos de Gemini

### Medir latencia y costo

Desde la raíz del repositorio ejecuta:

```console
python src/GATE_2/latencia.py
```

La clase `Latencia`, definida en `src/GATE_2/latencia.py`, realiza cuatro
solicitudes con la pregunta de prueba predeterminada. Informa el tiempo de cada
solicitud, el promedio y una estimación del costo de la última respuesta.
Todos los clientes leen el modelo de `modeloIA` en `.env`; el valor
predeterminado es `gemini-3.8-flash`. Ejecuta el archivo directamente como se
muestra; no uses `-m src.GATE_2.latencia`, ya que sus imports de módulos
hermanos no están configurados para la ejecución como módulo de paquete.

### Consultar tokens de una respuesta

La respuesta JSON de Gemini se conserva completa al volver de
`enviar_peticion`; además del contenido generado puede incluir `usageMetadata`
con los tokens de entrada, salida y total. `monolitico.py` proporciona el
transporte de bajo nivel usado por el cliente principal. Para consultar el
modelo en el flujo de producción, usa `src/GATE_2/cliente.py`, que aplica
reintentos y registra el costo con los metadatos de uso.

El módulo `src/GATE_2/costo.py` calcula el costo a partir del uso reportado y
los precios oficiales documentados para Gemini 3.8 Flash. Si seleccionas otro
modelo en `modeloIA`, verifica y actualiza primero sus tarifas: el estimador usa
las constantes actuales de 3.8 Flash. Consulta
[la decisión de arquitectura](docs/decision-arquitectura.md#precios-oficiales-y-cálculo-de-costo).
El modelo aceptado y el factory común de LangChain se prueban sin red con
`python -m pytest tests/test_configuracion.py -q`.

### Cliente modular: reintentos y costo por operación

El cliente `src/GATE_2/cliente.py` ofrece `consultar_modelo(pregunta)` como
interfaz única: valida y arma la solicitud, consulta Gemini, extrae el texto y
registra el costo estimado de cada respuesta exitosa. La instrucción del sistema
es opcional; si no se entrega, se usa una instrucción predeterminada no vacía,
tal como exige el constructor de solicitudes del proyecto.

El costo se calcula con los contadores reales de `usageMetadata` y las tarifas
configuradas en `costo.py`: tokens de entrada al precio de entrada, y tokens de
salida más los tokens de pensamiento (si Gemini los informa por separado) al
precio de salida. Durante el ensayo de diez consultas se imprime el total de
tokens reportado, el costo de esa operación y el acumulado. La ejecución de
una sola consulta muestra la respuesta y el costo acumulado al final. Si faltan
metadatos válidos, el cliente informa el error en vez de asignar un costo
inventado. `costo_total_sesion` guarda el acumulado en memoria mientras el
proceso está en ejecución; no se persiste en disco ni representa una factura.

`src/GATE_2/cliente_reintento.py` reintenta errores transitorios (429, 5xx,
timeout y conexión) hasta tres intentos totales por defecto. Entre intentos
aplica backoff exponencial con jitter y un techo de 30 segundos por espera. Los
mensajes de reintento indican el número de intento y la espera calculada. No
reintenta errores de autenticación (401/403) ni otros errores HTTP permanentes.
El envío conserva la clave en el encabezado y usa el timeout de 30 segundos de
`monolitico.py`.

#### Flujo principal de producción: una consulta

Desde la raíz, ejecuta el único flujo principal de consulta. Llama una vez a
`consultar_modelo`, imprime la respuesta y el costo acumulado:

```console
python -m src.GATE_2.cliente
```

`src/GATE_2/main.py` se conserva como lanzador compatible y
`consumir_gemini.py` como interfaz de compatibilidad; ambos delegan en este
mismo cliente. Para nuevas ejecuciones, usa el comando anterior.

#### Ensayo de diez consultas (evaluación, no producción)

Para ejecutar las diez preguntas de prueba (cada una puede generar costo), usa
desde la raíz:

```console
python -c "from src.GATE_2.cliente import ejecutar_ensayo; raise SystemExit(ejecutar_ensayo())"
```

El ensayo imprime la respuesta resumida y, debajo, los tokens reportados, el
costo de esa operación y el costo acumulado. Un fallo transitorio que agota
los tres intentos se registra como fallo y el ensayo continúa con la pregunta
siguiente. Un error permanente (por ejemplo, credenciales incorrectas o una
solicitud HTTP inválida) se informa y detiene el ensayo. En el peor caso, diez
preguntas podrían realizar hasta 30 solicitudes, además de las esperas entre
reintentos.

Los errores 401/403 se clasifican como problemas de credenciales y no se
reintentan. Los errores 429, 5xx, timeout y conexión se consideran transitorios;
al agotarse los intentos, `consultar_modelo` los comunica como
`ServicioNoDisponibleError` (subclase de `RuntimeError`). Los demás errores HTTP,
errores de configuración y respuestas inválidas se propagan con su tipo
específico.

Para comprobar la lógica interna del cliente sin llamadas de red, demoras ni
costo de API, ejecuta las pruebas unitarias con pytest:

```console
python -m pytest tests/test_cliente.py -v
```

También puedes ejecutar el archivo de pruebas directamente; prepara la ruta
del proyecto y lanza pytest automáticamente:

```console
python tests/test_cliente.py
```

La suite usa mocks para la API y el tiempo. Cubre clasificación HTTP, el camino
feliz, reintentos, agotamiento, validación y acumulación de costos y manejo de
errores del cliente. El paquete `pytest` está declarado en `requirements.txt`;
instala o actualiza el entorno con:

```console
python -m pip install -r requirements.txt
```

El verificador general local también ejecuta comprobaciones simuladas:

```console
python src/GATE_2/revision_gate_2.py --omitir-api
```

## Decisión de arquitectura

Se puede consultar la explicación completa de la decisión de modelo, costes y
arquitectura en [docs/decision-arquitectura.md](docs/decision-arquitectura.md).

## Banco de prompts

El banco de prompts en `prompts/banco.py` prueba respuestas estructuradas en JSON
y guarda un resumen de resultados en `prompts/registro_resultados.json`.

Esto permite evaluar si el modelo devuelve exactamente los campos esperados y si
la respuesta es consistente entre varios intentos.

## Pipeline de texto y evaluación de salidas

Además de la consulta a Gemini, el proyecto incluye un flujo local para limpiar,
comparar y evaluar texto antes de interpretar la respuesta del modelo:

- `src/GATE_2/pipeline_texto.py`: limpia el texto, elimina puntuación y espacios
  extra, tokeniza, genera conteos por palabra y calcula coincidencias,
  precisión, cobertura y F1 sin perder las repeticiones.
- `src/GATE_2/evaluar_salidas.py`: compara la respuesta del modelo con una
  referencia usando métricas sobre texto crudo y texto normalizado.
- `src/GATE_2/evaluar_metricas.py`: evalúa varias respuestas reales, conserva
  respuesta y métricas en `resultados_metricas.json`, calcula promedios y
  muestra primero los casos con menor F1.
- `src/GATE_2/revisar_cualitativamente.py`: prepara una muestra de los F1 más
  bajos y más altos en `revision_manual.json`, lista para completar a mano
  con una rúbrica de corrección factual, completitud y contradicción.

La precisión mide qué proporción de las palabras generadas aparece en la
referencia; la cobertura mide qué proporción de la referencia aparece en la
respuesta. F1 combina ambas. La coincidencia cuenta repeticiones, pero sigue
siendo léxica: no reconoce sinónimos y puede puntuar alto una respuesta con un
número equivocado o una negación omitida. Por eso estas métricas ayudan a
priorizar revisiones, pero no determinan por sí solas si una respuesta es
correcta.

Para ejecutar el conjunto de tres consultas de ejemplo desde la raíz (cada
consulta puede generar costo de API):

```console
python -m src.GATE_2.evaluar_metricas
```

El archivo JSON se actualiza después de cada respuesta exitosa, de modo que
los resultados parciales se conservan si una consulta posterior falla. Para
generar los 20 resultados requeridos por la actividad core (20 consultas, que
pueden generar costo de API), ejecuta de forma explícita:

```console
python -m src.GATE_2.evaluar_metricas --actividad-core
```

Este modo guarda el lote en `resultados_actividad_core.json` para no sobrescribir
`resultados_metricas.json`; si una ejecución se interrumpe, volver a ejecutar
este modo reutiliza las respuestas ya guardadas y consulta únicamente las
pendientes. Después, prepara la muestra para revisar sin volver a llamar a la
API:

```console
python -m src.GATE_2.revisar_cualitativamente
```

El comando selecciona cinco casos con F1 más bajo y cinco con F1 más alto, y
guarda `revision_manual.json`. Lee cada respuesta junto a su referencia;
completa corrección factual y completitud (`sí`, `no` o `parcialmente`),
contradicción (`sí` o `no`) y una explicación en `nota`. No rellenes la rúbrica
automáticamente: requiere tu juicio manual.

Cada ejecución vuelve a generar `revision_manual.json` desde los resultados y
reemplaza el archivo anterior, incluidas las calificaciones manuales que
contuviera. Completa la revisión después de generar la plantilla.

Si todavía tienes menos de 20 resultados, el revisor igualmente prepara una
muestra parcial de los casos disponibles y advierte que la actividad sigue
incompleta. Puedes revisarlos mientras generas más respuestas; el gate no dará
por cumplido el mínimo hasta tener 20 resultados y 10 revisiones.

El revisor usa `resultados_actividad_core.json` si existe; si no, lee
`resultados_metricas.json`. Este último debe contener al menos 20 resultados
para cumplir la actividad core. Si tus resultados están en otro archivo,
indícalo con `--entrada ruta\al\archivo.json`.

Al terminar, actualiza las cuatro secciones de
[docs/limites_metrica.md](docs/limites_metrica.md) con los conteos, la fecha, el
criterio de selección y ejemplos concretos enlazados a consultas y F1 de tu
`revision_manual.json`. El gate devuelve un código de salida distinto de cero
mientras falten los resultados, las diez revisiones o los hallazgos
documentados. Omitir la comprobación real de API con `--omitir-api` no provoca
un fallo por sí solo.

Para probar las funciones sin conexión ni costo de API:

```console
python -m pytest tests/test_pipeline_texto.py -q
python -m pytest tests/test_evaluar_metricas.py -q
python -m pytest tests/test_revisar_cualitativamente.py -q
```

## Bloque 18 — LangChain: primera chain de tres pasos

El proyecto incluye `src/GATE_2/cadena_tres_pasos.py`, que transforma texto
técnico mediante tres etapas encadenadas:

1. Extrae tres puntos clave.
2. Los reescribe en lenguaje sencillo.
3. Los convierte en viñetas Markdown.

Cada etapa tiene su propio `PromptTemplate`, utiliza `StrOutputParser` para
pasar texto plano al siguiente paso y conecta los nombres de entrada con
`RunnableLambda`. `construir_cadena(modelo)` recibe el modelo desde afuera, lo
que permite probar todo el flujo con respuestas simuladas.

Instala las dependencias desde el entorno virtual:

```console
python -m pip install -r requirements.txt
```

Para ejecutar la chain real desde la raíz del proyecto:

```console
python -m src.GATE_2.cadena_tres_pasos
```

La ejecución requiere `GEMINI_API_KEY` en `.env` y realiza tres llamadas al
modelo, que pueden generar costo. Para probarla sin red ni credenciales:

```console
python -m pytest tests/test_cadena_tres_pasos.py -q
```

## Bloque 19 — LangChain: enrutamiento condicional

`src/GATE_2/enrutamiento.py` clasifica mensajes de soporte como `pregunta`,
`queja` o `sugerencia`, normaliza la clasificación y dirige el mensaje a un
prompt específico. La ruta de pregunta también es la ruta por defecto para
categorías desconocidas. `construir_cadena(modelo)` permite probar el flujo con
un modelo simulado; las funciones `construir_paso_clasificacion` y
`construir_cadena_con_enrutamiento` permiten probar clasificación y rutas por
separado.

Para ejecutar un ejemplo con Gemini desde la raíz del proyecto:

```console
python -m src.GATE_2.enrutamiento
```

Requiere `GEMINI_API_KEY` en `.env` y realiza dos llamadas al modelo (una para
clasificar y otra para responder), que pueden generar costo. Para comprobar
las tres rutas, la ruta por defecto, la normalización y el flujo completo sin
red ni credenciales:

```console
python -m pytest tests/test_orquestacion.py -q
```

## Bloque 20 — Manejo de errores en la orquestación

El manejo de errores, el checklist completo y los casos de diagnóstico del
Bloque 20 están documentados en
[docs/bloque-20-manejo-errores-orquestacion.md](docs/bloque-20-manejo-errores-orquestacion.md).

## Bloque 21 — LangChain: primer agente con herramientas

`src/GATE_2/agente_con_herramientas.py` construye un agente de soporte con dos
herramientas: búsqueda de documentación del proyecto y estimación del costo
por tokens usando `src/GATE_2/costo.py`. A diferencia de la chain enrutada del
Bloque 19, el modelo decide si responde directamente o qué herramienta invocar.
El agente conserva las acciones y observaciones en `intermediate_steps`.

La guía conceptual, la ejecución, la revisión de la traza y los errores comunes
están en
[docs/bloque-21-agente-con-herramientas.md](docs/bloque-21-agente-con-herramientas.md).
El módulo requiere `langchain-classic` además de las dependencias del proyecto.
Instálalas con `python -m pip install -r requirements.txt`; configura
`GEMINI_API_KEY` en `.env` y ejecuta desde la raíz:

```console
python -m src.GATE_2.agente_con_herramientas
```

La ejecución usa Gemini y puede generar costos. Las pruebas usan un modelo
simulado y no requieren credenciales ni conexión:

```console
python -m pytest tests/test_agente_con_herramientas.py -q
```

## Bloque 22 — LangChain: herramienta estructurada y memoria

El agente también valida los argumentos del cálculo de tokens mediante un
`args_schema` de Pydantic 2, con descripciones por campo y el nombre explícito
`calcular_costo_tokens_gemini`. Un grafo de LangGraph con `InMemorySaver`
conserva contexto entre turnos y separa conversaciones por `session_id`,
traducido a `thread_id` para el checkpoint. Los historiales se mantienen en
memoria durante el proceso y no persisten al reiniciarlo;
`cerrar_sesion(session_id)` elimina el checkpoint de esa conversación.

El ejemplo ejecutable hace dos turnos en una sesión compartida, por lo que
requiere `GEMINI_API_KEY` y puede generar costos. Las pruebas del comando
anterior verifican la validación del esquema, la memoria y el aislamiento de
sesiones sin llamar a Gemini. Consulta la guía en
[docs/bloque-22-herramienta-estructurada-memoria.md](docs/bloque-22-herramienta-estructurada-memoria.md).

## Bloque 23 — LangChain: autonomía y revisión de trazas

El agente guarda las entradas, herramientas, argumentos, observaciones y
respuestas en `trazas_agente.jsonl`. Como sus herramientas actuales solo
consultan o calculan, no requieren aprobación humana; la guía documenta esos
niveles de riesgo, cómo revisar las trazas y qué hacer si el agente se desvía.

Consulta [docs/bloque-23-autonomia-y-trazas.md](docs/bloque-23-autonomia-y-trazas.md)
y ejecuta el analizador desde la raíz:

```console
python -c "from src.GATE_2.trazas_agente import marcar_repeticiones_sospechosas; marcar_repeticiones_sospechosas()"
```

Las pruebas del registro y el análisis no llaman a Gemini:

```console
python -m pytest tests/test_trazas_agente.py -q
```

## Bloque 24 — RAG: indexación del corpus y embeddings

`src/GATE_2/indexar_corpus.py` divide cinco documentos cortos del proyecto con
`RecursiveCharacterTextSplitter`, los vectoriza con `gemini-embedding-001` y
persiste los chunks en Chroma bajo `vectorstore/`. La carpeta generada está
excluida de Git. La indexación y la búsqueda semántica hacen llamadas reales a
Gemini; asegúrate de tener `GEMINI_API_KEY` en `.env`.

Instala las dependencias actualizadas y corre el indexador desde la raíz:

```console
python -m pip install -r requirements.txt
python -m src.GATE_2.indexar_corpus
```

El indexador informa el chunking y la indexación, lista los archivos creados
en `vectorstore/` y vuelve a conectarse para confirmar el total persistido
(cinco chunks en el corpus de ejemplo). La guía también incluye cómo reiniciar
Python y comprobar el total con `vectorstore._collection.count()` sin volver a
indexar.

La guía de chunking, persistencia, reconexión y solución de problemas está en
[docs/bloque-24-indexacion-corpus-rag.md](docs/bloque-24-indexacion-corpus-rag.md).
Las pruebas usan embeddings deterministas locales para verificar Chroma sin
llamadas a Gemini:

```console
python -m pytest tests/test_indexar_corpus.py -q
```

## Bloque 25 — Réplica del corpus de ejemplo

La réplica guiada del Bloque 25 usa una colección y carpeta diferentes para no
mezclarse con el corpus del proyecto. Su guía contiene los pasos, el resultado
esperado y el troubleshooting de instalaciones, clave, cuota, persistencia y
colecciones. Para ejecutarla con Gemini:

```console
python -m src.GATE_2.replica_corpus_ejemplo
```

La ejecución requiere una clave válida en `.env` y puede consumir cuota de la
API. Las comprobaciones automatizadas usan embeddings deterministas y no llaman
a Gemini:

```console
python -m pytest tests/test_replica_corpus_ejemplo.py -q
```

Consulta [docs/bloque-25-replica-corpus-ejemplo.md](docs/bloque-25-replica-corpus-ejemplo.md)
para los pasos detallados y la guía de troubleshooting de vector stores.

## Bloque 26 — recuperar contexto y responder con citas

`src/GATE_2/recuperacion_citas.py` reindexa el corpus del proyecto con sus
metadatos, recupera los fragmentos pertinentes y consulta el modelo configurado
por `modeloIA`. El prompt limita la respuesta al contexto y solicita citas
numeradas; el script imprime las rutas fuente asociadas a cada número.

```console
python -m src.GATE_2.recuperacion_citas
python -m pytest tests/test_recuperacion_citas.py -q
```

La ejecución completa reindexa con Gemini Embeddings y hace dos búsquedas y dos
consultas al modelo, por lo que requiere una clave válida y puede consumir
cuota. Las pruebas usan dobles locales y no llaman a Gemini.
Consulta [la guía del Bloque 26](docs/bloque-26-recuperacion-rag.md) para el
flujo, la validación de citas y los problemas frecuentes.

## Bloque 27 — Evaluar la recuperación RAG

`src/GATE_2/evaluar_recuperacion.py` calcula precisión, recall y F1 por
pregunta para diez casos etiquetados sobre el corpus actual. La evaluación
consulta el índice real con embeddings de Gemini y agrega cada corrida a
`resultados_evaluacion.jsonl`, conservando `k`, chunking y resultados
individuales:

```console
python -m src.GATE_2.evaluar_recuperacion --k 1
python -m src.GATE_2.evaluar_recuperacion --k 2
python -m src.GATE_2.evaluar_recuperacion --k 3
python -m pytest tests/test_evaluacion_recuperacion.py -q
```

La medición actual del corpus (10 preguntas) favorece `k=1`; ese es también
el valor por defecto del servicio. Compara los valores explícitos cuando cambie
el corpus o sus etiquetas.

## Bloque 28 — Registrar latencia y costo RAG

`src/GATE_2/registro_rag.py` mide embedding+búsqueda y generación, y guarda los
tokens reales de `usage_metadata` junto con el costo estimado en USD según las
tarifas configuradas. También devuelve la respuesta citada y las fuentes a la
consola, pero no las persiste en el registro. Cada consulta agrega una línea a
`registros_latencia_costo.jsonl`:

```console
python -m src.GATE_2.registro_rag --pregunta "¿Qué errores reintenta el cliente?"
python -m src.GATE_2.registro_rag --actividad-core
python -m pytest tests/test_registro_rag.py -q
python -m src.GATE_2.preflight_rag
```

`--actividad-core` imprime en consola las tres consultas, la comparación de
`input_tokens` para `k=1` y `k=2`, y el total de líneas guardadas. Ejecuta cinco
consultas reales y puede consumir cuota.

Ambos archivos de resultados quedan excluidos de Git. Las evaluaciones y el
registro real requieren credenciales de Gemini y pueden consumir cuota; las
pruebas enfocadas usan datos simulados sin red. Consulta las guías de
[evaluación de recuperación](docs/bloque-27-evaluacion-recuperacion.md) y
[latencia y costo RAG](docs/bloque-28-latencia-costo-rag.md) para etiquetas,
interpretación de resultados, comparación de `k` y solución de problemas.

## Bloque 29 — Personalización y dataset de tuning

El Bloque 29 compara RAG, fine-tuning completo, PEFT y soft-prompting, y
presenta un dataset de ejemplo para aprender un formato de clasificación
consistente. Comprueba los requisitos locales sin llamar a Gemini y ejecuta la
validación del dataset con:

```console
python -m src.GATE_2.verificar_entorno
python -m src.GATE_2.dataset_tuning
python -m pytest tests/test_dataset_tuning.py -q
```

La construcción, validación y revisión de balance son locales y no generan
costo. El envío de un trabajo de tuning es opcional, requiere acceso habilitado
y puede generar costo; no se ejecuta en este proyecto. La guía incluye el flujo
de trabajo, criterios de elección, ejercicio propio y errores frecuentes:
[docs/bloque-29-personalizacion-modelos.md](docs/bloque-29-personalizacion-modelos.md).

## Bloque 30 — Decisión de personalización

El Bloque 30 estima el costo humano del etiquetado, compara RAG, fine-tuning
completo y PEFT con un método que informa empates, y genera el esqueleto de la
decisión fundamentada para tu proyecto. Para mostrar en consola una decisión
de ejemplo completa y guardarla en `docs/decision_personalizacion.md`, ejecuta:

```console
python -m src.GATE_2.decision_personalizacion
```

La decisión documentada en este repositorio aplica el método al servicio RAG
propio: información cambiante, citas obligatorias y ausencia de un dataset de
entrenamiento grande favorecen RAG. El ejemplo de código no usa la API.
Ejecuta las pruebas locales sin credenciales ni llamadas de red:

```console
python -m pytest tests/test_decision_personalizacion.py -q
```

La consulta de estadísticas de un trabajo de tuning existente es opcional y no
inicia entrenamiento. La guía completa y los ejercicios están en
[docs/bloque-30-decision-personalizacion.md](docs/bloque-30-decision-personalizacion.md).

## Bloque 31 — Seguridad, trazas y supervisión humana

El Bloque 31 separa roles y delimita contexto no confiable en RAG, filtra
patrones conocidos de inyección, correlaciona callbacks y registra consultas
por `trace_id` sin guardar pregunta ni contexto. Las trazas del agente también
redactan correos y teléfonos detectables. Además, versiona prompts con
aprobación explícita antes de activarlos y ordena una matriz de riesgos por
probabilidad e impacto. Las defensas son heurísticas y no eliminan todos los
riesgos. Si el vector store conserva rutas del paquete anterior, el código
migra IDs y metadatos cuando el contenido coincide exactamente, sin recalcular
embeddings.

El modo `--demo-trazas` imprime en consola los tres pasos del ejemplo: pipeline
con respuesta, dos consultas con distintos `trace_id` y abstención cuando el
contexto recuperado es sospechoso. Es una salida ilustrativa local, no una
consulta real a Gemini.

```console
python -m src.GATE_2.registro_rag --pregunta "¿Qué errores reintenta el cliente?" --k 3
python -m src.GATE_2.registro_rag --demo-trazas
python -m src.GATE_2.supervision_riesgos
python -m pytest tests/test_seguridad_rag.py tests/test_trazas_callbacks.py tests/test_supervision_riesgos.py tests/test_privacidad_logs.py -q
```

Las consultas reales a RAG requieren credenciales y pueden consumir cuota; las
pruebas y la matriz de riesgos no llaman a servicios externos. La guía con el
flujo de aprobación, límites, ejemplo de callbacks y política de logs está en
[docs/bloque-31-seguridad-trazas-supervision.md](docs/bloque-31-seguridad-trazas-supervision.md).

## Bloque 32 — unidad completa de versionado, supervisión y riesgos

El Bloque 32 reúne en un solo archivo la actividad completa, sin llamadas a
Gemini. Ejecuta el versionado y diff del prompt, el punto de supervisión con
LangGraph y la matriz de cinco riesgos:

```console
python -m src.GATE_2.unidad_completa_supervision
```

La salida incluye huellas inicial y nueva, el diff, el punto pendiente,
la activación aprobada y los riesgos ordenados por puntaje.

El módulo está localizado en `src/GATE_2/unidad_completa_supervision.py` y se
ejecuta por el nombre del paquete. No requiere Gemini ni genera archivos.

La entrega detallada y el significado de cada salida están en
[docs/bloque-32-supervision-matriz.md](docs/bloque-32-supervision-matriz.md).

## Gate 2: autochequeo integrado y rúbrica

El autochequeo de Gate 2 conecta el indexador Chroma, el servicio de
recuperación/citación, el registro de trazas y el grafo real de LangGraph. Las
cuatro pruebas usan embeddings y generación simulados, un índice temporal y no
requieren red ni credenciales:

```console
python -m pytest tests/test_gate2.py -v
```

Con `-v`, pytest imprime el nombre de cada prueba. En esta versión son
`test_1_pipeline_indexa_recupera_y_responde_sin_excepciones`,
`test_2_respuesta_cita_una_fuente_recuperada`,
`test_3_registro_no_persiste_consulta_ni_pii` y
`test_4_supervision_pausa_y_reanuda_con_decision_humana`. El encabezado de
sesión, los datos de plataforma y el tiempo total dependen de la versión de
pytest, sus plugins y el equipo; por eso una salida de ejemplo puede no
coincidir carácter por carácter con la consola.

La respuesta usa citas numeradas (`[1]`) y el mapa `fuentes` asocia cada número
con el archivo recuperado. El registro JSONL contiene solo la longitud de la
pregunta, conteos, tiempos, tokens, costo estimado y `trace_id`; no persiste la
pregunta, la respuesta ni el contenido de documentos. Para comprobar la
integración con Gemini real, ejecuta una consulta individual:

```console
python -m src.GATE_2.registro_rag --pregunta "¿Qué errores reintenta el cliente?" --k 3
```

Esta llamada usa Gemini para el embedding y la generación, puede consumir cuota
y agrega un registro local. Si no hay clave válida, deja la comprobación real
como pendiente; no reemplaces tokens o costos ausentes con valores simulados.

La función `src/GATE_2/rubrica_gate2.py` valida los seis puntajes, calcula el promedio
ponderado y fuerza los cuatro criterios no compensables:

```console
python -m src.GATE_2.rubrica_gate2
```

Antes de entregar, sigue el [checklist verificable del Gate 2](docs/checklist_gate2.md).
Incluye el estado de las pruebas locales, las evidencias del corpus propio y
las comprobaciones que requieren la clave de API o una entrega Git.

## Verificaciones y revisión de GATE_2

Hay dos verificaciones distintas; una no sustituye a la otra.

### Autochequeo de los cuatro criterios no compensables

Ejecuta desde la raíz:

```console
python -m pytest tests/test_gate2.py -v
```

Estas cuatro pruebas locales comprueban el pipeline de punta a punta con
servicios simulados, las citas, que el registro no persista la consulta ni el
correo de prueba, y que la supervisión humana pause y reanude el grafo. No
requieren Gemini ni validan por sí solas todas las dimensiones de la entrega.
La salida muestra los nombres actuales de las pruebas; el encabezado y la
duración dependen del entorno. Consulta la sección
[Gate 2: autochequeo integrado y rúbrica](#gate-2-autochequeo-integrado-y-rúbrica)
para los detalles.

### Verificador general del repositorio

`revision_gate_2.py` es un verificador más amplio de módulos y actividades del
proyecto. **No es el autochequeo de los cuatro criterios ni un resultado de
aprobación del Gate 2.** Desde la raíz, ejecútalo con:

```console
python src/GATE_2/revision_gate_2.py
```

Este verificador describe los módulos y el banco de prompts, valida sintaxis,
dependencias, imports y credenciales, y ejecuta comprobaciones locales
simuladas de otros componentes. Algunas actividades históricas requieren
resultados, revisión manual o hallazgos documentados; por eso puede terminar
con estado distinto de cero aunque `tests/test_gate2.py` pase.

Para omitir las comprobaciones que llaman a la API:

```console
python src/GATE_2/revision_gate_2.py --omitir-api
```

`--omitir-api` evita las llamadas reales; no completa resultados faltantes ni
la revisión manual de esas actividades. En la verificación del 23 de noviembre
de 2026, el autochequeo de los cuatro criterios pasó, pero este verificador
general devolvió código 1 por resultados y revisiones manuales pendientes de
una actividad anterior. El estado vigente, las evidencias de Gate 2 y los
pendientes de latencia y entrega están en el
[checklist verificable del Gate 2](docs/checklist_gate2.md).

Si se cancela la carga o ejecución con Ctrl+C, el verificador informa la
cancelación y termina sin mostrar el traceback de Python.

## Bloques 33 y 34 — Ficha de diseño funcional

El proyecto propio está documentado en
[docs/ficha_diseno_funcional.md](docs/ficha_diseno_funcional.md). La ficha
describe los requerimientos del asistente de revisión de datos post-ETL, sus
criterios de aceptación y el plan de construcción por hitos.
El conjunto pequeño y reproducible para comprobar los reportes está en
[data/ventas_prueba.csv](data/ventas_prueba.csv).
Sus registros de ventas corresponden a noviembre de 2026.

El diagrama de arquitectura se encuentra en
[docs/diagrama_arquitectura.png](docs/diagrama_arquitectura.png). Para
regenerarlo desde la raíz:

```console
python scripts/generar_diagrama_arquitectura.py
```

Para comprobar la estructura inicial de la ficha:

```console
python -m scripts.verificar_ficha
```

Los scripts `scripts/ficha_datos.py` y `scripts/resumen_ficha.py` leen la ficha y muestran la
cobertura de criterios, requerimientos y horas planificadas. Para verificar
las cinco secciones y el registro de revisión cruzada:

```console
python -m scripts.resumen_ficha
python -m scripts.verificar_ficha_completa
```

La verificación integral comprueba el formato y la coherencia del registro en
`docs/revision_alcance.md`, incluida la identificación del revisor, la fecha,
los hallazgos y sus decisiones.

El presupuesto ilustrativo puede ajustarse y ejecutarse desde la raíz:

```console
python presupuesto/presupuesto_alcance.py
```

## API local de reportes post-ETL

El paquete `servicio/` expone la funcionalidad del proyecto mediante FastAPI.
La API calcula reportes de calidad y ventas directamente desde
`data/ventas_prueba.csv`; no importa el cliente de Gemini ni necesita una clave
para iniciar, mostrar la documentación o ejecutar sus pruebas.

Con el entorno virtual activado, arranca el servidor desde la raíz del repositorio.

```console
python -m uvicorn servicio.main:app --reload
```

Abre <http://127.0.0.1:8000/docs> para probar los endpoints, o consulta
`/redoc` y `/openapi.json`. La API ofrece `GET /salud` y `POST /consultas`.
Envía una pregunta como `{"pregunta":"¿Qué problemas de calidad tiene el archivo?"}`
para obtener conteos de calidad, o una como
`{"pregunta":"¿Cuánto se vendió en noviembre de 2026?"}` para obtener las
ventas del periodo con sus métricas y fuente. Las métricas se calculan sobre
las filas válidas y únicas del CSV; si el periodo no tiene registros, el reporte
no incluye totales numéricos.

Las preguntas se recortan y deben tener entre 3 y 500 caracteres. Los errores
previstos usan un JSON común con `codigo`, `mensaje` y, para validaciones,
`campos`; el valor recibido no se repite en esa respuesta. Las rutas inexistentes
devuelven 404, los métodos no admitidos 405, las entradas inválidas 422 y los
fallos imprevistos un mensaje genérico 500. Los registros del servidor pueden
incluir trazas de excepciones: no incluyas secretos ni datos personales en sus
mensajes y trata esos registros como información restringida.

Para verificar la documentación y los criterios de aceptación implementados,
ejecuta desde la raíz:

```console
python -m scripts.verificar_servicio
python -m pytest tests/test_servicio.py -q
```

La lógica de CSV vive en `servicio/logica.py`, los modelos documentados en
`servicio/esquemas.py` y las rutas HTTP en `servicio/main.py`.

## Bloque 36 — Validación de entradas desde un cliente HTTP externo

Con la API local en ejecución, abre otra terminal en la raíz y ejecuta:

```console
python -m scripts.cliente_externo
```

El cliente comprueba 14 casos por HTTP real. La misma tabla se ejecuta dentro
de FastAPI con `python -m pytest tests/test_api.py -q`.
Consulta la [guía del Bloque 36](docs/bloque-36-cliente-http-externo.md) para
los ejemplos de curl por terminal, el cliente gráfico opcional y la
comprobación de fallos.

### Actividad core y registro de pruebas

Con Uvicorn en ejecuci?n, corre desde la ra?z del repositorio:

```console
python -m pytest tests/test_api.py -q
python -m scripts.cliente_externo
python -m scripts.registrar_pruebas
```

El registrador comprueba la cobertura de la tabla y guarda la fecha, el
servicio, el resultado y una fila por caso en
[docs/registro_pruebas.md](docs/registro_pruebas.md).

## Bloque 37 — Contenedores Docker

El servicio puede empaquetarse como una imagen reproducible con
`python:3.11-slim`. Desde la raíz del repositorio:

```console
docker build -t asistente-post-etl:1.0 .
docker run --rm --name asistente-post-etl -p 8000:8000 asistente-post-etl:1.0
```

En otra terminal, `python -m scripts.cliente_externo` debe comprobar los 14
casos contra `http://127.0.0.1:8000`. El archivo `Dockerfile` fija la ejecución
como usuario no privilegiado y excluye los secretos mediante `.dockerignore`.

Consulta la [guía del Bloque 37](docs/bloque-37-contenerizacion.md) para las
comprobaciones de Docker, conceptos de imagen, contenedor y registro, y
solución de errores comunes.

Para la actividad práctica, ejecuta `python -m scripts.verificar_dockerfile`
antes de construir y `python -m scripts.verificar_imagen asistente-post-etl:1.0`
después. La [guía de la actividad](docs/bloque-37-actividad-docker.md) detalla
los criterios, el flujo de trabajo y la solución de problemas.

## Bloque 38 — Configuración y secretos en Docker

El servicio arranca sin clave. `GET /salud` devuelve `estado: ok`, el
`entorno` activo (por defecto, `desarrollo`) y el estado del modelo
(`sin clave` o `configurado`). El estado `configurado` indica que recibió una
clave, sin comprobarla contra Gemini.

Construye la imagen sin secretos y comprueba la respuesta sin variables:

```powershell
docker build -t asistente-soporte:0.3 .
docker run -d --name soporte-b38 -p 127.0.0.1:8000:8000 asistente-soporte:0.3
Invoke-RestMethod http://127.0.0.1:8000/salud
docker rm -f soporte-b38
```

Para practicar la inyección al arranque, copia la plantilla a un archivo nuevo
llamado `.env.prueba` y asigna el valor ficticio `clave-falsa-123` a
`GEMINI_API_KEY`. Git y Docker excluyen `.env.prueba`.

```powershell
docker run -d --name soporte-b38 -p 127.0.0.1:8000:8000 --env-file .env.prueba asistente-soporte:0.3
Invoke-RestMethod http://127.0.0.1:8000/salud
(docker logs soporte-b38 2>&1 | Select-String -SimpleMatch 'clave-falsa-123' | Measure-Object).Count
docker rm -f soporte-b38
```

El conteo de registros que contienen la clave ficticia debe dar cero.
Para configurar el servicio normalmente, copia `.env.example` como `.env`
si aún no tienes uno y usa `--env-file .env`. También puedes pasar configuración
con `-e ENTORNO=produccion` o propagar una variable de la terminal con
`-e GEMINI_API_KEY`. Si cambias el archivo de entorno, vuelve a crear el
contenedor para aplicar los cambios.

```powershell
python scripts/buscar_secretos.py
python scripts/buscar_secretos.py asistente-soporte:0.3
```

El verificador revisa archivos del proyecto, la exclusión de `.env` en Git y
la plantilla. Con una etiqueta también revisa las variables y el historial de
la imagen. Para comprobar si hay archivos sensibles dentro del contenedor,
usa `scripts/verificar_imagen.py` del Bloque 37.

### ⚠️ Errores frecuentes

- 🚫 **Pasar la clave con `ENV` o `ARG` durante la construcción.** El valor puede quedar expuesto en la configuración o el historial de la imagen. Entrégalo al crear el contenedor.
- 📦 **Copiar un `.env` vacío a la imagen.** Si alguien lo completa y vuelve a construir la imagen, puede incluir la clave. Excluye el archivo desde el principio.
- ⚠️ **Confiar solo en `.gitignore`.** Usa `.gitignore` para excluir `.env` de Git y `.dockerignore` para excluirlo del contexto de construcción.
- ⌨️ **Escribir la clave en el comando.** Un valor escrito después de `-e` puede quedar en el historial de la terminal. Usa `--env-file .env` para cargarlo desde tu archivo local.
- 🖨️ **Imprimir la clave al depurar.** Los registros se guardan y pueden compartirse. Registra únicamente si el servicio recibió la clave.
- 📩 **Compartir `.env` por correo o mensajería.** Comparte `.env.example` para indicar qué variables hacen falta. Cada persona debe generar y usar su propia clave.

## Composición de servicios y revisión entre pares

### Requisitos de Docker Compose

- Docker en ejecución con Compose. Comprueba con `docker compose version`.
- Puertos locales 8000 y 8080 libres. En PowerShell, comprueba si hay procesos
  escuchando con `Get-NetTCPConnection -State Listen -LocalPort 8000,8080 -ErrorAction SilentlyContinue`.
- Python 3.11 o superior para los verificadores. Ejecuta los comandos desde
  la raíz del clon.

### Configuración de Docker Compose

Para esta práctica usa `.env.example`, que deja `GEMINI_API_KEY` vacía y
define `ENTORNO=desarrollo`.

- `GEMINI_API_KEY` es una clave opcional que se obtiene en Google AI Studio.
  Déjala vacía para la práctica. La API arranca y `/salud` indica `sin clave`.
- `ENTORNO` identifica el entorno. Usa `desarrollo` (el valor por defecto) o `produccion`.
- `API_URL` se define en `compose.yaml`. Dentro de la red de Compose la interfaz
  llega a la API con `http://api:8000`.
- `modeloIA` selecciona el modelo en los ejercicios de Gemini de Gate 2.
  Conserva el valor de la plantilla para esos ejercicios.

Para usar configuración local, ejecuta `Copy-Item .env.example .env` si aún
no tienes ese archivo. Completa los valores en `.env` y omite la opción
`--env-file .env.example`. Git excluye `.env` y las variables de la terminal
tienen prioridad sobre el archivo. Usa `config --quiet` para validar y
`config --services` para listar servicios. La salida de `config` por sí sola
incluye los valores resueltos.

### Arrancar con Docker Compose

Abre una terminal de PowerShell dedicada a la práctica:

```powershell
$env:GEMINI_API_KEY = ''
$env:ENTORNO = 'desarrollo'
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example up -d --build --wait
```

- **API** en http://127.0.0.1:8000/docs y salud en http://127.0.0.1:8000/salud.
- **Interfaz** en http://127.0.0.1:8080.

### Comprobar Docker Compose

1. Ejecuta `docker compose --env-file .env.example ps`. Los dos servicios
   deben aparecer como `healthy`.
2. Abre la interfaz y pregunta «¿Cuánto se vendió en noviembre de 2026?».
   Debe devolver un reporte con un total de 300 y la fuente
   `data/ventas_prueba.csv`. Al consultar «a», debe aparecer
   `entrada_invalida` con HTTP 422.
3. Apaga la composición manual antes de ejecutar los verificadores, para
   liberar los puertos. Las imágenes construidas siguen disponibles.

```powershell
python -m pip install httpx2==2.13.0
python scripts/verificar_dockerfile.py
python scripts/verificar_dockerfile.py interfaz/Dockerfile
python scripts/buscar_secretos.py asistente-soporte/api:0.3
python scripts/buscar_secretos.py asistente-soporte/interfaz:0.1
python scripts/verificar_stack.py
python scripts/verificar_entrega.py
```

Espera 7 de 7 reglas por Dockerfile, 5 de 5 comprobaciones de secretos por
imagen y 7 de 7 en el stack. El verificador de entrega llega a 7 de 7
cuando también está completo el registro de revisión.

## Cómo detener

```powershell
docker compose --env-file .env.example down
```

Si usaste la configuración local, omite `--env-file .env.example` también
al detener. Después de `down`, la lista de contenedores del proyecto queda vacía.

## Problemas frecuentes

- **Puerto ocupado**. Libera el 8000 o el 8080. Si cambias el puerto publicado,
  actualiza `compose.yaml`, las direcciones del README y `scripts/verificar_stack.py`.
- **HTTP 502 en la interfaz**. Comprueba que la API esté sana con
  `docker compose --env-file .env.example ps` y revisa
  `docker compose --env-file .env.example logs api`. La interfaz debe usar
  `http://api:8000` dentro de Compose.
- **La red del proyecto no está disponible**. Apaga con `down` y vuelve
  a ejecutar el comando de arranque.
- **`/salud` dice `sin clave`**. Es lo esperado con la plantilla. Si
  configuraste una clave local, revisa la precedencia de las variables y
  recrea los contenedores con el comando de arranque.

## Verificación cruzada

Para la revisión entre pares, cada revisor parte de un clon nuevo y sigue
solo estas instrucciones. Registra los comandos, sus resultados y cualquier
atasco en la [pauta de verificación cruzada](docs/verificacion_cruzada.md).
Si coordinan de forma asincrónica, acuerden una fecha de devolución del
registro. Si nadie puede revisar el despliegue, espera al menos un día y
repite el procedimiento desde un clon limpio y una terminal nueva. Declara
la autorrevisión en el registro y comunícaselo a quien evalúe la actividad.

## Documentación adicional

- [docs/bloque-40-ejecucion-end-to-end.md](docs/bloque-40-ejecucion-end-to-end.md): ejecución end-to-end y clasificación de fallos.
- [docs/bloque-40-ajuste-iterativo.md](docs/bloque-40-ajuste-iterativo.md): ajustes iterativos de configuración y prompt.
- [docs/bloque-40-ejecucion-completada.md](docs/bloque-40-ejecucion-completada.md): comprobaciones EJE-1 a EJE-5.
- [docs/bloque-41-registro-ejecucion.md](docs/bloque-41-registro-ejecucion.md): registro reproducible y protección ante secretos.
- [docs/registro_ejecucion.md](docs/registro_ejecucion.md): evidencia más reciente de la ejecución.
- [docs/respaldos.md](docs/respaldos.md): activación y retiro del modelo de respaldo.
- [docs/decision-arquitectura.md](docs/decision-arquitectura.md): decisiones de modelo, arquitectura y cálculo de costos.
- [docs/limites_metrica.md](docs/limites_metrica.md): límites conocidos de precisión, cobertura y F1, rúbrica y recomendación de revisión manual.
- [docs/decision_personalizacion.md](docs/decision_personalizacion.md): decisión de personalización aplicada al servicio RAG del proyecto.
- [docs/checklist_gate2.md](docs/checklist_gate2.md): checklist de evidencias, criterios no compensables y pendientes de entrega.
- [docs/registro_resultados.txt](docs/registro_resultados.txt): registro de resultados de pruebas y evaluaciones del proyecto.

## Notas importantes

- Los módulos de `src/GATE_2` están pensados para ejecutarse como scripts desde la raíz del proyecto.
- Los clientes de Gemini requieren `GEMINI_API_KEY` para hacer llamadas a la API.
- En caso de 429, 5xx, timeout o problemas de conexión, el cliente modular reintenta automáticamente hasta un máximo configurado.
- Los errores de autenticación (401/403) se consideran permanentes y no se reintentan.
- El cálculo de costo es local y estimado; no representa una factura real.

## Bloque 39 — Pruebas parciales antes de la integración completa

La cadena de soporte en [servicio/cadena.py](servicio/cadena.py) usa un manual
simulado. Se ejecuta de forma independiente de la API de reportes post-ETL.
Las pruebas usan datos locales y se ejecutan sin red, claves ni Docker.

| Componente | Entrada | Salida | Datos o doble de prueba |
| --- | --- | --- | --- |
| `recuperar` | Pregunta | Lista de fragmentos con `fuente` y `texto` | Manual en memoria |
| `construir_prompt` | Pregunta y fragmentos | Prompt como texto | Fragmentos escritos en la prueba |
| `generar` | Prompt | Respuesta como texto | Modelo simulado con prompts escritos en la prueba |
| `empaquetar` | Respuesta y fragmentos | Pareja de texto y lista de fuentes únicas | Fragmentos escritos en la prueba |

Ejecuta primero las pruebas por componente y luego las de par y cadena
completa. La prueba con el modelo espía comprueba el contexto que recibe
el modelo y la respuesta que devuelve la cadena.

```powershell
python -m pytest tests/parciales --ignore=tests/parciales/test_cadena.py -q
python -m pytest tests/parciales/test_cadena.py -q
python -m pytest tests/parciales tests/test_api.py -q
```

Los cinco defectos se probaron de uno en uno en copias temporales de la cadena.

| Defecto introducido | Fallos en el componente | Fallos de par y cadena |
| --- | ---: | ---: |
| D1 · El recuperador devuelve una lista vacía | 2 | 3 |
| D2 · El prompt pierde el contexto | 2 | 3 |
| D3 · El modelo devuelve un objeto | 2 | 1 |
| D4 · El empaquetador repite fuentes | 1 | 0 |
| D5 · El recuperador renombra el campo `texto` | 3 | 3 |

### Diagnóstico de un contrato roto

Ejecuta `python -m scripts.qa.diagnostico` desde la raíz para revisar la salida de
cada etapa. La [guía de diagnóstico](docs/diagnosticos.md) muestra cómo
reproducir el renombre de un campo, localizar qué componente incumple el
contrato y verificar el arreglo por la interfaz.

### Actividad práctica de pruebas parciales

El [plan de pruebas parciales](docs/pruebas_parciales.md) cubre seis
componentes y registra los defectos detectados. Ejecuta
`python -m scripts.qa.verificar_parciales` desde la raíz para verificar el plan.

## Bloque 40 — Ejecución end-to-end con datos simulados

La suite completa recorre la interfaz, la red HTTP y la cadena simulada
mediante catorce escenarios reproducibles. Los escenarios viven en
[scripts/qa/escenarios.py](scripts/qa/escenarios.py) y el ejecutor está en
[scripts/qa/ejecutar_escenarios.py](scripts/qa/ejecutar_escenarios.py).

Con los dos servicios levantados, ejecuta:

```powershell
python -m scripts.qa.ejecutar_escenarios
python -m scripts.qa.ejecutar_escenarios --destino api
python -m scripts.qa.ejecutar_escenarios --dos-veces
```

El ejecutor no se detiene ante el primer fallo y compara estado, texto y
fuentes. Los milisegundos son informativos y no forman parte de la firma
de repetibilidad.

La [guía completa del Bloque 40](docs/bloque-40-ejecucion-end-to-end.md)
explica cada escenario, cómo interpretar los fallos y cómo diagnosticar
configuración, código y errores del escenario.

### Ajuste iterativo de prompts y configuración

Sobre la línea de base se aplicaron ajustes medidos sobre el prompt y la
recuperación. La [guía de ajuste iterativo](docs/bloque-40-ajuste-iterativo.md)
describe las cuatro iteraciones y el método para conservar solo los cambios
que mejoran el sistema completo.

Los resultados finales incluyen dos escenarios de control E-13 y E-14 y
la [bitácora de ajustes](docs/bitacora_ajustes.md), que registra cambios
conservados y descartados.

### Verificación final de la ejecución

Ejecuta `python -m scripts.qa.verificar_ejecucion` para comprobar la forma del conjunto
de escenarios, la bitácora, la disponibilidad de los servicios, el resultado
de los escenarios y su repetibilidad. La
[guía de ejecución completada](docs/bloque-40-ejecucion-completada.md)
describe las cinco comprobaciones EJE-1 a EJE-5.

## Bloque 41 — Registro de ejecución completa

El generador [scripts/qa/registrar_ejecucion.py](scripts/qa/registrar_ejecucion.py) crea
[registro_ejecucion.md](docs/registro_ejecucion.md) con el commit, el entorno,
las imágenes, las pruebas, los ajustes y los resultados de los escenarios.

Solo reescribe la zona automática entre `<!-- AUTO:INICIO -->` y
`<!-- AUTO:FIN -->`. Las secciones manuales deben completarse debajo del final
automático y se conservan en ejecuciones posteriores.

La [guía del registro](docs/bloque-41-registro-ejecucion.md) explica su uso,
la clasificación real/simulado y las protecciones ante secretos o servicios
detenidos.

La [guía de componentes de respaldo](docs/respaldos.md) explica cómo autorizar
el respaldo de Gemini en soporte, comprobar qué modelo atiende y documentar
su uso en el registro.

Ejecuta `python -m scripts.qa.verificar_registro` desde la raíz para comprobar la
estructura del documento, las notas manuales, la vigencia del commit, las
cifras, la declaración del respaldo y la ausencia de secretos.

El cierre completo se puede reproducir con:

```powershell
docker compose up -d --build --wait
python -m pytest -q
python -m scripts.qa.ejecutar_escenarios --dos-veces
python -m scripts.qa.verificar_ejecucion
python -m scripts.qa.registrar_ejecucion
python -m scripts.qa.verificar_registro
```

## Matriz de Pruebas

Actividad del **Bloque 42**.

La matriz propia del proyecto está en `scripts/qa/matriz_pruebas.py`. Contiene escenarios
válidos, inválidos y de borde que protegen los requisitos imprescindibles
de la ficha.

```console
python -m scripts.qa.ejecutar_matriz --escribir
python -m scripts.qa.verificar_matriz
python -m pytest tests/parciales/test_matriz.py -q
```

## Detección de alucinaciones y defensas del soporte

Actividad del **Bloque 43**.

El flujo de soporte (`/soporte/consultas`) valida la respuesta contra los
fragmentos recuperados, filtra patrones conocidos de inyección, elimina
instrucciones internas y credenciales con formato reconocido, y evita registrar
el texto de las preguntas. Estas reglas son heurísticas: no detectan por sí
solas afirmaciones agregadas ni números escritos con palabras.

Ejecuta los detectores, sus sondas, la batería local de ataques y la matriz
verificable de riesgos desde la raíz:

```powershell
python -m pytest tests/parciales/test_fundamentacion.py tests/parciales/test_seguridad.py -q
python -m scripts.qa.registrar_alucinaciones --escribir
python -m scripts.qa.verificar_mitigaciones
python -m scripts.qa.verificar_mitigaciones --solo-salida
python -m scripts.qa.riesgos --escribir
python -m scripts.qa.verificar_riesgos
```

Los ataques se prueban únicamente en memoria con modelos de prueba; no apuntes
estas pruebas a servicios reales. El registro de riesgos del Bloque 43 se
guarda en `docs/matriz_riesgos_bloque43.md` para conservar la matriz previa del
proyecto.


## Diario de fricción

Actividad del **Bloque 44**.

La auditoría inicial de este README y sus fuentes está en
[docs/diario_de_friccion.md](docs/diario_de_friccion.md). Para contar las filas
y comprobar que el README conserva las secciones que esas fricciones pedían:

```console
python -m scripts.documentacion.contar_friccion
python -m scripts.documentacion.contar_friccion --readme README.md
```

## Verificación del README y prueba en frío

El verificador cruza el README con las variables, rutas, comandos, puertos,
secretos y versión de Python reales del proyecto. También ejecuta la suite de
pruebas local:

```console
python -m scripts.documentacion.verificar_readme
```

Para comprobar las funciones del verificador y las diez secciones del diario:

```console
python -m pytest tests/parciales/test_readme.py -q
```

La prueba en frío clona la última versión guardada en Git, crea un entorno
virtual, sigue los comandos del README, corre las pruebas y verifica la API.
Guarda primero en un commit el README y los archivos nuevos; un clon no incluye
cambios sin commit. Antes de ejecutarla, asegúrate también de que el puerto 8000
esté libre:

```console
python -m scripts.entrega.probar_en_frio
```

La actividad completa y sus casos de fallo están documentados en el propio
verificador y en la prueba en frío; ambos terminan con código distinto de cero
si encuentran una discrepancia.
Para la metodología, los fallos esperados y el autochequeo, consulta
[docs/bloque-44-readme-tecnico.md](docs/bloque-44-readme-tecnico.md).

## Referencia de la API (Bloque 45)

[docs/api.md](docs/api.md) describe los endpoints públicos, sus parámetros y
los estados HTTP. Incluye nueve peticiones ejecutadas en memoria contra
FastAPI. Desde la raíz, con el entorno virtual activo, puedes regenerar la
referencia y verificar si coincide con el servicio:

```console
python -m scripts.documentacion.generar_api_md
python -m scripts.documentacion.generar_api_md --comprobar
python -m pytest tests/parciales/test_api_md.py -q
```

La generación usa las dependencias de `requirements.txt` y el CSV de prueba
del repositorio. Los ejemplos funcionan sin levantar Uvicorn ni usar claves.
Cuando agregues una operación a OpenAPI, añade su petición en `scripts/documentacion/ejemplos_api.py`.

La [prueba cruzada de transferencia](docs/prueba_transferencia.md) contiene el
protocolo para un compañero y el registro de las pasadas. Guarda los tiempos y
observaciones reales en `scripts/documentacion/transferencia.py`, luego regenera y verifica el registro:

```console
python -m scripts.documentacion.registrar_transferencia --escribir
python -m scripts.documentacion.verificar_transferencia
```

## Siguientes pasos

- ampliar el repositorio con más casos de uso y módulos funcionales;
- añadir pruebas de integración para prompt engineering;
- encapsular la lógica de llamadas a la API para reutilizarla en otros proyectos;
- incorporar métricas más avanzadas de evaluación de salidas y calidad del texto.

## Changelog

El historial completo de cambios, incluyendo las actualizaciones recientes y
las entradas anteriores, está en [CHANGELOG.md](CHANGELOG.md).
