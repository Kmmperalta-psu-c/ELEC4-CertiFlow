
"""Update fictional demo names while preserving existing records."""

from app import create_app
from database.connection import get_db
from database.demo_names import ADMIN_NAMES, ORGANIZER_NAMES
from database.seed import PARTICIPANT_NAMES, seed_database


app = create_app()

with app.app_context():

    seed_database()

    db = get_db()

    updated_users = 0
    updated_participants = 0

    role_names = {
        "admin": ADMIN_NAMES,
        "organizer": ORGANIZER_NAMES,
        "participant": PARTICIPANT_NAMES
    }

    try:

        for role, names in role_names.items():

            for number, name in enumerate(names, start=1):

                email = f"{role}{number:02d}@example.com"

                cursor = db.execute(
                    """
                    UPDATE users
                    SET full_name = ?
                    WHERE email = ?
                    AND role = ?
                    AND full_name != ?
                    """,
                    (name, email, role, name)
                )

                updated_users += cursor.rowcount

                if role == "participant":

                    cursor = db.execute(
                        """
                        UPDATE participants
                        SET full_name = ?
                        WHERE email = ?
                        AND full_name != ?
                        """,
                        (name, email, name)
                    )

                    updated_participants += cursor.rowcount

        db.commit()

    except Exception:

        db.rollback()
        raise

    print("\nDEMO DATA UPDATE")
    print("=" * 40)
    print(f"Updated user names: {updated_users}")
    print(f"Updated participant names: {updated_participants}")

    for role in role_names:

        count = db.execute(
            "SELECT COUNT(*) FROM users WHERE role = ?",
            (role,)
        ).fetchone()[0]

        print(f"{role.capitalize()} accounts: {count}")

    print("\nDemo names updated successfully.")
    print("Existing records preserved.")
