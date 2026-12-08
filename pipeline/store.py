"""Store stage: Save participant and certificate records."""

from pathlib import Path


def find_participant(db, seminar_id, email):
    """Find an existing participant using seminar and email."""

    return db.execute(
        """
        SELECT *
        FROM participants
        WHERE seminar_id = ? AND email = ?
        """,
        (seminar_id, email)
    ).fetchone()


def find_certificate(db, participant_id):
    """Prevent duplicate certificate generation."""

    return db.execute(
        """
        SELECT *
        FROM certificates
        WHERE participant_id = ?
        """,
        (participant_id,)
    ).fetchone()


def prepare_participants(db, seminar_id, records):
    """Prepare eligible participants for certificate generation."""

    eligible = []
    skipped = []

    for record in records:

        participant = find_participant(
            db,
            seminar_id,
            record["email"]
        )

        if participant is None:

            cursor = db.execute(
                """
                INSERT INTO participants
                (
                    seminar_id,
                    full_name,
                    email,
                    organization,
                    attendance_status
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    seminar_id,
                    record["name"],
                    record["email"],
                    "",
                    "pending"
                )
            )

            skipped.append({
                "email": record["email"],
                "reason": "Imported; attendance confirmation required."
            })

            continue

        if participant["attendance_status"] != "attended":

            skipped.append({
                "email": record["email"],
                "reason": "Attendance is not confirmed."
            })

            continue

        existing = find_certificate(
            db,
            participant["id"]
        )

        if existing:

            skipped.append({
                "email": record["email"],
                "reason": "Certificate record already exists."
            })

            continue

        eligible.append({
            "participant_id": participant["id"],
            "name": participant["full_name"],
            "email": participant["email"]
        })

    return eligible, skipped


def store_certificates(db, participants, certificates):
    """Save generated certificate information to SQLite."""

    if len(participants) != len(certificates):
        raise ValueError("Certificate record count mismatch.")

    stored = []

    for participant, certificate in zip(
        participants,
        certificates
    ):

        file_path = Path(certificate["file_path"])

        if not file_path.is_file():
            raise FileNotFoundError(
                "Generated certificate file is missing."
            )

        cursor = db.execute(
            """
            INSERT INTO certificates
            (
                participant_id,
                certificate_code,
                file_path,
                status
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                participant["participant_id"],
                certificate["certificate_code"],
                file_path.name,
                "generated"
            )
        )

        stored.append({
            "id": cursor.lastrowid,
            "participant_id": participant["participant_id"],
            "certificate_code": certificate["certificate_code"],
            "name": participant["name"],
            "email": participant["email"]
        })

    return stored
