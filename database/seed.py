from werkzeug.security import generate_password_hash
from database.connection import get_db, init_db
from database.demo_names import ADMIN_NAMES, ORGANIZER_NAMES
from database.seminar_names import SEMINAR_NAMES


DEMO_PASSWORD = "CertiFlowDemo123!"


PARTICIPANT_NAMES = [
    "Mica Danielle Soriano",
    "Kristine Mae Peralta",
    "Maricris Panuyas",
    "Adrian James Garcia",
    "Nicole Anne Mendoza",
    "Joshua Daniel Ramos",
    "Samantha Louise Flores",
    "Mark Anthony Bautista",
    "Hannah Grace Villanueva",
    "Christian Paul Aquino",
    "Ashley Nicole Rivera",
    "Miguel Angelo Torres",
    "Jasmine Claire Gonzales",
    "Rafael Luis Castillo",
    "Patricia Mae Fernandez",
    "Gabriel Joseph Navarro",
    "Alyssa Joy Morales",
    "Nathaniel James Lopez",
    "Bianca Rose Valdez",
    "Daniel Matthew Rosario"
]


def seed_database():

    init_db()
    db = get_db()

    role_names = {
        "admin": ADMIN_NAMES,
        "organizer": ORGANIZER_NAMES,
        "participant": PARTICIPANT_NAMES
    }

    password_hash = generate_password_hash(DEMO_PASSWORD)

    # Create 20 sample accounts per role

    for role, names in role_names.items():

        for number, full_name in enumerate(names, start=1):

            email = f"{role}{number:02d}@example.com"

            db.execute(
                """
                INSERT OR IGNORE INTO users
                (full_name, email, password_hash, role)
                VALUES (?, ?, ?, ?)
                """,
                (full_name, email, password_hash, role)
            )

    # Create seminar records

    seminar_ids = []

    for number, title in enumerate(SEMINAR_NAMES, start=1):

        organizer = db.execute(
            "SELECT id FROM users WHERE email = ?",
            (f"organizer{number:02d}@example.com",)
        ).fetchone()

        old_title = f"Demo Technology Seminar {number:02d}"

        existing = db.execute(
            """
            SELECT id FROM seminars
            WHERE organizer_id = ?
            AND title IN (?, ?)
            ORDER BY id
            LIMIT 1
            """,
            (organizer["id"], title, old_title)
        ).fetchone()

        if existing is None:

            cursor = db.execute(
                """
                INSERT INTO seminars
                (title, description, venue,
                 seminar_date, organizer_id, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    title,
                    "Sample seminar for academic demonstration.",
                    "University Seminar Hall",
                    f"2026-12-{number:02d}",
                    organizer["id"],
                    "completed"
                )
            )

            seminar_ids.append(cursor.lastrowid)

        else:

            seminar_ids.append(existing["id"])

    # Create participant records

    for number, full_name in enumerate(
        PARTICIPANT_NAMES,
        start=1
    ):

        db.execute(
            """
            INSERT OR IGNORE INTO participants
            (seminar_id, full_name, email,
             organization, attendance_status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                seminar_ids[number - 1],
                full_name,
                f"participant{number:02d}@example.com",
                "Information Technology Department",
                "attended"
            )
        )

    db.commit()

    print("CertiFlow sample data created successfully.")

    tables = [
        "users",
        "seminars",
        "participants",
        "certificates",
        "email_logs",
        "pipeline_runs"
    ]

    for table in tables:

        count = db.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table}: {count} records")


if __name__ == "__main__":

    from app import create_app

    app = create_app()

    with app.app_context():

        seed_database()
