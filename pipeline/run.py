"""Execute the complete six-stage CertiFlow demo pipeline."""

from pathlib import Path

from app import create_app
from database.connection import get_db
from database.seed import seed_database
from pipeline.runner import run_pipeline


def main():

    app = create_app()

    with app.app_context():

        seed_database()

        db = get_db()

        seminar = db.execute(
            """
            SELECT id, title
            FROM seminars
            WHERE status = 'completed'
            ORDER BY id
            LIMIT 1
            """
        ).fetchone()

        if seminar is None:
            raise ValueError("No completed seminar found.")

        base_dir = Path(app.root_path)

        source_path = (
            base_dir
            / "data"
            / "raw"
            / "sample_participants.csv"
        )

        output_dir = Path(
            app.config["CERTIFICATE_DIR"]
        )

        print("\nCERTIFLOW SIX-STAGE PIPELINE")
        print("=" * 45)

        print(f"Seminar: {seminar['title']}")

        result = run_pipeline(
            db,
            seminar["id"],
            source_path,
            output_dir
        )

        print("\nEXECUTION SUMMARY")
        print("=" * 45)

        print(f"Run ID: {result['run_id']}")
        print(f"Status: {result['status']}")

        print(
            f"Acquire: "
            f"{result['total_records']} records"
        )

        print(
            f"Validate: "
            f"{result['valid_records']} valid, "
            f"{result['invalid_records']} invalid"
        )

        print(
            f"Clean: "
            f"{result['duplicates_removed']} duplicates removed"
        )

        print(
            f"Process: "
            f"{result['certificates_generated']} certificates generated"
        )

        print(
            f"Skipped: "
            f"{result['skipped_records']} records"
        )

        print(
            f"Store: "
            f"{result['certificates_generated']} certificates saved"
        )

        print("Serve: Execution results returned.")

        print("\nPipeline completed successfully.")


if __name__ == "__main__":
    main()
