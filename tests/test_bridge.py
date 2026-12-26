"""Exercise the packaged client against a local Qorex-shaped HTTP service."""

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
from qorex_paper_mcp.transport import TransportError, canonical_base

TEST_KEY = "local-test-key"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, obj, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        if code == 307:
            self.send_header("Location", "/other")
        self.end_headers()
        if obj is not None:
            self.wfile.write(json.dumps(obj).encode())

    def do_GET(self):
        self.server.calls.append((self.path, self.headers.get("Authorization"), None))
        if self.path == "/.well-known/mcp.json":
            self.reply({"tools": ["get_filing_facts", "search_workpaper_tables"]})
        elif self.path == "/v1/services/filing-facts?symbol=300750&period=2026-09-30":
            self.reply({"symbol": "300750", "period": "2026-09-30", "items": [{"page": 9}]})
        else:
            self.reply({}, 404)

    def do_POST(self):
        msg = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        auth = self.headers.get("Authorization")
        self.server.calls.append((self.path, auth, msg))
        if self.server.status != 200 and self.path == "/mcp":
            return self.reply({"debug": TEST_KEY}, self.server.status)
        if self.path != "/mcp" or auth != "Bearer " + TEST_KEY:
            return self.reply({}, 401)
        if "id" not in msg:
            return self.reply(None, 202)
        if msg["method"] == "tools/list":
            obj = {"tools": [{"name": "get_filing_facts", "description": "sample"}]}
        elif msg["method"] == "initialize":
            obj = {"protocolVersion": "2025-03-26"}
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

    def cli(self, *args, key=TEST_KEY, input_text=""):
        stdout, stderr = io.StringIO(), io.StringIO()
        env = {"QOREX_API_KEY": key, "QOREX_BASE_URL": self.root, "NO_PROXY": "*"}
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

    def test_canonical(self):
        for suffix in ("", "/", "/mcp", "/mcp/"):
            self.assertEqual(
                canonical_base("https://qorexaipaper.com" + suffix), server.DEFAULT_BASE_URL
            )
        for url in (
            "http://example.org",
            "https://token@example.org",
            "https://example.org/?key=test",
            "not a URL",
        ):
            with self.assertRaises(TransportError):
                canonical_base(url)

    def test_public_tools(self):
        for args, key in [(("tools",), ""), (("tools", "--public"), TEST_KEY)]:
            code, out, err = self.cli(*args, key=key)
            self.assertEqual((code, err), (0, ""))
            self.assertIn("2 MCP tools (public", out)
            self.assertEqual(self.http.calls[-1], ("/.well-known/mcp.json", None, None))

    def test_public_filing(self):
        code, out, err = self.cli("sample")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["filing"]["items"][0]["page"], 9)
        self.assertIsNone(self.http.calls[-1][1])

    def test_missing_key(self):
        code, out, err = self.cli("facts", "300750", key="")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("QOREX_API_KEY", err)
        self.assertEqual(self.http.calls, [])

    def test_live_listing(self):
        code, out, err = self.cli("tools")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("authenticated tools/list", out)
        self.assertEqual(self.http.calls[-1][:2], ("/mcp", "Bearer " + TEST_KEY))

    def test_all_commands(self):
        cases = [
            (["facts", "000001"], "get_filing_facts", {"symbol": "000001"}),
            (
                ["facts", "300750", "--period", "2026-09-30"],
                "get_filing_facts",
                {"symbol": "300750", "period": "2026-09-30"},
            ),
            (
                [
                    "metrics",
                    "--symbol",
                    "300750",
                    "--dataset",
                    "employee_structure",
                    "--as-of",
                    "2026-09-30",
                ],
                "get_business_metrics",
                {"symbol": "300750", "dataset": "employee_structure", "as_of": "2026-09-30"},
            ),
            (["coverage", "--offset", "0"], "get_data_coverage", {"offset": 0}),
            (["xray", "300750,000333"], "xray_watchlist", {"symbols": "300750,000333"}),
            (
                ["financials", "300750"],
                "get_financial_ground_truth",
                {"symbol": "300750", "periods": 4},
            ),
            (
                ["search-tables", "毛利率"],
                "search_workpaper_tables",
                {"query": "毛利率", "limit": 3},
            ),
            (["search-rag", "液冷"], "search_rag_evidence", {"query": "液冷", "limit": 5}),
        ]
        for args, tool, kw in cases:
            with self.subTest(args=args):
                self.assertEqual(self.cli(*args), (0, "example\n", ""))
                self.assertEqual(self.http.calls[-1][2]["params"], {"name": tool, "arguments": kw})

    def test_validation_before_network(self):
        for args in (["facts", "HK00700"], ["facts", "300750", "--period", "2026-02-31"]):
            self.assertEqual(self.cli(*args)[0], 2)
        self.assertFalse(self.http.calls)

    def test_http_errors(self):
        for code in (301, 307, 308, 401, 403, 429, 500):
            self.http.status = code
            before = len(self.http.calls)
            status, out, err = self.cli("tools")
            self.assertEqual((status, out), (1, ""))
            self.assertIn(str(code), err)
            self.assertNotIn(TEST_KEY, err)
            self.assertEqual(len(self.http.calls), before + 1)

    def test_tool_error(self):
        self.http.tool_error = True
        status, out, err = self.cli("financials", "300750")
        self.assertEqual((status, out), (1, ""))
        self.assertIn("example", err)

    def test_stdio_recovers_from_bad_input(self):
        note = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        init = {"jsonrpc": "2.0", "id": 4, "method": "initialize"}
        lines = ["bad", "null", "[]", json.dumps(init), json.dumps(note), json.dumps([note, init])]
        code, out, err = self.cli(input_text="\n".join(lines))
        self.assertEqual((code, err), (0, ""))
        rows = [json.loads(x) for x in out.splitlines()]
        self.assertEqual(len(rows), 5)
        self.assertEqual([row["error"]["code"] for row in rows[:3]], [-32700, -32600, -32600])
        self.assertEqual(rows[3]["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(rows[4], [rows[3]])
