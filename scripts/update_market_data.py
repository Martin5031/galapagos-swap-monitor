#!/usr/bin/env python3
"""
Monthly market-data refresh for the Overview chart.

Usage (from the site folder):
    python3 scripts/update_market_data.py

What it does, in plain English:
  Downloads daily J.P. Morgan EMBIG spreads for Ecuador, Colombia and the emerging-market
  and Latin America composites from the Banco Central de Reserva del Perú (BCRP), from
  1 January 2021 to today, and writes them to data/spreads_latest.json.

What it does NOT touch:
  data/spreads.json and data/results/* are the frozen inputs and outputs of the
  pre-registered event study (2021-2024 data, downloaded 2026-12-14). They never change
  automatically, so the published results always match the data they were estimated on.

A GitHub Action (.github/workflows/monthly-update.yml) runs this on the 1st of each month.
Only the Python standard library is used.
"""
import datetime as dt
import json
import sys
import time
import urllib.request
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
OUT = SITE / "data" / "spreads_latest.json"
START = "2021-01-01"
TODAY = dt.date.today()

SERIES = {  # BCRP code: (column, label BCRP uses in the series name)
    "PD43666XD": ("ECU", "Ecuador"),
    "PD43669XD": ("COL", "Colombia"),
    "PD43670XD": ("EMBIG_EM", "Economías emergentes"),
    "PD43662XD": ("EMBIG_LATAM", "America Latina"),
}
MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7, "Aug": 8,
          "Sep": 9, "Set": 9, "Oct": 10, "Nov": 11, "Dec": 12, "Ene": 1, "Abr": 4, "Ago": 8, "Dic": 12}
SOURCE_URL = "https://estadisticas.bcrp.gob.pe/estadisticas/series/diarias/tasas-de-interes-embig-variacion-en-pbs"


def fetch(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "galapagos-swap-monitor/1.0", "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read().decode("utf-8")
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def bcrp_date(s):  # e.g. "26.Apr.23"
    d, m, y = s.split(".")
    return dt.date(2000 + int(y), MONTHS[m], int(d))


def num(v):
    try:
        return round(float(v), 1)
    except (TypeError, ValueError):
        return None  # BCRP writes "n.d." for no data


def main():
    codes = "-".join(SERIES)
    url = f"https://estadisticas.bcrp.gob.pe/estadisticas/series/api/{codes}/json/{START}/{TODAY.isoformat()}/ing"
    text = fetch(url)
    # BCRP sometimes appends a server warning after the JSON; read only the JSON object.
    d, _ = json.JSONDecoder().raw_decode(text.lstrip())

    cols = []
    for s in d["config"]["series"]:
        match = [c for c, (_, label) in SERIES.items() if s["name"].endswith(f"EMBIG {label} (pbs)")]
        if len(match) != 1:
            sys.exit(f"Could not map BCRP series name: {s['name']}")
        cols.append(SERIES[match[0]][0])

    dates, series, prev = [], {c: [] for c in cols}, None
    for p in d["periods"]:
        vals = [num(v) for v in p["values"]]
        if all(v is None for v in vals) or vals == prev:  # holidays: no data or a carried-forward copy
            continue
        prev = vals
        dates.append(bcrp_date(p["name"]).isoformat())
        for c, v in zip(cols, vals):
            series[c].append(v)

    if len(dates) < 1000:
        sys.exit(f"Only {len(dates)} days returned; refusing to overwrite the existing file.")

    out = {
        "meta": {
            "dataset": "spreads_latest",
            "updated": TODAY.isoformat(),
            "first": dates[0],
            "last": dates[-1],
            "unit": "basis points over U.S. Treasuries",
            "source": "Banco Central de Reserva del Perú, daily EMBIG spreads based on J.P. Morgan (series "
                      + ", ".join(SERIES) + ")",
            "source_url": SOURCE_URL,
            "note": "Refreshed automatically each month for the Overview chart. Not used in the event study, "
                    "whose frozen inputs are in data/spreads.json.",
        },
        "dates": dates,
        "series": series,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {len(dates)} days, {dates[0]} to {dates[-1]}.")


if __name__ == "__main__":
    main()
