"""Table 4-3 of the 2015 report (and the 2016 update): from a firm-level EMS file to the standardized coefficient on
intensive robot use in the linear regression of the logarithm of positive employment growth.
Written from the report's text; every open choice is a switch in the settings file (see out/choices.tsv)."""
import numpy as np
import pandas as pd
from scipy import stats


class InputError(Exception):
    pass


def _codes(cfg, key):
    return set(cfg["codes"][key])


def build(raw, cfg):
    """Return a frame with the model variables, one row per firm, before the sample split. Blanks stay NaN."""
    c, sw = cfg["columns"], cfg["switches"]
    need = [c[k] for k in ("firm_id", "country", "nace", "emp_new", "emp_old", "turn_new", "turn_old", "inputs_new",
                           "robot_use", "robot_extent", "export_share", "newprod_share", "competition", "founded")]
    if sw["weighted"]:
        need.append(c["weight"])
    miss = [k for k in need if k not in raw.columns]
    if miss:
        raise InputError("columns missing from the input file: " + ", ".join(miss))
    if raw[c["firm_id"]].duplicated().any():
        raise InputError("duplicate firm ids in the input file")
    countries = [cfg["countries"]["reference"]] + cfg["countries"]["dummies"]
    df = raw[raw[c["country"]].isin(countries)].copy()
    out = pd.DataFrame({"firm_id": df[c["firm_id"]].values}, index=df.index)

    # country dummies (reference: Germany)
    for k in cfg["countries"]["dummies"]:
        out[k] = (df[c["country"]] == k).astype(float)

    # employment growth in percent of the old year
    e_new = pd.to_numeric(df[c["emp_new"]], errors="coerce")
    e_old = pd.to_numeric(df[c["emp_old"]], errors="coerce")
    e_old = e_old.where(e_old > 0)
    out["growth"] = 100.0 * (e_new - e_old) / e_old

    # firm size
    size = e_new if sw["size_year"] == "new" else e_old
    out["ln_size"] = np.log(size.where(size > 0))

    # sectors
    sec = cfg["sectors"]
    div = pd.to_numeric(df[c["nace"]], errors="coerce")
    known = set()
    for g, divs in sec["groups"].items():
        known |= set(divs)
        if g != sec["reference"]:
            out["sec_" + g] = div.isin(divs).astype(float)
    lo, hi = sec["other_range"]
    out["sec_" + sec["other_name"]] = (div.between(lo, hi) & ~div.isin(known)).astype(float)
    bad = div.isna() | ~div.between(lo, hi)
    for col in [k for k in out.columns if k.startswith("sec_")]:
        out.loc[bad, col] = np.nan

    # export: ln of the share in percent; non-exporters ln = 0 and a dummy
    ex = pd.to_numeric(df[c["export_share"]], errors="coerce")
    out["no_export"] = (ex == 0).astype(float).where(ex.notna())
    out["ln_export"] = np.log(ex.where(ex > 0)).where(ex != 0, 0.0)

    # vertical range of manufacture, blanks filled and flagged
    t_new = pd.to_numeric(df[c["turn_new"]], errors="coerce")
    inp = pd.to_numeric(df[c["inputs_new"]], errors="coerce")
    vr = (t_new - inp) / t_new.where(t_new > 0)
    out["missing_vr"] = vr.isna().astype(float)
    fill = vr.mean() if sw["vr_fill"] == "mean" else 0.0
    out["vr"] = vr.fillna(fill)

    # competition factor
    comp = pd.to_numeric(df[c["competition"]], errors="coerce")
    known_comp = _codes(cfg, "competition_price") | _codes(cfg, "competition_quality") | _codes(cfg, "competition_other")
    unknown = comp.notna() & ~comp.isin(known_comp)
    if unknown.any():
        raise InputError("competition codes not in the settings: %s" % sorted(comp[unknown].unique()))
    out["comp_price"] = comp.isin(_codes(cfg, "competition_price")).astype(float).where(comp.notna())
    out["comp_quality"] = comp.isin(_codes(cfg, "competition_quality")).astype(float).where(comp.notna())

    # firm age
    fy = pd.to_numeric(df[c["founded"]], errors="coerce")
    age = (cfg["survey_year"] - fy).clip(lower=sw["age_floor"])
    out["ln_age"] = np.log(age)

    # new products: ln of the share; share 0 -> ln 0 and a dummy; blank -> mean ln (or dropped)
    npd = pd.to_numeric(df[c["newprod_share"]], errors="coerce")
    ln_np = np.log(npd.where(npd > 0))
    out["no_newprod"] = (npd == 0).astype(float)
    ln_np = ln_np.where(npd != 0, 0.0)
    if sw["newprod_blank"] == "mean":
        ln_np = ln_np.where(npd.notna(), np.log(npd[npd > 0]).mean())
    else:
        out.loc[npd.isna(), "no_newprod"] = np.nan
    out["ln_newprod"] = ln_np

    # turnover trend, annual percentage 2006 to 2008
    t_old = pd.to_numeric(df[c["turn_old"]], errors="coerce")
    ratio = t_new / t_old.where(t_old > 0)
    if sw["turnover_trend"] == "annual_compound":
        out["turnover_trend"] = 100.0 * (ratio.where(ratio > 0) ** 0.5 - 1.0)
    else:
        out["turnover_trend"] = 100.0 * (ratio - 1.0) / 2.0

    # robots
    use = pd.to_numeric(df[c["robot_use"]], errors="coerce")
    ext = pd.to_numeric(df[c["robot_extent"]], errors="coerce")
    yes, no = use.isin(_codes(cfg, "robot_use_yes")), use.isin(_codes(cfg, "robot_use_no"))
    high = _codes(cfg, "extent_high")
    if sw["intensive"] == "medium_high":
        high = high | _codes(cfg, "extent_medium")
    rated = ext.isin(_codes(cfg, "extent_low") | _codes(cfg, "extent_medium") | _codes(cfg, "extent_high"))
    if (ext.notna() & ~rated).any():
        raise InputError("robot extent codes not in the settings")
    inten = pd.Series(np.nan, index=df.index)
    inten[no] = 0.0
    inten[yes & rated] = ext[yes & rated].isin(high).astype(float)
    if sw["extent_blank_user"] == "zero":
        inten[yes & ~rated] = 0.0
    out["intensive"] = inten

    if sw["weighted"]:
        out["weight"] = pd.to_numeric(df[c["weight"]], errors="coerce")
    return out


