"""
Work Order 1.8 step 3: pull the draw in order until 30 names pass the data rule; the skip log, the universe file and the validation report. DESCRIPTIVE ONLY: no relationship between any
predictor and any return is computed; the research reads candles only through the discovery view (dates up to 2025-08-31); the holdout is never read.

  python3 nse_step3.py --run [--target 30] [--batch 10]      live: pull in draw order in batches (each batch is a hashed pull of its own), evaluate after each batch, stop when 30 names pass
                                                             the data rule under the STRICTER reading; then write universe/nse-midcap30-v1.csv, the skip log and the validation report
  python3 nse_step3.py --report-only [--rulings FILE]        re-evaluate from the stored pulls without any request (after M2's rulings on the jump flags)
  python3 nse_step3.py --self-test | --self-test-db           synthetic checks | throwaway-schema check with a fake client

The data rule (Work Order 1.8 section 1): first daily candle on or before 2015-08-31; at least 95% of the trading days present from the first candle to the cutoff (the trading calendar is the set of
dates on which at least half of the pulled symbols have a candle; a zero-volume day is a placeholder and counts as NOT present); no unresolved jump flag (|close/previous close - 1| above 25%).
Readings (the stricter is the primary, both are labeled): STRICT: every jump without M2's ruling 'genuine' excludes the symbol ('unadjusted_event' excludes it too: a delivered price series with an
unadjusted split is unusable); LENIENT (variant, never the list): every jump is treated as genuine. Present share is computed from the symbol's own candles over the calendar up to the cutoff, so a
symbol that stops trading early is penalised (nse_loader.data_rule counts the days after a symbol's last candle as present: a latent defect, noted in NOTES, not used here).
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import nse_common
import nse_db
import nse_loader
import nse_pull
from nse_common import CUTOFF_DATE, PROJECT_ROOT, redact

SCHEMA = "nse"
UNIVERSE_VERSION = "nse-midcap30-v1"
TARGET = 30
BATCH = 10
UNIVERSE_CSV = PROJECT_ROOT / "universe" / "nse-midcap30-v1.csv"
UNAVAILABLE_JSON = PROJECT_ROOT / "universe" / "nse-unavailable-v1.json"
SKIP_CSV = PROJECT_ROOT / "universe" / "nse-skip-log-v1.csv"
REPORT = PROJECT_ROOT / "docs" / "reports" / "nse-validation-report-step3.md"
COMMON_RATIOS = {"1:2 split or 1:1 bonus (x0.5)": 0.5, "1:3 (x0.333)": 1 / 3, "1:4 (x0.25)": 0.25, "1:5 split (x0.2)": 0.2, "1:10 split (x0.1)": 0.1, "3:2 bonus (x0.667)": 2 / 3, "4:3 bonus (x0.75)": 0.75, "5:4 bonus (x0.8)": 0.8}


# ----------------------------------------------------------------------------- reading the stored pulls
def hashed_pulls(conn, schema: str) -> list[int]:
    with conn.cursor() as cur:
        cur.execute(f"SELECT pull_id FROM {nse_db.check_ident(schema)}.data_pull WHERE export_sha256 IS NOT NULL ORDER BY pull_id")
        return [r[0] for r in cur.fetchall()]


def frames_from_pulls(conn, schema: str, isin_to_symbol: dict[str, str]) -> tuple[dict[str, pd.DataFrame], dict[str, int]]:
    """Discovery candles (dates up to the cutoff) of every symbol in the hashed pulls; a symbol in several pulls takes its latest pull."""
    best: dict[str, tuple[int, list]] = {}
    for pid in hashed_pulls(conn, schema):
        by = defaultdict(list)
        for r in nse_db.read_discovery(conn, schema, pid):
            by[r[0]].append((pd.Timestamp(r[1]), r[2], r[3], r[4], r[5], r[6]))
        for isin, lst in by.items():
            best[isin] = (pid, lst)
    frames, pulls = {}, {}
    for isin, (pid, lst) in best.items():
        sym = isin_to_symbol.get(isin)
        if sym is None:
            continue
        df = pd.DataFrame(lst, columns=["date", "open", "high", "low", "close", "volume"]).set_index("date").sort_index()
        frames[sym] = df[~df.index.duplicated(keep="first")]
        pulls[sym] = pid
    return frames, pulls


# ----------------------------------------------------------------------------- the data rule
def present_share(frame: pd.DataFrame, calendar: list) -> tuple[float, int]:
    """Share of the trading calendar, from the symbol's first candle to the cutoff, on which the symbol has a candle with non-zero volume (zero volume = masked like a missing bar)."""
    if len(frame) == 0:
        return 0.0, 0
    cal = [d for d in calendar if frame.index[0] <= d <= pd.Timestamp(CUTOFF_DATE)]
    have = set(frame.index[frame["volume"] > 0])
    return (sum(1 for d in cal if d in have) / len(cal) if cal else 0.0), len(cal)


