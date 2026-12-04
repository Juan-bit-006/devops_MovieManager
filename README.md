# MovieManager

Aplicación de **Carolina y Juan José** para gestionar películas con CRUD, búsqueda y estadísticas. Tecnologías: Python 3.12, Flask, PostgreSQL 16, Docker, Docker Compose, pytest, GitHub Actions y GitHub Container Registry (GHCR).

Configuración de métricas, Grafana, logs y seguridad en [MONITOREO.md](MONITOREO.md). Pruebas y checklist de entrega en [ENTREGA.md](ENTREGA.md).

Repositorio: [MovieManager, rama prod](https://github.com/Juan-bit-006/devops_MovieManager/tree/prod).

## Terminal y requisitos

Esta guía usa **Bash**: Linux o Git Bash de Windows. Git Bash es una terminal de Windows; los contenedores se ejecutan en el motor Linux de Docker Desktop.

- Git y Docker con el motor iniciado. En Windows, iniciar Docker Desktop en modo de contenedores Linux; en Linux, iniciar Docker Engine o Docker Desktop.
- Docker Compose 2.24.4 o superior para la etiqueta `!reset`.
- OpenSSL para generar claves (incluido en Git Bash; instalarlo si no está disponible en Linux).
- Python 3.12 local únicamente para ejecutar sin Docker. En Linux se necesita también soporte para crear entornos `venv`.

Ejecutar los comandos desde la raíz del repositorio. No copiar el símbolo `$` del prompt. En Bash las variables se definen con `export`, no con `$env:` de PowerShell.

## Obtener el proyecto

```bash
git clone --branch prod https://github.com/Juan-bit-006/devops_MovieManager.git
cd devops_MovieManager
docker compose version
```

## Preparar la configuración

Crear `.env` sin sobrescribir uno existente y generar tres valores aleatorios:

```bash
if [ ! -f .env ]; then
  cp .env.example .env
fi
openssl rand -hex 32
openssl rand -hex 32
openssl rand -hex 32
```

Editar `.env` con los siguientes valores:

| Variable | Valor |
|---|---|
| `DB_NAME` | `moviemanager` |
| `DB_USER` | `moviemanager` |
| `DB_PASSWORD` | Primer valor aleatorio generado |
| `SECRET_KEY` | Segundo valor aleatorio generado |
| `GRAFANA_ADMIN_USER` | `admin` |
| `GRAFANA_ADMIN_PASSWORD` | Tercer valor aleatorio generado |
| `MOVIEMANAGER_IMAGE` | `ghcr.io/juan-bit-006/devops_moviemanager:latest` o una etiqueta SHA publicada |

Guardar valores, no comandos. No subir `.env` a Git. Si se reutiliza uno antiguo, agregar las variables que le falten sin reemplazar las credenciales existentes. Compose carga `.env` automáticamente al ejecutar desde esta carpeta.

Cambiar las contraseñas en `.env` no actualiza automáticamente las cuentas de una base de datos o un Grafana ya inicializados en sus volúmenes.

## Ejecutar la imagen publicada con monitoreo

Descargar las imágenes y levantar Flask, PostgreSQL, Prometheus y Grafana sin reconstruir el código local:

```bash
docker compose -f docker-compose.yml -f docker-compose.ghcr.yml -f docker-compose.monitoring.yml pull
docker compose -f docker-compose.yml -f docker-compose.ghcr.yml -f docker-compose.monitoring.yml up -d --no-build --wait
```

El archivo GHCR elimina `build` de `web` y utiliza la imagen publicada. PostgreSQL conserva sus películas en el volumen `postgres_data`; no publica su puerto al equipo. La aplicación se conecta internamente a `db:5432`.

| Servicio | Dirección |
|---|---|
| Aplicación | http://localhost:8080 |
| Métricas | http://localhost:8080/metrics |
| Prometheus | http://localhost:9090/targets |
| Grafana | http://localhost:3000 |

Ingresar a Grafana con las credenciales de `.env`. En Dashboards, abrir la carpeta MovieManager y el dashboard MovieManager - HTTP. Generar tráfico desde la aplicación y esperar al menos dos recolecciones de Prometheus para observar tasas y latencia.

Consultar servicios y logs:

```bash
docker compose -f docker-compose.yml -f docker-compose.ghcr.yml -f docker-compose.monitoring.yml ps
docker compose -f docker-compose.yml -f docker-compose.ghcr.yml -f docker-compose.monitoring.yml logs --follow --tail=40 web
```

`Ctrl+C` termina la consulta de logs; los servicios continúan funcionando.

Detener y retirar los contenedores conservando los datos:

```bash
docker compose -f docker-compose.yml -f docker-compose.ghcr.yml -f docker-compose.monitoring.yml down
```

No agregar `-v` si se quieren conservar los volúmenes. Para arrancar nuevamente, repetir `up` con los mismos tres archivos. Al guardar `MOVIEMANAGER_IMAGE` en `.env`, estos comandos funcionan también desde una terminal nueva.

### Elegir una versión temporalmente

Se puede sobrescribir el valor de `.env` para la terminal actual:

```bash
export MOVIEMANAGER_IMAGE='ghcr.io/juan-bit-006/devops_moviemanager:latest'
docker pull "$MOVIEMANAGER_IMAGE"
```

Una etiqueta `sha-...` identifica la imagen de un commit; `latest` cambia con las publicaciones. Para repetir una entrega exacta, usar la etiqueta SHA que aparece en el resumen del job de publicación.

La variable exportada tiene prioridad sobre `.env` y dura solo en esa terminal. Para volver al valor guardado en `.env`:

```bash
unset MOVIEMANAGER_IMAGE
```

Si Compose informa que falta `MOVIEMANAGER_IMAGE`, agregarla a `.env` o definirla con `export` antes de ejecutar, incluso para `down`.

## Construir el código local

Para desarrollar y construir Flask localmente con PostgreSQL y monitoreo:

```bash
docker compose -f docker-compose.yml -f docker-compose.monitoring.yml up --build -d --wait
```

Para detener esa modalidad:

```bash
docker compose -f docker-compose.yml -f docker-compose.monitoring.yml down
```

Sin monitoreo, usar `docker compose up --build -d --wait` y `docker compose down`. La imagen de Flask usa Python 3.12 sobre Alpine 3.23 y actualiza sus paquetes con `apk upgrade --no-cache`. Las dependencias actuales se verificaron con musl y PostgreSQL; cada nueva imagen debe volver a analizarse.

## Pruebas

La suite completa usa PostgreSQL temporal, sin compartir los datos normales:

```bash
docker compose -p moviemanager-check -f docker-compose.test.yml up --build --abort-on-container-exit --exit-code-from tests
```

El código de salida indica si pytest aprobó. Después de revisarlo, retirar el entorno temporal:

```bash
docker compose -p moviemanager-check -f docker-compose.test.yml down
```

Para pruebas unitarias sin Docker, activar el entorno virtual según la sección siguiente y ejecutar:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests/unit -v
```

## Ejecutar desde Python sin Docker

Se requiere PostgreSQL accesible con base y usuario previamente creados. La aplicación crea su tabla al iniciar. Esta modalidad no carga `.env` automáticamente. El PostgreSQL del Compose no publica su puerto al equipo: configurar un servidor accesible para esta modalidad.

En Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

En Git Bash de Windows, con Python instalado:

```bash
python -m venv .venv
source .venv/Scripts/activate
```

Después de activar el entorno, en cualquiera de las dos terminales:

```bash
python -m pip install -r requirements.txt
export DB_HOST='localhost'
export DB_PORT='5432'
export DB_NAME='moviemanager'
export DB_USER='moviemanager'
export DB_PASSWORD='<contraseña real de PostgreSQL>'
export SECRET_KEY='<valor aleatorio generado>'
python run.py
```

Sustituir los valores entre `<...>` antes de ejecutar. Abrir http://localhost:5000. Detener con `Ctrl+C` y salir del entorno virtual con `deactivate`.

## Integración, seguridad y publicación

`.github/workflows/ci-cd.yml` se ejecuta en PR hacia `prod`, push a `prod` y ejecución manual. `tests` prepara Python 3.12 y PostgreSQL 16, ejecuta pytest y conserva el informe JUnit incluso ante fallos. `security` ejecuta Gitleaks y construye una imagen runtime para analizarla con Trivy.

`publish` depende de `tests` y `security` y solo publica por push a `prod`. Recibe la misma imagen analizada y la publica sin reconstruir usando `GITHUB_TOKEN` con `packages: write`. PR y ejecución manual verifican pruebas y seguridad, sin publicar.

Etiquetas:

- `ghcr.io/juan-bit-006/devops_moviemanager:latest`
- `ghcr.io/juan-bit-006/devops_moviemanager:sha-<SHA completo del commit>`

Confirmar la etiqueta después de una publicación real exitosa. Si cambia el propietario o nombre del repositorio, actualizar los ejemplos. Si un paquete requiere acceso privado, usar `docker login ghcr.io -u NOMBRE_USUARIO` y proporcionar el token en el prompt.

## Actividad conceptual: CI, CD e IaC

### Integración continua (CI): propósito y aplicación

La integración continua consiste en verificar automáticamente los cambios del equipo para detectar errores antes de incorporarlos a la versión compartida. Su propósito es que cada cambio pueda revisarse con evidencia de que los comportamientos esperados siguen funcionando.

En MovieManager, un PR hacia `prod` o un push a esa rama activa GitHub Actions. El job `tests` instala las dependencias, prepara PostgreSQL y ejecuta pytest. Por ejemplo, si un cambio rompe la búsqueda o la validación del año, una prueba falla y la ejecución queda en rojo. El resultado se puede revisar junto con el informe de pruebas. Esto permite detectar el problema antes de publicar otra imagen.

### Entrega continua (CD): propósito y aplicación

La entrega continua prepara una versión distribuible después de superar las verificaciones. Su propósito es que otra persona pueda obtener y ejecutar un artefacto identificado, sin reconstruir manualmente el proyecto.

En MovieManager, después de un push a `prod`, el job `publish` depende de que `tests` y `security` terminen correctamente. Publica la imagen Docker previamente construida y analizada con `latest` y una etiqueta asociada al SHA completo del commit. Así podemos relacionar una imagen con el código que la produjo y descargar esa versión siguiendo este README.

El flujo implementa entrega continua del artefacto. El arranque de la aplicación a partir de la imagen se realiza manualmente; no hay un despliegue automático a un servidor de producción.

### Infraestructura como código (IaC): propósito y aplicación

La infraestructura como código consiste en describir los recursos y su configuración mediante archivos que se pueden versionar y revisar, en lugar de depender de configuraciones manuales difíciles de repetir. Su propósito es reproducir entornos y conocer qué cambió en su configuración.

En el entorno local de MovieManager aplicamos ese enfoque declarativo con `docker-compose.yml`: describe los servicios Flask y PostgreSQL, su red, las variables, el volumen persistente y la comprobación de disponibilidad de la base. `docker-compose.test.yml` define por separado el entorno temporal de pruebas. Estos archivos permiten reproducir la composición de contenedores, pero no aprovisionan servidores o redes de un proveedor de nube. El Dockerfile, por su parte, define cómo construir la imagen de la aplicación.

Si el proyecto creciera, podríamos usar Terraform para aprovisionar una máquina virtual, una red y una base de datos administrada. Esa sería una ampliación posible; no está implementada ni se exige para esta entrega.

### Diferencia entre los tres conceptos

| Concepto | Propósito | Ejemplo en MovieManager |
|---|---|---|
| CI | Comprobar automáticamente los cambios | Actions ejecuta pytest con PostgreSQL |
| CD | Preparar y publicar una versión distribuible validada | Publicación de la imagen Docker en GHCR después de aprobar pruebas |
| IaC | Describir entornos y recursos de forma reproducible | Compose define el entorno local; Terraform podría aprovisionar recursos de nube en una evolución futura |

CI verifica el cambio, CD prepara su artefacto e IaC describe el entorno donde puede ejecutarse.

Los logs de Flask y los controles DevSecOps están descritos en la sección correspondiente de [MONITOREO.md](MONITOREO.md). La publicación GHCR requiere pruebas, Gitleaks y Trivy aprobados.
