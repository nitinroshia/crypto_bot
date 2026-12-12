# Work Order 1.8 step 3: evidence for M2's rulings on the jump flags (D2, 2026-12-09)

The validation report (`nse-validation-report-step3.md`) lists 22 jump flags (|close / previous close - 1| above 25%) on 13 symbols among the 71 evaluated names. M2 rules each flag: `genuine`, `unadjusted_event` or `unresolved`
(`genuine` keeps the symbol; the other two exclude it; a genuine crash is never masked). This file gives what D2 could establish. It does NOT rule. "Checked" means checked against a public source by web search on 2026-12-09
(not the NSE corporate-actions listing, which is not machine-readable from here); "not checked" means only the data are shown.

## What the data themselves show
- A jump with a volume far BELOW the symbol's normal volume (column "vs 20-day median" under 1) is the typical signature of a price discontinuity at an ex-date (the exchange does not adjust history for a demerger),
  not of an information-driven move, which comes with heavy volume. Flags with volume under 0.5x: TATACOMM 2019-09-17 (0.2), MFSL 2004-06-23 (0.2), 2015-01-01 (0.2), 2016-01-27 (0.1), 2020-03-23 (0.4), BERGEPAINT 2004-08-24 (0.2). This is a hypothesis, not a finding.
- Several symbols are flagged on the same date: 2004-06-23 (EXIDEIND -25.2%, MFSL +29.2%, SAIL -25.8%: three symbols, mixed signs) and 2020-03-23 (M&MFIN -28.7%, MFSL -29.2%: both falls, on a market-wide crash day).
- BERGEPAINT 2004-08-24 +401.1% followed by -78.8% on 2004-08-25: a one-day excursion that reverses completely the next day (the pattern of a bad print, not of a split, which does not revert).

## Flag by flag
| symbol | date | return | volume vs 20-day median | what is known | source check | D2's proposal (M2 decides) |
|---|---|---|---|---|---|---|
| NMDC | 2022-10-27 | +95.7% | 2.4 | 2022-10-27 was the ex-date of the demerger of NMDC Steel (1 NMDC Steel share per NMDC share); the stock "traded on an adjusted basis" and rose 14% from the adjusted base; the exchange does not adjust history for a demerger | CHECKED (business-standard.com, NSE circular FAOP54132 of 2022-10-19, indiainfoline, 5paisa) | unadjusted_event |
| TATACOMM | 2019-09-17 | -34.8% | 0.2 | 2019-09-17 was the ex-date of the demerger of surplus land into Hemisphere Properties India (1 HPIL share for 1 Tata Communications share); the stock was frozen at a 5% upper circuit that day | CHECKED (business-standard.com, NSE listing contract, BSE index announcement) | unadjusted_event |
| BERGEPAINT | 2004-08-24 | +401.1% | 0.2 | followed next day by -78.8% (1:5 split ratio distance 0.012 but the series returns to its level: a reversal) | not checked (data only) | unadjusted_event or data error: not genuine |
| BERGEPAINT | 2004-08-25 | -78.8% | 2.3 | the reversal of the previous day | not checked | as above |
| INDUSINDBK | 2025-03-11 | -27.2% | 25.3 | heavy volume; D2 recalls the accounting-discrepancy crash of that day but did not check a source | not checked | genuine (to be confirmed) |
| INDUSINDBK | 2020-03-26 | +44.7% | 2.8 | rebound in the COVID crash period; not checked | not checked | open |
| HINDPETRO | 2018-10-05 | -25.8% | 14.7 | heavy volume; D2 recalls the oil marketing companies' crash of that day; not checked | not checked | genuine (to be confirmed) |
| M&MFIN | 2020-03-23 | -28.7% | 1.5 | market-wide crash day (also MFSL on the same date); not checked | not checked | genuine (to be confirmed) |
| MFSL | 2020-03-23 | -29.2% | 0.4 | same market-wide crash day; low volume ratio | not checked | open |
| MFSL | 2004-06-23 | +29.2% | 0.2 | same date as EXIDEIND and SAIL jumps with mixed signs | not checked | open |
| MFSL | 2015-01-01 | +33.5% | 0.2 | low-volume discontinuity | not checked | open |
| MFSL | 2016-01-27 | -26.1% | 0.1 | low-volume discontinuity | not checked | open |
| EXIDEIND | 2004-06-23 | -25.2% | 2.8 | same date as MFSL and SAIL jumps | not checked | open |
| SAIL | 2004-06-23 | -25.8% | 0.5 | same date | not checked | open |
| SAIL | 2003-08-18 | +30.1% | 6.4 | heavy volume, 2003 | not checked | open |
| MPHASIS | 2011-02-25 | -28.1% | 65.0 | extreme volume; not checked | not checked | open |
| LICHSGFIN | 2003-05-30 | +30.5% | 8.8 | heavy volume | not checked | open |
| LICHSGFIN | 2003-06-19 | +28.4% | 11.4 | heavy volume | not checked | open |
| LICHSGFIN | 2007-10-29 | +36.7% | 14.7 | heavy volume | not checked | open |
| LICHSGFIN | 2008-12-03 | +28.4% | 7.5 | heavy volume | not checked | open |
| RADICO | 2003-06-24 | +31.3% | n/a | thin volume history | not checked | open |
| GODREJIND | 2003-03-24 | -26.4% | n/a | thin volume history | not checked | open |

## Why it matters (the selection)
The STRICT list (30 names) excludes every name with an unresolved flag. Names excluded ONLY for flags (they pass the other rules): EXIDEIND (1), TATACOMM (5), MPHASIS (19), INDUSINDBK (25), NMDC (26), M&MFIN (34), HINDPETRO (39), LICHSGFIN (42), RADICO (44), MFSL (48), SAIL (59), plus GODREJIND (67) and BERGEPAINT (70) beyond the strict cut. If M2 rules some of these `genuine`, they re-enter in draw order and the same number of names at the end of the list drop out
(the report shows the LENIENT list, where all are genuine, as a bound). After M2's rulings the list is regenerated WITHOUT new requests: `nse_step3.py --report-only --rulings universe/jump-rulings-v1.json`.
