"""
Diagnostic for the first live call (HTTP 403 from Upstox on delivery 18's first request). READ-ONLY: five GET requests, spaced 2 s apart, nothing is stored anywhere.

  python3 nse_probe.py --probe      run the probes (needs UPSTOX_ANALYTICS_TOKEN in .env)
  python3 nse_probe.py --self-test  canned responses, no network, no token

For each probe it prints the HTTP status, the content type, the server header and, for an ERROR response only, the first 300 characters of the body after redaction (an error body names the
reason; it never contains the token). For a success response it prints only that it succeeded and the number of candles/quotes (no prices). It also prints facts about the token that are not
secret: its length, whether it has the shape of a JWT (three dot-separated parts, starting 'eyJ'), whether it holds a space or quote character. The token itself is never printed.

Probes: P1 LTP V3 for one liquid name (does the token work at all? the analytics token lists LTP quotes V3 among its APIs); P2 historical daily candles, a one-week window, default User-Agent;
P3 the same with a descriptive User-Agent; P4 the exact request that failed (2000-01-01..2009-12-31, default User-Agent); P5 the same with the descriptive User-Agent.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from nse_common import read_env, redact
from nse_upstox import BASE_URL, UpstoxError, token_from_env

UA = "crypto-bot-research/1.0 (read-only market data; contact: the account owner)"
HOST = "https://api.upstox.com"
FIRST_ISIN = "INE302A01020"  # EXIDEIND, the first name of the draw
LIQUID_ISIN = "INE002A01018"  # a very liquid name for the LTP probe


def token_facts(token: str, raw_env_value: str | None) -> dict:
    parts = token.split(".")
    return {"length": len(token), "jwt_shape": len(parts) == 3 and token.startswith("eyJ"), "dot_separated_parts": len(parts),
            "contains_space_or_quote": any(c in token for c in " \"'\t\r\n"), "env_value_had_surrounding_whitespace_or_quotes": (raw_env_value is not None and raw_env_value != token)}


def probe_one(name: str, url: str, token: str, env: dict, ua: str | None, opener=None, timeout=30) -> dict:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    if ua:
        headers["User-Agent"] = ua
    req = urllib.request.Request(url, headers=headers)
    op = opener if opener is not None else urllib.request.urlopen
    out = {"probe": name, "user_agent": ua or "(urllib default)", "url": redact(url, env)}
    try:
        with op(req, timeout=timeout) as resp:
            body = resp.read()
            out.update(status=getattr(resp, "status", 200), content_type=(resp.headers.get("Content-Type") if getattr(resp, "headers", None) else None))
            try:
                j = json.loads(body)
                data = j.get("data")
                n = len(data.get("candles", [])) if isinstance(data, dict) and "candles" in data else (len(data) if isinstance(data, dict) else None)
                out["result"] = f"JSON status={j.get('status')!r}, items={n}"
            except ValueError:
                out["result"] = "response is not JSON"
    except urllib.error.HTTPError as e:
        raw = b""
        try:
            raw = e.read()
        except Exception:
            pass
        out.update(status=e.code, content_type=e.headers.get("Content-Type") if getattr(e, "headers", None) else None, server=e.headers.get("Server") if getattr(e, "headers", None) else None,
                   result="ERROR body: " + redact(raw[:300].decode("utf-8", "replace").replace("\n", " "), env))
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        out.update(status=None, result=redact(f"network error {type(e).__name__}: {e}", env))
    return out


def run_probes(env: dict, opener=None, sleep=time.sleep) -> list[dict]:
    token = token_from_env(env)
    raw = env.get("UPSTOX_ANALYTICS_TOKEN") or env.get("UPSTOX_ACCESS_TOKEN")
    key = urllib.parse.quote(f"NSE_EQ|{LIQUID_ISIN}", safe="")
    hist = lambda frm, to: f"{BASE_URL}/{urllib.parse.quote('NSE_EQ|' + FIRST_ISIN, safe='')}/days/1/{to}/{frm}"
    plan = [("P1 LTP V3 (does the token work at all?)", f"{HOST}/v3/market-quote/ltp?instrument_key={key}", None),
            ("P2 historical, one week, default User-Agent", hist("2025-08-25", "2025-08-29"), None),
            ("P3 historical, one week, descriptive User-Agent", hist("2025-08-25", "2025-08-29"), UA),
            ("P4 the failing request (2000-2009), default User-Agent", hist("2000-01-01", "2009-12-31"), None),
            ("P5 the failing request (2000-2009), descriptive User-Agent", hist("2000-01-01", "2009-12-31"), UA)]
    results = [{"probe": "token facts (not secret)", **token_facts(token, raw)}]
    for i, (name, url, ua) in enumerate(plan):
        if i:
            sleep(2.0)
        results.append(probe_one(name, url, token, env, ua, opener=opener))
    return results


def format_results(results: list[dict]) -> str:
    lines = []
    for r in results:
        lines.append(f"- {r['probe']}: " + "; ".join(f"{k}={v}" for k, v in r.items() if k != "probe"))
    return "\n".join(lines)


def _self_test() -> None:
    TOKEN = "eyJhbGciOiJIUzI1NiJ9.payloadpart123456.signaturepart7890"
    env = {"UPSTOX_ANALYTICS_TOKEN": TOKEN}

    class R:
        def __init__(self, code, body, ctype="application/json"):
            self.status, self._b = code, body
            self.headers = {"Content-Type": ctype, "Server": "x"}

        def read(self):
            return self._b

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    seen = []

    def opener(req, timeout=None):
        seen.append(req)
        u = req.full_url
        if "market-quote" in u:
            return R(200, json.dumps({"status": "success", "data": {"NSE_EQ:X": {"last_price": 1}}}).encode())
        if "2000-01-01" in u and req.get_header("User-agent") is None:
            raise urllib.error.HTTPError(u, 403, "Forbidden", {"Content-Type": "text/html", "Server": "AkamaiGHost"}, __import__("io").BytesIO(f"<html>Access Denied Bearer {TOKEN}</html>".encode()))
        return R(200, json.dumps({"status": "success", "data": {"candles": [["2025-08-29T00:00:00+05:30", 1, 2, 0.5, 1.5, 10, 0]]}}).encode())

    slept = []
    res = run_probes(env, opener=opener, sleep=slept.append)
    text = format_results(res)
    assert TOKEN not in text and "payloadpart123456" not in text and "<redacted>" in text, "the token must never reach the output"
    assert res[0]["jwt_shape"] is True and res[0]["length"] == len(TOKEN) and res[0]["contains_space_or_quote"] is False
    assert [r.get("status") for r in res[1:]] == [200, 200, 200, 403, 200] and len(seen) == 5 and slept == [2.0] * 4
    assert "Access Denied" in res[4]["result"] and "items=1" in res[2]["result"] and "last_price" not in text and "1.5" not in text, "success bodies are summarised, never shown"
    assert seen[0].get_header("Authorization") == f"Bearer {TOKEN}" and seen[2].get_header("User-agent") == UA
    assert token_facts("abc def", "'abc def'")["contains_space_or_quote"] is True and token_facts("a.b.c", "a.b.c")["jwt_shape"] is False
    try:
        run_probes({})
    except UpstoxError as e:
        assert "ask the owner" in str(e)
    else:
        raise AssertionError("no token must stop plainly")
    print("Self-test passed: nse_probe runs five read-only probes 2 s apart, summarises success bodies without prices, shows only a redacted error body, reports non-secret facts about the token "
          "and never lets the token into its output; a missing token stops with a plain note.")


def main() -> None:
    if "--probe" in sys.argv:
        env = read_env()
        try:
            results = run_probes(env)
        except UpstoxError as e:
            print(redact(f"NOTE FOR THE OWNER: {e}", env))
            raise SystemExit(2)
        print(format_results(results))
    else:
        _self_test()


if __name__ == "__main__":
    main()
