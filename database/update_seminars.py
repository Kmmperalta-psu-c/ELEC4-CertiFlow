"""Update existing sample seminar records."""

from app import create_app
from database.connection import get_db
from database.seminar_names import SEMINAR_NAMES


def update_seminars():

    db = get_db()

    updated_seminars = 0
    updated_organizations = 0

    with db:

        for number, title in enumerate(
            SEMINAR_NAMES,
            start=1
        ):

            old_title = f"Demo Technology Seminar {number:02d}"

            cursor = db.execute(
                """
                UPDATE seminars
                SET title = ?,
                    description = ?,
                    venue = ?
                WHERE title = ?
                AND organizer_id = (
                    SELECT id FROM users
                    WHERE email = ?
                )
                """,
                (
                    title,
                    "Sample seminar for academic demonstration.",
                    "University Seminar Hall",
                    old_title,
                    f"organizer{number:02d}@example.com"
                )
            )

            updated_seminars += cursor.rowcount

        # Update sample participant organizations

        cursor = db.execute(
            """
            UPDATE participants
            SET organization = ?
            WHERE organization = ?
            """,
            (
                "Information Technology Department",
                "Demo Organization"
            )
        )

        updated_organizations = cursor.rowcount

    print("Seminar records updated successfully.")
    print(f"Updated seminars: {updated_seminars}")
    print(f"Updated organizations: {updated_organizations}")

    print("\nUpdated seminar records:")

    rows = db.execute(
        """
        SELECT id, title, venue, seminar_date
        FROM seminars
        ORDER BY id
        """
    ).fetchall()

    for row in rows:

        print(f"{row['id']}. {row['title']}")


if __name__ == "__main__":

    app = create_app()

    with app.app_context():

        update_seminars()
