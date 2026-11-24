"""Rasterize the simple vector mark into multi-size Windows and Tk icons."""

from pathlib import Path
from PIL import Image, ImageDraw


def main():
    assets = Path(__file__).resolve().parents[1] / "assets"
    assets.mkdir(exist_ok=True)
    scale = 16
    image = Image.new("RGBA", (96 * scale, 96 * scale))
    draw = ImageDraw.Draw(image)

    def rect(box, radius, fill):
        draw.rounded_rectangle(tuple(int(v * scale) for v in box), radius=radius * scale, fill=fill)

    def stroke(points, color, width=5):
        pixels = [(int(x * scale), int(y * scale)) for x, y in points]
        draw.line(pixels, fill=color, width=width * scale, joint="curve")
        r = width * scale / 2
        for x, y in pixels:
            draw.ellipse((int(x - r), int(y - r), int(x + r), int(y + r)), fill=color)

    rect((2, 2, 94, 94), 23, "#635bdf")
    rect((35, 17, 78, 75), 9, "#aaa4ff")
    rect((19, 27, 65, 85), 9, "#ffffff")
    stroke([(36, 44), (28, 52), (36, 60)], "#635bdf")
    stroke([(48, 44), (56, 52), (48, 60)], "#635bdf")
    stroke([(30, 71), (54, 71)], "#aaa4ff")
    icon = image.resize((256, 256), Image.Resampling.LANCZOS)
    icon.save(assets / "app.png")
    icon.save(assets / "app.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(f"Created app icons in {assets}")


if __name__ == "__main__":
    main()
