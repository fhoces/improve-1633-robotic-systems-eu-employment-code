"""Checks of the code on made-up files. usage: python3 test/run_tests.py <code folder> <scratch folder>
Prints one line per check (pair of numbers, PASS or FAIL) and exits 1 when any check fails."""
import json, os, subprocess, sys
import numpy as np
import pandas as pd
import statsmodels.api as sm

CODE, TMP = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CODE); sys.path.insert(0, HERE)
import chain, make_fake  # noqa: E402

cfg0 = json.load(open(os.path.join(CODE, "settings.json")))
fails, lines = 0, []


def check(name, ok, detail):
    global fails
    fails += (not ok)
    lines.append("%s  %s  %s" % ("PASS" if ok else "FAIL", name, detail))
    print(lines[-1], flush=True)


def cfg(**sw):
    c = json.loads(json.dumps(cfg0)); c["switches"].update(sw); return c


# T1 hand case: eight firms, values worked out by hand
hand = pd.DataFrame({
    "firm_id": range(1, 9),
    "country": ["DE", "CH", "AT", "SI", "FR", "DE", "NL", "ES"],
    "nace_div": [29, 34, 15, 29, 22, 31, 29, 40],
    "emp_2008": [110, 50, 40, 30, 100, 80, 60, 25], "emp_2006": [100, 50, 50, 30, 80, np.nan, 40, 20],
    "turnover_2008": [12.1, 5.0, 4.0, 3.0, 10.0, 8.0, 6.0, 2.0], "turnover_2006": [10.0, 5.0, 4.0, 3.0, 10.0, 8.0, 6.0, 2.0],
    "inputs_2008": [6.05, np.nan, 2.0, 1.0, 5.0, 4.0, 3.0, 1.0],
    "robot_use": [1, 1, 0, 1, 1, np.nan, 1, 0], "robot_extent": [3, 2, np.nan, 3, np.nan, np.nan, 3, np.nan],
    "export_share": [50, 0, 10, 5, np.nan, 20, 30, 0], "newprod_share": [20, 0, np.nan, 5, 10, 20, 30, 40],
    "main_competition_factor": [1, 2, 5, 1, 2, 3, np.nan, 1], "founding_year": [1959, 2009, 1909, 1990, 1980, 1970, 1960, 1950],
    "weight": 1.0})
b = chain.build(hand, cfg0).set_index("firm_id")
exp_ln_np_mean = np.mean(np.log([20, 30, 20, 10, 40]))      # firms with a positive share in the seven countries
exp_vr_mean = np.mean([0.5, 0.5, 0.5, 0.5, 0.5, 0.5])        # firms 1, 3, 5, 6, 7, 8
want = {
    (1, "growth"): 10.0, (2, "growth"): 0.0, (3, "growth"): -20.0, (7, "growth"): 50.0,
    (1, "intensive"): 1.0, (2, "intensive"): 0.0, (3, "intensive"): 0.0, (5, "intensive"): np.nan, (7, "intensive"): 1.0,
    (1, "ln_export"): np.log(50), (2, "ln_export"): 0.0, (2, "no_export"): 1.0, (5, "no_export"): np.nan,
    (1, "vr"): 0.5, (2, "vr"): exp_vr_mean, (2, "missing_vr"): 1.0, (1, "missing_vr"): 0.0,
    (1, "turnover_trend"): 10.0, (1, "ln_age"): np.log(50), (2, "ln_age"): 0.0,
    (2, "ln_newprod"): 0.0, (2, "no_newprod"): 1.0, (3, "ln_newprod"): exp_ln_np_mean, (3, "no_newprod"): 0.0,
    (1, "sec_transport"): 0.0, (2, "sec_transport"): 1.0, (3, "sec_food"): 1.0, (5, "sec_other"): 1.0, (1, "sec_other"): 0.0,
    (8, "sec_other"): np.nan, (6, "sec_electrical"): 1.0,
    (1, "comp_price"): 1.0, (2, "comp_quality"): 1.0, (3, "comp_price"): 0.0, (7, "comp_price"): np.nan,
    (1, "ln_size"): np.log(110), (2, "CH"): 1.0, (1, "CH"): 0.0}
