"""Pipeline execution and monitoring API."""

from pathlib import Path
import json
from secrets import compare_digest
from uuid import uuid4

from flask import (
    Blueprint,
    jsonify,
    request,
    g,
    session,
    current_app
)

from werkzeug.utils import secure_filename

from database.connection import get_db
from pipeline.runner import run_pipeline


pipeline_bp = Blueprint(
    "pipeline",
    __name__,
    url_prefix="/api/pipeline"
)


@pipeline_bp.before_request
def authorize_request():

    if g.user is None:
        return jsonify(error="Authentication required"), 401

    if g.user["role"] not in ("admin", "organizer"):
        return jsonify(error="Access denied"), 403

    if request.method == "POST":

        expected = session.get("_csrf_token", "")
        submitted = request.headers.get("X-CSRF-Token", "")

        if not expected or not compare_digest(
            expected,
            submitted
        ):
            return jsonify(error="Invalid CSRF token"), 403


# Upload and execute CSV pipeline

@pipeline_bp.post("/run")
def execute_pipeline():

    if g.user is None or g.user["role"] != "organizer":
        return jsonify(error="Only organizers can generate certificates."), 403

    db = get_db()

    seminar_id = request.form.get(
        "seminar_id",
        type=int
    )

    if not seminar_id:
        return jsonify(error="Select a seminar."), 400

    if g.user["role"] == "admin":

        seminar = db.execute(
            "SELECT * FROM seminars WHERE id = ?",
            (seminar_id,)
        ).fetchone()

    else:

        seminar = db.execute(
            """
            SELECT * FROM seminars
            WHERE id = ? AND organizer_id = ?
            """,
            (seminar_id, g.user["id"])
        ).fetchone()

    if seminar is None:
        return jsonify(error="Seminar not found."), 404

    if seminar["status"] == "cancelled":
        return jsonify(error="Seminar is cancelled."), 400

    uploaded_file = request.files.get("file")

    if uploaded_file is None:
        return jsonify(error="CSV file is required."), 400

    filename = secure_filename(
        uploaded_file.filename or ""
    )

    if not filename.lower().endswith(".csv"):
        return jsonify(error="Only CSV files are allowed."), 400

    base_dir = Path(current_app.root_path)

    upload_dir = base_dir / "data" / "uploads"
    output_dir = base_dir / "data" / "generated"

    upload_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    source_path = upload_dir / (
        uuid4().hex + "_" + filename
    )

    try:

        uploaded_file.save(source_path)

        result = run_pipeline(
            db,
            seminar_id,
            source_path,
            output_dir
        )

        return jsonify(result)

    except ValueError as error:

        return jsonify(error=str(error)), 400

    except Exception:

        current_app.logger.exception(
            "Pipeline execution failed."
        )

        return jsonify(
            error="Pipeline execution failed."
        ), 500

    finally:

        try:
            source_path.unlink(missing_ok=True)

        except OSError:
            current_app.logger.warning(
                "Unable to remove temporary upload."
            )


# View pipeline history

@pipeline_bp.get("/runs")
def list_pipeline_runs():

    db = get_db()

    if g.user["role"] == "admin":
        condition = "1 = 1"
        parameters = ()

    else:
        condition = "s.organizer_id = ?"
        parameters = (g.user["id"],)

    rows = db.execute(
        f"""
        SELECT
            pr.*,
            s.title AS seminar_title
        FROM pipeline_runs pr
        JOIN seminars s
            ON s.id = pr.seminar_id
        WHERE {condition}
        ORDER BY pr.id DESC
        """,
        parameters
    ).fetchall()

    # Only return metrics for runs already authorized by the query above.
    metrics_by_run = {}
    table_exists = db.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'pipeline_stage_metrics'"
    ).fetchone()
    if table_exists:
        metrics_rows = db.execute(
            f"""SELECT m.run_id, m.metrics_json
                FROM pipeline_stage_metrics m
                JOIN pipeline_runs pr ON pr.id = m.run_id
                JOIN seminars s ON s.id = pr.seminar_id
                WHERE {condition}""", parameters
        ).fetchall()
        for item in metrics_rows:
            metrics_by_run[item["run_id"]] = json.loads(item["metrics_json"])

    result = []
    for row in rows:
        run = dict(row)
        run["stage_metrics"] = metrics_by_run.get(run["id"])
        result.append(run)
    return jsonify(result)
