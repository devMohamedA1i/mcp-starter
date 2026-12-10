import io
import json
import sqlite3

import pytest

from ai_mcp_starter import MCPServer
from ai_mcp_starter.cli import main


@pytest.fixture
def server(tmp_path):
    (tmp_path / "hello.txt").write_text("hello world")
    db = tmp_path / "app.db"
    conn = sqlite3.connect(db)
    conn.execute("create table items(id integer, name text)")
    conn.execute("insert into items values(1, 'Ada')")
    conn.commit()
    conn.close()
    return MCPServer(tmp_path, db)


def rpc(server, method, params=None, msg_id=1):
    return server.handle({"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}})


def test_initialize(server):
    r = rpc(server, "initialize")
    assert r["result"]["serverInfo"]["name"] == "ai-mcp-starter"


def test_tools_list(server):
    r = rpc(server, "tools/list")
    names = {t["name"] for t in r["result"]["tools"]}
    assert names == {"fs_list", "fs_read", "sqlite_query"}


def test_fs_read_tool(server):
    r = rpc(server, "tools/call", {"name": "fs_read", "arguments": {"path": "hello.txt"}})
    assert "hello world" in r["result"]["content"][0]["text"]


def test_path_traversal_rejected(server):
    r = rpc(server, "tools/call", {"name": "fs_read", "arguments": {"path": "../secret.txt"}})
    assert r["error"]["code"] == -32602


def test_sqlite_select(server):
    r = rpc(
        server,
        "tools/call",
        {"name": "sqlite_query", "arguments": {"sql": "select name from items"}},
    )
    assert "Ada" in r["result"]["content"][0]["text"]


def test_sqlite_write_rejected(server):
    r = rpc(
        server, "tools/call", {"name": "sqlite_query", "arguments": {"sql": "delete from items"}}
    )
    assert r["error"]["code"] == -32602


def test_notification_no_response(server):
    r = server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert r is None


def test_stdio_loop(server, tmp_path):
    stdin = io.StringIO('{"jsonrpc":"2.0","id":1,"method":"ping"}\n')
    stdout = io.StringIO()
    server.serve_stdio(stdin, stdout)
    assert json.loads(stdout.getvalue())["id"] == 1


def test_cli_list_tools(tmp_path, capsys):
    assert main(["list-tools", "--root", str(tmp_path)]) == 0
    assert "fs_read" in capsys.readouterr().out
