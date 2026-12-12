"""Update sample participant names without resetting the database."""

from app import create_app
from database.connection import get_db
from database.seed import PARTICIPANT_NAMES


def update_demo_names():

    db = get_db()

    updated_users = 0
    updated_participants = 0
    pending_certificates = 0

    with db:

        for number, full_name in enumerate(
            PARTICIPANT_NAMES,
            start=1
        ):

            email = f"participant{number:02d}@example.com"

            # Update participant accounts

            cursor = db.execute(
                """
                UPDATE users
                SET full_name = ?
                WHERE email = ?
                AND role = 'participant'
                """,
                (full_name, email)
            )

            updated_users += cursor.rowcount

            # Update sample records without existing certificates

            cursor = db.execute(
                """
                UPDATE participants
                SET full_name = ?
                WHERE email = ?
                AND NOT EXISTS (
                    SELECT 1
                    FROM certificates
                    WHERE certificates.participant_id = participants.id
                )
                """,
                (full_name, email)
            )

            updated_participants += cursor.rowcount

            # Identify certificates requiring regeneration

            count = db.execute(
                """
                SELECT COUNT(*)
                FROM certificates c
                JOIN participants p
                    ON p.id = c.participant_id
                WHERE p.email = ?
                AND p.full_name != ?
                """,
                (email, full_name)
            ).fetchone()[0]

            pending_certificates += count

    print("Participant name update completed.")
    print(f"Updated user accounts: {updated_users}")
    print(f"Updated participant records: {updated_participants}")
    print(f"Certificates requiring regeneration: {pending_certificates}")

    print("\nUpdated participant accounts:")

    rows = db.execute(
        """
        SELECT full_name, email
        FROM users
        WHERE role = 'participant'
        AND email LIKE 'participant%@example.com'
        ORDER BY email
        """
    ).fetchall()

    for row in rows:

        print(f"{row['full_name']} - {row['email']}")


if __name__ == "__main__":

    app = create_app()

    with app.app_context():

        update_demo_names()
