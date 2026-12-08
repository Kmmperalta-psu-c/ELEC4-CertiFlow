"""Certificate management and verification API."""

from pathlib import Path

from flask import (
    Blueprint,
    jsonify,
    g,
    current_app,
    send_from_directory
)

from database.connection import get_db


certificates_bp = Blueprint(
    "certificates",
    __name__,
    url_prefix="/api/certificates"
)


def access_filter():

    if g.user["role"] == "admin":
        return "1 = 1", ()

    if g.user["role"] == "organizer":
        return "s.organizer_id = ?", (g.user["id"],)

    return "p.email = ?", (g.user["email"],)


def certificate_directory():

    return (
        Path(current_app.root_path)
        / "data"
        / "generated"
    )


# View accessible certificates

@certificates_bp.get("")
def list_certificates():

    if g.user is None:
        return jsonify(error="Authentication required"), 401

    condition, parameters = access_filter()

    rows = get_db().execute(
        f"""
        SELECT
            c.id,
            c.certificate_code,
            c.status,
            c.generated_at,
            p.full_name,
            p.email,
            s.title AS seminar_title,
            s.seminar_date
        FROM certificates c
        JOIN participants p
            ON p.id = c.participant_id
        JOIN seminars s
            ON s.id = p.seminar_id
        WHERE {condition}
        ORDER BY c.id DESC
        """,
        parameters
    ).fetchall()

    return jsonify([dict(row) for row in rows])


# Download certificate PDF

@certificates_bp.get("/<int:certificate_id>/download")
def download_certificate(certificate_id):

    if g.user is None:
        return jsonify(error="Authentication required"), 401

    condition, parameters = access_filter()

    certificate = get_db().execute(
        f"""
        SELECT c.*
        FROM certificates c
        JOIN participants p
            ON p.id = c.participant_id
        JOIN seminars s
            ON s.id = p.seminar_id
        WHERE c.id = ?
        AND c.status = 'generated'
        AND {condition}
        """,
        (certificate_id, *parameters)
    ).fetchone()

    if certificate is None:
        return jsonify(error="Certificate not found"), 404

    return send_from_directory(
        certificate_directory(),
        certificate["file_path"],
        as_attachment=True,
        download_name=(
            certificate["certificate_code"] + ".pdf"
        )
    )


# Verify certificate using its unique code

@certificates_bp.get("/verify/<string:code>")
def verify_certificate(code):

    certificate = get_db().execute(
        """
        SELECT c.certificate_code, c.status
        FROM certificates c
        WHERE c.certificate_code = ?
        """,
        (code.strip().upper(),)
    ).fetchone()

    if certificate is None:
        return jsonify(
            valid=False,
            message="Certificate not found."
        ), 404

    return jsonify(
        valid=certificate["status"] == "generated",
        certificate_code=certificate["certificate_code"],
        status=certificate["status"]
    )
