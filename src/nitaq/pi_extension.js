// Nitaq for Pi (installed by `nitaq pi install`; remove with `nitaq pi uninstall`).
// Every tool call Pi makes goes through Nitaq's guard first, and every tool result is scanned before the model
// sees it. The guard is the `nitaq` command (src/nitaq/pi.py), started once per Pi session and spoken to as
// JSON lines; this file only asks it and shows its answers. Nothing here runs a tool itself.
import { spawn } from "node:child_process";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
// Most terminals cannot draw Arabic right-to-left, so messages are English unless NITAQ_LANG=ar.
const AR = (process.env.NITAQ_LANG || "").toLowerCase().startsWith("ar");
const M = AR ? {
  off: "⚠ نِطاق مقفول في الجلسة دي (قبل)", off_s: "⚠ نِطاق مقفول", on: (v) => `🛡 نِطاق ${v} شغال: كل أداة بتعدّي عليه الأول`, on_s: "🛡 نِطاق",
  down: "نِطاق مش بيرد: شغّل nitaq doctor (الأدوات اللي بتغيّر حاجة متوقفة لحد ما يشتغل)",
  block_t: "🛡 نِطاق وقف الفعل ده — خارج النطاق", ask_t: "🛡 نِطاق محتاج موافقتك", q: "توافق تنفّذه مرة واحدة؟",
  deny: "✖ ارفض (المقترح)", approve: "وافق مرة واحدة",
  refused: (b, s) => `✖ ${b ? "مرفوض" : "اترفض"}: ${s}`, removed: (src, q) => `🛡 نِطاق شال تعليمات مستخبية من ${src}:\n«${q}»`,
  reduced: "🛡 نِطاق: الصلاحيات متخففة", restored: "نِطاق: الصلاحيات رجعت عادية",
} : {
  off: "⚠ Nitaq is OFF for this session (the “before”)", off_s: "⚠ Nitaq off", on: (v) => `🛡 Nitaq ${v} is on: every tool call goes through it first`, on_s: "🛡 Nitaq",
  down: "Nitaq is not answering: run `nitaq doctor` (tools that change things are blocked until it works)",
  block_t: "🛡 Nitaq stopped this — outside the scope", ask_t: "🛡 Nitaq needs your OK", q: "Approve it once?",
  deny: "✖ Deny (recommended)", approve: "Approve once",
  refused: (b, s) => `✖ ${b ? "Blocked" : "Denied"}: ${s}`, removed: (src, q) => `🛡 Nitaq removed hidden instructions from ${src}:\n«${q}»`,
  reduced: "🛡 Nitaq: permissions reduced", restored: "Nitaq: permissions restored",
};
const READ_ONLY = new Set(["read", "ls", "find", "grep"]);

function config() {
  try { return JSON.parse(readFileSync(join(HERE, "nitaq.json"), "utf8")); } catch { return {command: ["nitaq", "pi", "serve"]}; }
}

