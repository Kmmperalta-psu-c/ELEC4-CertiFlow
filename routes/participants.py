import re
import sqlite3

from secrets import compare_digest
from flask import Blueprint, jsonify, request, g, session
from database.connection import get_db


participants_bp = Blueprint(
    "participants",
    __name__,
    url_prefix="/api/participants"
)


# Authentication and authorization

@participants_bp.before_request
def authorize_request():
    if g.user is None:
        return jsonify(error="Authentication required"), 401

    if request.method != "GET":

        if g.user["role"] not in ("admin", "organizer"):
            return jsonify(error="Access denied"), 403

        expected = session.get("_csrf_token", "")
        submitted = request.headers.get("X-CSRF-Token", "")

        if not expected or not compare_digest(expected, submitted):
            return jsonify(error="Invalid CSRF token"), 403


# Role-based record filtering

def access_filter():
    if g.user["role"] == "admin":
        return "1 = 1", ()

    if g.user["role"] == "organizer":
        return "s.organizer_id = ?", (g.user["id"],)

    return "p.email = ?", (g.user["email"],)


def get_participant(participant_id):
    condition, parameters = access_filter()

    return get_db().execute(
        f"""
        SELECT p.*, s.title AS seminar_title
        FROM participants p
        JOIN seminars s ON s.id = p.seminar_id
        WHERE p.id = ? AND {condition}
        """,
        (participant_id, *parameters)
    ).fetchone()


def can_manage_seminar(seminar_id):
    db = get_db()

    if g.user["role"] == "admin":
        return db.execute(
            "SELECT id FROM seminars WHERE id = ?",
            (seminar_id,)
        ).fetchone() is not None

    return db.execute(
        """
        SELECT id FROM seminars
        WHERE id = ? AND organizer_id = ?
        """,
        (seminar_id, g.user["id"])
    ).fetchone() is not None


# Input validation

def validate_participant(data):

    if not isinstance(data, dict):
        return "Invalid request data."

    for field in ("full_name", "email"):
        value = data.get(field)

        if not isinstance(value, str) or not value.strip():
            return f"{field} is required."

    email = data["email"].strip()

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return "Invalid email address."

    seminar_id = data.get("seminar_id")

    if type(seminar_id) is not int or seminar_id <= 0:
        return "Invalid seminar ID."

    if not isinstance(data.get("organization", ""), str):
        return "Invalid organization."

    status = data.get("attendance_status", "pending")

    if status not in ("pending", "attended", "absent"):
        return "Invalid attendance status."

    return None


# READ: List participant records

@participants_bp.get("")
def list_participants():
    condition, parameters = access_filter()

    rows = get_db().execute(
        f"""
        SELECT p.*, s.title AS seminar_title
        FROM participants p
        JOIN seminars s ON s.id = p.seminar_id
        WHERE {condition}
        ORDER BY p.id DESC
        """,
        parameters
    ).fetchall()

    return jsonify([dict(row) for row in rows])


# READ: View a specific participant

@participants_bp.get("/<int:participant_id>")
def view_participant(participant_id):

    participant = get_participant(participant_id)

    if participant is None:
        return jsonify(error="Participant not found"), 404

    return jsonify(dict(participant))


# CREATE: Add participant

@participants_bp.post("")
def create_participant():

    data = request.get_json(silent=True)
    error = validate_participant(data)

    if error:
        return jsonify(error=error), 400

    if not can_manage_seminar(data["seminar_id"]):
        return jsonify(error="Seminar not found"), 404

    db = get_db()

    try:
        cursor = db.execute(
            """
            INSERT INTO participants
            (seminar_id, full_name, email,
             organization, attendance_status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                data["seminar_id"],
                data["full_name"].strip(),
                data["email"].strip().lower(),
                data.get("organization", "").strip(),
                data.get("attendance_status", "pending")
            )
        )

        db.commit()

    except sqlite3.IntegrityError:
        db.rollback()

        return jsonify(
            error="Duplicate participant or invalid record."
        ), 409

    return jsonify(
        message="Participant added successfully",
        id=cursor.lastrowid
    ), 201


# UPDATE: Edit participant

@participants_bp.put("/<int:participant_id>")
def update_participant(participant_id):

    participant = get_participant(participant_id)

    if participant is None:
        return jsonify(error="Participant not found"), 404

    data = request.get_json(silent=True)
    error = validate_participant(data)

    if error:
        return jsonify(error=error), 400

    if not can_manage_seminar(data["seminar_id"]):
        return jsonify(error="Seminar not found"), 404

    db = get_db()

    certificate = db.execute(
        """
        SELECT id FROM certificates
        WHERE participant_id = ?
        """,
        (participant_id,)
    ).fetchone()

    if certificate:
        return jsonify(
            error="Cannot edit a participant with a certificate."
        ), 409

    try:
        db.execute(
            """
            UPDATE participants
            SET seminar_id = ?,
                full_name = ?,
                email = ?,
                organization = ?,
                attendance_status = ?
            WHERE id = ?
            """,
            (
                data["seminar_id"],
                data["full_name"].strip(),
                data["email"].strip().lower(),
                data.get("organization", "").strip(),
                data.get("attendance_status", "pending"),
                participant_id
            )
        )

        db.commit()

    except sqlite3.IntegrityError:
        db.rollback()

        return jsonify(
            error="Duplicate participant or invalid record."
        ), 409

    return jsonify(
        message="Participant updated successfully"
    )


# DELETE: Remove participant

@participants_bp.delete("/<int:participant_id>")
def delete_participant(participant_id):

    participant = get_participant(participant_id)

    if participant is None:
        return jsonify(error="Participant not found"), 404

    db = get_db()

    certificate = db.execute(
        """
        SELECT id FROM certificates
        WHERE participant_id = ?
        """,
        (participant_id,)
    ).fetchone()

    if certificate:
        return jsonify(
            error="Cannot delete a participant with a certificate."
        ), 409

    db.execute(
        "DELETE FROM participants WHERE id = ?",
        (participant_id,)
    )

    db.commit()

    return jsonify(
        message="Participant deleted successfully"
    )
