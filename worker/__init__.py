"""Bros single-slot, outbound-only worker for Python 3.11+ on macOS/Linux."""

from pathlib import Path

VERSION = (Path(__file__).resolve().parents[1] / "VERSION").read_text(encoding="ascii").strip()
