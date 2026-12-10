"""Minimal MCP-style JSON-RPC server over stdio with read-only tools."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

PROTOCOL_VERSION = "2024-11-05"


class ToolError(ValueError):
    pass


def _resolve_within(root, relative):
    base = Path(root).resolve()
    target = (base / relative).resolve()
    if target != base and base not in target.parents:
        raise ToolError("path escapes the configured root")
    return target


class MCPServer:
    def __init__(self, root=".", database=None):
        self.root = Path(root).resolve()
        self.database = Path(database).resolve() if database else None
        self.tools = {
            "fs_list": self._fs_list,
            "fs_read": self._fs_read,
            "sqlite_query": self._sqlite_query,
        }

    def tool_schemas(self):
        return [
            {
                "name": "fs_list",
                "description": "List files under the configured root.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"path": {"type": "string", "default": "."}},
                    "additionalProperties": False,
                },
            },
            {
                "name": "fs_read",
                "description": "Read a UTF-8 text file under the root.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "max_bytes": {"type": "integer", "default": 65536},
                    },
                    "required": ["path"],
                    "additionalProperties": False,
                },
            },
            {
                "name": "sqlite_query",
                "description": "Run a read-only SELECT query.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "sql": {"type": "string"},
                        "limit": {"type": "integer", "default": 100},
                    },
                    "required": ["sql"],
                    "additionalProperties": False,
                },
            },
        ]

    def handle(self, message):
        if not isinstance(message, dict):
            return self._error(None, -32600, "Invalid Request")
        method = message.get("method")
        msg_id = message.get("id")
        params = message.get("params") or {}
        if method is None:
            return self._error(msg_id, -32600, "Missing method")
        if method.startswith("notifications/"):
            return None
        try:
            if method == "initialize":
                result = {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "ai-mcp-starter", "version": "0.1.0"},
                }
            elif method == "tools/list":
                result = {"tools": self.tool_schemas()}
            elif method == "tools/call":
                result = self._call_tool(params)
            elif method == "ping":
                result = {}
            else:
                return self._error(msg_id, -32601, f"Method not found: {method}")
        except ToolError as exc:
            return self._error(msg_id, -32602, str(exc))
        except Exception as exc:
            return self._error(msg_id, -32603, str(exc))
        if msg_id is None:
            return None
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}

    def _error(self, msg_id, code, message):
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": code, "message": message},
        }

    def _call_tool(self, params):
        name = params.get("name")
        args = params.get("arguments") or {}
        if name not in self.tools:
            raise ToolError(f"unknown tool: {name}")
        text = self.tools[name](args)
        return {"content": [{"type": "text", "text": text}], "isError": False}

    def _fs_list(self, args):
        target = _resolve_within(self.root, args.get("path", "."))
        if not target.is_dir():
            raise ToolError("path is not a directory")
        entries = []
        for child in sorted(target.iterdir(), key=lambda p: p.name):
            entries.append(
                {
                    "name": child.name,
                    "type": "dir" if child.is_dir() else "file",
                    "size": child.stat().st_size if child.is_file() else None,
                }
            )
        return json.dumps(entries, indent=2)

    def _fs_read(self, args):
        if "path" not in args:
            raise ToolError("path is required")
        max_bytes = int(args.get("max_bytes", 65536))
        if max_bytes < 1 or max_bytes > 1_000_000:
            raise ToolError("max_bytes must be between 1 and 1000000")
        target = _resolve_within(self.root, args["path"])
        if not target.is_file():
            raise ToolError("path is not a file")
        return target.read_bytes()[:max_bytes].decode("utf-8", errors="replace")

    def _sqlite_query(self, args):
        if self.database is None:
            raise ToolError("no database configured")
        sql = str(args.get("sql", "")).strip()
        limit = int(args.get("limit", 100))
        if limit < 1 or limit > 1000:
            raise ToolError("limit must be between 1 and 1000")
        lowered = sql.lower()
        if not (lowered.startswith("select") or lowered.startswith("with")):
            raise ToolError("only SELECT and WITH queries are allowed")
        if ";" in sql.rstrip(";"):
            raise ToolError("multiple statements are not allowed")
        uri = f"file:{self.database}?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
        try:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(sql).fetchmany(limit)
            return json.dumps([dict(r) for r in rows], indent=2, default=str)
        finally:
            conn.close()

    def serve_stdio(self, stdin, stdout):
        for line in stdin:
            line = line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                response = self._error(None, -32700, "Parse error")
                stdout.write(json.dumps(response) + "\n")
                stdout.flush()
                continue
            response = self.handle(message)
            if response is not None:
                stdout.write(json.dumps(response) + "\n")
                stdout.flush()
