"""Compute every metric of the revised paper from the stored per-edge scores.

Definitions (stated in the manuscript, Section 4.3):
  * Test window: days 14-27. Benign = unlabelled-as-malicious test edges.
  * Threshold at target FPR a: let m = floor(a * n_benign) and b = the m-th
    largest benign score. Edges scoring above b are flagged. Edges scoring
    exactly b form a tie block:
      - conservative rule: the tie block is flagged only if doing so keeps
        benign FP <= m (otherwise none of it is flagged);
      - randomized rule (Neyman-Pearson): each tied edge is flagged
        independently with probability q chosen so that E[FP] = m exactly.
    For continuous scores the two rules coincide.
  * Alerts = all flagged test edges (true AND false positives); alerts/day
    divides by the 14 test days. FP/day is reported separately.
  * Campaign detected at a if >=1 of its test-window edges is flagged
    (randomized rule: probability 1 - (1-q)^k for k tied edges).
  * Deployable threshold: the 99.9th percentile of ALL edges (unlabelled) in
    days 11-13, applied unchanged to the test window.
"""
import os, sys, json, glob, math
import numpy as np
from sklearn.metrics import roc_auc_score, average_precision_score
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "results", "rev"))
SPLIT, DAYS = 14, 28
TEST_DAYS = DAYS - SPLIT
ALPHAS = {"1": 0.01, "01": 0.001}
TGN_METHODS = ["full", "light", "id_only", "no_memory", "mean_pool", "no_graph", "no_id"]


def threshold(neg, alpha):
    """Return (b, q, A): flag s > b, and s == b with prob q. A = #benign > b."""
    v = np.sort(neg)[::-1]
    m = int(math.floor(alpha * len(v)))
    if m == 0:
        return np.inf, 0.0, 0
    b = v[m - 1]
    A = int((neg > b).sum()); Bn = int((neg == b).sum())
    q = (m - A) / Bn
    return float(b), float(q), A


def op_point(s, y, camp, b, q, rule):
    """Operating point statistics on the test window."""
    above = s > b; tie = s == b
    if rule == "conservative":
        qq = 1.0 if q >= 1.0 - 1e-12 else 0.0
    else:
        qq = q
    tp = above[y == 1].sum() + qq * tie[y == 1].sum()
    fp = above[y == 0].sum() + qq * tie[y == 0].sum()
    det = []
    for c in np.unique(camp[y == 1]):
        msk = camp == c
        if above[msk].any():
            det.append(1.0)
        else:
            k = tie[msk].sum()
            det.append(1.0 - (1.0 - qq) ** k if k else 0.0)
    npos = int((y == 1).sum()); nneg = int((y == 0).sum())
    return dict(thr=b, q=qq, tp=float(tp), fp=float(fp), tpr=float(tp / npos),
                fpr=float(fp / nneg), alerts_per_day=float((tp + fp) / TEST_DAYS),
                fp_per_day=float(fp / TEST_DAYS), camp_det=float(np.mean(det)),
                camp_detected=float(np.sum(det)), n_camp=len(det),
                prec=float(tp / (tp + fp)) if tp + fp > 0 else float("nan"))


