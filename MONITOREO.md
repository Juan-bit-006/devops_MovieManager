# Monitoreo de Juan

Flujo: Flask `/metrics` → Prometheus → Grafana. La fuente y el dashboard se cargan desde archivos versionados, sin configurarlos manualmente en la interfaz.

## Arranque local

Iniciar Docker Desktop en modo Linux. Preparar `.env` siguiendo README y agregar `GRAFANA_ADMIN_USER=admin` y una contraseña aleatoria en `GRAFANA_ADMIN_PASSWORD`. No sobrescribir un `.env` existente ni subirlo a Git.

```powershell
docker compose -f docker-compose.yml -f docker-compose.monitoring.yml up --build -d
```

- Aplicación: http://localhost:8080
- Métricas: http://localhost:8080/metrics
- Prometheus: http://localhost:9090/targets (objetivo `moviemanager` en UP).
- Grafana: http://localhost:3000, credenciales del `.env`, carpeta MovieManager, dashboard MovieManager - HTTP.

Grafana y Prometheus se publican solo en localhost. El endpoint de métricas comparte el puerto de la aplicación; esta configuración está destinada a la demostración local. No exponer ese puerto directamente a Internet sin controles de acceso.

## Comprobación de los paneles

Navegar por catálogo, búsqueda y estadísticas, crear/editar/eliminar una película de demostración y visitar una ruta inexistente para generar 404. Esperar al menos dos recolecciones (10 segundos); para tasas y percentiles, generar tráfico durante uno o dos minutos. El panel de respuestas muestra los códigos HTTP y el de errores muestra solo 5xx. No se agrega una ruta que provoque errores artificiales en la aplicación.

El dashboard incluye disponibilidad del endpoint, solicitudes acumuladas, solicitudes por segundo/ruta, respuestas por código, latencia p95 y porcentaje de errores 5xx. Sin tráfico algunas series muestran No data. `up` confirma que Prometheus puede consultar las métricas, no la salud de PostgreSQL. `/estadisticas` sigue mostrando datos del catálogo, por separado.

Las etiquetas usan plantillas de rutas, no identificadores ni parámetros de búsqueda. Rutas desconocidas se agrupan como `unmatched`. Se excluyen `/metrics` y archivos estáticos del tráfico medido. Los contadores se reinician al reiniciar Flask; Prometheus conserva su historial siete días en un volumen. Grafana conserva su estado en otro volumen. Cambiar la contraseña en `.env` después del primer arranque no cambia automáticamente el administrador ya creado: cambiarla desde Grafana.

La instrumentación usa un registro por instancia Flask y está diseñada para el proceso único actual de `run.py`. Antes de migrar a varios workers, configurar la modalidad multiproceso de prometheus-client.

## Pruebas del código

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit -v -p no:cacheprovider
```

Las pruebas nuevas verifican contadores, tiempos, etiquetas acotadas, respuestas 500, exclusión del scraping y aislamiento entre instancias de Flask. La suite completa requiere la base temporal descrita en ENTREGA.md.

## Imagen publicada (paso conjunto posterior)

La imagen que estaba publicada antes de estos cambios no incluye `/metrics`. Después de integrar y publicar la nueva versión, usar su etiqueta SHA:

```powershell
$env:MOVIEMANAGER_IMAGE = 'ghcr.io/juan-bit-006/devops_moviemanager:sha-REEMPLAZAR'
docker compose -f docker-compose.yml -f docker-compose.ghcr.yml -f docker-compose.monitoring.yml up -d --no-build
```

Para detener, usar los mismos archivos y `down` en lugar de `up`. No agregar `-v` si se quieren conservar los datos.

## Referencias

- https://prometheus.github.io/client_python/registry/
- https://grafana.com/docs/grafana/latest/administration/provisioning/

La validación conjunta con Docker, la imagen publicada, las evidencias y la sustentación quedan pendientes para Juan después de integrar la parte de Carolina.

## Logs de Flask (Carolina)

Flask escribe a `stdout`/`stderr`; en Compose consulta los eventos recientes con:

```powershell
docker compose logs --follow --tail 100 web
```

Cada línea incluye fecha UTC ISO-8601, nivel y evento. `application_started` confirma el inicio. `request_completed` incluye método, plantilla de ruta (o `unmatched`), código HTTP y duración en milisegundos. `request_failed` identifica el tipo de excepción y la ruta para localizar errores sin copiar datos de la petición. Un 500 se devuelve con un cuerpo genérico; respuestas HTTP esperadas como 404 conservan su comportamiento normal.

No se registran query strings, formularios, cabeceras, cookies, IDs de rutas ni mensajes/tracebacks de excepciones. Para diagnosticar una falla, correlacionar hora, plantilla, método, estado y tipo de excepción; consultar el traceback en un entorno local controlado si hace falta. No usar `teardown_appcontext` como evento de cierre del servicio.

Las métricas conservan sus hooks y etiquetas existentes; las solicitudes se registran una vez y las solicitudes frecuentes a `/metrics` no se incluyen en los contadores Prometheus. Las pruebas unitarias de logs cubren formato UTC, eventos, aislamiento de handlers y ausencia de datos sensibles.

## Controles DevSecOps (Carolina)

En PR hacia `prod`, push a `prod` y ejecución manual, el job `security` ejecuta Gitleaks y construye la imagen runtime una sola vez para que Trivy analice esa misma imagen. Los informes de Trivy y Gitleaks se conservan como artefactos aunque el escaneo encuentre hallazgos. Se bloquea el job si Gitleaks detecta un secreto o Trivy encuentra vulnerabilidades HIGH/CRITICAL; estos resultados también bloquean la publicación. Trivy no descarta hallazgos sin corrección disponible.

En push a `prod`, el job de publicación recibe y publica el artefacto de imagen analizado por su SHA; no reconstruye una segunda imagen. Gitleaks analiza los archivos del checkout actual, no el historial Git; no se ejecutó una auditoría retroactiva. El informe SARIF se genera con valores redactados. Los secretos reales hallados deben rotarse con su propietario. No se deben incluir valores reales en tickets o logs. Las claves y contraseñas públicas exclusivas de servicios temporales de prueba no son credenciales de producción y no se agregan excepciones globales para ellas.

La ejecución local de pytest y las verificaciones remotas de estos escáneres quedan sujetas a la disponibilidad del entorno y a una ejecución real de GitHub Actions.
