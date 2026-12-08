# Qorex Paper MCP (`qorex-paper-mcp`)

> **Verifiable Financial Ground-Truth, 61,954+ Structured Workpaper Tables Search & Risk Audit Engine for AI Agents.**  
> 面向 AI Agent 与专业研究者的「反幻觉 · 可证伪 · 时空对齐」结构化投研底稿层（Remote MCP / Stdio Bridge / CLI / Agent Skill）。

[![Protocol](https://img.shields.io/badge/MCP-Streamable_HTTP_%26_Stdio-175cd3)](https://qorexaipaper.com/guide)
[![Tools](https://img.shields.io/badge/Deterministic_Tools-19-067647)](https://qorexaipaper.com/guide)
[![Workpaper Tables](https://img.shields.io/badge/Indexed_Tables-61%2C954%2B-101828)](https://qorexaipaper.com/rag)
[![License: MIT](https://img.shields.io/badge/License-MIT-667085.svg)](./LICENSE)

---

## Why Qorex Paper? / 为什么投研 Agent 需要确定性底稿层？

Feeding raw 150-column financial statements and unverified web snippets directly into LLMs causes three fatal failures:
1. **Unit & Caliber Hallucinations (口径与单位幻觉):** Mixing `CNY`, `10k CNY`, and `100M CNY (亿元)` or single-quarter vs. YTD figures. Qorex pre-normalizes core statements into unified `亿元 / %` fields (~70% token reduction) with `verify_numbers` pre-publication checks.
2. **Survivorship & Hype Bias (缺少证伪与排雷):** Standard market APIs only report headlines—never telling your Agent about upcoming massive restricted-share lock-up cliffs, repeated earnings disclosure delays, 12-item 3-statement accounting cross-check anomalies, or fragile sell-side rumors.
3. **Fragmented Data Tables (表格被传统 RAG 切碎):** Qorex indexes **61,954+ intact Markdown data tables** extracted directly from 961 deep T1/T2/T5 research workpapers (`Table-RAG`), plus **45,000+ whitelisted qualitative evidence chunks** and **53 live A-vs-B industry expectation-gap debates**.

---

## Quick Start (30 Seconds) / 30 秒极速接入

### Option A: Native Streamable HTTP MCP (Recommended for Cursor / Antigravity / Claude Code / Codex / Cherry Studio)

Add to your MCP configuration (`mcp.json`):

```json
{
  "mcpServers": {
    "qorex-workpapers": {
      "url": "https://qorexaipaper.com/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_API_KEY"
      }
    }
  }
}
```

> **Free No-Key Open Showcase:** You can omit `Authorization` (or leave `YOUR_API_KEY` empty) to freely test the entire 19-tool suite on open showcase symbols (`300750`, `000333`, `000651`, `002463`, `600519`, `空调`) and market-wide risk/debate overviews!

### Option B: Zero-Dependency Stdio Bridge (`uvx` / `pip`, for Claude Desktop & Local Agent Frameworks)

Zero third-party Python dependencies (`Python >= 3.9` stdlib only):

```json
{
  "mcpServers": {
    "qorex-workpapers": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/Simommo888/qorex-paper-mcp",
        "qorex-paper-mcp"
      ],
      "env": {
        "QOREX_API_KEY": "YOUR_API_KEY"
      }
    }
  }
}
```

### Option C: Install the Agent Research SOP Skill

Copy [`skills/qorex-workpapers/SKILL.md`](./skills/qorex-workpapers/SKILL.md) into your Agent's skills directory:
- **Claude Code:** `~/.claude/skills/qorex-workpapers/SKILL.md`
- **Codex / Universal Agents:** `~/.agents/skills/qorex-workpapers/SKILL.md`

### Option D: Terminal CLI Quick Test

```bash
pip install git+https://github.com/Simommo888/qorex-paper-mcp

# List all 19 MCP tools
qorex-paper tools

# Search 61,954+ structured workpaper Markdown tables
qorex-paper search-tables "储能电池毛利率"

# Run batch risk X-Ray on a stock watchlist
qorex-paper xray "300750,000333,002463,688981"

# Fetch unified 亿元/% financials & 6D governance risk audit
qorex-paper financials 300750
```

---

## All 19 Deterministic MCP Tools / 全部 19 个确定性底稿工具

| Category | MCP Tool | Description |
|---|---|---|
| **Table & Evidence RAG** | `search_workpaper_tables` | Search **61,954+** intact Markdown data tables (capacity, cost breakdown, 10-year peer ROE, customer concentration) across 961 T1/T2/T5 workpapers. |
| **Table & Evidence RAG** | `search_rag_evidence` | Search **45,000+** whitelisted evidence chunks (workpaper chapters, cross-source sentiment dailies, T1 13D scorecards, industry fact cards, verified Board Secretary Q&As). |
| **Batch Risk & Chain** | `xray_watchlist` | One-call batch risk matrix for up to 30 stocks: upcoming lock-up cliffs (`亿元` & `% of float`), earnings rescheduling counts, share pledges, goodwill, and valuation percentiles. |
| **Batch Risk & Chain** | `trace_supply_chain` | Link commodity spot-futures basis (backwardation/contango) with upstream/midstream/downstream gross margins, ROE, and expectation-gap debates. |
| **6-Step Research SOP** | `list_coverage` | Query covered T1/T2/T5 workpapers, showcase symbols, and daily offline snapshot timestamp. |
| **6-Step Research SOP** | `market_radar` | Daily market breadth, cycle signals, 8 screening frameworks, TrendSonar hot themes, and SW industry valuation medians. |
| **6-Step Research SOP** | `research_scope` | Company profile, concept 3D authenticity verification (anti-hype check), and covered workpapers. |
| **6-Step Research SOP** | `get_industry_brief` | T2 industry tech-route/supply-demand/competition atoms + 5-year sector valuation percentiles & commodity spot data. |
| **6-Step Research SOP** | `get_financial_ground_truth` | Unified `亿元 / %` multi-period core financial statements, DuPont, business segments, T5 12-item accounting cross-checks & 6D governance risk audit. |
| **6-Step Research SOP** | `get_peer_valuation_brief` | Real-time peer comparison matrix, T5 10-year competitive positioning & 3y/5y/10y historical valuation percentiles. |
| **6-Step Research SOP** | `get_catalyst_and_flow` | Exact `Post-Report Delta` (price & PE/PB change since workpaper anchor date), chip win-rate (`cyq_perf`), institutional flows & 468-factor exposures. |
| **6-Step Research SOP** | `verify_numbers` | Pre-publication zero-hallucination numeric gate verifying latest close, PE/PB percentiles, 2-period `亿元` financials & goodwill/pledge figures. |
| **6-Step Research SOP** | `get_report_summary` | Free L1 executive highlights and full section/table directory for any of the 961 T1/T2/T5 workpapers. |
| **6-Step Research SOP** | `unlock_report_full` | Retrieve full sanitized Markdown text or specific `section_id` chapters (with 40–83 embedded tables per workpaper). |
| **Market Intelligence** | `scan_risk_calendar` | Market-wide upcoming restricted-share lock-up cliffs, financial report rescheduling alerts, high share pledges & high goodwill-to-equity watchlists. |
| **Market Intelligence** | `scan_contradictions` | 53 live institutional A-vs-B industry debates with consensus, expectation gap, fragile-evidence debunking, invalidators & future checkpoints. |
| **Market Intelligence** | `track_theme_lifecycle` | Theme lifecycle acceleration scores, chronological TrendSonar event timelines & full-text search across verified Board Secretary Q&As. |
| **Market Intelligence** | `get_quant_and_master_lens` | 468 transparent quantitative factor contracts, classic master strategy rankings & VCP volatility contraction leaders. |
| **Market Intelligence** | `get_macro_commodity_transmission` | Commodity spot vs. dominant futures basis, mutual fund industry allocation weights & structural macro indicators. |

---

## Compliance & Objective Information Disclaimer / 合规与客观信息服务声明

- **Objective Technical Data Only:** Qorex AI Paper and `qorex-paper-mcp` provide objective historical/daily-closing corporate data, mechanical financial-statement cross-checks, and structured research workpaper interfaces for software developers and AI Agents.
- **No Investment Advice:** Nothing provided by this tool or service constitutes securities investment consulting, target-price predictions,收益承诺, or buy/sell recommendations.
- **Copyright & Source Hygiene:** All indexed corpora strictly enforce a first-party & statutory-public-disclosure whitelist.
