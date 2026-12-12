# Work Order 1.8 step 3: validation report (descriptive only)

Pulls (each batch is a hashed pull; a symbol in several pulls takes its latest): pull 1: export SHA-256 `94497dcd101fb9a5784c170d6246a6d5a48ff6239f352b53f7945f590b6c2bb2`, 5880 rows, 1 instruments; pull 2: export SHA-256 `2ad468cdcbe0fb74c52b890a6d760c1387e64322c04feed1111d213a074ccb58`, 39586 rows, 10 instruments; pull 3: export SHA-256 `b2ba033f50a62697481b8991c86f5bda30a9d7b52413c1cdbe49b341caec9784`, 42733 rows, 10 instruments; pull 4: export SHA-256 `6bf5079b70d0e16094ce45a37acc2c1a3b6f1a33f75d6388a5a57281ff42b996`, 43849 rows, 10 instruments; pull 5: export SHA-256 `27985e7c93372cfadd3a192626b29c4215854090ab4baee92aa3e112391e9c12`, 43701 rows, 10 instruments; pull 6: export SHA-256 `f1ab2a2ce0dcde94ddfe4da6a9bae02db73917d1f092c04b8c190ba7975f147f`, 34584 rows, 10 instruments; pull 7: export SHA-256 `2cac079f62cd8fee57a93f10926551e2e93d066cfc3d2a5cd462e81d21d1907a`, 34018 rows, 10 instruments; pull 8: export SHA-256 `639c1faa6a43879bfb539ea76d0bf3e14981c77941ea021aa4309e66c103ab0c`, 42688 rows, 10 instruments
Cutoff 2025-08-31: every figure below uses discovery candles only (dates up to the cutoff); the holdout was not read. No relationship between a predictor and a return is computed anywhere in this phase.
M2's rulings on the jump flags applied: NO: none exist yet, so every jump flag is unresolved and excludes its symbol (the stricter reading).

## 1. Selection
- Symbols evaluated: 71 (draw orders 1 to 71).
- STRICT reading (the list): the first 30 in draw order passing the data rule: 4:CUMMINSIND, 6:MOTILALOFS, 9:UNOMINDA, 10:UCOBANK, 11:BIOCON, 12:INDIANB, 17:COROMANDEL, 18:GODFRYPHLP, 20:VOLTAS, 21:SRF, 22:MRF, 23:PERSISTENT, 24:ASTRAL, 27:PAGEIND, 28:TATAELXSI, 31:MUTHOOTFIN, 35:CENTRALBK, 36:THERMAX, 37:GLAXO, 40:NHPC, 41:COFORGE, 45:SUPREMEIND, 51:BHARATFORG, 52:3MINDIA, 53:APLAPOLLO, 60:KEI, 61:BALKRISIND, 63:IDBI, 64:OIL, 65:ESCORTS
- LENIENT variant (every jump treated as genuine; NOT the list): the first 30: 1:EXIDEIND, 4:CUMMINSIND, 5:TATACOMM, 6:MOTILALOFS, 9:UNOMINDA, 10:UCOBANK, 11:BIOCON, 12:INDIANB, 17:COROMANDEL, 18:GODFRYPHLP, 19:MPHASIS, 20:VOLTAS, 21:SRF, 22:MRF, 23:PERSISTENT, 24:ASTRAL, 25:INDUSINDBK, 26:NMDC, 27:PAGEIND, 28:TATAELXSI, 31:MUTHOOTFIN, 34:M&MFIN, 35:CENTRALBK, 36:THERMAX, 37:GLAXO, 39:HINDPETRO, 40:NHPC, 41:COFORGE, 42:LICHSGFIN, 44:RADICO
- Names that differ between the readings: ['3MINDIA', 'APLAPOLLO', 'BALKRISIND', 'BHARATFORG', 'ESCORTS', 'EXIDEIND', 'HINDPETRO', 'IDBI', 'INDUSINDBK', 'KEI', 'LICHSGFIN', 'M&MFIN', 'MPHASIS', 'NMDC', 'OIL', 'RADICO', 'SUPREMEIND', 'TATACOMM']