def jump_list(frame: pd.DataFrame) -> list[dict]:
    close = frame["close"]
    ret = close.pct_change()
    out = []
    for ts, r in ret[ret.abs() > nse_loader.JUMP_THRESHOLD].items():
        i = frame.index.get_loc(ts)
        prior = frame["volume"].iloc[max(0, i - 20):i]
        med = float(prior[prior > 0].median()) if (prior > 0).any() else float("nan")
        ratio = 1.0 + float(r)
        near = min(COMMON_RATIOS.items(), key=lambda kv: abs(kv[1] - ratio)) if r < 0 else None
        out.append({"date": ts.date().isoformat(), "return": float(r), "volume": int(frame["volume"].iloc[i]), "volume_vs_20d_median": (float(frame["volume"].iloc[i]) / med) if med == med and med > 0 else None,
                    "nearest_common_ratio": near[0] if near else "n/a (rise)", "distance_to_it": abs(near[1] - ratio) if near else None})
    return out


def evaluate_symbol(row: dict, frame: pd.DataFrame, calendar: list, rulings: dict | None = None) -> dict:
    raw = frame.reset_index().rename(columns={"index": "date"})
    raw["date"] = raw["date"].dt.strftime("%Y-%m-%d")
    rep = nse_loader.validate_symbol(raw[["date", "open", "high", "low", "close", "volume"]], calendar)
    share, ndays = present_share(frame, calendar)
    jumps = jump_list(frame)
    rulings = rulings or {}
    common, strict_jump, lenient_jump = [], [], []
    if rep["first_date"] is None or date.fromisoformat(rep["first_date"]) > nse_loader.FIRST_CANDLE_LIMIT:
        common.append(f"first candle {rep['first_date']} is after {nse_loader.FIRST_CANDLE_LIMIT}")
    if share < nse_loader.MIN_PRESENT_SHARE:
        common.append(f"present share {share:.3f} of {ndays} trading days is below {nse_loader.MIN_PRESENT_SHARE}")
    for j in jumps:
        r = rulings.get(f"{row['nse_symbol']}|{j['date']}", "unresolved")
        j["ruling"] = r
        if r != "genuine":
            strict_jump.append(f"jump on {j['date']} ({j['return']:+.4f}) is {r}")
    return {**{k: row[k] for k in ("draw_order", "isin", "nse_symbol", "company", "amfi_rank", "average_market_cap")}, "first_date": rep["first_date"], "last_date": rep["last_date"], "rows": rep["rows"],
            "calendar_days_in_span": ndays, "present_share": share, "counts": rep["counts"], "jumps": jumps, "common_reasons": common, "strict_reasons": common + strict_jump,
            "strict_pass": not (common or strict_jump), "lenient_pass": not common}


def unavailable_result(row: dict, reason: str) -> dict:
    """A name for which Upstox returned nothing usable: it can never pass, and the skip log says why."""
    zero = {k: 0 for k in ("duplicate_date", "non_monotone_date", "ohlc_inconsistent", "zero_volume", "jump", "missing_day")}
    return {**{k: row[k] for k in ("draw_order", "isin", "nse_symbol", "company", "amfi_rank", "average_market_cap")}, "first_date": None, "last_date": None, "rows": 0, "calendar_days_in_span": 0,
            "present_share": 0.0, "counts": zero, "jumps": [], "common_reasons": [reason], "strict_reasons": [reason], "strict_pass": False, "lenient_pass": False}


def evaluate_all(draw_rows: list[dict], frames: dict[str, pd.DataFrame], rulings: dict | None = None, unavailable: dict | None = None) -> list[dict]:
    cal = nse_loader.trading_calendar(frames) if frames else []
    unavailable = unavailable or {}
    out = [evaluate_symbol(r, frames[r["nse_symbol"]], cal, rulings) for r in draw_rows if r["nse_symbol"] in frames]
    out += [unavailable_result(r, unavailable[r["isin"]]) for r in draw_rows if r["isin"] in unavailable and r["nse_symbol"] not in frames]
    return out


def select(results: list[dict], target: int, key: str) -> list[dict]:
    return [r for r in sorted(results, key=lambda x: int(x["draw_order"])) if r[key]][:target]


# ----------------------------------------------------------------------------- outputs
def write_universe(selected: list[dict], pulls: dict[str, int], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["draw_order", "isin", "nse_symbol", "company", "amfi_rank", "average_market_cap", "first_date", "rows_to_cutoff", "present_share", "pull_id"])
        for r in selected:
            w.writerow([r["draw_order"], r["isin"], r["nse_symbol"], r["company"], r["amfi_rank"], r["average_market_cap"], r["first_date"], r["rows"], f"{r['present_share']:.4f}", pulls[r["nse_symbol"]]])


