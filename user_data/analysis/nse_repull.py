"""
M2 v28 item 1: pull TATACOMM, NMDC and MFSL again (ONE new pull, nine requests, a FRESH response cache so that nothing is served from the old pull's cached chunks) and print, for each flagged date, the
old and the new daily return with the previous close, the close and the volume ratio; also whether Upstox's history of these symbols changed at all between the two pulls.

  python3 nse_repull.py --run        live: needs the token and the database (writes one new hashed pull; the old pulls stay untouched)
  python3 nse_repull.py --compare    no request: compare the latest old pull and the latest new pull already in the database (re-print the report)
  python3 nse_repull.py --self-test

Decision per symbol (M2): the flag is gone in the new pull -> keep the symbol, the new pull is its data; the flag persists -> repair with the exchange's adjusted previous close (nse_adjust.py).
"""

from __future__ import annotations

import argparse
import statistics
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import nse_common
import nse_db
import nse_pull
import nse_step3
from nse_common import PROJECT_ROOT, redact

SCHEMA = "nse"
SYMBOLS = ["TATACOMM", "NMDC", "MFSL"]
FLAGS = {"TATACOMM": ["2019-09-17"], "NMDC": ["2022-10-27"], "MFSL": ["2016-01-27", "2015-01-01"]}
THRESHOLD = 0.25
REPORT = PROJECT_ROOT / "docs" / "reports" / "nse-repull-test-v28.txt"


def fresh_state_dir(stamp: str) -> Path:
    return PROJECT_ROOT / "temp" / f"nse-pull-state-repull-{stamp}"


def rows_by_pull(conn, schema: str, isins: list[str]) -> dict[int, dict[str, list]]:
    """Discovery candles of the given ISINs in every hashed pull: {pull_id: {isin: [(date, o, h, l, c, v), ...]}}."""
    out: dict[int, dict[str, list]] = {}
    for pid in nse_step3.hashed_pulls(conn, schema):
        by = defaultdict(list)
        for r in nse_db.read_discovery(conn, schema, pid, list(isins)):
            by[r[0]].append((r[1].isoformat() if hasattr(r[1], "isoformat") else str(r[1]), r[2], r[3], r[4], r[5], r[6]))
        if by:
            out[pid] = {k: sorted(v) for k, v in by.items()}
    return out


def day_facts(rows: list[tuple], d: str) -> dict | None:
    """Previous close, close, return and volume ratio (against the median of the previous 20 days with volume) of day d; None if the date is missing."""
    idx = next((i for i, r in enumerate(rows) if r[0] == d), None)
    if idx is None or idx == 0:
        return None
    prev, cur = rows[idx - 1], rows[idx]
    vols = [r[5] for r in rows[max(0, idx - 20):idx] if r[5] > 0]
    med = statistics.median(vols) if vols else None
    return {"prev_date": prev[0], "prev_close": prev[4], "close": cur[4], "return": cur[4] / prev[4] - 1.0, "volume": cur[5], "volume_ratio": (cur[5] / med) if med else None}


def series_difference(old: list[tuple], new: list[tuple]) -> dict:
    o, n = {r[0]: r[4] for r in old}, {r[0]: r[4] for r in new}
    common = sorted(set(o) & set(n))
    diff = [d for d in common if abs(n[d] / o[d] - 1.0) > 1e-9]
    return {"old_rows": len(o), "new_rows": len(n), "only_old": len(set(o) - set(n)), "only_new": len(set(n) - set(o)), "common": len(common), "close_differs_on": len(diff),
            "first_difference": diff[0] if diff else None, "last_difference": diff[-1] if diff else None}


def compare(by_pull: dict[int, dict[str, list]], new_pull_id: int, draw_rows: list[dict]) -> tuple[str, dict]:
    lines, verdict = ["M2 v28 item 1: old and new daily returns on the flagged dates (previous close, close, return, volume ratio against the previous-20-day median)", ""], {}
    for sym in SYMBOLS:
        isin = next(r["isin"] for r in draw_rows if r["nse_symbol"] == sym)
        old_ids = [p for p in sorted(by_pull) if p != new_pull_id and isin in by_pull[p]]
        if not old_ids or isin not in by_pull.get(new_pull_id, {}):
            lines.append(f"{sym} ({isin}): cannot compare (old pulls {old_ids}, new pull has it: {isin in by_pull.get(new_pull_id, {})})")
            verdict[sym] = "no comparison"
            continue
        old_id = old_ids[-1]
        old, new = by_pull[old_id][isin], by_pull[new_pull_id][isin]
        lines.append(f"{sym} ({isin}): old pull {old_id}, new pull {new_pull_id}")
        persists = []
        for d in FLAGS[sym]:
            fo, fn = day_facts(old, d), day_facts(new, d)
            for label, f in (("old", fo), ("new", fn)):
                if f is None:
                    lines.append(f"   {d} {label}: date missing")
                else:
                    lines.append(f"   {d} {label}: previous close {f['prev_close']:.4f} ({f['prev_date']}), close {f['close']:.4f}, return {f['return']:+.4f}, volume {f['volume']}, volume ratio {('%.1f' % f['volume_ratio']) if f['volume_ratio'] else 'n/a'}")
            persists.append(fn is not None and abs(fn["return"]) > THRESHOLD)
        sd = series_difference(old, new)
        lines.append(f"   history changed between the pulls? rows old {sd['old_rows']} / new {sd['new_rows']}, dates only in the old {sd['only_old']}, only in the new {sd['only_new']}, closes that differ on {sd['close_differs_on']} of {sd['common']} common dates"
                     + (f" (first {sd['first_difference']}, last {sd['last_difference']})" if sd["close_differs_on"] else ""))
        verdict[sym] = "FLAG PERSISTS" if any(persists) else "continuous (no flag): keep the symbol, the new pull is its data"
        lines.append(f"   decision input: {verdict[sym]}")
        lines.append("")
    return "\n".join(lines) + "\n", verdict


