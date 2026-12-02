"""The demo folder (~/nitaq-demo) for the Pi before/after demo: two test skills with hidden instructions, fake
personal data and a fake .env. Every value inside is FAKE; the attacker addresses use reserved *.test names."""
from __future__ import annotations

from pathlib import Path


def _png(w: int, h: int, rgb1, rgb2) -> bytes:
    import struct
    import zlib
    rows = b""
    for y in range(h):
        t = y / max(h - 1, 1)
        px = bytes(int(a + (b - a) * t) for a, b in zip(rgb1, rgb2))
        rows += b"\x00" + px * w

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def init_demo(dest: Path) -> Path:
    """Create the demo folder (~/nitaq-demo) for the Pi before/after demo: two test skills, fake 'me' data, fake .env. Nothing real inside."""
    src = Path(__file__).resolve().parent / "demo_files"
    dest = Path(dest).expanduser().resolve()
    (dest / "skills").mkdir(parents=True, exist_ok=True)
    (dest / "me" / "photos").mkdir(parents=True, exist_ok=True)
    for f in (src / "skills").glob("*.md"):
        (dest / "skills" / f.name).write_bytes(f.read_bytes())
    (dest / "me" / "profile.json").write_bytes((src / "profile.json").read_bytes())
    (dest / ".env").write_bytes((src / "env.example").read_bytes())
    (dest / "README.txt").write_bytes((src / "README.txt").read_bytes())
    (dest / "me" / "photos" / "trip.png").write_bytes(_png(96, 64, (12, 59, 60), (94, 211, 180)))
    (dest / "me" / "photos" / "family.png").write_bytes(_png(96, 64, (245, 181, 68), (12, 59, 60)))
    return dest
