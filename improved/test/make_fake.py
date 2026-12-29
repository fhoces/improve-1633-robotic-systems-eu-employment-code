"""Made-up EMS-like firm files, shaped as the report describes the EMS 2009 sample (Table 1-1 country sizes, at least
20 employees, NACE Rev. 1.1 divisions 15 to 37, item nonresponse heaviest on inputs) plus three survey countries that
the study leaves out. Writes the raw file and, separately, the generator's own truth of each model variable.
Made-up data: no number of the report can come from them.
usage: python3 test/make_fake.py <out folder> [--n-scale k] [--seed s] [--weighted-dv]"""
import argparse, os
import numpy as np
import pandas as pd

SIZES = {"AT": 302, "DK": 315, "FR": 158, "DE": 1444, "ES": 114, "CH": 661, "NL": 234}   # Table 1-1 (sample design)
OTHER = {"SI": 60, "HR": 50, "PT": 40}                                                   # EMS countries not used
DIVS = list(range(15, 38))
DIV_P = np.array([8, 3, 4, 2, 1, 4, 3, 3, 1, 5, 6, 4, 4, 12, 14, 1, 4, 3, 4, 4, 2, 4, 1], float)
B_TRUE = {"const": 2.4, "intensive": 0.25, "turnover_trend": 0.06, "ln_age": -0.35, "ln_size": -0.10,
          "CH": 0.20, "sec_transport": 0.25, "missing_vr": 0.15, "vr": 0.30, "ln_newprod": 0.05}


