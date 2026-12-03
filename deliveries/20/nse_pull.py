"""
Work Order 1.8 (phase E1), steps 2-3 machinery: the production schema `nse` and the pull orchestration.

  python3 nse_pull.py --create-schema --yes-create-schema-nse   create schema nse (idempotent; ONLY objects inside it; never drops anything)
  python3 nse_pull.py --pull --symbols 1                          live pull of the first N names of universe/nse-midcap-draw-v1.csv (needs UPSTOX_ANALYTICS_TOKEN in .env)
  python3 nse_pull.py --pull --symbols 30 --resume-pull 3        resume an interrupted pull (symbols already stored are skipped)
  python3 nse_pull.py --self-test | --self-test-db                DB-free checks | throwaway-schema checks with a fake client (no network, no token)

A pull is ONE `data_pull` row (its params name the symbols), the candles of every symbol it fetched, then ONE export hash: the SHA-256 of the canonical export (ISIN, date order) kept in
data_pull.export_sha256 and in `data/nse/manifests/pull-<id>.json` (committed); per-symbol CSV exports (dates <= 2025-08-31, and a holdout/ folder) go to `data/nse/1d/pull-<id>/` (not committed).
Raw responses are cached per chunk in temp/nse-pull-state/ so an interrupted pull resumes without re-requesting finished chunks. The first live use is ONE symbol: it prints format facts only
(counts, dates, timestamp notes), no price statistic. Credentials come from `.env`, are never printed.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import nse_common
import nse_db
from nse_common import CUTOFF_DATE, PROJECT_ROOT, redact, write_pull, verify_pull

DRAW_PATH = PROJECT_ROOT / "universe" / "nse-midcap-draw-v1.csv"
MANIFEST_DIR = PROJECT_ROOT / "data" / "nse" / "manifests"
PULL_ROOT = PROJECT_ROOT / "data" / "nse" / "1d"
STATE_DIR = PROJECT_ROOT / "temp" / "nse-pull-state"
SOURCE = "upstox_v3_daily"


def load_draw(path: Path = DRAW_PATH, n: int | None = None) -> list[dict]:
    rows = list(csv.DictReader(open(path)))
    return rows[:n] if n else rows


def format_facts(rows: list[tuple], notes: list[str]) -> dict:
    """Format facts of one symbol's candles (counts and dates only; NO price statistic)."""
    dates = [r[0] for r in rows]
    ohlc_bad = sum(1 for r in rows if not (r[3] <= r[1] <= r[2] and r[3] <= r[4] <= r[2] and min(r[1:5]) > 0))
    return {"rows": len(rows), "first_date": dates[0] if dates else None, "last_date": dates[-1] if dates else None,
            "dates_strictly_ascending": all(a < b for a, b in zip(dates, dates[1:])), "rows_up_to_cutoff": sum(1 for d in dates if d <= CUTOFF_DATE.isoformat()),
            "rows_after_cutoff": sum(1 for d in dates if d > CUTOFF_DATE.isoformat()), "zero_volume_rows": sum(1 for r in rows if r[5] == 0), "ohlc_inconsistent_rows": ohlc_bad,
            "weekend_dates": sum(1 for d in dates if date.fromisoformat(d).weekday() >= 5), "notes": list(notes)}


