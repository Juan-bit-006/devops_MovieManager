import io
import re
import logging

from app import create_app
from app import UTCFormatter


def capture_app_logs(app):
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(UTCFormatter("%(asctime)s %(levelname)s %(message)s"))
    app.logger.handlers.clear()
    app.logger.addHandler(handler)
    return stream


def make_app():
    return create_app({"TESTING": True, "SECRET_KEY": "unit-test", "INIT_DB": False})


def test_request_log_uses_route_template_and_omits_sensitive_query():
    app = make_app()
    output = capture_app_logs(app)

    @app.get("/private/<int:item_id>")
    def private(item_id):
        return "ok"

    response = app.test_client().get("/private/42?q=secret-search&token=secret-token")

    assert response.status_code == 200
    log = output.getvalue()
    assert re.search(r"\d{4}-\d{2}-\d{2}T.*\+00:00 INFO request_completed", log)
    assert "method=GET" in log
    assert "route=/private/<int:item_id>" in log
    assert "status=200" in log and "duration_ms=" in log
    assert "route=/private/42" not in log
    assert "secret-search" not in log
    assert "secret-token" not in log


def test_error_log_reports_type_without_exception_message():
    app = make_app()
    output = capture_app_logs(app)

    @app.get("/failure")
    def failure():
        raise ValueError("sensitive form data")

    response = app.test_client().get("/failure")

    assert response.status_code == 500
    log = output.getvalue()
    assert "request_failed method=GET route=/failure exception_type=ValueError" in log
    assert "sensitive form data" not in log


def test_multiple_app_instances_have_one_handler_each():
    first = make_app()
    second = make_app()

    assert len(first.logger.handlers) == 1
    assert len(second.logger.handlers) == 1
