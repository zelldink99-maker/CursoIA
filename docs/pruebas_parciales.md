# Plan de pruebas parciales del Bloque 39

El plan cubre las cuatro etapas de soporte, la configuración y el generador
de reportes post-ETL. El CSV temporal permite probar la lógica de reportes
con entradas controladas.

| Componente | Entrada | Salida | Doble | Archivo | Defecto introducido | Detectado |
| --- | --- | --- | --- | --- | --- | --- |
| recuperar | Pregunta | Lista de fragmentos con fuente y texto | Ninguno, manual en memoria | tests/parciales/test_recuperar.py | Renombra texto a contenido | Sí |
| construir_prompt | Pregunta y fragmentos | Prompt como texto | Fragmentos escritos en la prueba | tests/parciales/test_prompt.py | Omite el contexto | Sí |
| generar | Prompt | Respuesta como texto | Prompts escritos para ModeloSimulado | tests/parciales/test_modelo.py | Devuelve un diccionario con contexto | Sí |
| empaquetar | Respuesta y fragmentos | Pareja de texto y lista de fuentes únicas | Fragmentos escritos en la prueba | tests/parciales/test_empaquetar.py | Incluye fuentes repetidas | Sí |
| configuración | Variables ENTORNO y GEMINI_API_KEY | Entorno, estado booleano y clave de texto o ConfiguracionIncompleta | monkeypatch con valores ficticios o ausentes | tests/parciales/test_config.py | Pedir la clave ausente deja de lanzar la excepción | Sí |
| generar_reporte | Pregunta y CSV local | Pareja de reporte estructurado y lista de fuentes | CSV temporal y monkeypatch de la ruta | tests/parciales/test_reportes.py | Acepta filas duplicadas | Sí |

## Verificación

Desde la raíz, con el entorno virtual activo:

```text
python -m scripts.qa.verificar_parciales
python -m pytest tests/parciales -q
```

El verificador valida la tabla, la cantidad de pruebas y sus nombres, busca
dependencias prohibidas en los archivos, ejecuta cada archivo por separado
y comprueba el registro de defectos. Las seis filas reúnen 28 pruebas.
La carpeta completa suma 36, incluidas las de cadena y de guardias de contrato.

## Reproducir los defectos

Comandos para PowerShell 7 o Bash. El verificador ejecuta una prueba de referencia
antes de aplicar cada cambio en una copia temporal de `servicio/` y
`tests/parciales/`. Devuelve 0 si detecta el defecto, 1 si las pruebas siguen
pasando y 2 si la comprobación es inválida.

```text
python -m scripts.qa.verificar_defectos servicio/cadena.py '"texto": entrada["texto"]' '"contenido": entrada["texto"]' tests/parciales/test_recuperar.py
python -m scripts.qa.verificar_defectos servicio/cadena.py '{contexto}' '' tests/parciales/test_prompt.py
python -m scripts.qa.verificar_defectos servicio/cadena.py 'return lineas[0] if lineas else SIN_INFORMACION' 'return {"respuesta": lineas[0]} if lineas else SIN_INFORMACION' tests/parciales/test_modelo.py
python -m scripts.qa.verificar_defectos servicio/cadena.py 'if fragmento["fuente"] not in fuentes:' 'if True:' tests/parciales/test_empaquetar.py
python -m scripts.qa.verificar_defectos servicio/config.py 'if not clave:' 'if False:' tests/parciales/test_config.py
python -m scripts.qa.verificar_defectos servicio/logica.py 'if clave in claves_vistas:' 'if False:' tests/parciales/test_reportes.py
```

Una mutación adicional fuerza que el modelo aparezca configurado incluso
con la clave ausente o vacía. Dos pruebas la detectaron.

```text
python -m scripts.qa.verificar_defectos servicio/config.py 'return bool(os.environ.get("GEMINI_API_KEY"))' 'return True' tests/parciales/test_config.py
```
