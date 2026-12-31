"""Read live Qorex MCP 6.0.0 status and a public A-share filing example. No API key required."""
import json
import sys
import urllib.request

BASE = "https://www.qorexaipaper.com"
PERIOD = "2026-09-30"
SYMBOL = "300750"


def get_json(path: str) -> dict:
    request = urllib.request.Request(
        BASE + path, headers={"Accept": "application/json", "User-Agent": "qorex-example/2.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    health = get_json("/mcp/health")
    print("MCP 服务状态", health.get("mcp_version"), "工具数:", health.get("tools"), "快照日期:", health.get("as_of"))
    data = get_json(f"/v1/services/filing-facts?symbol={SYMBOL}&period={PERIOD}")
    if data.get("period") != PERIOD or data.get("symbol") != SYMBOL or not data.get("items"):
        raise SystemExit("No matching public disclosure.")
    print("个股深度档案", BASE + "/stock.html?symbol=" + SYMBOL)
    print("报告期末", PERIOD)
    for item in data["items"]:
        if item["metric"] in ("total", "net", "ocf"):
            print(item["label"], item["basis"], item["printed"], item["unit"], item["url"])
    print("MCP 接入中心", BASE + "/mcp.html")
    print("MCP 工具清单", BASE + "/.well-known/mcp.json")
    print("Agent Skill", BASE + "/skill.md")


if __name__ == "__main__":
    main()
