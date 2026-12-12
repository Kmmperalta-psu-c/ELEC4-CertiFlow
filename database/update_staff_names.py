"""Update existing sample administrator and organizer names."""

from app import create_app
from database.connection import get_db
from database.demo_names import ADMIN_NAMES, ORGANIZER_NAMES


def update_staff_names():

    db = get_db()

    role_names = {
        "admin": ADMIN_NAMES,
        "organizer": ORGANIZER_NAMES
    }

    with db:

        for role, names in role_names.items():

            updated = 0

            for number, full_name in enumerate(names, start=1):

                email = f"{role}{number:02d}@example.com"

                cursor = db.execute(
                    """
                    UPDATE users
                    SET full_name = ?
                    WHERE email = ?
                    AND role = ?
                    """,
                    (full_name, email, role)
                )

                updated += cursor.rowcount

            print(f"Updated {role} accounts: {updated}")

    print("Staff names updated successfully.")
    print(f"Seminar Coordinator: {ORGANIZER_NAMES[0]}")


if __name__ == "__main__":

    app = create_app()

    with app.app_context():

        update_staff_names()
