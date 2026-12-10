"""CLI for ai-mcp-starter."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .core import MCPServer


def build_parser():
    p = argparse.ArgumentParser(
        prog="ai-mcp-starter",
        description="Read-only MCP-style server over stdio with filesystem and SQLite tools.",
    )
    sub = p.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve", help="serve JSON-RPC messages on stdin/stdout")
    serve.add_argument("--root", type=Path, default=Path("."))
    serve.add_argument("--database", type=Path)
    tools = sub.add_parser("list-tools", help="print tool schemas as JSON")
    tools.add_argument("--root", type=Path, default=Path("."))
    tools.add_argument("--database", type=Path)
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    server = MCPServer(args.root, args.database)
    if args.command == "serve":
        server.serve_stdio(sys.stdin, sys.stdout)
    else:
        import json

        print(json.dumps(server.tool_schemas(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
