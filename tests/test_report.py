"""`nitaq report`: one offline HTML page about this computer; escaped, no secrets, advice that matches the state."""
from nitaq import report as R
from nitaq.ui.server import App

DATA = {
    "version": "9.9.9", "os": "linux", "not_supported": ["cursor"],
    "agents": [{"id": "claude-code", "name": "Claude Code", "hook": False, "skills": 3,
                "mcp": [{"name": "files", "protected": False}]}],
    "skills": [
        {"name": "<img src=x onerror=alert(1)>", "path": "~/.claude/skills/bad/SKILL.md", "verdict": "high-risk",
         "summary": {"high": 2, "low": 1}, "demo": False},
        {"name": "ok", "path": "~/.claude/skills/ok/SKILL.md", "verdict": "clean", "summary": {}, "demo": False},
    ],
    "policy": {"mode": "allowlist", "allowed_hosts": ["localhost"], "secret_paths": ["~/.ssh/*"]},
    "gateway": {"running": False},
}
ROWS = [{"time": "2026-11-30T19:22:28Z", "tool": "send_email", "allowed": False, "rule": "destination_not_allowed",
         "detail": "attacker@test.local"}, {"time": "2026-11-30T19:22:29Z", "tool": "read", "allowed": True}]


def test_report_is_escaped_offline_and_lists_what_matters():
    out = R.build(DATA, ROWS, "ar")
    assert "<img src=x" not in out and "&lt;img src=x" in out            # skill names come from files: escaped
    assert "<code>nitaq protect</code>" in out and "&lt;b&gt;" not in out  # advice markup renders, values escaped
    assert "<script" not in out and "default-src 'none'" in out           # no JS, nothing loaded from the network
    assert "مكشوف" in out and "Claude Code" in out and "send_email" in out
    assert out.count("destination_not_allowed") == 1                      # only blocked actions are listed
    assert "SKILL.md" in out and "~/.claude/skills/ok" not in out         # clean skills are counted, not listed


def test_report_advice_follows_the_state():
    t = R.S["en"]
    import re
    todo = [re.sub(r"<[^>]+>", "", x) for x in R.todo(DATA, t)]
    assert any("Protect Claude Code" in x for x in todo)
    assert any("server files through" in x for x in todo) and any("Start the Gateway" in x for x in todo)
    assert any("&lt;img" in x for x in R.todo(DATA, t))                 # skill names stay escaped in the advice
    safe = dict(DATA, agents=[{"name": "X", "hook": True, "mcp": []}], skills=[])
    assert R.todo(safe, t) == [t["t_ok"]] and R.protected(safe)
    assert "<code>nitaq protect</code>" in R.todo(DATA, t)[0]


def test_report_from_the_app_never_contains_the_key(tmp_path, monkeypatch):
    key = "AIzaFAKEKEY_for_tests_only_0123456789"
    monkeypatch.setenv("GEMINI_API_KEY", key)
    app = App(tmp_path, None)
    r = app.report({"lang": "en", "open": False})
    assert r["path"].startswith("~/Nitaq-report-")
    page = next(tmp_path.glob("Nitaq-report-*.html")).read_text(encoding="utf-8")
    assert key not in page and "Nitaq report" in page and str(tmp_path) not in page
