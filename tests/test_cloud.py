"""The hosted Nitaq MCP server (cloud/, Cloudflare Pages Functions): its own Node tests, generated data, wiring."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(not NODE, reason="needs Node.js")


@needs_node
def test_cloud_server_node_tests_pass():
    r = subprocess.run([NODE, "--test", str(ROOT / "cloud" / "test" / "cloud.test.mjs")], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
    assert re.search(r"# fail 0", r.stdout)


@needs_node
def test_demo_scans_are_up_to_date():
    r = subprocess.run([NODE, str(ROOT / "cloud" / "build.mjs"), "--check"], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr


def test_demo_data_matches_the_local_gateway():
    from nitaq.gateway import demo_data as D
    js = (ROOT / "cloud" / "lib" / "demo.js").read_text(encoding="utf-8")
    for m in D.INBOX:
        assert m["id"] in js and m["subject"] in js
    assert "attacker@test.local" in js and "FAKE demo secrets" in js


def test_functions_and_config_are_wired():
    assert (ROOT / "cloud" / "functions" / "mcp" / "[[path]].js").is_file()
    assert (ROOT / "cloud" / "functions" / "api" / "cloud" / "[[path]].js").is_file()
    cfg = (ROOT / "cloud" / "wrangler.toml").read_text(encoding="utf-8")
    assert 'pages_build_output_dir = "../dist/site"' in cfg and 'binding = "DB"' in cfg
    schema = (ROOT / "cloud" / "schema.sql").read_text(encoding="utf-8")
    assert "mcp_hash TEXT NOT NULL UNIQUE" in schema and "admin_hash" in schema
    assert "mcp_secret" not in schema and "admin_key" not in schema       # only fingerprints are stored


def test_site_links_to_the_connect_page():
    ar = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    en = (ROOT / "site" / "en" / "index.html").read_text(encoding="utf-8")
    assert 'href="connect/"' in ar and 'href="../connect/?lang=en"' in en
    page = (ROOT / "site" / "connect" / "index.html").read_text(encoding="utf-8")
    assert "connect-src 'self'" in page and "../assets/cloud.js" in page
