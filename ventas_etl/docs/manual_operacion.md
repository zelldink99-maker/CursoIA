# Manual de operación de VentasETL

## Carga y publicación

En ETL de ventas, sube un archivo Excel, elige la hoja y revisa el mapeo de columnas. Pulsa Validar para ver las filas aceptadas y rechazadas. Publicar incorpora las filas válidas y devuelve el identificador de ejecución. Repetir la misma publicación reutiliza la ejecución.

## Rechazos y duplicados

Revisa los rechazos desde el historial de ejecuciones. Corrige el archivo de origen y vuelve a cargarlo. El sistema identifica líneas repetidas con la clave de venta y línea de la organización.

## Filtros y exportación

Aplica el intervalo de fechas en Reportes para consultar el detalle y exportar Excel o PDF. Usa el mismo intervalo en el panel para contrastar los importes en pesos chilenos.

## Programaciones

Una programación revalida un archivo ya publicado. Puedes cambiar la frecuencia o pausarla. La ejecución programada conserva el historial de revalidaciones.

## Configuración de Gemini

Configuración muestra si Gemini está habilitado. Los totales, las órdenes y el detalle se calculan desde las ventas publicadas. Si Gemini falla, el chat conserva las métricas locales y muestra el modo de respaldo.
