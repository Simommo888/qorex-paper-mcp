"""Command-line tools and a line-delimited stdio bridge for Qorex MCP 6.0.0."""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from typing import Any

from .transport import (
    DEFAULT_BASE_URL,
    DEFAULT_PROTOCOL_VERSION,
    TransportError,
    canonical_base,
    error,
    get_config,
    post_mcp_rpc,
    request_json,
)

__all__ = [
    "DEFAULT_BASE_URL",
    "cli_main",
    "get_config",
    "main",
    "post_mcp_rpc",
    "run_stdio_bridge",
]


def _utf8(*streams):
    for stream in streams:
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def _handle_line(line: str, base_url: str, api_key: str, state: dict[str, str]):
    try:
        msg = json.loads(line)
    except (ValueError, RecursionError):
        return error(None, -32700, "Parse error")

    def dispatch(item):
        resp = post_mcp_rpc(
            item,
            base_url,
            api_key,
            protocol_version=state.get("protocol_version", DEFAULT_PROTOCOL_VERSION),
        )
        if (
            isinstance(item, dict)
            and item.get("method") == "initialize"
            and isinstance(resp, dict)
            and isinstance(resp.get("result"), dict)
            and isinstance(resp["result"].get("protocolVersion"), str)
        ):
            state["protocol_version"] = resp["result"]["protocolVersion"]
        return resp

    if not isinstance(msg, list):
        return dispatch(msg)
    if not msg:
        return error(None, -32600, "Invalid empty batch")
    responses = [dispatch(item) for item in msg]
    return [r for r in responses if r is not None] or None


def run_stdio_bridge() -> None:
    _utf8(sys.stdin, sys.stdout, sys.stderr)
    base, key = get_config()
    state = {"protocol_version": DEFAULT_PROTOCOL_VERSION}
    for line in sys.stdin:
        if line.strip():
            response = _handle_line(line, base, key, state)
            if response is not None:
                print(json.dumps(response, ensure_ascii=True, allow_nan=False), flush=True)


