"""One command: python3 code/run_all.py <inputs folder> [--settings <file>] [--out <folder>]
Reads the firm-level EMS file named in the settings (input_file) from the inputs folder, builds the variables of
Table 4-3, and writes the table (standardized coefficients, Sig., construct R2 changes, N, corrected R2) for the
positive-growth model (the main output) and the negative-growth model (TableAnnex 13, model 2)."""
import argparse, json, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chain

ap = argparse.ArgumentParser()
ap.add_argument("inputs")
ap.add_argument("--settings", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json"))
ap.add_argument("--out", default=None)
a = ap.parse_args()
cfg = json.load(open(a.settings))
src = os.path.join(a.inputs, cfg["input_file"])
if not os.path.exists(src):
    sys.exit("STOP: input file not found: %s (the EMS firm-level file is not public; see IMPROVEMENT-REPORT.md, section 7)" % src)
out = a.out or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
os.makedirs(out, exist_ok=True)
raw = pd.read_csv(src)
built = chain.build(raw, cfg)
lines = []
for model in ("positive", "negative"):
    cfg["switches"]["model"] = model
    d, xs = chain.sample(built, cfg)
    rows, cons, fit = chain.estimate(d, xs, cfg)
    rows.to_csv(os.path.join(out, "table_%s.tsv" % model), sep="\t", index=False, float_format="%.6f")
    cons.to_csv(os.path.join(out, "constructs_%s.tsv" % model), sep="\t", index=False, float_format="%.6f")
    r = rows.set_index("variable").loc[cfg["main_row"]]
    lines.append("%s growth model: intensive robot use, standardized coefficient %.3f, Sig. %.3f; N %d; corrected R2 %.3f"
                 % (model, r["beta"], r["sig"], fit["n"], fit["adj_r2"]))
open(os.path.join(out, "main.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
