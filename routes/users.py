"""Admin-only user account management for CertiFlow."""

import re
import sqlite3

from secrets import compare_digest

from flask import (
    Blueprint,
    jsonify,
    request,
    session,
    g
)

from werkzeug.security import generate_password_hash

from database.connection import get_db


users_bp = Blueprint(
    "users",
    __name__,
    url_prefix="/api/users"
)


EMAIL_PATTERN = re.compile(
    r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
)


# Security and access control

@users_bp.before_request
def protect_user_management():

    if g.user is None:
        return jsonify(
            error="Authentication required."
        ), 401

    if g.user["role"] != "admin":
        return jsonify(
            error="Administrator access required."
        ), 403

    if request.method in ("POST", "PUT", "PATCH", "DELETE"):

        expected = session.get("_csrf_token", "")

        submitted = request.headers.get(
            "X-CSRF-Token", ""
        )

        if (
            not expected
            or not submitted
            or not compare_digest(expected, submitted)
        ):
            return jsonify(
                error="Invalid security token."
            ), 400


@users_bp.after_request
def prevent_user_data_caching(response):

    response.headers["Cache-Control"] = "no-store"

    return response


# List existing user accounts

@users_bp.get("")
def list_users():

    db = get_db()

    users = db.execute(
        """
        SELECT
            id,
            full_name,
            email,
            role,
            is_active,
            created_at
        FROM users
        ORDER BY created_at DESC, id DESC
        """
    ).fetchall()

    return jsonify(
        users=[dict(user) for user in users]
    )


# Create a new user account

@users_bp.post("")
def create_user():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(
            error="Invalid request data."
        ), 400

    full_name = data.get("full_name", "")
    email = data.get("email", "")
    password = data.get("password", "")
    role = data.get("role", "")

    if not all(
        isinstance(value, str)
        for value in (
            full_name,
            email,
            password,
            role
        )
    ):
        return jsonify(
            error="Invalid field values."
        ), 400

    full_name = " ".join(full_name.split())
    email = email.strip().lower()
    role = role.strip().lower()

    if not full_name or len(full_name) > 150:
        return jsonify(
            error="Enter a valid full name."
        ), 400

    if (
        len(email) > 254
        or not EMAIL_PATTERN.fullmatch(email)
    ):
        return jsonify(
            error="Enter a valid email address."
        ), 400

    if role not in ("organizer", "participant"):
        return jsonify(
            error="Select Organizer or Participant."
        ), 400

    if not 8 <= len(password) <= 128:
        return jsonify(
            error="Password must contain 8 to 128 characters."
        ), 400

    if not (
        any(char.isupper() for char in password)
        and any(char.islower() for char in password)
        and any(char.isdigit() for char in password)
        and any(
            not char.isalnum() and not char.isspace()
            for char in password
        )
    ):
        return jsonify(
            error=(
                "Password must include uppercase, "
                "lowercase, number and special character."
            )
        ), 400

    db = get_db()

    existing = db.execute(
        "SELECT id FROM users WHERE email = ?",
        (email,)
    ).fetchone()

    if existing:
        return jsonify(
            error="Email already exists."
        ), 409

    try:

        cursor = db.execute(
            """
            INSERT INTO users (
                full_name,
                email,
                password_hash,
                role,
                is_active
            )
            VALUES (?, ?, ?, ?, 1)
            """,
            (
                full_name,
                email,
                generate_password_hash(password),
                role
            )
        )

        db.commit()

    except sqlite3.IntegrityError:

        db.rollback()

        return jsonify(
            error="Unable to create account. Email may already exist."
        ), 409

    return jsonify(
        message="User account created successfully.",
        user={
            "id": cursor.lastrowid,
            "full_name": full_name,
            "email": email,
            "role": role,
            "is_active": 1
        }
    ), 201


# Activate or deactivate an existing account

@users_bp.patch("/<int:user_id>/status")
def update_user_status(user_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(
            error="Invalid request data."
        ), 400

    is_active = data.get("is_active")

    if type(is_active) is not bool:
        return jsonify(
            error="Account status must be true or false."
        ), 400

    db = get_db()

    user = db.execute(
        """
        SELECT id, role, is_active
        FROM users
        WHERE id = ?
        """,
        (user_id,)
    ).fetchone()

    if user is None:
        return jsonify(
            error="User account not found."
        ), 404

    if user["id"] == g.user["id"]:
        return jsonify(
            error="You cannot change your own account status."
        ), 403

    if user["role"] == "admin":
        return jsonify(
            error="Administrator accounts are protected."
        ), 403

    db.execute(
        """
        UPDATE users
        SET is_active = ?
        WHERE id = ?
        """,
        (int(is_active), user_id)
    )

    db.commit()

    return jsonify(
        message=(
            "Account activated successfully."
            if is_active
            else "Account deactivated successfully."
        ),
        user_id=user_id,
        is_active=int(is_active)
    )
