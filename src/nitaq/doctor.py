"""`nitaq doctor`: is everything Nitaq needs working on this computer?

    nitaq doctor            checks without the network
    nitaq doctor --net      also checks HTTPS to Gemini (certificates, proxy, internet)

Prints one line per check and exits 1 if an essential check fails. Never prints a key or a secret.
"""
from __future__ import annotations

import os
import platform
import shutil
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path


def use_bundled_certificates() -> str | None:
    """Packaged apps (PyInstaller) do not see the system's root certificates on every OS; certifi's do."""
    if os.environ.get("SSL_CERT_FILE"):
        return os.environ["SSL_CERT_FILE"]
    try:
        import certifi
    except ImportError:
        return None
    if getattr(sys, "frozen", False) or not ssl.get_default_verify_paths().cafile:
        os.environ["SSL_CERT_FILE"] = certifi.where()
        return certifi.where()
    return None


def _https(url: str) -> tuple[bool, str]:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": "nitaq-doctor"}), timeout=12):
            return True, "ok"
    except urllib.error.HTTPError as e:                  # the server answered: TLS and the network work
        return True, f"ok (HTTP {e.code})"
    except urllib.error.URLError as e:
        reason = str(getattr(e, "reason", e))
        if "CERTIFICATE_VERIFY_FAILED" in reason:
            return False, "certificate check failed (root certificates missing)"
        return False, reason[:120]
    except OSError as e:
        return False, str(e)[:120]


def checks(home: Path, net: bool) -> list[tuple[str, bool, str, bool]]:
    """(name, ok, detail, essential)"""
    from nitaq import __version__
    out = [("Nitaq", True, f"{__version__} · Python {platform.python_version()} · {platform.system()} "
                           f"{platform.machine()}{' · packaged app' if getattr(sys, 'frozen', False) else ''}", True)]
    certs = use_bundled_certificates()
    out.append(("root certificates", True, "bundled (certifi)" if certs else "system", False))
    from nitaq.keys import find_key
    key = find_key(home / "nitaq-demo")
    out.append(("Gemini key (Pi demo)", bool(key), "saved" if key else "not set: Settings in the app (only needed for the Pi demo)", False))
    demo = home / "nitaq-demo"
    out.append(("demo folder", demo.is_dir(), "~/nitaq-demo" if demo.is_dir() else "not created yet (the app makes it)", False))
    from nitaq import pi as P
    pi_ext = (P.ext_dir(home) / "index.js").is_file()
    pi_exe = shutil.which("pi")
    out.append(("Pi coding agent", bool(pi_exe), ("Nitaq installed in Pi" if pi_ext else "found; Nitaq not installed yet")
                if pi_exe else "not installed", False))
    from nitaq.ui.server import _app_browser
    br = _app_browser()
    out.append(("app-window browser", bool(br), Path(br).name if br else "none: the default browser is used", False))
    try:
        import webview  # noqa: F401
        out.append(("native window (pywebview)", True, "available", False))
    except Exception:                                    # noqa: BLE001
        out.append(("native window (pywebview)", False, "not installed: a browser window is used", False))
    running = False
    try:
        import json
        import socket
        from nitaq.gateway.server import state_dir
        info = json.loads((state_dir(home) / "running.json").read_text(encoding="utf-8"))
        with socket.create_connection(("127.0.0.1", int(info["port"])), timeout=1):
            running = True                               # something answers on the Gateway's port
    except Exception:                                    # noqa: BLE001 - no file, or nothing listening
        running = False
    out.append(("Nitaq Gateway", True, "running" if running else "stopped", False))
    for tool in ("claude", "gemini"):
        exe = shutil.which(tool)
        out.append((f"{tool} CLI", bool(exe), "found" if exe else "not installed", False))
    if net:
        ok, detail = _https("https://generativelanguage.googleapis.com/")
        out.append(("HTTPS to Gemini", ok, detail, True))
    return out


def main(home: Path, net: bool = False, color=None) -> int:
    from nitaq.colors import c, init_color
    init_color(color)
    bad = False
    print(c("نِطاق · Nitaq doctor", "bold"))
    for name, ok, detail, essential in checks(home, net):
        mark = c("✓", "green") if ok else (c("✗", "bred") if essential else c("–", "byellow"))
        print(f"  {mark} {name:<26} {detail}")
        bad = bad or (essential and not ok)
    if not net:
        print(c("  (add --net to check HTTPS to Gemini)", "grey"))
    return 1 if bad else 0
