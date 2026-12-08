"""Regenerate the sample certificate with updated seminar details."""

from pathlib import Path

from app import create_app
from database.connection import get_db
from database.seed import PARTICIPANT_NAMES
from database.seminar_names import SEMINAR_NAMES
from pipeline.process import PDFCertificateGenerator


def regenerate_demo_certificate():

    db = get_db()

    full_name = PARTICIPANT_NAMES[0]
    email = "participant01@example.com"

    record = db.execute(
        """
        SELECT
            c.id AS certificate_id,
            c.file_path,
            p.id AS participant_id,
            p.email,
            s.title,
            s.seminar_date,
            u.full_name AS organizer_name
        FROM certificates c
        JOIN participants p
            ON p.id = c.participant_id
        JOIN seminars s
            ON s.id = p.seminar_id
        JOIN users u
            ON u.id = s.organizer_id
        WHERE p.email = ?
        AND s.title = ?
        AND u.email = 'organizer01@example.com'
        AND c.status = 'generated'
        """,
        (
            email,
            SEMINAR_NAMES[0]
        )
    ).fetchone()

    if record is None:

        print("Existing sample certificate not found.")
        return

    output_dir = Path("data/generated")

    participant = {
        "name": full_name,
        "email": email
    }

    seminar = {
        "title": record["title"],
        "seminar_date": record["seminar_date"],
        "organizer_name": record["organizer_name"]
    }

    generator = PDFCertificateGenerator()

    certificate = generator.generate(
        participant,
        seminar,
        output_dir
    )

    new_file = Path(certificate["file_path"])

    if not new_file.is_file():

        raise FileNotFoundError(
            "Generated PDF not found."
        )

    try:

        with db:

            db.execute(
                """
                UPDATE participants
                SET full_name = ?
                WHERE id = ?
                """,
                (
                    full_name,
                    record["participant_id"]
                )
            )

            db.execute(
                """
                UPDATE certificates
                SET certificate_code = ?,
                    file_path = ?,
                    generated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    certificate["certificate_code"],
                    new_file.name,
                    record["certificate_id"]
                )
            )

    except Exception:

        new_file.unlink(missing_ok=True)
        raise

    print("Certificate regenerated successfully.")
    print(f"Participant: {full_name}")
    print(f"Seminar: {seminar['title']}")
    print(f"Coordinator: {seminar['organizer_name']}")
    print(f"Certificate ID: {certificate['certificate_code']}")
    print(f"PDF file: {new_file}")


if __name__ == "__main__":

    app = create_app()

    with app.app_context():

        regenerate_demo_certificate()
