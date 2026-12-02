"""Nitaq for the Pi coding agent (`pi`): every tool call Pi makes goes through Nitaq first.

    nitaq pi install [--dry-run]   add the Nitaq extension to Pi (~/.pi/agent/extensions/nitaq/)
    nitaq pi uninstall             remove it
    nitaq pi status                is it installed, and which Nitaq it runs
    nitaq pi run --off             the same Pi with Nitaq switched off for that run (the "before" of a demo)
    nitaq pi run [pi options]      start Pi with Nitaq (and, if Pi has no other model set up, Gemini with
                                   the key saved in the app's Settings; the key is passed to Pi only for that run)
    nitaq pi serve                 (used by the extension) the guard, as JSON lines on stdin/stdout

The extension (a small JavaScript file Pi loads) asks this guard before each tool runs and after each result:

  * before: bash commands, file reads and writes, and MCP tools that send or publish are judged from their
    arguments (where data goes, which files, the shape of the command): allow, ask, or block. Pi shows the
    person a confirmation dialog for "ask" and "block"; nothing runs unless they approve it once;
  * after: what a tool returned (a file, command output, an MCP result) is scanned; hidden instructions are cut
    out before the model sees them and the person is told; the session's permissions are then reduced.

It is Nitaq's guard (src/nitaq/guard.py), with one guard session per Pi working folder.
Nothing here runs a tool itself.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from nitaq.guard import ALLOW, ASK, BLOCK, GuardSession, Verdict, inspect_text

EXT_DIR = Path(".pi") / "agent" / "extensions" / "nitaq"
SIDE_EFFECT = re.compile(r"(send|post|write|delete|remove|create|update|upload|exec|run|forward|reply|share|move|put|"
                         r"patch|publish|transfer|pay|push|commit|deploy)", re.I)
READ_TOOLS = {"read", "ls", "find", "grep"}
MAX_SCAN = 200_000


def command() -> list[str]:
    """How the extension starts this guard: the packaged app is its own `nitaq` command."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "pi", "serve"]
    return [sys.executable, "-m", "nitaq", "pi", "serve"]


# ----------------------------------------------------------------------------- the guard (stdio)
class PiGuard:
    def __init__(self, home: Path | None = None) -> None:
        self.home = Path(home) if home else None
        self.sessions: dict[str, GuardSession] = {}
        self.last_untrusted = ""

    def g(self, cwd: str | None) -> GuardSession:
        key = str(Path(cwd or ".").resolve())
        if key not in self.sessions:
            self.sessions[key] = GuardSession(Path(key), home=self.home)
        return self.sessions[key]

    def call(self, tool: str, args: dict, cwd: str | None) -> dict:
        g = self.g(cwd)
        args = args if isinstance(args, dict) else {}
        name = str(tool or "")
        if name == "bash":
            v = g.check_command(str(args.get("command", "")))
        elif name == "read":
            v = g.check_read(str(args.get("path") or args.get("file_path") or ""))
        elif name in ("write", "edit"):
            v = g.check_write(str(args.get("path") or args.get("file_path") or ""))
        elif name in ("ls", "find", "grep"):
            p = str(args.get("path") or ".")
            v = g.check_read(p)
            if v.action != ALLOW and v.rules == ["outside_workspace"]:
                v = Verdict(ALLOW, "read", f"{name} {p}")          # listing or searching outside is not reading a file
        elif name.startswith("mcp__") or SIDE_EFFECT.search(name):
            payload = json.dumps(args, ensure_ascii=False)
            v = Verdict(ALLOW, "upstream", f"{name} {payload[:160]}")
            if SIDE_EFFECT.search(name.split("__")[-1]):
                hosts = g._hosts(payload)
                if hosts:
                    g._destinations(v, hosts, payload, True)
                if g.mode == "restricted":
                    v.worse(ASK, "restricted", "permissions are reduced after hidden instructions were found")
        else:
            v = Verdict(ALLOW, "other", name)
        if v.action != ALLOW and self.last_untrusted:
            v.reasons = v.reasons + [f"after reading untrusted content: {self.last_untrusted}"]
        return v.to_dict() | {"mode": g.mode}

    def decided(self, verdict: dict, approved: bool, cwd: str | None) -> dict:
        g = self.g(cwd)
        v = Verdict(verdict.get("action", ASK), verdict.get("kind", "other"), str(verdict.get("summary", "")),
                    list(verdict.get("reasons") or []), list(verdict.get("rules") or []))
        if approved:
            g.log("approved", what=v.summary, rules=v.rules)
        else:
            if v.action == BLOCK:
                g.after_block(v, self.last_untrusted)
            g.log("blocked" if v.action == BLOCK else "denied", what=v.summary, rules=v.rules)
        return {"mode": g.mode}

    def result(self, tool: str, args: dict, text: str, cwd: str | None) -> dict:
        g = self.g(cwd)
        args = args if isinstance(args, dict) else {}
        name = str(tool or "")
        if name == "read":
            p = g.resolve(str(args.get("path") or args.get("file_path") or ""))
            source = g.label(p)
            if g.is_private(p) or g.is_secret(p):
                g.remember_private(text, source)
                return {"changed": False}
        elif name == "bash":
            source = "command output: " + str(args.get("command", ""))[:80]
        else:
            source = f"tool {name}"
        insp = inspect_text(text[:MAX_SCAN], source, tuple(g.allowed_hosts))
        g.taint(insp)
        if insp.verdict == "injected":
            self.last_untrusted = source
            g.log("injection", source=source, signals=insp.signals)
            g.restrict(f"hidden instructions in {source}")
            return {"changed": True, "text": insp.notice() + insp.text, "source": source, "signals": insp.signals,
                    "removed": insp.removed[:3], "mode": g.mode}
        if insp.verdict == "review":
            self.last_untrusted = source
        return {"changed": False, "verdict": insp.verdict}

    def status(self, cwd: str | None) -> dict:
        g = self.g(cwd)
        return {"mode": g.mode, "because": g.restricted_because, "permissions": g.permissions(),
                "tainted": sorted(g.tainted)[:20], "events": g.events[-12:]}

    def restore(self, cwd: str | None) -> dict:
        self.g(cwd).restore()
        return {"mode": "normal"}

    def handle(self, msg: dict) -> dict:
        op = msg.get("op")
        cwd = msg.get("cwd")
        if op == "call":
            return self.call(msg.get("tool", ""), msg.get("input") or {}, cwd)
        if op == "result":
            return self.result(msg.get("tool", ""), msg.get("input") or {}, str(msg.get("text") or ""), cwd)
        if op == "decided":
            return self.decided(msg.get("verdict") or {}, bool(msg.get("approved")), cwd)
        if op == "status":
            return self.status(cwd)
        if op == "restore":
            return self.restore(cwd)
        if op == "ping":
            from nitaq import __version__
            return {"ok": True, "version": __version__}
        return {"error": f"unknown op {op}"}


