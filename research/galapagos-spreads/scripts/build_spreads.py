#!/usr/bin/env python3
"""Download free daily EMBI spreads (BCRP) and FRED controls; build clean CSV/JSON.

Usage:  python3 -I build_spreads.py OUT_DIR
Writes  OUT_DIR/raw/*  (untouched downloads)
        OUT_DIR/data/spreads_daily.csv|json, controls_daily.csv|json, coverage.csv|json
Only the Python standard library is used. Rerun to refresh; the download date is stamped in every file.
"""
import csv, datetime as dt, json, os, sys, urllib.request

START, END = "2021-01-01", "2024-12-31"
TODAY = dt.date.today().isoformat()

# BCRP daily series "Spread - EMBIG <country> (pbs)", page:
# https://estadisticas.bcrp.gob.pe/estadisticas/series/diarias/tasas-de-interes-embig-variacion-en-pbs
BCRP = {
    "PD43666XD": ("ECU", "Ecuador", "treated"),
    "PD43669XD": ("COL", "Colombia", "donor"),
    "PD43670XD": ("EMBIG_EM", "EMBIG emerging-markets composite", "benchmark"),
    "PD43662XD": ("EMBIG_LATAM", "EMBIG Latin America composite", "benchmark"),
    "PD43663XD": ("PER", "Peru", "not_in_pool"),
    "PD43665XD": ("BRA", "Brazil", "not_in_pool"),
    "PD43671XD": ("CHL", "Chile", "not_in_pool"),
    "PD43667XD": ("MEX", "Mexico", "not_in_pool"),
    "PD43664XD": ("ARG", "Argentina", "excluded"),
}
FRED = {
    "DCOILBRENTEU": ("brent_usd_bbl", "Brent crude spot price, US$ per barrel (source: US EIA via FRED)"),
    "DGS10": ("ust10_pct", "10-year US Treasury constant-maturity yield, percent"),
    "VIXCLS": ("vix", "CBOE Volatility Index, close"),
}
# Exact country labels BCRP uses in its series names
BCRP_LABEL = {"PD43666XD": "Ecuador", "PD43669XD": "Colombia", "PD43670XD": "Economías emergentes",
              "PD43662XD": "America Latina", "PD43663XD": "Perú", "PD43665XD": "Brasil",
              "PD43671XD": "Chile", "PD43667XD": "México", "PD43664XD": "Argentina"}
# Planned donors with no free daily EMBI series found on 2026-12-14
NOT_FOUND = {"PAN": "Panama", "BOL": "Bolivia", "AGO": "Angola", "NGA": "Nigeria",
             "EGY": "Egypt", "PAK": "Pakistan"}

MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7, "Aug": 8,
          "Sep": 9, "Set": 9, "Oct": 10, "Nov": 11, "Dec": 12, "Ene": 1, "Abr": 4, "Ago": 8, "Dic": 12}


def fetch(url, path, tries=4):
    import time
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "curl/8.5.0", "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
            with open(path, "wb") as f:
                f.write(body)
            return
        except Exception as e:  # network hiccups: wait and retry
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def bcrp_date(s):  # "26.Apr.23"
    d, m, y = s.split(".")
    return dt.date(2000 + int(y), MONTHS[m], int(d))


def to_float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None  # BCRP uses "n.d." for no data


