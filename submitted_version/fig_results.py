import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, json
from sklearn.metrics import precision_recall_curve, roc_curve
plt.rcParams.update({"font.family": "serif", "font.size": 9,
                     "axes.linewidth": 0.8, "figure.dpi": 300, "savefig.bbox": "tight"})
D = json.load(open("results/results.json"))
S = D["summary"]; s0 = D["seed0_scores"]
y = np.array(s0["labels"]); tdays = np.array(s0["t"])
ORDER = ["EdgeBank", "IsoForest", "LogReg-sup", "TGN w/o node-id", "TGN mean-pool",
         "TGN w/o attention", "TGN w/o memory", "TGN (ours)"]
MAIN = ["EdgeBank", "IsoForest", "LogReg-sup", "TGN (ours)"]
CK = {"EdgeBank": "#6a6a6a", "IsoForest": "#4b7a46", "LogReg-sup": "#8a6d3b",
      "TGN (ours)": "#31517a", "TGN w/o memory": "#a44", "TGN w/o attention": "#7a4b74",
      "TGN mean-pool": "#c07b30", "TGN w/o node-id": "#999"}

# ---- Fig: score vs time, ours vs EdgeBank (seed 0) ----
fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.7), sharey=True)
for ax, name in zip(axes, ["EdgeBank", "TGN (ours)"]):
    sc = np.array(s0[name])
    ax.scatter(tdays[y == 0], sc[y == 0], s=4, c="#bbb", alpha=0.5, label="benign", rasterized=True)
    ax.scatter(tdays[y == 1], sc[y == 1], s=16, c="#c0392b", marker="^", label="lateral move")
    ax.set_title(name, fontsize=9.5); ax.set_xlabel("time (day)")
axes[0].set_ylabel("anomaly score"); axes[0].legend(loc="center left", fontsize=7.5, framealpha=0.9)
plt.tight_layout(); plt.savefig("figures/fig2_score_time.png", dpi=200); plt.close()

# ---- Fig: PR curves (seed 0) ----
fig, ax = plt.subplots(figsize=(3.5, 2.9))
for name in MAIN:
    sc = np.array(s0[name]); pr, rc, _ = precision_recall_curve(y, sc)
    ax.plot(rc, pr, label=name, color=CK[name], lw=1.4)
ax.set_xlabel("recall"); ax.set_ylabel("precision"); ax.set_ylim(0, 1.02)
ax.legend(fontsize=7.2, loc="upper right"); ax.grid(alpha=0.25)
plt.tight_layout(); plt.savefig("figures/fig3_pr.png"); plt.close()

# ---- Fig: ROC low-FPR zoom (seed 0) ----
fig, ax = plt.subplots(figsize=(3.5, 2.9))
for name in MAIN:
    sc = np.array(s0[name]); fpr, tpr, _ = roc_curve(y, sc)
    ax.plot(fpr, tpr, label=name, color=CK[name], lw=1.4)
ax.set_xscale("log"); ax.set_xlim(1e-3, 1); ax.set_ylim(0, 1.02)
ax.set_xlabel("false-positive rate (log)"); ax.set_ylabel("true-positive rate")
ax.legend(fontsize=7.2, loc="lower right"); ax.grid(alpha=0.25, which="both")
plt.tight_layout(); plt.savefig("figures/fig4_roc.png"); plt.close()

# ---- Fig: AUPRC vs alerts/day tradeoff (mean±std bars) ----
fig, ax = plt.subplots(figsize=(7.1, 3.0))
names = [n for n in ORDER if n in S]
x = np.arange(len(names))
ap = [S[n]["auprc"][0] for n in names]; ape = [S[n]["auprc"][1] for n in names]
ax.bar(x, ap, yerr=ape, capsize=2.5, color=[CK.get(n, "#888") for n in names], alpha=0.9)
ax.set_xticks(x); ax.set_xticklabels(names, rotation=25, ha="right", fontsize=7.8)
ax.set_ylabel("AUPRC"); ax.grid(axis="y", alpha=0.25)
ax2 = ax.twinx()
apd = [S[n]["alerts_per_day"][0] for n in names]
ax2.plot(x, apd, "o--", color="#c0392b", ms=4, lw=1.0, label="alerts/day")
ax2.set_ylabel("alerts / day", color="#c0392b"); ax2.tick_params(axis="y", colors="#c0392b")
ax2.legend(fontsize=7.5, loc="upper left")
plt.tight_layout(); plt.savefig("figures/fig5_auprc_alerts.png"); plt.close()

# ---- Fig: ablation TPR@1% and campaign det ----
fig, ax = plt.subplots(figsize=(3.6, 2.9))
abl = ["TGN (ours)", "TGN mean-pool", "TGN w/o attention", "TGN w/o memory", "TGN w/o node-id"]
abl = [a for a in abl if a in S]
x = np.arange(len(abl)); w = 0.38
ax.bar(x - w/2, [S[a]["tpr_at_1"][0] for a in abl], w, yerr=[S[a]["tpr_at_1"][1] for a in abl],
       capsize=2, label="TPR@1%FPR", color="#31517a")
ax.bar(x + w/2, [S[a]["auprc"][0] for a in abl], w, yerr=[S[a]["auprc"][1] for a in abl],
       capsize=2, label="AUPRC", color="#4b7a46")
ax.set_xticks(x); ax.set_xticklabels([a.replace("TGN ", "").replace("(ours)", "full")
                                      for a in abl], rotation=20, ha="right", fontsize=7.5)
ax.legend(fontsize=7.5); ax.grid(axis="y", alpha=0.25)
plt.tight_layout(); plt.savefig("figures/fig6_ablation.png"); plt.close()
print("figures written")
