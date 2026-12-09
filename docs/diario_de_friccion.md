# Diario de fricción del README

Proyecto seguido: repositorio CursoIA antes de actualizar la guía de inicio.
Fecha de auditoría: 2026-12-09.

Método: lectura del README y contraste con sus archivos fuente. No se hizo un
clon limpio ni se reinstalaron todas las dependencias; las filas describen
huecos documentales observados, no fallos de instalación reproducidos.

| Nº | Qué pasó | Qué faltaba | Sección |
|----|----------|-------------|---------|
| 1 | La primera sección explicaba la instalación antes de decir claramente qué resuelve el proyecto. | Una descripción breve de la API de reportes, el soporte simulado y los ejercicios de Gate 2. | Descripción |
| 2 | La API de reportes y la cadena de soporte aparecen en partes distintas del README; la relación entre sus rutas no quedaba clara al inicio. | Un mapa breve de los flujos principales y cuándo usar cada uno. | Descripción |
| 3 | El proyecto tiene `requirements.txt` y `requirements-runtime.txt`, pero al principio no se explicaba cuál instalar para desarrollo y cuál usa Docker. | El propósito de cada archivo de dependencias. | Instalación |
| 4 | En Windows, la activación con `Activate.ps1` puede ser bloqueada por la política de ejecución de PowerShell. | Una alternativa de activación o una solución para esa sesión. | Instalación |
| 5 | Los requisitos de Docker Compose y los puertos 8000 y 8080 estaban bastante después de la guía inicial. | Aclarar antes de empezar qué se necesita para la ruta local y para Compose. | Requisitos |
| 6 | `.env.example` define `MODELO` y `PERMITIR_RESPALDO` para soporte, además de `modeloIA` para Gate 2; no se distinguían todos sus propósitos en la sección inicial. | Una lista de variables con su alcance y valor por omisión. | Configuración |
| 7 | El comando local de Uvicorn y la guía de Docker aparecían después de varias secciones de actividades. | Un punto de entrada visible con el comando para arrancar localmente. | Cómo arrancar |
| 8 | El significado de `/salud` con `modelo_activo: simulado` y `modelo: sin clave` estaba explicado lejos del primer comando de inicio. | Una respuesta de salud esperada y una consulta de ejemplo para validar el servicio. | Cómo comprobar |
| 9 | La tabla de estructura describía carpetas, pero no ubicaba con claridad las matrices y herramientas de verificación en la raíz. | Un mapa corto de los archivos principales de ejecución y verificación. | Estructura |
| 10 | La razón para usar CSV determinista, modo simulado y recuperación por palabras estaba repartida entre documentación de arquitectura y bloques. | Decisiones resumidas con motivo y costo o limitación. | Decisiones |
| 11 | Las limitaciones del recuperador y del detector estaban en registros y guías separados, sin un resumen fácil de encontrar. | Una sección que nombre las limitaciones y enlace a su evidencia. | Limitaciones |
| 12 | Las indicaciones para puerto ocupado y otros problemas estaban al final, después de muchas secciones de actividades. | Un acceso claro a los síntomas comunes y sus soluciones. | Problemas frecuentes |