## 2. Skip log (names before the last selected one in draw order that failed the strict rule)

| draw order | symbol | company | reasons | would pass if all jumps were genuine |
|---|---|---|---|---|
| 1 | EXIDEIND | Exide Industries Ltd. | jump on 2004-06-23 (-0.2524) is unresolved | True |
| 2 | CHOLAHLDNG | CHOLAMANDALAM FINANCIAL HOLDINGS LIMITED | first candle 2017-09-25 is after 2015-08-31 | False |
| 3 | BDL | Bharat Dynamics Limited | first candle 2018-03-23 is after 2015-08-31 | False |
| 5 | TATACOMM | Tata Communications Limited | jump on 2019-09-17 (-0.3481) is unresolved | True |
| 7 | DALBHARAT | DALMIA BHARAT LIMITED | first candle 2019-02-05 is after 2015-08-31 | False |
| 8 | ITCHOTELS | ITC Hotels Limited | first candle 2025-01-29 is after 2015-08-31 | False |
| 13 | ALKEM | Alkem Laboratories Limited | first candle 2015-12-23 is after 2015-08-31 | False |
| 14 | METROBRAND | Metro Brands Limited | first candle 2021-12-22 is after 2015-08-31 | False |
| 15 | KPITTECH | KPIT Technologies Ltd | first candle 2019-04-22 is after 2015-08-31 | False |
| 16 | LTTS | L&T Technology Services Limited | first candle 2016-09-23 is after 2015-08-31 | False |
| 19 | MPHASIS | Mphasis Limited | jump on 2011-02-25 (-0.2808) is unresolved | True |
| 25 | INDUSINDBK | IndusInd Bank Ltd. | jump on 2020-03-26 (+0.4467) is unresolved ; jump on 2025-03-11 (-0.2716) is unresolved | True |
| 26 | NMDC | NMDC Ltd | jump on 2022-10-27 (+0.9571) is unresolved | True |
| 29 | SONACOMS | Sona BLW Precision Forgings Limited | first candle 2021-06-24 is after 2015-08-31 | False |
| 30 | BSE | BSE Ltd. | first candle 2017-02-03 is after 2015-08-31 | False |
| 32 | HUDCO | Housing &Urban Development Corporation Ltd. | first candle 2017-05-19 is after 2015-08-31 | False |
| 33 | PATANJALI | Patanjali Foods Limited | first candle 2020-01-27 is after 2015-08-31 | False |
| 34 | M&MFIN | Mahindra & Mahindra Financial Services Limited | jump on 2020-03-23 (-0.2866) is unresolved | True |
| 38 | DIXON | Dixon Technologies (India) Limited | first candle 2017-09-18 is after 2015-08-31 | False |
| 39 | HINDPETRO | Hindustan Petroleum Corporation Ltd | jump on 2018-10-05 (-0.2575) is unresolved | True |
| 42 | LICHSGFIN | Lic Housing Finance Ltd. | jump on 2003-05-30 (+0.3048) is unresolved ; jump on 2003-06-19 (+0.2837) is unresolved ; jump on 2007-10-29 (+0.3668) is unresolved ; jump on 2008-12-03 (+0.2837) is unresolved | True |
| 43 | NYKAA | FSN E-Commerce Ventures Limited | first candle 2021-11-10 is after 2015-08-31 | False |
| 44 | RADICO | Radico Khaitan Ltd. | jump on 2003-06-24 (+0.3126) is unresolved | True |
| 46 | IREDA | Indian Renewable Energy Development Agency Limited | first candle 2023-11-29 is after 2015-08-31 | False |
| 47 | NTPCGREEN | NTPC GREEN ENERGY LIMITED | first candle 2024-11-27 is after 2015-08-31 | False |
| 48 | MFSL | Max Financial Services Limited | jump on 2004-06-23 (+0.2915) is unresolved ; jump on 2015-01-01 (+0.3352) is unresolved ; jump on 2016-01-27 (-0.2608) is unresolved ; jump on 2020-03-23 (-0.2923) is unresolved | True |
| 49 | PREMIERENE | Premier Energies Limited | first candle 2024-09-03 is after 2015-08-31 | False |
| 50 | ATGL | ADANI TOTAL GAS LIMITED | first candle 2018-11-05 is after 2015-08-31 | False |
| 54 | LAURUSLABS | Laurus Labs Limited | first candle 2016-12-19 is after 2015-08-31 | False |
| 55 | AUBANK | AU Small Finance Bank Limited | first candle 2017-07-10 is after 2015-08-31 | False |
| 56 | ICICIGI | ICICI Lombard General Insurance Company Limited | first candle 2017-09-27 is after 2015-08-31 | False |
| 57 | BHARTIHEXA | Bharti Hexacom Limited | first candle 2024-04-12 is after 2015-08-31 | False |
| 58 | VMM | Vishal Mega Mart Limited | first candle 2024-12-18 is after 2015-08-31 | False |
| 59 | SAIL | Steel Authority of India Ltd. | jump on 2003-08-18 (+0.3009) is unresolved ; jump on 2004-06-23 (-0.2581) is unresolved | True |
| 62 | WAAREEENER | Waaree Energies Limited | first candle 2024-10-28 is after 2015-08-31 | False |

