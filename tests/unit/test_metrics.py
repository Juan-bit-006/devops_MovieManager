from app import create_app


def make_app():
    return create_app({"TESTING": True, "SECRET_KEY": "metrics-test", "INIT_DB": False})


def test_metrics_count_status_and_normalize_unknown_routes():
    client = make_app().test_client()
    client.get("/no-existe/123?secreto=no-debe-aparecer")
    client.get("/otra/456")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "text/plain" in response.content_type
    assert 'moviemanager_http_requests_total{method="GET",route="unmatched",status="404"} 2.0' in response.text
    assert "moviemanager_http_request_duration_seconds_bucket" in response.text
    assert "no-debe-aparecer" not in response.text
    assert "123" not in response.text.split('route="')[1].split('"')[0]
    assert client.get("/metrics").data == response.data


def test_route_template_and_server_errors_are_recorded():
    app = make_app()

    @app.get("/demo/<int:identifier>")
    def demo(identifier):
        return "error", 500

    client = app.test_client()
    client.get("/demo/42")
    metrics = client.get("/metrics").text
    assert 'route="/demo/<int:identifier>",status="500"} 1.0' in metrics
    assert "/demo/42" not in metrics


def test_registry_is_isolated_between_app_instances():
    first, second = make_app().test_client(), make_app().test_client()
    first.get("/missing")
    assert 'status="404"' in first.get("/metrics").text
    assert 'status="404"' not in second.get("/metrics").text