def write_skip_log(results: list[dict], selected: list[dict], path: Path) -> list[dict]:
    last = max((int(r["draw_order"]) for r in selected), default=0)
    skipped = [r for r in sorted(results, key=lambda x: int(x["draw_order"])) if not r["strict_pass"] and int(r["draw_order"]) < last]
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["draw_order", "isin", "nse_symbol", "company", "reasons", "would_pass_if_all_jumps_genuine"])
        for r in skipped:
            w.writerow([r["draw_order"], r["isin"], r["nse_symbol"], r["company"], " | ".join(r["strict_reasons"]), r["lenient_pass"]])
    return skipped


def record_universe(conn, schema: str, selected: list[dict], skipped: list[dict], version: str = UNIVERSE_VERSION) -> None:
    """universe_member: every selected name and every skip with its reason (a skip needs a reason)."""
    ids = nse_db.upsert_instruments(conn, schema, [{"isin": r["isin"], "nse_symbol": r["nse_symbol"], "company": r["company"], "amfi_rank": int(r["amfi_rank"]), "amfi_avg_mcap": float(r["average_market_cap"])}
                                                   for r in selected + skipped])
    with conn.cursor() as cur:
        for r, status in [(r, "selected") for r in selected] + [(r, "skipped") for r in skipped]:
            cur.execute(f"INSERT INTO {nse_db.check_ident(schema)}.universe_member (universe_version, instrument_id, draw_order, status, reason) VALUES (%s,%s,%s,%s,%s) "
                        f"ON CONFLICT (universe_version, instrument_id) DO UPDATE SET status = EXCLUDED.status, reason = EXCLUDED.reason, decided_at = now()",
                        (version, ids[r["isin"]], int(r["draw_order"]), status, None if status == "selected" else " | ".join(r["strict_reasons"])))
    conn.commit()


def _f(x, fmt=".4f"):
    return "n/a" if x is None or (isinstance(x, float) and x != x) else format(x, fmt)


