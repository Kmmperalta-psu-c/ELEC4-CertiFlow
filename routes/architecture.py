"""CertiFlow system architecture and technical documentation."""

from flask import Blueprint, render_template


architecture_bp = Blueprint(
    "architecture",
    __name__
)


@architecture_bp.get("/architecture")
def architecture_page():

    components = [

        {
            "name": "Frontend Interface",
            "technology": "HTML, CSS, JavaScript and Jinja2",
            "description": (
                "Provides responsive dashboards, forms, "
                "page-based navigation, certificate management and user interaction."
            ),
            "status": "Live"
        },

        {
            "name": "Backend Application",
            "technology": "Python and Flask",
            "description": (
                "Handles application logic, authentication, "
                "REST API requests and role-based permissions."
            ),
            "status": "Live"
        },

        {
            "name": "Database",
            "technology": "SQLite",
            "description": (
                "Stores users, seminars, participants, "
                "certificates, email logs and pipeline history."
            ),
            "status": "Live"
        },

        {
            "name": "Data Processing Pipeline",
            "technology": "Python CSV and modular processing",
            "description": (
                "Acquires, validates, cleans, processes, "
                "stores and serves participant records."
            ),
            "status": "Live"
        },

        {
            "name": "Certificate Generation",
            "technology": "ReportLab and Pillow",
            "description": (
                "Generates personalized PDF certificates "
                "with unique certificate identifiers."
            ),
            "status": "Live"
        },

        {
            "name": "External QR API",
            "technology": "goQR API and Requests",
            "description": (
                "Generates certificate QR codes with "
                "a local QR generator as fallback."
            ),
            "status": "Live"
        },

        {
            "name": "Email Automation",
            "technology": "Python Email and SMTP",
            "description": (
                "Creates personalized emails with PDF "
                "attachments and records delivery attempts."
            ),
            "status": "Simulated"
        },

        {
            "name": "Automated Testing",
            "technology": "Python unittest",
            "description": (
                "Tests authentication, database operations, "
                "REST APIs, pipeline, email, PWA and user management."
            ),
            "status": "Live"
        },

        {
            "name": "User Management",
            "technology": "Flask REST API, SQLite and JavaScript",
            "description": "Admin-only account creation, password hashing and activation controls.",
            "status": "Live"
        },
        {
            "name": "Progressive Web App",
            "technology": "Web Manifest and Service Worker",
            "description": "Installable interface and public offline fallback; protected records require connectivity.",
            "status": "Live"
        },
        {
            "name": "Live SMTP Delivery",
            "technology": "SMTP with TLS",
            "description": "Configured capability; real delivery is not verified. Preview mode is used for demonstrations.",
            "status": "Inactive"
        },
        {
            "name": "Cloud Deployment",
            "technology": "Render and Gunicorn",
            "description": (
                "Provides the planned online hosting "
                "environment for the Flask application."
            ),
            "status": "Planned"
        }

    ]

    return render_template(
        "architecture.html",
        components=components
    )
