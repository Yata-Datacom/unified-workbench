"""API behaviour: list/filter, reconcile degradation, demo fallback, read-only."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from conftest import make_device, write_inventory
from workbench.app import create_app
from workbench.config import DEMO_FILE, LOCAL_FILE_ENV


def test_health(demo_client):
    body = demo_client.get("/api/health").json()
    assert body["ok"] is True
    assert body["version"]


def test_index_served(demo_client):
    res = demo_client.get("/")
    assert res.status_code == 200
    assert "Unified Workbench" in res.text


def test_inventory_demo_fallback(demo_client):
    body = demo_client.get("/api/inventory").json()
    assert body["source"] == "demo"
    assert body["path"] == str(DEMO_FILE)
    assert body["count"] == 9
    assert body["format"] == "unified-inventory"
    for dev in body["devices"]:
        assert dev["hostname"].startswith("DEMO-")
        assert dev["ip"].startswith(("192.0.2.", "198.51.100."))
        assert "synthetic demo" in dev["note"]


def test_filter_source_tool(demo_client):
    body = demo_client.get("/api/inventory", params={"source_tool": "jalur"}).json()
    assert body["count"] == 3
    assert all(d["source_tool"] == "jalur" for d in body["devices"])


def test_filter_vendor_and_role(demo_client):
    body = demo_client.get("/api/inventory", params={"vendor": "huawei"}).json()
    assert body["count"] == 3
    body = demo_client.get("/api/inventory", params={"role": "spine"}).json()
    assert body["count"] == 2


def test_free_text_search(demo_client):
    body = demo_client.get("/api/inventory", params={"q": "edge"}).json()
    assert body["count"] == 1
    assert body["devices"][0]["hostname"] == "DEMO-EDGE-01"
    body = demo_client.get("/api/inventory", params={"q": "192.0.2.2"}).json()
    assert body["count"] == 2  # 192.0.2.20 and 192.0.2.21


def test_corrupt_shared_file_returns_500(tmp_path):
    bad = tmp_path / "unified_inventory.json"
    bad.write_text('{"format": "not-the-format", "format_version": 1, "devices": []}')
    client = TestClient(create_app(file_arg=str(bad), env={}))
    res = client.get("/api/inventory")
    assert res.status_code == 500
    assert "error" in res.json()


def test_reconcile_not_configured(demo_client):
    body = demo_client.get("/api/reconcile").json()
    assert body["shared_devices"] == 9
    assert {t["tool"]: t["status"] for t in body["tools"]} == {
        "nadi": "not_configured",
        "jalur": "not_configured",
        "perch": "not_configured",
    }


def test_reconcile_with_local_jalur_file(tmp_path):
    shared = write_inventory(
        tmp_path,
        [
            # mgmt_vlan="" matches the adapters' default so the only diff is role.
            make_device("jalur", "198.51.100.10:22", hostname="DEMO-SPINE-01",
                        ip="198.51.100.10", role="spine", mgmt_vlan=""),
            make_device("jalur", "198.51.100.11:22", hostname="DEMO-LEAF-01",
                        ip="198.51.100.11", role="leaf", mgmt_vlan=""),
            make_device("jalur", "198.51.100.12:22", hostname="DEMO-HOST-01",
                        ip="198.51.100.12", role="host", mgmt_vlan=""),
        ],
    )
    local = tmp_path / "jalur_devices.json"
    local.write_text(json.dumps({"devices": [
        {"host": "198.51.100.10", "port": 22, "vendor": "huawei",
         "hostname": "DEMO-SPINE-01", "role": "leaf"},
        {"host": "198.51.100.99", "port": 22, "vendor": "linux",
         "hostname": "DEMO-NEW-01", "role": "host"},
    ]}))
    client = TestClient(create_app(
        file_arg=str(shared), env={LOCAL_FILE_ENV["jalur"]: str(local)}))
    body = client.get("/api/reconcile").json()
    jalur = next(t for t in body["tools"] if t["tool"] == "jalur")
    assert jalur["status"] == "ok"
    assert jalur["local_devices"] == 2
    assert {l["source_id"] for l in jalur["local_only"]} == {"198.51.100.99:22"}
    assert {s["source_id"] for s in jalur["shared_only"]} == {
        "198.51.100.11:22", "198.51.100.12:22"}
    assert len(jalur["mismatched"]) == 1
    mismatch = jalur["mismatched"][0]
    assert mismatch["source_id"] == "198.51.100.10:22"
    assert {d["field"] for d in mismatch["diffs"]} == {"role"}


def test_reconcile_missing_local_file_is_error(tmp_path):
    shared = write_inventory(tmp_path, [make_device()])
    client = TestClient(create_app(
        file_arg=str(shared),
        env={LOCAL_FILE_ENV["perch"]: str(tmp_path / "nope.json")}))
    body = client.get("/api/reconcile").json()
    perch = next(t for t in body["tools"] if t["tool"] == "perch")
    assert perch["status"] == "error"
    assert "not found" in perch["error"]


def test_modules_defaults_and_env():
    client = TestClient(create_app(env={}))
    body = client.get("/api/modules").json()
    assert [m["key"] for m in body["modules"]] == ["nadi", "jalur", "perch"]
    assert all(m["url"].startswith("http") for m in body["modules"])

    client = TestClient(create_app(env={"WORKBENCH_PERCH_URL": "http://perch.local:1234"}))
    body = client.get("/api/modules").json()
    perch = next(m for m in body["modules"] if m["key"] == "perch")
    assert perch["url"] == "http://perch.local:1234"


def test_shell_never_writes_shared_file(demo_file):
    """Read-only red line: every GET must leave the shared file byte-identical."""
    before = demo_file.read_bytes()
    client = TestClient(create_app(env={}))
    for url in ("/api/health", "/api/inventory", "/api/reconcile", "/api/modules"):
        assert client.get(url).status_code == 200
    assert demo_file.read_bytes() == before
