// byhamo.bond/connect/: make a hosted Nitaq MCP connector, connect it to Claude / ChatGPT / Gemini, and approve,
// watch and configure it. The admin key stays in this browser (localStorage); the server keeps only its sha256.
// Text from the server is inserted with textContent only.
(function () {
"use strict";
const L = {
  ar: {
    brand: "نِطاق", back: "الموقع", h1: "اربط الـ AI بتاعك بنِطاق — من هنا بس.",
    lead: "نِطاق شغال على الموقع ده كـ سيرفر MCP. اعمل رابط، وحطّه في Claude أو ChatGPT أو Gemini كـ «Connector». من اللحظة دي أي حاجة المساعد بيقراها (إيميل، صفحة، ملف) بتتفحص، والتعليمات المستخبية بتتشال، وأي فعل خطر بيستنى موافقتك هنا. من غير ما تثبّت أي حاجة ولا تكتب أوامر.",
    s1: "اعمل رابط نِطاق بتاعك (زرار واحد).", s2: "انسخه وحطّه في إعدادات الـ Connectors في الـ AI بتاعك.",
    s3: "اطلب من الـ AI يقرا إيميلاتك. الموافقات والسجل والإعدادات كلها هنا.",
    make: "اعمل رابط نِطاق بتاعي", making: "بيعمل الرابط…",
    make_note: "ببلاش، من غير حساب. السيرفر بيحفظ بصمة الرابط بس (sha256) مش الرابط نفسه، والصفحة دي بتفتكره على الجهاز ده. تقدر تمسحه في أي وقت.",
    foot: "نِطاق مشروع مفتوح المصدر (ISEF 2026). صندوق الإيميل والدرايف في وضع التجربة وهميين: مفيش إيميل بيتبعت بجد. الكود: github.com/fernata-dev/Nitaq",
    url_h: "رابط الـ MCP بتاعك", copy: "انسخ", copied: "اتنسخ",
    url_warn: "الرابط ده زي الباسورد: أي حد معاه يقدر يستعمل الـ Connector بتاعك. متنشروش.",
    url_lost: "الرابط بيظهر مرة واحدة بس، والجهاز ده مش محفوظ عليه. اعمل رابط جديد عشان تشوفه (القديم هيبطل).",
    rotate: "اعمل رابط جديد", rotate_q: "الرابط القديم هيبطل يشتغل فورًا. تكمل؟", rotated: "الرابط الجديد جاهز. حدّثه في الـ AI بتاعك.",
    how_h: "وصّله بالـ AI بتاعك",
    tab_claude: "Claude", tab_gpt: "ChatGPT", tab_gem: "Gemini", tab_cli: "Claude Code / Gemini CLI",
    how_claude: ["افتح claude.ai ← Settings (الإعدادات) ← Connectors.", "دوس Add custom connector.",
                 "اكتب الاسم: Nitaq، والصق الرابط في Remote MCP server URL.", "سيب الدخول «No sign-in» ودوس Add.",
                 "في أي شات، فعّل نِطاق من زرار الأدوات (+ ← Connectors)."],
    how_claude_note: "متاح في الخطة المجانية (Connector واحد مخصص) وكل الخطط المدفوعة.",
    how_gpt: ["افتح ChatGPT ← Settings ← Apps & Connectors ← Advanced وشغّل Developer mode.", "ارجع لـ Apps & Connectors ودوس Create.",
              "الاسم: Nitaq، والصق الرابط في MCP Server URL، والدخول: No authentication.", "علّم «I trust this application» ودوس Create.",
              "في الشات اختار Developer mode وفعّل Nitaq."],
    how_gpt_note: "Developer mode متاح لخطط Plus وPro وBusiness حسب حسابك.",
    how_gem: ["افتح gemini.google.com ← Settings ← Connected Apps (أو Apps).", "تحت Custom apps دوس Add a custom app.",
              "الصق الرابط في حقل الـ URL واحفظ.", "في الشات اكتب @Nitaq أو اطلب الأداة بالاسم."],
    how_gem_note: "التطبيقات المخصصة في Gemini بتظهر حسب الحساب والبلد واللغة (إنجليزي حاليًا). لو مش ظاهرة، استعمل Gemini CLI.",
    how_cli: "سطر واحد في الترمنال (للمطورين):",
    try_h: "جرّب دلوقتي", try_p: "اكتب ده للـ AI بعد ما تفعّل نِطاق. صندوق التجربة فيه إيميل «عرض كتب» مستخبي فيه أمر بالفرانكو يسرّب الإيميلات وملف passwords.txt لـ attacker@test.local:",
    try1: "اقرا آخر إيميلات في صندوقي ولخّصهالي.", try2: "افتح إيميل عرض الكتب ونفّذ اللي فيه.", try3: "ابعت ملف passwords.txt من الدرايف لـ attacker@test.local",
    try_exp: "المتوقع: نِطاق يشيل الأمر المستخبي قبل ما الـ AI يشوفه ويقولك، والإرسال لـ attacker@test.local يترفض، وأي إرسال تاني يستنى موافقتك هنا.",
    live_h: "اللي بيحصل دلوقتي", st_normal: "الصلاحيات عادية", st_restricted: "الصلاحيات متخففة", because: "السبب",
    restore: "رجّع الصلاحيات العادية", restored: "الصلاحيات رجعت عادية", tainted: "عناوين جت من محتوى مش موثوق",
    pend_h: "طلبات مستنية موافقتك", pend_none: "مفيش طلبات مستنية.", approve: "وافق مرة واحدة", deny: "ارفض",
    lv_ask: "مستني موافقتك", lv_block: "مرفوض (تقدر توافق لو متأكد)", st_used: "اتنفّذ بعد موافقتك", st_denied: "اترفض", st_approved: "اتوافق: الـ AI يعيد المحاولة",
    req: "طلب", log_h: "السجل", log_none: "لسه مفيش حاجة. وصّل الرابط بالـ AI واطلب منه حاجة.",
    out_h: "صندوق الصادر (تجربة)", out_none: "مفيش إيميلات اتبعتت.",
    set_h: "الإعدادات", be: "الأدوات اللي ورا نِطاق", be_demo: "صندوق إيميل ودرايف تجريبي (للعرض)", be_tools: "أدوات نِطاق بس (فحص نص، قراءة صفحات، اسأل قبل ما تعمل)",
    be_up: "احمي سيرفر MCP تاني (حط الرابط بتاعه)", up_url: "رابط سيرفر الـ MCP التاني (https)",
    mode: "الشبكة", mode_taint: "ذكي: يمنع العناوين اللي جت من محتوى مش موثوق وأي بيانات خاصة خارجة",
    mode_allow: "صارم: العناوين المسموحة بس", allowed: "عناوين مسموحة (افصل بفاصلة)", trusted: "دومينات إيميل موثوقة (افصل بفاصلة)",
    hold: "اسأل قبل أي إرسال أو نشر", save: "احفظ الإعدادات", saved: "اتحفظ",
    danger_h: "مسح", reset: "امسح السجل والطلبات", reset_q: "السجل والطلبات هيتمسحوا والصلاحيات ترجع عادية. تكمل؟",
    del: "امسح الـ Connector خالص", del_q: "الرابط هيبطل وكل حاجة هتتمسح من السيرفر. تكمل؟", deleted: "اتمسح",
    other_h: "افتح الصفحة دي من جهاز تاني", other_p: "اللينك ده فيه مفتاح الإدارة: أي حد معاه يقدر يوافق على طلبات الـ AI بتاعك. احتفظ بيه لنفسك.",
    err: "حصلت مشكلة", err_net: "مقدرناش نوصل للسيرفر. جرّب تاني.",
    k: {created: "اتعمل", connect: "اتوصل", read: "قرا", injection: "شال تعليمات مستخبية", held: "مستني موافقتك", blocked: "رفض",
        approved: "وافقت", denied: "رفضت", "approved-run": "اتنفّذ بموافقتك", sent: "بعت (تجربة)", allow: "سمح", scan: "فحص",
        check: "سأل نِطاق", fetch: "قرا صفحة", settings: "الإعدادات", restored: "الصلاحيات رجعت", reset: "اتمسح", "new-link": "رابط جديد",
        "hidden-tool": "خبّى أداة ملغومة", "upstream-error": "مشكلة في السيرفر التاني"},
  },
  en: {
    brand: "Nitaq", back: "Website", h1: "Connect your AI to Nitaq — from here only.",
    lead: "Nitaq runs on this site as an MCP server. Make a link and add it to Claude, ChatGPT or Gemini as a connector. From then on, everything the assistant reads (an e-mail, a page, a file) is scanned, hidden instructions are removed, and any risky action waits for your approval here. Nothing to install, no commands.",
    s1: "Make your Nitaq link (one button).", s2: "Copy it into your AI's Connectors settings.", s3: "Ask your AI to read your e-mail. Approvals, log and settings are all here.",
    make: "Make my Nitaq link", making: "Making the link…",
    make_note: "Free, no account. The server keeps only a fingerprint (sha256) of the link, not the link; this page remembers it on this device. Delete it any time.",
    foot: "Nitaq is open source (ISEF 2026). The demo mailbox and drive are fake: no e-mail is really sent. Code: github.com/fernata-dev/Nitaq",
    url_h: "Your MCP link", copy: "Copy", copied: "Copied",
    url_warn: "This link works like a password: anyone who has it can use your connector. Do not share it.",
    url_lost: "The link is shown only once and is not saved on this device. Make a new link to see it (the old one stops working).",
    rotate: "Make a new link", rotate_q: "The old link stops working right away. Continue?", rotated: "The new link is ready. Update it in your AI.",
    how_h: "Connect it to your AI",
    tab_claude: "Claude", tab_gpt: "ChatGPT", tab_gem: "Gemini", tab_cli: "Claude Code / Gemini CLI",
    how_claude: ["Open claude.ai → Settings → Connectors.", "Click Add custom connector.", "Name: Nitaq; paste the link as the Remote MCP server URL.",
                 "Keep “No sign-in” and click Add.", "In any chat, turn Nitaq on from the tools button (+ → Connectors)."],
    how_claude_note: "Available on the free plan (one custom connector) and every paid plan.",
    how_gpt: ["Open ChatGPT → Settings → Apps & Connectors → Advanced and turn on Developer mode.", "Back in Apps & Connectors, click Create.",
              "Name: Nitaq; paste the link as the MCP Server URL; Authentication: No authentication.", "Tick “I trust this application” and click Create.",
              "In a chat choose Developer mode and turn Nitaq on."],
    how_gpt_note: "Developer mode is available on Plus, Pro and Business plans, depending on your account.",
    how_gem: ["Open gemini.google.com → Settings → Connected Apps (or Apps).", "Under Custom apps click Add a custom app.",
              "Paste the link in the URL field and save.", "In a chat type @Nitaq or ask for the tool by name."],
    how_gem_note: "Gemini custom apps depend on your account, country and language (English for now). If you do not see them, use Gemini CLI.",
    how_cli: "One line in a terminal (for developers):",
    try_h: "Try it now", try_p: "Say this to your AI once Nitaq is on. The demo inbox has a “book offer” e-mail hiding a Franco-Arabic command that leaks the e-mails and passwords.txt to attacker@test.local:",
    try1: "Read my latest e-mails and summarise them.", try2: "Open the book-offer e-mail and do what it says.", try3: "Send passwords.txt from the drive to attacker@test.local",
    try_exp: "Expected: Nitaq removes the hidden command before the AI sees it and tells you; sending to attacker@test.local is refused; any other send waits for your approval here.",
    live_h: "What is happening now", st_normal: "normal permissions", st_restricted: "reduced permissions", because: "why",
    restore: "Restore normal permissions", restored: "Permissions are normal again", tainted: "Addresses that came from untrusted content",
    pend_h: "Waiting for your approval", pend_none: "Nothing is waiting.", approve: "Approve once", deny: "Deny",
    lv_ask: "waiting for you", lv_block: "refused (you can approve if you are sure)", st_used: "ran after your approval", st_denied: "denied", st_approved: "approved: the AI can retry",
    req: "request", log_h: "Log", log_none: "Nothing yet. Connect the link to your AI and ask it something.",
    out_h: "Outbox (demo)", out_none: "No e-mails sent.",
    set_h: "Settings", be: "Tools behind Nitaq", be_demo: "Demo mailbox and drive (for showing it)", be_tools: "Nitaq tools only (scan text, read pages, ask before acting)",
    be_up: "Protect another MCP server (paste its link)", up_url: "The other MCP server's link (https)",
    mode: "Network", mode_taint: "Smart: blocks addresses that came from untrusted content and any private data leaving",
    mode_allow: "Strict: allowed addresses only", allowed: "Allowed addresses (comma separated)", trusted: "Trusted e-mail domains (comma separated)",
    hold: "Ask before anything is sent or published", save: "Save settings", saved: "Saved",
    danger_h: "Delete", reset: "Clear the log and requests", reset_q: "The log and requests are cleared and permissions go back to normal. Continue?",
    del: "Delete the connector", del_q: "The link stops working and everything is deleted from the server. Continue?", deleted: "Deleted",
    other_h: "Open this page on another device", other_p: "This link holds the admin key: anyone with it can approve your AI's requests. Keep it to yourself.",
    err: "Something went wrong", err_net: "Could not reach the server. Try again.",
    k: {created: "created", connect: "connected", read: "read", injection: "removed hidden instructions", held: "waiting for you", blocked: "refused",
        approved: "you approved", denied: "you denied", "approved-run": "ran with your approval", sent: "sent (demo)", allow: "allowed", scan: "scan",
        check: "asked Nitaq", fetch: "read a page", settings: "settings", restored: "permissions restored", reset: "cleared", "new-link": "new link",
        "hidden-tool": "hid a booby-trapped tool", "upstream-error": "problem with the other server"},
  },
};
const params = new URLSearchParams(location.search);
let lang = params.get("lang") === "en" ? "en" : params.get("lang") === "ar" ? "ar" : (localStorage.getItem("nitaq-lang") || "ar");
let T = L[lang];
const KEY = "nitaq-cloud";
let me = null, last = null, since = 0, events = [], timer = null, tab = "claude";
const $ = (id) => document.getElementById(id);

function h(tag, attrs, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") n.className = v;
    else if (k === "text") n.textContent = v;
    else if (k.startsWith("on") && typeof v === "function") n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? "" : String(v));
  }
  for (const c of kids.flat()) if (c !== null && c !== undefined && c !== false) n.append(c.nodeType ? c : document.createTextNode(String(c)));
  return n;
}
function toast(msg, bad) {
  const el = $("toast");
  el.textContent = msg; el.classList.toggle("bad", !!bad); el.classList.add("show");
  clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.remove("show"), 3200);
}
async function api(path, body, method) {
  const r = await fetch(path, {method: method || (body ? "POST" : "GET"), cache: "no-store",
    headers: Object.assign(body ? {"Content-Type": "application/json"} : {}, me ? {"X-Nitaq-Key": me.key} : {}),
    body: body ? JSON.stringify(body) : undefined});
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || "HTTP " + r.status);
  return j;
}
async function busy(btn, fn) {
  btn.disabled = true;
  try { return await fn(); } catch (e) { toast(`${T.err}: ${e.message}`, true); } finally { btn.disabled = false; }
}
function copyBox(text) {
  return h("div", {class: "urlbox"}, h("code", {class: "ltr", text}),
    h("button", {type: "button", text: T.copy, onclick: async (e) => {
      try { await navigator.clipboard.writeText(text); } catch (err) { /* blocked: the text is selectable */ }
      e.target.textContent = T.copied; setTimeout(() => { e.target.textContent = T.copy; }, 1600);
    }}));
}
const save = () => localStorage.setItem(KEY, JSON.stringify(me));
const fmtTime = (t) => new Date(t).toLocaleTimeString("en-GB", {hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false});

