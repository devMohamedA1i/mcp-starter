export interface JsonRpcRequest {
  jsonrpc: "2.0";
  id: number | string;
  method: string;
  params?: Record<string, unknown>;
}

export interface JsonRpcResponse<T = unknown> {
  jsonrpc: "2.0";
  id: number | string | null;
  result?: T;
  error?: { code: number; message: string };
}

export function createInitializeRequest(id: number | string = 1): JsonRpcRequest {
  return {
    jsonrpc: "2.0",
    id,
    method: "initialize",
    params: {
      protocolVersion: "2024-11-05",
      capabilities: {},
      clientInfo: { name: "ai-mcp-starter-client", version: "0.1.0" },
    },
  };
}

export function createToolCall(
  name: string,
  args: Record<string, unknown> = {},
  id: number | string = 2,
): JsonRpcRequest {
  return { jsonrpc: "2.0", id, method: "tools/call", params: { name, arguments: args } };
}

export function encodeMessage(message: JsonRpcRequest | JsonRpcResponse): string {
  return JSON.stringify(message) + "\n";
}

export function decodeMessages(buffer: string): JsonRpcResponse[] {
  return buffer
    .split("\n")
    .filter((line) => line.trim())
    .map((line) => JSON.parse(line) as JsonRpcResponse);
}
