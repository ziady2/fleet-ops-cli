"""CLI entry point for fleet operations."""

import argparse
import sys
import threading
import time

from . import __version__
from .base_manager import BaseManager
from .config import Config
from .exceptions import ConfigurationError, RateLimitError
from .health import HealthChecker
from .logging_config import setup_logging
from .storage import Storage

_cli_rate_lock = threading.Lock()
_cli_rate_timestamps: list[float] = []
CLI_RATE_LIMIT_MAX = 100
CLI_RATE_LIMIT_WINDOW = 60


def _get_valid_collections() -> set[str]:
    """Build whitelist of valid collection names from all registered managers."""
    result: set[str] = set()
    queue = list(BaseManager.__subclasses__())
    while queue:
        cls = queue.pop()
        name = getattr(cls, "COLLECTION_NAME", None)
        if name:
            result.add(name)
        queue.extend(cls.__subclasses__())
    return result


def _check_cli_rate_limit() -> None:
    """Enforce rate limiting at the CLI entry point."""
    with _cli_rate_lock:
        now = time.time()
        _cli_rate_timestamps[:] = [t for t in _cli_rate_timestamps if now - t < CLI_RATE_LIMIT_WINDOW]
        if len(_cli_rate_timestamps) >= CLI_RATE_LIMIT_MAX:
            raise RateLimitError("CLI rate limit exceeded (max 100 requests/minute)")
        _cli_rate_timestamps.append(now)


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="fleet-ops",
        description="Fleet Operations & Logistics Management CLI",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--data-dir",
        default="./data",
        help="Path to data storage directory",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Logging level",
    )
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("health", help="Run health checks")
    list_cmd = sub.add_parser("list", help="List records")
    list_cmd.add_argument("collection", help="Collection name")
    list_cmd.add_argument("--offset", type=int, default=0, help="Pagination offset")
    list_cmd.add_argument("--limit", type=int, default=50, help="Page size")
    sub.add_parser("collections", help="List all collections")
    export_cmd = sub.add_parser("export", help="Export data")
    export_cmd.add_argument("collection", help="Collection to export")
    export_cmd.add_argument(
        "--format",
        choices=["csv", "json"],
        default="json",
        help="Export format",
    )
    export_cmd.add_argument("--output", default=None, help="Output file path")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Main entry point for the CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)
    logger = setup_logging(level=args.log_level)
    try:
        _check_cli_rate_limit()
    except RateLimitError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    try:
        app_config = Config()
        app_config.validate()
        storage = Storage(args.data_dir)
    except ConfigurationError as exc:
        logger.error("Configuration error: %s", exc)
        return 1
    if args.command == "health":
        checker = HealthChecker(storage)
        result = checker.check()
        print(f"Status: {result['status']}")
        return 0 if result["status"] == "healthy" else 1
    if args.command == "collections":
        for name in storage.list_collections():
            print(name)
        return 0
    if args.command == "list":
        valid = _get_valid_collections()
        if args.collection not in valid:
            print(f"Error: unknown collection '{args.collection}'", file=sys.stderr)
            return 1
        items = storage.load(args.collection)
        offset = max(0, args.offset)
        page = items[offset : offset + args.limit]
        for item in page:
            print(item)
        return 0
    if args.command == "export":
        from .exporters import export_to_csv, export_to_json, validate_export_format

        validate_export_format(args.format)
        valid = _get_valid_collections()
        if args.collection not in valid:
            print(f"Error: unknown collection '{args.collection}'", file=sys.stderr)
            return 1
        items = storage.load(args.collection)
        if not items:
            print("No data to export.")
            return 0
        if args.format == "csv":
            content = export_to_csv(items)
        else:
            content = export_to_json(items)
        if args.output:
            from .exporters import write_export_file

            write_export_file(content, args.output)
            print(f"Exported to {args.output}")
        else:
            print(content)
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
