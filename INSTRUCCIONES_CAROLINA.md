# Traspaso al agente de Carolina

## Solicitud y límites

Somos dos integrantes: Carolina y Juan. Implementa la parte de Carolina: logs de Flask y seguridad DevSecOps. Juan ya preparó métricas, Prometheus y Grafana. No reemplaces su implementación. Crea commits locales separados y descriptivos; no hagas push, merges ni publicaciones sin una nueva instrucción del usuario. La validación conjunta, evidencias finales y sustentación se harán después desde el equipo de Juan.

Este archivo no transfiere cambios por sí solo. Para trabajar en otro computador se necesita una copia del repositorio que incluya los cambios de Juan (transferencia local del repositorio o publicación posterior autorizada). Antes de empezar, comprobar que existen `app/metrics.py`, `docker-compose.monitoring.yml` y `monitoring/`. No usar solo la imagen GHCR antigua como base de código.

## Preparación

1. Leer este archivo, README.md, MONITOREO.md, ENTREGA.md y cualquier AGENTS.md aplicable.
2. Revisar `git status` y la rama actual; conservar cambios existentes. Crear una rama de trabajo de Carolina desde la versión que contiene los cambios de Juan.
3. Crear un entorno Python local e instalar requirements-dev.txt. Configurar `.env` desde el ejemplo sin copiar credenciales del equipo de Juan. No mostrar ni versionar secretos.

## Logs que debes implementar

- Usar logging estándar de Python, salida a stdout/stderr consultable con `docker compose logs web`.
- Incluir fecha y hora con zona horaria, nivel, descripción y contexto útil del evento. Puede usarse JSON si se documenta su consulta.
- Registrar inicio de aplicación, solicitudes completadas con método, plantilla de ruta, código y duración, y errores/excepciones con información para diagnóstico.
- No registrar contraseñas, SECRET_KEY, cookies, cabeceras Authorization, formularios ni parámetros de búsqueda. Evitar rutas con datos personales.
- Evitar handlers duplicados al crear varias instancias Flask en pruebas. Conservar la instrumentación de Juan; revisar el orden de hooks para no perder respuestas ni duplicar registros. Excluir el scraping frecuente si genera ruido.
- Si se registra cierre, usar el ciclo de vida real del proceso; `teardown_appcontext` se ejecuta también por solicitud y no representa el cierre del servicio.
- Agregar pruebas útiles de formato, eventos y ausencia de datos sensibles; documentar consulta y diagnóstico. No hace falta Loki para cumplir el requisito.

## Seguridad que debes implementar

- Incorporar Gitleaks para detectar secretos y Trivy para dependencias/imagen en GitHub Actions. Leer primero `.github/workflows/ci-cd.yml`.
- Ejecutar controles en PR/push a `prod`, con permisos mínimos y versiones fijadas. Revisar el historial si se decide escanear secretos históricos; no borrar ni reescribir el historial automáticamente.
- Proponer e implementar una política explícita de fallos para hallazgos relevantes. La publicación debe depender de pruebas y controles bloqueantes. Escanear la imagen antes de publicarla, evitando duplicaciones innecesarias de la construcción.
- Conservar los resultados de análisis aun cuando fallen. No ocultar hallazgos con exclusiones amplias ni inventar resultados exitosos. Si aparecen secretos reales, informar sin revelar el valor; su rotación necesita coordinación con el propietario.
- No confundir las contraseñas públicas de la base temporal de pruebas con credenciales reales; cualquier excepción debe ser puntual y justificada.
- Actualizar documentación de la parte de Carolina y ejecutar las verificaciones pertinentes disponibles en su equipo.

## Entrega del agente

Crear commits separados para logs y seguridad/documentación. Informar hashes, archivos modificados, pruebas realizadas y limitaciones. Dejar enumerados los pasos conjuntos pendientes; no afirmar que GHCR contiene estos cambios hasta que Juan autorice el push y termine una publicación real.

## Trabajo posterior de ambos, desde el equipo de Juan

Integrar ramas, ejecutar toda la suite y Compose completo, comprobar análisis de seguridad y CI/CD remotos, publicar y descargar la imagen por SHA, demostrar tráfico real en Grafana y eventos en logs, guardar evidencias y ensayar la sustentación. No completar esas tareas ni marcar evidencias como realizadas durante el trabajo individual de Carolina.
