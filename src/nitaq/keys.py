"""Where Nitaq keeps the Gemini API key used for the Pi demo (`nitaq pi run`): a private file on this computer.

The key is read from GEMINI_API_KEY / GOOGLE_API_KEY, a .env file in the current folder, or the Nitaq config file
saved from the app's Settings. It is never printed and is only handed to Pi for the run that needs it.
"""
from __future__ import annotations

import os
from pathlib import Path


def config_dir() -> Path:
    if os.name == "nt":
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "nitaq"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "nitaq"


def key_file() -> Path:
    return config_dir() / "gemini.key"


def _from_dotenv(path: Path) -> str | None:
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            k, _, v = line.partition("=")
            if k.strip() in ("GEMINI_API_KEY", "GOOGLE_API_KEY") and v.strip():
                return v.strip().strip("'\"")
    except OSError:
        pass
    return None


def find_key(cwd: Path | None = None) -> str | None:
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        if os.environ.get(name, "").strip():
            return os.environ[name].strip()
    k = _from_dotenv(Path(cwd or Path.cwd()) / ".env")
    if k:
        return k
    try:
        k = key_file().read_text(encoding="utf-8").strip()
        return k or None
    except OSError:
        return None


def save_key(key: str) -> Path:
    p = key_file()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(key.strip(), encoding="utf-8")
    try:
        os.chmod(p, 0o600)
    except OSError:
        pass
    return p
