# Qorex 研记 · MCP 6.0.0 财报原文核验与投研底座

[Qorex 研记首页](https://www.qorexaipaper.com/) · [全市场热力图](https://www.qorexaipaper.com/index.html) · [每日事记](https://www.qorexaipaper.com/events.html) · [MCP 6.0.0 接入中心](https://www.qorexaipaper.com/mcp.html) · [Agent Skill 文档](https://www.qorexaipaper.com/skill.md) · [在线服务清单](https://www.qorexaipaper.com/.well-known/mcp.json)

`qorex-paper-mcp` (`v2.1.0`) 是 [Qorex 研记](https://www.qorexaipaper.com/) 的官方 **MCP 6.0.0** 本地 stdio 桥接器与命令行工具（Python 3.9+，运行时零第三方依赖）。通过标准 Streamable HTTP 协议（`2025-11-25`）连接 `https://www.qorexaipaper.com/mcp`，将 11 个统一投研与原文核对工具（含每日事记与事实穿透）、5 个工作流提示词和 5 类只读资源接入 Claude Code、Cursor、Codex、Claude Desktop 及自定义 Python Agent。

## 快速体验公开示例（无需密钥）

```sh
python -m pip install git+https://github.com/Simommo888/qorex-paper-mcp
qorex-paper health
qorex-paper tools --public
qorex-paper sample
```

- `health`：读取 `/mcp/health`，返回线上 MCP 版本（`6.0.0`）、工具数（`11`）与最新快照日期。
- `tools --public`：读取 `/.well-known/mcp.json`，列出全部 11 个工具与可用 `view`。
- `sample`：打印宁德时代（`300750`）2026 年三季报公开核验原值、单位、口径及巨潮 PDF 页码直链。

也可以在克隆源码后不安装包直接运行 `python examples/quickstart_demo.py`。

## 从财务数字直接核对公告 PDF 原页

以[宁德时代（300750）个股档案](https://www.qorexaipaper.com/stock.html?symbol=300750) 2026 年三季报（2026-10-21 披露，1–9 月合并报表累计数）为例：

| 合并报表项目 | 公告原值（千元） | 折合人民币（亿元） | 法定公告原页 |
|---|---:|---:|---|
| 营业总收入 | 442,137,424 | 4,421.37424 | [利润表第 9 页](https://static.cninfo.com.cn/finalpage/2026-10-21/1225613175.PDF#page=9) |
| 归属于母公司股东的净利润 | 64,530,063 | 645.30063 | [利润表第 10 页](https://static.cninfo.com.cn/finalpage/2026-10-21/1225613175.PDF#page=10) |
| 经营活动产生的现金流量净额 | 61,625,487 | 616.25487 | [现金流量表第 11 页](https://static.cninfo.com.cn/finalpage/2026-10-21/1225613175.PDF#page=11) |

港股标的同样支持原表定位，例如[腾讯控股（HK00700）](https://www.qorexaipaper.com/stock.html?symbol=HK00700) 2026 年中期报告简明综合收益表位于[港交所 PDF 第 25 页](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0825/2026082500557_c.pdf#page=25)（印刷页码 24）。

## 客户端接入方式

线上默认端点：`https://www.qorexaipaper.com/mcp`（Streamable HTTP，JSON-RPC 2.0，协议版本 `2025-11-25`）。密钥请在[我的账户](https://www.qorexaipaper.com/me)中生成或轮换，仅存放在本地密钥管理或私有环境变量 `QOREX_MCP_KEY`（兼容 `QOREX_API_KEY`）中，切勿提交到仓库或写入对话日志。

- **Claude Code**：
  ```sh
  claude mcp add --transport http qorex https://www.qorexaipaper.com/mcp \
    -H "Authorization: Bearer $QOREX_MCP_KEY"
  ```
- **Cursor / 远程 HTTP 客户端**：参考 [examples/cursor_mcp.json](examples/cursor_mcp.json)，直接配置 `https://www.qorexaipaper.com/mcp` 与 Bearer 请求头。
- **Claude Desktop / 本地 stdio 桥接**：参考 [examples/claude_desktop_config.json](examples/claude_desktop_config.json)，通过 `uvx` 或 `qorex-paper-mcp` 启动本地桥接器，自动协商并透传 `MCP-Protocol-Version`。
- **Agent 投研与校稿规范**：直接复用仓库内 [skills/qorex-workpapers/SKILL.md](skills/qorex-workpapers/SKILL.md)（与线上 [skill.md](https://www.qorexaipaper.com/skill.md) 保持同步）。

### 端点兼容说明

| 端点 | 说明 | 服务清单 |
|---|---|---|
| `https://www.qorexaipaper.com/mcp` | 默认入口，列出 MCP 6.0.0 全部 11 工具，同时兼容旧版 v5 工具名调用 | [/.well-known/mcp.json](https://www.qorexaipaper.com/.well-known/mcp.json) |
| `https://www.qorexaipaper.com/mcp/v6` | 纯 v6 端点，仅接受 MCP 6.0.0 工具契约 | [/.well-known/mcp-v6.json](https://www.qorexaipaper.com/.well-known/mcp-v6.json) |
| `https://www.qorexaipaper.com/mcp/v5` | 历史兼容端点（如需保留 v5 `tools/list` 与返回结构，可设 `QOREX_BASE_URL=https://www.qorexaipaper.com/mcp/v5`） | [/.well-known/mcp-v5.json](https://www.qorexaipaper.com/.well-known/mcp-v5.json) |

## MCP 6.0.0 十一大统一工具

| # | 工具名 | 可选视图 / 模式 | 典型场景 |
|---:|---|---|---|
| 1 | `get_market_data` | `overview`, `quote`, `bars`, `valuation`, `flows`, `events`, `macro` | 全市场涨跌宽度、个股行情与复权 K 线、资金流、宏观大宗 |
| 2 | `get_company` | `brief`, `statements`, `ratios`, `valuation`, `ownership`, `dividends`, `risks` | 公司财务总览、多期原表、核心比率、股权与风险排雷 |
| 3 | `analyze_business` | `segments`, `kpis`, `profit_bridge`, `cash_bridge`, `reconciliation` | 主营分部拆分、关键经营指标、利润/现金流桥与分部勾稽 |
| 4 | `compare_companies` | `basis` / `contrast_basis` (`ytd` vs `quarter`) | 多家同业在同一报告期和统一口径下的横向对比 |
| 5 | `screen_stocks` | `template` / `contrast_template` / 最多 8 个 AND 条件 | 结构化条件选股与口径对比（如营业总收入 vs 营业收入） |
| 6 | `research_industry` | `overview`, `cycle`, `chain`, `exposure`, `debate` | 行业景气周期、产业链映射、主题实际收入敞口与多空分歧 |
| 7 | `search_evidence` | `catalog`, `fact`, `page`, `tables`, `chunks`, `report` | 检索公告原文页、法定事实项、研报表格与已授权底稿证据 |
| 8 | `verify_claims` | 每批最多 50 条逐行声明 | 校稿核对财报数字，输出 `MATCH / UNIT_MATCH / CALIBER_DIFF / CONFLICT / UNVERIFIABLE` |
| 9 | `test_thesis` | `archive`, `evaluate`, `required` | 验算用户研究假设条件、倒推单季/年度所需增量门槛 |
| 10 | `track_changes` | `brief`, `changes`, `calendar`, `exposure`, `impact` | 追踪财报更正、公告增量与历史筛选条件受影响清单 |
| 11 | `get_market_events` | `brief`, `feed`, `debates`, `calendar` | 每日盘面简报、Qorex 今日聚焦龙头横评、实时财经事实穿透与未来 90 天解禁日程 |

- **5 个内置工作流 Prompts**：`audit_financial_claims`、`bear_case_stress_test`、`watchlist_weekly_checkup`、`industry_cycle_deepdive`、`write_research_memo`。
- **5 类只读 Resources**：`qorex://rules/caliber`、`qorex://frameworks/{industry}`、`qorex://catalog/metrics`、`qorex://catalog/screens`、`qorex://catalog/coverage`。

## CLI 命令示例（需配置 `QOREX_MCP_KEY`）

```sh
# 查看已鉴权工具目录
qorex-paper tools

# 全市场宽基与涨跌概览 (get_market_data)
qorex-paper market --view overview --date 2026-12-29

# 公司简报与关键财务指标 (get_company)
qorex-paper company 300750 --view brief --period 2026-09-30 --metrics total,net,ocf

# 分部勾稽核对 (analyze_business)
qorex-paper business 300750 --view reconciliation --period 2026-06-30 --dimension product

# 同业累计与单季对比 (compare_companies)
qorex-paper compare 300750,300014,002074 --period 2026-09-30 --metrics net --basis ytd --contrast-basis quarter

# 模板选股与口径差异对照 (screen_stocks)
qorex-paper screen --template total_up_ocf_down --contrast-template sales_up_ocf_down --period 2026-09-30

# 行业主题收入敞口核查 (research_industry)
qorex-paper industry 储能电池 --view exposure --symbols 300750,300014 --period 2026-06-30

# 检索公告原页或研报表格 (search_evidence)
qorex-paper evidence --mode page --report-id 1225645132 --page 8 --query "营业总收入 营业收入"
qorex-paper evidence --mode tables --query "毛利率" --limit 3

# 每日事记、Qorex 聚焦与事实穿透 (get_market_events)
qorex-paper events --view brief
qorex-paper events --view feed --query "铜" --limit 4
qorex-paper events --view feed --category original
qorex-paper events --view calendar --limit 8

# 通用直调任意 MCP 6.0.0 工具（如 verify_claims / test_thesis / track_changes）
qorex-paper call track_changes --args '{"view":"impact","symbols":["600354"],"since":"2026-10-28","rules":[{"id":"profit_floor","symbol":"600354","metric":"net","period":"2026-09-30","basis":"ytd","op":"gte","value":"1.18","unit":"亿元"}]}'
```

## Development

```sh
python -m unittest discover -s tests -v
```

所有本地单测均使用内建模拟服务器，无需联网或账号。[MIT License](LICENSE)。本站与本工具仅用于客观信息检索、法定披露原文核验与研究辅助，不构成任何证券投资建议。
