"""FastAPI app factory — read-only JSON API + static frontend.

The shell never writes the shared inventory file and never reads credential
fields (design doc §2.3); the three tools keep running on their own.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from inventory_store import __version__ as inventory_store_version
from inventory_store import schema
from inventory_store.adapters import read_jalur, read_nadi, read_perch
from inventory_store.sync import reconcile

from . import __version__
from .config import local_file_paths, module_infos, resolve_shared_file

STATIC_DIR = Path(__file__).parent / "static"

TOOL_READERS = {"nadi": read_nadi, "jalur": read_jalur, "perch": read_perch}

#: Fields scanned by the free-text search box (case-insensitive substring).
SEARCH_FIELDS = ("hostname", "ip", "note", "model", "esn", "source_id", "role", "vendor")


def create_app(
    inventory_dir: str | os.PathLike | None = None,
    file_arg: str | os.PathLike | None = None,
    env: Mapping[str, str] | None = None,
) -> FastAPI:
    """Build the workbench app. ``env`` overrides ``os.environ`` (for tests)."""
    shared = resolve_shared_file(inventory_dir, file_arg)
    app = FastAPI(title="unified-workbench", version=__version__)

    def load_doc() -> dict:
        if shared.path is None:
            return schema.empty_document()
        return schema.parse_document(shared.path.read_text(encoding="utf-8"))

    def source_payload(doc: dict | None = None) -> dict:
        payload = {
            "source": shared.source,
            "path": str(shared.path) if shared.path else None,
            "warning": shared.warning,
        }
        if doc is not None:
            payload.update(
                format=doc.get("format"),
                format_version=doc.get("format_version"),
                updated_at=doc.get("updated_at"),
            )
        return payload

    @app.get("/api/health")
    def health() -> dict:
        return {
            "ok": True,
            "version": __version__,
            "inventory_store": inventory_store_version,
        }

    @app.get("/api/inventory")
    def inventory(
        source_tool: str | None = None,
        vendor: str | None = None,
        role: str | None = None,
        q: str | None = None,
    ):
        try:
            doc = load_doc()
        except (schema.InventoryFormatError, OSError, ValueError) as exc:
            return JSONResponse(
                {"error": f"cannot load shared inventory: {exc}"}, status_code=500
            )
        devices = doc.get("devices", [])
        if source_tool:
            devices = [d for d in devices if d.get("source_tool") == source_tool]
        if vendor:
            devices = [d for d in devices if d.get("vendor") == vendor]
        if role:
            devices = [d for d in devices if d.get("role") == role]
        if q:
            needle = q.casefold()
            devices = [
                d
                for d in devices
                if any(needle in str(d.get(field, "")).casefold() for field in SEARCH_FIELDS)
            ]
        return {"count": len(devices), "devices": devices, **source_payload(doc)}

    @app.get("/api/reconcile")
    def reconcile_view():
        try:
            doc = load_doc()
        except (schema.InventoryFormatError, OSError, ValueError) as exc:
            return JSONResponse(
                {"error": f"cannot load shared inventory: {exc}"}, status_code=500
            )
        shared_devices = doc.get("devices", [])
        tools = []
        for tool, path in local_file_paths(env).items():
            entry: dict = {
                "tool": tool,
                "status": "not_configured",
                "path": None,
                "local_devices": 0,
                "shared_only": [],
                "local_only": [],
                "mismatched": [],
                "error": None,
            }
            if path:
                entry["path"] = path
                candidate = Path(path)
                if not candidate.is_file():
                    entry["status"] = "error"
                    entry["error"] = f"local file not found: {path}"
                else:
                    try:
                        local_devices = TOOL_READERS[tool](candidate)
                    except (OSError, ValueError) as exc:
                        entry["status"] = "error"
                        entry["error"] = f"cannot read local file: {exc}"
                    else:
                        report = reconcile(shared_devices, local_devices)
                        entry.update(
                            status="ok",
                            local_devices=len(local_devices),
                            shared_only=report.shared_only,
                            local_only=report.local_only,
                            mismatched=report.mismatched,
                        )
            tools.append(entry)
        return {
            "shared_devices": len(shared_devices),
            "tools": tools,
            **source_payload(doc),
        }

    @app.get("/api/modules")
    def modules() -> dict:
        return {"modules": [asdict(m) for m in module_infos(env)]}

    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
    return app
