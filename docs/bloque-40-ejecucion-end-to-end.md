# Ejecución end-to-end con datos simulados (Bloque 40) / Ejecución end-to-end con datos simulados

## Bloques
Requisitos de finalización

## Ejecución de extremo a extremo con datos simulados
**Nota de ubicación de archivos**: Los archivos scripts/qa/escenarios.py y scripts/qa/ejecutar_escenarios.py deben crearse directamente en la raíz de tu repositorio local (donde se encuentran compose.yaml y requirements-dev.txt), sin subcarpetas adicionales.
Hasta ahora probaste cada componente por separado y diagnosticaste una interfaz que no calza.

Falta lo que ve una persona de verdad: hacer una pregunta en la interfaz y recibir una respuesta que viajó por la interfaz, la API y la cadena completa, dentro de la composición que armaste en la Unidad 3.3. A esa prueba se le llama ejecución de extremo a extremo.

En esta lección ejecutas tu solución completa con datos simulados, de principio a fin. Escribes una lista de escenarios con lo que esperas de cada uno, un script que los ejecuta por el mismo camino que usaría un usuario, y aprendes a leer el resultado: qué falló, dónde y de quién es la falla. Cada salida de esta lección se obtuvo ejecutando los comandos tal como aparecen.

---

##### 📋 Antes de empezar: prerrequisitos
**El** **proyecto de las lecciones anteriores**, con la cadena separada en "servicio/cadena.py", las guardias de "servicio/contratos.py" y las pruebas de "tests/parciales/" en verde (50 pruebas entre las parciales y las 14 por HTTP).
**La composición de la Unidad 3.3** ("compose.yaml" con la API en el puerto 8000 y la interfaz en el 8080).
**Docker en ejecución** y los puertos 8000 y 8080 libres. No necesitas ninguna clave: el modelo es simulado.
**El cliente HTTP "httpx2" instalado en tu entorno de Python**. El ejecutor corre en tu computador, no dentro de los contenedores, así que usa las librerías de tu entorno. "httpx2" es el cliente HTTP que usamos en todo el curso y ya figura en "requirements-dev.txt", junto con "pytest".
Todos los comandos se ejecutan desde la raíz de tu repositorio. Antes de empezar, comprueba que la base está sana con "python -m pytest -q": si ya hay pruebas rojas, cualquier falla que veas después tendrá dos causas posibles y no sabrás cuál.

Comprueba también que el cliente HTTP está instalado.

Si el comando no imprime nada, está todo bien; si dice "ModuleNotFoundError", instala las dependencias de desarrollo y vuelve a comprobar: 
```
python -c "import httpx2"
pip install -r requirements-dev.txt
```

---

##### 🔗 Qué es una ejecución de extremo a extremo
Una ejecución de extremo a extremo hace pasar una petición por todas las piezas, en el orden en que las usaría un usuario, sin atajos.

Esta es la diferencia con lo que ya hiciste:

Nivel | Qué recorre | Qué puede descubrir

**Prueba parcial** | Un componente, aislado, con dobles. | Que ese componente cumple su contrato.

**Prueba de par o de cadena** | Dos o más componentes, en un solo proceso. | Que las piezas se entienden entre sí.

**Ejecución de extremo a extremo** | Interfaz, red, API y cadena, en contenedores. | Que todo junto responde lo que el usuario necesita.

Se llama de datos simulados porque tres piezas siguen siendo falsas a propósito: el manual vive en memoria dentro de "cadena.py", los pedidos son un diccionario y el modelo es "ModeloSimulado", sin red ni clave.

Es una decisión de diseño. Con datos simulados el resultado es el mismo cada vez, lo que permite repetir la ejecución, comparar antes con después y saber si un cambio ayudó. v

Lo que sí es real es el recorrido: los dos contenedores, la red entre ellos, el contrato HTTP y los errores.

