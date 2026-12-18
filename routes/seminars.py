from datetime import date

from flask import Blueprint, jsonify, request, g, session
from secrets import compare_digest

from database.connection import get_db


seminars_bp = Blueprint(
    "seminars",
    __name__,
    url_prefix="/api/seminars"
)


@seminars_bp.before_request
def authorize_request():
    if g.user is None:
        return jsonify(error="Authentication required"), 401

    if g.user["role"] not in ("admin", "organizer"):
        return jsonify(error="Access denied"), 403

    if request.method in ("POST", "PUT", "DELETE"):
        expected = session.get("_csrf_token", "")
        submitted = request.headers.get("X-CSRF-Token", "")

        if not expected or not compare_digest(expected, submitted):
            return jsonify(error="Invalid CSRF token"), 403


def get_accessible_seminar(seminar_id):
    db = get_db()

    if g.user["role"] == "admin":
        return db.execute(
            "SELECT * FROM seminars WHERE id = ?",
            (seminar_id,)
        ).fetchone()

    return db.execute(
        """
        SELECT * FROM seminars
        WHERE id = ? AND organizer_id = ?
        """,
        (seminar_id, g.user["id"])
    ).fetchone()


def validate_seminar(data):
    if not isinstance(data, dict):
        return "Invalid request data."

    required = ["title", "venue", "seminar_date"]

    for field in required:
        value = data.get(field)

        if not isinstance(value, str) or not value.strip():
            return f"{field} is required."

    try:
        date.fromisoformat(data["seminar_date"])
    except ValueError:
        return "Invalid seminar date."

    status = data.get("status", "upcoming")

    if status not in ("upcoming", "completed", "cancelled"):
        return "Invalid seminar status."

    if not isinstance(data.get("description", ""), str):
        return "Invalid description."

    return None


# READ: Get all accessible seminars

@seminars_bp.get("")
def list_seminars():
    db = get_db()

    if g.user["role"] == "admin":
        rows = db.execute(
            "SELECT * FROM seminars ORDER BY id DESC"
        ).fetchall()

    else:
        rows = db.execute(
            """
            SELECT * FROM seminars
            WHERE organizer_id = ?
            ORDER BY id DESC
            """,
            (g.user["id"],)
        ).fetchall()

    return jsonify([dict(row) for row in rows])


# READ: Get a specific seminar

@seminars_bp.get("/<int:seminar_id>")
def view_seminar(seminar_id):
    seminar = get_accessible_seminar(seminar_id)

    if seminar is None:
        return jsonify(error="Seminar not found"), 404

    return jsonify(dict(seminar))


# CREATE: Add a new seminar

@seminars_bp.post("")
def create_seminar():
    data = request.get_json(silent=True)
    error = validate_seminar(data)

    if error:
        return jsonify(error=error), 400

    db = get_db()

    cursor = db.execute(
        """
        INSERT INTO seminars
        (title, description, venue,
         seminar_date, organizer_id, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            data["title"].strip(),
            data.get("description", "").strip(),
            data["venue"].strip(),
            data["seminar_date"],
            g.user["id"],
            data.get("status", "upcoming")
        )
    )

    db.commit()

    return jsonify(
        message="Seminar created successfully",
        id=cursor.lastrowid
    ), 201


# UPDATE: Edit seminar information

@seminars_bp.put("/<int:seminar_id>")
def update_seminar(seminar_id):
    seminar = get_accessible_seminar(seminar_id)

    if seminar is None:
        return jsonify(error="Seminar not found"), 404

    data = request.get_json(silent=True)
    error = validate_seminar(data)

    if error:
        return jsonify(error=error), 400

    db = get_db()

    db.execute(
        """
        UPDATE seminars
        SET title = ?,
            description = ?,
            venue = ?,
            seminar_date = ?,
            status = ?
        WHERE id = ?
        """,
        (
            data["title"].strip(),
            data.get("description", "").strip(),
            data["venue"].strip(),
            data["seminar_date"],
            data.get("status", seminar["status"]),
            seminar_id
        )
    )

    db.commit()

    return jsonify(
        message="Seminar updated successfully"
    )


# DELETE: Remove a seminar

@seminars_bp.delete("/<int:seminar_id>")
def delete_seminar(seminar_id):
    seminar = get_accessible_seminar(seminar_id)

    if seminar is None:
        return jsonify(error="Seminar not found"), 404

    db = get_db()

    participants = db.execute(
        """
        SELECT COUNT(*) FROM participants
        WHERE seminar_id = ?
        """,
        (seminar_id,)
    ).fetchone()[0]

    pipeline_runs = db.execute(
        """
        SELECT COUNT(*) FROM pipeline_runs
        WHERE seminar_id = ?
        """,
        (seminar_id,)
    ).fetchone()[0]

    has_payment_table=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cf_xendit_orders'").fetchone()
    has_orders=has_payment_table and db.execute("SELECT 1 FROM cf_xendit_orders WHERE seminar_id=?",(seminar_id,)).fetchone()
    if participants or pipeline_runs or has_orders:
        return jsonify(
            error="Cannot delete a seminar with existing records."
        ), 409

    db.execute(
        "DELETE FROM seminars WHERE id = ?",
        (seminar_id,)
    )

    db.commit()

    return jsonify(
        message="Seminar deleted successfully"
    )