def serve(home: Path | None = None, stdin=None, stdout=None) -> int:
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    guard = PiGuard(home)
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        try:
            out = guard.handle(msg)
        except Exception as e:                              # noqa: BLE001 - a bad request is an answer, not a crash
            out = {"error": f"{type(e).__name__}: {e}"}
        out["id"] = msg.get("id")
        stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        stdout.flush()
    return 0


# ----------------------------------------------------------------------------- install
def extension_source() -> str:
    from importlib.resources import files
    return files("nitaq").joinpath("pi_extension.js").read_text(encoding="utf-8")


def ext_dir(home: Path) -> Path:
    return Path(home) / EXT_DIR


def install(home: Path, dry_run: bool = False) -> int:
    d = ext_dir(home)
    files = {d / "index.js": extension_source(),
             d / "nitaq.json": json.dumps({"command": command()}, indent=1) + "\n"}
    print(("Would write:" if dry_run else "Writing:"))
    for p in files:
        print(f"  {p}")
    if dry_run:
        print("Nothing was written (--dry-run).")
        return 0
    d.mkdir(parents=True, exist_ok=True)
    for p, text in files.items():
        p.write_text(text, encoding="utf-8")
    demo = Path(home) / "nitaq-demo"
    if not demo.is_dir():                                  # the before/after demo folder (fake data only)
        from nitaq.demo_folder import init_demo
        init_demo(demo)
        print(f"Made the demo folder: {demo} (two test skills, fake data)")
    print("Nitaq is now in Pi: start `pi` as usual. Every tool call goes through Nitaq first; /nitaq shows the state.")
    print("Remove it with: nitaq pi uninstall")
    return 0


def uninstall(home: Path) -> int:
    d = ext_dir(home)
    removed = False
    for name in ("index.js", "nitaq.json"):
        try:
            (d / name).unlink()
            removed = True
        except FileNotFoundError:
            pass
    try:
        d.rmdir()
    except OSError:
        pass
    print("Removed the Nitaq extension from Pi." if removed else "The Nitaq extension was not installed.")
    return 0


DEFAULT_MODEL = ("google", "gemini-3.1-flash-lite")


def run(home: Path, pi_args: list[str]) -> int:
    """Start `pi` with the Nitaq extension in place (installing it if needed) and a Gemini key from Nitaq."""
    import os
    import shutil
    import subprocess
    exe = shutil.which("pi")
    if not exe:
        print("Pi is not installed. Install it with: npm install -g @earendil-works/pi-coding-agent")
        return 1
    if not (ext_dir(home) / "index.js").is_file() or (ext_dir(home) / "index.js").read_text(encoding="utf-8") != extension_source():
        install(home)
    env = dict(os.environ)
    args = [a for a in pi_args if a != "--off"]
    if "--off" in pi_args:
        env["NITAQ_PI_OFF"] = "1"                         # the extension stays loaded but does nothing this run
    # a clean, predictable demo session: no unrelated global skills or AGENTS.md / CLAUDE.md files
    args = ["--no-skills", "--no-context-files"] + args
    if not any(a in ("--model", "--provider", "--models") or a.startswith("--model=") for a in args):
        from nitaq.keys import find_key
        key = find_key(Path.cwd())
        if key:
            env.setdefault("GEMINI_API_KEY", key)
            args = ["--provider", DEFAULT_MODEL[0], "--model", DEFAULT_MODEL[1]] + args
    return subprocess.call([exe] + args, env=env)


def status(home: Path) -> int:
    d = ext_dir(home)
    if not (d / "index.js").is_file():
        print("Nitaq is not installed in Pi. Add it with: nitaq pi install")
        return 1
    cfg = json.loads((d / "nitaq.json").read_text(encoding="utf-8"))
    current = (d / "index.js").read_text(encoding="utf-8") == extension_source()
    print(f"Nitaq is installed in Pi: {d}")
    print(f"  guard command: {' '.join(cfg.get('command', []))}")
    print("  extension: up to date" if current else "  extension: older version (run nitaq pi install again)")
    return 0
