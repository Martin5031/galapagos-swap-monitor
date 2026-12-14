#!/usr/bin/env python3
"""Pre-registered event study: did the Galápagos swap change Ecuador's EMBI spread?
Implements plan v1.1 (pre-analysis plan; summarized on methodology.html).

Usage:
  python3 -I event_study.py DATA_DIR OUT_DIR mde    # stage 1: minimum detectable effect only (no event-window data used)
  python3 -I event_study.py DATA_DIR OUT_DIR full   # stage 2: H1, H2, pre-trend, robustness, H3 descriptive

Model (estimation window, trading days -130..-11 relative to 26 Apr 2023):
  dECU_t = a + b1*dEMBIG_EM_t + b2*dln(Brent_t) + b3*dUST10_t + e_t
Abnormal change = actual - predicted. CAC = sum of abnormal changes over a window.
Inference: (1) parametric SE = sd(e)*sqrt(L); (2) placebo p-value = share of all L-day windows
in 1 Mar 2022 .. 11 Apr 2023 whose |CAC| >= |actual CAC| (Gelbach, Helland & Klick 2013).
"""
import csv, datetime as dt, json, os, sys
import numpy as np

EVENT = "2023-04-26"
PLACEBO_START, PLACEBO_END = "2022-03-01", "2023-04-11"
TODAY = dt.date.today().isoformat()
SEED = 20261214  # fixed for robustness check 8


def load(data_dir):
    sp = [r for r in csv.DictReader(open(os.path.join(data_dir, "spreads_daily.csv")))
          if r["carried_forward"] == "0"]
    ctrl = {r["date"]: r for r in csv.DictReader(open(os.path.join(data_dir, "controls_daily.csv")))}
    dates = [r["date"] for r in sp]
    # controls: forward-fill the last available value (non-US holidays such as UK days for Brent)
    last = {}
    rows = []
    for r in sp:
        c = ctrl.get(r["date"], {})
        for k in ("brent_usd_bbl", "ust10_pct", "vix"):
            v = c.get(k)
            if v not in (None, ""):
                last[k] = float(v)
        rows.append({"date": r["date"], "ECU": float(r["ECU"]), "EM": float(r["EMBIG_EM"]),
                     "COL": float(r["COL"]), "LATAM": float(r["EMBIG_LATAM"]),
                     "brent": last.get("brent_usd_bbl"), "ust10": last.get("ust10_pct"), "vix": last.get("vix")})
    # daily changes (row t minus previous trading row)
    out = []
    for a, b in zip(rows, rows[1:]):
        if None in (a["brent"], b["brent"], a["ust10"], b["ust10"], a["vix"], b["vix"]):
            continue
        out.append({"date": b["date"], "dECU": b["ECU"] - a["ECU"], "dEM": b["EM"] - a["EM"],
                    "dlnBrent": np.log(b["brent"]) - np.log(a["brent"]),
                    "dUST": (b["ust10"] - a["ust10"]) * 100,  # in bp
                    "dVIX": b["vix"] - a["vix"], "ECU": b["ECU"]})
    return out, rows


def design(d, regs):
    return np.column_stack([np.ones(len(d))] + [np.array([r[k] for r in d]) for k in regs])


def fit(d, idx, regs):
    X = design([d[i] for i in idx], regs)
    y = np.array([d[i]["dECU"] for i in idx])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    dof = len(y) - X.shape[1]
    s = float(np.sqrt(resid @ resid / dof))
    cov = s ** 2 * np.linalg.inv(X.T @ X)
    return beta, s, cov, len(y)


def abnormal(d, idx, beta, regs):
    X = design([d[i] for i in idx], regs)
    y = np.array([d[i]["dECU"] for i in idx])
    return y - X @ beta


def placebo_cacs(d, beta, regs, L, start=PLACEBO_START, end=PLACEBO_END):
    idx = [i for i, r in enumerate(d) if start <= r["date"] <= end]
    ab = abnormal(d, idx, beta, regs)
    return np.array([ab[j:j + L].sum() for j in range(len(ab) - L + 1)])


def run(d, t0, regs, est=(-130, -11), exclude=None, windows=None):
    est_idx = [t0 + k for k in range(est[0], est[1] + 1)]
    if exclude:
        est_idx = [i for i in est_idx if not (exclude[0] <= d[i]["date"] <= exclude[1])]
    beta, s, cov, n = fit(d, est_idx, regs)
    res = {"n_estimation_days": n, "estimation_first": d[est_idx[0]]["date"],
           "estimation_last": d[est_idx[-1]]["date"], "residual_sd_bp": round(s, 2),
           "coefficients": {name: round(float(b), 4) for name, b in zip(["const"] + regs, beta)},
           "windows": {}}
    for name, (a, b) in (windows or {}).items():
        L = b - a + 1
        idx = [t0 + k for k in range(a, b + 1)]
        ab = abnormal(d, idx, beta, regs)
        cac = float(ab.sum())
        se = s * np.sqrt(L)
        pl = placebo_cacs(d, beta, regs, L)
        p = float(np.mean(np.abs(pl) >= abs(cac)))
        lo, hi = np.quantile(pl, [0.025, 0.975])
        res["windows"][name] = {
            "days": [a, b], "dates": [d[idx[0]]["date"], d[idx[-1]]["date"]], "length": L,
            "cac_bp": round(cac, 1),
            "parametric_se_bp": round(float(se), 1),
            "parametric_ci95_bp": [round(cac - 1.96 * se, 1), round(cac + 1.96 * se, 1)],
            "parametric_p": round(float(2 * (1 - _phi(abs(cac) / se))), 4),
            "placebo_p": round(p, 4),
            "placebo_n_windows": int(len(pl)),
            # interval from inverting the placebo test: CAC minus the placebo 97.5/2.5 percentiles
            "placebo_ci95_bp": [round(cac - float(hi), 1), round(cac - float(lo), 1)],
            "daily_abnormal_bp": [{"day": a + j, "date": d[idx[j]]["date"], "abnormal_bp": round(float(v), 1)}
                                  for j, v in enumerate(ab)],
        }
    return res


