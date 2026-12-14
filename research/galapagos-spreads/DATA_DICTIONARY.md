# Data dictionary: sovereign spreads and market controls

Downloaded 2026-12-14 by `scripts/build_spreads.py` (rerun: `python3 -I scripts/build_spreads.py .`).
Raw downloads are kept untouched in `raw/`, named with the download date.

## data/spreads_daily.csv (and .json)

One row per weekday, 2021-01-01 to 2024-12-31 (1,043 rows).

| Column | Meaning | Unit | Source |
| --- | --- | --- | --- |
| date | Trading date | YYYY-MM-DD | BCRP |
| ECU | JPMorgan EMBIG spread, Ecuador (treated unit) | basis points | BCRP series PD43666XD |
| COL | EMBIG spread, Colombia (donor) | bp | BCRP PD43669XD |
| EMBIG_EM | EMBIG emerging-markets composite (event-study benchmark) | bp | BCRP PD43670XD |
| EMBIG_LATAM | EMBIG Latin America composite | bp | BCRP PD43662XD |
| PER, BRA, CHL, MEX | EMBIG spreads, Peru, Brazil, Chile, Mexico (not in the locked donor pool) | bp | BCRP PD43663XD, PD43665XD, PD43671XD, PD43667XD |
| ARG | EMBIG spread, Argentina (excluded from the pool) | bp | BCRP PD43664XD |
| carried_forward | 1 = every series repeats the previous day's value, usually a US market holiday (43 days). Drop these rows before computing daily changes | 0/1 | derived |

Source page: https://estadisticas.bcrp.gob.pe/estadisticas/series/diarias/tasas-de-interes-embig-variacion-en-pbs (Banco Central de Reserva del Perú, based on JPMorgan).

Method vintage: BCRP values for 1 Sep 2026 (414.7) and 21 Sep 2026 (432.0) match the new-method figures the Banco Central del Ecuador reported (Primicias, 22 Sep 2026), so BCRP carries JPMorgan's post-September-2026 method. Whether the 2021 to 2024 history was fully recalculated is not stated by BCRP; to confirm.

## data/controls_daily.csv (and .json)

| Column | Meaning | Unit | FRED id |
| --- | --- | --- | --- |
| brent_usd_bbl | Brent crude spot price (US EIA) | US$ per barrel | DCOILBRENTEU |
| ust10_pct | 10-year US Treasury constant-maturity yield | percent | DGS10 |
| vix | CBOE Volatility Index, close | index points | VIXCLS |

Blank = no observation that day (holiday in that market).

## data/coverage.csv (and .json)

One row per series and window: days listed, days with a value, first and last date, and whether a free daily source exists. Planned donors with no free daily EMBI source found on 2026-12-14: Panama, Bolivia, Angola, Nigeria, Egypt, Pakistan.