def evaluate(s, g, legacy=False):
    day = (g["t"] // 86400).astype(int)
    # test window = the rest of the stream after day 14. (In the legacy corpus
    # timestamps run to day 54 because of the bug; this is exactly the window
    # the submitted evaluation used. In the corrected corpus it is days 14-27,
    # plus at most a few edges spilling minutes past midnight of day 27.)
    te = day >= SPLIT
    y = g["mal"][te]; st = s[te]; camp = g["camp"][te]
    neg = st[y == 0]
    out = dict(auroc=float(roc_auc_score(y, st)), auprc=float(average_precision_score(y, st)),
               n_pos=int(y.sum()), n_neg=int((y == 0).sum()),
               n_unique_scores=int(len(np.unique(st))))
    order = np.argsort(-st, kind="stable")
    out["prec_at_50"] = float(y[order[:50]].mean())
    for tag, a in ALPHAS.items():
        b, q, A = threshold(neg, a)
        out[f"cons_{tag}"] = op_point(st, y, camp, b, q, "conservative")
        out[f"rand_{tag}"] = op_point(st, y, camp, b, q, "randomized")
    # EdgeBank-style native operating point: flag the maximum score value
    mx = st.max()
    out["native_max"] = op_point(st, y, camp, np.nextafter(mx, -np.inf), 1.0, "conservative") \
        if out["n_unique_scores"] <= 2 else None
    # deployable: calibrate on days 11-13, unlabelled
    cal = s[(day >= SPLIT - 3) & (day < SPLIT)]
    b, q, A = threshold(cal, 0.001)
    out["deploy_01"] = op_point(st, y, camp, b, 0.0, "conservative")
    return out


def load_graph(sc, seed):
    return dict(np.load(os.path.join(ROOT, sc, f"s{seed}", "graph.npz")))


CACHE_FN = os.path.join(ROOT, "..", "_eval_cache.json")


def collect():
    R = {}   # R[scenario][method][seed] = metrics
    C = {}   # cost info
    cache = json.load(open(CACHE_FN)) if os.path.exists(CACHE_FN) else {}
    for sdir in sorted(glob.glob(os.path.join(ROOT, "*", "s*"))):
        sc = os.path.basename(os.path.dirname(sdir)); seed = int(os.path.basename(sdir)[1:])
        if not os.path.exists(os.path.join(sdir, "graph.npz")):
            continue
        g = load_graph(sc, seed)
        for f in glob.glob(os.path.join(sdir, "*.npz")):
            name = os.path.basename(f)[:-4]
            if name == "graph" or name.endswith(".tmp"):
                continue
            info = json.load(open(f[:-4] + ".json"))
            ck = f"v2:{f}:{os.path.getmtime(f)}"
            if ck not in cache:
                A = np.load(f)
                cache[ck] = {k: evaluate(A[k], g, legacy=(sc == "legacy")) for k in A.files}
            for k, ev in cache[ck].items():
                meth = {"score": name, "knockout_noid": "knockout_noid"}.get(k, k)
                R.setdefault(sc, {}).setdefault(meth, {})[seed] = ev
            if name in TGN_METHODS:
                C.setdefault(sc, {}).setdefault(name, {})[seed] = info
            elif name == "baselines":
                C.setdefault(sc, {}).setdefault("baselines", {})[seed] = info
    json.dump(cache, open(CACHE_FN, "w"), default=float)
    return R, C


def paired(a, b):
    """Paired summary of b - a over matched seeds."""
    d = np.asarray(b) - np.asarray(a); n = len(d)
    m = float(d.mean()); sd = float(d.std(ddof=1)) if n > 1 else float("nan")
    se = sd / math.sqrt(n) if n > 1 else float("nan")
    t95 = stats.t.ppf(0.975, n - 1) if n > 1 else float("nan")
    t90 = stats.t.ppf(0.95, n - 1) if n > 1 else float("nan")
    try:
        w = float(stats.wilcoxon(d, zero_method="wilcox", method="exact").pvalue) if np.any(d != 0) else 1.0
    except Exception:
        w = float("nan")
    # exact sign-flip permutation test on the mean
    if n <= 16:
        signs = np.array(np.meshgrid(*[[-1, 1]] * n)).reshape(n, -1).T
        perm = np.abs((signs * np.abs(d)).mean(1))
        p_perm = float((perm >= abs(m) - 1e-15).mean())
    else:
        rng = np.random.default_rng(0)
        perm = np.abs((rng.choice([-1, 1], size=(20000, n)) * np.abs(d)).mean(1))
        p_perm = float((perm >= abs(m) - 1e-15).mean())
    return dict(n=n, mean=m, sd=sd, ci95=[m - t95 * se, m + t95 * se],
                ci90=[m - t90 * se, m + t90 * se], wilcoxon_p=w, perm_p=p_perm,
                wins=int((d > 0).sum()), losses=int((d < 0).sum()), diffs=d.tolist())


def get(R, sc, meth, key):
    """Per-seed vector of metric `key` ("auprc" or "cons_01.tpr")."""
    seeds = sorted(R[sc][meth])
    vals = []
    for s in seeds:
        v = R[sc][meth][s]
        for part in key.split("."):
            v = v[part]
        vals.append(v)
    return seeds, np.array(vals, dtype=float)


if __name__ == "__main__":
    R, C = collect()
    json.dump(dict(metrics=R, cost=C), open(os.path.join(ROOT, "..", "rev_metrics.json"), "w"),
              indent=0, default=float)
    for sc in R:
        print("==", sc)
        for m in R[sc]:
            seeds, ap = get(R, sc, m, "auprc")
            _, t01 = get(R, sc, m, "rand_01.tpr")
            _, apd = get(R, sc, m, "rand_01.alerts_per_day")
            print(f"  {m:15s} n={len(seeds)} AUPRC={ap.mean():.3f}±{ap.std():.3f} "
                  f"TPR@0.1%(rand)={t01.mean():.3f} alerts/day={apd.mean():.2f}")
