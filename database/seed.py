from werkzeug.security import generate_password_hash
from database.connection import get_db, init_db


DEMO_PASSWORD = "CertiFlowDemo123!"


def seed_database():
    init_db()
    db = get_db()

    roles = ["admin", "organizer", "participant"]
    password_hash = generate_password_hash(DEMO_PASSWORD)

    # Create 20 fictional accounts per role

    for role in roles:
        for number in range(1, 21):
            full_name = f"Demo {role.title()} {number:02d}"
            email = f"{role}{number:02d}@example.com"

            db.execute(
                """
                INSERT OR IGNORE INTO users
                (full_name, email, password_hash, role)
                VALUES (?, ?, ?, ?)
                """,
                (full_name, email, password_hash, role)
            )

    # Create 20 seminar records

    for number in range(1, 21):
        organizer = db.execute(
            "SELECT id FROM users WHERE email = ?",
            (f"organizer{number:02d}@example.com",)
        ).fetchone()

        title = f"Demo Technology Seminar {number:02d}"

        existing = db.execute(
            "SELECT id FROM seminars WHERE title = ?",
            (title,)
        ).fetchone()

        if existing is None:
            db.execute(
                """
                INSERT INTO seminars
                (title, description, venue,
                 seminar_date, organizer_id, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    title,
                    "Fictional seminar for system testing.",
                    "Demo Seminar Hall",
                    f"2026-12-{number:02d}",
                    organizer["id"],
                    "completed"
                )
            )

    # Create participant records

    for number in range(1, 21):
        seminar = db.execute(
            "SELECT id FROM seminars WHERE title = ?",
            (f"Demo Technology Seminar {number:02d}",)
        ).fetchone()

        db.execute(
            """
            INSERT OR IGNORE INTO participants
            (seminar_id, full_name, email,
             organization, attendance_status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                seminar["id"],
                f"Demo Participant {number:02d}",
                f"participant{number:02d}@example.com",
                "Demo Organization",
                "attended"
            )
        )

    db.commit()

    print("CertiFlow sample data created successfully.")

    # Display database record counts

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