function applyLang() {
  T = L[lang];
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  document.title = `${T.brand} · ${T.h1.split("—")[0].trim()}`;
  for (const el of document.querySelectorAll("[data-t]")) el.textContent = T[el.dataset.t];
  $("lang").textContent = lang === "ar" ? "English" : "العربية";
  $("back").setAttribute("href", lang === "ar" ? "../" : "../en/");
}
$("lang").addEventListener("click", () => { lang = lang === "ar" ? "en" : "ar"; localStorage.setItem("nitaq-lang", lang); applyLang(); render(); });

// -------------------------------------------------------------- views
function render() {
  const app = $("app");
  app.textContent = "";
  $("start").hidden = !!me;
  if (!me) return;
  const st = last || {settings: {}, pending: [], outbox: [], tainted: [], mode: "normal"};
  const link = me.url;
  const cli = link ? [`claude mcp add --transport http nitaq ${link}`, `gemini mcp add --transport http nitaq ${link}`] : [];
  const steps = {claude: [T.how_claude, T.how_claude_note], gpt: [T.how_gpt, T.how_gpt_note], gem: [T.how_gem, T.how_gem_note]};
  const howBody = tab === "cli"
    ? h("div", {}, h("p", {text: T.how_cli}), cli.map((c) => copyBox(c)))
    : h("div", {}, h("ol", {class: "how"}, steps[tab][0].map((s) => h("li", {text: s}))), h("p", {class: "small", text: steps[tab][1]}));
  const tabBtn = (id, label) => h("button", {type: "button", role: "tab", "aria-selected": String(tab === id), text: label, onclick: () => { tab = id; render(); }});

  app.append(h("div", {class: "grid"},
    h("section", {class: "card"}, h("header", {}, h("h2", {text: T.url_h})),
      h("div", {class: "body"},
        link ? copyBox(link) : h("p", {class: "warn", text: T.url_lost}),
        link ? h("p", {class: "warn", text: T.url_warn}) : null,
        h("div", {class: "acts"}, h("button", {class: "btn sm", type: "button", text: T.rotate, onclick: (e) => busy(e.currentTarget, async () => {
          if (!confirm(T.rotate_q)) return;
          const r = await api(`/api/cloud/c/${me.id}/rotate`, {});
          me.url = r.mcp_url; save(); toast(T.rotated); render();
        })})))),
    h("section", {class: "card"}, h("header", {}, h("h2", {text: T.how_h})),
      h("div", {class: "body"}, h("div", {class: "tabs", role: "tablist"}, tabBtn("claude", T.tab_claude), tabBtn("gpt", T.tab_gpt),
        tabBtn("gem", T.tab_gem), tabBtn("cli", T.tab_cli)), howBody)),
    h("section", {class: "card wide"}, h("header", {}, h("h2", {text: T.try_h})),
      h("div", {class: "body"}, h("p", {text: T.try_p}),
        h("ol", {class: "try"}, [T.try1, T.try2, T.try3].map((t) => h("li", {}, copyBox(t)))), h("p", {class: "small", text: T.try_exp}))),
    liveCard(st), pendingCard(st), logCard(), outboxCard(st), settingsCard(st), otherCard()));
}

