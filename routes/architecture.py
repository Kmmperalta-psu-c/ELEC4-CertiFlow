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
                "certificate management and user interaction."
            ),
            "status": "Implemented"
        },

        {
            "name": "Backend Application",
            "technology": "Python and Flask",
            "description": (
                "Handles application logic, authentication, "
                "REST API requests and role-based permissions."
            ),
            "status": "Implemented"
        },

        {
            "name": "Database",
            "technology": "SQLite",
            "description": (
                "Stores users, seminars, participants, "
                "certificates, email logs and pipeline history."
            ),
            "status": "Implemented"
        },

        {
            "name": "Data Processing Pipeline",
            "technology": "Python CSV and modular processing",
            "description": (
                "Acquires, validates, cleans, processes, "
                "stores and serves participant records."
            ),
            "status": "Implemented"
        },

        {
            "name": "Certificate Generation",
            "technology": "ReportLab and Pillow",
            "description": (
                "Generates personalized PDF certificates "
                "with unique certificate identifiers."
            ),
            "status": "Implemented"
        },

        {
            "name": "External QR API",
            "technology": "goQR API and Requests",
            "description": (
                "Generates certificate QR codes with "
                "a local QR generator as fallback."
            ),
            "status": "Implemented"
        },

        {
            "name": "Email Automation",
            "technology": "Python Email and SMTP",
            "description": (
                "Creates personalized emails with PDF "
                "attachments and records delivery attempts."
            ),
            "status": "Preview verified; live SMTP unverified"
        },

        {
            "name": "Automated Testing",
            "technology": "Python unittest",
            "description": (
                "Tests authentication, database operations, "
                "REST APIs, pipeline and email automation."
            ),
            "status": "Implemented"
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
