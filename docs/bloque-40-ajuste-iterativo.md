# Ajuste iterativo de prompts y configuración (Bloque 40)

La línea de base de extremo a extremo fue de 9 de 12 escenarios. Esta
lección aplica ajustes medidos y controlados sobre el asistente de soporte.
Los cambios se realizan una palanca por vez y se conservan solo si mejoran
el conjunto completo de escenarios.

## Reglas del ajuste

| Regla | Qué evita |
|---|---|
| Una palanca por iteración | Mezclar cambios y perder la causa |
| Los mismos escenarios | Comparaciones no reproducibles |
| Medir con `N de M` | Decisiones basadas solo en impresiones |
| Anotar todos los intentos | Repetir cambios que ya fallaron |
| Descartar lo que empeora | Acumular compensaciones accidentales |

Las palancas pueden ser de configuración —palabras clave, límites o
umbrales— o de prompt —instrucciones que recibe el modelo—.

## Iteraciones realizadas

1. **Configuración:** se agregó `envío` a las palabras clave de envíos.
   Resultado: de 9/12 a 11/12. Se conserva.
2. **Prompt:** se hizo explícita la constante `INSTRUCCION` y se pidió usar
   todo el contexto. Resultado: de 11/12 a 12/12. Se conserva.
3. **Configuración descartada:** se probó agregar `pedido` a envíos.
   Resultado: de 12/12 a 10/12 y mezcla incorrecta de temas. Se revierte.
4. **Control:** se agregaron E-13 y E-14. Al descubrir que `despachos` no
   encontraba el fragmento, se agregó el prefijo `despach`. Resultado:
   de 13/14 a 14/14. Se conserva.

La bitácora completa está en [bitacora_ajustes.md](bitacora_ajustes.md).

## Prácticas de prueba

```powershell
python -m pytest tests/parciales/test_recuperar.py -q
python -m pytest -q
python -m scripts.qa.ejecutar_escenarios --dos-veces
```

Después de cambiar código de `servicio/`, reconstruye los contenedores:

```powershell
docker compose up -d --build --wait
```

El resultado esperado es 14 de 14 escenarios cumplidos y una segunda
corrida con los mismos resultados. Los controles deben renovarse en la
siguiente ronda: una vez usados para ajustar, dejan de ser independientes.
