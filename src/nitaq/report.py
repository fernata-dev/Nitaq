"""`nitaq report`: one self-contained HTML page about this computer's AI agents, for a person to read or print.

    nitaq report                     writes ~/Nitaq-report-<date>.html (Arabic) and opens it
    nitaq report --lang en --out r.html --no-open

What it shows is what Nitaq found on this computer right now (the same data as the control center):
the agents and whether they are protected, every skill file that needs attention and why, MCP servers,
the policy, the Gateway, the most recent blocked actions, and what to do next. It never includes a key,
a token or a file's contents; paths are shortened to ~/…. No JavaScript, no network: the file works offline.
"""
from __future__ import annotations

import html
import time
import webbrowser
from pathlib import Path

S = {
    "ar": {
        "title": "تقرير نِطاق · الجهاز ده", "made": "اتعمل", "by": "نِطاق", "state": "حالة الجهاز",
        "safe": "تحت نِطاق", "open": "مكشوف", "safe_p": "فيه حماية متركّبة على مساعد واحد على الأقل.",
        "open_p": "لقينا مساعدات ذكاء اصطناعي وأدوات على الجهاز، بس مفيش حماية متركّبة لسه.",
        "agents": "المساعدات", "agent": "المساعد", "hook": "رقيب الأدوات", "mcp": "سيرفرات MCP", "skills": "مهارات",
        "on": "متركّب", "off": "مش متركّب", "skills_h": "المهارات اللي محتاجة انتباه",
        "skill": "المهارة", "verdict": "الحكم", "where": "مكانها", "why": "اللي اتلقى",
        "high": "خطر", "review": "مراجعة", "none_bad": "مفيش مهارة فيها خطر أو محتاجة مراجعة.",
        "scanned": "مهارة اتفحصت", "demo": "(ملف تجربة)", "mcp_h": "سيرفرات MCP", "mcp_none": "مفيش سيرفرات MCP متسجّلة.",
        "prot": "محمي", "unprot": "مش محمي", "policy_h": "السياسة", "mode": "الوضع", "allow": "المسموح يتكلم معاه",
        "secret": "ملفات سرية ممنوع تتقري", "strict": "صارم (قائمة مسموحة)", "taint": "ذكي (تتبّع المصدر)",
        "gw_h": "الـ Gateway", "gw_on": "شغال", "gw_off": "واقف", "log_h": "آخر أفعال اترفضت", "log_none": "مفيش أفعال اترفضت متسجّلة.",
        "when": "الوقت", "tool": "الأداة", "rule": "القاعدة", "todo_h": "تعمل إيه دلوقتي",
        "t_protect": "ركّب الحماية على {a}: من التطبيق ← المساعدات ← عاين الحماية ← طبّق (أو `nitaq protect`).",
        "t_skill": "راجع المهارة {s} {p} أو امسحها لو مش محتاجها.",
        "t_mcp": "خلّي سيرفر MCP {m} يعدّي من نِطاق (التطبيق ← المساعدات ← عاين الحماية).",
        "t_gw": "شغّل الـ Gateway لو هتوصّل وكيل بأدوات MCP: التطبيق ← الـ Gateway ← شغّل.",
        "t_ok": "مفيش حاجة مستعجلة. افتح نِطاق تاني بعد ما تركّب مهارات أو أدوات جديدة.",
        "foot": "التقرير ده اتعمل على الجهاز بس، ومفيهوش أي مفتاح أو محتوى ملفات. نِطاق مفتوح المصدر: github.com/fernata-dev/Nitaq",
        "not_sup": "مساعدات تانية على الجهاز نِطاق لسه مبيحميهاش",
    },
    "en": {
        "title": "Nitaq report · this computer", "made": "Made", "by": "Nitaq", "state": "Computer state",
        "safe": "inside the scope", "open": "exposed", "safe_p": "Protection is installed on at least one agent.",
        "open_p": "We found AI agents and tools on this computer, but no protection is installed yet.",
        "agents": "Agents", "agent": "Agent", "hook": "Tool guard", "mcp": "MCP servers", "skills": "skills",
        "on": "installed", "off": "not installed", "skills_h": "Skills that need attention",
        "skill": "Skill", "verdict": "Verdict", "where": "Where", "why": "Found",
        "high": "high risk", "review": "review", "none_bad": "No skill is high risk or needs review.",
        "scanned": "skills scanned", "demo": "(demo file)", "mcp_h": "MCP servers", "mcp_none": "No MCP servers registered.",
        "prot": "protected", "unprot": "not protected", "policy_h": "Policy", "mode": "Mode", "allow": "Allowed to talk to",
        "secret": "Secret files that may not be read", "strict": "strict (allowlist)", "taint": "smart (taint)",
        "gw_h": "Gateway", "gw_on": "running", "gw_off": "stopped", "log_h": "Latest blocked actions", "log_none": "No blocked actions logged.",
        "when": "Time", "tool": "Tool", "rule": "Rule", "todo_h": "What to do now",
        "t_protect": "Protect {a}: in the app, Agents → Preview protection → Apply (or `nitaq protect`).",
        "t_skill": "Review the skill {s} {p}, or delete it if you do not need it.",
        "t_mcp": "Route the MCP server {m} through Nitaq (app → Agents → Preview protection).",
        "t_gw": "Start the Gateway if you connect an agent to MCP tools: app → Gateway → Start.",
        "t_ok": "Nothing urgent. Open Nitaq again after you install new skills or tools.",
        "foot": "This report was made on this computer only and contains no key and no file contents. Nitaq is open source: github.com/fernata-dev/Nitaq",
        "not_sup": "Other agents on this computer that Nitaq does not protect yet",
    },
}

