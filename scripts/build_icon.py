"""Build a sharp multi-size .ico optimized for Windows taskbar."""

from __future__ import annotations

import struct
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "src" / "riot_login" / "assets"
SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def _draw_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = max(1, round(size * 0.06))
    radius = max(2, round(size * 0.22))
    draw.rounded_rectangle(
        (pad, pad, size - pad - 1, size - pad - 1),
        radius=radius,
        fill=(23, 23, 23, 255),
    )

    left = int(size * 0.34)
    right = int(size * 0.74)
    top = int(size * 0.24)
    bottom = int(size * 0.76)
    mid = size // 2
    draw.polygon(
        [(left, top), (right, mid), (left, bottom)],
        fill=(255, 255, 255, 255),
    )
    return img


def _png_bytes(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def write_ico(path: Path, images: list[Image.Image]) -> None:
    """Write an ICO with one PNG-compressed entry per size."""
    count = len(images)
    offset = 6 + (16 * count)
    entries: list[tuple[Image.Image, bytes, int]] = []
    for image in images:
        payload = _png_bytes(image)
        entries.append((image, payload, offset))
        offset += len(payload)

    with path.open("wb") as handle:
        handle.write(struct.pack("<HHH", 0, 1, count))
        for image, payload, data_offset in entries:
            width = 0 if image.width >= 256 else image.width
            height = 0 if image.height >= 256 else image.height
            handle.write(
                struct.pack(
                    "<BBBBHHII",
                    width,
                    height,
                    0,
                    0,
                    1,
                    32,
                    len(payload),
                    data_offset,
                )
            )
        for _image, payload, _data_offset in entries:
            handle.write(payload)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    frames = [_draw_icon(size) for size in SIZES]

    png_path = OUT_DIR / "icon.png"
    frames[-1].save(png_path)

    ico_path = OUT_DIR / "icon.ico"
    write_ico(ico_path, frames)
    print(f"wrote {png_path}")
    print(f"wrote {ico_path} ({ico_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
