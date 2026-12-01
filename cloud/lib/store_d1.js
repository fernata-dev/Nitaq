// Cloudflare D1 store for the hosted Nitaq MCP server (schema.sql). Approvals are separate rows changed with single
// atomic statements, so an approval on the page never races with the assistant's next call.
const J = (s, d) => { try { return JSON.parse(s); } catch { return d; } };
const row = (r) => r && {id: r.id, mcpHash: r.mcp_hash, adminHash: r.admin_hash, created: r.created, seen: r.seen, calls: r.calls,
                         settings: J(r.settings, {}), state: J(r.state, {})};

export class D1Store {
  constructor(db) { this.db = db; }
  q(sql, ...args) { return this.db.prepare(sql).bind(...args); }
  async create(c) {
    await this.q("INSERT INTO connectors (id, mcp_hash, admin_hash, created, seen, calls, settings, state) VALUES (?, ?, ?, ?, ?, 0, ?, ?)",
                 c.id, c.mcpHash, c.adminHash, c.created, c.seen, JSON.stringify(c.settings), JSON.stringify(c.state)).run();
  }
  async byMcp(h) { return row(await this.q("SELECT * FROM connectors WHERE mcp_hash = ?", h).first()); }
  async byAdmin(id, h) { return row(await this.q("SELECT * FROM connectors WHERE id = ? AND admin_hash = ?", id, h).first()); }
  async touch(id, now) { await this.q("UPDATE connectors SET seen = ?, calls = calls + 1 WHERE id = ?", now, id).run(); }
  async saveState(id, st) { await this.q("UPDATE connectors SET state = ? WHERE id = ?", JSON.stringify(st), id).run(); }
  async saveSettings(id, s) { await this.q("UPDATE connectors SET settings = ? WHERE id = ?", JSON.stringify(s), id).run(); }
  async setMcpHash(id, h) { await this.q("UPDATE connectors SET mcp_hash = ? WHERE id = ?", h, id).run(); }
  async remove(id) {
    await this.db.batch([this.q("DELETE FROM pending WHERE cid = ?", id), this.q("DELETE FROM events WHERE cid = ?", id),
                         this.q("DELETE FROM connectors WHERE id = ?", id)]);
  }
  async resetAll(id, st) {
    await this.db.batch([this.q("DELETE FROM pending WHERE cid = ?", id), this.q("DELETE FROM events WHERE cid = ?", id),
                         this.q("UPDATE connectors SET state = ? WHERE id = ?", JSON.stringify(st), id)]);
  }
  async log(cid, kind, data) {
    const r = await this.q("INSERT INTO events (cid, t, kind, data) VALUES (?, ?, ?, ?) RETURNING n", cid, Date.now(), kind,
                           JSON.stringify(data).slice(0, 4000)).first();
    if (r && r.n % 25 === 0) {
      await this.q("DELETE FROM events WHERE cid = ? AND n < (SELECT n FROM events WHERE cid = ? ORDER BY n DESC LIMIT 1 OFFSET 299)", cid, cid).run();
    }
  }
  async events(cid, since = 0, limit = 100) {
    const {results} = await this.q("SELECT n, t, kind, data FROM events WHERE cid = ? AND n > ? ORDER BY n DESC LIMIT ?", cid, since, limit).all();
    return results.reverse().map((r) => ({n: r.n, t: r.t, kind: r.kind, data: J(r.data, {})}));
  }
  async pendingByFp(cid, fp) {
    const r = await this.q("SELECT rid FROM pending WHERE cid = ? AND fp = ? AND status = 'pending' ORDER BY rid DESC LIMIT 1", cid, fp).first();
    return r ? r.rid : null;
  }
  async addPending(cid, it) {
    const r = await this.q(`INSERT INTO pending (cid, rid, fp, tool, summary, reasons, rules, level, args, status, created)
      SELECT ?, COALESCE(MAX(rid), 0) + 1, ?, ?, ?, ?, ?, ?, ?, 'pending', ? FROM pending WHERE cid = ? RETURNING rid`,
      cid, it.fp, it.tool, it.summary, JSON.stringify(it.reasons), JSON.stringify(it.rules), it.level, it.args || "", Date.now(), cid).first();
    return r.rid;
  }
  async consumeApproval(cid, fp) {
    const r = await this.q(`UPDATE pending SET status = 'used' WHERE rowid = (SELECT rowid FROM pending WHERE cid = ? AND fp = ?
      AND status = 'approved' ORDER BY rid LIMIT 1) RETURNING rid`, cid, fp).first();
    return !!r;
  }
  async listPending(cid, limit = 30) {
    const {results} = await this.q("SELECT rid, tool, summary, reasons, rules, level, args, status, created FROM pending WHERE cid = ? ORDER BY rid DESC LIMIT ?",
                                   cid, limit).all();
    return results.map((r) => ({...r, reasons: J(r.reasons, []), rules: J(r.rules, [])}));
  }
  async decide(cid, rid, approve) {
    const r = await this.q("UPDATE pending SET status = ? WHERE cid = ? AND rid = ? AND status = 'pending' RETURNING rid",
                           approve ? "approved" : "denied", cid, rid).first();
    return !!r;
  }
  async rate(k, limit, windowSec, now) {
    const r = await this.q(`INSERT INTO rate (k, n, until) VALUES (?, 1, ?) ON CONFLICT(k) DO UPDATE SET
      n = CASE WHEN until <= ? THEN 1 ELSE n + 1 END, until = CASE WHEN until <= ? THEN ? ELSE until END RETURNING n`,
      k, now + windowSec * 1000, now, now, now + windowSec * 1000).first();
    return r.n <= limit;
  }
  async cleanup(now) {
    const old = now - 60 * 864e5;
    await this.db.batch([
      this.q("DELETE FROM pending WHERE cid IN (SELECT id FROM connectors WHERE seen < ?)", old),
      this.q("DELETE FROM events WHERE cid IN (SELECT id FROM connectors WHERE seen < ?)", old),
      this.q("DELETE FROM connectors WHERE seen < ?", old),
      this.q("DELETE FROM rate WHERE until < ?", now)]);
  }
}
