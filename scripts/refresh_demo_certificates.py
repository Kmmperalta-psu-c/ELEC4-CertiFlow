"""Refresh fictional demo certificates without changing verification codes."""

import re
from pathlib import Path
from tempfile import TemporaryDirectory
from email import policy
from email.parser import BytesParser

from app import create_app
from database.connection import get_db
from pipeline.process import PDFCertificateGenerator
from services.email_service import create_certificate_email


app = create_app()

with app.app_context():

    db = get_db()

    records = db.execute(
        """
        SELECT
            c.certificate_code,
            c.file_path,
            p.full_name AS name,
            p.email,
            s.title,
            s.seminar_date,
            u.full_name AS organizer_name
        FROM certificates c
        JOIN participants p ON p.id = c.participant_id
        JOIN seminars s ON s.id = p.seminar_id
        JOIN users u ON u.id = s.organizer_id
        WHERE c.status = 'generated'
        AND p.email LIKE 'participant%@example.com'
        """
    ).fetchall()

    generator = PDFCertificateGenerator()

    output_dir = Path(app.config["CERTIFICATE_DIR"])
    preview_dir = Path(app.config["MAIL_PREVIEW_DIR"])

    updated = 0
    previews = 0

    for row in records:

        record = dict(row)

        if not re.fullmatch(
            r"participant\d{2}@example\.com",
            record["email"]
        ):
            continue

        code = record["certificate_code"]

        if not re.fullmatch(r"CF-[A-F0-9]{32}", code):
            raise ValueError("Invalid certificate code.")

        participant = {
            "name": record["name"],
            "email": record["email"]
        }

        seminar = {
            "title": record["title"],
            "seminar_date": record["seminar_date"],
            "organizer_name": record["organizer_name"]
        }

        destination = output_dir / Path(
            record["file_path"]
        ).name

        with TemporaryDirectory(dir=output_dir) as temp:

            result = generator.generate(
                participant,
                seminar,
                temp,
                certificate_code=code
            )

            if result["certificate_code"] != code:
                raise ValueError("Certificate code changed.")

            generated = Path(result["file_path"])

            generated.replace(destination)

        updated += 1

        certificate = {
            "certificate_code": code,
            "file_path": str(destination)
        }

        for preview in preview_dir.glob("*.eml"):

            old = BytesParser(
                policy=policy.default
            ).parsebytes(preview.read_bytes())

            attachment_names = [
                item.get_filename()
                for item in old.iter_attachments()
            ]

            if code + ".pdf" not in attachment_names:
                continue

            message = create_certificate_email(
                participant,
                seminar,
                certificate,
                "certiflow@example.com"
            )

            temporary = preview.with_suffix(".tmp")
            temporary.write_bytes(message.as_bytes())
            temporary.replace(preview)

            previews += 1

        print(f"[OK] {record['name']}")

    print("\nREFRESH SUMMARY")
    print(f"Certificates updated: {updated}")
    print(f"Email previews updated: {previews}")
    print("Verification codes preserved.")
    print("No actual emails sent.")
    print("Database records retained.")
