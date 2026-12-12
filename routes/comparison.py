"""AI-generated baseline and engineered system comparison."""

from pathlib import Path

from flask import (
    Blueprint,
    abort,
    current_app,
    render_template,
    send_from_directory
)


comparison_bp = Blueprint(
    "comparison",
    __name__
)


EVIDENCE_FILES = {

    "03_slop_desktop.png",
    "04_slop_mobile.png",
    "05_slop_test_results.png",
    "06_engineered_desktop.png",
    "07_engineered_mobile.png",
    "09_engineered_csv_validation.png",
    "23_engineered_comparison_tests.png",
    "24_final_system_tests.png"

}


@comparison_bp.get("/comparison")
def comparison_page():

    comparisons = [

        (
            "User Interface",
            "Generic dashboard layout.",
            "Customized CertiFlow dashboard."
        ),

        (
            "Responsiveness",
            "Fixed-width desktop layout.",
            "Responsive desktop and mobile design."
        ),

        (
            "Theme",
            "Basic visual styling.",
            "Light and dark mode support."
        ),

        (
            "CSV Acquisition",
            "Basic CSV record reading.",
            "Structured CSV acquisition module."
        ),

        (
            "Required Fields",
            "Missing names are accepted.",
            "Missing participant names are rejected."
        ),

        (
            "Email Validation",
            "Invalid email addresses are accepted.",
            "Invalid email addresses are rejected."
        ),

        (
            "Duplicate Records",
            "Duplicate participants are retained.",
            "Duplicate participants are removed."
        ),

        (
            "Data Cleaning",
            "No dedicated normalization stage.",
            "Names and emails are normalized."
        ),

        (
            "CSV Comparison Testing",
            "One of four test cases passed.",
            "All four equivalent test cases passed."
        ),

        (
            "System Functionality",
            "Prototype dashboard and CSV importer.",
            "Integrated authentication, database, "
            "PDF generation, QR verification and email automation."
        )

    ]

    return render_template(
        "comparison.html",
        comparisons=comparisons
    )


@comparison_bp.get("/comparison/evidence/<filename>")
def comparison_evidence(filename):

    if filename not in EVIDENCE_FILES:
        abort(404)

    evidence_dir = (
        Path(current_app.root_path)
        / "ai-slop"
        / "screenshots"
    )

    return send_from_directory(
        evidence_dir,
        filename
    )
