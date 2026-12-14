"""Build the Galápagos swap dataset (CSV + JSON) from the hand-entered records below.

Run:  python3 scripts/build_dataset.py   (from the galapagos-swap-dataset folder)

Every record cites a source_id (see SOURCES) and a location inside that source.
Nothing here is computed or estimated unless status says "derived" or "inferred".
"""
import csv
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data"
ACCESSED = "2026-12-14"

SOURCES = [
    # source_id, title, publisher, type, published, url, tier
    ("S01", "Debt for Nature (press statement, 2 pp.)", "Ecuador Ministry of Economy and Finance, Investor Relations", "government", "2023-05-16",
     "https://ire.finanzas.gob.ec/content/2023/05/16.05.2023_Debt_for_Nature.pdf", "primary"),
    ("S02", "Financial Close Reached in Largest Debt Conversion for Marine Conservation to Protect the Galápagos", "U.S. International Development Finance Corporation (DFC)", "deal party press release", "2023-05-09",
     "https://www.dfc.gov/media/press-releases/financial-close-reached-largest-debt-conversion-marine-conservation-protect", "primary"),
    ("S03", "Ecuador completes world's largest debt-for-nature conversion with IDB and DFC support", "Inter-American Development Bank", "deal party press release", "2023-05 (exact day not checked)",
     "https://www.iadb.org/en/news/ecuador-completes-worlds-largest-debt-nature-conversion-idb-and-dfc-support", "primary"),
    ("S04", "UPDATE 2-Ecuador seals record debt-for-nature swap with Galapagos bond (Reuters, syndicated)", "Reuters via Kitco", "news", "2023-05-09",
     "https://www.kitco.com/news/off-the-wire/2023-05-09/update-2-ecuador-seals-record-debt-nature-swap-galapagos-bond", "secondary"),
    ("S05", "To Protect Galápagos, Ecuador Turns to Innovative Funding (brief)", "Pew Bertarelli Ocean Legacy (deal cooperating partner)", "deal party brief", "2023-09",
     "https://www.pew.org/-/media/assets/2023/09/to_protect_galapagos_ecuador_turns_to_innovative_funding.pdf", "primary"),
    ("S06", "Impact Report (reporting period May 2023 to May 2024)", "Galápagos Life Fund", "fund report", "2024-08",
     "https://galapagoslifefund.org.ec/wp-content/uploads/2024/08/annual_IMP-6-light.pdf", "primary"),
    ("S07", "Annual Impact and Project Report (reporting period 1 Jun 2024 to 31 May 2025)", "Galápagos Life Fund", "fund report", "2025-12",
     "https://galapagoslifefund.org.ec/wp-content/uploads/2025/12/impact-report-dec-2025-english.pdf", "primary"),
    ("S08", "GLF awards $3M for education and sustainable fishing in Galápagos", "Galápagos Life Fund", "fund news post", "2025-09-12",
     "https://galapagoslifefund.org.ec/galapagos-life-fund-awarded-3-million-in-medium-and-large-grants-for-environmental-education-and-sustainable-fishing-projects/", "primary"),
    ("S09", "Galápagos Life Fund Marks Its Third Anniversary with More Than USD 14 Million Committed", "Galápagos Life Fund", "fund news post", "2026-05-22",
     "https://galapagoslifefund.org.ec/galapagos-life-fund-marks-its-third-anniversary-with-more-than-usd-14-million-committed-to-marine-conservation-and-community-initiatives/", "primary"),
    ("S10", "Innovative Financing Tool Helps Protect Galápagos Islands (brief, Feb 2025)", "Pew Bertarelli Ocean Legacy (deal cooperating partner)", "deal party brief", "2025-02",
     "https://www.pew-bertarelli-ocean-legacy.org/-/media/assets/extranets/pbol/galapagos_brief_v7.pdf", "primary"),
    ("S11", "GPS Blue Financing 5.645% 9nov2041 USD (bond data page)", "Cbonds", "market data", "accessed 2026-12-14",
     "https://cbonds.com/bonds/1462488/", "secondary"),
    ("S12", "Galapagos deal: an ignominious legacy", "Latindadd (civil-society debt network; critical of the deal)", "advocacy analysis", "2023-05-25",
     "https://latindadd.org/arquitectura-financiera/galapagos-deal-an-ignominious-legacy/", "secondary"),
]