def _rpc(method: str, params: dict[str, Any]) -> dict[str, Any]:
    base, key = get_config()
    result = post_mcp_rpc(
        {"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        base,
        key,
        protocol_version=DEFAULT_PROTOCOL_VERSION,
    )
    if result and "error" in result:
        message = result["error"].get("message", "RPC failed")
        raise TransportError(str(message).replace(key, "[redacted]") if key else str(message))
    if not result or not isinstance(result.get("result"), dict):
        raise TransportError("Missing JSON-RPC result")
    return result["result"]


def call_tool_cli(tool_name: str, arguments: dict[str, Any]) -> None:
    result = _rpc("tools/call", {"name": tool_name, "arguments": arguments})
    _, key = get_config()
    structured = result.get("structuredContent")
    messages = [
        b.get("text")
        for b in result.get("content", [])
        if isinstance(b, dict) and b.get("type") == "text" and b.get("text")
    ]
    if result.get("isError"):
        if messages:
            err_msg = "\n".join(messages)
        elif structured is not None:
            err_msg = json.dumps(structured, ensure_ascii=False, indent=2)
        else:
            err_msg = "Tool call returned an error."
        raise TransportError(err_msg.replace(key, "[redacted]") if key else err_msg)
    if structured is not None:
        print(json.dumps(structured, ensure_ascii=False, indent=2))
        return
    if not messages:
        raise TransportError("Tool returned no content.")
    print("\n".join(messages))


def list_tools(public: bool = False) -> None:
    base, key = get_config()
    origin = canonical_base(base)
    manifest: dict[str, Any] = {}
    if public or not key:
        manifest = request_json(origin + "/.well-known/mcp.json")
        tools = manifest.get("tools")
        version = manifest.get("version") or "6.0.0"
        source = f"MCP {version} public manifest, calls require a Bearer key"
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
            views = (manifest.get("tool_views") or {}).get(tool)
            suffix = f"  [{', '.join(views)}]" if isinstance(views, list) and views else ""
            print(f"{i:2d}. {tool}{suffix}")
        else:
            print(f"{i:2d}. {tool['name']:24s} {tool.get('description', '')}")


def _symbol_a(value: str) -> str:
    if not re.fullmatch("[0-9]{6}", value):
        raise argparse.ArgumentTypeError("Expected a six-digit A-share symbol.")
    return value


def _symbol_any(value: str) -> str:
    v = value.strip().upper()
    if not re.fullmatch(r"(?:[0-9]{6}|HK[0-9]{5})", v):
        raise argparse.ArgumentTypeError("Expected a 6-digit A-share code or HK + 5 digits (e.g. 300750, HK00700).")
    return v


def _date(value: str) -> str:
    if not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise argparse.ArgumentTypeError("Expected YYYY-MM-DD.")
    return datetime.date.fromisoformat(value).isoformat()


def _csv_list(value: str) -> list[str]:
    items = [part.strip() for part in value.split(",") if part.strip()]
    if not items:
        raise argparse.ArgumentTypeError("Expected a comma-separated list.")
    return items


def _json_obj(value: str) -> dict[str, Any]:
    try:
        obj = json.loads(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Expected valid JSON object: {exc}") from None
    if not isinstance(obj, dict):
        raise argparse.ArgumentTypeError("Expected a JSON object for --args.")
    return obj


def _run(args) -> None:
    if args.cmd in (None, "mcp"):
        run_stdio_bridge()
    elif args.cmd == "tools":
        list_tools(args.public)
    elif args.cmd == "health":
        base, _ = get_config()
        data = request_json(canonical_base(base) + "/mcp/health")
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif args.cmd == "sample":
        base, _ = get_config()
        origin = canonical_base(base)
        data = request_json(origin + "/v1/services/filing-facts?symbol=300750&period=2026-09-30")
        if (
            data.get("symbol") != "300750"
            or data.get("period") != "2026-09-30"
            or not data.get("items")
            or data.get("locked")
        ):
            raise TransportError("The public filing example is unavailable.")
        print(
            json.dumps(
                {"company_page": origin + "/stock.html?symbol=300750", "filing": data},
                ensure_ascii=False,
                indent=2,
            )
        )
    elif args.cmd == "market":
        payload: dict[str, Any] = {"view": args.view}
        if args.date:
            payload["market_date"] = args.date
        if args.symbol:
            payload["symbol"] = args.symbol
        call_tool_cli("get_market_data", payload)
    elif args.cmd == "company":
        payload = {"company": args.company, "view": args.view}
        if args.period:
            payload["period"] = args.period
        if args.periods is not None:
            payload["periods"] = args.periods
        if args.metrics:
            payload["metrics"] = args.metrics
        call_tool_cli("get_company", payload)
    elif args.cmd == "business":
        payload = {"company": args.company, "view": args.view}
        if args.period:
            payload["period"] = args.period
        if args.dimension:
            payload["dimension"] = args.dimension
        call_tool_cli("analyze_business", payload)
    elif args.cmd == "compare":
        payload = {"symbols": args.symbols, "metrics": args.metrics}
        if args.period:
            payload["period"] = args.period
        if args.basis:
            payload["basis"] = args.basis
        if args.contrast_basis:
            payload["contrast_basis"] = args.contrast_basis
        call_tool_cli("compare_companies", payload)
    elif args.cmd == "screen":
        payload = {"limit": args.limit}
        if args.template:
            payload["template"] = args.template
        if args.contrast_template:
            payload["contrast_template"] = args.contrast_template
        if args.period:
            payload["period"] = args.period
        call_tool_cli("screen_stocks", payload)
    elif args.cmd == "industry":
        payload = {"topic": args.topic, "view": args.view}
        if args.symbols:
            payload["symbols"] = args.symbols
        if args.period:
            payload["period"] = args.period
        call_tool_cli("research_industry", payload)
    elif args.cmd == "evidence":
        payload = {"mode": args.mode}
        if args.query:
            payload["query"] = args.query
        if args.symbol:
            payload["symbol"] = args.symbol
        if args.period:
            payload["period"] = args.period
        if args.report_id:
            payload["report_id"] = args.report_id
        if args.page is not None:
            payload["page"] = args.page
        if args.limit is not None:
            payload["limit"] = args.limit
        call_tool_cli("search_evidence", payload)
    elif args.cmd == "events":
        payload = {"view": args.view, "limit": args.limit}
        if args.category and args.category != "all":
            payload["category"] = args.category
        if args.sector:
            payload["sector"] = args.sector
        if args.symbol:
            payload["symbol"] = args.symbol
        if args.query:
            payload["query"] = args.query
        if args.priority and args.priority != "all":
            payload["priority"] = args.priority
        call_tool_cli("get_market_events", payload)
    elif args.cmd == "call":
        call_tool_cli(args.tool, args.args)
    # Convenient v6-mapped shortcuts for v1.x CLI users
    elif args.cmd == "facts":
        payload = {"mode": "fact", "symbol": args.symbol}
        if args.period:
            payload["period"] = args.period
        call_tool_cli("search_evidence", payload)
    elif args.cmd == "financials":
        call_tool_cli(
            "get_company",
            {"company": args.symbol, "view": "statements", "periods": args.periods},
        )


def cli_main() -> None:
    _utf8(sys.stdin, sys.stdout, sys.stderr)
    parser = argparse.ArgumentParser(
        description="Qorex AI Paper MCP 6.0.0 CLI and stdio bridge"
    )
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("mcp", help="Start the line-delimited stdio MCP bridge")

    tools = sub.add_parser("tools", help="List MCP 6.0.0 tools (public manifest when no key is set)")
    tools.add_argument("--public", action="store_true", help="Only read /.well-known/mcp.json")

    sub.add_parser("health", help="Check live Qorex MCP 6.0.0 service version and data date")
    sub.add_parser("sample", help="Read the public 300750 filing example without sending a key")

    # 1. get_market_data
    mkt = sub.add_parser("market", help="Query market breadth, quotes, bars, flows, events or macro")
    mkt.add_argument(
        "--view",
        default="overview",
        choices=("overview", "quote", "bars", "valuation", "flows", "events", "macro"),
    )
    mkt.add_argument("--date", type=_date, help="Trading date YYYY-MM-DD")
    mkt.add_argument("--symbol", type=_symbol_any, help="Optional stock or index symbol")

    # 2. get_company
    comp = sub.add_parser("company", help="Query company brief, statements, ratios, valuation or risks")
    comp.add_argument("company", help="Company code (e.g. 300750, HK00700) or name")
    comp.add_argument(
        "--view",
        default="brief",
        choices=("brief", "statements", "ratios", "valuation", "ownership", "dividends", "risks"),
    )
    comp.add_argument("--period", type=_date, help="Reporting period end YYYY-MM-DD")
    comp.add_argument("--periods", type=int, help="Number of historical periods")
    comp.add_argument("--metrics", type=_csv_list, help="Comma-separated metrics, e.g. total,net,ocf")

    # 3. analyze_business
    biz = sub.add_parser("business", help="Inspect segments, KPIs, profit/cash bridges or reconciliation")
    biz.add_argument("company", help="Company code or name")
    biz.add_argument(
        "--view",
        default="segments",
        choices=("segments", "kpis", "profit_bridge", "cash_bridge", "reconciliation"),
    )
    biz.add_argument("--period", type=_date, help="Reporting period end YYYY-MM-DD")
    biz.add_argument("--dimension", choices=("product", "region", "industry"), help="Segment dimension")

    # 4. compare_companies
    cmp_p = sub.add_parser("compare", help="Compare peers on aligned reporting periods and bases")
    cmp_p.add_argument("symbols", type=_csv_list, help="Comma-separated symbols, e.g. 300750,300014,002074")
    cmp_p.add_argument("--period", type=_date, help="Reporting period end YYYY-MM-DD")
    cmp_p.add_argument("--metrics", type=_csv_list, default=["net"], help="Comma-separated metrics")
    cmp_p.add_argument("--basis", choices=("ytd", "quarter"), default="ytd")
    cmp_p.add_argument("--contrast-basis", choices=("ytd", "quarter"), dest="contrast_basis")

    # 5. screen_stocks
    scr = sub.add_parser("screen", help="Run structured stock screening templates")
    scr.add_argument("--template", help="Template ID, e.g. total_up_ocf_down")
    scr.add_argument("--contrast-template", dest="contrast_template", help="Contrast template ID")
    scr.add_argument("--period", type=_date, help="Reporting period end YYYY-MM-DD")
    scr.add_argument("--limit", type=int, default=20)

    # 6. research_industry
    ind = sub.add_parser("industry", help="Research industry cycle, supply chain, exposure or debates")
    ind.add_argument("topic", help="Industry or theme name, e.g. 储能电池")
    ind.add_argument(
        "--view",
        default="overview",
        choices=("overview", "cycle", "chain", "exposure", "debate"),
    )
    ind.add_argument("--symbols", type=_csv_list, help="Optional comma-separated symbols")
    ind.add_argument("--period", type=_date, help="Reporting period end YYYY-MM-DD")

    # 7. search_evidence
    ev = sub.add_parser("evidence", help="Search filings, original pages, workpaper tables or RAG chunks")
    ev.add_argument(
        "--mode",
        default="tables",
        choices=("catalog", "fact", "page", "tables", "chunks", "report"),
    )
    ev.add_argument("--query", help="Search keywords")
    ev.add_argument("--symbol", type=_symbol_any, help="Optional symbol")
    ev.add_argument("--period", type=_date, help="Optional reporting period end YYYY-MM-DD")
    ev.add_argument("--report-id", dest="report_id", help="Announcement or report ID")
    ev.add_argument("--page", type=int, help="PDF physical page number")
    ev.add_argument("--limit", type=int, help="Max result rows")

    # 11. get_market_events
    mev = sub.add_parser("events", help="Read Qorex daily news, Focus briefs, fact penetration, debates or lockup calendar")
    mev.add_argument(
        "--view",
        default="brief",
        choices=("brief", "feed", "debates", "calendar"),
    )
    mev.add_argument(
        "--category",
        default="all",
        choices=("all", "original", "macro", "global", "industry", "company", "market"),
    )
    mev.add_argument("--sector", help="Optional Shenwan sector keyword, e.g. 有色金属")
    mev.add_argument("--symbol", type=_symbol_any, help="Optional 6-digit A-share code")
    mev.add_argument("--query", help="Optional keyword filter")
    mev.add_argument("--priority", default="all", choices=("all", "important"))
    mev.add_argument("--limit", type=int, default=8)

    # Generic direct caller for all 11 tools (including verify_claims, test_thesis, track_changes)
    direct = sub.add_parser("call", help="Invoke any MCP 6.0.0 tool directly with JSON arguments")
    direct.add_argument("tool", help="Tool name, e.g. verify_claims, test_thesis, track_changes")
    direct.add_argument("--args", type=_json_obj, default={}, help="JSON object of tool arguments")

    # v6-backed convenience aliases for earlier CLI workflows
    facts = sub.add_parser("facts", help="Shortcut: search_evidence --mode fact for an A-share filing")
    facts.add_argument("symbol", type=_symbol_a)
    facts.add_argument("--period", type=_date, help="Reporting period end YYYY-MM-DD")

    fin = sub.add_parser("financials", help="Shortcut: get_company --view statements")
    fin.add_argument("symbol", type=_symbol_any)
    fin.add_argument("--periods", type=int, default=4)

    try:
        _run(parser.parse_args())
    except TransportError as exc:
        parser.exit(1, f"Qorex: {exc}\n")


def main() -> None:
    cli_main()


if __name__ == "__main__":
    main()
