// HTTP layer of the hosted Nitaq MCP server (Cloudflare Pages Functions call these with a D1 store; tests with MemStore).
//   POST /mcp/<secret>            MCP Streamable HTTP (JSON responses). The URL is the connector's credential.
//   POST /api/cloud/new           make a connector: returns its MCP URL (once) and its admin key (kept by the page)
//   GET  /api/cloud/c/<id>        state, settings, held actions, log          (header X-Nitaq-Key: <admin key>)
//   POST /api/cloud/c/<id>/settings | decide | restore | reset | rotate | delete
// Only sha256 fingerprints of the MCP secret and the admin key are stored, so the database alone opens nothing.
import {DEFAULT_SETTINGS, Session, cleanSettings, sha256} from "./core.js";
import {newState} from "./guard.js";

const MAX_BODY = 1_000_000;
const CORS = {"access-control-allow-origin": "*", "access-control-allow-methods": "POST, GET, DELETE, OPTIONS",
              "access-control-allow-headers": "content-type, accept, authorization, mcp-protocol-version, mcp-session-id, last-event-id",
              "access-control-expose-headers": "mcp-session-id", "access-control-max-age": "86400"};
const NOSTORE = {"cache-control": "no-store", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer"};

const json = (obj, status = 200, extra = {}) => new Response(JSON.stringify(obj), {status, headers: {"content-type": "application/json; charset=utf-8", ...NOSTORE, ...extra}});
const rpcError = (id, code, message, status = 200) => json({jsonrpc: "2.0", id, error: {code, message}}, status, CORS);

function token(bytes) {
  const b = crypto.getRandomValues(new Uint8Array(bytes));
  return btoa(String.fromCharCode(...b)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
const newId = () => [...crypto.getRandomValues(new Uint8Array(10))].map((b) => "abcdefghjkmnpqrstuvwxyz23456789"[b % 31]).join("");

async function body(request) {
  const len = +(request.headers.get("content-length") || 0);
  if (len > MAX_BODY) throw new Error("too large");
  const t = await request.text();
  if (t.length > MAX_BODY) throw new Error("too large");
  return t ? JSON.parse(t) : {};
}

export async function handleMcp(request, store, {env = {}, fetcher} = {}) {
  const url = new URL(request.url);
  if (request.method === "OPTIONS") return new Response(null, {status: 204, headers: CORS});
  const m = url.pathname.match(/^\/mcp\/([A-Za-z0-9_-]{20,100})\/?$/);
  if (!m) return json({error: "Nitaq MCP URLs look like /mcp/<secret>. Make yours at /connect/."}, 404, CORS);
  if (request.method === "GET") return new Response("This MCP server answers POST requests only (no server-sent stream).",
                                                    {status: 405, headers: {...CORS, allow: "POST, DELETE, OPTIONS"}});
  if (request.method === "DELETE") return new Response(null, {status: 204, headers: CORS});
  if (request.method !== "POST") return new Response(null, {status: 405, headers: {...CORS, allow: "POST, DELETE, OPTIONS"}});
  const conn = await store.byMcp(await sha256(m[1]));
  if (!conn) return rpcError(null, -32001, "unknown Nitaq connector (deleted, or its link was replaced on the Nitaq page)", 404);
  const now = Date.now();
  if (!(await store.rate(`mcp:${conn.id}`, +(env.NITAQ_RATE_HOUR || 900), 3600, now))) {
    return rpcError(null, -32002, "too many requests for this connector this hour", 429);
  }
  let msg;
  try { msg = await body(request); } catch { return rpcError(null, -32700, "parse error", 400); }
  const page = `${url.origin}/connect/`;
  const s = new Session({store, conn, page, env, fetcher});
  const before = JSON.stringify(s.st);
  const out = [];
  for (const one of Array.isArray(msg) ? msg.slice(0, 20) : [msg]) {
    const r = await s.rpc(one);
    if (r) out.push(r);
  }
  const after = JSON.stringify(s.st);
  if (after !== before) await store.saveState(conn.id, s.st);
  await store.touch(conn.id, now);
  if (!out.length) return new Response(null, {status: 202, headers: CORS});
  return json(Array.isArray(msg) ? out : out[0], 200, CORS);
}

export async function handleApi(request, store, {env = {}} = {}) {
  const url = new URL(request.url);
  const origin = request.headers.get("origin");
  if (origin && origin !== url.origin) return json({error: "cross-site requests are refused"}, 403);
  if (request.method === "POST" && !(request.headers.get("content-type") || "").includes("application/json")) {
    return json({error: "send JSON"}, 415);
  }
  const now = Date.now();
  try {
    if (url.pathname === "/api/cloud/new" && request.method === "POST") {
      const ip = request.headers.get("cf-connecting-ip") || "local";
      if (!(await store.rate(`new:${ip}`, +(env.NITAQ_NEW_HOUR || 12), 3600, now))) return json({error: "too many new connectors from this network; try later"}, 429);
      const id = newId(), secret = token(32), key = token(24);
      await store.create({id, mcpHash: await sha256(secret), adminHash: await sha256(key), created: now, seen: now,
                          settings: {...DEFAULT_SETTINGS}, state: newState()});
      await store.log(id, "created", {});
      if (Math.random() < 0.05) await store.cleanup(now);
      return json({id, key, mcp_url: `${url.origin}/mcp/${secret}`, settings: DEFAULT_SETTINGS});
    }
    const m = url.pathname.match(/^\/api\/cloud\/c\/([a-z2-9]{10})(?:\/(settings|decide|restore|reset|rotate|delete))?\/?$/);
    if (!m) return json({error: "not found"}, 404);
    const key = request.headers.get("x-nitaq-key") || "";
    const conn = key.length >= 20 ? await store.byAdmin(m[1], await sha256(key)) : null;
    if (!conn) return json({error: "unknown connector or wrong key"}, 404);
    const act = m[2];
    if (!act && request.method === "GET") {
      const since = Math.max(0, +(url.searchParams.get("since") || 0) || 0);
      const st = conn.state || {};
      return json({id: conn.id, settings: {...DEFAULT_SETTINGS, ...conn.settings}, mode: st.mode || "normal", because: st.because || "",
                   tainted: Object.keys(st.tainted || {}).slice(0, 30), outbox: st.outbox || [], hidden_tools: st.up_hidden || {},
                   pending: await store.listPending(conn.id), events: await store.events(conn.id, since, 120),
                   calls: conn.calls, created: conn.created, seen: conn.seen});
    }
    if (request.method !== "POST") return json({error: "method not allowed"}, 405);
    const b = await body(request);
    if (act === "settings") {
      let s;
      try { s = cleanSettings(b, conn.settings, url.origin); } catch (e) { return json({error: e.message}, 400); }
      await store.saveSettings(conn.id, s);
      await store.log(conn.id, "settings", {what: `backend ${s.backend}, mode ${s.mode}`});
      return json({settings: s});
    }
    if (act === "decide") {
      const ok = await store.decide(conn.id, +b.rid, !!b.approve);
      if (ok) await store.log(conn.id, b.approve ? "approved" : "denied", {request: +b.rid});
      return json({ok});
    }
    if (act === "restore") {
      const st = {...newState(), ...conn.state, mode: "normal", because: ""};
      await store.saveState(conn.id, st);
      await store.log(conn.id, "restored", {});
      return json({ok: true});
    }
    if (act === "reset") {
      await store.resetAll(conn.id, newState());
      await store.log(conn.id, "reset", {});
      return json({ok: true});
    }
    if (act === "rotate") {
      const secret = token(32);
      await store.setMcpHash(conn.id, await sha256(secret));
      await store.log(conn.id, "new-link", {});
      return json({mcp_url: `${url.origin}/mcp/${secret}`});
    }
    if (act === "delete") {
      await store.remove(conn.id);
      return json({ok: true});
    }
    return json({error: "not found"}, 404);
  } catch (e) {
    return json({error: String(e && e.message || e).slice(0, 200)}, 400);
  }
}