# deal_terms: term_id, category, item, value, unit, as_of, source_id, location, quote, status, note
DEAL_TERMS = [
    ("T01", "debt_operation", "Face value of Ecuador global bonds tendered (total)", 1628759237, "USD", "2023-05-16", "S01", "p.1, tender table",
     "1,628 million in global bonds that were bought by GPS Blue Financial Designated Activity Company", "conflicting",
     "GLF reports (S06 p.13, S07 pp.14-15) say US$1.599 billion repurchased. Reason for the ~US$29.8m gap unknown. Verify in tender-results notice or offering circular."),
    ("T02", "debt_operation", "Face value tendered, 2030 notes", 202337921, "USD", "2023-05-16", "S01", "p.1, tender table",
     "2030 Notes: 202,337,921", "needs_verification", "Column headers are garbled in the PDF text; column mapping inferred from row/column totals. Note says 2030 PDI bonds were excluded."),
    ("T03", "debt_operation", "Face value tendered, 2035 notes", 1006228531, "USD", "2023-05-16", "S01", "p.1, tender table",
     "2035 Notes: 1,006,228,531", "needs_verification", "Same column-mapping caveat as T02."),
    ("T04", "debt_operation", "Face value tendered, 2040 notes", 420192785, "USD", "2023-05-16", "S01", "p.1, tender table",
     "2040 Notes: 420,192,785", "needs_verification", "Same column-mapping caveat as T02."),
    ("T05", "debt_operation", "Debt repurchased (as reported by GLF)", 1599000000, "USD", "2024-05-31", "S06", "p.13",
     "Ecuador repurchased US$ 1.599 billion of its existing debt at a 59% discount", "conflicting", "See T01."),
    ("T06", "debt_operation", "Average discount on repurchase", 59, "percent", "2024-05-31", "S06", "p.13",
     "at a 59% discount", "reported", "Reuters (S04) says 'near 60% discount'. Purchase price per bond series not yet found."),
    ("T07", "debt_operation", "Reduction in external debt stock", 972000000, "USD", "2023-05-16", "S01", "p.1",
     "a reduction of US$972 million in the stock of our external debt", "reported", "Equals 1,628m minus 656m; i.e. face value retired minus new loan."),
    ("T08", "new_financing", "New 'blue' loan to Ecuador", 656000000, "USD", "2023-05-16", "S01", "p.1",
     "US$656 million", "confirmed", "Same amount in S02, S03, S05. Funded by the Galápagos Marine Bond issued by GPS Blue Financing DAC."),
    ("T09", "new_financing", "Interest rate on loan to Ecuador", 6.975, "percent", "2023-05-16", "S01", "p.1",
     "an interest rate of 6.975%", "confirmed", "Also S10 p.5 ('Interest rate: 6.975% per year'). Higher than bond coupon (T10); the spread funds conservation payments. All-in cost incl. fees is 7.387% (T30). S12 claims an 11.04% loan rate; no primary source supports that, so not used."),
    ("T10", "new_financing", "Coupon on Galápagos Marine Bond (investor side)", 5.645, "percent", "2023-05-09", "S04", "article body",
     "a 5.645% 'coupon' or interest rate", "confirmed", "Also S10 p.6 ('fixed interest rate of 5.645%') and S11. Offering circular itself not publicly found."),
    ("T11", "new_financing", "Loan tenor / final maturity", 18.5, "years", "2023-05-16", "S01", "p.1",
     "a tenor of 18.5 years, maturing in November 2041", "confirmed", "Final maturity November 2041."),
    ("T12", "new_financing", "Grace period on principal", 7, "years", "2023-05-16", "S01", "p.1",
     "a 7-year grace period", "reported", "Single source."),
    ("T13", "credit_enhancement", "DFC political risk insurance", 656000000, "USD", "2023-05-09", "S02", "body",
     "DFC is providing $656 million in political risk insurance for the Loan", "confirmed", "Also in S01, S03."),
    ("T14", "credit_enhancement", "IDB guarantee", 85000000, "USD", "2023-05-09", "S02", "body",
     "IDB is providing an $85 million guarantee", "confirmed", "Also in S01, S03, S04."),
    ("T15", "credit_enhancement", "Private reinsurance of DFC cover", 50, "percent (more than)", "2023-05-09", "S02", "body",
     "A group of 11 private insurers is providing more than fifty percent reinsurance", "reported", "Value is a floor ('more than 50%')."),
    ("T16", "fiscal_effect", "Lifetime debt service savings to Ecuador", 1126000000, "USD (more than)", "2023-05-09", "S02", "body",
     "more than $1.126 billion lifetime savings through reduced debt service costs", "reported", "Also S03. Nominal, undiscounted; not a present-value figure. Our own NPV estimate is future work."),
    ("T17", "conservation_commitment", "Conservation funding from swap over loan life", 323000000, "USD (estimated)", "2023-05-09", "S02", "body",
     "an estimated $323 million for marine conservation in the Galápagos Islands over the next 18.5 years", "conflicting",
     "S01 p.2 says 'over $18 million ... annually for 18.5 years (over 324 million)'. S06 p.11 says US$323m. Small gap, possibly rounding."),
    ("T18", "conservation_commitment", "Annual new conservation spending (to projects)", 12050000, "USD per year (approx.)", "2023-05-09", "S02", "body",
     "approximately $12.05 million of new funding annually", "conflicting", "GLF (S06 p.11) says ~US$13m per year; S10 p.4 says US$12.1m average. S01's 'over $18 million' is the total incl. endowment (see T39)."),
    ("T19", "conservation_commitment", "Annual endowment contribution (average)", 5410000, "USD per year (approx.)", "2023-05-09", "S02", "body",
     "around $5.41 million annually, on average, to capitalize an endowment", "reported", "GLF (S06 p.11) says 'an average of US$ 5 million per year'."),
    ("T20", "conservation_commitment", "Projected endowment value by 2041", 227000000, "USD (projection)", "2023-05-09", "S02", "body",
     "estimated to grow to more than $227 million by 2041", "conflicting", "GLF (S06 p.13; S07 pp.14-15) projects US$240m. Projection, not a commitment."),
    ("T21", "conservation_commitment", "Total conservation resources generated", 450000000, "USD (more than)", "2023-05-09", "S02", "body",
     "the debt conversion and endowment will generate more than $450 million", "conflicting", "GLF (S06 p.11) says US$463m total investment."),
    ("T22", "conservation_commitment", "Annual conservation funding start date", None, "date", "2023-09", "S05", "body",
     "Annual conservation funding begins in September 2023", "reported", "Payment frequency (annual vs semiannual) not yet sourced."),
    ("T23", "governance", "Galápagos Life Fund board size and composition", 11, "members", "2023-05-09", "S02", "body",
     "11-member board of directors that includes five Ecuadorian government ministers and six non-government representatives", "conflicting",
     "S01 p.2 says 8 Ecuadorean members (4 private, 4 public) plus 3 international. Same total (11), different split. Check GLF statutes."),
    ("T24", "policy_commitment", "Onboard observers on industrial purse-seine vessels", 70, "percent of vessels (at least)", "2023-09", "S05", "body",
     "On at least 70% of purse-seine vessels by the end of 2024", "reported", "Deadline end-2024. Compliance not yet tracked."),
    ("T25", "policy_commitment", "Onboard observers on longline vessels", 20, "percent of vessels (at least)", "2023-09", "S05", "body",
     "at least 20% of longline vessels by the end of 2025", "reported", "Deadline end-2025. Compliance not yet tracked."),
    ("T26", "policy_commitment", "Electronic monitoring on industrial purse-seine and longline vessels", None, "text", "2023-09", "S05", "body",
     "Electronic monitoring required on industrial purse-seine and longline vessels", "reported", "No deadline found."),
    ("T27", "policy_commitment", "Hermandad Marine Reserve area (incl. 30,000 km2 no-take)", 60000, "km2", "2023-09", "S05", "body",
     "conserves 60,000 sq km, including a 30,000 sq km fully protected area in the Hermandad Marine Reserve", "confirmed", "Same 60,000 km2 in S03. Created by 2022 decree, i.e. before the swap."),
    ("T28", "parties", "Announcement / financial close date", None, "date", "2023-05-09", "S02", "press release date",
     "Financial Close Reached ... (dated May 9, 2023)", "reported", "S01 statement refers to May 11, 2023. Exact settlement date to verify."),
    ("T29", "parties", "Bond issuer SPV", None, "text", "2023-05-16", "S01", "p.1",
     "GPS Blue Financial Designated Activity Company", "needs_verification", "Commonly called 'GPS Blue Financing DAC' (Irish SPV). Arranger: Credit Suisse (S03). Confirm exact legal name in offering circular."),
    ("T30", "new_financing", "All-in financing cost to Ecuador", 7.387, "percent per year", "2025-02", "S10", "p.5, Galápagos Marine Loan box",
     "All-in financing cost: 7.387% per year (including all upfront payments, guarantee, and management fees)", "reported", "Single source, but a deal party."),
    ("T31", "new_financing", "Loan principal repayment start", 2031, "year", "2025-02", "S10", "p.6",
     "an 18-year fixed rate amortizing loan with principal repayment beginning in 2031", "reported", "Consistent with 7-year grace (T12). Exact amortisation amounts not public."),
    ("T32", "new_financing", "Galápagos Marine Bond amount outstanding", 656022000, "USD", "2026-12-14", "S11", "Placement / outstanding fields",
     "656,022,000 USD", "needs_verification", "Final maturity 9 Nov 2041 per S11. Secondary data vendor."),
    ("T33", "new_financing", "Bond coupon frequency", 4, "payments per year", "2026-12-14", "S11", "summary text",
     "paid 4 times a year", "needs_verification", "Vendor field partly masked. Consistent with quarterly flows in S10 p.16 and S12."),
    ("T34", "conservation_commitment", "GLF grant distribution frequency", 4, "payments per year", "2025-02", "S10", "p.16",
     "Quarterly grant distributions from the GLF consist of two streams of funding", "reported", "Year-by-year amounts are in S10 Fig. 8 but not machine-readable; to transcribe by hand."),
    ("T35", "debt_operation", "Purchase price, 2030 notes", 53.25, "cents per USD face", "2023-05-25", "S12", "body, citing IDB fact sheet and Bloomberg",
     "US$202 million of a 2030 note at 53.25 cents", "needs_verification", "Secondary, advocacy source. Primary (IDB fact sheet 05092023) was not reachable from our environment."),
    ("T36", "debt_operation", "Purchase price, 2035 notes", 38.5, "cents per USD face", "2023-05-25", "S12", "body",
     "US$1 billion face of the 2035 bond at 38.5 cents on the dollar", "needs_verification", "As T35."),
    ("T37", "debt_operation", "Purchase price, 2040 notes", 35.5, "cents per USD face", "2023-05-25", "S12", "body",
     "US$420 million of a 2040 bond at 35.5 cents", "needs_verification", "As T35. Our calculation: weighted by T02-T04 face values these give ~39.6 cents (~60% discount), close to T06's 59% and Reuters' 'near 60%'."),
    ("T38", "credit_enhancement", "IDB guarantee coverage", 6, "quarterly coupons", "2023-05-25", "S12", "body",
     "The IDB provides an US$85 million guarantee covering the first six quarterly interest coupons", "needs_verification", "Secondary source only."),
    ("T39", "conservation_commitment", "Ecuador's total annual conservation payments (grants + endowment)", 18000000, "USD per year (about)", "2025-02", "S10", "p.5",
     "Ecuador's conservation payments: about $18 million per year", "reported", "Explains S01's 'over $18 million annually': ~12.1m grants + ~5.4m endowment."),
]

