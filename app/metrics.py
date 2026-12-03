"""Métricas HTTP por aplicación; sin URLs ni datos de películas en etiquetas."""
from time import perf_counter

from flask import Response, g, request
from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest
from prometheus_client.exposition import CONTENT_TYPE_LATEST


def init_metrics(app):
    registry = CollectorRegistry()
    requests = Counter(
        "moviemanager_http_requests_total", "Solicitudes HTTP completadas",
        ["method", "route", "status"], registry=registry,
    )
    duration = Histogram(
        "moviemanager_http_request_duration_seconds", "Duración HTTP en segundos",
        ["method", "route"], registry=registry,
        buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
    )
    app.extensions["metrics_registry"] = registry

    @app.before_request
    def start_timer():
        g.metrics_started = perf_counter()

    @app.after_request
    def record_request(response):
        # El scraping y los archivos estáticos no cuentan como tráfico de uso.
        if request.endpoint not in ("metrics", "static"):
            route = request.url_rule.rule if request.url_rule else "unmatched"
            requests.labels(request.method, route, str(response.status_code)).inc()
            duration.labels(request.method, route).observe(
                perf_counter() - g.metrics_started
            )
        return response

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(registry), content_type=CONTENT_TYPE_LATEST)