def sample(built, cfg):
    """Split by the sign of growth and build the dependent variable; listwise deletion on the model's variables."""
    sw = cfg["switches"]
    g = built["growth"]
    d = built.copy()
    if sw["model"] == "positive":
        d = d[g > 0]
        d["dv"] = np.log(d["growth"]) if sw["dv_form"] == "ln" else np.log1p(d["growth"])
    else:
        d = d[g < 0]
        d["dv"] = np.log(-d["growth"]) if sw["dv_form"] == "ln" else np.log1p(-d["growth"])
    xs = [v for vs in cfg["constructs"].values() for v in vs]
    keep = ["dv"] + xs + (["weight"] if sw["weighted"] else [])
    d = d.dropna(subset=keep)
    if sw["weighted"]:
        d = d[d["weight"] > 0]
    return d, xs


def ols(y, X, w=None):
    """OLS (or WLS) with a constant. Returns b, se, p, r2, adj_r2, df_resid. X without the constant."""
    n, k = X.shape
    Xc = np.column_stack([np.ones(n), X])
    w = np.ones(n) if w is None else np.asarray(w, float)
    sw = np.sqrt(w)
    Xw, yw = Xc * sw[:, None], y * sw
    if np.linalg.matrix_rank(Xw) < Xc.shape[1]:
        raise InputError("the regressors are collinear in this sample (a dummy with no cases?)")
    b, *_ = np.linalg.lstsq(Xw, yw, rcond=None)
    e = yw - Xw @ b
    dfr = n - k - 1
    s2 = e @ e / dfr
    cov = s2 * np.linalg.inv(Xw.T @ Xw)
    se = np.sqrt(np.diag(cov))
    p = 2 * stats.t.sf(np.abs(b / se), dfr)
    ybar = np.sum(w * y) / np.sum(w)
    tss = np.sum(w * (y - ybar) ** 2)
    r2 = 1 - (e @ e) / tss
    adj = 1 - (1 - r2) * (n - 1) / dfr
    return b, se, p, r2, adj, dfr


def wsd(x, w):
    m = np.sum(w * x) / np.sum(w)
    return np.sqrt(np.sum(w * (x - m) ** 2) / np.sum(w))


def estimate(d, xs, cfg):
    """Standardized coefficients, Sig., adjusted R2, and the R2 change of each construct (added last)."""
    weighted = cfg["switches"]["weighted"]
    y = d["dv"].to_numpy(float)
    X = d[xs].to_numpy(float)
    w = d["weight"].to_numpy(float) if weighted else np.ones(len(d))
    b, se, p, r2, adj, dfr = ols(y, X, w)
    sy = wsd(y, w)
    beta = np.array([b[j + 1] * wsd(X[:, j], w) / sy for j in range(len(xs))])
    rows = pd.DataFrame({"variable": xs, "beta": beta, "b": b[1:], "se": se[1:], "sig": p[1:]})
    cons = []
    for name, vs in cfg["constructs"].items():
        rest = [v for v in xs if v not in vs]
        _, _, _, r2r, _, _ = ols(y, d[rest].to_numpy(float), w)
        q = len(vs)
        f = ((r2 - r2r) / q) / ((1 - r2) / dfr)
        cons.append({"construct": name, "delta_r2": r2 - r2r, "sig": stats.f.sf(f, q, dfr)})
    return rows, pd.DataFrame(cons), {"n": len(d), "r2": r2, "adj_r2": adj,
                                       "model_sig": _model_sig(r2, len(xs), dfr)}


def _model_sig(r2, k, dfr):
    f = (r2 / k) / ((1 - r2) / dfr)
    return stats.f.sf(f, k, dfr)