bad = [(k, b.loc[k[0], k[1]], v) for k, v in want.items()
       if not ((np.isnan(v) and np.isnan(b.loc[k[0], k[1]])) or (not np.isnan(v) and abs(b.loc[k[0], k[1]] - v) < 1e-9))]
check("T1 hand case, 8 firms", len(bad) == 0 and 4 not in b.index, "%d of %d values differ; SI firm dropped: %s; %s"
      % (len(bad), len(want), 4 not in b.index, bad[:3]))

# T2 built variables against the generator's own truth (3,228 firms of the seven countries)
raw, truth = make_fake.make(1, 7)
built = chain.build(raw, cfg0).reset_index(drop=True)
cols = [c for c in truth.columns if c not in ("firm_id", "weight")]
worst, nanbad = 0.0, 0
for c in cols:
    x, t = built[c].to_numpy(float), truth[c].to_numpy(float)
    nanbad += int((np.isnan(x) != np.isnan(t)).sum())
    m = ~np.isnan(x) & ~np.isnan(t)
    worst = max(worst, float(np.max(np.abs(x[m] - t[m]))) if m.any() else 0.0)
check("T2 built against truth", len(built) == len(truth) == 3228 and nanbad == 0 and worst < 1e-9,
      "rows %d and %d; blanks that differ %d; largest gap %.2e over %d variables" % (len(built), len(truth), nanbad, worst, len(cols)))

# T3 standardized coefficients, Sig. and corrected R2 against statsmodels (z-scored regression, an independent route)
d, xs = chain.sample(built, cfg0)
rows, cons, fit = chain.estimate(d, xs, cfg0)
Z = (d[xs] - d[xs].mean()) / d[xs].std(ddof=0)
zy = (d["dv"] - d["dv"].mean()) / d["dv"].std(ddof=0)
m_z = sm.OLS(zy, sm.add_constant(Z)).fit()
m_r = sm.OLS(d["dv"], sm.add_constant(d[xs])).fit()
gap_b = float(np.max(np.abs(rows["beta"].to_numpy() - m_z.params[xs].to_numpy())))
gap_p = float(np.max(np.abs(rows["sig"].to_numpy() - m_r.pvalues[xs].to_numpy())))
check("T3 betas, Sig. and corrected R2 against statsmodels", gap_b < 1e-10 and gap_p < 1e-10 and abs(fit["adj_r2"] - m_r.rsquared_adj) < 1e-12,
      "intensive beta %.6f vs %.6f; largest beta gap %.1e, Sig. gap %.1e; corrected R2 %.6f vs %.6f; N %d"
      % (rows.set_index("variable").loc["intensive", "beta"], m_z.params["intensive"], gap_b, gap_p, fit["adj_r2"], m_r.rsquared_adj, fit["n"]))

# T4 weighted run against statsmodels WLS with weighted z-scores
cw = cfg(weighted=True)
dw, _ = chain.sample(chain.build(raw, cw), cw)
rw, _, fw = chain.estimate(dw, xs, cw)
w = dw["weight"]
def wz(s):
    mu = np.average(s, weights=w); return (s - mu) / np.sqrt(np.average((s - mu) ** 2, weights=w))
mw = sm.WLS(wz(dw["dv"]), sm.add_constant(dw[xs].apply(wz)), weights=w).fit()
gap_w = float(np.max(np.abs(rw["beta"].to_numpy() - mw.params[xs].to_numpy())))
unw = rows.set_index("variable").loc["intensive", "beta"]
check("T4 weighted betas against statsmodels WLS", gap_w < 1e-10 and abs(rw.set_index("variable").loc["intensive", "beta"] - unw) > 1e-6,
      "intensive %.6f vs %.6f (unweighted %.6f); largest gap %.1e" % (rw.set_index("variable").loc["intensive", "beta"], mw.params["intensive"], unw, gap_w))

# T5 R2 change of each construct against separate fits
gaps = []
for _, r in cons.iterrows():
    rest = [v for v in xs if v not in cfg0["constructs"][r["construct"]]]
    r2r = sm.OLS(d["dv"], sm.add_constant(d[rest])).fit().rsquared
    gaps.append(abs(r["delta_r2"] - (m_r.rsquared - r2r)))