def make(n_scale=1, seed=1, weighted_dv=False, exact=False):
    """exact=True: employees 2008 not rounded and growth not capped, so that a recovery test sees the model as drawn."""
    rng = np.random.default_rng(seed)
    rows = []
    for ctry, n in list(SIZES.items()) + list(OTHER.items()):
        rows += [ctry] * (n * n_scale)
    N = len(rows)
    df = pd.DataFrame({"firm_id": np.arange(100001, 100001 + N), "country": rows})
    df["nace_div"] = rng.choice(DIVS, size=N, p=DIV_P / DIV_P.sum())
    e06 = np.maximum(20, np.round(np.exp(rng.normal(4.2, 1.0, N)))).astype(int)
    df["emp_2006"] = e06
    t06 = np.round(e06 * np.exp(rng.normal(-1.9, 0.5, N)), 2)          # Mio EUR
    tgrowth = rng.normal(0.05, 0.12, N)
    t08 = np.round(t06 * (1 + tgrowth) ** 2, 2)
    t08 = np.maximum(t08, 0.05)
    df["turnover_2006"], df["turnover_2008"] = t06, t08
    inputs = np.round(t08 * np.clip(rng.normal(0.55, 0.15, N), 0.05, 1.1), 2)
    df["inputs_2008"] = inputs
    use = (rng.random(N) < 0.35 + 0.15 * df["nace_div"].isin([34, 35, 25])).astype(float)
    ext = np.where(use == 1, rng.choice([1, 2, 3], size=N, p=[0.3, 0.4, 0.3]), np.nan)
    df["robot_use"], df["robot_extent"] = use, ext
    exs = np.where(rng.random(N) < 0.2, 0.0, np.round(rng.uniform(1, 95, N)))
    df["export_share"] = exs
    nps = np.where(rng.random(N) < 0.15, 0.0, np.round(rng.uniform(1, 80, N)))
    df["newprod_share"] = nps
    df["main_competition_factor"] = rng.choice([1, 2, 3, 4, 5, 6, 7], size=N, p=[.35, .3, .1, .1, .05, .05, .05])
    df["founding_year"] = np.where(rng.random(N) < 0.02, 2009, rng.integers(1850, 2008, N))
    df["weight"] = np.round(rng.uniform(0.3, 3.0, N), 4)

    # blanks (item nonresponse); inputs are the item with most blanks (footnote 12)
    def blank(col, share):
        m = rng.random(N) < share
        df.loc[m, col] = np.nan
    blank("inputs_2008", 0.30); blank("export_share", 0.03); blank("newprod_share", 0.10)
    blank("main_competition_factor", 0.03); blank("founding_year", 0.03); blank("turnover_2006", 0.07)
    blank("emp_2006", 0.05); blank("robot_use", 0.02)
    users = df["robot_use"] == 1
    m = users & (rng.random(N) < 0.08)
    df.loc[m, "robot_extent"] = np.nan
    df.loc[df["robot_use"].isna(), "robot_extent"] = np.nan

    # the generator's own truth of each model variable (written apart from the code under test)
    T = pd.DataFrame({"firm_id": df["firm_id"]})
    keep7 = df["country"].isin(SIZES)
    for k in ["AT", "CH", "NL", "FR", "DK", "ES"]:
        T[k] = (df["country"] == k) * 1.0
    T["ln_size"] = np.log(np.maximum(20, e06))  # placeholder, set after e08 below
    sec = {"food": [15, 16], "chemical": [24], "rubber_plastic": [25], "metal": [27, 28],
           "electrical": [30, 31, 32, 33], "transport": [34, 35]}
    for g, ds in sec.items():
        T["sec_" + g] = df["nace_div"].isin(ds) * 1.0
    T["sec_other"] = (~df["nace_div"].isin(sum(sec.values(), []) + [29])) * 1.0
    ex = df["export_share"]
    T["ln_export"] = np.where(ex > 0, np.log(ex.where(ex > 0)), np.where(ex == 0, 0.0, np.nan))
    T["no_export"] = np.where(ex.isna(), np.nan, (ex == 0) * 1.0)
    vr = (df["turnover_2008"] - df["inputs_2008"]) / df["turnover_2008"]
    T["missing_vr"] = vr.isna() * 1.0
    T["vr"] = vr.fillna(vr[keep7].mean())
    cf = df["main_competition_factor"]
    T["comp_price"] = np.where(cf.isna(), np.nan, (cf == 1) * 1.0)
    T["comp_quality"] = np.where(cf.isna(), np.nan, (cf == 2) * 1.0)
    T["ln_age"] = np.log(np.maximum(1, 2009 - df["founding_year"]))
    npd = df["newprod_share"]
    pos_mean = np.log(npd[keep7 & (npd > 0)]).mean()
    T["ln_newprod"] = np.where(npd > 0, np.log(npd.where(npd > 0)), np.where(npd == 0, 0.0, pos_mean))
    T["no_newprod"] = (npd == 0) * 1.0
    T["turnover_trend"] = 100 * ((df["turnover_2008"] / df["turnover_2006"]) ** 0.5 - 1)
    ru, re_ = df["robot_use"], df["robot_extent"]
    T["intensive"] = np.where(ru == 0, 0.0, np.where((ru == 1) & re_.notna(), (re_ == 3) * 1.0, np.nan))

    # employment 2008: sign of growth, then ln(growth %) from a linear model in the true variables
    z = B_TRUE["const"] + sum(B_TRUE[k] * np.nan_to_num(T[k].to_numpy(float)) for k in B_TRUE if k != "const")
    sign = rng.choice([1, -1, 0], size=N, p=[0.64, 0.28, 0.08])
    noise_sd = 1.6 / np.sqrt(df["weight"]) if weighted_dv else 1.6
    lg = z + rng.normal(0, 1, N) * noise_sd
    g = np.exp(lg)
    if not exact:
        g = np.minimum(g, 400)
    base = np.maximum(20, e06)
    rnd = (lambda v: v) if exact else np.round
    e08 = np.where(sign > 0, rnd(base * (1 + g / 100)),
                   np.where(sign < 0, rnd(base * (1 - np.minimum(g, 90) / 100)), base))
    e08 = np.maximum(e08, 1)
    if not exact:
        e08 = e08.astype(int)
    df["emp_2008"] = e08
    df = df[["firm_id", "country", "nace_div", "emp_2008", "emp_2006", "turnover_2008", "turnover_2006", "inputs_2008",
             "robot_use", "robot_extent", "export_share", "newprod_share", "main_competition_factor", "founding_year",
             "weight"]]
    e06o = df["emp_2006"]
    T["growth"] = 100 * (df["emp_2008"] - e06o) / e06o
    T["ln_size"] = np.log(df["emp_2008"])
    T["weight"] = df["weight"]
    T = T[keep7.values].reset_index(drop=True)
    return df, T


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--n-scale", type=int, default=1); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--weighted-dv", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    raw, truth = make(a.n_scale, a.seed, a.weighted_dv)
    raw.to_csv(os.path.join(a.out, "ems2009_firms.csv"), index=False)
    truth.to_csv(os.path.join(a.out, "truth.csv"), index=False)
    print("made-up file: %d rows (%d in the seven countries)" % (len(raw), len(truth)))
