"""
Build the website's /data files from the project's research datasets.

Usage (from the site folder):
    python3 scripts/build_site_data.py <path to galapagos-swap-dataset> <path to galapagos-spreads>

  Event-study results are read from <galapagos-spreads>/results/ when that folder exists.

What it does, in plain English:
  1. Copies the sourced Galápagos deal terms, Galápagos Life Fund (GLF) flows and
     source list into data/ unchanged (same ids, same status labels).
  2. Fills the Ecuador record in data/swaps.json from specific deal terms (T01, T08, ...),
     keeping the source, as-of date and status of each one. Other swaps stay blank.
  3. Converts the daily spread and control series into compact JSON for charts.
  4. Writes CSV copies of everything to data/csv/.
Nothing is estimated or filled in: a value missing in the research data stays missing here.
"""
import csv
import json
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
DATA = SITE / "data"
CSV_DIR = DATA / "csv"


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(name, obj):
    with open(DATA / name, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def write_csv(name, rows, fields):
    with open(CSV_DIR / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main(dataset_dir, spreads_dir):
    dataset_dir, spreads_dir = Path(dataset_dir), Path(spreads_dir)
    CSV_DIR.mkdir(parents=True, exist_ok=True)

    # ---------- 1. Deal terms, GLF flows, sources (copied as is) ----------
    terms = load(dataset_dir / "data/galapagos_deal_terms.json")
    flows = load(dataset_dir / "data/galapagos_glf_funding.json")
    sources = load(dataset_dir / "data/sources.json")
    save("galapagos_deal_terms.json", terms)
    save("glf_funding.json", flows)
    save("sources.json", sources)
    bench_path = dataset_dir / "data/glf_expected_benchmark.json"
    if bench_path.exists():
        bench = load(bench_path)
        save("glf_expected_benchmark.json", bench)
        write_csv("glf_expected_benchmark.csv", bench["records"], list(bench["records"][0].keys()))
    for name, obj in [("galapagos_deal_terms.csv", terms), ("glf_funding.csv", flows), ("sources.csv", sources)]:
        recs = obj["records"]
        write_csv(name, recs, list(recs[0].keys()))

    T = {r["term_id"]: r for r in terms["records"]}
    S = {r["source_id"]: r for r in sources["records"]}

    def fact(term_id, value=None, unit=None, scale=1.0):
        """Turn a deal-term row into the site's fact object."""
        r = T[term_id]
        v = value if value is not None else r["value"]
        if isinstance(v, (int, float)) and scale != 1.0:
            v = round(v / scale, 1)
        src = S.get(r["source_id"], {})
        return {
            "value": v,
            "unit": unit or r["unit"],
            "source": f'{src.get("publisher", r["source_id"])}, "{src.get("title", "")}", {r["source_location"]} [{r["source_id"]}]',
            "source_url": src.get("url"),
            "as_of": r["as_of_date"],
            "status": r["status"],
            "verified": r["status"] == "confirmed",
            "term_ids": [term_id],
            "note": r["notes"] or None,
        }

    # ---------- 2. Fill the Ecuador record ----------
    swaps = load(DATA / "swaps.json")
    ecu = next(s for s in swaps["swaps"] if s["id"] == "ecuador-galapagos-2023")
    ecu["year_announced"] = fact("T28", value=2023, unit="year")
    ecu["year_announced"]["note"] = "Financial close announced 9 May 2023 (DFC press release)."
    ecu["closing_date"] = fact("T28", value="2023-05-09", unit="text")
    ecu["debt_retired_face_value"] = fact("T01", unit="USD millions", scale=1e6)
    ecu["debt_purchase_price"] = fact("T06", unit="percent discount (average)")
    ecu["new_debt_issued"] = fact("T08", unit="USD millions", scale=1e6)
    ecu["conservation_commitment_total"] = fact("T21", unit="USD millions (more than)", scale=1e6)
    ecu["commitment_period"] = fact("T11", unit="years")
    ce = fact("T13")
    ce["value"] = "DFC political risk insurance (US$656m) and IDB guarantee (US$85m)"
    ce["unit"] = "text"
    ce["term_ids"] = ["T13", "T14"]
    ce["note"] = "Both amounts confirmed in two or more sources (T13, T14)."
    ecu["credit_enhancement"] = ce
    if "T30" in T:
        ecu["loan_cost"] = fact("T09")
        ecu["loan_cost_all_in"] = fact("T30")
        ecu["bond_coupon"] = fact("T10")
    ecu["conservation_vehicle"]["source"] = "Galápagos Life Fund impact reports [S06, S07]"
    ecu["conservation_vehicle"]["as_of"] = "2025-12"
    ecu["conservation_vehicle"]["status"] = "confirmed"
    ecu["conservation_vehicle"]["verified"] = True
    ecu["conservation_vehicle"]["note"] = None
    ecu["sources_to_check"] = [
        "Bond offering circular (Euronext Dublin): coupon, amortisation and conservation-payment schedule",
        "Tender results notice: purchase price per bond series",
        "IMF Article IV and programme reviews (2024): official debt-stock treatment",
        "GLF audited financial statements",
    ]
    swaps["meta"]["status"] = "partial"
    swaps["meta"]["as_of"] = terms["built"]
    swaps["meta"]["warning"] = (
        "Ecuador (Galápagos) terms are sourced from the Galápagos swap dataset v" + terms["version"]
        + ". The other four deals are not yet sourced; their years and labels are unverified."
    )
    save("swaps.json", swaps)

    fields = ["year_announced", "closing_date", "debt_retired_face_value", "debt_purchase_price", "new_debt_issued",
              "conservation_commitment_total", "commitment_period", "credit_enhancement",
              "conservation_vehicle", "target_ecosystem"]
    flat = []
    for s in swaps["swaps"]:
        row = {k: s[k] for k in ["id", "country", "iso3", "deal_name", "is_primary_case"]}
        for k in fields:
            for part in ["value", "unit", "source", "as_of", "status", "verified"]:
                row[f"{k}_{part}"] = s[k].get(part)
        flat.append(row)
    write_csv("swaps.csv", flat, list(flat[0].keys()))

    # ---------- 3. Spreads and controls ----------
    sp = load(spreads_dir / "data/spreads_daily.json")
    ctl = load(spreads_dir / "data/controls_daily.json")
    sp_rows = sp["rows"]
    ctl_rows = ctl["rows"]
    series = ["ECU", "COL", "EMBIG_EM", "EMBIG_LATAM", "PER", "BRA", "CHL", "MEX", "ARG"]

    def num(x, nd=1):
        if x in (None, ""):
            return None
        return round(float(x), nd)

    spreads = {
        "meta": {
            "dataset": "spreads",
            "status": "live",
            "as_of": "2026-12-14",
            "unit": "basis points over U.S. Treasuries",
            "source": "Banco Central de Reserva del Perú (BCRP), daily EMBIG spreads based on J.P. Morgan EMBI Global",
            "source_url": "https://estadisticas.bcrp.gob.pe/estadisticas/series/diarias/tasas-de-interes-embig-variacion-en-pbs",
            "series_ids": {"ECU": "PD43666XD", "COL": "PD43669XD", "EMBIG_EM": "PD43670XD", "EMBIG_LATAM": "PD43662XD",
                           "PER": "PD43663XD", "BRA": "PD43665XD", "CHL": "PD43671XD", "MEX": "PD43667XD", "ARG": "PD43664XD"},
            "method_vintage": "J.P. Morgan post-September-2026 method (BCRP values match new-method figures). Whether 2021-2024 history was fully recalculated is not stated by BCRP.",
            "note": "Rows flagged carried_forward=1 repeat the prior day (usually a U.S. holiday) and are dropped here.",
        },
        "dates": [],
        "series": {k: [] for k in series},
    }
    for r in sp_rows:
        if str(r.get("carried_forward")) == "1":
            continue
        spreads["dates"].append(r["date"])
        for k in series:
            spreads["series"][k].append(num(r.get(k)))
    save("spreads.json", spreads)
    write_csv("spreads.csv", [r for r in sp_rows], ["date"] + series + ["carried_forward"])

    controls = {
        "meta": {
            "dataset": "controls",
            "as_of": "2026-12-14",
            "source": "FRED, Federal Reserve Bank of St. Louis: DCOILBRENTEU (Brent, US$/bbl), DGS10 (10-year Treasury, %), VIXCLS (VIX)",
            "source_url": "https://fred.stlouisfed.org/",
        },
        "dates": [r["date"] for r in ctl_rows],
        "series": {k: [num(r.get(k), 2) for r in ctl_rows] for k in ["brent_usd_bbl", "ust10_pct", "vix"]},
    }
    save("controls.json", controls)
    write_csv("controls.csv", ctl_rows, ["date", "brent_usd_bbl", "ust10_pct", "vix"])
    # ---------- 3b. Tracker snapshots (RQ2) ----------
    # Three dates where a GLF report or the benchmark gives a figure. Every number is a
    # specific record (F##) or an explicit sum of records; nothing is interpolated.
    F = {r["record_id"]: r for r in flows["records"]}
    B = {r["as_of_date"]: r for r in load(bench_path)["records"]} if bench_path.exists() else {}

    def amt(rid):
        return F[rid]["amount_usd"] if rid in F else None

    snapshots = [
        {"as_of": "2024-05-31",
         "expected_usd": B.get("2024-05-31", {}).get("expected_cumulative_grant_funding_usd"),
         "committed_usd": None, "committed_note": "No commitment figure reported; no calls for proposals had been issued (F05).",
         "disbursed_usd": amt("F05"), "disbursed_note": "Zero inferred from 'no calls for proposals issued' (F05, status: inferred).",
         "received_usd": amt("F01"), "sources": "S06 (GLF Impact Report 2023-24)"},
        {"as_of": "2025-05-31",
         "expected_usd": B.get("2025-05-31", {}).get("expected_cumulative_grant_funding_usd"),
         "committed_usd": (amt("F11") or 0) + (amt("F13") or 0),
         "committed_note": "Author's sum: government project Year 1 approved (F11) + small grants approved (F13).",
         "disbursed_usd": amt("F12"), "disbursed_note": "Paid to the government surveillance project (F12). Small grants not yet paid.",
         "received_usd": amt("F06"), "sources": "S07 (GLF Annual Impact and Project Report 2024-25)"},
        {"as_of": "2026-05-22",
         "expected_usd": B.get("2026-05-22", {}).get("expected_cumulative_grant_funding_usd"),
         "committed_usd": amt("F17"), "committed_note": "'More than USD 14 million committed' since inception (F17); a floor.",
         "disbursed_usd": None, "disbursed_note": "No cumulative disbursement figure published since May 2025.",
         "received_usd": None, "sources": "S09 (GLF third-anniversary post)"},
    ]
    save("tracker.json", {
        "meta": {"as_of": terms["built"],
                 "expected_method": "ESTIMATE, not an official schedule: US$12.05m per year (T18) accrued evenly from 1 Sep 2023 (T22). No official disbursement schedule is published.",
                 "progress_rule": "Progress is scored on money disbursed (decision by the author, 2026-12-14)."},
        "snapshots": snapshots})
    write_csv("tracker.csv", snapshots, list(snapshots[0].keys()))

    # ---------- 4. Event-study results (copied as is) ----------
    results_dir = spreads_dir / "results"
    if results_dir.exists():
        (DATA / "results").mkdir(exist_ok=True)
        for name in ["event_study.json", "event_path.json", "h3_monthly.json", "mde.json"]:
            if (results_dir / name).exists():
                obj = load(results_dir / name)
                if isinstance(obj, dict) and "meta" in obj:
                    obj["meta"].pop("plan_url", None)  # the plan is a private document
                with open(DATA / "results" / name, "w", encoding="utf-8") as fh:
                    json.dump(obj, fh, ensure_ascii=False, indent=2)

    print(f"Built: {len(terms['records'])} terms, {len(flows['records'])} GLF records, "
          f"{len(sources['records'])} sources, {len(spreads['dates'])} spread days.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
