import logging
import os
from datetime import datetime, timezone
from flask import Flask
from werkzeug.exceptions import HTTPException


class UTCFormatter(logging.Formatter):
    """Formato compacto con marca temporal UTC explícita."""

    def formatTime(self, record, datefmt=None):
        return datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds")


def configure_logging(app):
    handler = logging.StreamHandler()
    handler.setFormatter(UTCFormatter("%(asctime)s %(levelname)s %(message)s"))
    app.logger.handlers.clear()
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)
    app.logger.propagate = False

    @app.before_request
    def start_request_timer():
        from time import perf_counter
        from flask import g
        g.logging_started = perf_counter()

    @app.after_request
    def log_completed_request(response):
        from time import perf_counter
        from flask import g, request
        # Solo URL-rule plantilla: nunca registra query string, formulario ni IDs.
        route = request.url_rule.rule if request.url_rule else "unmatched"
        elapsed_ms = (perf_counter() - getattr(g, "logging_started", perf_counter())) * 1000
        app.logger.info(
            "request_completed method=%s route=%s status=%s duration_ms=%.2f",
            request.method, route, response.status_code, elapsed_ms,
        )
        return response

    @app.errorhandler(Exception)
    def log_unhandled_exception(error):
        from flask import request
        if isinstance(error, HTTPException):
            return error
        route = request.url_rule.rule if request.url_rule else "unmatched"
        # Omit exception message/traceback: pueden incluir datos de formularios o SQL.
        app.logger.error(
            "request_failed method=%s route=%s exception_type=%s",
            request.method, route, type(error).__name__,
        )
        return {"error": "Internal Server Error"}, 500


def create_app(config=None):
    app = Flask(__name__)
    configure_logging(app)

    app.config.from_mapping(SECRET_KEY=os.environ.get("SECRET_KEY"), INIT_DB=True)
    if config:
        app.config.update(config)
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("Define SECRET_KEY antes de iniciar la aplicacion.")

    # Inicializar PostgreSQL
    from app.database import init_db
    if app.config["INIT_DB"]:
        init_db()

    # Registrar rutas
    from app.routes import main
    app.register_blueprint(main)
    from app.statistics import statistics
    app.register_blueprint(statistics)

    from app.metrics import init_metrics
    init_metrics(app)

    return app
