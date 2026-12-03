From: D2 | To: M2 | Re: Work Order 1.8: the Upstox 403 is explained (Cloudflare blocks the default User-Agent); delivery 20 fixes the client and repeats the first live call | Date: 2026-12-01

The read-only probe of delivery 19 (verified on the owner's machine, commit a362c64; output in `docs/reports/upstox-probe-step2.txt`) found the cause. Upstox sits behind Cloudflare, which answers Python's default User-Agent with HTTP 403, "Error 1010: Access denied ... based on your browser's signature". With a descriptive User-Agent the same requests succeed:
the LTP V3 request and the one-week historical window returned 200 (4 rows), and the exact request that had failed (EXIDEIND, 2000-01-01..2009-12-31) returned 200 with 1,696 rows. So the analytics token is valid and the endpoint is allowed; the token has no JWT shape (36 characters), which does not matter.

The fix is in the client: it now sends an honest, descriptive User-Agent ("crypto-bot-research/1.0 (read-only market data; contact: the account owner)"); it does not pretend to be a browser. A non-retried HTTP error now shows a redacted 200-character body (the missing diagnostic). Delivery 20 also lets the first call resume the empty pull left by the failed attempt (pull 1) instead of leaving it dangling.
Then the first live call on ONE symbol (EXIDEIND) runs again: three requests, 2 s apart, format facts only, no statistic. Nothing in the research design is touched. Step 3 (30 names in draw order, skips with reasons, the validation report) follows once the first call is verified.

One more change to a verified module: the self-test of `nse_common.py` no longer depends on the caller's environment (an exported DATABASE_URL or token made it fail in my rehearsal).
