from __future__ import annotations

import logging

from flask import Flask, jsonify
from flask_cors import CORS  # type: ignore
from werkzeug.exceptions import HTTPException

from backend.api.routes import api_bp
from backend.core.config import settings
from backend.core.logging_config import configure_logging
from backend.services.pipeline_service import PipelineService
from backend.utils.safe_json import sanitize_json_value

logger = logging.getLogger(__name__)


def create_app() -> Flask:
    configure_logging(settings.log_level)
    app = Flask(__name__)
    CORS(app)

    pipeline = PipelineService()
    pipeline.run_all()
    app.config["pipeline"] = pipeline

    app.register_blueprint(api_bp)

    @app.get("/")
    def root():
        return jsonify({"service": settings.app_name, "status": pipeline.status()})

    @app.errorhandler(Exception)
    def handle_exception(exc: Exception):
        if isinstance(exc, HTTPException):
            return exc
        logger.exception("Unhandled error")
        return jsonify(sanitize_json_value({"error": "internal_server_error", "detail": str(exc)})), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=settings.app_host, port=settings.app_port, debug=settings.app_debug)
