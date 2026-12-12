"""Initialize CertiFlow demo data for cloud deployment."""

from unittest.mock import patch

from app import app
from database.seed import seed_database
from database.connection import get_db
from database.generate_demo_certificates import generate_demo_certificates
from pipeline.qr_service import generate_qr
from services.email_service import create_certificate_email, deliver_email
from pathlib import Path


def local_qr(certificate_code):
    return generate_qr(
        certificate_code,
        use_external=False
    )


def main():

    with app.app_context():
        seed_database()

    # Use offline QR generation during demo initialization.

    with patch(
        "pipeline.process.generate_qr",
        side_effect=local_qr
    ):
        generate_demo_certificates()

    # Generate missing email previews without sending emails.

    with app.app_context():

        db = get_db()

        records = db.execute(
            """
            SELECT
                c.id,
                c.certificate_code,
                c.file_path,
                p.full_name AS name,
                p.email,
                s.title
            FROM certificates c
            JOIN participants p
                ON p.id = c.participant_id
            JOIN seminars s
                ON s.id = p.seminar_id
            WHERE c.status = 'generated'
            AND p.email LIKE 'participant%@example.com'
            AND NOT EXISTS (
                SELECT 1
                FROM email_logs e
                WHERE e.certificate_id = c.id
            )
            """
        ).fetchall()

        config = dict(app.config)
        config["MAIL_MODE"] = "preview"

        for row in records:

            record = dict(row)

            certificate = {
                "certificate_code": record["certificate_code"],
                "file_path": str(
                    Path(app.config["CERTIFICATE_DIR"])
                    / Path(record["file_path"]).name
                )
            }

            participant = {
                "name": record["name"],
                "email": record["email"]
            }

            seminar = {
                "title": record["title"]
            }

            message = create_certificate_email(
                participant,
                seminar,
                certificate,
                "certiflow@example.com"
            )

            deliver_email(message, config)

            db.execute(
                """
                INSERT INTO email_logs
                (
                    certificate_id,
                    recipient_email,
                    subject,
                    status
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    record["id"],
                    record["email"],
                    message["Subject"],
                    "pending"
                )
            )

        db.commit()

        print("\nCERTIFLOW DEPLOYMENT SUMMARY")

        for table in (
            "users",
            "seminars",
            "participants",
            "certificates",
            "email_logs",
            "pipeline_runs"
        ):

            count = db.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table}: {count}")

        print("\nDemo initialization completed.")


if __name__ == "__main__":
    main()
