"""`nitaq update` and the app's update check: version compare, the right file per install, verified in-place update."""
import hashlib
import io
import os
import tarfile

import pytest

from nitaq import update as U
from nitaq.ui.server import App, Refused


def release(tag="v9.0.0", digest=None, names=None):
    names = names or list(U.ASSET.values())
    return {"tag_name": tag, "assets": [{"name": n, "browser_download_url": f"https://example.test/{n}", "size": 10,
                                         "digest": digest if n.endswith(".tar.gz") else "sha256:00"} for n in names]}


def test_versions_compare_as_numbers():
    assert U.version_tuple("v1.10.0") > U.version_tuple("1.9.9")
    assert U.version_tuple("1.1.1") == (1, 1, 1)
    assert U.version_tuple("v2.0.0-rc1") == (2, 0, 0)


@pytest.mark.parametrize("kind,asset", [("windows", "Nitaq-Setup-Windows-x64.exe"), ("macos", "Nitaq-macOS.dmg"),
                                        ("deb", "Nitaq-Linux-x64.deb"), ("linux-portable", "Nitaq-Linux-x64.tar.gz")])
def test_check_points_each_install_to_its_own_file(kind, asset):
    r = U.check(current="1.1.1", kind=kind, fetch=lambda: release(digest="sha256:ab"), machine="x86_64" if kind != "macos" else "arm64")
    assert r["newer"] and r["latest"] == "9.0.0" and r["asset"] == asset
    assert r["download"].endswith(asset)
    assert r["can_self_update"] == (kind == "linux-portable")


def test_pip_install_gets_the_pipx_command_and_same_version_is_not_newer():
    r = U.check(current="9.0.0", kind="pip", fetch=lambda: release())
    assert not r["newer"] and not r["can_self_update"]
    assert "pipx install --force" in r["how"]


def test_no_self_update_without_a_published_digest():
    r = U.check(current="1.0.0", kind="linux-portable", fetch=lambda: release(digest=None))
    assert r["newer"] and not r["can_self_update"]


def _archive(content: bytes) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for name, data in ((U.MEMBER, content), ("Nitaq/install.sh", b"#!/bin/sh\n")):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def test_self_update_replaces_the_app_only_when_the_sha256_matches(tmp_path):
    exe = tmp_path / "nitaq-app"
    exe.write_bytes(b"old app")
    arc = _archive(b"new app")
    good = "sha256:" + hashlib.sha256(arc).hexdigest()
    opener = lambda url: io.BytesIO(arc)                  # noqa: E731

    bad = U.check(current="1.0.0", kind="linux-portable", fetch=lambda: release(digest="sha256:" + "0" * 64))
    with pytest.raises(ValueError, match="sha256"):
        U.self_update(bad, exe=exe, opener=opener)
    assert exe.read_bytes() == b"old app"                 # nothing changed
    assert not (tmp_path / "nitaq-app.new").exists()

    info = U.check(current="1.0.0", kind="linux-portable", fetch=lambda: release(digest=good))
    r = U.self_update(info, exe=exe, opener=opener)
    assert r["updated"] == "9.0.0" and exe.read_bytes() == b"new app"
    if os.name != "nt":                                   # Windows has no execute bit (and never self-updates)
        assert exe.stat().st_mode & 0o111


def test_self_update_refuses_other_installs(tmp_path):
    info = U.check(current="1.0.0", kind="windows", fetch=lambda: release())
    with pytest.raises(PermissionError):
        U.self_update(info, exe=tmp_path / "x")


def test_app_update_endpoints(tmp_path):
    app = App(tmp_path, None)
    assert app.update_get()["pending"]                    # never waits for the network
    app._update_fetch = lambda: release(tag="v99.0.0")
    r = app.update_check({})
    assert r["checked"] and r["newer"] and r["latest"] == "99.0.0"
    assert app.update_get() is r
    with pytest.raises(Refused):                          # tests run from source (pip): no self-update
        app.update_apply({})


def test_app_update_check_failure_is_reported_not_raised(tmp_path):
    app = App(tmp_path, None)
    def boom():
        raise OSError("offline")
    app._update_fetch = boom
    r = app.update_check({})
    assert not r["checked"] and "offline" in r["error"]


def test_app_doctor_endpoint(tmp_path):
    r = App(tmp_path, None).doctor({"net": False})
    names = [c["name"] for c in r["checks"]]
    assert "Nitaq" in names and "Gemini key (Pi demo)" in names and "Pi coding agent" in names
    assert all(set(c) == {"name", "ok", "detail", "essential"} for c in r["checks"])


def test_gateway_start_reports_a_gateway_that_dies(tmp_path, monkeypatch):
    import shutil
    import sys
    false = shutil.which("false")
    if not false:
        pytest.skip("needs the `false` command")
    app = App(tmp_path, None)
    monkeypatch.setattr(sys, "frozen", True, raising=False)   # the packaged app runs itself: here a command that exits 1
    monkeypatch.setattr(sys, "executable", false)
    with pytest.raises(Refused) as e:
        app.gateway_start({"port": 8799, "wait": 15})
    assert "stopped right away" in str(e.value)
    assert app._gw_child() is None


def test_the_right_file_for_each_processor():
    assert U.asset_for("macos", "arm64") == "Nitaq-macOS.dmg"
    assert U.asset_for("macos", "x86_64") == "Nitaq-macOS-Intel.dmg"
    assert U.asset_for("linux-portable", "aarch64") == "Nitaq-Linux-arm64.tar.gz"
    assert U.asset_for("deb", "aarch64") == "Nitaq-Linux-arm64.deb"
    assert U.asset_for("linux-portable", "x86_64") == "Nitaq-Linux-x64.tar.gz"
    assert U.asset_for("windows", "AMD64") == "Nitaq-Setup-Windows-x64.exe"