def build_report(results: list[dict], selected: list[dict], lenient: list[dict], skipped: list[dict], pulls: dict[str, int], pull_info: dict, source_notes: dict, calendar: list,
                 target: int, rulings_used: bool) -> str:
    L = ["# Work Order 1.8 step 3: validation report (descriptive only)", "",
         f"Pulls (each batch is a hashed pull; a symbol in several pulls takes its latest): " + "; ".join(f"pull {p}: export SHA-256 `{i['export_sha256']}`, {i['rows']} rows, {i['instruments']} instruments" for p, i in sorted(pull_info.items())),
         f"Cutoff {CUTOFF_DATE}: every figure below uses discovery candles only (dates up to the cutoff); the holdout was not read. No relationship between a predictor and a return is computed anywhere in this phase.",
         f"M2's rulings on the jump flags applied: {'yes (a rulings file was given)' if rulings_used else 'NO: none exist yet, so every jump flag is unresolved and excludes its symbol (the stricter reading)'}.", "",
         "## 1. Selection", f"- Symbols evaluated: {len(results)} (draw orders {min((int(r['draw_order']) for r in results), default=0)} to {max((int(r['draw_order']) for r in results), default=0)}).",
         f"- STRICT reading (the list): the first {target} in draw order passing the data rule: " + (", ".join(f"{r['draw_order']}:{r['nse_symbol']}" for r in selected) or "none") + (f" ({len(selected)} found, fewer than {target})" if len(selected) < target else ""),
         f"- LENIENT variant (every jump treated as genuine; NOT the list): the first {target}: " + (", ".join(f"{r['draw_order']}:{r['nse_symbol']}" for r in lenient) or "none"),
         f"- Names that differ between the readings: {sorted({r['nse_symbol'] for r in selected} ^ {r['nse_symbol'] for r in lenient})}", "",
         "## 2. Skip log (names before the last selected one in draw order that failed the strict rule)", "", "| draw order | symbol | company | reasons | would pass if all jumps were genuine |", "|---|---|---|---|---|"]
    for r in skipped:
        L.append(f"| {r['draw_order']} | {r['nse_symbol']} | {r['company']} | {' ; '.join(r['strict_reasons'])} | {r['lenient_pass']} |")
    L += ["", "## 3. Per symbol (every evaluated symbol)", "",
          "| draw | symbol | first date | last date | rows | trading days in span | present share | missing days | zero-volume days | duplicate dates | non-monotone | OHLC inconsistent | jumps | strict | lenient | source notes |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(results, key=lambda x: int(x["draw_order"])):
        c = r["counts"]
        L.append(f"| {r['draw_order']} | {r['nse_symbol']} | {r['first_date']} | {r['last_date']} | {r['rows']} | {r['calendar_days_in_span']} | {_f(r['present_share'], '.3f')} | {c['missing_day']} | {c['zero_volume']} | {c['duplicate_date']} | "
                 f"{c['non_monotone_date']} | {c['ohlc_inconsistent']} | {len(r['jumps'])} | {'PASS' if r['strict_pass'] else 'fail'} | {'PASS' if r['lenient_pass'] else 'fail'} | {'; '.join(source_notes.get(r['nse_symbol'], [])) or '-'} |")
    L += ["", "## 4. Jump flags (|close / previous close - 1| above 25%): for M2 to rule", "",
          "Columns: the return, the day's volume, the day's volume against the median of the previous 20 days with volume, the nearest common split or bonus ratio of a fall and its distance, and the state of the comparison with the NSE corporate-actions listing.",
          "The NSE listing is not machine-readable from here: every flag is marked 'comparison pending' unless a source is named. A genuine crash is never masked.", "",
          "| symbol | date | return | volume | volume vs 20-day median | nearest common ratio | distance | NSE corporate-actions comparison | ruling |", "|---|---|---|---|---|---|---|---|---|"]
    n_j = 0
    for r in sorted(results, key=lambda x: int(x["draw_order"])):
        for j in r["jumps"]:
            n_j += 1
            L.append(f"| {r['nse_symbol']} | {j['date']} | {j['return']:+.4f} | {j['volume']} | {_f(j['volume_vs_20d_median'], '.1f')} | {j['nearest_common_ratio']} | {_f(j['distance_to_it'], '.3f')} | comparison pending | {j['ruling']} |")
    if n_j == 0:
        L.append("| (none) | | | | | | | | |")
    wk = [d for d in calendar if d.weekday() >= 5]
    L += ["", "## 5. Trading calendar", f"- Dates on which at least half of the evaluated symbols have a candle: {len(calendar)} (first {calendar[0].date() if calendar else None}, last {calendar[-1].date() if calendar else None}).",
          f"- Weekend dates inside it ({len(wk)}): " + (", ".join(f"{d.date()} {['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][d.weekday()]}" for d in wk) or "none") + ". These are real NSE special sessions (Budget Saturdays, Diwali Muhurat sessions and similar); the calendar is data-derived and never a weekday filter.", "",
          "## 6. Source format (from the first live call and the pull notes)",
          "- Candles arrive newest first. The date is the first ten characters of the timestamp; for the first symbol every timestamp's IST calendar date equals them (0 exceptions).",
          "- Daily candles are stamped 00:00:00+05:30, except 2015-12-31 to 2018-11-30 where they are stamped 09:15:00+05:30 (and two stamped 09:51 and 09:56): full-day candles with normal volume and range, only the stamp differs; the date is unaffected.",
          "- The one date present under both stamps (2015-12-31) has identical open, high, low and volume and a close that differs by 0.007%; the client keeps the first listed row (the 09:15 form) and notes the drop.", "",
          "## 7. Interpretation choices",
          "1. Strict reading is the list; the lenient reading is a labeled variant (Work Order: where it leaves a reading open choose the stricter, run both if cheap).",
          "2. A jump needs M2's ruling 'genuine' to stay; 'unadjusted_event' and 'unresolved' exclude the symbol.",
          "3. Present share = symbol's days with non-zero volume over the trading calendar from its first candle to the cutoff (a zero-volume day is not present; days after a symbol's last candle count as absent).",
          "4. The trading calendar uses all evaluated symbols (dates with a candle in at least half of them); it can shift slightly as symbols are added, so the selection is evaluated on the final set.",
          "5. A symbol in more than one pull takes its latest hashed pull.",
          "6. Pulling stops as soon as 30 names pass under the strict reading, so symbols after that draw position were not pulled."]
    return "\n".join(L) + "\n"


def source_notes_from_manifests(manifest_dir: Path, pull_ids: list[int]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for pid in pull_ids:
        p = Path(manifest_dir) / f"pull-{pid}.json"
        if not p.exists():
            continue
        for sym, s in json.loads(p.read_text()).get("symbols", {}).items():
            notes = [n for n in s.get("notes", []) if "resumed" not in n]
            if notes:
                out[sym] = [n.replace("chunk ", "") for n in notes]
    return out


# ----------------------------------------------------------------------------- the run
def finalize(conn, schema: str, draw_rows: list[dict], target: int, rulings: dict | None, universe_csv: Path, skip_csv: Path, report_path: Path, manifest_dir: Path, record: bool = True,
             unavailable: dict | None = None) -> dict:
    isin_to_symbol = {r["isin"]: r["nse_symbol"] for r in draw_rows}
    frames, pulls = frames_from_pulls(conn, schema, isin_to_symbol)
    results = evaluate_all(draw_rows, frames, rulings, unavailable)
    selected, lenient = select(results, target, "strict_pass"), select(results, target, "lenient_pass")
    skipped = write_skip_log(results, selected, skip_csv)
    write_universe(selected, pulls, universe_csv)
    if record:
        record_universe(conn, schema, selected, skipped)
    pull_info = {}
    with conn.cursor() as cur:
        cur.execute(f"SELECT pull_id, export_sha256 FROM {nse_db.check_ident(schema)}.data_pull WHERE export_sha256 IS NOT NULL ORDER BY pull_id")
        for pid, sha in cur.fetchall():
            m = Path(manifest_dir) / f"pull-{pid}.json"
            info = json.loads(m.read_text()) if m.exists() else {}
            pull_info[pid] = {"export_sha256": sha, "rows": info.get("rows", "?"), "instruments": info.get("instruments", "?")}
    notes = source_notes_from_manifests(manifest_dir, list(pull_info))
    cal = nse_loader.trading_calendar(frames) if frames else []
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(build_report(results, selected, lenient, skipped, pulls, pull_info, notes, cal, target, bool(rulings)))
    return {"evaluated": len(results), "selected": len(selected), "lenient": len(lenient), "skipped": len(skipped), "results": results}


class _Guard:
    """Wraps the client: remembers which ISIN a failing request belonged to and why."""

    def __init__(self, client):
        self.client, self.failed, self.reason = client, None, None

    @property
    def requests_made(self):
        return getattr(self.client, "requests_made", 0)

    def fetch_daily(self, isin, latest_day):
        try:
            rows, notes = self.client.fetch_daily(isin, latest_day)
        except Exception as e:  # an error for ONE instrument (not a token, rate or network problem) makes it unavailable; anything else aborts
            msg = str(e)
            import re as _re

            m = _re.search(r"HTTP (\d{3})", msg)
            if m and m.group(1) not in ("401", "403", "429") and "not retried" in msg:
                self.failed, self.reason = isin, f"no data from Upstox: {msg[:160]}"
            raise
        if not rows:
            self.failed, self.reason = isin, "no data from Upstox: the response held no candles"
        return rows, notes


def run(conn, schema: str, client, draw_rows: list[dict], latest_day: date, target: int, batch: int, pull_root: Path, manifest_dir: Path, universe_csv: Path = UNIVERSE_CSV,
        skip_csv: Path = SKIP_CSV, report_path: Path = REPORT, rulings: dict | None = None, log=print, unavailable_path: Path = UNAVAILABLE_JSON) -> dict:
    """Pull in draw order in batches (each batch a hashed pull), evaluate after each, stop when `target` names pass the strict rule; then write the outputs.
    A name for which Upstox returns nothing usable is recorded as unavailable (with the reason, in `unavailable_path`) and skipped; a token, rate or network problem aborts."""
    isin_to_symbol = {r["isin"]: r["nse_symbol"] for r in draw_rows}
    unavailable = json.loads(Path(unavailable_path).read_text()) if Path(unavailable_path).exists() else {}
    guard = _Guard(client)
    while True:
        frames, _ = frames_from_pulls(conn, schema, isin_to_symbol)
        results = evaluate_all(draw_rows, frames, rulings, unavailable)
        passed = sum(1 for r in results if r["strict_pass"])
        have = {r["isin"] for r in results}
        todo = [r for r in draw_rows if r["isin"] not in have]
        log(f"evaluated {len(results)} symbols ({len(unavailable)} unavailable), {passed} pass the strict rule (target {target}); {len(todo)} not yet pulled")
        if passed >= target or not todo:
            break
        nxt = todo[:batch]
        log(f"pulling draw orders {nxt[0]['draw_order']} to {nxt[-1]['draw_order']} ({len(nxt)} symbols)")
        guard.failed = guard.reason = None
        try:
            nse_pull.pull(conn, schema, guard, nxt, latest_day, pull_root, manifest_dir, resume_pull=nse_db.find_open_pull(conn, schema, [r["isin"] for r in nxt]), log=log)
        except Exception:
            if guard.failed is None:
                raise
            unavailable[guard.failed] = guard.reason
            Path(unavailable_path).parent.mkdir(parents=True, exist_ok=True)
            Path(unavailable_path).write_text(json.dumps(unavailable, indent=1, sort_keys=True) + "\n")
            log(f"  {isin_to_symbol[guard.failed]} ({guard.failed}) is unavailable: {guard.reason}")
            conn.rollback()
    out = finalize(conn, schema, draw_rows, target, rulings, universe_csv, skip_csv, report_path, manifest_dir, unavailable=unavailable)
    log(f"selected {out['selected']} (strict), {out['lenient']} (lenient variant), {out['skipped']} skipped; outputs written")
    return out


# ----------------------------------------------------------------------------- self-tests
def _series(start: str, end: str = "2026-12-02", seed: int = 1, jump: str | None = None, drop: tuple = (), zero: tuple = (), stop: str | None = None) -> list[tuple]:
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, stop or end)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.012, len(idx))))
    if jump:
        k = int((idx >= pd.Timestamp(jump)).argmax())
        c[k:] *= 0.5
    rows = []
    for i, d in enumerate(idx):
        if i in drop:
            continue
        o = c[i - 1] if i else c[0]
        rows.append((d.date().isoformat(), float(o), float(max(o, c[i]) * 1.003), float(min(o, c[i]) * 0.997), float(c[i]), 0 if i in zero else int(rng.integers(1000, 9000))))
    return rows