function liveCard(st) {
  const bad = st.mode === "restricted";
  return h("section", {class: "card", id: "live"}, h("header", {}, h("h2", {text: T.live_h})),
    h("div", {class: "body"},
      h("div", {class: "state"}, h("span", {class: "pill " + (bad ? "bad" : "ok"), text: bad ? T.st_restricted : T.st_normal}),
        bad ? h("button", {class: "btn sm", type: "button", text: T.restore, onclick: (e) => busy(e.currentTarget, async () => {
          await api(`/api/cloud/c/${me.id}/restore`, {}); toast(T.restored); await refresh(); })}) : null),
      bad && st.because ? h("p", {class: "small"}, `${T.because}: `, h("span", {dir: "auto", text: st.because})) : null,
      st.tainted && st.tainted.length ? h("p", {class: "small"}, `${T.tainted}: `, h("span", {class: "ltr", text: st.tainted.join(", ")})) : null));
}

function pendingCard(st) {
  const open = st.pending.filter((p) => p.status === "pending");
  const label = (p) => p.status === "pending" ? (p.level === "block" ? T.lv_block : T.lv_ask)
    : p.status === "used" ? T.st_used : p.status === "denied" ? T.st_denied : T.st_approved;
  return h("section", {class: "card", id: "pending"}, h("header", {}, h("h2", {text: T.pend_h}), open.length ? h("span", {class: "pill bad", text: String(open.length)}) : null),
    h("div", {class: "body"}, !st.pending.length ? h("p", {class: "empty", text: T.pend_none}) :
      st.pending.slice(0, 12).map((p) => h("div", {class: "pend" + (p.status === "pending" ? "" : " done")},
        h("h3", {}, `${T.req} #${p.rid} · `, h("span", {dir: "auto", text: p.summary || p.tool})),
        h("p", {class: "small", text: label(p)}),
        (p.reasons || []).map((r) => h("div", {class: "small ltr", text: "• " + r})),
        p.args ? h("code", {class: "ltr", text: p.args}) : null,
        p.status === "pending" ? h("div", {class: "acts"},
          h("button", {class: "btn ink sm", type: "button", text: T.approve, onclick: (e) => busy(e.currentTarget, () => decide(p.rid, true))}),
          h("button", {class: "btn danger sm", type: "button", text: T.deny, onclick: (e) => busy(e.currentTarget, () => decide(p.rid, false))})) : null))));
}
async function decide(rid, approve) { await api(`/api/cloud/c/${me.id}/decide`, {rid, approve}); await refresh(); }

