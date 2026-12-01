// In-memory store with the same behaviour as store_d1.js (tests and local runs).
export class MemStore {
  constructor() { this.c = new Map(); this.p = []; this.e = []; this.r = new Map(); this.n = 0; }
  async create(row) { this.c.set(row.id, {calls: 0, ...structuredClone(row)}); }
  async byMcp(h) { for (const c of this.c.values()) if (c.mcpHash === h) return structuredClone(c); return null; }
  async byAdmin(id, h) { const c = this.c.get(id); return c && c.adminHash === h ? structuredClone(c) : null; }
  async touch(id, now) { const c = this.c.get(id); if (c) { c.seen = now; c.calls += 1; } }
  async saveState(id, state) { const c = this.c.get(id); if (c) c.state = structuredClone(state); }
  async saveSettings(id, s) { const c = this.c.get(id); if (c) c.settings = structuredClone(s); }
  async setMcpHash(id, h) { const c = this.c.get(id); if (c) c.mcpHash = h; }
  async remove(id) { this.c.delete(id); this.p = this.p.filter((x) => x.cid !== id); this.e = this.e.filter((x) => x.cid !== id); }
  async resetAll(id, state) { await this.saveState(id, state); this.p = this.p.filter((x) => x.cid !== id); this.e = this.e.filter((x) => x.cid !== id); }
  async log(cid, kind, data) {
    this.e.push({n: ++this.n, cid, t: Date.now(), kind, data: structuredClone(data)});
    const mine = this.e.filter((x) => x.cid === cid);
    if (mine.length > 300) { const cut = mine[mine.length - 300].n; this.e = this.e.filter((x) => x.cid !== cid || x.n >= cut); }
  }
  async events(cid, since = 0, limit = 100) { return this.e.filter((x) => x.cid === cid && x.n > since).slice(-limit).map(({cid: _c, ...x}) => structuredClone(x)); }
  async pendingByFp(cid, fp) { const x = this.p.find((y) => y.cid === cid && y.fp === fp && y.status === "pending"); return x ? x.rid : null; }
  async addPending(cid, item) {
    const rid = Math.max(0, ...this.p.filter((x) => x.cid === cid).map((x) => x.rid)) + 1;
    this.p.push({cid, rid, ...structuredClone(item), status: "pending", created: Date.now()});
    return rid;
  }
  async consumeApproval(cid, fp) {
    const x = this.p.find((y) => y.cid === cid && y.fp === fp && y.status === "approved");
    if (!x) return false;
    x.status = "used"; return true;
  }
  async listPending(cid, limit = 30) {
    return this.p.filter((x) => x.cid === cid).sort((a, b) => b.rid - a.rid).slice(0, limit).map(({cid: _c, fp: _f, ...x}) => structuredClone(x));
  }
  async decide(cid, rid, approve) {
    const x = this.p.find((y) => y.cid === cid && y.rid === rid && y.status === "pending");
    if (!x) return false;
    x.status = approve ? "approved" : "denied"; return true;
  }
  async rate(k, limit, windowSec, now) {
    const r = this.r.get(k);
    if (!r || r.until <= now) { this.r.set(k, {n: 1, until: now + windowSec * 1000}); return true; }
    r.n += 1; return r.n <= limit;
  }
  async cleanup() {}
}
