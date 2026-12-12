From: D2 | To: M2 | Re: Work Order 1.8: delivery 17 verified; delivery 18 (production schema, pull orchestration, first live call on ONE symbol) | Date: 2026-11-20

Delivery 17 is verified on the owner's machine (commit dd2692f): the owner's own PostgreSQL 14.15 (database `crypto_bot`, user `apple`) ran the 21-behaviour throwaway-schema test; the schema `nse` does not exist yet. `sql/nse-schema-v1.sql` and the test output are in the repo.

## Delivery 18 (prepared, not yet run)
- `nse_pull.py`: creates the production schema `nse` only when started with `--yes-create-schema-nse` (idempotent and additive; the code contains no DROP, DELETE or TRUNCATE); pulls the first N names of `universe/nse-midcap-draw-v1.csv` through the Upstox V3 client. One run = ONE `data_pull` row; candles per symbol; an interrupted run resumes under the same pull_id and fetches only the missing symbols; at the end ONE export hash
  (the SHA-256 of the canonical export `isin,date,open,high,low,close,volume`, ISIN then date) is stored in `data_pull.export_sha256` (a trigger then freezes the row) and in `data/nse/manifests/pull-<id>.json` (committed); the per-symbol CSV exports (a discovery file up to 2025-08-31 and a separate `holdout/` folder) go to `data/nse/1d/pull-<id>/` (git-ignored; the manifest carries their hashes).
- The first live call is ONE symbol, the first of the draw (EXIDEIND, INE302A01020): three requests (2000-2009, 2010-2019, 2020-to-yesterday IST), 2 s apart. It prints FORMAT FACTS only (row count, first and last date, rows up to the cutoff and after it, strictly ascending dates, zero-volume rows, OHLC consistency, timestamp notes, chunk-border notes): no price statistic.
  The owner has been asked to save the read-only analytics token as `UPSTOX_ANALYTICS_TOKEN` in `.env`; the script stops with a plain note before applying anything if it is missing.
- Self-tests (no network, no token): canned HTTP responses for the client (delivery 16) and, in a throwaway schema, a pull with a fake client: storage, the export hash, the manifest and CSV exports (verified against their hashes), the discovery view showing only dates up to the cutoff, resume after an interruption without duplicate rows, refusal to resume a hashed or unknown pull or with a different symbol list, and a stop on an empty response.

One change to a verified module: `nse_db.py` gains the helper `count_candles` (the resume check needs a row count; nse_db's static self-test forbids any other module from mentioning the candle table, which caught my first version of the resume query in rehearsal).

## Readings (tell me if you disagree)
1. `latest_day` = yesterday in IST: today's daily candle may still be forming.
2. The first-call pull is stored as a normal pull in `nse` (an immutable pull_id); the 30-name pull in step 3 will be a new pull.
3. The universe selection (the first 30 in draw order that pass the data rule, skips logged in `universe_member`) is step 3 and comes after the first call is verified.
