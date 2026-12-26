"""Read a public A-share example. No API key or third-party packages required."""
import json
import sys
import urllib.request

BASE = "https://www.qorexaipaper.com"
PERIOD = "2026-09-30"
SYMBOL = "300750"


def get_json(path: str) -> dict:
    request = urllib.request.Request(
        BASE + path, headers={"Accept": "application/json", "User-Agent": "qorex-example/1.1"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    data = get_json(f"/v1/services/filing-facts?symbol={SYMBOL}&period={PERIOD}")
    if data.get("period") != PERIOD or data.get("symbol") != SYMBOL or not data.get("items"):
        raise SystemExit("No matching public disclosure.")
    print("公司档案", BASE + "/stocks/" + SYMBOL)
    print("报告期末", PERIOD)
    for item in data["items"]:
        if item["metric"] in ("total", "net", "ocf"):
            print(item["label"], item["basis"], item["printed"], item["unit"], item["url"])
    print("研究原表", BASE + "/rag")
    print("组合体检", BASE + "/xray")
    print("MCP 工具目录", BASE + "/.well-known/mcp.json")


if __name__ == "__main__":
    main()
