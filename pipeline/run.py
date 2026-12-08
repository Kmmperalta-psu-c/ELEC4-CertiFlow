from pathlib import Path

from pipeline.acquire import read_participants
from pipeline.validate import validate_participants
from pipeline.clean import clean_participants
from pipeline.process import process_participants


def main():

    base_dir = Path(__file__).resolve().parents[1]

    path = (
        base_dir
        / "data"
        / "raw"
        / "sample_participants.csv"
    )

    # Stage 1: Acquire

    rows = read_participants(path)

    print(f"Acquire: {len(rows)} raw records read.")

    # Stage 2: Validate

    valid, invalid = validate_participants(rows)

    print(f"Validate: {len(valid)} valid records.")
    print(f"Validate: {len(invalid)} invalid records.")

    # Stage 3: Clean

    cleaned, duplicates = clean_participants(valid)

    print(f"Clean: {len(cleaned)} cleaned records.")
    print(f"Clean: {len(duplicates)} duplicates removed.")

    # Stage 4: Process

    seminar = {
        "title": "Python Programming Seminar",
        "seminar_date": "2026-12-08"
    }

    output_dir = base_dir / "data" / "generated"

    certificates = process_participants(
        cleaned,
        seminar,
        output_dir
    )

    print(
        f"Process: {len(certificates)} "
        "PDF certificates generated."
    )

    print(f"Output folder: {output_dir}")

    print("Certificate generation completed.")


if __name__ == "__main__":
    main()
