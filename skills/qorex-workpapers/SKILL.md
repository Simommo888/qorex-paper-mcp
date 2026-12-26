---
name: qorex-workpapers
description: Check A-share financial figures against original PDF pages, locate Hong Kong financial statements, and retrieve research tables, supporting text and risk data using Qorex AI Paper.
---

# Qorex 研记 · 财务核对和研究资料检索

Use this skill when a user wants filing-level evidence, company or industry research, a table from a research report, or a watchlist review. Keep the user's requested market, issuer and reporting period.

## Access and evidence

- [Company search](https://www.qorexaipaper.com/explore), [public reports](https://www.qorexaipaper.com/catalog), the [tool manifest](https://www.qorexaipaper.com/.well-known/mcp.json) and [worked examples](https://www.qorexaipaper.com/skill.md) are public.
- The [remote MCP service](https://www.qorexaipaper.com/guide) requires MCP access and a Bearer key in the client's private configuration. Do not request secrets in chat. Respect quotas, report access and locked responses. If tools are unavailable, use accessible public sources and describe any missing evidence.
- Confirm that the issuer, announcement, statement, period, column, units and currency match. Prefer the latest applicable correction. Keep missing, restricted, unverified and zero values distinct.
- Cite the exact original filing and page for each material amount. Include a company or report link when it supports the statement. Distinguish PDF page numbers from printed page numbers. Never invent links or present research forecasts as disclosed results.

## 财报原件核对

1. 确认证券代码和报告期，用 `get_data_coverage` 查看可用数据范围。用 `get_financial_ground_truth` 对照多期数值，用 `get_business_metrics` 查业务指标。标明数据版本和截止日期。
2. A 股逐项核对可调用 `get_filing_facts`，例如 `{"symbol":"300750","period":"2026-09-30"}`。保留 `label`、`basis`、`printed`、`unit`、`yuan`、`page`、`url` 及 `sha256`。例见[宁德时代三季报原值](https://www.qorexaipaper.com/stocks/300750.md)与[原公告利润表](https://static.cninfo.com.cn/finalpage/2026-10-21/1225613175.PDF#page=9)。
3. 区分单季、累计和期末。按原值计算，统一币种和单位后再舍入。确认同科目、合并范围和更正版本后，才用相邻的年内累计数求单季差额。注明复算方法。
4. 港股可从[公司档案例子](https://www.qorexaipaper.com/stocks/HK00700)定位港交所原件。仅有表页时，单项金额需另核。A 股专用的财报核对接口不用于港股。
5. 需要交叉检查时使用 `verify_numbers`，并回到公告逐项核实。对有冲突的结果列明差异与未能确定的原因。

## Research tasks

- Find companies and industries with `list_coverage`, `research_scope`, `get_industry_brief` and `market_radar`. Compare peers with `get_peer_valuation_brief` and `get_catalyst_and_flow`.
- Search [research tables](https://www.qorexaipaper.com/rag) using `search_workpaper_tables` and evidence using `search_rag_evidence`. Record the report ID, date, table or section title and applicable period. Read `get_report_summary` first. Use `unlock_report_full` only within the user's request and permissions.
- For company risk and market context, select relevant tools from `xray_watchlist`, `scan_risk_calendar`, `scan_contradictions`, `track_theme_lifecycle`, `get_quant_and_master_lens`, `trace_supply_chain` and `get_macro_commodity_transmission`. State any coverage limits. Keep analysis objective and avoid price targets or trade instructions.
