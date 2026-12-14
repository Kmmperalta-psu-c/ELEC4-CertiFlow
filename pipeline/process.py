from abc import ABC, abstractmethod
from datetime import date
from pathlib import Path
from uuid import uuid4

from pipeline.qr_service import generate_qr

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth


# Certificate color palette

NAVY = HexColor("#142A36")
TEAL = HexColor("#416F73")
GOLD = HexColor("#C5A36A")
DARK_GOLD = HexColor("#A17A32")
LIGHT_GOLD = HexColor("#E8CF8C")
CREAM = HexColor("#FFFCF5")
MUTED = HexColor("#647580")
WHITE = HexColor("#FFFFFF")


# Abstract certificate generator

class CertificateGenerator(ABC):

    @abstractmethod
    def generate(self, participant, seminar, output_dir):

        pass


# PDF certificate generator

class PDFCertificateGenerator(CertificateGenerator):

    def draw_polygon(self, pdf, points, color):

        pdf.setFillColor(color)

        path = pdf.beginPath()

        path.moveTo(points[0][0], points[0][1])

        for x, y in points[1:]:

            path.lineTo(x, y)

        path.close()

        pdf.drawPath(path, fill=1, stroke=0)

    def draw_corner(self, pdf, x, y, sx, sy):

        pdf.saveState()

        pdf.translate(x, y)
        pdf.scale(sx, sy)

        pdf.setStrokeColor(GOLD)
        pdf.setLineWidth(1.5)

        pdf.line(0, 0, 60, 0)
        pdf.line(0, 0, 0, 60)

        pdf.setLineWidth(0.7)

        pdf.line(8, 8, 42, 8)
        pdf.line(8, 8, 8, 42)

        pdf.arc(
            12,
            12,
            38,
            38,
            180,
            90
        )

        pdf.setFillColor(GOLD)

        pdf.circle(
            15,
            15,
            2.5,
            fill=1,
            stroke=0
        )

        pdf.restoreState()

    def centered_text(
        self,
        pdf,
        text,
        x,
        y,
        font,
        size,
        color,
        max_width=680
    ):

        text = str(text)

        while (
            stringWidth(text, font, size) > max_width
            and size > 5
        ):

            size -= 0.5

        pdf.setFillColor(color)
        pdf.setFont(font, size)

        pdf.drawCentredString(
            x,
            y,
            text
        )

    def spaced_text(
        self,
        pdf,
        text,
        x,
        y,
        font,
        size,
        color,
        spacing=2
    ):

        text = str(text)

        text_width = stringWidth(
            text,
            font,
            size
        )

        text_width += max(
            0,
            len(text) - 1
        ) * spacing

        text_object = pdf.beginText()

        text_object.setTextOrigin(
            x - text_width / 2,
            y
        )

        text_object.setFont(font, size)
        text_object.setCharSpace(spacing)
        text_object.setFillColor(color)

        text_object.textOut(text)

        pdf.drawText(text_object)

    def compact_text(
        self,
        pdf,
        text,
        x,
        y,
        font,
        size,
        color,
        max_width
    ):

        text = str(text)

        while (
            stringWidth(text, font, size) > max_width
            and size > 3
        ):

            size -= 0.1

        pdf.saveState()

        text_width = stringWidth(
            text,
            font,
            size
        )

        text_object = pdf.beginText()

        text_object.setTextOrigin(
            x - text_width / 2,
            y
        )

        text_object.setFont(font, size)
        text_object.setCharSpace(0)
        text_object.setFillColor(color)

        text_object.textOut(text)

        pdf.drawText(text_object)

        pdf.restoreState()

    def generate(
        self,
        participant,
        seminar,
        output_dir,
        certificate_code=None
    ):

        # CertiFlow CS-20 template extension
        if seminar.get("_certiflow_design_id"):
            from certiflow_additions.designs import generate_designed
            return generate_designed(seminar["_certiflow_design_id"], participant, seminar, output_dir, certificate_code)

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        if certificate_code is None:
            certificate_code = "CF-" + uuid4().hex.upper()

        file_path = output_dir / (
            certificate_code + ".pdf"
        )

        width, height = landscape(A4)

        center = width / 2

        pdf = canvas.Canvas(
            str(file_path),
            pagesize=landscape(A4)
        )

        pdf.setTitle(
            "CertiFlow Certificate of Participation"
        )

        pdf.setAuthor("CertiFlow")

        # Cream background

        pdf.setFillColor(CREAM)

        pdf.rect(
            0,
            0,
            width,
            height,
            fill=1,
            stroke=0
        )

        # Upper-left navy decoration

        self.draw_polygon(
            pdf,
            [
                (0, height),
                (270, height),
                (0, height - 220)
            ],
            NAVY
        )

        self.draw_polygon(
            pdf,
            [
                (0, height - 220),
                (270, height),
                (285, height),
                (0, height - 235)
            ],
            GOLD
        )

        # Lower-right navy decoration

        self.draw_polygon(
            pdf,
            [
                (width, 0),
                (width - 270, 0),
                (width, 220)
            ],
            NAVY
        )

        self.draw_polygon(
            pdf,
            [
                (width, 220),
                (width - 270, 0),
                (width - 285, 0),
                (width, 235)
            ],
            GOLD
        )

        # Double gold border

        pdf.setStrokeColor(GOLD)
        pdf.setLineWidth(1.5)

        pdf.rect(
            23,
            23,
            width - 46,
            height - 46,
            fill=0,
            stroke=1
        )

        pdf.setLineWidth(0.7)

        pdf.rect(
            31,
            31,
            width - 62,
            height - 62,
            fill=0,
            stroke=1
        )

        # Decorative corners

        self.draw_corner(
            pdf,
            43,
            43,
            1,
            1
        )

        self.draw_corner(
            pdf,
            width - 43,
            43,
            -1,
            1
        )

        self.draw_corner(
            pdf,
            43,
            height - 43,
            1,
            -1
        )

        self.draw_corner(
            pdf,
            width - 43,
            height - 43,
            -1,
            -1
        )

        # CertiFlow emblem

        pdf.setFillColor(NAVY)
        pdf.setStrokeColor(GOLD)
        pdf.setLineWidth(1.5)

        pdf.circle(
            center,
            height - 75,
            24,
            fill=1,
            stroke=1
        )

        self.centered_text(
            pdf,
            "C",
            center,
            height - 85,
            "Times-Bold",
            29,
            GOLD
        )

        # CertiFlow brand

        self.spaced_text(
            pdf,
            "CERTIFLOW",
            center,
            height - 120,
            "Helvetica-Bold",
            13,
            DARK_GOLD,
            spacing=5
        )

        # Certificate heading

        self.spaced_text(
            pdf,
            "CERTIFICATE",
            center,
            height - 178,
            "Times-Bold",
            49,
            NAVY,
            spacing=3
        )

        self.spaced_text(
            pdf,
            "OF PARTICIPATION",
            center,
            height - 206,
            "Helvetica",
            16,
            NAVY,
            spacing=5
        )

        # Decorative divider

        pdf.setStrokeColor(GOLD)
        pdf.setLineWidth(1)

        pdf.line(
            center - 140,
            height - 223,
            center - 10,
            height - 223
        )

        pdf.line(
            center + 10,
            height - 223,
            center + 140,
            height - 223
        )

        self.draw_polygon(
            pdf,
            [
                (center, height - 218),
                (center + 5, height - 223),
                (center, height - 228),
                (center - 5, height - 223)
            ],
            GOLD
        )

        # Presentation statement

        self.spaced_text(
            pdf,
            "THIS CERTIFICATE IS PROUDLY PRESENTED TO",
            center,
            height - 257,
            "Helvetica",
            11,
            MUTED,
            spacing=1.5
        )

        # Participant full name

        participant_name = participant["name"]

        self.centered_text(
            pdf,
            participant_name,
            center,
            height - 312,
            "Times-BoldItalic",
            39,
            NAVY,
            max_width=660
        )

        # Name underline

        pdf.setStrokeColor(GOLD)
        pdf.setLineWidth(1)

        pdf.line(
            175,
            height - 330,
            width - 175,
            height - 330
        )

        # Participation statement

        self.centered_text(
            pdf,
            "For participating in",
            center,
            height - 364,
            "Times-Italic",
            16,
            MUTED
        )

        # Seminar title

        self.centered_text(
            pdf,
            seminar["title"],
            center,
            height - 396,
            "Times-Bold",
            25,
            NAVY,
            max_width=650
        )

        # Seminar date

        seminar_date = seminar.get(
            "seminar_date",
            ""
        )

        try:

            formatted_date = date.fromisoformat(
                str(seminar_date)
            ).strftime("%B %d, %Y")

        except ValueError:

            formatted_date = str(seminar_date)

        self.centered_text(
            pdf,
            formatted_date,
            center,
            height - 424,
            "Helvetica",
            13,
            MUTED
        )

        # QR code positioning

        qr_center_x = 118

        qr_box_y = 78

        qr_box_size = 82

        qr_center_y = (
            qr_box_y + qr_box_size / 2
        )

        qr_box_x = (
            qr_center_x - qr_box_size / 2
        )

        # Generate QR code

        qr_image, qr_source = generate_qr(certificate_code)

        # QR background

        pdf.setFillColor(WHITE)
        pdf.setStrokeColor(GOLD)
        pdf.setLineWidth(0.8)

        pdf.rect(
            qr_box_x,
            qr_box_y,
            qr_box_size,
            qr_box_size,
            fill=1,
            stroke=1
        )

        pdf.drawImage(
            ImageReader(qr_image),
            qr_box_x + 5,
            qr_box_y + 5,
            width=72,
            height=72
        )

        # Certificate ID label

        self.compact_text(
            pdf,
            "CERTIFICATE ID",
            qr_center_x,
            66,
            "Helvetica-Bold",
            7.2,
            NAVY,
            max_width=72
        )

        # Split long certificate ID

        self.compact_text(
            pdf,
            certificate_code[:19],
            qr_center_x,
            56,
            "Helvetica",
            5.6,
            MUTED,
            max_width=72
        )

        self.compact_text(
            pdf,
            certificate_code[19:],
            qr_center_x,
            48,
            "Helvetica",
            5.6,
            MUTED,
            max_width=72
        )

        from certiflow_additions.signatures import draw_signature
        draw_signature(pdf, seminar.get("_cf_signature"), center, 104, 180, 36)

        # Signature line

        pdf.setStrokeColor(NAVY)
        pdf.setLineWidth(1)

        pdf.line(
            center - 110,
            101,
            center + 110,
            101
        )

        # Seminar Coordinator name
        # Retrieved from the organizer database record

        organizer_name = seminar.get(
            "organizer_name",
            "Seminar Organizer"
        )

        self.compact_text(
            pdf,
            organizer_name,
            center,
            82,
            "Helvetica-Bold",
            13,
            NAVY,
            max_width=250
        )

        # Corrected coordinator designation

        self.compact_text(
            pdf,
            "Seminar Coordinator",
            center,
            66,
            "Helvetica",
            10,
            MUTED,
            max_width=220
        )

        # Gold seal

        seal_x = width - 118

        seal_y = qr_center_y

        pdf.setFillColor(DARK_GOLD)
        pdf.setStrokeColor(GOLD)
        pdf.setLineWidth(1)

        pdf.circle(
            seal_x,
            seal_y,
            39,
            fill=1,
            stroke=1
        )

        pdf.setFillColor(LIGHT_GOLD)

        pdf.circle(
            seal_x,
            seal_y,
            35,
            fill=1,
            stroke=0
        )

        pdf.setFillColor(GOLD)
        pdf.setStrokeColor(DARK_GOLD)
        pdf.setLineWidth(0.8)

        pdf.circle(
            seal_x,
            seal_y,
            29,
            fill=1,
            stroke=1
        )

        # Gold seal text

        self.compact_text(
            pdf,
            "CERTIFLOW",
            seal_x,
            seal_y + 4,
            "Helvetica-Bold",
            7.4,
            NAVY,
            max_width=46
        )

        self.compact_text(
            pdf,
            "PARTICIPATION",
            seal_x,
            seal_y - 8,
            "Helvetica-Bold",
            5.5,
            NAVY,
            max_width=46
        )

        # Footer

        self.spaced_text(
            pdf,
            "SAMPLE - FOR ACADEMIC DEMONSTRATION ONLY",
            center,
            39,
            "Helvetica",
            7,
            MUTED,
            spacing=1.2
        )

        # Save certificate

        pdf.showPage()

        pdf.save()

        return {
            "certificate_code": certificate_code,
            "file_path": str(file_path),
            "name": participant["name"],
            "email": participant["email"]
        }


# Batch certificate generation

def process_participants(
    participants,
    seminar,
    output_dir,
    generator=None
):

    if generator is None:

        generator = PDFCertificateGenerator()

    certificates = []

    for participant in participants:

        certificate = generator.generate(
            participant,
            seminar,
            output_dir
        )

        certificates.append(certificate)

    return certificates

