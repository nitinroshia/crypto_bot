"""
Read-only inspection of the raw Upstox responses cached by the pull (temp/nse-pull-state/<ISIN>_<from>_<to>.json). No network, no database, no price is printed.

It answers the format questions the first live call raised (Work Order 1.8): in which forms do the candle timestamps arrive (time of day and UTC offset), does the date taken from the first ten
characters of a timestamp always equal the IST calendar date of the instant it names, which dates appear twice (and are the two rows identical), which dates fall on a weekend, which candles
have zero volume, and how the decade chunks meet.

  python3 nse_inspect.py --isin INE302A01020 [--state-dir temp/nse-pull-state]
  python3 nse_inspect.py --self-test
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    from nse_common import PROJECT_ROOT
except ImportError:  # standalone use
    PROJECT_ROOT = Path.cwd()

IST = timezone(timedelta(hours=5, minutes=30))
STATE_DIR = PROJECT_ROOT / "temp" / "nse-pull-state"
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _form(ts: str) -> str:
    """The shape of a timestamp: its time of day and UTC offset, e.g. 'T00:00:00+05:30'."""
    return ts[10:]


def inspect_candles(candles: list) -> dict:
    forms: dict[str, dict] = defaultdict(lambda: {"n": 0, "first": None, "last": None})
    mismatch, weekend, zero = [], [], []
    by_date: dict[str, list] = defaultdict(list)
    for c in candles:
        ts = str(c[0])
        d = ts[:10]
        f = forms[_form(ts)]
        f["n"] += 1
        f["first"] = d if f["first"] is None or d < f["first"] else f["first"]
        f["last"] = d if f["last"] is None or d > f["last"] else f["last"]
        try:
            ist = datetime.fromisoformat(ts).astimezone(IST).date().isoformat()
        except ValueError:
            ist = None
        if ist != d:
            mismatch.append((ts, ist))
        if date.fromisoformat(d).weekday() >= 5:
            weekend.append((d, WEEKDAYS[date.fromisoformat(d).weekday()], _form(ts)))
        if int(c[5]) == 0:
            zero.append(d)
        by_date[d].append(c)
    dups = []
    for d, rows in sorted(by_date.items()):
        if len(rows) > 1:
            dups.append({"date": d, "rows": len(rows), "timestamps": [str(r[0]) for r in rows], "identical_ohlcv": all(list(r[1:6]) == list(rows[0][1:6]) for r in rows)})
    dates = [str(c[0])[:10] for c in candles]
    return {"rows": len(candles), "first_listed": str(candles[0][0]) if candles else None, "last_listed": str(candles[-1][0]) if candles else None,
            "newest_first": bool(len(dates) > 1 and dates[0] > dates[-1]), "forms": {k: dict(v) for k, v in sorted(forms.items(), key=lambda kv: -kv[1]["n"])},
            "ist_date_differs_from_first_ten_chars": len(mismatch), "ist_mismatch_examples": mismatch[:5], "weekend_dates": weekend, "zero_volume_dates": zero, "duplicate_dates": dups}


def inspect_state(isin: str, state_dir: Path = STATE_DIR) -> dict:
    files = sorted(Path(state_dir).glob(f"{isin}_*.json"))
    if not files:
        raise FileNotFoundError(f"no cached responses for {isin} in {state_dir}")
    chunks = []
    for f in files:
        payload = json.loads(f.read_text())
        info = inspect_candles((payload.get("data") or {}).get("candles") or [])
        chunks.append({"file": f.name, **info})
    borders = []
    for a, b in zip(chunks, chunks[1:]):
        la = max(str(x)[:10] for x in [a["first_listed"], a["last_listed"]])
        fb = min(str(x)[:10] for x in [b["first_listed"], b["last_listed"]])
        borders.append({"from": a["file"], "to": b["file"], "last_date_of_first": la, "first_date_of_second": fb, "calendar_days_between": (date.fromisoformat(fb) - date.fromisoformat(la)).days})
    return {"isin": isin, "chunks": chunks, "borders": borders}


def format_report(rep: dict) -> str:
    out = [f"Inspection of the cached Upstox responses for {rep['isin']} (no prices, no network)"]
    for c in rep["chunks"]:
        out.append(f"\nchunk file {c['file']}: {c['rows']} candles; listed {'newest first' if c['newest_first'] else 'oldest first'}; first listed {c['first_listed']}, last listed {c['last_listed']}")
        out.append("  timestamp forms (time of day + UTC offset): " + "; ".join(f"'{k}' x{v['n']} ({v['first']} .. {v['last']})" for k, v in c["forms"].items()))
        out.append(f"  candles whose IST calendar date differs from the first ten characters of the timestamp: {c['ist_date_differs_from_first_ten_chars']}"
                   + (f" (examples: {c['ist_mismatch_examples']})" if c["ist_mismatch_examples"] else ""))
        out.append(f"  weekend dates by the first ten characters ({len(c['weekend_dates'])}): " + (", ".join(f"{d} {w} '{f}'" for d, w, f in c["weekend_dates"]) or "none"))
        out.append(f"  zero-volume candles ({len(c['zero_volume_dates'])}): " + (", ".join(c["zero_volume_dates"]) or "none"))
        out.append(f"  duplicate dates ({len(c['duplicate_dates'])}): " + (", ".join(f"{d['date']} x{d['rows']} timestamps {d['timestamps']} identical OHLCV: {d['identical_ohlcv']}" for d in c["duplicate_dates"]) or "none"))
    for b in rep["borders"]:
        out.append(f"\nborder {b['from']} -> {b['to']}: last date of the first {b['last_date_of_first']}, first date of the second {b['first_date_of_second']} ({b['calendar_days_between']} calendar days apart)")
    return "\n".join(out) + "\n"


def _self_test() -> None:
    import tempfile

    def row(ts, v=100):
        return [ts, 10.0, 11.0, 9.0, 10.5, v, 0]

    candles = [row("2012-03-02T00:00:00+05:30"), row("2012-03-01T00:00:00+05:30", 0), row("2012-03-01T00:00:00+05:30", 0), row("2012-03-03T00:00:00+05:30"),
               row("2012-03-05T18:30:00+00:00"), row("2012-03-06T09:15:00+05:30"), row("2012-03-07T00:00:00+05:30")]
    info = inspect_candles(candles)
    assert info["rows"] == 7 and info["first_listed"] == "2012-03-02T00:00:00+05:30"
    assert info["forms"]["T00:00:00+05:30"]["n"] == 5 and info["forms"]["T18:30:00+00:00"]["n"] == 1 and info["forms"]["T09:15:00+05:30"]["n"] == 1
    assert info["ist_date_differs_from_first_ten_chars"] == 1 and info["ist_mismatch_examples"][0][1] == "2012-03-06", "18:30 UTC on the 5th is the 6th in IST"
    assert [w[:2] for w in info["weekend_dates"]] == [("2012-03-03", "Sat")] and info["zero_volume_dates"] == ["2012-03-01", "2012-03-01"]
    assert info["duplicate_dates"] == [{"date": "2012-03-01", "rows": 2, "timestamps": ["2012-03-01T00:00:00+05:30"] * 2, "identical_ohlcv": True}]
    differ = [row("2012-03-01T00:00:00+05:30"), ["2012-03-01T00:00:00+05:30", 99.0, 11.0, 9.0, 10.5, 100, 0]]
    assert inspect_candles(differ)["duplicate_dates"][0]["identical_ohlcv"] is False
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "INE000A01011_2000-01-01_2009-12-31.json").write_text(json.dumps({"status": "success", "data": {"candles": [row("2009-12-31T00:00:00+05:30"), row("2009-12-30T00:00:00+05:30")]}}))
        (tmp / "INE000A01011_2010-01-01_2019-12-31.json").write_text(json.dumps({"status": "success", "data": {"candles": [row("2010-01-05T00:00:00+05:30"), row("2010-01-04T00:00:00+05:30")]}}))
        rep = inspect_state("INE000A01011", tmp)
        assert len(rep["chunks"]) == 2 and rep["chunks"][0]["newest_first"] is True and rep["borders"][0]["calendar_days_between"] == 4
        text = format_report(rep)
        assert "10.5" not in text and "99.0" not in text and "timestamp forms" in text and "border" in text, "no price in the report"
        try:
            inspect_state("INE999", tmp)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError("a missing cache must be reported")
    print("Self-test passed: nse_inspect classifies timestamp forms, detects dates that an offset would move, weekend dates, zero volume, duplicate dates and chunk borders, and never prints a price.")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--isin")
    p.add_argument("--state-dir", type=Path, default=STATE_DIR)
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.isin:
        print(format_report(inspect_state(a.isin, a.state_dir)))
    else:
        _self_test()


if __name__ == "__main__":
    main()
