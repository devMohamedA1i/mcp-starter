import { describe, expect, it } from "vitest";
import {
  createInitializeRequest,
  createToolCall,
  decodeMessages,
  encodeMessage,
} from "../client/mcp-client.js";

describe("mcp client helpers", () => {
  it("creates an initialize request", () => {
    expect(createInitializeRequest(7).method).toBe("initialize");
  });

  it("creates a tool call", () => {
    const req = createToolCall("fs_read", { path: "a.txt" });
    expect(req.params).toEqual({ name: "fs_read", arguments: { path: "a.txt" } });
  });

  it("round-trips NDJSON framing", () => {
    const encoded = encodeMessage({ jsonrpc: "2.0", id: 1, result: { ok: true } });
    const decoded = decodeMessages(encoded);
    expect(decoded[0]?.id).toBe(1);
  });
});
