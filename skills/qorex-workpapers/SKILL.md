---
name: qorex-workpapers
description: Use Qorex AI Paper (19 deterministic MCP tools, 61,954+ structured workpaper Markdown tables, and whitelisted evidence RAG) for zero-hallucination equity/industry research, watchlist risk audits, and supply-chain impact analysis.
---

# Qorex AI Paper — Institutional Research & Risk Audit Skill

## When to Activate
Activate this skill whenever researching A-share / Hong Kong stocks, China industry supply chains, financial statement cross-checks, risk red-flags (lock-up cliffs, earnings rescheduling, goodwill, share pledges), or industry expectation gaps.

## Golden Anti-Hallucination Rules
1. **Never fabricate financial or valuation numbers.** Always retrieve canonical `亿元 (100M CNY)` / `%` figures via `get_financial_ground_truth` and verify final draft figures with `verify_numbers` before concluding.
2. **Always cite `as_of` dates and data provenance.**
3. **Strict objectivity:** Report objective valuation percentiles, peer matrices, and factual risk thresholds only. Never generate single-point price predictions or buy/sell trading instructions.

## Core Workflows

### 1. 6-Step Deep Research SOP
- **Step 0 (Scope & Concept Verification):** `research_scope(symbol)` + `scan_contradictions(query)`
- **Step 1 (Industry & Commodity Transmission):** `get_industry_brief(industry_or_symbol)` + `trace_supply_chain(keyword)` + `get_macro_commodity_transmission(query)`
- **Step 2 (Unified 亿元/% Financials & 6D Risk Audit):** `get_financial_ground_truth(symbol)` + `scan_risk_calendar(symbol)`
- **Step 3 (Peer Matrix & Valuation Percentiles):** `get_peer_valuation_brief(symbol)`
- **Step 4 (Post-Report Delta, Board Secretary Q&A & Quant Lens):** `get_catalyst_and_flow(symbol)` + `track_theme_lifecycle(query)` + `get_quant_and_master_lens(symbol)`
- **Step 5 (Table-RAG, Evidence-RAG & Final Verification):**
  - Search 61,954+ structured workpaper tables: `search_workpaper_tables(query)`
  - Search whitelisted qualitative evidence: `search_rag_evidence(query)`
  - Final numeric check: `verify_numbers(symbol)`
  - Full section reading (when authorized or on showcase symbols): `unlock_report_full(report_id, section_id)`

### 2. Daily Watchlist Batch Risk X-Ray
- Call `xray_watchlist(symbols="300750,000333,002463,...")` to inspect upcoming lock-up cliffs, earnings disclosure delays, share pledges, goodwill-to-equity ratios, and industry expectation-gap exposure in one call.