## 3. Per symbol (every evaluated symbol)

| draw | symbol | first date | last date | rows | trading days in span | present share | missing days | zero-volume days | duplicate dates | non-monotone | OHLC inconsistent | jumps | strict | lenient | source notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | EXIDEIND | 2003-01-27 | 2025-08-29 | 5569 | 4560 | 1.000 | 0 | 1 | 0 | 0 | 0 | 1 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 2 | CHOLAHLDNG | 2017-09-25 | 2025-08-29 | 1964 | 1964 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | 2010-01-01..2019-12-31: 291 timestamp(s) not at 00:00:00+05:30 |
| 3 | BDL | 2018-03-23 | 2025-08-29 | 1842 | 1842 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | 2010-01-01..2019-12-31: 169 timestamp(s) not at 00:00:00+05:30 |
| 4 | CUMMINSIND | 2003-01-27 | 2025-08-29 | 5569 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 5 | TATACOMM | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 1 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 6 | MOTILALOFS | 2007-09-11 | 2025-08-29 | 4438 | 4438 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 7 | DALBHARAT | 2019-02-05 | 2025-08-29 | 1628 | 1628 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 8 | ITCHOTELS | 2025-01-29 | 2025-08-29 | 145 | 145 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 9 | UNOMINDA | 2007-02-02 | 2025-08-29 | 4589 | 4560 | 0.992 | 0 | 39 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 10 | UCOBANK | 2003-10-09 | 2025-08-29 | 5394 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 11 | BIOCON | 2004-04-07 | 2025-08-29 | 5270 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 12 | INDIANB | 2007-03-01 | 2025-08-29 | 4571 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 13 | ALKEM | 2015-12-23 | 2025-08-29 | 2397 | 2397 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 14 | METROBRAND | 2021-12-22 | 2025-08-29 | 916 | 916 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 15 | KPITTECH | 2019-04-22 | 2025-08-29 | 1578 | 1578 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 16 | LTTS | 2016-09-23 | 2025-08-29 | 2212 | 2212 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | 2010-01-01..2019-12-31: 539 timestamp(s) not at 00:00:00+05:30 |
| 17 | COROMANDEL | 2003-01-27 | 2025-08-29 | 5569 | 4560 | 1.000 | 0 | 3 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 18 | GODFRYPHLP | 2003-01-27 | 2025-08-29 | 5569 | 4560 | 0.999 | 0 | 8 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 19 | MPHASIS | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 1 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 20 | VOLTAS | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 21 | SRF | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 22 | MRF | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 23 | PERSISTENT | 2010-04-06 | 2025-08-29 | 3812 | 3812 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 24 | ASTRAL | 2007-03-20 | 2025-08-29 | 4558 | 4558 | 1.000 | 0 | 2 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 25 | INDUSINDBK | 2003-01-27 | 2025-08-29 | 5569 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 2 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 26 | NMDC | 2008-03-03 | 2025-08-29 | 4317 | 4317 | 1.000 | 0 | 0 | 0 | 0 | 0 | 1 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 27 | PAGEIND | 2007-03-16 | 2025-08-29 | 4560 | 4560 | 0.997 | 0 | 12 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 28 | TATAELXSI | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 29 | SONACOMS | 2021-06-24 | 2025-08-29 | 1039 | 1039 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 30 | BSE | 2017-02-03 | 2025-08-29 | 2122 | 2122 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | 2010-01-01..2019-12-31: 449 timestamp(s) not at 00:00:00+05:30 |
| 31 | MUTHOOTFIN | 2011-05-06 | 2025-08-29 | 3538 | 3538 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 32 | HUDCO | 2017-05-19 | 2025-08-29 | 2052 | 2052 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | 2010-01-01..2019-12-31: 379 timestamp(s) not at 00:00:00+05:30 |
| 33 | PATANJALI | 2020-01-27 | 2025-08-29 | 1390 | 1390 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 34 | M&MFIN | 2006-03-17 | 2025-08-29 | 4807 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 1 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 35 | CENTRALBK | 2007-08-21 | 2025-08-29 | 4453 | 4453 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 36 | THERMAX | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 37 | GLAXO | 2003-01-27 | 2025-08-29 | 5569 | 4560 | 1.000 | 0 | 1 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 38 | DIXON | 2017-09-18 | 2025-08-29 | 1969 | 1969 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | 2010-01-01..2019-12-31: 296 timestamp(s) not at 00:00:00+05:30 |
| 39 | HINDPETRO | 2003-01-27 | 2025-08-29 | 5569 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 1 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 40 | NHPC | 2009-09-01 | 2025-08-29 | 3953 | 3953 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 41 | COFORGE | 2004-08-30 | 2025-08-29 | 5192 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 42 | LICHSGFIN | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 4 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 43 | NYKAA | 2021-11-10 | 2025-08-29 | 945 | 945 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 44 | RADICO | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 91 | 0 | 0 | 0 | 1 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 45 | SUPREMEIND | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 1 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 46 | IREDA | 2023-11-29 | 2025-08-29 | 436 | 436 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 47 | NTPCGREEN | 2024-11-27 | 2025-08-29 | 189 | 189 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 48 | MFSL | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 4 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 49 | PREMIERENE | 2024-09-03 | 2025-08-29 | 247 | 247 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 50 | ATGL | 2018-11-05 | 2025-08-29 | 1690 | 1690 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | 2010-01-01..2019-12-31: 17 timestamp(s) not at 00:00:00+05:30 |
| 51 | BHARATFORG | 2003-01-27 | 2025-08-29 | 5569 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 52 | 3MINDIA | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 6 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 53 | APLAPOLLO | 2011-12-14 | 2025-08-29 | 3389 | 3389 | 0.999 | 0 | 2 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 54 | LAURUSLABS | 2016-12-19 | 2025-08-29 | 2155 | 2155 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | 2010-01-01..2019-12-31: 482 timestamp(s) not at 00:00:00+05:30 |
| 55 | AUBANK | 2017-07-10 | 2025-08-29 | 2017 | 2017 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | 2010-01-01..2019-12-31: 344 timestamp(s) not at 00:00:00+05:30 |
| 56 | ICICIGI | 2017-09-27 | 2025-08-29 | 1962 | 1962 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | 2010-01-01..2019-12-31: 289 timestamp(s) not at 00:00:00+05:30 |
| 57 | BHARTIHEXA | 2024-04-12 | 2025-08-29 | 344 | 344 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 58 | VMM | 2024-12-18 | 2025-08-29 | 174 | 174 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 59 | SAIL | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 2 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 60 | KEI | 2006-03-23 | 2025-08-29 | 4803 | 4560 | 1.000 | 0 | 1 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 61 | BALKRISIND | 2006-01-27 | 2025-08-29 | 4840 | 4560 | 0.999 | 0 | 7 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 62 | WAAREEENER | 2024-10-28 | 2025-08-29 | 209 | 209 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 63 | IDBI | 2003-01-27 | 2025-08-29 | 5569 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 64 | OIL | 2009-09-30 | 2025-08-29 | 3934 | 3934 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 65 | ESCORTS | 2003-01-27 | 2025-08-29 | 5569 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 66 | ACC | 2003-01-27 | 2025-08-29 | 5569 | 4560 | 1.000 | 0 | 1 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 67 | GODREJIND | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 56 | 0 | 0 | 0 | 1 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 68 | JSWINFRA | 2023-10-03 | 2025-08-29 | 475 | 475 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 69 | FLUOROCHEM | 2019-10-16 | 2025-08-29 | 1460 | 1460 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | fail | fail | - |
| 70 | BERGEPAINT | 2003-01-27 | 2025-08-29 | 5569 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 2 | fail | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |
| 71 | NATIONALUM | 2003-01-01 | 2025-08-29 | 5587 | 4560 | 1.000 | 0 | 0 | 0 | 0 | 0 | 0 | PASS | PASS | 2010-01-01..2019-12-31: 1 duplicate date(s) dropped (first kept); 2010-01-01..2019-12-31: 719 timestamp(s) not at 00:00:00+05:30 |

