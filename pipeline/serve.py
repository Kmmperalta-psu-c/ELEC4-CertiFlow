"""Serve stage: Prepare pipeline results for presentation."""


def summarize_results(
    run_id,
    total,
    valid,
    invalid,
    duplicates,
    stored,
    skipped
):
    """Create a structured pipeline execution summary."""

    return {
        "run_id": run_id,
        "status": "completed",
        "current_stage": "serve",
        "total_records": total,
        "valid_records": valid,
        "invalid_records": len(invalid),
        "duplicates_removed": len(duplicates),
        "certificates_generated": len(stored),
        "skipped_records": len(skipped),
        "certificates": stored,
        "validation_errors": invalid,
        "skipped": skipped
    }
