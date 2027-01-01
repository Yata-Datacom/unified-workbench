# Unified Workbench

Read-only shell over the shared device inventory — form 2 (形态2) of the
Yata Datacom toolchain: NADI (config generation), Jalur (SSH inspection /
SDN), Perch (profile-based inspection) and the shared `unified_inventory.json`.

The workbench never writes to the shared inventory and never proxies or
embeds any module; it opens each module's console in a new tab.

## Quickstart

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/workbench            # http://127.0.0.1:8090
# or: .venv/bin/uvicorn workbench.app:create_app --factory --port 8090
```

Without configuration it serves the bundled synthetic demo data
(`demo/unified_inventory.json` — every entry is marked
"synthetic demo entry — not a real device").

## Shared file resolution order

1. `UNIFIED_INVENTORY_DIR` — directory containing `unified_inventory.json`
   (the inventory-store convention, §5.4).
2. `--file /path/to/unified_inventory.json` CLI flag.
3. Built-in demo data.

If a configured location is missing or broken, the workbench falls back and
shows a warning banner — it never fails hard on startup.

## Module console URLs

Set via environment; defaults point at localhost ports:

| Env var | Module | Default |
|---|---|---|
| `WORKBENCH_NADI_URL` | NADI console | `http://127.0.0.1:8000` |
| `WORKBENCH_JALUR_URL` | Jalur console | `http://127.0.0.1:8001` |
| `WORKBENCH_PERCH_URL` | Perch console | `http://127.0.0.1:8377` |

## Reconcile / drift view

`UNIFIED_LOCAL_<TOOL>` points at a tool's local inventory file; the
reconcile page then diffs local vs shared per tool using
`inventory_store.sync.reconcile`. Unconfigured tools show 「未配置」.

| Env var | Tool | Example local file |
|---|---|---|
| `UNIFIED_LOCAL_NADI` | nadi | `.nadi` project file |
| `UNIFIED_LOCAL_JALUR` | jalur | `jalur_devices.json` |
| `UNIFIED_LOCAL_PERCH` | perch | `profiles.json` |

## Ports

| Service | Port |
|---|---|
| Unified Workbench (this repo) | 8090 |
| NADI | 8000 |
| Jalur | 8001 |
| Perch | 8377 |

## Why a git dependency for inventory-store

`pyproject.toml` depends on `inventory-store @ git+https://github.com/Yata-Datacom/inventory-store.git`
— the repo is public, so CI installs it without any token. This keeps the
schema/reconcile logic in exactly one place instead of copying it here.

## Red lines

- Read-only: no endpoint ever writes the shared inventory file (tested).
- Credentials are never read or displayed; adapters drop
  `username`/`password` on the floor.
- The three module repos (NADI / Jalur / Perch) are never touched.

## Development

```bash
.venv/bin/ruff check src tests
.venv/bin/pytest -q
```

CI mirrors inventory-store's `ci.yml` (ubuntu/windows × Python 3.10/3.12
plus a ruff job).

## Chinese

See [README.zh-CN.md](README.zh-CN.md).