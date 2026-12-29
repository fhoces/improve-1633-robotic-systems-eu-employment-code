"""Plants six errors, one at a time, in a copy of the code and runs the checks; each must fail.
usage: python3 test/planted.py <code folder> <scratch folder>"""
import os, shutil, subprocess, sys
CODE, TMP = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
PLANTS = [
    ("P1 intensive = medium or high", "chain.py", 'high = _codes(cfg, "extent_high")\n', 'high = _codes(cfg, "extent_high") | _codes(cfg, "extent_medium")\n'),
    ("P2 employment years swapped", "chain.py", 'out["growth"] = 100.0 * (e_new - e_old) / e_old', 'out["growth"] = 100.0 * (e_old - e_new) / e_old'),
    ("P3 unstandardized coefficient", "chain.py", 'beta = np.array([b[j + 1] * wsd(X[:, j], w) / sy for j in range(len(xs))])', 'beta = b[1:]'),
    ("P4 blank vertical range dropped", "chain.py", 'out["vr"] = vr.fillna(fill)', 'out["vr"] = vr'),
    ("P5 weights ignored", "chain.py", 'w = d["weight"].to_numpy(float) if weighted else np.ones(len(d))', 'w = np.ones(len(d))'),
    ("P6 machinery grouped into other", "chain.py", '        known |= set(divs)\n        if g != sec["reference"]:', '        if g != sec["reference"]:\n            known |= set(divs)'),
]
out, caught = [], 0
for name, f, a, b in PLANTS:
    dst = os.path.join(TMP, "plant")
    shutil.rmtree(dst, ignore_errors=True); shutil.copytree(CODE, dst, ignore=shutil.ignore_patterns("__pycache__"))
    s = open(os.path.join(dst, f)).read()
    assert s.count(a) == 1, name
    open(os.path.join(dst, f), "w").write(s.replace(a, b))
    p = subprocess.run([sys.executable, os.path.join(HERE, "run_tests.py"), dst, os.path.join(TMP, "t")], capture_output=True, text=True)
    failed = [l.split("  ")[1] for l in p.stdout.splitlines() if l.startswith("FAIL")]
    if p.returncode and (not failed or p.stderr.strip()):
        failed = failed + ["then stop: " + "(" + (p.stderr.strip().splitlines() or ["?"])[-1][:90] + ")"]
    ok = p.returncode != 0
    caught += ok
    out.append("%s  %s: failed checks %s" % ("CAUGHT" if ok else "MISSED", name, ", ".join(c.split()[0] if not c.startswith("then") else c for c in failed) or ("crash" if ok else "none")))
print("\n".join(out)); print("%d of %d planted errors caught" % (caught, len(PLANTS)))
sys.exit(0 if caught == len(PLANTS) else 1)
