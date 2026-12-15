# Sincronización con Instagram (vía Metricool)

Todos los días una tarea programada de Claude (además lee el calendario de Notion "Calendario Instagram Bloom Life", collection://da24d1b2-f0fe-826e-adee-87f2fc62039a, desde el 01/12, sin las filas de META ADS; el copy sale del texto de cada página, debajo del título "Caption"):

1. Lee de Metricool (marca **bloomlife**, id `8893651`) las publicaciones de @bloomlife.arg de los últimos 35 días y las de las influencers cargadas como competidores de los últimos 60 días.
2. Las guarda en `metricool.json` y corre `python3 sync/instagram.py metricool.json`.

El script:

- Une cada carrusel, post, reel o historia a la tarea de **Redes** que tiene la misma **Fecha de publicación** y el mismo **Formato**. Esa tarea pasa a **Hecho** con el link y las métricas (alcance, me gusta, comentarios, guardados, compartidos, vistas).
- Todas las publicaciones de los últimos 30 días se ven en Redes, en **Publicado en Instagram**, con fecha, formato, métricas y link (y la tarea, si coincidió con una).
- Las influencers (no las de UGC) que estén como competidores en Metricool suman sus publicaciones que nombran a Bloom Life o usan su código de descuento, con me gusta y comentarios. Si estaban Confirmadas o con Producto enviado, pasan a **Publicó**.

## Para que funcione

- Las tareas de Redes tienen que tener **Fecha de publicación** y **Formato**.
- Cada influencer tiene que tener su **@usuario** en la ficha y estar agregada como **competidor** en Metricool (Analítica → Instagram → Competidores → Añadir). Instagram solo deja ver me gusta y comentarios de cuentas ajenas, no el alcance.
- La sesión de Claude tiene que poder llegar a la base: en claude.ai → Configuración → Capacidades, agregar el dominio `ttzdyjkmyznemzowqzkj.supabase.co`.

## Columnas que se piden a Metricool

| Clave en metricool.json | Métricas, en este orden |
| --- | --- |
| posts | IGPO02, IGPO06, IGPO07, IGPO03, IGPO13, IGPO08, IGPO14, IGPO15, IGPO27 |
| reels | IGRE02, IGRE06, IGRE03, IGRE10, IGRE07, IGRE11, IGRE23, IGRE12, IGRE21 |
| historias | IGST02, IGST06, IGST07, IGST10 |
| competidores | IGCO02, IGCO07, IGCO10 |
| posts_competidores | IGCP01, IGCP11, IGCP04, IGCP06, IGCP07, IGCP08 |
| reels_competidores | IGCR01, IGCR04, IGCR03, IGCR06, IGCR07, IGCR08 |

Para probar sin guardar nada: `python3 sync/instagram.py metricool.json --prueba`.
