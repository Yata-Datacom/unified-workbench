"""Shared fixtures. Every app is built with an explicit ``env`` mapping so
the host environment can never leak into tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from workbench.app import create_app
from workbench.config import DEMO_FILE


def make_device(tool: str = "nadi", source_id: str = "dev-1", **overrides) -> dict:
    """Minimal valid device dict; overrides replace defaults."""
    dev = {
        "id": f"{tool}-{source_id}",
        "hostname": "TEST-1",
        "vendor": "huawei",
        "model": "",
        "esn": "",
        "ip": "192.0.2.1",
        "port": 22,
        "mgmt_vlan": None,
        "role": "",
        "note": "",
        "source_tool": tool,
        "source_id": source_id,
        "updated_at": "2026-07-08T12:00:00+08:00",
    }
    dev.update(overrides)
    return dev


def write_inventory(tmp_path, devices, name: str = "unified_inventory.json"):
    """Write a schema-valid shared document and return its path."""
    import json

    from inventory_store import schema

    path = tmp_path / name
    doc = schema.build_document(devices)
    path.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    return path


@pytest.fixture()
def demo_client() -> TestClient:
    """Client backed by the bundled synthetic demo data."""
    return TestClient(create_app(env={}))


@pytest.fixture()
def demo_file() -> object:
    return DEMO_FILE
