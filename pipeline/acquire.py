import csv
from pathlib import Path

def read_participants(path: Path) -> list[dict]:
    """Read raw CSV records. Validation and cleaning are future stages."""
    with Path(path).open('r', encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))
