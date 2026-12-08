from functools import wraps
from secrets import token_hex

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    g,
    abort
)

from werkzeug.security import check_password_hash
from database.connection import get_db


auth_bp = Blueprint("auth", __name__)


# CSRF protection

def csrf_token():
    if "_csrf_token" not in session:
        session["_csrf_token"] = token_hex(32)

    return session["_csrf_token"]


def validate_csrf():
    expected = session.get("_csrf_token")
    submitted = request.form.get("csrf_token")

    if not expected or not submitted:
        abort(400)

    from secrets import compare_digest

    if not compare_digest(expected, submitted):
        abort(400)


# Load the current user

@auth_bp.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")

    if user_id is None:
        g.user = None
    else:
        g.user = get_db().execute(
            """
            SELECT id, full_name, email, role
            FROM users
            WHERE id = ? AND is_active = 1
            """,
            (user_id,)
        ).fetchone()

        if g.user is None:
            session.clear()


# Login route

@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if g.user is not None:
        return redirect(url_for("home"))

    if request.method == "POST":
        validate_csrf()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        if not email or not password:
            flash(
                "Please enter your email and password.",
                "error"
            )

            return render_template(
                "login.html",
                csrf_token=csrf_token()
            )

        user = get_db().execute(
            """
            SELECT * FROM users
            WHERE email = ? AND is_active = 1
            """,
            (email,)
        ).fetchone()

        if user is None or not check_password_hash(
            user["password_hash"], password
        ):
            flash(
                "Invalid email or password.",
                "error"
            )

        else:
            session.clear()

            session["user_id"] = user["id"]

            flash(
                f"Welcome, {user['full_name']}!",
                "success"
            )

            return redirect(url_for("home"))

    return render_template(
        "login.html",
        csrf_token=csrf_token()
    )


# Logout route

@auth_bp.post("/logout")
def logout():
    validate_csrf()
    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(url_for("auth.login"))


# Login protection

def login_required(view):

    @wraps(view)
    def wrapped_view(*args, **kwargs):

        if g.user is None:
            return redirect(url_for("auth.login"))

        return view(*args, **kwargs)

    return wrapped_view


# Role-based access control

def role_required(*allowed_roles):

    def decorator(view):

        @wraps(view)
        def wrapped_view(*args, **kwargs):

            if g.user is None:
                return redirect(url_for("auth.login"))

            if g.user["role"] not in allowed_roles:
                abort(403)

            return view(*args, **kwargs)

        return wrapped_view

    return decorator
