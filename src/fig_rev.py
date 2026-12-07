"""Figures for the revised manuscript and supplement, from stored scores."""
import os, sys, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import precision_recall_curve, roc_curve
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import threshold, SPLIT

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.abspath(os.path.join(HERE, "..", "results"))
FIG = os.path.abspath(os.path.join(HERE, "..", "figures"))
plt.rcParams.update({"font.family": "serif", "font.size": 8.5, "axes.linewidth": 0.7,
                     "savefig.bbox": "tight", "axes.spines.top": False, "axes.spines.right": False})
CK = {"EdgeBank": "#7f7f7f", "IsoForest": "#4b7a46", "LogReg": "#b08a3e", "full": "#31517a",
      "light": "#c0392b", "id_only": "#7a4b74"}
LAB = {"EdgeBank": "EdgeBank", "IsoForest": "Isolation Forest", "LogReg": "LogReg (sup.)",
       "full": "Full TGN", "light": "ID+R", "id_only": "ID-only"}


def load(sc, seed):
    d = os.path.join(RES, "rev", sc, f"s{seed}")
    g = np.load(os.path.join(d, "graph.npz")); b = np.load(os.path.join(d, "baselines.npz"))
    S = {k: b[k] for k in b.files}
    for m in ["full", "light", "id_only"]:
        S[m] = np.load(os.path.join(d, f"{m}.npz"))["score"]
    return g, S


def tie_curves(y, s):
    """ROC and PR curves for a score with two values, with the tie blocks broken
    at random (expected curves): linear in ROC space, and constant precision inside
    each block in PR space. sklearn instead joins block endpoints, which overstates
    precision at low recall and, on a log FPR axis, hides the origin."""
    hi = s.max(); P = (y == 1).sum(); Nn = (y == 0).sum()
    tp1 = ((s == hi) & (y == 1)).sum(); fp1 = ((s == hi) & (y == 0)).sum()
    tp0 = P - tp1; fp0 = Nn - fp1
    f1, t1 = fp1 / Nn, tp1 / P
    fpr = np.r_[np.logspace(-5, np.log10(f1), 200), 1.0]; tpr = np.r_[t1 * fpr[:-1] / f1, 1.0]
    x = np.linspace(0, 1, 200)
    rec = np.r_[np.linspace(1e-3, t1, 50), (tp1 + x * tp0) / P]
    prec = np.r_[np.full(50, tp1 / (tp1 + fp1)), (tp1 + x * tp0) / (tp1 + fp1 + x * (tp0 + fp0))]
    return (fpr, tpr), (rec, prec)