def pull(conn, schema: str, client, draw_rows: list[dict], latest_day: date, pull_root: Path, manifest_dir: Path, resume_pull: int | None = None, log=print) -> dict:
    """Fetch, store and hash. One data_pull row; resume skips symbols already stored in that pull. Returns the manifest dict (also written to manifest_dir)."""
    ids = nse_db.upsert_instruments(conn, schema, [{"isin": r["isin"], "nse_symbol": r["nse_symbol"], "company": r["company"], "amfi_rank": int(r["amfi_rank"]),
                                                    "amfi_avg_mcap": float(r["average_market_cap"])} for r in draw_rows])
    params = {"symbols": [r["nse_symbol"] for r in draw_rows], "isins": [r["isin"] for r in draw_rows], "unit": "days", "interval": 1, "latest_day": latest_day.isoformat(), "draw": "universe/nse-midcap-draw-v1.csv"}
    if resume_pull is None:
        pull_id = nse_db.new_pull(conn, schema, SOURCE, params)
    else:
        pull_id = resume_pull
        with conn.cursor() as cur:
            cur.execute(f"SELECT export_sha256, params FROM {nse_db.check_ident(schema)}.data_pull WHERE pull_id = %s", (pull_id,))
            got = cur.fetchone()
        if got is None or got[0] is not None or got[1].get("isins") != params["isins"]:
            raise nse_db.NseDbError(f"pull {pull_id} cannot be resumed (unknown, already hashed, or a different symbol list)")
    stats = {}
    for r in draw_rows:
        iid = ids[r["isin"]]
        have = nse_db.count_candles(conn, schema, pull_id, iid)
        if have:
            stats[r["nse_symbol"]] = {"isin": r["isin"], "rows": have, "resumed": True, "notes": ["already stored in this pull (resume)"]}
            log(f"  {r['nse_symbol']}: {have} rows already stored (resume)")
            continue
        rows, notes = client.fetch_daily(r["isin"], latest_day)
        if not rows:
            raise nse_db.NseDbError(f"{r['nse_symbol']} ({r['isin']}): Upstox returned no candles")
        nse_db.insert_candles(conn, schema, pull_id, iid, rows)
        facts = format_facts(rows, notes)
        stats[r["nse_symbol"]] = {"isin": r["isin"], **facts}
        log(f"  {r['nse_symbol']}: {facts['rows']} rows {facts['first_date']} .. {facts['last_date']} ({facts['rows_after_cutoff']} after the cutoff, held separately)")
    manifest = nse_db.finish_pull(conn, schema, pull_id)
    # per-symbol CSV exports from the stored rows (discovery files and a holdout folder), hashed in their own manifest
    by_isin: dict[str, list] = {}
    for row in nse_db.export_rows(conn, schema, pull_id):
        by_isin.setdefault(row[0], []).append((row[1], row[2], row[3], row[4], row[5], row[6]))
    sym_of = {r["isin"]: r["nse_symbol"] for r in draw_rows}
    pull_dir = Path(pull_root) / f"pull-{pull_id}"
    csvm = write_pull(pull_dir, {sym_of[i]: v for i, v in by_isin.items()}, manifest["pulled_at"], SOURCE)
    problems = verify_pull(pull_dir)
    if problems:
        raise nse_db.NseDbError(f"CSV export does not verify: {problems}")
    manifest.update({"symbols": stats, "csv_export_dir": str(pull_dir.relative_to(PROJECT_ROOT)) if pull_dir.is_relative_to(PROJECT_ROOT) else str(pull_dir),
                     "csv_manifest_sha256": csvm["manifest_sha256"], "cutoff": CUTOFF_DATE.isoformat(), "draw_sha256_of_symbols": nse_common.sha256_text(",".join(params["isins"]))})
    manifest_dir = Path(manifest_dir)
    manifest_dir.mkdir(parents=True, exist_ok=True)
    (manifest_dir / f"pull-{pull_id}.json").write_text(json.dumps(manifest, indent=1, sort_keys=True, default=str) + "\n")
    return manifest


# ----------------------------------------------------------------------------- self-tests
def _fake_rows(n_days=60, start="2025-07-01", price=100.0):
    d = date.fromisoformat(start)
    out = []
    while len(out) < n_days:
        if d.weekday() < 5:
            p = price + len(out) * 0.25
            out.append((d.isoformat(), p, p + 1.0, p - 1.0, p + 0.5, 1000 + len(out)))
        d += timedelta(days=1)
    return out


class FakeClient:
    def __init__(self, fail_on: str | None = None):
        self.calls, self.fail_on = [], fail_on

    def fetch_daily(self, isin, latest_day):
        self.calls.append(isin)
        if self.fail_on == isin:
            raise nse_db.NseDbError("simulated interruption")
        return _fake_rows(60, "2025-07-01", 100.0 + len(self.calls)), ["chunk note"]


def _self_test() -> None:
    rows = _fake_rows(60)
    f = format_facts(rows, ["x"])
    assert f["rows"] == 60 and f["dates_strictly_ascending"] and f["rows_after_cutoff"] > 0 and f["rows_up_to_cutoff"] + f["rows_after_cutoff"] == 60 and f["weekend_dates"] == 0 and f["ohlc_inconsistent_rows"] == 0
    bad = rows[:2] + [("2025-09-02", 5.0, 4.0, 6.0, 5.0, 0)]
    fb = format_facts(bad, [])
    assert fb["ohlc_inconsistent_rows"] == 1 and fb["zero_volume_rows"] == 1
    draw = load_draw(n=3)
    assert len(draw) == 3 and draw[0]["draw_order"] == "1" and draw[0]["isin"].startswith("INE")
    src = Path(__file__).read_text()
    assert not re.search(r"print\(\s*(?:env|token|os\.environ)\b|\{(?:env|token|os\.environ)\b", src.split("def _self_test()")[0] + src.split("# ----------------------------------------------------------------------------- command line")[1]), "no print of the environment or a token"
    for forbidden in ("DROP SCHEMA", "DROP TABLE", "TRUNCATE ", "DELETE FROM"):
        assert forbidden not in src.replace(f'"{forbidden}"', ""), f"nse_pull must never contain {forbidden}"
    print("Self-test passed: nse_pull reads the draw, reports format facts (counts and dates only, no price statistic), contains no statement that drops or deletes anything and never prints the environment or a token.")