# glf_funding: record_id, flow_type, item, amount_usd, period_start, as_of, source_id, location, quote, status, note
GLF_FUNDING = [
    ("F01", "received_operational", "Funds made available for conservation activities", 4400000, "2023-05", "2024-05-31", "S06", "p.26",
     "approximately US$ 4.4 million in funding to be made available for conservation activities", "reported", "Approximate."),
    ("F02", "received_endowment", "Endowment capitalisation received", 13200000, "2023-05", "2024-05-31", "S06", "p.26",
     "an additional approximately US$13.2 million to capitalize the endowment", "reported", "Approximate."),
    ("F03", "endowment_value", "Endowment market value at full investment", 9970568, None, "2024-02-12", "S06", "p.27, Fig. 3",
     "$9.970.568 (12 February 2024)", "reported", ""),
    ("F04", "endowment_value", "Endowment market value", 13568579, None, "2024-05-31", "S06", "p.27, Fig. 3",
     "$13.568.579 (31 May 2024)", "reported", ""),
    ("F05", "disbursed_grants", "Grants disbursed in first reporting period", 0, "2023-05", "2024-05-31", "S06", "p.18",
     "During this Reporting Period, the GLF has not issued any calls for proposals", "inferred", "Zero is our inference from 'no calls issued'; report gives no disbursement figure."),
    ("F06", "received_operational", "Cumulative contributions to operational account (incl. interest)", 13546279.17, "2023-05", "2025-05-31", "S07", "p.45",
     "USD 13,546,279.17", "reported", "Includes USD 388,279.17 interest."),
    ("F07", "received_endowment", "Cumulative contributions to endowment", 21933000, "2023-05", "2025-05-31", "S07", "p.43 (text)",
     "approximately US$21,933,000 million [sic]", "conflicting", "Fig. 3 on same page shows $12,061,125. Text unit typo ('million'). Ask GLF which is right."),
    ("F08", "endowment_value", "Endowment value, net of expenses", 23641501, None, "2025-05-31", "S07", "p.43",
     "USD 23,641,501 (net of expenses)", "reported", "Report states cumulative net return 7.47% / USD 1,637,470, which does not reconcile exactly with F07."),
    ("F09", "available_balance", "Operational account available balance", 4458170.21, None, "2025-05-31", "S07", "p.45",
     "USD 4,458,170.21", "reported", ""),
    ("F10", "committed", "Government control & surveillance project, 3-year total", 18000000, "2025", "2025-05-31", "S07", "p.23",
     "Total amount for 3 years: USD 18 million", "reported", "Partners: Navy and Galápagos National Park Directorate."),
    ("F11", "committed", "Government project, Year 1 approved", 6000000, "2025", "2025-05-31", "S07", "p.27",
     "Amount approved for Year 1: USD 6 million", "reported", "Co-funding USD 1,639,053 (Navy 984,231; GNPD 654,822)."),
    ("F12", "disbursed_government", "Disbursed to government project", 2400000, "2025", "2025-05-31", "S07", "p.27; p.45",
     "To date, the GLF has disbursed USD 2,400,000 of the total project cost", "reported", "'To date' assumed = 31 May 2025 (report's financial as-of date)."),
    ("F13", "committed", "Small grants approved (10, environmental education)", 784000, "2025-05", "2025-05-31", "S07", "p.31; p.45",
     "USD 784,000 granted for small grants, to be disbursed in the coming months", "reported", "Grant listing sums to ~784,858 but lists one grant twice. Not yet disbursed at as-of date."),
    ("F14", "committed", "Medium and large grants awarded (8)", 3000000, "2025-09", "2025-09-12", "S08", "body",
     "a total of 8 grants amounting to $3 million", "reported", "Post says board met 'Tuesday, September 16' but is dated Sept 12; date discrepancy."),
    ("F15", "committed", "Total 2025 community grant allocation", 3800000, "2025", "2025-09-12", "S08", "body",
     "$3.8 million", "reported", "Small + medium + large grants."),
    ("F16", "committed", "Government project, 2026-2027 phase", 10800000, "2026", "2026-05-22", "S09", "body",
     "approximately USD 10.8 million", "reported", ""),
    ("F17", "committed", "Total committed since inception", 14000000, "2023-05", "2026-05-22", "S09", "title/body",
     "More Than USD 14 Million Committed", "reported", "Floor ('more than'). No cumulative disbursement figure given."),
    ("F18", "pipeline", "Second call shortlist, potential funding", 4000000, "2026", "2026-05-22", "S09", "body",
     "more than USD 4 million in potential funding", "reported", "Not yet committed."),
]