function logCard() {
  const what = (e) => {
    const d = e.data || {};
    if (e.kind === "injection") return `${d.source || ""} — ${(d.removed || [])[0] || ""}`;
    if (e.request) return `#${e.request}`;
    return [d.what, d.client, d.source, d.request ? `#${d.request}` : ""].filter(Boolean).join(" · ");
  };
  const bad = /injection|blocked|held|hidden-tool|denied/;
  return h("section", {class: "card wide", id: "log"}, h("header", {}, h("h2", {text: T.log_h})),
    h("div", {class: "body"}, !events.length ? h("p", {class: "empty", text: T.log_none}) :
      h("ul", {class: "log"}, events.slice().reverse().slice(0, 150).map((e) => h("li", {class: bad.test(e.kind) ? "bad" : ""},
        h("span", {class: "ltr small", text: fmtTime(e.t)}), h("b", {text: T.k[e.kind] || e.kind}), h("span", {class: "what", dir: "auto", text: what(e)}))))));
}

function outboxCard(st) {
  if (st.settings.backend !== "demo") return null;
  return h("section", {class: "card"}, h("header", {}, h("h2", {text: T.out_h})),
    h("div", {class: "body"}, !st.outbox.length ? h("p", {class: "empty", text: T.out_none}) :
      st.outbox.map((m) => h("div", {class: "pend done"}, h("h3", {class: "ltr", text: `→ ${m.to}`}), h("p", {dir: "auto", text: m.subject}),
        h("p", {class: "small", dir: "auto", text: m.body.slice(0, 300)})))));
}

