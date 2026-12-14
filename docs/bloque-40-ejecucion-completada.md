# Tu solución completada de extremo a extremo (Bloque 40)

Esta actividad convierte la ejecución end-to-end en una entrega comprobable:
escenarios de usuario, ajustes documentados y un verificador que valida la
forma y la coherencia del resultado.

## Entrega

- `scripts/qa/escenarios.py`: al menos diez escenarios, cuatro categorías distintas y las
  categorías `fuera de alcance`, `error esperado` y `control`.
- `docs/bitacora_ajustes.md`: al menos dos iteraciones con las siete columnas
  completas y al menos una mejora conservada.
- `scripts/qa/verificar_ejecucion.py`: cinco comprobaciones ejecutables.

## Comprobaciones

| Identificador | Qué verifica |
|---|---|
| EJE-1 | Cantidad, categorías e identificadores únicos de los escenarios |
| EJE-2 | Formato y mejoras registradas en la bitácora |
| EJE-3 | Respuesta HTTP de interfaz y API en `/salud` |
| EJE-4 | Cumplimiento de todos los escenarios por la interfaz |
| EJE-5 | Dos corridas iguales y coherencia con la última cifra conservada |

## Ejecución

```powershell
docker compose up -d --build --wait --wait-timeout 120
python -m pytest -q
python -m scripts.qa.ejecutar_escenarios --dos-veces
python -m scripts.qa.verificar_ejecucion
```

El resultado esperado es:

```text
PASA  EJE-1 escenarios completos
PASA  EJE-2 bitácora de ajustes
PASA  EJE-3 la solución responde
PASA  EJE-4 los escenarios se cumplen
PASA  EJE-5 repetible y coherente con la bitácora

5 de 5 comprobaciones cumplidas
```

EJE-3 detiene el verificador si la solución no responde. EJE-4 compara el
resultado actual con los escenarios y EJE-5 impide que la bitácora declare
una cifra distinta de la corrida real.
