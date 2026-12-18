
"""Orchestrate the CertiFlow data processing pipeline."""

from pathlib import Path
from time import perf_counter
import json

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


# Recorded stage metrics (CertiFlow)
STAGES = ("acquire", "validate", "clean", "process", "store", "serve")


def ensure_metrics_table(db):
    # Safe for existing databases; does not modify historical runs.
    db.execute("""CREATE TABLE IF NOT EXISTS pipeline_stage_metrics (
    run_id INTEGER PRIMARY KEY,
    metrics_json TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES pipeline_runs(id) ON DELETE CASCADE
)""")


def save_stage_metrics(db, run_id, metrics):
    db.execute(
        "INSERT OR REPLACE INTO pipeline_stage_metrics (run_id, metrics_json) VALUES (?, ?)",
        (run_id, json.dumps(metrics))
    )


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
    from certiflow_additions.signatures import get_signature
    seminar["_cf_signature"] = get_signature(db, seminar_id)
    from certiflow_additions.storage import selected_design
    seminar["_certiflow_design_id"] = selected_design(db, seminar_id)

    from certiflow_additions.premium import unlocked
    if not unlocked(db,seminar_id,seminar["_certiflow_design_id"]):
        raise ValueError("Premium design requires a verified Xendit payment.")
    if seminar["status"] == "cancelled":
        raise ValueError("Cannot process a cancelled seminar.")

    ensure_metrics_table(db)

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

    metrics = {name: {"stage": name, "status": "not_run",
                      "input_records": None, "output_records": None,
                      "duration_ms": None, "details": {}}
               for name in STAGES}
    started = None

    def begin(name, count=None):
        nonlocal started, stage
        stage = name
        started = perf_counter()
        metrics[name].update(status="running", input_records=count)
        update_stage(db, run_id, name)

    def finish(count, **details):
        metrics[stage].update(
            status="completed", output_records=count,
            duration_ms=round((perf_counter() - started) * 1000, 3),
            details=details
        )

    try:

        # Stage 1: Acquire

        begin("acquire")
        rows = read_participants(source_path)
        total = len(rows)
        finish(total, acquired=total)

        # Stage 2: Validate

        begin("validate", total)

        valid, invalid = validate_participants(rows)

        if not valid:
            metrics[stage]["output_records"] = 0
            metrics[stage]["details"] = {"valid": 0, "invalid": len(invalid)}
            raise ValueError("No valid participant records found.")
        finish(len(valid), valid=len(valid), invalid=len(invalid))

        # Stage 3: Clean

        begin("clean", len(valid))

        cleaned, duplicates = clean_participants(valid)

        eligible, skipped = prepare_participants(
            db,
            seminar_id,
            cleaned
        )

        finish(len(eligible), normalized=len(cleaned),
               duplicates_removed=len(duplicates), skipped=len(skipped))

        # Stage 4: Process
        # Generate certificates using recursion

        begin("process", len(eligible))

        generator = PDFCertificateGenerator()

        recursive_generate(
            eligible,
            seminar,
            output_dir,
            generator,
            generated
        )

        finish(len(generated), generated=len(generated))

        # Stage 5: Store

        begin("store", len(generated))

        stored = store_certificates(
            db,
            eligible,
            generated
        )

        finish(len(stored), certificates_saved=len(stored))

        # Stage 6: Serve

        begin("serve", len(stored))

        results = summarize_results(
            run_id,
            total,
            len(valid),
            invalid,
            duplicates,
            stored,
            skipped
        )

        finish(len(stored), certificates_reported=len(stored))
        results["stage_metrics"] = list(metrics.values())
        save_stage_metrics(db, run_id, results["stage_metrics"])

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

        # Certificates are committed. Email failure must never roll back generation.
        try:
            from certiflow_additions.auto_delivery import after_generation
            after_generation(db, results, generated)
        except Exception:
            import logging
            db.rollback()
            logging.getLogger(__name__).warning("Automatic email processing failed; check delivery logs.")
            results["automatic_email_error"] = "Check delivery logs before retrying."
        return results

    except Exception as error:

        if started is not None:
            metrics[stage].update(
                status="failed",
                duration_ms=round((perf_counter() - started) * 1000, 3)
            )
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

        save_stage_metrics(db, run_id, list(metrics.values()))
        db.commit()

        raise
