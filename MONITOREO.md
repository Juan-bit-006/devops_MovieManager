# Monitoreo, logs y seguridad

Flujo: Flask `/metrics` → Prometheus → Grafana. La fuente y el dashboard se cargan desde archivos versionados, sin configurarlos manualmente en la interfaz.

## Arranque local

Los comandos usan Bash (Linux o Git Bash de Windows). Iniciar Docker Engine en Linux o Docker Desktop con contenedores Linux en Windows. Preparar `.env` siguiendo README, incluyendo las credenciales de Grafana. No sobrescribir un `.env` existente ni subirlo a Git.

```bash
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

```bash
python -m pytest tests/unit -v -p no:cacheprovider
```

Activar primero el entorno virtual según Linux o Git Bash de Windows, como indica README. Las pruebas verifican contadores, tiempos, etiquetas acotadas, respuestas 500, exclusión del scraping y aislamiento entre instancias de Flask. La suite completa requiere la base temporal descrita en ENTREGA.md.

## Imagen publicada

No asumir que `latest` contiene los cambios locales de monitoreo, logs o imagen base. Después de integrar estos commits y confirmar una publicación exitosa, usar su etiqueta SHA:

```bash
export MOVIEMANAGER_IMAGE='ghcr.io/juan-bit-006/devops_moviemanager:sha-REEMPLAZAR'
docker pull "$MOVIEMANAGER_IMAGE"
docker compose -f docker-compose.yml -f docker-compose.ghcr.yml -f docker-compose.monitoring.yml up -d --no-build
```

Reemplazar `sha-REEMPLAZAR` por una etiqueta publicada antes de ejecutar. También se puede guardar `MOVIEMANAGER_IMAGE` en `.env`, como explica README, para reutilizarla en terminales nuevas. Para detener, usar los mismos archivos y `down` en lugar de `up`. No agregar `-v` si se quieren conservar los datos.

## Referencias

- https://prometheus.github.io/client_python/registry/
- https://grafana.com/docs/grafana/latest/administration/provisioning/

## Logs de Flask

Flask escribe a `stdout`/`stderr`; en Compose consulta los eventos recientes con:

```bash
docker compose logs --follow --tail 100 web
```

Cada línea incluye fecha UTC ISO-8601, nivel y evento. `application_started` confirma el inicio. `request_completed` incluye método, plantilla de ruta (o `unmatched`), código HTTP y duración en milisegundos. `request_failed` identifica el tipo de excepción y la ruta para localizar errores sin copiar datos de la petición. Un 500 se devuelve con un cuerpo genérico; respuestas HTTP esperadas como 404 conservan su comportamiento normal.

No se registran query strings, formularios, cabeceras, cookies, IDs de rutas ni mensajes/tracebacks de excepciones. Para diagnosticar una falla, correlacionar hora, plantilla, método, estado y tipo de excepción; consultar el traceback en un entorno local controlado si hace falta. No usar `teardown_appcontext` como evento de cierre del servicio.

`run.py` desactiva el registro de acceso con URL completa de Werkzeug mediante un request handler propio. Los hooks de Flask siguen registrando las solicitudes con plantillas; esto evita que el servidor duplique un acceso incluyendo sus parámetros de búsqueda.

Las métricas conservan sus hooks y etiquetas existentes; las solicitudes se registran una vez y las solicitudes frecuentes a `/metrics` no se incluyen en los contadores Prometheus. Las pruebas unitarias de logs cubren formato UTC, eventos, aislamiento de handlers y ausencia de datos sensibles.

## Controles DevSecOps

En PR hacia `prod`, push a `prod` y ejecución manual, el job `security` ejecuta Gitleaks y construye la imagen runtime una sola vez para que Trivy analice esa misma imagen. Los informes de Trivy y Gitleaks se conservan como artefactos aunque el escaneo encuentre hallazgos. Se bloquea el job si Gitleaks detecta un secreto o Trivy encuentra vulnerabilidades HIGH/CRITICAL; estos resultados también bloquean la publicación. Trivy no descarta hallazgos sin corrección disponible.

En push a `prod`, el job de publicación recibe y publica el artefacto de imagen analizado por su SHA; no reconstruye una segunda imagen. Gitleaks analiza los archivos del checkout actual, no el historial Git; no se ejecutó una auditoría retroactiva. El informe SARIF se genera con valores redactados. Los secretos reales hallados deben rotarse con su propietario. No se deben incluir valores reales en tickets o logs. Las claves y contraseñas públicas exclusivas de servicios temporales de prueba no son credenciales de producción y no se agregan excepciones globales para ellas.

La transferencia de la imagen solo se ejecuta cuando ambos escáneres aprueban. El paso de política imprime los resultados individuales: un check visual después de `continue-on-error` no garantiza que el escáner haya aprobado; se evalúa su `outcome` original.

## Validación de la imagen

El Dockerfile usa la imagen oficial `python:3.12-alpine3.23` y actualiza sus paquetes con `apk upgrade --no-cache`. Esta variante sustituyó la base Debian después de comparar los análisis HIGH/CRITICAL. Se conserva la política bloqueante de Trivy, sin exclusiones ni `ignore-unfixed`.

Alpine usa musl, mientras que Debian usa glibc. Las dependencias actuales instalaron sus wheels musllinux en linux/amd64 y se verificaron con PostgreSQL mediante la suite completa. Cambios futuros de arquitectura o dependencias requieren repetir la construcción, pruebas y análisis. Consultar el soporte vigente en las [versiones de Alpine](https://alpinelinux.org/releases/).

Para repetir Trivy desde Bash (Linux o Git Bash). La variable de ruta utiliza el formato Windows cuando está disponible; `MSYS_NO_PATHCONV=1` evita que Git Bash transforme los destinos Linux de los montajes:

```bash
docker build --pull --no-cache --target runtime -t moviemanager:security-check .
mkdir -p test-results
project_dir="$(pwd -W 2>/dev/null || pwd)"
MSYS_NO_PATHCONV=1 docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v moviemanager_trivy_cache:/root/.cache/trivy -v "${project_dir}/test-results:/reports" aquasec/trivy:0.70.0 image --timeout 15m --quiet --severity HIGH,CRITICAL --exit-code 1 --format json --output /reports/trivy-image-report.json moviemanager:security-check
```

El código 1 puede indicar hallazgos: comprobar el JSON y los logs para distinguirlos de errores de descarga o ejecución. Cero hallazgos con estos filtros no garantiza ausencia de cualquier vulnerabilidad. Los informes locales se guardan en `test-results/`, ignorada por Git; Actions conserva sus propios artefactos. Cada nueva versión debe volver a analizarse. La caché evita descargar la base completa en cada ejecución.

Para validar el conjunto, ejecutar las pruebas de ENTREGA.md, comprobar el objetivo de Prometheus, generar tráfico real y revisar los paneles de Grafana y los logs. Confirmar después una ejecución exitosa de Actions y ejecutar la imagen publicada por su etiqueta SHA. La validación local no sustituye las evidencias de la versión publicada.
