"""Transport for Qorex's JSON responses. Public GETs never use a member key."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from . import __version__

DEFAULT_BASE_URL = "https://www.qorexaipaper.com"
USER_AGENT = f"qorex-paper-mcp/{__version__}"
KEY_HELP = "Set QOREX_API_KEY for MCP access. Public guide: https://www.qorexaipaper.com/guide"


class TransportError(Exception):
    """Errors safe to show in a terminal or JSON-RPC response."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Do not resend keys or request bodies to a redirect destination.
        return None


def canonical_base(value: str) -> str:
    base = value.strip().rstrip("/")
    if not base:
        return DEFAULT_BASE_URL
    try:
        parts = urllib.parse.urlsplit(base)
        host = parts.hostname
        port = parts.port
    except ValueError:
        raise TransportError("Invalid QOREX_BASE_URL") from None
    if (
        not host
        or parts.username is not None
        or parts.query
        or parts.fragment
        or "\\" in base
        or any(ord(c) < 33 for c in base)
    ):
        raise TransportError("Use a base URL without credentials, a query or a fragment.")
    if parts.scheme != "https" and not (
        parts.scheme == "http" and host in {"localhost", "127.0.0.1", "::1"}
    ):
        raise TransportError("Use HTTPS for QOREX_BASE_URL outside local development.")
    if host.lower() in {"qorexaipaper.com", "www.qorexaipaper.com"} and port in (None, 443):
        if parts.path not in ("", "/mcp"):
            raise TransportError("For Qorex, set QOREX_BASE_URL to " + DEFAULT_BASE_URL)
        return DEFAULT_BASE_URL
    return base.removesuffix("/mcp")


def get_config() -> tuple[str, str]:
    return (
        canonical_base(os.getenv("QOREX_BASE_URL", DEFAULT_BASE_URL)),
        os.getenv("QOREX_API_KEY", "").strip(),
    )


def request_json(url, *, payload=None, api_key="", timeout=30, notification=False):
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    body = None
    if payload is not None:
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        headers["Accept"] = "application/json, text/event-stream"
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers)
    if api_key:
        if payload is None or not api_key.isascii() or not api_key.isprintable():
            raise TransportError("Invalid key configuration.")
        req.add_unredirected_header("Authorization", "Bearer " + api_key)
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=timeout) as response:
            if notification:
                return None
            # This bridge targets the JSON response mode of the Qorex server.
            if response.headers.get_content_type() != "application/json":
                raise TransportError("Expected a Qorex JSON response. Check QOREX_BASE_URL.")
            data = json.load(response)
    except urllib.error.HTTPError as exc:
        exc.close()
        hints = {
            401: "Authentication failed. " + KEY_HELP,
            403: "Check the account's MCP permissions.",
            429: "Rate or usage limit reached. Check the account before retrying.",
        }
        hint = hints.get(exc.code, "Check the Qorex endpoint and request.")
        raise TransportError(f"HTTP {exc.code}. {hint}") from None
    except (OSError, ValueError, UnicodeError, urllib.error.URLError):
        raise TransportError("Unable to read a valid JSON response from Qorex.") from None
    if not isinstance(data, dict):
        raise TransportError("Expected a JSON object from Qorex.")
    return data


def error(rpc_id, code, message):
    return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": code, "message": message}}


def post_mcp_rpc(
    payload: dict[str, Any], base_url: str, api_key: str, timeout: int = 30
) -> dict[str, Any] | None:
    if (
        not isinstance(payload, dict)
        or payload.get("jsonrpc") != "2.0"
        or not isinstance(payload.get("method"), str)
        or not isinstance(payload.get("params", {}), dict)
    ):
        return error(None, -32600, "Invalid JSON-RPC request")
    if isinstance(payload.get("id"), (list, dict, bool, float)):
        return error(None, -32600, "Invalid JSON-RPC request ID")
    notification = "id" not in payload
    rpc_id = payload.get("id")
    try:
        if not api_key or api_key == "YOUR_API_KEY":
            raise TransportError(KEY_HELP)
        url = canonical_base(base_url) + "/mcp"
        result = request_json(
            url, payload=payload, api_key=api_key, timeout=timeout, notification=notification
        )
        if notification:
            return None
        if (
            result.get("jsonrpc") != "2.0"
            or result.get("id") != rpc_id
            or ("result" in result) == ("error" in result)
            or ("error" in result and not isinstance(result["error"], dict))
        ):
            raise TransportError("Invalid JSON-RPC response from Qorex.")
        if "error" in result:
            result["error"] = {
                "code": result["error"].get("code", -32000),
                "message": str(result["error"].get("message", "RPC failed")).replace(
                    api_key, "[redacted]"
                ),
            }
        return result
    except TransportError as exc:
        return None if notification else error(rpc_id, -32000, str(exc))
    except (ValueError, TypeError, RecursionError):
        return None if notification else error(rpc_id, -32602, "Invalid parameters")
