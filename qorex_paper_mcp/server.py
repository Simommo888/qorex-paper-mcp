"""Command-line tools and a line-delimited stdio bridge for Qorex AI Paper."""

import argparse
import datetime
import json
import re
import sys
from typing import Any

from .transport import (
    DEFAULT_BASE_URL,
    TransportError,
    error,
    get_config,
    post_mcp_rpc,
    request_json,
)

__all__ = ["DEFAULT_BASE_URL", "cli_main", "get_config", "main", "post_mcp_rpc", "run_stdio_bridge"]


def _utf8(*streams):
    for stream in streams:
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def _handle_line(line, base_url, api_key):
    try:
        msg = json.loads(line)
    except (ValueError, RecursionError):
        return error(None, -32700, "Parse error")
    if not isinstance(msg, list):
        return post_mcp_rpc(msg, base_url, api_key)
    if not msg:
        return error(None, -32600, "Invalid empty batch")
    responses = [post_mcp_rpc(item, base_url, api_key) for item in msg]
    return [r for r in responses if r is not None] or None


def run_stdio_bridge() -> None:
    _utf8(sys.stdin, sys.stdout, sys.stderr)
    base, key = get_config()
    for line in sys.stdin:
        if line.strip():
            response = _handle_line(line, base, key)
            if response is not None:
                print(json.dumps(response, ensure_ascii=True, allow_nan=False), flush=True)


def _rpc(method, params):
    base, key = get_config()
    result = post_mcp_rpc(
        {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, base, key
    )
    if result and "error" in result:
        message = result["error"].get("message", "RPC failed")
        raise TransportError(str(message).replace(key, "[redacted]") if key else str(message))
    if not result or not isinstance(result.get("result"), dict):
        raise TransportError("Missing JSON-RPC result")
    return result["result"]


def call_tool_cli(tool_name: str, arguments: dict[str, Any]) -> None:
    result = _rpc("tools/call", {"name": tool_name, "arguments": arguments})
    messages = [
        b.get("text")
        for b in result.get("content", [])
        if isinstance(b, dict) and b.get("type") == "text" and b.get("text")
    ]
    if not messages:
        raise TransportError("Tool returned no text content.")
    if result.get("isError"):
        _, key = get_config()
        message = "\n".join(messages)
        raise TransportError(message.replace(key, "[redacted]") if key else message)
    print("\n".join(messages))


def list_tools(public=False):
    base, key = get_config()
    if public or not key:
        tools = request_json(base + "/.well-known/mcp.json").get("tools")
        source = "public manifest, calls require an MCP key"
        public = True
    else:
        tools = _rpc("tools/list", {}).get("tools")
        source = "authenticated tools/list"

    def valid(tool):
        if public:
            return isinstance(tool, str) and bool(tool)
        return isinstance(tool, dict) and isinstance(tool.get("name"), str) and bool(tool["name"])

    if not isinstance(tools, list) or not tools or not all(map(valid, tools)):
        raise TransportError("Missing or malformed Qorex tool list.")
    print(f"Qorex AI Paper ({base}) — {len(tools)} MCP tools ({source})")
    for i, tool in enumerate(tools, 1):
        if isinstance(tool, str):
            print(f"{i:2d}. {tool}")
        else:
            print(f"{i:2d}. {tool['name']:34s} {tool.get('description', '')}")


def _symbol(value):
    if not re.fullmatch("[0-9]{6}", value):
        raise argparse.ArgumentTypeError("Expected a six-digit A-share symbol.")
    return value


def _date(value):
    if not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise argparse.ArgumentTypeError("Expected YYYY-MM-DD.")
    return datetime.date.fromisoformat(value).isoformat()


def _run(args):
    if args.cmd in (None, "mcp"):
        run_stdio_bridge()
    elif args.cmd == "tools":
        list_tools(args.public)
    elif args.cmd == "sample":
        base, _ = get_config()
        data = request_json(base + "/v1/services/filing-facts?symbol=300750&period=2026-09-30")
        if (
            data.get("symbol") != "300750"
            or data.get("period") != "2026-09-30"
            or not data.get("items")
            or data.get("locked")
        ):
            raise TransportError("The public filing example is unavailable.")
        print(
            json.dumps(
                {"company_page": base + "/stocks/300750", "filing": data},
                ensure_ascii=False,
                indent=2,
            )
        )
    elif args.cmd in ("search-tables", "search-rag"):
        name = "search_workpaper_tables" if args.cmd == "search-tables" else "search_rag_evidence"
        call_tool_cli(name, {"query": args.query, "limit": args.limit})
    elif args.cmd == "xray":
        call_tool_cli("xray_watchlist", {"symbols": args.symbols})
    elif args.cmd == "financials":
        call_tool_cli(
            "get_financial_ground_truth", {"symbol": args.symbol, "periods": args.periods}
        )
    elif args.cmd == "facts":
        fields = {"symbol": args.symbol}
        if args.period:
            fields["period"] = args.period
        call_tool_cli("get_filing_facts", fields)
    elif args.cmd in ("coverage", "metrics"):
        tool = "get_data_coverage" if args.cmd == "coverage" else "get_business_metrics"
        call_tool_cli(tool, {k: v for k, v in vars(args).items() if k != "cmd" and v is not None})


def cli_main() -> None:
    _utf8(sys.stdout, sys.stderr)
    parser = argparse.ArgumentParser(description="Qorex AI Paper CLI and MCP bridge")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("mcp", help="Start the stdio bridge")
    tools = sub.add_parser("tools", help="List tools (public manifest when no key is set)")
    tools.add_argument("--public", action="store_true", help="Only read the public manifest")
    sub.add_parser("sample", help="Read the public 300750 filing example without sending a key")
    for name, limit, help_text in (
        ("search-tables", 3, "Search research tables"),
        ("search-rag", 5, "Search text evidence"),
    ):
        search = sub.add_parser(name, help=help_text)
        search.add_argument("query")
        search.add_argument("--limit", type=int, default=limit)
    sub.add_parser("xray", help="Check a watchlist").add_argument("symbols")
    fin = sub.add_parser("financials", help="Fetch financial statements and risk data")
    fin.add_argument("symbol")
    fin.add_argument("--periods", type=int, default=4)
    facts = sub.add_parser("facts", help="Get A-share filing amounts, units, PDF pages and URLs")
    facts.add_argument("symbol", type=_symbol)
    facts.add_argument("--period", type=_date, help="Reporting period end, YYYY-MM-DD")
    for cmd, help_text in (
        ("coverage", "Inspect dataset coverage"),
        ("metrics", "Get business metrics"),
    ):
        p = sub.add_parser(cmd, help=help_text)
        p.add_argument("--dataset")
        p.add_argument("--symbol")
        p.add_argument("--offset", type=int)
        p.add_argument("--limit", type=int)
        if cmd == "metrics":
            p.add_argument("--series")
            p.add_argument("--as-of", type=_date, help="Record date cutoff, YYYY-MM-DD")
    try:
        _run(parser.parse_args())
    except TransportError as exc:
        parser.exit(1, f"Qorex: {exc}\n")


def main() -> None:
    cli_main()


if __name__ == "__main__":
    main()