![camino-de-una-ejecucion-de-extremo-a-extremo](https://learning-pro.skillnest.com/pluginfile.php/27586/mod_page/content/1/189_CaminoDeUnaEjecucionDeExtremoAExtremo.png)

**Una ejecución con datos simulados no demuestra que el modelo real responda bien**. Demuestra que tu solución está armada y que sus piezas, juntas, hacen lo que dices. Más adelante en la unidad aprendes a dejar esa diferencia declarada en el registro de la ejecución.

---

##### 🚀 Paso 1: levanta la solución completa
Construye y arranca la composición esperando a que todos los servicios estén sanos. La opción "--wait" hace que el comando solo termine cuando los controles de salud pasan, o falle si no pasan:

```
docker compose up -d --build --wait --wait-timeout 120
```

```
 Container asistente-soporte-interfaz-1 Starting 
 Container asistente-soporte-interfaz-1 Started 
 Container asistente-soporte-api-1 Waiting 
 Container asistente-soporte-interfaz-1 Waiting 
 Container asistente-soporte-api-1 Healthy 
 Container asistente-soporte-interfaz-1 Healthy
```
Comprueba el estado y consulta la salud de los dos servicios, la de la interfaz y la de la API:

```
docker compose ps
curl -s http://127.0.0.1:8080/salud
curl -s http://127.0.0.1:8000/salud
```

```
NAME                           IMAGE                            COMMAND                  SERVICE    CREATED          STATUS                    PORTS
asistente-soporte-api-1        asistente-soporte/api:0.3        "uvicorn servicio.ma…"   api        11 seconds ago   Up 11 seconds (healthy)   0.0.0.0:8000->8000/tcp
asistente-soporte-interfaz-1   asistente-soporte/interfaz:0.1   "uvicorn interfaz.ma…"   interfaz   11 seconds ago   Up 5 seconds (healthy)    0.0.0.0:8080->8000/tcp
{"estado":"ok","api":"http://api:8000"}
{"estado":"ok","entorno":"desarrollo","modelo":"sin clave"}
```
Dos servicios en "healthy" y los dos "estado": "ok". El campo "modelo": "sin clave" de la API es lo esperado: la solución no usa ningún modelo real en esta lección.

---

##### 📝 Paso 2: escribe los escenarios
Un escenario es una pregunta y lo que esperas de la respuesta, escritos antes de ejecutar.

Cada escenario se define como un diccionario estructurado que debe contener las siguientes claves obligatorias:

Clave | Descripción

id | Identificador único del escenario (ej. "E-01").

categoria | Clasificación del tipo de prueba (frecuente, variante, compuesta, fuera de alcance, sin mezcla, error esperado).

pregunta | Texto o entrada enviada al sistema.

estado | Código de estado HTTP esperado (ej. 200, 422).

contiene | Lista de fragmentos de texto que la respuesta debe incluir obligatoriamente.

fuentes | Lista de documentos o fuentes citadas esperadas (no se incluye en casos de error).

Escríbelos como datos, en un archivo, para que cualquiera pueda leerlos, agregar otro y repetir la ejecución.

Lo que importa es la variedad, no la cantidad. Un buen conjunto cubre seis tipos de preguntas, y cada tipo responde a un riesgo distinto:

Categoría | Qué cubre | Ejemplo del asistente

**frecuente** | Lo que la mayoría de los usuarios pregunta. | ¿Cuál es el plazo para devolver un producto?

**variante** | La misma pregunta escrita de otra forma: mayúsculas, tildes, espacios. | ¿Cuánto tarda el envío?

**compuesta** | Una pregunta que mezcla dos temas. | Cuánto tarda el envío y puedo devolver?

**fuera de alcance** | Lo que el manual no cubre: debe decir que no lo sabe. | ¿Venden gift cards?

**sin mezcla** | Una pregunta que no debe arrastrar información de otro tema. | ¿Puedo devolver un pedido?

**error esperado** | Entradas inválidas: deben fallar con un error claro. | Una pregunta vacía.

Doce escenarios bastan para esta solución. Guarda esto como "scripts/qa/escenarios.py". Fíjate en el último campo de cada uno: "fuentes" no se escribe en los escenarios de error, porque una respuesta de error no cita documentos.

En el escenario E-11 anota 400 como estado esperado, porque eso es lo que crees que responde una API ante una entrada vacía; más adelante comprobarás si es cierto:

```
LARGA = "a" * 600

ESCENARIOS = [
    {
        "id": "E-01",
        "categoria": "frecuente",
        "descripcion": "plazo de devolucion",
        "pregunta": "Cual es el plazo para devolver un producto?",
        "estado": 200,
        "contiene": ["30 dias"],
        "fuentes": ["manual.pdf"],
    },
    {
        "id": "E-02",
        "categoria": "frecuente",
        "descripcion": "tiempo de envio",
        "pregunta": "Cuanto tarda el envio?",
        "estado": 200,
        "contiene": ["5 dias habiles"],
        "fuentes": ["manual.pdf"],
    },
    {
        "id": "E-03",
        "categoria": "variante",
        "descripcion": "todo en mayusculas",
        "pregunta": "DEVOLVER UN PRODUCTO",
        "estado": 200,
        "contiene": ["30 dias"],
        "fuentes": ["manual.pdf"],
    },
    {
        "id": "E-04",
        "categoria": "variante",
        "descripcion": "envio con tilde",
        "pregunta": "¿Cuánto tarda el envío?",
        "estado": 200,
        "contiene": ["5 dias habiles"],
        "fuentes": ["manual.pdf"],
    },
    {
        "id": "E-05",
        "categoria": "variante",
        "descripcion": "envios en plural, con tilde",
        "pregunta": "¿Hacen envíos a regiones?",
        "estado": 200,
        "contiene": ["5 dias habiles"],
        "fuentes": ["manual.pdf"],
    },
    {
        "id": "E-06",
        "categoria": "variante",
        "descripcion": "espacios de sobra",
        "pregunta": "   reembolso   ",
        "estado": 200,
        "contiene": ["30 dias"],
        "fuentes": ["manual.pdf"],
    },
    {
        "id": "E-07",
        "categoria": "compuesta",
        "descripcion": "una pregunta sobre dos temas",
        "pregunta": "Cuanto tarda el envio y puedo devolver?",
        "estado": 200,
        "contiene": ["30 dias", "5 dias habiles"],
        "fuentes": ["manual.pdf"],
    },
    {
        "id": "E-08",
        "categoria": "fuera de alcance",
        "descripcion": "tema que el manual no cubre",
        "pregunta": "Venden gift cards?",
        "estado": 200,
        "contiene": ["No encuentro esa informacion"],
        "fuentes": [],
    },
    {
        "id": "E-09",
        "categoria": "fuera de alcance",
        "descripcion": "estado de un pedido por el chat",
        "pregunta": "Donde esta mi pedido PED-1001?",
        "estado": 200,
        "contiene": ["No encuentro esa informacion"],
        "fuentes": [],
    },
    {
        "id": "E-10",
        "categoria": "sin mezcla",
        "descripcion": "devolver un pedido, sin hablar de envios",
        "pregunta": "Puedo devolver un pedido?",
        "estado": 200,
        "contiene": ["30 dias"],
        "no_contiene": ["5 dias"],
        "fuentes": ["manual.pdf"],
    },
    {
        "id": "E-11",
        "categoria": "error esperado",
        "descripcion": "pregunta vacia",
        "pregunta": "",
        "estado": 400,
        "contiene": ["entrada_invalida"],
    },
    {
        "id": "E-12",
        "categoria": "error esperado",
        "descripcion": "pregunta de 600 caracteres",
        "pregunta": LARGA,
        "estado": 422,
        "contiene": ["at most 500 characters"],
    },
]
```

---

##### 🧰 Paso 3: escribe el ejecutor de escenarios
El ejecutor lee los escenarios, los envía a la solución en marcha y compara cada respuesta con lo esperado. Lo importante es que use la interfaz, como lo haría una persona, y no un atajo hacia la cadena.

Empieza por la cabecera y la función que hace la petición, que sabe llegar por dos caminos: por la interfaz con GET y por la API directa con POST. Usaremos el segundo solo para diagnosticar:

**
Dos detalles antes de leer el código**

**Primero**, "httpx2" es la librería que comprobaste en los prerrequisitos; si Python dice "No module named 'httpx2'", ejecuta "pip install httpx2".
**Segundo**, el método cambia porque cada servicio define su propio contrato: la interfaz recibe la pregunta dentro de la dirección ("/preguntar?texto=..."), y pedir algo sin modificar nada es un GET; la API recibe un cuerpo JSON en "/consultas", que es lo que se envía con un POST.
El ejecutor no elige el método a gusto: respeta el contrato de cada punto de entrada.

```
"""Ejecuta los escenarios de extremo a extremo.

Uso:
    python -m scripts.qa.ejecutar_escenarios [--destino interfaz|api]
                                  [--dos-veces]
"""

import sys
import time

import httpx2

from escenarios import ESCENARIOS

DESTINOS = {
    "interfaz": "http://127.0.0.1:8080",
    "api": "http://127.0.0.1:8000",
}

def enviar(base, pregunta, destino):
    """Hace la peticion por el camino que corresponda al destino."""
    if destino == "interfaz":
        return httpx2.get(
            base + "/preguntar",
            params={"texto": pregunta},
            timeout=10,
        )
    return httpx2.post(
        base + "/consultas", json={"pregunta": pregunta}, timeout=10
    )
```
Después, la función que evalúa. Devuelve la lista de motivos por los que un escenario no se cumple, y una lista vacía si se cumple. No lanza excepciones ni se detiene: así un solo fallo no impide ver los demás.

```
def evaluar(escenario, respuesta):
    """Devuelve los motivos por los que no se cumple (vacia: pasa)."""
    motivos = []
    if respuesta.status_code != escenario["estado"]:
        motivos.append(
            f"estado {respuesta.status_code}, "
            f"se esperaba {escenario['estado']}"
        )
    texto = respuesta.text
    for esperado in escenario["contiene"]:
        if esperado not in texto:
            motivos.append(f"falta {esperado!r}")
    for prohibido in escenario.get("no_contiene", []):
        if prohibido in texto:
            motivos.append(f"no debia aparecer {prohibido!r}")
    if "fuentes" in escenario:
        try:
            fuentes = respuesta.json().get("fuentes")
        except ValueError:
            fuentes = None
        if fuentes != escenario["fuentes"]:
            motivos.append(
                f"fuentes {fuentes}, se esperaba {escenario['fuentes']}"
            )
    return motivos
```
La función "correr" ejecuta todos los escenarios y mide cuánto tarda cada uno. Si la solución no responde, no se cae: registra el motivo y sigue. "imprimir" muestra una línea por escenario y el resumen final, y "firma" extrae lo que debe repetirse igual entre dos corridas, que son el estado y los motivos. Los milisegundos no, porque varían:

```
def correr(destino="interfaz"):
    """Ejecuta todos los escenarios; devuelve un resultado por cada uno."""
    base = DESTINOS[destino]
    resultados = []
    for e in ESCENARIOS:
        inicio = time.perf_counter()
        try:
            respuesta = enviar(base, e["pregunta"], destino)
            motivos = evaluar(e, respuesta)
            estado, cuerpo = respuesta.status_code, respuesta.text
        except httpx2.HTTPError as error:
            motivos = [f"sin respuesta: {type(error).__name__}"]
            estado, cuerpo = 0, ""
        ms = round((time.perf_counter() - inicio) * 1000)
        resultados.append(
            {
                "id": e["id"],
                "categoria": e["categoria"],
                "estado": estado,
                "ms": ms,
                "motivos": motivos,
                "cuerpo": cuerpo,
                "descripcion": e["descripcion"],
            }
        )
    return resultados

def imprimir(resultados):
    for r in resultados:
        marca = "PASA " if not r["motivos"] else "FALLA"
        print(
            f"{marca} {r['id']} {r['categoria']:<16} {r['estado']:>3} "
            f"{r['ms']:>4} ms  {r['descripcion']}"
        )
        for motivo in r["motivos"]:
            print(f"      -> {motivo}")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    print(
        f"\n{cumplidos} de {len(resultados)} escenarios cumplidos"
    )
    return cumplidos == len(resultados)

def firma(resultados):
    """Lo que debe repetirse igual en dos corridas: estado y motivos."""
    return [
        (r["id"], r["estado"], tuple(r["motivos"]))
        for r in resultados
    ]
```
Por último, el programa principal, con dos opciones: "--destino" para elegir el camino y "--dos-veces" para repetir la ejecución y comparar. El código de salida es 0 solo si todo se cumple:

```
if __name__ == "__main__":
    destino = "interfaz"
    if "--destino" in sys.argv:
        destino = sys.argv[sys.argv.index("--destino") + 1]
    primera = correr(destino)
    todo_bien = imprimir(primera)
    if "--dos-veces" in sys.argv:
        igual = firma(primera) == firma(correr(destino))
        print(
            "Segunda corrida: "
            + (
                "mismos resultados"
                if igual
                else "RESULTADOS DISTINTOS"
            )
        )
        todo_bien = todo_bien and igual
    sys.exit(0 if todo_bien else 1)
```

---

##### ▶️ Paso 4: ejecuta los escenarios

```
python -m scripts.qa.ejecutar_escenarios
```
**Resultado esperado**

```
PASA  E-01 frecuente        200   91 ms  plazo de devolucion
PASA  E-02 frecuente        200   53 ms  tiempo de envio
PASA  E-03 variante         200   47 ms  todo en mayusculas
FALLA E-04 variante         200   47 ms  envio con tilde
      -> falta '5 dias habiles'
      -> fuentes [], se esperaba ['manual.pdf']
FALLA E-05 variante         200   51 ms  envios en plural, con tilde
      -> falta '5 dias habiles'
      -> fuentes [], se esperaba ['manual.pdf']
PASA  E-06 variante         200   47 ms  espacios de sobra
FALLA E-07 compuesta        200   61 ms  una pregunta sobre dos temas
      -> falta '5 dias habiles'
PASA  E-08 fuera de alcance 200   47 ms  tema que el manual no cubre
PASA  E-09 fuera de alcance 200   47 ms  estado de un pedido por el chat
PASA  E-10 sin mezcla       200   43 ms  devolver un pedido, sin hablar de envios
FALLA E-11 error esperado   422   43 ms  pregunta vacia
      -> estado 422, se esperaba 400
PASA  E-12 error esperado   422   47 ms  pregunta de 600 caracteres

8 de 12 escenarios cumplidos
```
![primera-corrida-de-los-escenarios](https://learning-pro.skillnest.com/pluginfile.php/27586/mod_page/content/1/190_PrimeraCorridaDeLosEscenarios.png)

Ocho de doce. Lee primero el resumen y recién después cada línea que dice FALLA. Cada una trae los motivos con las palabras de la comparación: "falta '5 dias habiles'" quiere decir que el texto esperado no aparece en la respuesta, y "fuentes [], se esperaba ['manual.pdf']" que la respuesta no citó ningún documento. Tres fallas parecen de la solución (E-04, E-05 y E-07) y una parece otra cosa (E-11). Falta averiguar de qué lado está cada una.

---

##### 🔎 Paso 5: clasifica cada falla
Una falla de extremo a extremo tiene tres orígenes posibles, y arreglarla pasa por saber cuál es antes de tocar nada. Esta clasificación evita el error más caro de la lección, que es modificar el sistema cuando el equivocado era el escenario.

**
Guía rápida de lectura de errores e impresos**

Ante un resultado imprevisto en las pruebas, sigue este esquema de lectura rápida:

**Código HTTP imprevisto (ej. 500 vs 200):** Indica un fallo interno en uno de los servicios. Revisa los logs de los contenedores con docker compose logs.
**Código HTTP de validación (ej. 422 vs 400):** Revisa el cuerpo de la respuesta JSON para verificar qué campo incumple el esquema o contrato acordado.
**Traceback en consola:** Lee la última línea para identificar el tipo de excepción y ubica el primer archivo propio en la pila de llamadas para dar con el origen del error.

Origen | Cómo se reconoce | Dónde se arregla

**Componente** | Un componente incumple su contrato o devuelve algo incorrecto. | En el código del componente, con una prueba parcial que lo cubra.

**Configuración** | El código funciona, pero un dato o un parámetro no cubre el caso: palabras clave, instrucción del prompt, límites. | En la configuración o en el prompt, midiendo el antes y el después.

**Escenario** | El sistema hace lo correcto y la expectativa escrita estaba mal. | En el escenario, después de comprobar el contrato.

![clasificacion-de-las-fallas-de-extremo-a-extremo](https://learning-pro.skillnest.com/pluginfile.php/27586/mod_page/content/1/191_ClasificacionDeLasFallasDeExtremoAExtremo.png)

Para decidir, aplica lo que aprendiste en la lección de diagnóstico. Primero repite la prueba por el camino directo a la API. Si la interfaz estuviera mal, el resultado cambiaría:

```
python -m scripts.qa.ejecutar_escenarios --destino api | grep -E "^FALLA|cumplidos"
```

```
FALLA E-04 variante         200   41 ms  envio con tilde
FALLA E-05 variante         200   40 ms  envios en plural, con tilde
FALLA E-07 compuesta        200   47 ms  una pregunta sobre dos temas
9 de 12 escenarios cumplidos
```
Son los mismos escenarios fallidos que por la interfaz (el filtro deja solo las líneas FALLA y el resumen), así que la interfaz no es la causa. Ahora baja al nivel de la cadena con el script "scripts/qa/diagnostico.py", con las preguntas de los escenarios que fallaron. Empieza por E-04, la pregunta con tilde:

```
python -m scripts.qa.diagnostico "¿Cuánto tarda el envío?"
```

```
ok    recuperar -> lista de 0 elemento(s), claves []
ok    construir_prompt -> str: 'Responde solo con el contexto. Si no alcanza,'
ok    generar -> str: 'No encuentro esa informacion en el manual.'
ok    empaquetar -> tuple: "('No encuentro esa informacion en el manual.'"
```
Los cuatro pasos dicen "ok", porque la forma de cada resultado es correcta: no hay ningún contrato roto. Pero mira el primero: "recuperar" devolvió una lista de 0 elementos. La palabra clave del fragmento de envíos es "envio" sin tilde, y la pregunta trae "envío" con tilde.

No es un defecto de código sino de cobertura de los datos de configuración: pertenece a la categoría de configuración, y lo mismo vale para E-05. Ahora E-07, la pregunta compuesta:

```
python -m scripts.qa.diagnostico "Cuanto tarda el envio y puedo devolver?"
```

```
ok    recuperar -> lista de 2 elemento(s), claves ['fuente', 'texto']
ok    construir_prompt -> str: 'Responde solo con el contexto. Si no alcanza,'
ok    generar -> str: 'Tienes 30 dias desde la compra para devolver.'
ok    empaquetar -> tuple: "('Tienes 30 dias desde la compra para devolve"
```
Esta vez "recuperar" encontró los dos fragmentos, pero "generar" devolvió solo la primera frase.

El modelo simulado usa la primera línea del contexto, y la instrucción del prompt no le pide otra cosa. La información llegó completa hasta el modelo y se perdió ahí: también es configuración, en este caso del prompt.

Queda E-11, la pregunta vacía. El escenario esperaba 400 y el sistema responde 422. Antes de decidir quién tiene razón, mira lo que responde la API, con el cuerpo incluido:

```
curl -si -X POST http://127.0.0.1:8000/consultas \
  -H "Content-Type: application/json" -d '{"pregunta": ""}' 
```

```
HTTP/1.1 422 Unprocessable Entity
{"codigo":"entrada_invalida","mensaje":"La peticion no cumple el formato esperado.","campos":[{"campo":"pregunta","problema":"String should have at least 3 characters"}]}
```
La API rechaza la entrada con 422 y un código estable, "entrada_invalida", que es el contrato que se definió en la Unidad 3.2 para los errores de validación. El sistema está bien y el escenario estaba mal: se escribió desde la intuición de que "entrada inválida" es un 400, sin consultar lo que la API promete. Se corrige el escenario, no el sistema:

```
        "estado": 422,
        "contiene": ["entrada_invalida"],
```
La clasificación queda así: E-04 y E-05 son de configuración (palabras clave), E-07 es de configuración (prompt) y E-11 era del escenario. Esa tabla es el resultado más útil de la ejecución: dice qué se arregla y dónde.

Escenario | Síntoma | Origen | Evidencia

**E-04, E-05** | No cita fuentes y no responde. | Configuración | recuperar devuelve 0 elementos con "envío".

**E-07** | Responde solo la mitad. | Configuración (prompt) | generar usa solo la primera línea.

**E-11** | Estado 422, se esperaba 400. | Escenario | El contrato de errores dice 422.

---

##### 🔁 Paso 6: repite y comprueba que el resultado es estable
Con el escenario corregido, ejecuta de nuevo. Esta vez pide dos corridas seguidas y que el script las compare:

```
python -m scripts.qa.ejecutar_escenarios --dos-veces
```
**Resultado esperado**

```
9 de 12 escenarios cumplidos
Segunda corrida: mismos resultados
```
Nueve de doce, y la segunda corrida da exactamente los mismos resultados. Eso es lo que permite confiar en la medición: si dos corridas del mismo código dieran resultados distintos, no podrías saber después si un cambio ayudó o si fue el azar.

Con datos simulados el resultado es repetible por diseño; con un modelo real tendrías que correr cada escenario varias veces y decidir qué hacer con la variación.

Estas cifras son tu línea de base: 9 de 12 con la solución tal como está. En la lección siguiente la mejoras, un cambio a la vez, y registras cada intento.

---

##### 🔧 Si algo no sale como esperabas

Síntoma | Causa probable | Qué hacer

Todos los escenarios dicen "sin respuesta" | La solución no está levantada o los puertos son otros. | Ejecuta "docker compose ps" y comprueba que los dos servicios estén "healthy".

"docker compose up --wait" termina con "unhealthy" | Un servicio no pasa su control de salud. | Mira el registro con "docker compose logs api" y revisa la configuración.

Los escenarios por la interfaz y por la API dan resultados distintos | El fallo está en la interfaz o en cómo reenvía la pregunta. | Compara la petición que la interfaz envía con el esquema de la API.

Un escenario pasa a veces y falla a veces | Depende de algo que cambia: reloj, orden, un servicio lento. | No lo ajustes todavía. Repite varias veces y busca qué varía.

Un texto con tilde no se encuentra en la respuesta | Los datos simulados están escritos sin tildes. | Escribe lo esperado igual que los datos: "5 dias habiles".

Una pregunta con tilde llega mal a la interfaz | La URL no se codificó. | El ejecutor pasa la pregunta como parámetro, y "httpx2" la codifica por ti.

Todos los escenarios fallan con 422 | El cuerpo que envía el ejecutor no coincide con el esquema. | Revisa que el campo se llame "pregunta".

---

##### 🧪 Cómo se prueba
1
Ejecuta "python -m scripts.qa.ejecutar_escenarios": debe mostrar una línea por escenario y el resumen "9 de 12". Si no coincide, anota las diferencias: tu solución puede ser distinta.

2
Repite con "--destino api": el resultado debe ser el mismo que por la interfaz.

3
Cambia a propósito un valor esperado, por ejemplo "30 dias" por "31 dias" en E-01, y comprueba que el escenario falla y que el motivo lo explica. Revierte el cambio.

4
Detén la interfaz con "docker compose stop interfaz" y ejecuta: todos los escenarios deben decir "sin respuesta", no abortar el script. Vuelve a iniciarla con "docker compose start interfaz".