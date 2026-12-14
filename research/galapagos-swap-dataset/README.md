# Galápagos swap dataset (v0.1, 2026-12-14)

Sourced dataset of Ecuador's May 2023 Galápagos debt-for-nature conversion: deal terms, and Galápagos Life Fund (GLF) money in vs. out. See `DATA_DICTIONARY.md` for columns.

## What it shows so far (all figures sourced in `data/`)

- Ecuador retired about US$1.6bn face value of bonds (2030/2035/2040) at roughly a 59% discount, funded by a US$656m loan (18.5 years, maturing Nov 2041, 7-year grace), insured by DFC (US$656m) and guaranteed by IDB (US$85m). [T01, T06, T08, T11-T14]
- Promised conservation money: ~US$12-13m/yr for projects plus ~US$5m/yr into an endowment, "more than US$450m" in total. [T17-T21]
- **Disbursement (RQ2), as of 31 May 2025:** the GLF operational account had received ~US$13.5m but had paid out US$2.4m (to the government surveillance project); US$784k in small grants was approved but not yet paid. [F06, F12, F13]
- **As of 22 May 2026:** GLF reports "more than USD 14 million committed". No cumulative disbursement figure has been published since May 2025. [F17]

## Tracker benchmark (derived, read this before charting)

`data/glf_expected_benchmark.csv` is **our assumption, not a published schedule**: grant money accruing evenly at US$12.05m/yr from Sept 2023. On that line, ~US$21.0m would have reached GLF projects' funding stream by 31 May 2025, against ~US$13.5m actually received in the operational account and US$2.4m paid out. The gap between "expected" and "received" may just mean the real schedule is back-loaded or paid in arrears, so do **not** call it a shortfall until Fig. 8 is transcribed.

## Known conflicts between sources (`status = conflicting`)

1. Debt bought back: US$1.628bn (Ministry of Finance) vs US$1.599bn (GLF).
2. ~~Loan rate vs coupon~~ Resolved 2026-12-14: both are true. Investors get 5.645% on the bond; Ecuador pays 6.975% on the loan (7.387% all-in with fees) per Pew's Feb 2025 brief. The gap funds the conservation payments.
3. Annual project funding: US$12.05m (DFC) vs ~US$13m (GLF) vs "over US$18m" (Ministry, probably incl. endowment).
4. Endowment by 2041: US$227m (DFC/Ministry) vs US$240m (GLF).
5. GLF board split: 5 ministers + 6 non-government (DFC, Pew) vs 4 public + 4 private Ecuadorian + 3 international (Ministry).
6. Endowment contributions to May 2025: US$21.9m (report text) vs US$12.1m (report figure, same page).

## Not yet in the dataset (next sources to pull)

- Bond offering circular: not publicly posted that we could find (Cbonds says a prospectus exists, no link). Coupon, maturity and payment frequency now come from Pew + Cbonds instead.
- Year-by-year conservation payment schedule: charted in Pew Feb 2025 brief, Fig. 8 (p.16), but not in a table. Needs hand transcription.
- Purchase price per bond series: only from a secondary source (Latindadd, citing an IDB fact sheet). The IDB fact sheet is blocked from our environment; Martin can download it from iadb.org (document id EZIDB0000577-1059354427-37).
- IMF Article IV / programme reviews (2024) for the official debt-stock and NPV treatment.
- GLF audited financial statements; compliance with the 70% / 20% observer coverage targets.

## Rebuild

```
python3 scripts/build_dataset.py
```

## Changelog

- 2026-12-14: v0.1 created. 29 deal terms, 18 GLF records, 9 sources.
- 2026-12-14: v0.2. Added Pew Feb 2025 brief, Cbonds, Latindadd (12 sources, 39 deal terms). Loan-rate vs coupon conflict resolved. Added derived tracker benchmark.
- 2026-12-14: Decision (Martin): the Tracker shows both committed and disbursed amounts, and scores progress on money actually disbursed. Reason: commitments are promises; disbursement is the outcome RQ2 asks about.
