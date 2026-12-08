"""External QR Code API with offline fallback."""

from io import BytesIO

import requests
import qrcode

from PIL import Image


QR_API_URL = (
    "https://api.qrserver.com/v1/create-qr-code/"
)


def generate_qr(certificate_code, use_external=True):

    if use_external:

        try:

            response = requests.get(
                QR_API_URL,
                params={
                    "size": "300x300",
                    "data": certificate_code,
                    "format": "png",
                    "margin": 20
                },
                headers={
                    "User-Agent": "CertiFlow/1.0",
                    "Accept": "image/png"
                },
                timeout=(10, 15)
            )

            response.raise_for_status()

            if len(response.content) > 1024 * 1024:

                raise ValueError("QR image is too large.")

            with Image.open(
                BytesIO(response.content)
            ) as image:

                qr_image = image.convert("RGB")

            return qr_image, "goQR External API"

        except (
            requests.RequestException,
            OSError,
            ValueError
        ) as error:

            print(f"QR API unavailable: {error}")
            print("Using local QR generator.")

    # Offline fallback

    qr_image = qrcode.make(
        certificate_code
    ).get_image().convert("RGB")

    return qr_image, "Local QR Generator"