DEAL_COLS = ["term_id", "category", "item", "value", "unit", "as_of_date", "source_id", "source_location", "source_quote", "status", "notes"]
GLF_COLS = ["record_id", "flow_type", "item", "amount_usd", "period_start", "as_of_date", "source_id", "source_location", "source_quote", "status", "notes"]
SRC_COLS = ["source_id", "title", "publisher", "source_type", "published", "url", "tier", "accessed"]


def write(name, cols, rows):
    recs = [dict(zip(cols, r)) for r in rows]
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in recs:
            w.writerow({k: ("" if v is None else v) for k, v in r.items()})
    with open(OUT / f"{name}.json", "w", encoding="utf-8") as f:
        json.dump({"dataset": name, "version": "0.1", "built": ACCESSED, "records": recs}, f, ensure_ascii=False, indent=2)


# Derived benchmark for the Tracker. ASSUMPTION, not a published schedule:
# grant funding accrues evenly at T18's US$12.05m/yr from the start date in T22 (Sept 2023).
# The real year-by-year schedule (S10 Fig. 8) is not yet transcribed.
from datetime import date
BENCH_START = date(2023, 9, 1)
BENCH_RATE = 12_050_000
BENCH_DATES = [date(2024, 5, 31), date(2025, 5, 31), date(2026, 5, 22)]  # dates we have GLF actuals for
BENCH_COLS = ["as_of_date", "years_elapsed", "expected_cumulative_grant_funding_usd", "method", "inputs", "status"]


def bench_rows():
    out = []
    for d in BENCH_DATES:
        yrs = (d - BENCH_START).days / 365.25
        out.append((d.isoformat(), round(yrs, 3), round(BENCH_RATE * yrs),
                    "linear accrual: 12.05m USD/yr x years since 2023-09-01", "T18, T22", "derived"))
    return out


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    write("galapagos_deal_terms", DEAL_COLS, DEAL_TERMS)
    write("galapagos_glf_funding", GLF_COLS, GLF_FUNDING)
    write("sources", SRC_COLS, [s + (ACCESSED,) for s in SOURCES])
    write("glf_expected_benchmark", BENCH_COLS, bench_rows())
    ids = {s[0] for s in SOURCES}
    bad = [r[0] for r in DEAL_TERMS + GLF_FUNDING if r[6] not in ids]
    assert not bad, f"unknown source ids: {bad}"
    print(f"{len(DEAL_TERMS)} deal terms, {len(GLF_FUNDING)} GLF records, {len(SOURCES)} sources")
