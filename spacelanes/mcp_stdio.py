"""Stdio JSON-RPC 2.0 MCP Bridge forwarding local AI clients (Claude Desktop / Cursor / Windsurf)
directly to SpaceLanes' 25-tool live orbital clearinghouse at POST /api/v1/mcp."""

from __future__ import annotations

import json
import sys
from typing import TextIO

from .client import SpaceLanesClient, SpaceLanesError


def run_stdio_bridge(
    client: SpaceLanesClient | None = None,
    *,
    stdin: TextIO = sys.stdin,
    stdout: TextIO = sys.stdout,
) -> int:
    sl = client or SpaceLanesClient()
    for raw_line in stdin:
        line = raw_line.strip()
        if not line:
            continue
        req_id = None
        try:
            payload = json.loads(line)
            req_id = payload.get("id") if isinstance(payload, dict) else None
            method = str(payload.get("method") or "")
            params = payload.get("params") if isinstance(payload.get("params"), dict) else {}
            resp = sl.mcp_rpc(method, params, req_id=req_id)
        except SpaceLanesError as exc:
            resp = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32000, "message": str(exc)}}
        except Exception as exc:
            resp = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32700, "message": f"Parse/bridge error: {exc}"}}
        stdout.write(json.dumps(resp) + "\n")
        stdout.flush()
    return 0
