"""Clean stage: Normalize and remove duplicate participant records."""


def normalize_record(record: dict) -> dict:
    """Standardize participant information."""

    return {
        "name": " ".join(record["name"].split()),
        "email": record["email"].strip().lower()
    }


def clean_participants(rows: list[dict]) -> tuple[list, list]:
    """Return cleaned records and removed duplicate records."""

    cleaned_records = []
    duplicate_records = []
    seen_emails = set()

    for record in rows:

        cleaned = normalize_record(record)

        email = cleaned["email"]

        if email in seen_emails:
            duplicate_records.append(cleaned)
            continue

        seen_emails.add(email)
        cleaned_records.append(cleaned)

    return cleaned_records, duplicate_records