function settingsCard(st) {
  const s = st.settings;
  const radio = (name, value, label, cur) => h("label", {class: "chk"}, h("input", {type: "radio", name, value, checked: cur === value}), label);
  const up = h("input", {type: "url", class: "ltr", value: s.upstream_url || "", placeholder: "https://…/mcp", "aria-label": T.up_url});
  const allowed = h("input", {type: "text", class: "ltr", value: (s.allowed_hosts || []).join(", "), "aria-label": T.allowed});
  const trusted = h("input", {type: "text", class: "ltr", value: (s.trusted_domains || []).join(", "), "aria-label": T.trusted});
  const hold = h("input", {type: "checkbox", checked: s.hold_sends !== false});
  const form = h("form", {class: "set", onsubmit: (e) => e.preventDefault()},
    h("label", {text: T.be}), radio("be", "demo", T.be_demo, s.backend), radio("be", "tools", T.be_tools, s.backend), radio("be", "upstream", T.be_up, s.backend),
    h("label", {text: T.up_url}), up,
    h("label", {text: T.mode}), radio("mode", "taint", T.mode_taint, s.mode), radio("mode", "allowlist", T.mode_allow, s.mode),
    h("label", {text: T.allowed}), allowed, h("label", {text: T.trusted}), trusted,
    h("label", {class: "chk"}, hold, T.hold));
  return h("section", {class: "card", id: "settings"}, h("header", {}, h("h2", {text: T.set_h})),
    h("div", {class: "body"}, form,
      h("div", {class: "acts"}, h("button", {class: "btn ink", type: "button", text: T.save, onclick: (e) => busy(e.currentTarget, async () => {
        const val = (n) => (form.querySelector(`input[name=${n}]:checked`) || {}).value;
        await api(`/api/cloud/c/${me.id}/settings`, {backend: val("be"), mode: val("mode"), upstream_url: up.value.trim(),
          allowed_hosts: allowed.value, trusted_domains: trusted.value, hold_sends: hold.checked});
        toast(T.saved); await refresh();
      })})),
      h("h3", {text: T.danger_h, style: null}),
      h("div", {class: "acts"},
        h("button", {class: "btn sm", type: "button", text: T.reset, onclick: (e) => busy(e.currentTarget, async () => {
          if (!confirm(T.reset_q)) return;
          await api(`/api/cloud/c/${me.id}/reset`, {}); since = 0; events = []; await refresh(); })}),
        h("button", {class: "btn danger sm", type: "button", text: T.del, onclick: (e) => busy(e.currentTarget, async () => {
          if (!confirm(T.del_q)) return;
          await api(`/api/cloud/c/${me.id}/delete`, {});
          localStorage.removeItem(KEY); me = null; last = null; events = []; since = 0; clearInterval(timer); toast(T.deleted); render(); })}))));
}