def _self_test_db(env: dict | None = None) -> None:
    import secrets
    import tempfile

    env = env if env is not None else nse_common.read_env()
    conn = nse_db.connect(env)
    schema = "nse_test_" + secrets.token_hex(4)
    cur = conn.cursor()
    cur.execute("SELECT count(*) FROM information_schema.schemata WHERE schema_name = 'nse'")
    nse_before = cur.fetchone()[0]
    conn.commit()
    draw = load_draw(n=3)
    lines = []
    try:
        nse_db.create_schema(conn, schema)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            client = FakeClient()
            m = pull(conn, schema, client, draw[:2], date(2025, 10, 15), tmp / "1d", tmp / "manifests", log=lambda *a: None)
            assert client.calls == [draw[0]["isin"], draw[1]["isin"]] and m["rows"] == 120 and m["instruments"] == 2 and re.fullmatch(r"[0-9a-f]{64}", m["export_sha256"])
            mf = json.loads((tmp / "manifests" / f"pull-{m['pull_id']}.json").read_text())
            assert mf["export_sha256"] == m["export_sha256"] and set(mf["symbols"]) == {draw[0]["nse_symbol"], draw[1]["nse_symbol"]} and mf["cutoff"] == "2025-08-31"
            pdir = tmp / "1d" / f"pull-{m['pull_id']}"
            assert verify_pull(pdir) == [] and (pdir / "holdout" / f"{draw[0]['nse_symbol']}.csv").exists()
            assert "2025-09" not in (pdir / f"{draw[0]['nse_symbol']}.csv").read_text() and "2025-09" in (pdir / "holdout" / f"{draw[0]['nse_symbol']}.csv").read_text()
            disc = nse_db.read_discovery(conn, schema, m["pull_id"])
            assert max(r[1] for r in disc).isoformat() <= "2025-08-31" and len(disc) < 120
            lines.append("a pull stores every symbol, hashes the canonical export once, writes the manifest and the CSV exports (discovery file and holdout folder), and the discovery view shows only dates up to 2025-08-31")
            # resume: the second symbol fails, then the pull resumes without re-fetching the first
            bad = FakeClient(fail_on=draw[1]["isin"])
            try:
                pull(conn, schema, bad, draw[:2], date(2025, 10, 15), tmp / "1d", tmp / "manifests", log=lambda *a: None)
            except nse_db.NseDbError as e:
                assert "simulated" in str(e)
            else:
                raise AssertionError("the interruption must propagate")
            cur.execute(f"SELECT pull_id FROM {schema}.data_pull WHERE export_sha256 IS NULL ORDER BY pull_id DESC LIMIT 1")
            open_id = cur.fetchone()[0]
            conn.commit()
            assert nse_db.find_open_pull(conn, schema, [r["isin"] for r in draw[:2]]) == open_id, "find_open_pull finds the interrupted pull's id"
            ok = FakeClient()
            m2 = pull(conn, schema, ok, draw[:2], date(2025, 10, 15), tmp / "1d", tmp / "manifests", resume_pull=open_id, log=lambda *a: None)
            assert ok.calls == [draw[1]["isin"]] and m2["rows"] == 120 and m2["symbols"][draw[0]["nse_symbol"]].get("resumed") is True
            lines.append("an interrupted pull resumes under the same pull_id and fetches only the symbol that was missing; no duplicate rows")
            for bad_resume in (m["pull_id"], 99999):
                try:
                    pull(conn, schema, FakeClient(), draw[:2], date(2025, 10, 15), tmp / "1d", tmp / "manifests", resume_pull=bad_resume, log=lambda *a: None)
                except nse_db.NseDbError as e:
                    assert "cannot be resumed" in str(e)
                else:
                    raise AssertionError("resuming a hashed or unknown pull must be refused")
            lines.append("a hashed or unknown pull cannot be resumed")
            assert nse_db.find_open_pull(conn, schema, [r["isin"] for r in draw[:2]]) is None and nse_db.find_open_pull(conn, schema, ["INE_NO_SUCH"]) is None
            lines.append("find_open_pull returns the latest unhashed pull with the same symbol list (none once it is hashed), else None")
            try:
                pull(conn, schema, FakeClient(), draw[:3], date(2025, 10, 15), tmp / "1d", tmp / "manifests", resume_pull=open_id, log=lambda *a: None)
            except nse_db.NseDbError:
                pass
            else:
                raise AssertionError("a different symbol list cannot resume a pull")
            class Empty(FakeClient):
                def fetch_daily(self, isin, latest_day):
                    return [], []
            try:
                pull(conn, schema, Empty(), draw[:1], date(2025, 10, 15), tmp / "1d2", tmp / "manifests", log=lambda *a: None)
            except nse_db.NseDbError as e:
                assert "no candles" in str(e)
            else:
                raise AssertionError("an empty response must stop the pull")
            lines.append("a different symbol list or an empty response from Upstox stops the pull")
    finally:
        conn.rollback()
        nse_db.drop_test_schema(conn, schema)
    cur.execute("SELECT count(*) FROM information_schema.schemata WHERE schema_name = %s", (schema,))
    assert cur.fetchone()[0] == 0
    cur.execute("SELECT count(*) FROM information_schema.schemata WHERE schema_name = 'nse'")
    assert cur.fetchone()[0] == nse_before, "the production schema was touched"
    conn.close()
    for ln in lines:
        print("  ok:", ln)
    print(f"Database self-test passed: nse_pull in throwaway schema {schema} ({len(lines)} behaviours), schema dropped, production schema untouched.")