def _scenarios():
    # name -> candles
    return {"CLEAN": lambda s: _series("2008-01-01", seed=s), "LATE": lambda s: _series("2017-03-01", seed=s), "JUMP": lambda s: _series("2008-01-01", seed=s, jump="2014-06-02"),
            "GAPPY": lambda s: _series("2008-01-01", seed=s, drop=tuple(range(500, 900))), "ZEROV": lambda s: _series("2008-01-01", seed=s, zero=tuple(range(300, 800))),
            "HALTED": lambda s: _series("2008-01-01", seed=s, stop="2021-06-30")}


class _Fake:
    def __init__(self, plan):
        self.plan, self.calls = plan, []

    def fetch_daily(self, isin, latest_day):
        self.calls.append(isin)
        return self.plan[isin](), []


def _draw(plan_names, offset=0):
    return [{"draw_order": str(i), "isin": f"INE{i:09d}", "nse_symbol": f"S{i:02d}{n}", "company": f"Co {i} {n}", "amfi_rank": str(100 + i), "average_market_cap": str(50000.5 - i)} for i, n in enumerate(plan_names, 1 + offset)]


def _self_test() -> None:
    sc = _scenarios()
    cal = pd.bdate_range("2008-01-01", "2025-08-29")
    row = _draw(["CLEAN"])[0]

    def ev(name, seed=3, rulings=None):
        rows = sc[name](seed)
        df = pd.DataFrame(rows, columns=["date", "open", "high", "low", "close", "volume"]).set_index("date")
        df.index = pd.to_datetime(df.index)
        df = df[df.index <= pd.Timestamp(CUTOFF_DATE)]
        return evaluate_symbol(row, df, list(cal), rulings)

    assert ev("CLEAN")["strict_pass"] and ev("CLEAN")["present_share"] > 0.99
    late = ev("LATE")
    assert not late["strict_pass"] and not late["lenient_pass"] and any("first candle" in r for r in late["strict_reasons"])
    j = ev("JUMP")
    assert not j["strict_pass"] and j["lenient_pass"] and len(j["jumps"]) == 1 and j["jumps"][0]["date"] == "2014-06-02" and j["jumps"][0]["nearest_common_ratio"].startswith("1:2")
    assert ev("JUMP", rulings={f"{row['nse_symbol']}|2014-06-02": "genuine"})["strict_pass"], "a genuine ruling keeps the symbol"
    assert not ev("JUMP", rulings={f"{row['nse_symbol']}|2014-06-02": "unadjusted_event"})["strict_pass"]
    g = ev("GAPPY")
    assert not g["strict_pass"] and any("present share" in r for r in g["strict_reasons"])
    z = ev("ZEROV")
    assert not z["strict_pass"] and z["counts"]["zero_volume"] == 500
    h = ev("HALTED")
    assert not h["strict_pass"] and h["present_share"] < 0.8 and any("present share" in r for r in h["strict_reasons"]), "a symbol that stops trading early is penalised"
    # selection order and the lenient variant
    names = ["LATE", "CLEAN", "JUMP", "GAPPY", "CLEAN", "ZEROV", "CLEAN", "HALTED", "CLEAN"]
    draw = _draw(names)
    frames = {}
    for r, n in zip(draw, names):
        df = pd.DataFrame(sc[n](int(r["draw_order"])), columns=["date", "open", "high", "low", "close", "volume"]).set_index("date")
        df.index = pd.to_datetime(df.index)
        frames[r["nse_symbol"]] = df[df.index <= pd.Timestamp(CUTOFF_DATE)]
    res = evaluate_all(draw, frames)
    strict, lenient = select(res, 3, "strict_pass"), select(res, 3, "lenient_pass")
    assert [r["nse_symbol"][3:] for r in strict] == ["CLEAN", "CLEAN", "CLEAN"] and [r["draw_order"] for r in strict] == ["2", "5", "7"]
    assert [r["draw_order"] for r in lenient] == ["2", "3", "5"], "the lenient variant admits the jump name"
    print("Self-test passed: nse_step3 applies the data rule (late first candle, gaps, zero-volume placeholders and early halts fail; a jump needs M2's 'genuine'), selects in draw order under the strict reading and shows the lenient variant.")


