#!/usr/bin/env python3
"""
Zero-key quickstart demo using Qorex AI Paper's open showcase symbols (e.g. 300750).
Override QOREX_BASE_URL or QOREX_API_KEY via environment variables if needed.
"""

import json
import os
import urllib.parse
import urllib.request

BASE = os.getenv("QOREX_BASE_URL", "https://qorexaipaper.com").rstrip("/")
API_KEY = os.getenv("QOREX_API_KEY", "")


def get_json(path: str) -> dict:
    headers = {"Accept": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    req = urllib.request.Request(f"{BASE}{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


if __name__ == "__main__":
    print("1) Step 2 Unified Financials (亿元 / %) for Open Showcase 300750:")
    fin = get_json("/v1/sop/financials/300750?periods=3")
    for row in fin.get("financial_panel_unified", []):
        print(f"   {row.get('report_date')}: Revenue={row.get('revenue_yi')}亿 | NetProfit={row.get('net_profit_attr_yi')}亿 | ROE={row.get('roe_pct')}%")

    print("\n2) Table-RAG Search across 61,954+ Workpaper Tables ('储能毛利率'):")
    q = urllib.parse.quote("储能毛利率")
    tbls = get_json(f"/v1/rag/tables?q={q}&limit=2")
    for t in tbls.get("tables", []):
        print(f"   [{t.get('report_id')}] {t.get('section_title')} ({t.get('row_count')}x{t.get('col_count')})")

    print("\n3) Watchlist Batch Risk X-Ray:")
    xray = get_json("/v1/services/watchlist-xray?symbols=300750,000333,002463")
    for item in xray.get("xray_matrix", []):
        print(f"   {item['symbol']} {item['stock_name']}: PE={item['pe_ttm']} (3y pctile {item['pe_pct_3y']}%) | Flags={item['objective_flags']}")