def _phi(x):
    from math import erf, sqrt
    return 0.5 * (1 + erf(x / sqrt(2)))


def mde(d, t0, regs):
    est_idx = [t0 + k for k in range(-130, -10)]
    beta, s, _, n = fit(d, est_idx, regs)
    out = {}
    for name, L in (("H1_0_to_2", 3), ("H2_0_to_9", 10), ("pretrend_-10_to_-1", 10)):
        pl = placebo_cacs(d, beta, regs, L)
        out[name] = {"length": L,
                     "mde_placebo_5pct_bp": round(float(np.quantile(np.abs(pl), 0.95)), 1),
                     "mde_parametric_5pct_bp": round(1.96 * s * np.sqrt(L), 1),
                     "mde_parametric_80pct_power_bp": round(2.80 * s * np.sqrt(L), 1)}
    return {"computed": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "note": "Computed from estimation-window and placebo-period data only (all before 12 Apr 2023).",
            "residual_sd_bp": round(s, 2), "n_estimation_days": n, "by_window": out}


def describe(rows):
    by = {}
    for r in rows:
        m = r["date"][:7]
        by.setdefault(m, []).append(r)
    out = []
    for m in sorted(by):
        g = by[m]
        out.append({"month": m, **{k: round(float(np.mean([x[k] for x in g])), 1) for k in ("ECU", "COL", "EM", "LATAM")},
                    "trading_days": len(g)})
    return out


def main(data_dir, out_dir, stage):
    os.makedirs(out_dir, exist_ok=True)
    d, rows = load(data_dir)
    t0 = [i for i, r in enumerate(d) if r["date"] == EVENT][0]
    base = ["dEM", "dlnBrent", "dUST"]
    if stage == "mde":
        m = mde(d, t0, base)
        json.dump(m, open(os.path.join(out_dir, "mde.json"), "w"), indent=1)
        print(json.dumps(m, indent=1))
        return
    W = {"pretrend": (-10, -1), "H1": (0, 2), "H2": (0, 9)}
    main_res = run(d, t0, base, windows=W)
    rob = {}
    t0_alt = [i for i, r in enumerate(d) if r["date"] == "2023-04-28"][0]
    rob["R1_day0_28Apr"] = run(d, t0_alt, base, windows={"H1": (0, 2), "H2": (0, 7)})
    rob["R2a_est60"] = run(d, t0, base, est=(-70, -11), windows=W)
    rob["R2b_est250"] = run(d, t0, base, est=(-260, -11), windows=W)
    rob["R3_EM_only"] = run(d, t0, ["dEM"], windows=W)
    rob["R4_add_VIX"] = run(d, t0, base + ["dVIX"], windows=W)
    rob["R5_excl_Mar2023"] = run(d, t0, base, exclude=("2023-03-10", "2023-03-31"), windows=W)
    # R8: 20 random non-event dates in 2022 (needs 130 prior trading days, so dates from mid-2022 on)
    rng = np.random.default_rng(SEED)
    cand = [i for i, r in enumerate(d) if "2022-01-01" <= r["date"] <= "2022-12-31" and i - 130 >= 0]
    picks = sorted(rng.choice(cand, size=20, replace=False).tolist())
    r8 = []
    for i in picks:
        rr = run(d, i, base, windows={"H1": (0, 2)})
        w = rr["windows"]["H1"]
        r8.append({"day0": d[i]["date"], "cac_bp": w["cac_bp"], "placebo_p": w["placebo_p"]})
    rob["R8_random_2022_dates"] = {"seed": SEED, "results": r8,
                                   "share_p_below_0.05": sum(x["placebo_p"] < 0.05 for x in r8) / len(r8)}
    for k, v in rob.items():
        if "windows" in v:
            for w in v["windows"].values():
                w.pop("daily_abnormal_bp", None)
    # wider daily path for charting: abnormal changes days -30..+30 using main model
    est_idx = [t0 + k for k in range(-130, -10)]
    beta, s, _, _ = fit(d, est_idx, base)
    idx = [t0 + k for k in range(-30, 31)]
    ab = abnormal(d, idx, beta, base)
    path, cum = [], 0.0
    for j, i in enumerate(idx):
        k = j - 30
        cum = cum + float(ab[j]) if k >= 0 else 0.0
        path.append({"day": k, "date": d[i]["date"], "ecu_spread_bp": round(d[i]["ECU"], 1),
                     "abnormal_bp": round(float(ab[j]), 1), "cac_from_day0_bp": round(cum, 1) if k >= 0 else None})
    res = {"main": main_res, "robustness": rob, "path_-30_to_+30": path,
           "h3_descriptive_monthly": describe(rows)}
    json.dump(res, open(os.path.join(out_dir, "event_study_full.json"), "w"), indent=1)
    for n, w in main_res["windows"].items():
        print(n, {k: w[k] for k in w if k != "daily_abnormal_bp"})
    print("coefs", main_res["coefficients"], "sd", main_res["residual_sd_bp"], "n", main_res["n_estimation_days"],
          main_res["estimation_first"], main_res["estimation_last"])
    for k, v in rob.items():
        if "windows" in v:
            print(k, {n: (w["cac_bp"], w["placebo_p"], w["parametric_ci95_bp"]) for n, w in v["windows"].items()})
        else:
            print(k, v["share_p_below_0.05"], [(x["day0"], x["cac_bp"], x["placebo_p"]) for x in v["results"]])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