def _self_test_db(env: dict | None = None) -> None:
    import secrets
    import tempfile

    env = env if env is not None else nse_common.read_env()
    conn = nse_db.connect(env)
    schema = "nse_test_" + secrets.token_hex(4)
    names = ["LATE", "CLEAN", "JUMP", "GAPPY", "CLEAN", "ZEROV", "CLEAN", "HALTED", "CLEAN", "CLEAN", "JUMP", "CLEAN"]
    draw = _draw(names)
    plan = {r["isin"]: (lambda s, n=n: sc_[n](s)) for r, n in zip(draw, names)}
    sc_ = _scenarios()
    plan = {r["isin"]: (lambda n=n, k=int(r["draw_order"]): sc_[n](k)) for r, n in zip(draw, names)}
    lines = []
    try:
        nse_db.create_schema(conn, schema)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            client = _Fake(plan)
            out = run(conn, schema, client, draw, date(2026, 12, 2), 3, 4, tmp / "1d", tmp / "mf", tmp / "u.csv", tmp / "skip.csv", tmp / "report.md", log=lambda *a: None)
            # batches of 4 in draw order: orders 1-4 (one CLEAN), 5-8 (two more CLEAN: 5 and 7) -> three pass after the second batch; the third batch is never pulled
            assert len(client.calls) == 8 and client.calls == [r["isin"] for r in draw[:8]], client.calls
            assert out["selected"] == 3 and out["evaluated"] == 8
            sel = list(csv.DictReader(open(tmp / "u.csv")))
            assert [r["draw_order"] for r in sel] == ["2", "5", "7"] and all(int(r["rows_to_cutoff"]) > 4000 for r in sel)
            skip = list(csv.DictReader(open(tmp / "skip.csv")))
            assert [r["draw_order"] for r in skip] == ["1", "3", "4", "6"] and "first candle" in skip[0]["reasons"] and "jump" in skip[1]["reasons"] and skip[1]["would_pass_if_all_jumps_genuine"] == "True"
            assert skip[2]["would_pass_if_all_jumps_genuine"] == "False"
            with conn.cursor() as cur:
                cur.execute(f"SELECT status, count(*) FROM {schema}.universe_member WHERE universe_version = %s GROUP BY status ORDER BY status", (UNIVERSE_VERSION,))
                assert cur.fetchall() == [("selected", 3), ("skipped", 4)]
                cur.execute(f"SELECT count(*) FROM {schema}.universe_member WHERE status = 'skipped' AND reason IS NULL")
                assert cur.fetchone()[0] == 0
            conn.commit()
            rep = (tmp / "report.md").read_text()
            for needle in ("# Work Order 1.8 step 3", "STRICT reading", "LENIENT variant", "## 4. Jump flags", "comparison pending", "S03JUMP", "no relationship between a predictor and a return"[:20], "Skip log"):
                assert needle in rep or needle.lower() in rep.lower(), needle
            assert "holdout was not read" in rep
            lines.append("batches of the draw are pulled in order until 3 names pass; the universe file, the skip log (with reasons and the lenient flag) and the report are written; universe_member holds 3 selected and 4 skipped with reasons")
            # report-only with a ruling re-admits the jump name without any request
            n_calls = len(client.calls)
            frames_rows = finalize(conn, schema, draw, 3, {"S03JUMP|2014-06-02": "genuine"}, tmp / "u2.csv", tmp / "skip2.csv", tmp / "report2.md", tmp / "mf", record=False)
            sel2 = list(csv.DictReader(open(tmp / "u2.csv")))
            assert [r["draw_order"] for r in sel2] == ["2", "3", "5"] and len(client.calls) == n_calls
            assert "rulings on the jump flags applied: yes" in (tmp / "report2.md").read_text()
            lines.append("re-evaluation with a 'genuine' ruling admits the jump name without any request (the selection becomes 2, 3, 5)")
            # a name for which Upstox returns nothing is recorded as unavailable and skipped; the run goes on
            names2 = ["CLEAN", "EMPTY", "CLEAN", "CLEAN"]
            draw2 = _draw(names2, offset=100)
            plan2 = {r["isin"]: ((lambda: []) if n == "EMPTY" else (lambda n=n, k=int(r["draw_order"]): sc_[n](k))) for r, n in zip(draw2, names2)}
            out2 = run(conn, schema, _Fake(plan2), draw2, date(2026, 12, 2), 3, 4, tmp / "1d", tmp / "mf", tmp / "u3.csv", tmp / "skip3.csv", tmp / "report3.md", log=lambda *a: None, unavailable_path=tmp / "unav.json")
            unav = json.loads((tmp / "unav.json").read_text())
            assert list(unav) == [draw2[1]["isin"]] and "no data from Upstox" in unav[draw2[1]["isin"]]
            sel3 = list(csv.DictReader(open(tmp / "u3.csv")))
            skip3 = list(csv.DictReader(open(tmp / "skip3.csv")))
            assert [r["draw_order"] for r in sel3] == ["101", "103", "104"] and [r["draw_order"] for r in skip3] == ["102"] and "no data from Upstox" in skip3[0]["reasons"]
            lines.append("a name with no candles is recorded as unavailable (with its reason), appears in the skip log, and the run continues to the target")
            # a token problem aborts instead of marking every name unavailable
            class _Denied:
                requests_made = 0

                def fetch_daily(self, isin, latest_day):
                    from nse_upstox import UpstoxError
                    raise UpstoxError("HTTP 403 from Upstox for https://x (not retried): check the token and the instrument key; response: Access denied")
            draw4 = _draw(["CLEAN", "CLEAN"], offset=200)
            try:
                run(conn, schema, _Denied(), draw4, date(2026, 12, 2), 2, 2, tmp / "1d", tmp / "mf", tmp / "u4.csv", tmp / "skip4.csv", tmp / "report4.md", log=lambda *a: None, unavailable_path=tmp / "unav4.json")
            except Exception as e:
                assert "403" in str(e) and not (tmp / "unav4.json").exists()
            else:
                raise AssertionError("a 403 must abort the run")
            lines.append("a token problem (HTTP 403) aborts the run and marks nothing unavailable")
            # the data in the database is the pulled data: discovery only, hashed pulls
            assert len(nse_db.read_discovery(conn, schema, hashed_pulls(conn, schema)[0])) > 0 and len(hashed_pulls(conn, schema)) >= 2
            lines.append("hashed pulls (one per batch) back the evaluation; research reads only the discovery view")
    finally:
        conn.rollback()
        nse_db.drop_test_schema(conn, schema)
    conn.close()
    for ln in lines:
        print("  ok:", ln)
    print(f"Database self-test passed: nse_step3 in throwaway schema {schema} ({len(lines)} behaviours), schema dropped.")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run", action="store_true")
    p.add_argument("--report-only", action="store_true")
    p.add_argument("--rulings", type=Path, default=None, help='JSON {"SYMBOL|YYYY-MM-DD": "genuine"|"unadjusted_event"|"unresolved"}')
    p.add_argument("--target", type=int, default=TARGET)
    p.add_argument("--batch", type=int, default=BATCH)
    p.add_argument("--latest-day", type=str, default=None)
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--self-test-db", action="store_true")
    a = p.parse_args()
    env = nse_common.read_env()
    rulings = json.loads(a.rulings.read_text()) if a.rulings else None
    try:
        if a.run:
            from nse_upstox import UpstoxClient

            latest = date.fromisoformat(a.latest_day) if a.latest_day else (datetime.now(timezone(timedelta(hours=5, minutes=30))).date() - timedelta(days=1))
            client = UpstoxClient(env, state_dir=nse_pull.STATE_DIR)
            conn = nse_db.connect(env)
            run(conn, SCHEMA, client, nse_pull.load_draw(), latest, a.target, a.batch, nse_pull.PULL_ROOT, nse_pull.MANIFEST_DIR, rulings=rulings)
            print(f"requests made: {client.requests_made}")
        elif a.report_only:
            conn = nse_db.connect(env)
            unav = json.loads(UNAVAILABLE_JSON.read_text()) if UNAVAILABLE_JSON.exists() else {}
            out = finalize(conn, SCHEMA, nse_pull.load_draw(), a.target, rulings, UNIVERSE_CSV, SKIP_CSV, REPORT, nse_pull.MANIFEST_DIR, unavailable=unav)
            print(f"evaluated {out['evaluated']}, selected {out['selected']} (strict), {out['lenient']} (lenient variant), {out['skipped']} skipped; outputs written")
        elif a.self_test_db:
            _self_test_db(env)
        else:
            _self_test()
    except Exception as e:  # plain notes for the owner, never a credential
        from nse_upstox import UpstoxError

        if isinstance(e, (UpstoxError, nse_db.NseDbError)):
            print(redact(f"NOTE FOR THE OWNER: {e}", env))
            raise SystemExit(2)
        raise


if __name__ == "__main__":
    main()