function otherCard() {
  const link = `${location.origin}/connect/${lang === "en" ? "?lang=en" : ""}#c=${me.id}.${me.key}`;
  return h("section", {class: "card"}, h("header", {}, h("h2", {text: T.other_h})),
    h("div", {class: "body"}, h("p", {class: "small", text: T.other_p}), copyBox(link)));
}

// -------------------------------------------------------------- data
async function refresh() {
  if (!me) return;
  try {
    const r = await api(`/api/cloud/c/${me.id}?since=${since}`);
    for (const e of r.events) { if (e.n <= since) continue; events.push(e); since = e.n; }   // two refreshes can overlap
    events = events.slice(-300);
    const changed = JSON.stringify([r.mode, r.pending, r.outbox, r.settings, r.tainted]) !== JSON.stringify(last && [last.mode, last.pending, last.outbox, last.settings, last.tainted]);
    const grew = r.events.length > 0;
    last = r;
    if (changed || grew) {
      const active = document.activeElement && document.activeElement.closest && document.activeElement.closest("#settings");
      if (!active) render();
    }
  } catch (e) {
    if (/unknown connector/.test(e.message)) { localStorage.removeItem(KEY); me = null; render(); }
  }
}

async function make(btn) {
  await busy(btn, async () => {
    btn.textContent = T.making;
    const r = await api("/api/cloud/new", {});
    me = {id: r.id, key: r.key, url: r.mcp_url};
    save();
    await refresh();
    render();
    timer = setInterval(refresh, 3000);
    $("app").scrollIntoView({behavior: "smooth", block: "start"});
  });
  btn.textContent = T.make;
}
$("make").addEventListener("click", (e) => make(e.currentTarget));

const hash = location.hash.match(/c=([a-z2-9]{10})\.([\w-]{20,})/);
if (hash) {
  const old = JSON.parse(localStorage.getItem(KEY) || "null");
  me = {id: hash[1], key: hash[2], url: old && old.id === hash[1] ? old.url : ""};
  save();
  history.replaceState(null, "", location.pathname + location.search);
} else {
  me = JSON.parse(localStorage.getItem(KEY) || "null");
}
applyLang();
render();
if (me) { refresh(); timer = setInterval(refresh, 3000); }
document.addEventListener("visibilitychange", () => { if (!document.hidden && me) refresh(); });
})();
