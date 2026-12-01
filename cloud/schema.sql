-- Hosted Nitaq MCP server (Cloudflare D1). Only fingerprints (sha256) of the MCP secret and the admin key are stored.
CREATE TABLE IF NOT EXISTS connectors (
  id TEXT PRIMARY KEY, mcp_hash TEXT NOT NULL UNIQUE, admin_hash TEXT NOT NULL,
  created INTEGER NOT NULL, seen INTEGER NOT NULL, calls INTEGER NOT NULL DEFAULT 0,
  settings TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pending (
  cid TEXT NOT NULL, rid INTEGER NOT NULL, fp TEXT NOT NULL, tool TEXT, summary TEXT, reasons TEXT, rules TEXT,
  level TEXT, args TEXT, status TEXT NOT NULL, created INTEGER NOT NULL, PRIMARY KEY (cid, rid));
CREATE INDEX IF NOT EXISTS pending_fp ON pending (cid, fp, status);
CREATE TABLE IF NOT EXISTS events (
  n INTEGER PRIMARY KEY AUTOINCREMENT, cid TEXT NOT NULL, t INTEGER NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS events_cid ON events (cid, n);
CREATE TABLE IF NOT EXISTS rate (k TEXT PRIMARY KEY, n INTEGER NOT NULL, until INTEGER NOT NULL);
