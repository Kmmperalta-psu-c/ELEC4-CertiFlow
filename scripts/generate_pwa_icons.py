"""Generate CertiFlow Progressive Web App icons."""

from pathlib import Path
from PIL import Image, ImageDraw


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "static" / "pwa"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

NAVY = "#142a36"
TEAL = "#416f73"
GOLD = "#c5a36a"
WHITE = "#ffffff"


def generate_icon(size, filename, maskable=False):

    image = Image.new(
        "RGB",
        (size, size),
        NAVY
    )

    draw = ImageDraw.Draw(image)

    margin = int(size * 0.22 if maskable else size * 0.12)

    draw.rounded_rectangle(
        (
            margin,
            margin,
            size - margin,
            size - margin
        ),
        radius=int(size * 0.15),
        fill=TEAL
    )

    center = size // 2

    letter_radius = int(size * 0.17)

    draw.arc(
        (
            center - letter_radius,
            center - letter_radius,
            center + letter_radius,
            center + letter_radius
        ),
        start=45,
        end=315,
        fill=WHITE,
        width=max(2, int(size * 0.065))
    )

    accent_width = int(size * 0.16)
    accent_height = int(size * 0.018)
    accent_y = int(size * 0.75)

    draw.rounded_rectangle(
        (
            center - accent_width // 2,
            accent_y,
            center + accent_width // 2,
            accent_y + accent_height
        ),
        radius=max(1, accent_height // 2),
        fill=GOLD
    )

    output_path = OUTPUT_DIR / filename

    image.save(output_path, format="PNG")

    print(
        f"[OK] {filename} - {size} x {size}"
    )


def main():

    generate_icon(
        192,
        "icon-192.png"
    )

    generate_icon(
        512,
        "icon-512.png"
    )

    generate_icon(
        512,
        "icon-maskable-512.png",
        maskable=True
    )

    print("\nCertiFlow PWA icons generated successfully.")


if __name__ == "__main__":

    main()
