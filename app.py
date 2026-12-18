from flask import Flask, render_template, jsonify, g
from config import Config

from database.connection import init_app, get_db
from routes.seminars import seminars_bp
from routes.participants import participants_bp
from routes.certificates import certificates_bp
from routes.pipeline import pipeline_bp
from routes.email_delivery import email_bp
from routes.architecture import architecture_bp
from routes.comparison import comparison_bp
from routes.pwa import pwa_bp
from routes.users import users_bp
# CertiFlow CS-20 template extension
from certiflow_additions.routes import additions_bp

from routes.auth import (
    auth_bp,
    csrf_token,
    login_required
)


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(seminars_bp)
    app.register_blueprint(participants_bp)
    app.register_blueprint(certificates_bp)
    app.register_blueprint(pipeline_bp)
    app.register_blueprint(email_bp)
    app.register_blueprint(architecture_bp)
    app.register_blueprint(comparison_bp)
    app.register_blueprint(pwa_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(additions_bp)

    app.jinja_env.globals["get_csrf_token"] = csrf_token
    from database.seminar_names import SEMINAR_NAMES
    app.jinja_env.globals["seminar_presets"] = SEMINAR_NAMES

    @app.get("/")
    @login_required
    def home():
        return render_template("index.html")

    @app.get("/api/health")
    def health():
        return jsonify(
            status="ok",
            system="CertiFlow"
        )

    @app.get("/api/dashboard/stats")
    def dashboard_stats():

        if g.user is None:
            return jsonify(error="Authentication required"), 401

        db = get_db()

        role = g.user["role"]

        # Limit records according to user role
        if role == "admin":
            condition = "1 = 1"
            parameters = ()

        elif role == "organizer":
            condition = "s.organizer_id = ?"
            parameters = (g.user["id"],)

        else:
            condition = "p.email = ?"
            parameters = (g.user["email"],)

        participants = db.execute(
            f"""
            SELECT COUNT(*)
            FROM participants p
            JOIN seminars s ON s.id = p.seminar_id
            WHERE {condition}
            """,
            parameters
        ).fetchone()[0]

        certificates = db.execute(
            f"""
            SELECT COUNT(*)
            FROM certificates c
            JOIN participants p ON p.id = c.participant_id
            JOIN seminars s ON s.id = p.seminar_id
            WHERE {condition}
            AND c.status = 'generated'
            """,
            parameters
        ).fetchone()[0]

        emails_sent = db.execute(
            f"""
            SELECT COUNT(DISTINCT c.id)
            FROM certificates c
            JOIN participants p ON p.id = c.participant_id
            JOIN seminars s ON s.id = p.seminar_id
            JOIN email_logs e ON e.certificate_id = c.id
            WHERE {condition}
            AND c.status = 'generated'
            AND e.status = 'sent'
            """,
            parameters
        ).fetchone()[0]

        pending_delivery = certificates - emails_sent

        return jsonify(
            participants=participants,
            certificates=certificates,
            emails_sent=emails_sent,
            pending_delivery=pending_delivery,
            role=role
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(port=8002)
