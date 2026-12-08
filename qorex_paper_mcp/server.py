#!/usr/bin/env python3
"""
Zero-dependency Stdio <-> Streamable HTTP MCP Bridge & CLI for Qorex AI Paper.

Supports:
1. Stdio MCP Server mode (for Claude Desktop, Cursor, Codex, OpenClaw, etc.):
   $ qorex-paper-mcp
2. Direct CLI inspection mode:
   $ qorex-paper tools
   $ qorex-paper search-tables "储能电池毛利率"
   $ qorex-paper search-rag "液冷"
   $ qorex-paper xray "300750,000333,002463"
   $ qorex-paper financials 300750
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

DEFAULT_BASE_URL = "https://qorexaipaper.com"


def get_config() -> tuple[str, str]:
    base = os.getenv("QOREX_BASE_URL", DEFAULT_BASE_URL).strip().rstrip("/")
    key = os.getenv("QOREX_API_KEY", "").strip()
    return base, key


def post_mcp_rpc(payload: Dict[str, Any], base_url: str, api_key: str, timeout: int = 30) -> Optional[Dict[str, Any]]:
    url = f"{base_url}/mcp"
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "qorex-paper-mcp/1.0.0",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    rpc_id = payload.get("id")
    is_notification = "id" not in payload or str(payload.get("method", "")).startswith("notifications/")

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace").strip()
            if is_notification:
                return None
            return json.loads(raw) if raw else {"jsonrpc": "2.0", "id": rpc_id, "result": {}}
    except urllib.error.HTTPError as e:
        if is_notification:
            return None
        err_body = e.read().decode("utf-8", errors="replace")[:500]
        return {
            "jsonrpc": "2.0",
            "id": rpc_id,
            "error": {"code": -32000, "message": f"HTTP {e.code}: {err_body}"},
        }
    except Exception as e:
        if is_notification:
            return None
        return {
            "jsonrpc": "2.0",
            "id": rpc_id,
            "error": {"code": -32001, "message": f"Connection error to {url}: {e}"},
        }


def run_stdio_bridge() -> None:
    """Run standard MCP JSON-RPC 2.0 over stdin/stdout."""
    base_url, api_key = get_config()
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
            sys.stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue

        if isinstance(msg, list):
            responses = []
            for item in msg:
                res = post_mcp_rpc(item, base_url, api_key)
                if res is not None:
                    responses.append(res)
            if responses:
                sys.stdout.write(json.dumps(responses, ensure_ascii=False) + "\n")
                sys.stdout.flush()
        else:
            res = post_mcp_rpc(msg, base_url, api_key)
            if res is not None:
                sys.stdout.write(json.dumps(res, ensure_ascii=False) + "\n")
                sys.stdout.flush()


def call_tool_cli(tool_name: str, arguments: Dict[str, Any]) -> None:
    base_url, api_key = get_config()
    resp = post_mcp_rpc(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        },
        base_url,
        api_key,
    )
    if not resp:
        return
    if "error" in resp:
        print(json.dumps(resp["error"], ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)
    content = ((resp.get("result") or {}).get("content")) or []
    for block in content:
        if block.get("type") == "text":
            print(block.get("text"))


def cli_main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Qorex AI Paper CLI & MCP Inspector")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("mcp", help="Start stdio MCP bridge server")
    sub.add_parser("tools", help="List all 19 deterministic MCP tools")

    p_tbl = sub.add_parser("search-tables", help="Search 61,954+ structured workpaper Markdown tables")
    p_tbl.add_argument("query", help="Search keywords, e.g. '储能电池毛利率' or 'HBM'")
    p_tbl.add_argument("--limit", type=int, default=3)

    p_rag = sub.add_parser("search-rag", help="Search 45,000+ whitelisted qualitative evidence chunks")
    p_rag.add_argument("query", help="Search keywords, e.g. '液冷'")
    p_rag.add_argument("--limit", type=int, default=5)

    p_xray = sub.add_parser("xray", help="Batch risk audit across a stock watchlist")
    p_xray.add_argument("symbols", help="Comma-separated symbols, e.g. '300750,000333,002463'")

    p_fin = sub.add_parser("financials", help="Fetch unified 100M-CNY and pct financials plus 6D risk audit")
    p_fin.add_argument("symbol", help="Stock symbol, e.g. 300750")
    p_fin.add_argument("--periods", type=int, default=4)

    args = parser.parse_args()
    base_url, api_key = get_config()

    if args.cmd in (None, "mcp"):
        run_stdio_bridge()
    elif args.cmd == "tools":
        resp = post_mcp_rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, base_url, api_key)
        tools = ((resp or {}).get("result") or {}).get("tools") or []
        print(f"Qorex AI Paper ({base_url}) — {len(tools)} MCP Tools:")
        for i, t in enumerate(tools, 1):
            print(f"  {i:2d}. {t['name']:34s} {t['description']}")
    elif args.cmd == "search-tables":
        call_tool_cli("search_workpaper_tables", {"query": args.query, "limit": args.limit})
    elif args.cmd == "search-rag":
        call_tool_cli("search_rag_evidence", {"query": args.query, "limit": args.limit})
    elif args.cmd == "xray":
        call_tool_cli("xray_watchlist", {"symbols": args.symbols})
    elif args.cmd == "financials":
        call_tool_cli("get_financial_ground_truth", {"symbol": args.symbol, "periods": args.periods})


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] in ("tools", "search-tables", "search-rag", "xray", "financials", "-h", "--help"):
        cli_main()
    else:
        run_stdio_bridge()


if __name__ == "__main__":
    main()
