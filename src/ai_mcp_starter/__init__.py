"""Minimal read-only MCP-style tool server."""

from .core import MCPServer, ToolError

__version__ = "0.1.0"
__all__ = ["MCPServer", "ToolError"]
