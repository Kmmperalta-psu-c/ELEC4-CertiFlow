"""Validate stage: Check participant records before processing."""

import re


class ValidationError(ValueError):
    """Raised when participant data cannot be validated."""


EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def validate_record(record: dict) -> list[str]:
    """Return validation errors for one participant record."""

    errors = []

    if not isinstance(record, dict):
        return ["Invalid participant record."]

    name = record.get("name")
    email = record.get("email")

    if not isinstance(name, str) or not name.strip():
        errors.append("Participant name is required.")

    elif len(name.strip()) > 150:
        errors.append("Participant name is too long.")

    if not isinstance(email, str) or not email.strip():
        errors.append("Email address is required.")

    elif not EMAIL_PATTERN.fullmatch(email.strip()):
        errors.append("Invalid email address.")

    elif len(email.strip()) > 254:
        errors.append("Email address is too long.")

    if None in record:
        errors.append("Unexpected extra CSV columns.")

    return errors


def validate_participants(rows: list[dict]) -> tuple[list, list]:
    """Separate valid and invalid participant records."""

    if not isinstance(rows, list):
        raise ValidationError("Participant records must be a list.")

    valid_records = []
    invalid_records = []

    for row_number, record in enumerate(rows, start=2):

        errors = validate_record(record)

        if errors:

            invalid_records.append({
                "row": row_number,
                "record": record,
                "errors": errors
            })

        else:

            valid_records.append(record)

    return valid_records, invalid_records
