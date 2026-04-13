from __future__ import annotations

import struct
import zlib
from pathlib import Path


def png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    length = struct.pack(">I", len(data))
    checksum = struct.pack(">I", zlib.crc32(chunk_type + data) & 0xFFFFFFFF)
    return length + chunk_type + data + checksum


def build_rgba_icon(size: int = 64) -> bytes:
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            red, green, blue, alpha = pixel_color(x, y, size)
            row.extend([red, green, blue, alpha])
        rows.append(bytes(row))

    image_data = zlib.compress(b"".join(rows), level=9)
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"".join(
        [
            b"\x89PNG\r\n\x1a\n",
            png_chunk(b"IHDR", ihdr),
            png_chunk(b"IDAT", image_data),
            png_chunk(b"IEND", b""),
        ]
    )


def pixel_color(x: int, y: int, size: int) -> tuple[int, int, int, int]:
    distance = ((x - size / 2) ** 2 + (y - size / 2) ** 2) ** 0.5
    if distance > 30:
        return 0, 0, 0, 0

    base_red = 15
    base_green = 76 + int((x / size) * 20)
    base_blue = 129 + int((y / size) * 40)
    if 8 <= x <= 56 and 8 <= y <= 56:
        red, green, blue, alpha = base_red, base_green, base_blue, 255
    else:
        red, green, blue, alpha = 7, 35, 59, 255

    if ((x - 32) ** 2) / 180 + ((y - 24) ** 2) / 120 <= 1.0:
        return 255, 255, 255, 255
    if 21 <= x <= 43 and 28 <= y <= 50:
        return 255, 255, 255, 255
    if 25 <= x <= 28 and 22 <= y <= 46:
        return 47, 127, 191, 255
    if 36 <= x <= 39 and 22 <= y <= 46:
        return 47, 127, 191, 255
    return red, green, blue, alpha


def build_ico(png_bytes: bytes, size: int = 64) -> bytes:
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack(
        "<BBBBHHII",
        0 if size >= 256 else size,
        0 if size >= 256 else size,
        0,
        0,
        1,
        32,
        len(png_bytes),
        6 + 16,
    )
    return header + entry + png_bytes


def main() -> None:
    assets_dir = Path(__file__).resolve().parent / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    icon_path = assets_dir / "radioral.ico"
    png_bytes = build_rgba_icon(64)
    icon_path.write_bytes(build_ico(png_bytes, 64))
    print(icon_path)


if __name__ == "__main__":
    main()