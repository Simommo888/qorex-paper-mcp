# Qorex 研记 · 财报原文页码查询与研报表格检索

[Qorex AI Paper](https://www.qorexaipaper.com/) · [公司检索](https://www.qorexaipaper.com/explore) · [研报表格](https://www.qorexaipaper.com/rag) · [开发者指南](https://www.qorexaipaper.com/guide) · [MCP 工具目录](https://www.qorexaipaper.com/.well-known/mcp.json)

This Python bridge connects a local MCP client to Qorex AI Paper. Use the public examples to check a disclosed amount against the original PDF, then use the CLI or MCP tools for financial research. Python 3.9+, standard library at runtime.

## 从 A 股财报数字跳到公告 PDF 对应页

在[宁德时代（300750）公司档案](https://www.qorexaipaper.com/stocks/300750#sec-financials)选择报告期，点击带链接的金额。以下示例取自 2026 年三季报，表内金额是 1 月至 9 月的合并累计数。点击右栏可直接核对原行。

| 合并报表项目 | 人民币千元 | 公告 PDF |
|---|---:|---|
| 营业总收入 | 442,137,424 | [利润表第 9 页](https://static.cninfo.com.cn/finalpage/2026-10-21/1225613175.PDF#page=9) |
| 归属于母公司股东的净利润（归母净利润） | 64,530,063 | [利润表第 10 页](https://static.cninfo.com.cn/finalpage/2026-10-21/1225613175.PDF#page=10) |
| 经营活动产生的现金流量净额 | 61,625,487 | [现金流量表第 11 页](https://static.cninfo.com.cn/finalpage/2026-10-21/1225613175.PDF#page=11) |

[原表金额、单位和页码](https://www.qorexaipaper.com/stocks/300750.md)也有 Markdown 版。若阅读器停在首页，可手动输入链接中 `#page=` 对应的 PDF 页序。换算亿元时将千元数除以 100,000。计算单季数需对齐前后两份报表的币种、单位、合并范围和更正版本。

港股的公开资料可能只定位到报表。例如[腾讯控股（HK00700）](https://www.qorexaipaper.com/stocks/HK00700)的 2026 年中期报告，简明综合收益表在[港交所 PDF 第 25 页](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0825/2026082500557_c.pdf#page=25)，印刷页码是 24。逐项金额、期间和币种需要另行核对。

## Try the public example / 公开示例

```sh
python -m pip install git+https://github.com/Simommo888/qorex-paper-mcp
qorex-paper tools --public
qorex-paper sample
```

`tools --public` reads the live tool names. `sample` prints the company link, original amounts, units, reporting basis and PDF links for the public example above. Both requests omit the API key. From a source checkout you can also run `python examples/quickstart_demo.py` without installing the package.

## Remote MCP 与本地桥接

Remote endpoint: [https://www.qorexaipaper.com/mcp](https://www.qorexaipaper.com/guide). The service uses JSON-RPC over HTTP with JSON responses. MCP requests, including initialization and `tools/list`, require a Bearer key with MCP access. Tool calls are subject to the account's quota and report permissions. Public examples are available without an account.

- **Remote HTTP** · 在支持远程 MCP 的客户端中参考 [Cursor 配置](examples/cursor_mcp.json)。请求地址使用 `https://www.qorexaipaper.com/mcp`，请求头为 `Authorization: Bearer YOUR_API_KEY`。
- **Local stdio** · 参考 [Claude Desktop 配置](examples/claude_desktop_config.json)，或在安装后启动 `qorex-paper-mcp`。在运行进程的私有环境变量中设置 `QOREX_API_KEY`。仅在使用自己信任的服务时覆盖 `QOREX_BASE_URL`。桥接器不会把凭据转发到重定向目标。
- **Agent instructions** · [研究与引用步骤](skills/qorex-workpapers/SKILL.md)说明如何核对来源、保留口径和标记缺项。

Keep actual keys in a local secret store. Replace placeholders only in your private configuration. Never commit credentials or include them in prompts or shared logs.

## CLI examples / 需要 MCP 权限的命令

```sh
qorex-paper tools
qorex-paper coverage --dataset daily_quotes --symbol 300750
qorex-paper facts 300750 --period 2026-09-30
qorex-paper metrics --dataset employee_structure --symbol 300750 --limit 2
qorex-paper financials 300750 --periods 4
qorex-paper search-tables "毛利率" --limit 3
qorex-paper search-rag "液冷"
qorex-paper xray "300750,000333,002463"
```

With a key, `tools` calls the authenticated server. Without a key it labels the public manifest. A rejected key fails visibly. HTTP 401 indicates an authentication problem, 403 requires an access check and 429 means a limit was reached. Check the account before repeating a request.

| Task | MCP tools |
|---|---|
| 数据覆盖、逐项公告、业务指标 | `get_data_coverage`, `get_filing_facts`, `get_business_metrics` |
| 研究范围与报告 | `list_coverage`, `research_scope`, `get_report_summary`, `unlock_report_full` |
| 财务、同业与交叉核对 | `get_financial_ground_truth`, `get_peer_valuation_brief`, `get_catalyst_and_flow`, `verify_numbers` |
| 研报表格和证据 | `search_workpaper_tables`, `search_rag_evidence` |
| 行业与产业链 | `get_industry_brief`, `trace_supply_chain`, `get_macro_commodity_transmission` |
| 自选股与市场 | `xray_watchlist`, `market_radar`, `scan_risk_calendar`, `scan_contradictions`, `track_theme_lifecycle`, `get_quant_and_master_lens` |

`facts` 适用于六位 A 股证券代码。省略期间时返回最近有核验项目的一期。未返回的字段保留为缺项。检索[研究文库](https://www.qorexaipaper.com/catalog)时，注明报告日期，分开标明研究预测和法定披露。工具清单及覆盖范围以[在线目录](https://www.qorexaipaper.com/.well-known/mcp.json)和[公开数据说明](https://www.qorexaipaper.com/llms.txt)为准。

## Development

Run `python -m unittest discover -s tests -v` for local HTTP and stdio tests. No account is required. [MIT license](LICENSE). Financial information is for research and source verification. This project does not provide investment advice.