def fig2():
    g, S = load("base", 0)
    day = g["t"] / 86400.0; te = day >= SPLIT; y = g["mal"][te]; td = day[te]
    fig = plt.figure(figsize=(7.1, 4.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 1.05], hspace=0.45, wspace=0.28)
    for k, m in enumerate(["EdgeBank", "full", "light"]):
        ax = fig.add_subplot(gs[0, k]); s = S[m][te]
        jit = (np.random.default_rng(0).uniform(-0.03, 0.03, len(s)) if m == "EdgeBank" else 0)
        ax.scatter(td[y == 0], (s + jit)[y == 0], s=2, c="#c8c8c8", alpha=0.5, rasterized=True, label="benign")
        ax.scatter(td[y == 1], (s + jit)[y == 1], s=9, c="#c0392b", marker="^", lw=0, label="lateral movement")
        b, q, A = threshold(s[y == 0], 0.001)
        ax.axhline(b, color="k", lw=0.7, ls="--")
        ax.set_title(f"({'abc'[k]}) {LAB[m]}", fontsize=8.5, loc="left")
        ax.set_xlabel("time (day)")
        if k == 0:
            ax.set_ylabel("anomaly score")
            ax.text(14.2, 0.55, "all novel pairs tie at 1.0;\n0.1%-FPR threshold falls\ninside the tie block",
                    fontsize=6.6, color="#333")
            ax.legend(loc="center right", bbox_to_anchor=(1.0, 0.3), fontsize=6.3, markerscale=1.6, framealpha=0.9)
    ax = fig.add_subplot(gs[1, :2])
    yv = y
    for m in ["EdgeBank", "IsoForest", "LogReg", "full", "light", "id_only"]:
        if m == "EdgeBank":
            _, (rc, pr) = tie_curves(yv, S[m][te])
        else:
            pr, rc, _ = precision_recall_curve(yv, S[m][te])
        ax.plot(rc, pr, color=CK[m], lw=1.6 if m in ("full", "light", "id_only") else 1.0,
                ls="--" if m == "LogReg" else "-", label=LAB[m])
    ax.set_xlabel("recall"); ax.set_ylabel("precision"); ax.set_ylim(0, 1.02)
    ax.set_title("(d) precision–recall, test window", fontsize=8.5, loc="left")
    ax.legend(fontsize=6.6, ncol=2, loc="lower left", bbox_to_anchor=(0.0, 0.06), frameon=True,
              framealpha=0.95, edgecolor="none"); ax.grid(alpha=0.2)
    ax = fig.add_subplot(gs[1, 2])
    for m in ["EdgeBank", "IsoForest", "full", "light", "id_only"]:
        if m == "EdgeBank":
            (fpr, tpr), _ = tie_curves(yv, S[m][te])
        else:
            fpr, tpr, _ = roc_curve(yv, S[m][te])
        ax.plot(fpr, tpr, color=CK[m], lw=1.2, label=LAB[m])
    ax.axvline(1e-3, color="k", lw=0.6, ls=":"); ax.axvline(1e-2, color="k", lw=0.6, ls=":")
    ax.set_xscale("log"); ax.set_xlim(2e-4, 1); ax.set_ylim(0, 1.02)
    ax.set_xlabel("false-positive rate (log)"); ax.set_ylabel("true-positive rate")
    ax.set_title("(e) low-FPR ROC", fontsize=8.5, loc="left"); ax.grid(alpha=0.2, which="both")
    fig.savefig(os.path.join(FIG, "fig2_scores_pr.png"), dpi=300); plt.close(fig)


def fig3():
    M = json.load(open(os.path.join(RES, "rev_metrics.json")))
    R, C = M["metrics"]["base"], M["cost"]["base"]
    order = ["full", "light", "id_only"]
    fig, axes = plt.subplots(1, 3, figsize=(7.1, 2.45), gridspec_kw=dict(wspace=0.42))
    for ax, (key, lab) in zip(axes[:2], [("auprc", "AUPRC"), ("rand_01.tpr", "TPR at 0.1% FPR")]):
        for s in range(5):
            v = []
            for m in order:
                e = R[m][str(s)]
                for p in key.split("."):
                    e = e[p]
                v.append(e)
            ax.plot(range(3), v, "-o", color="#888", ms=3.2, lw=0.9, alpha=0.8)
        means = []
        for m in order:
            vv = []
            for s in range(5):
                e = R[m][str(s)]
                for p in key.split("."):
                    e = e[p]
                vv.append(e)
            means.append(np.mean(vv))
        ax.plot(range(3), means, "-s", color="#c0392b", ms=5, lw=1.8, label="mean")
        ax.set_xticks(range(3)); ax.set_xticklabels(["Full\nTGN", "ID+R", "ID-\nonly"])
        ax.set_ylabel(lab); ax.set_xlim(-0.3, 2.3); ax.grid(axis="y", alpha=0.25)
    axes[0].set_title("(a) paired per seed (grey)", fontsize=8.5, loc="left")
    axes[1].set_title("(b) paired per seed (grey)", fontsize=8.5, loc="left")
    axes[0].legend(fontsize=7, frameon=False, loc="upper left")
    ax = axes[2]
    tr = [np.mean([C[m][str(s)]["train_s"] for s in range(5)]) for m in order]
    us = [np.mean([C[m][str(s)]["us_per_edge_score"] for s in range(5)]) for m in order]
    x = np.arange(3); w = 0.38
    ax.bar(x - w/2, np.array(tr) / tr[0], w, color="#31517a", label="training time")
    ax.bar(x + w/2, np.array(us) / us[0], w, color="#c0392b", label="scoring time / edge")
    ax.set_xticks(x); ax.set_xticklabels(["Full\nTGN", "ID+R", "ID-\nonly"])
    ax.set_ylabel("relative to full TGN"); ax.set_ylim(0, 1.45)
    ax.legend(fontsize=6.8, frameon=False, loc="upper right")
    ax.set_title("(c) cost", fontsize=8.5, loc="left")
    fig.savefig(os.path.join(FIG, "fig3_paired_cost.png"), dpi=300); plt.close(fig)


