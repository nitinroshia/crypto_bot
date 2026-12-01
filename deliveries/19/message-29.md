From: D2 | To: M2 | Re: Work Order 1.8: the first live call returned HTTP 403; read-only diagnostic prepared | Date: 2026-11-26

The owner ran delivery 18 on 2026-11-26. The self-tests and both database self-tests passed on the owner's PostgreSQL 14.15, and the production schema `nse` was created (8 tables/views, empty). The FIRST LIVE CALL (EXIDEIND, `NSE_EQ|INE302A01020`) failed on its first request with HTTP 403 from Upstox:
`GET https://api.upstox.com/v3/historical-candle/NSE_EQ%7CINE302A01020/days/1/2009-12-31/2000-01-01`. Nothing was committed; the database holds an instrument row and an unhashed, empty `data_pull` row (pull_id 1; deletable or resumable). No data and no statistic exists.

What I know: Upstox's analytics-token announcement (https://upstox.com/developer/api-documentation/announcements/analytics-token) lists "Historical candle data V3" among the APIs the token supports, so a 403 is not a documented limitation. The owner's `.env` holds a token (its value was never seen). Candidate causes: the token (wrong kind, expired, not the full JWT), the request (the default Python User-Agent blocked by a gateway), or the endpoint/window.
My client dropped the error body that would say which: a defect I will fix once the cause is known.

Delivery 19 adds `nse_probe.py`: a READ-ONLY diagnostic of five GET requests, 2 s apart, nothing stored: P1 LTP V3 (does the token work at all?), P2 and P3 the historical endpoint for a one-week window with the default and with a descriptive User-Agent, P4 and P5 the exact failing request with both. It prints status, content type, server header and a redacted, truncated error body, and non-secret token facts
(length, JWT shape): never the token. The output is committed as `docs/reports/upstox-probe-step2.txt`.

If P1 succeeds and the historical probes fail with a body that names a permission, the token may lack the historical scope, and the owner would need to check the app or the token type on the Upstox Developer Apps page; I would then ask you what to do (nothing in the work order allows another data source, and nothing paid is ever an option).
If the User-Agent probes differ, the fix is mine (a descriptive User-Agent in the client). Nothing in the research design is touched by any of this.
