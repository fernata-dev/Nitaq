"""Is there a newer Nitaq, and (for the Linux portable app) update it in place.

    nitaq update            say whether a newer version exists and how to get it
    nitaq update --yes      Linux portable app only: download, verify and replace the app

The check is one HTTPS GET to GitHub's public "latest release" API (no account, nothing about you is sent
besides a generic user agent). Set NITAQ_NO_UPDATE_CHECK=1 to turn the automatic check in the app off.

The in-place update is only done for the Linux portable app (the `nitaq-app` file from Nitaq-Linux-x64.tar.gz),
because there the app is one file the user owns. The downloaded archive must match the sha256 digest GitHub
publishes for that release file, or nothing is changed. Windows, macOS and the .deb get the right installer link.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

REPO = "fernata-dev/Nitaq"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
PAGE = f"https://github.com/{REPO}/releases/latest"
PIPX = f'pipx install --force "git+https://github.com/{REPO}.git"'
ASSET = {"windows": "Nitaq-Setup-Windows-x64.exe", "macos": "Nitaq-macOS.dmg", "deb": "Nitaq-Linux-x64.deb",
         "linux-portable": "Nitaq-Linux-x64.tar.gz"}
MAX_DOWNLOAD = 300 * 1024 * 1024
MEMBER = "Nitaq/nitaq-app"                   # the app inside Nitaq-Linux-x64.tar.gz


def version_tuple(v: str) -> tuple[int, ...]:
    nums = re.findall(r"\d+", str(v).split("-")[0])
    return tuple(int(x) for x in nums[:3]) or (0,)


def asset_for(kind: str, machine: str | None = None) -> str | None:
    """The release file for this kind of install on this processor (Apple Silicon / Intel, x64 / ARM64)."""
    import platform
    m = (machine or platform.machine() or "").lower()
    arm = m in ("arm64", "aarch64")
    if kind == "macos":
        return "Nitaq-macOS.dmg" if arm or not m else "Nitaq-macOS-Intel.dmg"
    if kind in ("deb", "linux-portable") and arm:
        return "Nitaq-Linux-arm64.deb" if kind == "deb" else "Nitaq-Linux-arm64.tar.gz"
    return ASSET.get(kind)


def install_kind() -> str:
    """How this copy of Nitaq was installed: pip, windows, macos, deb or linux-portable."""
    if not getattr(sys, "frozen", False):
        return "pip"
    if sys.platform == "win32":
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    exe = str(Path(sys.executable).resolve())
    return "deb" if exe.startswith(("/opt/", "/usr/")) else "linux-portable"


def _get(url: str, timeout: float):
    req = urllib.request.Request(url, headers={"user-agent": "nitaq-update", "accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def check(current: str | None = None, kind: str | None = None, timeout: float = 8.0, fetch=None,
          machine: str | None = None) -> dict:
    """{"current", "latest", "newer", "kind", "page", "download", "asset", "can_self_update", "how"}.

    Raises OSError (no network, GitHub down) or ValueError (unexpected answer)."""
    from nitaq import __version__
    current = current or __version__
    kind = kind or install_kind()
    if fetch is None:
        with _get(API, timeout) as r:
            rel = json.loads(r.read(2_000_000).decode("utf-8"))
    else:
        rel = fetch()
    tag = str(rel.get("tag_name") or "")
    if not tag:
        raise ValueError("no release tag in GitHub's answer")
    assets = {a.get("name"): a for a in rel.get("assets") or [] if isinstance(a, dict)}
    name = asset_for(kind, machine)
    asset = assets.get(name) if name else None
    newer = version_tuple(tag) > version_tuple(current)
    return {"current": current, "latest": tag.lstrip("v"), "newer": newer, "kind": kind, "page": PAGE,
            "download": (asset or {}).get("browser_download_url") or PAGE, "asset": name,
            "size": (asset or {}).get("size"), "digest": (asset or {}).get("digest"),
            "can_self_update": bool(newer and kind == "linux-portable" and asset and
                                    str(asset.get("digest") or "").startswith("sha256:")),
            "how": PIPX if kind == "pip" else None}


def self_update(info: dict, exe: Path | None = None, opener=None) -> dict:
    """Linux portable app: download the release archive, check its sha256, replace the app file atomically."""
    if not info.get("can_self_update"):
        raise PermissionError("in-place update is only for the Linux portable app; use the download link")
    exe = Path(exe or sys.executable).resolve()
    want = str(info["digest"]).split(":", 1)[1].lower()
    with tempfile.TemporaryDirectory(prefix="nitaq-update-") as tmp:
        arc = Path(tmp) / "nitaq.tar.gz"
        h = hashlib.sha256()
        total = 0
        with (opener or (lambda u: _get(u, 60)))(info["download"]) as r, open(arc, "wb") as f:
            while chunk := r.read(1 << 16):
                total += len(chunk)
                if total > MAX_DOWNLOAD:
                    raise ValueError("download is larger than expected")
                h.update(chunk)
                f.write(chunk)
        if h.hexdigest() != want:
            raise ValueError("the downloaded file does not match GitHub's sha256 digest; nothing was changed")
        new = exe.with_name(exe.name + ".new")
        try:
            with tarfile.open(arc, "r:gz") as t:
                m = t.getmember(MEMBER)
                if not m.isfile() or m.size <= 0:
                    raise ValueError("the archive does not contain the app")
                src = t.extractfile(m)
                with open(new, "wb") as out:
                    while chunk := src.read(1 << 16):
                        out.write(chunk)
            os.chmod(new, 0o755)
            os.replace(new, exe)              # atomic on the same file system; the running copy keeps working
        finally:
            new.unlink(missing_ok=True)
    return {"updated": info["latest"], "path": str(exe), "restart": True}


def main(yes: bool = False) -> int:
    try:
        info = check()
    except (OSError, ValueError) as e:
        print(f"Could not check for updates: {e}")
        return 1
    if not info["newer"]:
        print(f"Nitaq {info['current']} is the latest version.")
        return 0
    print(f"Nitaq {info['latest']} is available (you have {info['current']}).")
    if info["kind"] == "pip":
        print(f"Update with:  {info['how']}")
        return 0
    if info["can_self_update"] and yes:
        r = self_update(info)
        print(f"Updated to {r['updated']}. Close Nitaq and open it again.")
        return 0
    if info["can_self_update"]:
        print("Run `nitaq-app update --yes` to update this app in place (the download is checked against GitHub's sha256).")
    print(f"Download: {info['download']}")
    return 0