ftest = m_r.compare_f_test(sm.OLS(d["dv"], sm.add_constant(d[[v for v in xs if v != "intensive"]])).fit())[1]
crow = cons.set_index("construct").loc["Intensive robot use"]
check("T5 construct R2 changes and F-change Sig.", max(gaps) < 1e-12 and abs(crow["sig"] - ftest) < 1e-10,
      "largest gap %.1e over %d constructs; intensive Sig. %.6f vs %.6f" % (max(gaps), len(gaps), crow["sig"], ftest))

# T6 recovery of the generator's coefficients on a large made-up file (unstandardized b within 4 SE)
# exact employees; size from 2006, as drawn (with 2008 size the made-up growth feeds back into size)
rawL, _ = make_fake.make(10, 11, exact=True)
cL = cfg(size_year="old")
dL, _ = chain.sample(chain.build(rawL, cL), cL)
rL, _, fL = chain.estimate(dL, xs, cL)
rL = rL.set_index("variable")
zs = {k: (rL.loc[k, "b"] - v) / rL.loc[k, "se"] for k, v in make_fake.B_TRUE.items() if k != "const"}
check("T6 recovery, %d firms in the model" % fL["n"], max(abs(z) for z in zs.values()) < 4,
      "intensive b %.3f (true %.2f, se %.3f); largest |z| %.2f over %d coefficients"
      % (rL.loc["intensive", "b"], make_fake.B_TRUE["intensive"], rL.loc["intensive", "se"], max(abs(z) for z in zs.values()), len(zs)))

# T7 the run stops clearly when the input file or a column is missing
os.makedirs(TMP, exist_ok=True)
p = subprocess.run([sys.executable, os.path.join(CODE, "run_all.py"), os.path.join(TMP, "empty"), "--out", os.path.join(TMP, "o")],
                   capture_output=True, text=True)
try:
    chain.build(raw.drop(columns=["inputs_2008"]), cfg0); colstop = False
except chain.InputError:
    colstop = True
check("T7 clear stops", p.returncode != 0 and "STOP" in p.stderr and colstop, "missing file: exit %d; missing column stops: %s" % (p.returncode, colstop))

# T8 the switches change what they say (intensive = medium or high widens the dummy; zero firms never enter)
cm = cfg(intensive="medium_high")
bm = chain.build(raw, cm)
check("T8 switches", bm["intensive"].sum() > built["intensive"].sum() and (d["growth"] > 0).all(),
      "intensive firms %d (high) vs %d (medium or high); all model firms grew: %s"
      % (built["intensive"].sum(), bm["intensive"].sum(), (d["growth"] > 0).all()))

# T9 the settings of the 2016 update run: weighted, employees 2011 against 2009, NACE Rev. 2 groups, no Denmark
cu = json.load(open(os.path.join(CODE, "settings-2012-update.json")))
ru = raw[raw["country"] != "DK"].rename(columns={"emp_2008": "emp_2011", "emp_2006": "emp_2009", "turnover_2008": "turnover_2011",
                                                 "turnover_2006": "turnover_2009", "inputs_2008": "inputs_2011"})
rev2 = {15: 10, 16: 12, 24: 20, 25: 22, 27: 24, 28: 25, 29: 28, 30: 26, 31: 27, 32: 26, 33: 26, 34: 29, 35: 30}
ru["nace_div"] = ru["nace_div"].map(lambda v: rev2.get(v, 13 + v % 7))
ru["founding_year"] = ru["founding_year"] + 3
du, xu = chain.sample(chain.build(ru, cu), cu)
rowsu, _, fu = chain.estimate(du, xu, cu)
check("T9 settings of the 2016 update run", fu["n"] > 500 and "DK" not in xu and cu["switches"]["weighted"],
      "N %d; intensive beta %.3f; %d regressors" % (fu["n"], rowsu.set_index("variable").loc["intensive", "beta"], len(xu)))

print("%d of %d checks passed" % (len(lines) - fails, len(lines)))
sys.exit(1 if fails else 0)