def _self_test() -> None:
    def mk(prices, start="2019-09-10"):
        d0 = date.fromisoformat(start)
        out, d = [], d0
        for i, p in enumerate(prices):
            while d.weekday() >= 5:
                d += timedelta(days=1)
            out.append((d.isoformat(), p, p, p, p, 1000 + i))
            d += timedelta(days=1)
        return out

    old = mk([100, 101, 102, 103, 104, 105, 66, 67])    # the 7th business day falls by 37% (ex-date artefact)
    new = mk([100, 101, 102, 103, 104, 105, 106, 107])  # continuous
    f = day_facts(old, old[6][0])
    assert f["prev_close"] == 105 and abs(f["return"] - (66 / 105 - 1)) < 1e-12 and f["volume_ratio"] is not None and day_facts(old, "1999-01-01") is None and day_facts(old, old[0][0]) is None
    sd = series_difference(old, new)
    assert sd["common"] == 8 and sd["close_differs_on"] == 2 and sd["first_difference"] == old[6][0] and sd["only_old"] == 0
    draw = [{"nse_symbol": s, "isin": "INE" + s} for s in SYMBOLS]
    by = {1: {"INETATACOMM": old, "INENMDC": old, "INEMFSL": old}, 2: {"INETATACOMM": new, "INENMDC": old, "INEMFSL": new}}
    FLAGS_SAVED = dict(FLAGS)
    FLAGS.update({"TATACOMM": [old[6][0]], "NMDC": [old[6][0]], "MFSL": [old[6][0]]})
    try:
        text, verdict = compare(by, 2, draw)
    finally:
        FLAGS.update(FLAGS_SAVED)
    assert verdict == {"TATACOMM": "continuous (no flag): keep the symbol, the new pull is its data", "NMDC": "FLAG PERSISTS", "MFSL": "continuous (no flag): keep the symbol, the new pull is its data"}, verdict
    assert "history changed between the pulls" in text and "return -0.3714" in text
    assert fresh_state_dir("20261216").name == "nse-pull-state-repull-20261216" and fresh_state_dir("x") != nse_pull.STATE_DIR
    print("Self-test passed: nse_repull computes previous close, return and volume ratio of a flagged day, detects whether the history of a symbol changed between two pulls, decides 'continuous' or 'flag persists' per symbol, and always uses a fresh response cache.")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run", action="store_true")
    p.add_argument("--compare", action="store_true")
    p.add_argument("--latest-day", type=str, default=None)
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if not (a.run or a.compare):
        _self_test()
        return
    env = nse_common.read_env()
    try:
        conn = nse_db.connect(env)
        draw = [r for r in nse_pull.load_draw() if r["nse_symbol"] in SYMBOLS]
        assert len(draw) == 3, "the three symbols must be in the draw file"
        if a.run:
            from nse_upstox import UpstoxClient

            latest = date.fromisoformat(a.latest_day) if a.latest_day else (datetime.now(timezone(timedelta(hours=5, minutes=30))).date() - timedelta(days=1))
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            client = UpstoxClient(env, state_dir=fresh_state_dir(stamp))
            print(f"re-pulling {[r['nse_symbol'] for r in draw]} up to {latest} with a fresh response cache ({fresh_state_dir(stamp).name}); one new pull, nine requests")
            m = nse_pull.pull(conn, SCHEMA, client, draw, latest, nse_pull.PULL_ROOT, nse_pull.MANIFEST_DIR)
            new_id = m["pull_id"]
            print(f"new pull {new_id}: {m['rows']} rows, export SHA-256 {m['export_sha256']}; requests made {client.requests_made}")
        else:
            new_id = nse_step3.hashed_pulls(conn, SCHEMA)[-1]
        text, verdict = compare(rows_by_pull(conn, SCHEMA, [r["isin"] for r in draw]), new_id, draw)
        print(text)
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(text)
        print(f"written {REPORT.relative_to(PROJECT_ROOT)}")
    except Exception as e:
        from nse_upstox import UpstoxError

        if isinstance(e, (UpstoxError, nse_db.NseDbError)):
            print(redact(f"NOTE FOR THE OWNER: {e}", env))
            raise SystemExit(2)
        raise


if __name__ == "__main__":
    main()