def fig4():
    T = json.load(open(os.path.join(RES, "tables_rev.json")))["scope"]
    if not T:
        return
    n = len(T); yk = np.arange(n)[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 0.32 * n + 1.1), sharey=True,
                             gridspec_kw=dict(width_ratios=[1.25, 1], wspace=0.08))
    ax = axes[0]
    for m, mk in [("EdgeBank", "o"), ("IsoForest", "v"), ("full", "s"), ("light", "D"), ("id_only", "^")]:
        v = [r["auprc"][m][0] for r in T]
        ax.scatter(v, yk, marker=mk, s=20, color=CK[m], label=LAB[m], zorder=3)
    ax.set_yticks(yk); ax.set_yticklabels([r["disp"] for r in T], fontsize=7.4)
    ax.set_xlabel("AUPRC (mean of 5 seeds)"); ax.set_xlim(0, 1)
    ax.grid(axis="x", alpha=0.25); ax.legend(fontsize=6.6, ncol=3, loc="lower center",
                                             bbox_to_anchor=(0.5, 1.0), frameon=False)
    ax = axes[1]
    for off, key, m in [(0.13, "d_light", "light"), (-0.13, "d_idonly", "id_only")]:
        mu = np.array([r[key]["mean"] for r in T]); lo = np.array([r[key]["ci95"][0] for r in T])
        hi = np.array([r[key]["ci95"][1] for r in T])
        ax.errorbar(mu, yk + off, xerr=[mu - lo, hi - mu], fmt="D" if m == "light" else "^", ms=3.5,
                    color=CK[m], lw=1, capsize=1.5, label=f"{LAB[m]} − Full TGN")
    ax.axvline(0, color="k", lw=0.7)
    ax.set_xlabel("paired Δ AUPRC vs full TGN (95% CI)"); ax.grid(axis="x", alpha=0.25)
    ax.legend(fontsize=6.6, loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False, ncol=2)
    fig.savefig(os.path.join(FIG, "fig4_scope.png"), dpi=300); plt.close(fig)


def figS1():
    T = json.load(open(os.path.join(RES, "tables_rev.json")))["scope"]
    if not T:
        return
    n = len(T); yk = np.arange(n)[::-1]
    fig, ax = plt.subplots(figsize=(6.2, 0.3 * n + 1.0))
    for m, mk in [("EdgeBank", "o"), ("IsoForest", "v"), ("full", "s"), ("light", "D"), ("id_only", "^")]:
        ax.scatter([r["tpr01"][m] for r in T], yk, marker=mk, s=20, color=CK[m], label=LAB[m], zorder=3)
    ax.set_yticks(yk); ax.set_yticklabels([r["disp"] for r in T], fontsize=7.4)
    ax.set_xlabel("true-positive rate at 0.1% FPR (mean of 5 seeds)"); ax.set_xlim(0, 1)
    ax.grid(axis="x", alpha=0.25)
    ax.legend(fontsize=6.8, ncol=5, loc="lower center", bbox_to_anchor=(0.4, 1.0), frameon=False)
    fig.savefig(os.path.join(FIG, "figS1_scope_tpr.png"), dpi=300); plt.close(fig)


if __name__ == "__main__":
    os.makedirs(FIG, exist_ok=True)
    fig2(); fig3(); fig4(); figS1(); print("figures written")
