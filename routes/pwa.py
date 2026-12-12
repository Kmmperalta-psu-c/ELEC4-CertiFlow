"""Progressive Web App routes for CertiFlow."""

from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    send_from_directory
)


pwa_bp = Blueprint(
    "pwa",
    __name__
)


@pwa_bp.get("/service-worker.js")
def service_worker():

    directory = (
        Path(current_app.root_path)
        / "static"
        / "pwa"
    )

    response = send_from_directory(
        directory,
        "service-worker.js",
        mimetype="application/javascript"
    )

    response.headers[
        "Service-Worker-Allowed"
    ] = "/"

    response.headers[
        "Cache-Control"
    ] = "no-cache"

    return response


@pwa_bp.get("/manifest.json")
def manifest():

    directory = (
        Path(current_app.root_path)
        / "static"
        / "pwa"
    )

    return send_from_directory(
        directory,
        "manifest.json",
        mimetype="application/manifest+json"
    )
