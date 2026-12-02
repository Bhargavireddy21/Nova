"""Generate Nova's app icons (desktop app, browser tab, Chrome extension) without any image library.

    python scripts/make_app_icons.py

Writes app/static/app/*.png (installed desktop app) and extension/icons/*.png.
"""
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def inside_round(x, y, x0, y0, x1, y1, r):
    if x < x0 or x > x1 or y < y0 or y > y1:
        return False
    cx = min(max(x, x0 + r), x1 - r)
    cy = min(max(y, y0 + r), y1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def png(size: int, path: Path, full_bleed: bool = False) -> None:
    """Blue rounded square with a white briefcase. full_bleed fills the whole square and shrinks the briefcase into
    the centre "safe zone", for maskable / Apple icons that the OS crops into its own shape."""
    s_ = 4 if size <= 256 else 2  # supersampling
    n = size * s_
    scale = 0.78 if full_bleed else 1.0
    rows = []
    for py in range(size):
        row = bytearray([0])
        for px in range(size):
            acc = [0, 0, 0, 0]
            for sy in range(s_):
                for sx in range(s_):
                    x = (px * s_ + sx + .5) / n
                    y = (py * s_ + sy + .5) / n
                    if not full_bleed and not inside_round(x, y, 0, 0, 1, 1, .22):
                        continue
                    t = (x + y) / 2
                    col = (int(59 + (29 - 59) * t), int(130 + (78 - 130) * t), int(246 + (216 - 246) * t))
                    bx = (x - .5) / scale + .5  # briefcase coordinates, shrunk toward the centre
                    by = (y - .5) / scale + .5
                    body = inside_round(bx, by, .2, .34, .8, .78, .07)
                    handle = inside_round(bx, by, .38, .22, .62, .38, .05) and not inside_round(bx, by, .44, .28, .56, .40, .02)
                    stripe = .5 <= by <= .55 and .2 <= bx <= .8
                    if (body and not stripe) or handle:
                        col = (255, 255, 255)
                    acc[0] += col[0]
                    acc[1] += col[1]
                    acc[2] += col[2]
                    acc[3] += 255
            k = s_ * s_
            row += bytes([acc[0] // k if acc[3] else 0, acc[1] // k if acc[3] else 0,
                          acc[2] // k if acc[3] else 0, acc[3] // k])
        rows.append(bytes(row))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    print("wrote", path.relative_to(ROOT))


if __name__ == "__main__":
    app = ROOT / "app" / "static" / "app"
    png(32, app / "favicon-32.png")
    png(192, app / "icon-192.png")
    png(512, app / "icon-512.png")
    png(512, app / "icon-maskable-512.png", full_bleed=True)
    png(180, app / "apple-touch-icon.png", full_bleed=True)
    for s in (16, 48, 128):
        png(s, ROOT / "extension" / "icons" / f"icon{s}.png")
