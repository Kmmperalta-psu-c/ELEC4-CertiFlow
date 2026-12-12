"""Acquire stage: Read raw participant records from CSV files."""

import csv
from pathlib import Path


MAX_FILE_SIZE = 10 * 1024 * 1024


class AcquisitionError(ValueError):
    """Raised when a CSV file cannot be acquired."""


def read_participants(path: Path) -> list[dict]:
    """Read raw CSV records before validation and cleaning."""

    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(f"CSV file not found: {path}")

    if path.suffix.lower() != ".csv":
        raise AcquisitionError("Only CSV files are supported.")

    if path.stat().st_size == 0:
        raise AcquisitionError("The CSV file is empty.")

    if path.stat().st_size > MAX_FILE_SIZE:
        raise AcquisitionError("CSV file exceeds the 10 MB limit.")

    try:

        with path.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as source:

            reader = csv.DictReader(source, strict=True)

            if not reader.fieldnames:
                raise AcquisitionError("CSV headers are missing.")

            return list(reader)

    except UnicodeDecodeError as error:

        raise AcquisitionError(
            "CSV file must use UTF-8 encoding."
        ) from error

    except csv.Error as error:

        raise AcquisitionError(
            "Invalid CSV file format."
        ) from error
