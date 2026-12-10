# ai-mcp-starter

A clean Model Context Protocol-style server template over stdio exposing read-only filesystem and SQLite tools, with a small TypeScript client for NDJSON framing.

Built in Python for local AI, LLM, and RAG engineering workflows—designed to run offline with deterministic tests and zero paid API dependencies.

## Problem

MCP servers are a useful boundary between agents and local data, but generating one from scratch usually means hand-writing JSON-RPC, path confinement, and result shapes. This starter provides a tested, dependency-light core you can extend.

## Quickstart

1. Install Python and TypeScript dependencies:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
npm install
```

2. Start the server:

```bash
ai-mcp-starter serve --root . --database ./app.db
```

3. Send an initialize request:

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' | ai-mcp-starter serve --root .
```

## Architecture

`MCPServer.handle` processes `initialize`, `tools/list`, `tools/call`, and `ping`, returns `null` for notifications, and maps errors to JSON-RPC codes. Filesystem tools resolve every path inside the configured root. SQLite queries are restricted to SELECT/WITH, a single statement, a row limit, and a read-only URI. `client/mcp-client.ts` builds requests and frames NDJSON messages.

## Usage

```python
from ai_mcp_starter import MCPServer

server = MCPServer(root=".", database="app.db")
response = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
print(response)
```

CLI commands: `serve [--root PATH] [--database PATH]` and `list-tools [--root PATH] [--database PATH]`.

## License

Apache-2.0. See [LICENSE](LICENSE).
