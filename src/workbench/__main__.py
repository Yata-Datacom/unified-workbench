"""CLI entry point: ``python -m workbench`` or the ``workbench`` script."""

from __future__ import annotations

import argparse


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="workbench",
        description="Read-only unified workbench shell (NADI / Jalur / Perch)",
    )
    parser.add_argument(
        "--file",
        default=None,
        help="explicit path to unified_inventory.json (used when "
        "UNIFIED_INVENTORY_DIR does not resolve)",
    )
    parser.add_argument("--host", default="127.0.0.1", help="bind address (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8090, help="bind port (default 8090)")
    args = parser.parse_args(argv)

    import uvicorn

    from .app import create_app

    app = create_app(file_arg=args.file)
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