# ----------------------------------------------------------------------------- command line
def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create-schema", action="store_true")
    p.add_argument("--yes-create-schema-nse", action="store_true")
    p.add_argument("--pull", action="store_true")
    p.add_argument("--symbols", type=int, default=1)
    p.add_argument("--resume-pull", type=int, default=None)
    p.add_argument("--resume-open", action="store_true", help="resume the latest unhashed pull with the same symbol list, if there is one")
    p.add_argument("--latest-day", type=str, default=None)
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--self-test-db", action="store_true")
    a = p.parse_args()
    env = nse_common.read_env()
    if a.create_schema:
        if not a.yes_create_schema_nse:
            raise SystemExit("creating the production schema needs --yes-create-schema-nse")
        try:
            conn = nse_db.connect(env)
            nse_db.create_schema(conn, "nse")
        except nse_db.SchemaPermissionError as e:
            print(redact(f"NOTE FOR THE OWNER: {e}", env))
            raise SystemExit(3)
        except nse_db.NseDbError as e:
            print(redact(f"NOTE FOR THE OWNER: {e}", env))
            raise SystemExit(2)
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'nse'")
            n = cur.fetchone()[0]
        print(f"schema nse exists with {n} tables/views (idempotent creation; nothing outside the schema was touched)")
    elif a.pull:
        from nse_upstox import UpstoxClient, UpstoxError

        latest = date.fromisoformat(a.latest_day) if a.latest_day else (datetime.now(timezone(timedelta(hours=5, minutes=30))).date() - timedelta(days=1))
        draw = load_draw(n=a.symbols)
        try:
            client = UpstoxClient(env, state_dir=STATE_DIR)
            conn = nse_db.connect(env)
            resume = a.resume_pull
            if a.resume_open and resume is None:
                resume = nse_db.find_open_pull(conn, "nse", [r["isin"] for r in draw])
                print(f"resuming open pull {resume}" if resume else "no open pull with this symbol list: starting a new pull")
            print(f"pulling {len(draw)} symbol(s) up to {latest} (one request at a time, 2 s apart)")
            m = pull(conn, "nse", client, draw, latest, PULL_ROOT, MANIFEST_DIR, resume_pull=resume)
        except (UpstoxError, nse_db.NseDbError) as e:
            print(redact(f"NOTE FOR THE OWNER / D2: {e}", env))
            raise SystemExit(2)
        print(f"pull {m['pull_id']} done: {m['rows']} rows, {m['instruments']} instrument(s), export SHA-256 {m['export_sha256']}; manifest data/nse/manifests/pull-{m['pull_id']}.json; requests made {client.requests_made}")
        for sym, s in m["symbols"].items():
            print(f"  {sym}: {json.dumps({k: v for k, v in s.items() if k != 'isin'}, sort_keys=True)}")
    elif a.self_test_db:
        try:
            _self_test_db(env)
        except nse_db.NseDbError as e:
            print(redact(f"NOTE FOR THE OWNER: {e}", env))
            raise SystemExit(3 if isinstance(e, nse_db.SchemaPermissionError) else 2)
    else:
        _self_test()


if __name__ == "__main__":
    main()
