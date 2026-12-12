"""Generate missing certificates for seeded demo participants."""

import csv

from pathlib import Path
from tempfile import TemporaryDirectory

from app import app
from database.connection import get_db
from pipeline.runner import run_pipeline


def generate_demo_certificates():

    with app.app_context():

        db = get_db()

        participants = db.execute(
            """
            SELECT
                p.id,
                p.full_name,
                p.email,
                p.seminar_id
            FROM participants p
            JOIN seminars s
                ON s.id = p.seminar_id
            WHERE p.attendance_status = 'attended'
                AND s.status = 'completed'
                AND p.email LIKE 'participant%@example.com'
                AND NOT EXISTS (
                    SELECT 1
                    FROM certificates c
                    WHERE c.participant_id = p.id
                )
            ORDER BY p.id
            """
        ).fetchall()

        print("=" * 50)
        print("CERTIFLOW DEMO CERTIFICATE GENERATION")
        print("=" * 50)

        print(
            f"Missing certificates: {len(participants)}"
        )

        output_dir = (
            Path(app.root_path)
            / "data"
            / "generated"
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        generated = 0
        failed = 0

        with TemporaryDirectory() as temp_dir:

            for participant in participants:

                csv_path = (
                    Path(temp_dir)
                    / f"participant_{participant['id']}.csv"
                )

                try:

                    with csv_path.open(
                        "w",
                        newline="",
                        encoding="utf-8"
                    ) as file:

                        writer = csv.writer(file)

                        writer.writerow(
                            ["name", "email"]
                        )

                        writer.writerow([
                            participant["full_name"],
                            participant["email"]
                        ])

                    result = run_pipeline(
                        db,
                        participant["seminar_id"],
                        csv_path,
                        output_dir
                    )

                    count = result[
                        "certificates_generated"
                    ]

                    generated += count

                    print(
                        f"[OK] "
                        f"{participant['full_name']} "
                        f"- Generated: {count}"
                    )

                except Exception as error:

                    db.rollback()

                    failed += 1

                    print(
                        f"[FAILED] "
                        f"{participant['full_name']}: "
                        f"{error}"
                    )

        print("\n" + "=" * 50)
        print("GENERATION SUMMARY")
        print("=" * 50)

        print(f"New certificates: {generated}")
        print(f"Failed records: {failed}")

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

            print(f"{table}: {count} records")


if __name__ == "__main__":

    generate_demo_certificates()
