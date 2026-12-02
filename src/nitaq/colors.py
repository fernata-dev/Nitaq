"""Terminal colours for Nitaq's command-line output (plain ANSI; off when not a terminal or NO_COLOR is set)."""
from __future__ import annotations

import os
import sys

_ON = True


def init_color(enabled: bool | None = None) -> None:
    global _ON
    if os.name == "nt":
        os.system("")                     # turns on ANSI escape handling in the Windows console
    if enabled is None:
        enabled = sys.stdout.isatty() and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"
    _ON = bool(enabled)


def c(text: str, *styles: str) -> str:
    if not _ON:
        return text
    codes = {"bold": "1", "dim": "2", "red": "31", "green": "32", "yellow": "33", "blue": "34", "magenta": "35",
             "cyan": "36", "grey": "90", "teal": "38;5;79", "gold": "38;5;215", "bred": "1;31", "bgreen": "1;32",
             "byellow": "1;33", "bteal": "1;38;5;79", "onred": "1;97;41", "ongreen": "1;30;42", "onyellow": "1;30;43"}
    seq = ";".join(codes[s] for s in styles if s in codes)
    return f"\033[{seq}m{text}\033[0m" if seq else text
