"""Frame-accurate screen capture of a Chromium page (CDP screencast) and a drawn mouse cursor.

The screencast hands us every frame Chromium paints, with its timestamp; `to_mp4` turns them into a constant
30 fps video (ffmpeg concat with real durations), so animations keep their real speed. Nothing is staged:
the pages are the real website and the real `nitaq ui` control center.
"""
from __future__ import annotations

import asyncio
import base64
import subprocess
import time
from pathlib import Path

CURSOR_JS = """
(() => {
  if (window.__nitaqCursor) return;
  const c = document.createElement('div');
  c.id = '__cursor';
  c.innerHTML = '<svg width="34" height="34" viewBox="0 0 24 24"><path d="M4 2l16 9-7 2-3 7z" fill="#0f0f0f" stroke="#f3ecd2" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  Object.assign(c.style, {position: 'fixed', left: '0px', top: '0px', zIndex: 2147483647, pointerEvents: 'none',
    transform: 'translate(-4px,-2px)', transition: 'filter .15s', filter: 'drop-shadow(0 2px 3px rgba(0,0,0,.35))'});
  const ring = document.createElement('div');
  Object.assign(ring.style, {position: 'fixed', width: '44px', height: '44px', marginLeft: '-22px', marginTop: '-22px',
    border: '3px solid #c62828', borderRadius: '50%', opacity: 0, zIndex: 2147483646, pointerEvents: 'none',
    transition: 'opacity .35s, transform .35s', transform: 'scale(.4)'});
  document.documentElement.append(c, ring);
  addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
  addEventListener('mousedown', e => { ring.style.left = e.clientX + 'px'; ring.style.top = e.clientY + 'px';
    ring.style.transition = 'none'; ring.style.opacity = 1; ring.style.transform = 'scale(.4)';
    requestAnimationFrame(() => { ring.style.transition = 'opacity .45s, transform .45s'; ring.style.opacity = 0; ring.style.transform = 'scale(1.4)'; }); }, true);
  window.__nitaqCursor = true;
})();
"""


class Screencast:
    def __init__(self, page, out: Path):
        self.page, self.out = page, Path(out)
        self.frames: list[tuple[float, Path]] = []
        self.cdp = None
        self.n = 0

    async def start(self):
        self.out.mkdir(parents=True, exist_ok=True)
        self.cdp = await self.page.context.new_cdp_session(self.page)
        self.cdp.on("Page.screencastFrame", self._frame)
        await self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "everyNthFrame": 1})
        self.t0 = time.monotonic()

    def _frame(self, ev):
        p = self.out / f"f{self.n:06d}.jpg"
        p.write_bytes(base64.b64decode(ev["data"]))
        self.frames.append((ev["metadata"]["timestamp"], p))
        self.n += 1
        asyncio.ensure_future(self.cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]}))

    async def stop(self):
        await asyncio.sleep(0.3)
        await self.cdp.send("Page.stopScreencast")
        self.t1 = time.monotonic()

    def to_mp4(self, mp4: Path, size: str = "1920x1080"):
        """Constant 30 fps MP4 that keeps the real timing of the captured frames."""
        if not self.frames:
            raise RuntimeError("no frames captured")
        lst = self.out / "frames.txt"
        lines = []
        frames = sorted(self.frames)
        for (t, p), (t2, _) in zip(frames, frames[1:] + [(frames[-1][0] + 0.5, None)]):
            lines.append(f"file '{p.name}'\nduration {max(0.001, t2 - t):.4f}")
        lines.append(f"file '{frames[-1][1].name}'")
        lst.write_text("\n".join(lines) + "\n")
        w, h = size.split("x")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x0f0f0f,fps=30,format=yuv420p",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(mp4)], check=True)
        return mp4


async def glide(page, x, y, steps=28, pause=0.12):
    """Move the (drawn) cursor smoothly to x, y."""
    await page.mouse.move(x, y, steps=steps)
    await asyncio.sleep(pause)


async def click_el(page, selector, pause=0.5):
    el = page.locator(selector).first
    await el.scroll_into_view_if_needed()
    box = await el.bounding_box()
    await glide(page, box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    await page.mouse.down()
    await asyncio.sleep(0.08)
    await page.mouse.up()
    await asyncio.sleep(pause)
