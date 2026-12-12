"""Certificate email delivery REST API."""

from pathlib import Path
from hmac import compare_digest

from flask import (
    Blueprint,
    current_app,
    g,
    jsonify,
    request,
    session
)

from database.connection import get_db

from services.email_service import (
    create_certificate_email,
    deliver_email,
    EmailDeliveryError
)


email_bp = Blueprint(
    "email_delivery",
    __name__,
    url_prefix="/api/email"
)


@email_bp.before_request
def protect_email_routes():

    if g.user is None:
        return jsonify({
            "error": "Authentication required."
        }), 401

    if g.user["role"] not in ("admin", "organizer"):
        return jsonify({
            "error": "Access denied."
        }), 403

    if request.method == "POST":

        expected = session.get("_csrf_token", "")
        received = request.headers.get("X-CSRF-Token", "")

        if not expected or not compare_digest(
            expected, received
        ):
            return jsonify({
                "error": "Invalid CSRF token."
            }), 400


def get_scope():

    if g.user["role"] == "admin":
        return "1 = 1", []

    return "s.organizer_id = ?", [g.user["id"]]


@email_bp.get("/certificates")
def list_email_certificates():

    db = get_db()

    scope, params = get_scope()

    rows = db.execute(
        f"""
        SELECT
            c.id,
            c.certificate_code,
            p.full_name,
            p.email,
            s.title AS seminar_title,
            COALESCE(
                (
                    SELECT e.status
                    FROM email_logs e
                    WHERE e.certificate_id = c.id
                    ORDER BY e.id DESC
                    LIMIT 1
                ),
                'not_sent'
            ) AS delivery_status
        FROM certificates c
        JOIN participants p
            ON p.id = c.participant_id
        JOIN seminars s
            ON s.id = p.seminar_id
        WHERE {scope}
            AND c.status = 'generated'
        ORDER BY c.id DESC
        """,
        params
    ).fetchall()

    return jsonify({
        "mode": current_app.config["MAIL_MODE"],
        "certificates": [dict(row) for row in rows]
    })


@email_bp.get("/logs")
def list_email_logs():

    db = get_db()

    scope, params = get_scope()

    rows = db.execute(
        f"""
        SELECT
            e.id,
            e.certificate_id,
            e.recipient_email,
            e.subject,
            e.status,
            e.error_message,
            e.sent_at,
            e.created_at,
            p.full_name,
            c.certificate_code,
            s.title AS seminar_title
        FROM email_logs e
        JOIN certificates c
            ON c.id = e.certificate_id
        JOIN participants p
            ON p.id = c.participant_id
        JOIN seminars s
            ON s.id = p.seminar_id
        WHERE {scope}
        ORDER BY e.id DESC
        """,
        params
    ).fetchall()

    return jsonify({
        "logs": [dict(row) for row in rows]
    })


def send_certificate(certificate_id):

    db = get_db()

    scope, params = get_scope()

    row = db.execute(
        f"""
        SELECT
            c.id,
            c.certificate_code,
            c.file_path,
            p.full_name,
            p.email,
            s.title AS seminar_title
        FROM certificates c
        JOIN participants p
            ON p.id = c.participant_id
        JOIN seminars s
            ON s.id = p.seminar_id
        WHERE c.id = ?
            AND c.status = 'generated'
            AND {scope}
        """,
        [certificate_id, *params]
    ).fetchone()

    if row is None:

        return {
            "certificate_id": certificate_id,
            "status": "failed",
            "message": "Certificate not found or access denied."
        }

    subject = (
        f"Certificate of Participation - "
        f"{row['seminar_title']}"
    )

    config = current_app.config

    mode = config.get("MAIL_MODE", "preview").lower()

    try:

        db.execute("BEGIN IMMEDIATE")

        existing = db.execute(
            """
            SELECT id
            FROM email_logs
            WHERE certificate_id = ?
                AND status = 'sent'
            LIMIT 1
            """,
            (certificate_id,)
        ).fetchone()

        if existing:

            db.rollback()

            return {
                "certificate_id": certificate_id,
                "status": "skipped",
                "message": "Certificate email already sent."
            }

        sender = (
            config.get("MAIL_FROM")
            or "certiflow@example.com"
        )

        certificate_path = (
            Path(config["CERTIFICATE_DIR"])
            / Path(row["file_path"]).name
        )

        participant = {
            "name": row["full_name"],
            "email": row["email"]
        }

        seminar = {
            "title": row["seminar_title"]
        }

        certificate = {
            "certificate_code": row["certificate_code"],
            "file_path": str(certificate_path)
        }

        message = create_certificate_email(
            participant,
            seminar,
            certificate,
            sender
        )

        result = deliver_email(message, config)

        status = result["status"]

        db.execute(
            """
            INSERT INTO email_logs (
                certificate_id,
                recipient_email,
                subject,
                status,
                sent_at
            )
            VALUES (
                ?, ?, ?, ?,
                CASE
                    WHEN ? = 'sent'
                    THEN CURRENT_TIMESTAMP
                    ELSE NULL
                END
            )
            """,
            (
                certificate_id,
                row["email"],
                subject,
                status,
                status
            )
        )

        db.commit()

        return {
            "certificate_id": certificate_id,
            "recipient": row["email"],
            "status": status,
            "mode": mode,
            "message": result["message"]
        }

    except (EmailDeliveryError, OSError) as error:

        db.rollback()

        db.execute(
            """
            INSERT INTO email_logs (
                certificate_id,
                recipient_email,
                subject,
                status,
                error_message
            )
            VALUES (?, ?, ?, 'failed', ?)
            """,
            (
                certificate_id,
                row["email"],
                subject,
                str(error)
            )
        )

        db.commit()

        return {
            "certificate_id": certificate_id,
            "status": "failed",
            "message": str(error)
        }

    except Exception:

        db.rollback()

        current_app.logger.exception(
            "Unexpected email processing error"
        )

        return {
            "certificate_id": certificate_id,
            "status": "failed",
            "message": "Unable to process certificate email."
        }


@email_bp.post("/send/<int:certificate_id>")
def send_single_email(certificate_id):

    result = send_certificate(certificate_id)

    return jsonify(result), (
        400 if result["status"] == "failed" else 200
    )


@email_bp.post("/send-batch")
def send_batch_emails():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Invalid request data."
        }), 400

    ids = data.get("certificate_ids")

    if not isinstance(ids, list) or not ids:
        return jsonify({
            "error": "Select at least one certificate."
        }), 400

    if len(ids) > 20:
        return jsonify({
            "error": "Maximum of 20 certificates per batch."
        }), 400

    if any(
        type(value) is not int or value <= 0
        for value in ids
    ):
        return jsonify({
            "error": "Invalid certificate IDs."
        }), 400

    unique_ids = list(dict.fromkeys(ids))

    results = [
        send_certificate(certificate_id)
        for certificate_id in unique_ids
    ]

    return jsonify({
        "mode": current_app.config["MAIL_MODE"],
        "total": len(results),
        "sent": sum(
            r["status"] == "sent" for r in results
        ),
        "pending": sum(
            r["status"] == "pending" for r in results
        ),
        "failed": sum(
            r["status"] == "failed" for r in results
        ),
        "skipped": sum(
            r["status"] == "skipped" for r in results
        ),
        "results": results
    })
