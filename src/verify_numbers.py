"""Independent re-derivation of the headline numbers.

Uses no code from analyze.py: average precision and AUROC are recomputed with
explicit sorting/rank formulas, operating points with a direct tie-group
construction, campaign detection by explicit enumeration, and paired
intervals by hand. Compares against results/numbers_rev.json and fails loudly
on any mismatch beyond rounding."""
import os, json, math, sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
RES = os.path.join(ROOT, "results")
N = json.load(open(os.path.join(RES, "numbers_rev.json")))
TT = {2: 2.7764451051977987, 4: 2.7764451051977987}   # t_{0.975, 4}


def ap(y, s):
    # average precision with ties grouped (step function at each distinct score)
    order = np.argsort(-s); s, y = s[order], y[order]
    P = y.sum(); tp = 0; fp = 0; out = 0.0; prev_r = 0.0
    i = 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]:
            j += 1
        tp += y[i:j].sum(); fp += (j - i) - y[i:j].sum()
        r = tp / P; out += (r - prev_r) * tp / (tp + fp); prev_r = r; i = j
    return out


def auroc(y, s):
    from scipy.stats import rankdata
    r = rankdata(s); n1 = y.sum(); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def op(y, s, camp, alpha):
    neg = np.sort(s[y == 0]); m = int(alpha * len(neg) + 1e-12)
    b = neg[len(neg) - m]                     # m-th largest
    A = (s[y == 0] > b).sum(); Bn = (s[y == 0] == b).sum(); q = (m - A) / Bn
    tp = (s[y == 1] > b).sum() + q * (s[y == 1] == b).sum()
    det = 0.0; cs = sorted(set(camp[y == 1].tolist()))
    for c in cs:
        sc = s[camp == c]
        det += 1.0 if (sc > b).any() else 1 - (1 - q) ** (sc == b).sum()
    fp = A + q * Bn
    return tp / (y == 1).sum(), det / len(cs), (tp + fp) / 14.0


def load(sc, seed, m):
    d = os.path.join(RES, "rev", sc, f"s{seed}")
    g = np.load(os.path.join(d, "graph.npz"))
    te = (g["t"] // 86400) >= 14
    if m in ("EdgeBank", "IsoForest", "LogReg"):
        s = np.load(os.path.join(d, "baselines.npz"))[m]
    elif m == "knockout_noid":
        s = np.load(os.path.join(d, "full.npz"))["knockout_noid"]
    else:
        s = np.load(os.path.join(d, f"{m}.npz"))["score"]
    return g["mal"][te].astype(int), s[te], g["camp"][te]


fails = 0; checks = 0
def check(name, got, want, tol):
    global fails, checks
    checks += 1
    w = float(str(want).replace("+", "").replace(",", ""))
    if abs(got - w) > tol:
        fails += 1; print(f"MISMATCH {name}: recomputed {got:.4f} vs quoted {want}")


TAG = {"EdgeBank": "eb", "IsoForest": "iso", "LogReg": "lr", "full": "tgn", "light": "idr", "id_only": "ido",
       "no_memory": "nomem", "mean_pool": "mean", "no_graph": "noattn", "no_id": "noid", "knockout_noid": "ko"}
vals = {}
for m, t in TAG.items():
    rows = []
    for s in range(5):
        y, sc, camp = load("base", s, m)
        tpr01, camp01, apd = op(y, sc, camp, 0.001)
        rows.append((ap(y, sc), auroc(y, sc), tpr01, camp01, apd, op(y, sc, camp, 0.01)[0]))
    a = np.array(rows); vals[m] = a
    check(f"{t}_auprc", a[:, 0].mean(), N[f"{t}_auprc"], 6e-4)
    check(f"{t}_auroc", a[:, 1].mean(), N[f"{t}_auroc"], 6e-4)
    check(f"{t}_tpr01", a[:, 2].mean(), N[f"{t}_tpr01"], 6e-4)
    check(f"{t}_camp", a[:, 3].mean(), N[f"{t}_camp"], 6e-4)
    check(f"{t}_apd", a[:, 4].mean(), N[f"{t}_apd"], 6e-3)
    check(f"{t}_tpr1", a[:, 5].mean(), N[f"{t}_tpr1"], 6e-4)
# paired differences and t intervals
for m in ["light", "id_only", "no_memory", "mean_pool", "no_graph", "no_id"]:
    d = vals[m][:, 0] - vals["full"][:, 0]; t = TAG[m]
    se = d.std(ddof=1) / math.sqrt(5)
    check(f"d_{t}_auprc", d.mean(), N[f"d_{t}_auprc"], 6e-4)
    check(f"d_{t}_auprc_lo", d.mean() - TT[4] * se, N[f"d_{t}_auprc_lo"], 6e-4)
    check(f"d_{t}_auprc_hi", d.mean() + TT[4] * se, N[f"d_{t}_auprc_hi"], 6e-4)
    check(f"d_{t}_auprc_wins", float((d > 0).sum()), N[f"d_{t}_auprc_wins"], 0)
# EdgeBank native point
fpr = []
for s in range(5):
    y, sc, camp = load("base", s, "EdgeBank")
    fpr.append((sc[y == 0] == 1).mean())
check("eb_nat_fpr", 100 * np.mean(fpr), N["eb_nat_fpr"], 0.06)
# legacy reconciliation: submitted alerts/day reproduced from regenerated scores
sub = json.load(open(os.path.join(ROOT, "submitted_version", "results_submitted.json")))["results"]
for s in range(5):
    g = np.load(os.path.join(RES, "rev", "legacy", f"s{s}", "graph.npz"))
    day = (g["t"] // 86400).astype(int); te = day >= 14
    sc = np.load(os.path.join(RES, "rev", "legacy", f"s{s}", "baselines.npz"))["EdgeBank"][te]
    y = g["mal"][te]; thr = np.quantile(sc[y == 0], 0.999)
    check(f"legacy_eb_apd_s{s}", (sc >= thr).sum() / (day.max() - 14 + 1), sub["EdgeBank"][s]["alerts_per_day"], 1e-9)
    check(f"legacy_eb_auprc_s{s}", ap(y, sc), sub["EdgeBank"][s]["auprc"], 1e-9)
# corpus facts
g = np.load(os.path.join(RES, "rev", "legacy", "s0", "graph.npz"))
check("legacy_daymax", float((g["t"] // 86400).max()), N["legacy_daymax"], 0)
# scope pooled mean (if present)
if "pool_idr_mean" in N and N["pool_idr_mean"] != "?":
    T = json.load(open(os.path.join(RES, "tables_rev.json")))["scope"]
    ds = []
    for r in T:
        a = np.array([ap(*load(r["sc"], s, "light")[:2]) for s in range(5)])
        b = np.array([ap(*load(r["sc"], s, "full")[:2]) for s in range(5)])
        ds.append(a - b)
        check(f"scope_{r['sc']}_full_auprc", b.mean(), r["auprc"]["full"][0], 1e-6)
    check("pool_idr_mean", np.mean(ds), N["pool_idr_mean"], 6e-4)
print(f"{checks} checks, {fails} mismatches")
sys.exit(1 if fails else 0)
