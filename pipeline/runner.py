
"""Orchestrate the CertiFlow data processing pipeline."""

from pathlib import Path

from pipeline.acquire import read_participants
from pipeline.validate import validate_participants
from pipeline.clean import clean_participants
from pipeline.process import PDFCertificateGenerator
from pipeline.recursion import recursive_generate

from pipeline.store import (
    prepare_participants,
    store_certificates
)

from pipeline.serve import summarize_results


def update_stage(db, run_id, stage):
    """Update the current pipeline stage."""

    db.execute(
        """
        UPDATE pipeline_runs
        SET current_stage = ?
        WHERE id = ?
        """,
        (stage, run_id)
    )


def run_pipeline(db, seminar_id, source_path, output_dir):
    """Execute all six pipeline stages."""

    source_path = Path(source_path)
    output_dir = Path(output_dir)

    seminar = db.execute(
        """
        SELECT s.*, u.full_name AS organizer_name
        FROM seminars s
        JOIN users u ON u.id = s.organizer_id
        WHERE s.id = ?
        """,
        (seminar_id,)
    ).fetchone()

    if seminar is None:
        raise ValueError("Seminar not found.")

    seminar = dict(seminar)

    if seminar["status"] == "cancelled":
        raise ValueError("Cannot process a cancelled seminar.")

    cursor = db.execute(
        """
        INSERT INTO pipeline_runs
        (
            seminar_id,
            source_file,
            current_stage,
            status
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            seminar_id,
            source_path.name,
            "acquire",
            "running"
        )
    )

    run_id = cursor.lastrowid
    db.commit()

    generated = []
    stage = "acquire"

    total = 0
    valid = []
    invalid = []

    try:

        # Stage 1: Acquire

        rows = read_participants(source_path)
        total = len(rows)

        # Stage 2: Validate

        stage = "validate"
        update_stage(db, run_id, stage)

        valid, invalid = validate_participants(rows)

        if not valid:
            raise ValueError("No valid participant records found.")

        # Stage 3: Clean

        stage = "clean"
        update_stage(db, run_id, stage)

        cleaned, duplicates = clean_participants(valid)

        eligible, skipped = prepare_participants(
            db,
            seminar_id,
            cleaned
        )

        # Stage 4: Process
        # Generate certificates using recursion

        stage = "process"
        update_stage(db, run_id, stage)

        generator = PDFCertificateGenerator()

        recursive_generate(
            eligible,
            seminar,
            output_dir,
            generator,
            generated
        )

        # Stage 5: Store

        stage = "store"
        update_stage(db, run_id, stage)

        stored = store_certificates(
            db,
            eligible,
            generated
        )

        # Stage 6: Serve

        stage = "serve"
        update_stage(db, run_id, stage)

        results = summarize_results(
            run_id,
            total,
            len(valid),
            invalid,
            duplicates,
            stored,
            skipped
        )

        db.execute(
            """
            UPDATE pipeline_runs
            SET current_stage = 'serve',
                total_records = ?,
                valid_records = ?,
                invalid_records = ?,
                status = 'completed',
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                total,
                len(valid),
                len(invalid),
                run_id
            )
        )

        db.commit()

        return results

    except Exception as error:

        db.rollback()

        # Remove newly generated files if storage failed.

        for certificate in generated:

            try:
                Path(
                    certificate["file_path"]
                ).unlink(missing_ok=True)

            except OSError:
                pass

        db.execute(
            """
            UPDATE pipeline_runs
            SET current_stage = ?,
                total_records = ?,
                valid_records = ?,
                invalid_records = ?,
                status = 'failed',
                error_message = ?,
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                stage,
                total,
                len(valid),
                len(invalid),
                str(error),
                run_id
            )
        )

        db.commit()

        raise