def write_both(rows, fields, base, meta):
    with open(base + ".csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    with open(base + ".json", "w") as f:
        json.dump({"meta": meta, "rows": rows}, f, indent=1)


def main(out):
    raw, data = os.path.join(out, "raw"), os.path.join(out, "data")
    os.makedirs(raw, exist_ok=True)
    os.makedirs(data, exist_ok=True)

    # --- BCRP spreads ---
    codes = "-".join(BCRP)
    url = f"https://estadisticas.bcrp.gob.pe/estadisticas/series/api/{codes}/json/{START}/{END}/ing"
    rawp = os.path.join(raw, f"bcrp_embig_daily_{TODAY}.json")
    fetch(url, rawp)
    # BCRP sometimes appends a server warning after the JSON; read only the JSON object
    d, _ = json.JSONDecoder().raw_decode(open(rawp, encoding="utf-8").read().lstrip())
    names = [s["name"] for s in d["config"]["series"]]
    # BCRP returns series in its own order: map each by the country name in its label
    col_for = []
    for n in names:
        match = [c for c in BCRP if n.endswith(f"EMBIG {BCRP_LABEL[c]} (pbs)")]
        if len(match) != 1:
            sys.exit(f"Could not map BCRP series name: {n}")
        col_for.append(BCRP[match[0]][0])

    rows = []
    prev = {}
    for p in d["periods"]:
        day = bcrp_date(p["name"])
        r = {"date": day.isoformat()}
        for k, v in zip(col_for, p["values"]):
            r[k] = to_float(v)
        rows.append(r)
    keys = [BCRP[c][0] for c in BCRP]
    # flag days where every series repeats the previous value exactly (holiday carry-forward)
    for r in rows:
        same = all(r[k] is not None and r[k] == prev.get(k) for k in keys)
        r["carried_forward"] = 1 if same else 0
        prev = {k: r[k] for k in keys}
    fields = ["date"] + keys + ["carried_forward"]
    meta = {
        "title": "Daily JPMorgan EMBIG sovereign spreads, basis points",
        "source": "Banco Central de Reserva del Perú (BCRP), series " + ", ".join(BCRP),
        "source_url": "https://estadisticas.bcrp.gob.pe/estadisticas/series/diarias/tasas-de-interes-embig-variacion-en-pbs",
        "api_url": url,
        "downloaded": TODAY,
        "method_vintage": "JPMorgan post-September-2026 method (BCRP values for 1 and 21 Sep 2026 match the new-method figures reported by BCE)",
        "note": "carried_forward=1 marks days where all series repeat the prior day's value, typically a US market holiday.",
    }
    write_both(rows, fields, os.path.join(data, "spreads_daily"), meta)

    # --- FRED controls ---
    ctrl = {}
    for sid, (col, _) in FRED.items():
        u = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={START}&coed={END}"
        rp = os.path.join(raw, f"fred_{sid}_{TODAY}.csv")
        fetch(u, rp)
        for rec in csv.DictReader(open(rp)):
            ctrl.setdefault(rec["observation_date"], {})[col] = to_float(rec[sid])
    crow = [{"date": k, **{c: ctrl[k].get(c) for c, _ in FRED.values()}} for k in sorted(ctrl)]
    cmeta = {"title": "Daily market controls", "source": "FRED, Federal Reserve Bank of St. Louis",
             "series": {sid: desc for sid, (_, desc) in FRED.items()}, "downloaded": TODAY}
    write_both(crow, ["date"] + [c for c, _ in FRED.values()], os.path.join(data, "controls_daily"), cmeta)

    # --- coverage ---
    cov = []
    def stats(col, getter, rows_, start, end):
        sub = [r for r in rows_ if start <= r["date"] <= end]
        vals = [getter(r) for r in sub]
        ok = [v for v in vals if v is not None]
        return len(sub), len(ok), (sub[0]["date"] if sub else ""), (sub[-1]["date"] if sub else "")
    windows = {"full_2021_2024": (START, END), "plan_period_2022-03_2024-12": ("2022-03-01", END)}
    for code, (k, label, role) in BCRP.items():
        for wn, (a, b) in windows.items():
            n, ok, f, l = stats(k, lambda r: r[k], rows, a, b)
            cov.append({"series": k, "country": label, "role": role, "source": "BCRP " + code,
                        "window": wn, "days_listed": n, "days_with_value": ok,
                        "share_with_value": round(ok / n, 4) if n else 0,
                        "first": f, "last": l, "daily_free_source": "yes"})
    for sid, (k, desc) in FRED.items():
        for wn, (a, b) in windows.items():
            n, ok, f, l = stats(k, lambda r: r[k], crow, a, b)
            cov.append({"series": k, "country": "", "role": "control", "source": "FRED " + sid,
                        "window": wn, "days_listed": n, "days_with_value": ok,
                        "share_with_value": round(ok / n, 4) if n else 0,
                        "first": f, "last": l, "daily_free_source": "yes"})
    for k, label in NOT_FOUND.items():
        cov.append({"series": k, "country": label, "role": "donor", "source": "none found",
                    "window": "", "days_listed": 0, "days_with_value": 0, "share_with_value": 0,
                    "first": "", "last": "", "daily_free_source": "no"})
    write_both(cov, list(cov[0].keys()), os.path.join(data, "coverage"),
               {"title": "Coverage of free daily series", "checked": TODAY,
                "note": "BCRP publishes daily EMBIG spreads only for 8 Latin American countries and 2 composites."})
    print(f"spreads rows={len(rows)} controls rows={len(crow)}")
    for c in cov:
        if c["window"] != "full_2021_2024":
            print(c["series"], c["window"], c["days_with_value"], "/", c["days_listed"], c["first"], c["last"])


if __name__ == "__main__":
    main(sys.argv[1])