CSS = """
*{box-sizing:border-box}body{margin:0;background:#e4d9b5;color:#0f0f0f;font:16px/1.7 "Noto Naskh Arabic","Segoe UI",Tahoma,sans-serif}
main{max-width:980px;margin:0 auto;padding:32px 24px 56px}h1,h2{font-family:"Noto Kufi Arabic","Segoe UI",sans-serif;line-height:1.25}
h1{font-size:2.1rem;margin:0 0 4px}h2{font-size:1.25rem;margin:34px 0 10px;padding-bottom:6px;border-bottom:3px solid #0f0f0f}
.meta{color:#564e3f;font-size:.9rem}.state{display:flex;gap:18px;align-items:center;margin:22px 0;padding:16px 18px;border:2px solid #0f0f0f;background:#f0e8cc}
.stamp{font:900 1.5rem "Noto Kufi Arabic",sans-serif;padding:4px 14px;border:4px double currentColor;transform:rotate(-3deg)}
.bad{color:#a11d1d}.ok{color:#1d5a2e}table{width:100%;border-collapse:collapse;background:#f0e8cc;border:2px solid #0f0f0f;font-size:.92rem}
th,td{padding:7px 10px;border-bottom:1px solid #a48d5b;text-align:start;vertical-align:top}th{background:#0f0f0f;color:#e9dfc0;font-weight:700}
code,.ltr{direction:ltr;unicode-bidi:isolate;font-family:ui-monospace,Consolas,monospace;font-size:.85em}
ol{padding-inline-start:22px}li{margin:6px 0}.chips code{display:inline-block;margin:2px 4px;padding:1px 6px;border:1px solid #a48d5b;background:#f0e8cc}
footer{margin-top:40px;padding-top:12px;border-top:1px dashed #a48d5b;color:#564e3f;font-size:.85rem}
@media print{body{background:#fff}.state,table{background:#fff}}
"""


def _e(x) -> str:
    return html.escape(str(x if x is not None else ""), quote=True)


def _code(x) -> str:
    return f"<code>{_e(x)}</code>"


