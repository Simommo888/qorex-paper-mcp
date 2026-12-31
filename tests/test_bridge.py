"""Exercise the packaged MCP 6.0.0 client against a local Qorex-shaped HTTP service."""

import contextlib
import io
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from qorex_paper_mcp import server
from qorex_paper_mcp.transport import (
    DEFAULT_BASE_URL,
    TransportError,
    canonical_base,
    canonical_mcp_url,
)

TEST_KEY = "local-test-key"

V6_TOOLS = [
    "get_market_data",
    "get_company",
    "analyze_business",
    "compare_companies",
    "screen_stocks",
    "research_industry",
    "search_evidence",
    "verify_claims",
    "test_thesis",
    "track_changes",
]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, obj, code=200):
        self.send_response(code)
        if obj is not None:
            self.send_header("Content-Type", "application/json")
        if code == 307:
            self.send_header("Location", "/other")
        self.end_headers()
        if obj is not None:
            self.wfile.write(json.dumps(obj).encode("utf-8"))

    def do_GET(self):
        self.server.calls.append((self.path, self.headers.get("Authorization"), None, None))
        if self.path == "/.well-known/mcp.json":
            self.reply({
                "version": "6.0.0",
                "tools": V6_TOOLS,
                "tool_views": {"get_company": ["brief", "statements"]},
            })
        elif self.path == "/mcp/health":
            self.reply({"status": "ok", "mcp_version": "6.0.0", "tools": 10, "as_of": "2026-12-30"})
        elif self.path == "/v1/services/filing-facts?symbol=300750&period=2026-09-30":
            self.reply({"symbol": "300750", "period": "2026-09-30", "items": [{"page": 9}]})
        else:
            self.reply({}, 404)

    def do_POST(self):
        msg = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        auth = self.headers.get("Authorization")
        proto = self.headers.get("MCP-Protocol-Version")
        self.server.calls.append((self.path, auth, proto, msg))
        if self.server.status != 200 and self.path.startswith("/mcp"):
            return self.reply({"debug": TEST_KEY}, self.server.status)
        if self.path not in ("/mcp", "/mcp/v6", "/mcp/v5") or auth != "Bearer " + TEST_KEY:
            return self.reply({}, 401)
        if "id" not in msg:
            return self.reply(None, 202)
        if msg["method"] == "tools/list":
            obj = {"tools": [{"name": t, "description": f"{t} desc"} for t in V6_TOOLS]}
        elif msg["method"] == "initialize":
            obj = {
                "protocolVersion": "2025-11-25",
                "serverInfo": {"name": "Qorex", "version": "6.0.0"},
            }
        else:
            if self.server.use_structured:
                obj = {
                    "isError": self.server.tool_error,
                    "structuredContent": {"ok": not self.server.tool_error, "tool": msg["params"]["name"]},
                    "content": [{"type": "text", "text": "fallback"}],
                }
            else:
                obj = {
                    "isError": self.server.tool_error,
                    "content": [{"type": "text", "text": "example"}],
                }
        self.reply({"jsonrpc": "2.0", "id": msg["id"], "result": obj})


class TestBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = HTTPServer(("127.0.0.1", 0), Handler)
        cls.root = f"http://127.0.0.1:{cls.http.server_port}"
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.thread.join()
        cls.http.server_close()

    def setUp(self):
        self.http.calls = []
        self.http.status = 200
        self.http.tool_error = False
        self.http.use_structured = False

    def cli(self, *args, key=TEST_KEY, key_var="QOREX_MCP_KEY", base=None, input_text=""):
        stdout, stderr = io.StringIO(), io.StringIO()
        env = {key_var: key, "QOREX_BASE_URL": base or self.root, "NO_PROXY": "*"}
        code = 0
        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(sys, "argv", ["qorex-paper", *args]),
            mock.patch.object(sys, "stdin", io.StringIO(input_text)),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            try:
                server.main()
            except SystemExit as exc:
                code = exc.code
        return code, stdout.getvalue(), stderr.getvalue()

    def test_canonical_urls(self):
        self.assertEqual(canonical_base("https://qorexaipaper.com/"), DEFAULT_BASE_URL)
        self.assertEqual(canonical_mcp_url("https://qorexaipaper.com"), DEFAULT_BASE_URL + "/mcp")
        self.assertEqual(canonical_mcp_url("https://www.qorexaipaper.com/mcp/v6"), DEFAULT_BASE_URL + "/mcp/v6")
        self.assertEqual(canonical_mcp_url("https://www.qorexaipaper.com/mcp/v5/"), DEFAULT_BASE_URL + "/mcp/v5")
        for url in (
            "http://example.org",
            "https://token@example.org",
            "https://example.org/?key=test",
            "https://www.qorexaipaper.com/other",
            "not a URL",
        ):
            with self.assertRaises(TransportError):
                canonical_base(url)

    def test_public_endpoints(self):
        for args, key in [(("tools",), ""), (("tools", "--public"), TEST_KEY)]:
            code, out, err = self.cli(*args, key=key)
            self.assertEqual((code, err), (0, ""))
            self.assertIn("10 MCP tools (MCP 6.0.0 public", out)
            self.assertIn("get_company  [brief, statements]", out)
            self.assertEqual(self.http.calls[-1][:2], ("/.well-known/mcp.json", None))

        code, out, err = self.cli("health", key="")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["mcp_version"], "6.0.0")

        code, out, err = self.cli("sample", key="")
        self.assertEqual((code, err), (0, ""))
        parsed = json.loads(out)
        self.assertEqual(parsed["filing"]["items"][0]["page"], 9)
        self.assertTrue(parsed["company_page"].endswith("/stock.html?symbol=300750"))

    def test_key_env_compatibility(self):
        # Legacy QOREX_API_KEY env var remains supported
        code, out, err = self.cli("tools", key=TEST_KEY, key_var="QOREX_API_KEY")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("10 MCP tools (authenticated tools/list)", out)

        # Missing key fails before any network call
        self.http.calls.clear()
        code, out, err = self.cli("company", "300750", key="")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("QOREX_MCP_KEY", err)
        self.assertEqual(self.http.calls, [])

    def test_versioned_endpoint_path(self):
        code, out, err = self.cli("company", "300750", base=self.root + "/mcp/v6")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(self.http.calls[-1][0], "/mcp/v6")
        self.assertEqual(self.http.calls[-1][2], "2025-11-25")

    def test_all_v6_commands(self):
        cases = [
            (
                ["market", "--view", "overview", "--date", "2026-12-29"],
                "get_market_data",
                {"view": "overview", "market_date": "2026-12-29"},
            ),
            (
                ["company", "300750", "--view", "brief", "--period", "2026-09-30", "--metrics", "total,net,ocf"],
                "get_company",
                {"company": "300750", "view": "brief", "period": "2026-09-30", "metrics": ["total", "net", "ocf"]},
            ),
            (
                ["business", "300750", "--view", "reconciliation", "--period", "2026-06-30", "--dimension", "product"],
                "analyze_business",
                {"company": "300750", "view": "reconciliation", "period": "2026-06-30", "dimension": "product"},
            ),
            (
                ["compare", "300750,300014,002074", "--period", "2026-09-30", "--metrics", "net", "--basis", "ytd", "--contrast-basis", "quarter"],
                "compare_companies",
                {"symbols": ["300750", "300014", "002074"], "metrics": ["net"], "period": "2026-09-30", "basis": "ytd", "contrast_basis": "quarter"},
            ),
            (
                ["screen", "--template", "total_up_ocf_down", "--contrast-template", "sales_up_ocf_down", "--period", "2026-09-30", "--limit", "15"],
                "screen_stocks",
                {"limit": 15, "template": "total_up_ocf_down", "contrast_template": "sales_up_ocf_down", "period": "2026-09-30"},
            ),
            (
                ["industry", "储能电池", "--view", "exposure", "--symbols", "300750,300014", "--period", "2026-06-30"],
                "research_industry",
                {"topic": "储能电池", "view": "exposure", "symbols": ["300750", "300014"], "period": "2026-06-30"},
            ),
            (
                ["evidence", "--mode", "page", "--report-id", "1225645132", "--page", "8", "--query", "营业总收入"],
                "search_evidence",
                {"mode": "page", "report_id": "1225645132", "page": 8, "query": "营业总收入"},
            ),
            (
                ["call", "verify_claims", "--args", '{"symbol":"300750","claims":[{"id":"l1"}]}'],
                "verify_claims",
                {"symbol": "300750", "claims": [{"id": "l1"}]},
            ),
            (
                ["facts", "300750", "--period", "2026-09-30"],
                "search_evidence",
                {"mode": "fact", "symbol": "300750", "period": "2026-09-30"},
            ),
            (
                ["financials", "HK00700", "--periods", "2"],
                "get_company",
                {"company": "HK00700", "view": "statements", "periods": 2},
            ),
        ]
        for args, tool, kw in cases:
            with self.subTest(args=args):
                self.assertEqual(self.cli(*args), (0, "example\n", ""))
                self.assertEqual(self.http.calls[-1][3]["params"], {"name": tool, "arguments": kw})

    def test_structured_content_preferred(self):
        self.http.use_structured = True
        code, out, err = self.cli("company", "300750")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out), {"ok": True, "tool": "get_company"})

    def test_validation_before_network(self):
        for args in (
            ["facts", "HK00700"],
            ["facts", "300750", "--period", "2026-02-31"],
            ["call", "verify_claims", "--args", "[]"],
        ):
            self.assertEqual(self.cli(*args)[0], 2)
        self.assertFalse(self.http.calls)

    def test_http_errors_redact_secret(self):
        for code in (301, 307, 308, 401, 403, 429, 500, 503):
            self.http.status = code
            before = len(self.http.calls)
            status, out, err = self.cli("tools")
            self.assertEqual((status, out), (1, ""))
            self.assertIn(str(code), err)
            self.assertNotIn(TEST_KEY, err)
            self.assertEqual(len(self.http.calls), before + 1)

    def test_tool_error(self):
        self.http.tool_error = True
        status, out, err = self.cli("company", "300750")
        self.assertEqual((status, out), (1, ""))
        self.assertIn("example", err)

    def test_stdio_negotiates_protocol_and_recovers(self):
        init = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}}
        note = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        lst = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
        lines = ["bad", "null", "[]", json.dumps(init), json.dumps(note), json.dumps([note, lst])]
        code, out, err = self.cli(input_text="\n".join(lines))
        self.assertEqual((code, err), (0, ""))
        rows = [json.loads(x) for x in out.splitlines()]
        self.assertEqual(len(rows), 5)
        self.assertEqual([row["error"]["code"] for row in rows[:3]], [-32700, -32600, -32600])
        self.assertEqual(rows[3]["result"]["protocolVersion"], "2025-11-25")
        self.assertEqual(len(rows[4][0]["result"]["tools"]), 10)
        # Initialize omits MCP-Protocol-Version; subsequent notifications/calls include negotiated 2025-11-25
        self.assertIsNone(self.http.calls[0][2])
        self.assertEqual(self.http.calls[1][2], "2025-11-25")
        self.assertEqual(self.http.calls[-1][2], "2025-11-25")