## 4. Jump flags (|close / previous close - 1| above 25%): for M2 to rule

Columns: the return, the day's volume, the day's volume against the median of the previous 20 days with volume, the nearest common split or bonus ratio of a fall and its distance, and the state of the comparison with the NSE corporate-actions listing.
The NSE listing is not machine-readable from here: every flag is marked 'comparison pending' unless a source is named. A genuine crash is never masked.

| symbol | date | return | volume | volume vs 20-day median | nearest common ratio | distance | NSE corporate-actions comparison | ruling |
|---|---|---|---|---|---|---|---|---|
| EXIDEIND | 2004-06-23 | -0.2524 | 249649 | 2.8 | 4:3 bonus (x0.75) | 0.002 | comparison pending | unresolved |
| TATACOMM | 2019-09-17 | -0.3481 | 21751 | 0.2 | 3:2 bonus (x0.667) | 0.015 | comparison pending | unresolved |
| MPHASIS | 2011-02-25 | -0.2808 | 12193888 | 65.0 | 4:3 bonus (x0.75) | 0.031 | comparison pending | unresolved |
| INDUSINDBK | 2020-03-26 | +0.4467 | 42326744 | 2.8 | n/a (rise) | n/a | comparison pending | unresolved |
| INDUSINDBK | 2025-03-11 | -0.2716 | 101075220 | 25.3 | 4:3 bonus (x0.75) | 0.022 | comparison pending | unresolved |
| NMDC | 2022-10-27 | +0.9571 | 115821134 | 2.4 | n/a (rise) | n/a | comparison pending | unresolved |
| M&MFIN | 2020-03-23 | -0.2866 | 6250420 | 1.5 | 4:3 bonus (x0.75) | 0.037 | comparison pending | unresolved |
| HINDPETRO | 2018-10-05 | -0.2575 | 130346105 | 14.7 | 4:3 bonus (x0.75) | 0.008 | comparison pending | unresolved |
| LICHSGFIN | 2003-05-30 | +0.3048 | 3540109 | 8.8 | n/a (rise) | n/a | comparison pending | unresolved |
| LICHSGFIN | 2003-06-19 | +0.2837 | 7879739 | 11.4 | n/a (rise) | n/a | comparison pending | unresolved |
| LICHSGFIN | 2007-10-29 | +0.3668 | 34049379 | 14.7 | n/a (rise) | n/a | comparison pending | unresolved |
| LICHSGFIN | 2008-12-03 | +0.2837 | 15019384 | 7.5 | n/a (rise) | n/a | comparison pending | unresolved |
| RADICO | 2003-06-24 | +0.3126 | 46319 | n/a | n/a (rise) | n/a | comparison pending | unresolved |
| MFSL | 2004-06-23 | +0.2915 | 95784 | 0.2 | n/a (rise) | n/a | comparison pending | unresolved |
| MFSL | 2015-01-01 | +0.3352 | 75762 | 0.2 | n/a (rise) | n/a | comparison pending | unresolved |
| MFSL | 2016-01-27 | -0.2608 | 20503 | 0.1 | 4:3 bonus (x0.75) | 0.011 | comparison pending | unresolved |
| MFSL | 2020-03-23 | -0.2923 | 1152843 | 0.4 | 3:2 bonus (x0.667) | 0.041 | comparison pending | unresolved |
| SAIL | 2003-08-18 | +0.3009 | 139405192 | 6.4 | n/a (rise) | n/a | comparison pending | unresolved |
| SAIL | 2004-06-23 | -0.2581 | 10402811 | 0.5 | 4:3 bonus (x0.75) | 0.008 | comparison pending | unresolved |
| GODREJIND | 2003-03-24 | -0.2644 | 24408 | n/a | 4:3 bonus (x0.75) | 0.014 | comparison pending | unresolved |
| BERGEPAINT | 2004-08-24 | +4.0106 | 75188 | 0.2 | n/a (rise) | n/a | comparison pending | unresolved |
| BERGEPAINT | 2004-08-25 | -0.7877 | 755268 | 2.3 | 1:5 split (x0.2) | 0.012 | comparison pending | unresolved |