def protected(data: dict) -> bool:
    return any(a.get("hook") or any(m.get("protected") for m in a.get("mcp", [])) for a in data.get("agents", []))


def todo(data: dict, t: dict) -> list[str]:
    """What to do next, as HTML (every value from the computer is escaped; names and paths are isolated for RTL)."""
    def fmt(key: str, **kw) -> str:
        text = _e(t[key]).replace("`nitaq protect`", "<code>nitaq protect</code>")
        return text.format(**kw)
    out = []
    for a in data.get("agents", []):
        if not a.get("hook"):
            out.append(fmt("t_protect", a=f"<b>{_e(a.get('name', a.get('id')))}</b>"))
        for m in a.get("mcp", []):
            if not m.get("protected"):
                out.append(fmt("t_mcp", m=_code(m.get("name") or "?")))
    for s in [x for x in data.get("skills", []) if x.get("verdict") == "high-risk" and not x.get("demo")][:8]:
        out.append(fmt("t_skill", s=f"<b>{_e(s.get('name'))}</b>", p=_code(s.get("path"))))
    if not (data.get("gateway") or {}).get("running") and any(a.get("mcp") for a in data.get("agents", [])):
        out.append(fmt("t_gw"))
    return out or [fmt("t_ok")]


def build(data: dict, rows: list[dict], lang: str = "ar", now: float | None = None) -> str:
    t = S["en" if lang == "en" else "ar"]
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(now or time.time()))
    safe = protected(data)
    p = [f'<!DOCTYPE html><html lang="{lang}" dir="{"ltr" if lang == "en" else "rtl"}"><head><meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width,initial-scale=1">',
         "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">",
         f"<title>{_e(t['title'])}</title><style>{CSS}</style></head><body><main>",
         f"<h1>{_e(t['title'])}</h1>",
         f'<p class="meta">{_e(t["made"])}: <span class="ltr">{_e(when)}</span> · <span class="ltr">nitaq {_e(data.get("version"))}'
         f' · {_e(data.get("os"))}</span></p>',
         f'<div class="state"><span class="stamp {"ok" if safe else "bad"}">{_e(t["safe"] if safe else t["open"])}</span>'
         f'<div><b>{_e(t["state"])}</b><br>{_e(t["safe_p"] if safe else t["open_p"])}</div></div>']

    p.append(f"<h2>{_e(t['todo_h'])}</h2><ol>" + "".join(f"<li>{x}</li>" for x in todo(data, t)) + "</ol>")

    p.append(f"<h2>{_e(t['agents'])}</h2><table><tr><th>{_e(t['agent'])}</th><th>{_e(t['hook'])}</th>"
             f"<th>{_e(t['mcp'])}</th><th>{_e(t['skills'])}</th></tr>")
    for a in data.get("agents", []):
        p.append(f"<tr><td><b>{_e(a.get('name'))}</b></td><td class=\"{'ok' if a.get('hook') else 'bad'}\">"
                 f"{_e(t['on'] if a.get('hook') else t['off'])}</td><td>{len(a.get('mcp', []))}</td><td>{_e(a.get('skills', 0))}</td></tr>")
    p.append("</table>")
    if data.get("not_supported"):
        p.append(f'<p class="meta">{_e(t["not_sup"])}: <span class="chips">'
                 + "".join(_code(x) for x in data["not_supported"]) + "</span></p>")

    skills = data.get("skills", [])
    bad = [s for s in skills if s.get("verdict") in ("high-risk", "review")]
    p.append(f"<h2>{_e(t['skills_h'])}</h2><p class=\"meta\">{len(skills)} {_e(t['scanned'])}</p>")
    if bad:
        p.append(f"<table><tr><th>{_e(t['skill'])}</th><th>{_e(t['verdict'])}</th><th>{_e(t['why'])}</th><th>{_e(t['where'])}</th></tr>")
        for s in bad:
            sm = s.get("summary") or {}
            found = " · ".join(f"{k}: {v}" for k, v in sm.items() if v)
            hi = s.get("verdict") == "high-risk"
            p.append(f"<tr><td><b>{_e(s.get('name'))}</b> {_e(t['demo']) if s.get('demo') else ''}</td>"
                     f"<td class=\"{'bad' if hi else ''}\">{_e(t['high'] if hi else t['review'])}</td>"
                     f"<td class=\"ltr\">{_e(found)}</td><td>{_code(s.get('path'))}</td></tr>")
        p.append("</table>")
    else:
        p.append(f"<p>{_e(t['none_bad'])}</p>")

    mcp = [dict(m, agent=a.get("name")) for a in data.get("agents", []) for m in a.get("mcp", [])]
    p.append(f"<h2>{_e(t['mcp_h'])}</h2>")
    if mcp:
        p.append("<table><tr><th>MCP</th><th></th><th>" + _e(t["agent"]) + "</th></tr>" + "".join(
            f"<tr><td>{_code(m.get('name') or '?')}</td><td class=\"{'ok' if m.get('protected') else 'bad'}\">"
            f"{_e(t['prot'] if m.get('protected') else t['unprot'])}</td><td>{_e(m.get('agent'))}</td></tr>" for m in mcp) + "</table>")
    else:
        p.append(f"<p>{_e(t['mcp_none'])}</p>")

    pol = data.get("policy") or {}
    gw = data.get("gateway") or {}
    p.append(f"<h2>{_e(t['policy_h'])}</h2><p><b>{_e(t['mode'])}:</b> {_e(t['taint'] if pol.get('mode') == 'taint' else t['strict'])}</p>"
             f"<p><b>{_e(t['allow'])}:</b> <span class=\"chips\">{''.join(_code(x) for x in pol.get('allowed_hosts', []))}</span></p>"
             f"<p><b>{_e(t['secret'])}:</b> <span class=\"chips\">{''.join(_code(x) for x in pol.get('secret_paths', []))}</span></p>"
             f"<h2>{_e(t['gw_h'])}</h2><p class=\"{'ok' if gw.get('running') else ''}\">{_e(t['gw_on'] if gw.get('running') else t['gw_off'])}</p>")

    blocked = [r for r in rows if r.get("allowed") is False or r.get("decision") == "deny"][:30]
    p.append(f"<h2>{_e(t['log_h'])}</h2>")
    if blocked:
        p.append(f"<table><tr><th>{_e(t['when'])}</th><th>{_e(t['tool'])}</th><th>{_e(t['rule'])}</th><th></th></tr>" + "".join(
            f"<tr><td class=\"ltr\">{_e(str(r.get('time') or r.get('ts') or '')[:19].replace('T', ' '))}</td><td>{_code(r.get('tool'))}</td>"
            f"<td>{_code(r.get('rule'))}</td><td class=\"ltr\">{_e(str(r.get('detail') or '')[:160])}</td></tr>" for r in blocked) + "</table>")
    else:
        p.append(f"<p>{_e(t['log_none'])}</p>")
    p.append(f"<footer>{_e(t['foot'])}</footer></main></body></html>")
    return "\n".join(p)


def write(home: Path, data: dict, rows: list[dict], lang: str = "ar", out: Path | None = None) -> Path:
    out = Path(out) if out else Path(home) / f"Nitaq-report-{time.strftime('%Y-%m-%d')}.html"
    out.write_text(build(data, rows, lang), encoding="utf-8")
    return out


def main(home: Path, lang: str = "ar", out: str | None = None, open_it: bool = True) -> int:
    from nitaq.ui.server import App
    app = App(home, None)
    path = write(home, app.console(), app.activity()["rows"], lang, Path(out) if out else None)
    print(path)
    if open_it:
        webbrowser.open(path.resolve().as_uri())
    return 0
