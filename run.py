from app import create_app
from werkzeug.serving import WSGIRequestHandler


class PrivateRequestHandler(WSGIRequestHandler):
    """Los hooks de Flask registran accesos sin revelar la URL completa."""

    def log_request(self, code="-", size="-"):
        pass


app = create_app()

if __name__ == "__main__":
    app.logger.info("application_started host=0.0.0.0 port=5000")
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        request_handler=PrivateRequestHandler,
    )