## 5. Trading calendar
- Dates on which at least half of the evaluated symbols have a candle: 4560 (first 2007-03-16, last 2025-08-29).
- Weekend dates inside it (8): 2019-10-27 Sun, 2020-02-01 Sat, 2020-11-14 Sat, 2023-11-12 Sun, 2024-01-20 Sat, 2024-03-02 Sat, 2024-05-18 Sat, 2025-02-01 Sat. These are real NSE special sessions (Budget Saturdays, Diwali Muhurat sessions and similar); the calendar is data-derived and never a weekday filter.

## 6. Source format (from the first live call and the pull notes)
- Candles arrive newest first. The date is the first ten characters of the timestamp; for the first symbol every timestamp's IST calendar date equals them (0 exceptions).
- Daily candles are stamped 00:00:00+05:30, except 2015-12-31 to 2018-11-30 where they are stamped 09:15:00+05:30 (and two stamped 09:51 and 09:56): full-day candles with normal volume and range, only the stamp differs; the date is unaffected.
- The one date present under both stamps (2015-12-31) has identical open, high, low and volume and a close that differs by 0.007%; the client keeps the first listed row (the 09:15 form) and notes the drop.

## 7. Interpretation choices
1. Strict reading is the list; the lenient reading is a labeled variant (Work Order: where it leaves a reading open choose the stricter, run both if cheap).
2. A jump needs M2's ruling 'genuine' to stay; 'unadjusted_event' and 'unresolved' exclude the symbol.
3. Present share = symbol's days with non-zero volume over the trading calendar from its first candle to the cutoff (a zero-volume day is not present; days after a symbol's last candle count as absent).
4. The trading calendar uses all evaluated symbols (dates with a candle in at least half of them); it can shift slightly as symbols are added, so the selection is evaluated on the final set.
5. A symbol in more than one pull takes its latest hashed pull.
6. Pulling stops as soon as 30 names pass under the strict reading, so symbols after that draw position were not pulled.
