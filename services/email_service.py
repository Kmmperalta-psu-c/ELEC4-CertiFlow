"""Personalized certificate email and mail-merge service."""

import smtplib
import ssl

from email.message import EmailMessage
from pathlib import Path
from uuid import uuid4


class EmailDeliveryError(Exception):
    """Raised when certificate email delivery fails."""


def create_certificate_email(
    participant,
    seminar,
    certificate,
    sender
):

    """Create a personalized email with a PDF attachment."""

    pdf_path = Path(certificate["file_path"])

    if not pdf_path.is_file():

        raise EmailDeliveryError(
            "Certificate PDF file not found."
        )

    message = EmailMessage()

    message["Subject"] = (
        f"Certificate of Participation - {seminar['title']}"
    )

    message["From"] = sender
    message["To"] = participant["email"]

    body = (
        f"Dear {participant['name']},\n\n"
        f"Thank you for participating in "
        f"{seminar['title']}.\n\n"
        f"Your personalized Certificate of Participation "
        f"is attached to this email.\n\n"
        f"Certificate ID: "
        f"{certificate['certificate_code']}\n\n"
        f"You may verify your certificate using "
        f"the CertiFlow verification feature.\n\n"
        f"Best regards,\n"
        f"CertiFlow\n"
        f"Certificate Generation and Mail-Merge Automation"
    )

    message.set_content(body)

    message.add_attachment(
        pdf_path.read_bytes(),
        maintype="application",
        subtype="pdf",
        filename=certificate["certificate_code"] + ".pdf"
    )

    return message


def deliver_email(message, config):

    """Deliver an email or save a local preview."""

    mode = config.get("MAIL_MODE", "preview").lower()

    if mode == "preview":

        preview_dir = Path(config["MAIL_PREVIEW_DIR"])

        preview_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        preview_path = preview_dir / (
            uuid4().hex + ".eml"
        )

        preview_path.write_bytes(
            message.as_bytes()
        )

        return {
            "status": "pending",
            "mode": "preview",
            "preview_file": str(preview_path),
            "message": (
                "Email preview created. "
                "No actual email was sent."
            )
        }

    if mode == "brevo":
        from certiflow_additions.live_mail import send_brevo, LiveMailError
        try:
            return send_brevo(message, config)
        except LiveMailError as exc:
            raise EmailDeliveryError(str(exc)) from exc

    if mode != "smtp":

        raise EmailDeliveryError(
            "Invalid email delivery mode."
        )

    username = config.get("MAIL_USERNAME", "")
    password = config.get("MAIL_PASSWORD", "")

    if not username or not password:

        raise EmailDeliveryError(
            "Email credentials are not configured."
        )

    recipients = message.get_all("To", [])

    if any(
        address.strip().lower().endswith("@example.com")
        for address in recipients
    ):

        raise EmailDeliveryError(
            "Actual delivery to fictional demo addresses "
            "is disabled."
        )

    try:

        with smtplib.SMTP(
            config["MAIL_SERVER"],
            config["MAIL_PORT"],
            timeout=config.get("MAIL_TIMEOUT", 15)
        ) as server:

            server.ehlo()

            if not config.get("MAIL_USE_TLS", True):

                raise EmailDeliveryError(
                    "Secure SMTP connection is required."
                )

            server.starttls(
                context=ssl.create_default_context()
            )

            server.ehlo()

            server.login(username, password)

            refused = server.send_message(message)

            if refused:

                raise EmailDeliveryError(
                    "Recipient was refused by the mail server."
                )

        return {
            "status": "sent",
            "mode": "smtp",
            "message": "Email accepted by the mail server."
        }

    except (smtplib.SMTPException, OSError) as error:

        raise EmailDeliveryError(
            "Unable to deliver certificate email."
        ) from error
