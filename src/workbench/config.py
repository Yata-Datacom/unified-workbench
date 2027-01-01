"""Path and URL resolution for the read-only workbench shell.

Shared-file resolution order: ``UNIFIED_INVENTORY_DIR`` env var > ``--file``
argument > bundled synthetic demo data. The shell is read-only: it never
writes the shared file (stage-3 write-back is out of scope).
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from inventory_store import schema

#: Directory override holding ``unified_inventory.json`` (inventory-store §5.4).
ENV_INVENTORY_DIR = "UNIFIED_INVENTORY_DIR"

#: Per-tool local files for the reconcile view (design doc §2.2 sources).
LOCAL_FILE_ENV = {
    "nadi": "UNIFIED_LOCAL_NADI",
    "jalur": "UNIFIED_LOCAL_JALUR",
    "perch": "UNIFIED_LOCAL_PERCH",
}

#: Console URLs per module, overridable via env (task spec).
MODULE_URL_ENV = {
    "nadi": "WORKBENCH_NADI_URL",
    "jalur": "WORKBENCH_JALUR_URL",
    "perch": "WORKBENCH_PERCH_URL",
}

#: Defaults — NADI web defaults to API_PORT 8000; Jalur web would also
# default to 8000 (JALUR_PORT), so the shell suggests 8001 to avoid the
# collision; Perch console DEFAULT_PORT is 8377.
DEFAULT_MODULE_URL = {
    "nadi": "http://127.0.0.1:8000",
    "jalur": "http://127.0.0.1:8001",
    "perch": "http://127.0.0.1:8377",
}

MODULE_META = {
      "nadi": (
          "NADI",
          ("Configuration generator — template rendering and deployment. "
           "Opens its Deck web console."),
      ),
      "jalur": (
          "Jalur",
          ("Inspection workbench — SSH inspection, config backup and SDN "
           "orchestration. Opens its web console."),
      ),
      "perch": (
          "Perch",
          ("Network/server inspection (V6) — profile-based inspection service. "
           "Opens its console."),
      ),
}

#: repo root (…/unified-workbench), from src/workbench/config.py
REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO_FILE = REPO_ROOT / "demo" / schema.DEFAULT_FILENAME


@dataclass(frozen=True)
class SharedSource:
    """Where the shared inventory document comes from."""

    path: Path | None
    source: str  # "env" | "file" | "demo" | "none"
    warning: str | None = None


def resolve_shared_file(
    inventory_dir: str | os.PathLike | None = None,
    file_arg: str | os.PathLike | None = None,
) -> SharedSource:
    """Resolve the shared file: env dir > ``--file`` arg > bundled demo data."""
    warnings: list[str] = []
    env = inventory_dir if inventory_dir is not None else os.environ.get(ENV_INVENTORY_DIR)
    if env:
        candidate = Path(env) / schema.DEFAULT_FILENAME
        if candidate.is_file():
            return SharedSource(candidate, "env")
        warnings.append(
            f"{ENV_INVENTORY_DIR}={env!r} is set but {schema.DEFAULT_FILENAME!r} "
            "was not found inside it; falling back"
        )
    if file_arg:
        candidate = Path(file_arg)
        if candidate.is_file():
            return SharedSource(candidate, "file", "; ".join(warnings) or None)
        warnings.append(f"--file {str(file_arg)!r} not found; falling back")
    if DEMO_FILE.is_file():
        return SharedSource(DEMO_FILE, "demo", "; ".join(warnings) or None)
    return SharedSource(None, "none", "; ".join(warnings) or "no inventory file found")


@dataclass(frozen=True)
class ModuleInfo:
    """One module launch card."""

    key: str
    name: str
    description: str
    url: str


def module_infos(env: Mapping[str, str] | None = None) -> list[ModuleInfo]:
    """Module cards with console URLs from env, else per-tool defaults."""
    env = os.environ if env is None else env
    out: list[ModuleInfo] = []
    for key in ("nadi", "jalur", "perch"):
        name, description = MODULE_META[key]
        url = env.get(MODULE_URL_ENV[key]) or DEFAULT_MODULE_URL[key]
        out.append(ModuleInfo(key, name, description, url))
    return out


def local_file_paths(env: Mapping[str, str] | None = None) -> dict[str, str | None]:
    """Configured local file per tool, or None when not configured."""
    env = os.environ if env is None else env
    return {tool: (env.get(var) or None) for tool, var in LOCAL_FILE_ENV.items()}