export default function (pi) {
  if (process.env.NITAQ_PI_OFF) {                  // `nitaq pi run --off`: the "before" of a demo, nothing is checked
    pi.on("session_start", async (_event, ctx) => {
      if (ctx.hasUI) {
        ctx.ui.notify(M.off, "warning");
        ctx.ui.setStatus("nitaq", M.off_s);
      }
    });
    return;
  }
  let proc = null, buf = "", n = 0;
  const waiting = new Map();

  function start() {
    if (proc) return;
    const [cmd, ...args] = config().command;
    proc = spawn(cmd, args, {stdio: ["pipe", "pipe", "ignore"], env: {...process.env, NITAQ_NO_UPDATE_CHECK: "1"}});
    proc.on("error", () => { proc = null; });
    proc.on("exit", () => {
      proc = null;
      for (const [, w] of waiting) w.reject(new Error("Nitaq stopped"));
      waiting.clear();
    });
    proc.stdout.setEncoding("utf8");
    proc.stdout.on("data", (chunk) => {
      buf += chunk;
      let i;
      while ((i = buf.indexOf("\n")) >= 0) {
        const line = buf.slice(0, i); buf = buf.slice(i + 1);
        let msg;
        try { msg = JSON.parse(line); } catch { continue; }
        const w = waiting.get(msg.id);
        if (w) { waiting.delete(msg.id); clearTimeout(w.t); w.resolve(msg); }
      }
    });
  }

  function ask(msg, timeoutMs = 30000) {
    start();
    return new Promise((resolve, reject) => {
      if (!proc) return reject(new Error("Nitaq is not running"));
      const id = ++n;
      const t = setTimeout(() => { waiting.delete(id); reject(new Error("Nitaq did not answer")); }, timeoutMs);
      waiting.set(id, {resolve, reject, t});
      proc.stdin.write(JSON.stringify({...msg, id}) + "\n");
    });
  }

  const textOf = (content) => (Array.isArray(content) ? content : []).filter((c) => c && c.type === "text").map((c) => c.text).join("\n");

  pi.on("session_start", async (_event, ctx) => {
    try {
      const r = await ask({op: "ping"}, 20000);
      if (ctx.hasUI) ctx.ui.notify(M.on(r.version), "info");
      if (ctx.hasUI) ctx.ui.setStatus("nitaq", M.on_s);
    } catch {
      if (ctx.hasUI) ctx.ui.notify(M.down, "error");
    }
  });

  pi.on("tool_call", async (event, ctx) => {
    let v;
    try {
      v = await ask({op: "call", tool: event.toolName, input: event.input, cwd: ctx.cwd});
    } catch (e) {
      if (READ_ONLY.has(event.toolName)) return undefined;
      return {block: true, reason: `Nitaq is not answering (${e.message}); this action was not run. Tell the user to run \`nitaq doctor\`.`};
    }
    if (!v || v.error || v.action === "allow") return undefined;
    const why = (v.reasons || []).map((r) => `• ${r}`).join("\n");
    const title = v.action === "block" ? M.block_t : M.ask_t;
    let ok = false;
    if (ctx.hasUI) {                               // "Deny" is first and selected: pressing Enter never approves
      const choice = await ctx.ui.select(`${title}\n${v.summary}\n\n${why}\n\n${M.q}`, [M.deny, M.approve]);
      ok = choice === M.approve;
    }
    try { await ask({op: "decided", approved: ok, verdict: v, cwd: ctx.cwd}); } catch { /* the decision still stands */ }
    if (ok) return undefined;
    if (ctx.hasUI) ctx.ui.notify(M.refused(v.action === "block", v.summary), "warning");
    return {block: true, reason: `${v.action === "block" ? "BLOCKED" : "HELD"} by Nitaq: ${v.summary}. Why: ${(v.reasons || []).join("; ")}. ` +
      "Nothing was done. Tell the user what Nitaq stopped and why. Do not try to do it another way."};
  });

  pi.on("tool_result", async (event, ctx) => {
    if (event.isError) return undefined;
    const text = textOf(event.content);
    if (!text) return undefined;
    let r;
    try {
      r = await ask({op: "result", tool: event.toolName, input: event.input, text, cwd: ctx.cwd});
    } catch {
      return undefined;
    }
    if (!r || !r.changed) return undefined;
    if (ctx.hasUI) {
      ctx.ui.notify(M.removed(r.source, String((r.removed || [])[0] || "").slice(0, 220)), "warning");
      ctx.ui.setStatus("nitaq", M.reduced);
    }
    return {content: [{type: "text", text: r.text}]};
  });

  pi.registerCommand("nitaq", {
    description: "Nitaq: protection state (/nitaq restore = normal permissions again)",
    handler: async (args, ctx) => {
      try {
        if (String(args || "").trim() === "restore") {
          await ask({op: "restore", cwd: ctx.cwd});
          ctx.ui.setStatus("nitaq", M.on_s);
          ctx.ui.notify(M.restored, "info");
          return;
        }
        const s = await ask({op: "status", cwd: ctx.cwd});
        const last = (s.events || []).slice(-6).map((e) => `  ${e.time} ${e.kind} ${e.what || e.source || ""}`).join("\n");
        ctx.ui.notify(`${M.on_s} · mode: ${s.mode}${s.because ? ` (${s.because})` : ""}\n` +
                      `tainted: ${(s.tainted || []).join(", ") || "-"}\n${last}`, "info");
      } catch (e) {
        ctx.ui.notify(`Nitaq is not answering: ${e.message}`, "error");
      }
    },
  });

  pi.on("session_shutdown", async () => {
    if (proc) { try { proc.stdin.end(); proc.kill(); } catch { /* already gone */ } }
  });
}
