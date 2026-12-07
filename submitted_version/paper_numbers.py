"""Compute every quoted number in the manuscript from results.json + a fresh
sim, and write numbers.json. Prose references these tokens only."""
import json, numpy as np
from prep import build_graph
from simulate import SimConfig

D = json.load(open("results/results.json"))
S = D["summary"]; cfg = D["config"]
N = {}

def f2(x): return round(float(x), 2)
def f3(x): return round(float(x), 3)

# ---- dataset stats (regenerate a representative seed to describe corpus) ----
g = build_graph(SimConfig(seed=0, **cfg["SIM"]))
day = (g["t"] // 86400).astype(int); SPLIT = cfg["SPLIT"]
N["n_events"] = int(len(g["t"]))
N["n_events_c"] = f"{len(g['t']):,}"
N["n_nodes"] = int(g["n_nodes"])
N["n_mal"] = int(g["mal"].sum())
N["mal_pct"] = round(100 * g["mal"].sum() / len(g["t"]), 3)
N["n_days"] = int(cfg["SIM"]["days"])
N["split_day"] = int(SPLIT)
N["train_edges"] = int((day < SPLIT).sum())
N["test_edges"] = int((day >= SPLIT).sum())
N["test_mal"] = int(g["mal"][day >= SPLIT].sum())
N["n_users"] = int(cfg["SIM"]["n_users"])
N["n_hosts"] = int(cfg["SIM"]["n_hosts"])
N["n_campaigns"] = int(cfg["SIM"]["n_campaigns"])
N["n_seeds"] = len(cfg["SEEDS"])
N["epochs"] = int(cfg["EPOCHS"])

def put(method, tag):
    m = S[method]
    N[f"{tag}_auroc"] = f3(m["auroc"][0]); N[f"{tag}_auroc_sd"] = f3(m["auroc"][1])
    N[f"{tag}_auprc"] = f3(m["auprc"][0]); N[f"{tag}_auprc_sd"] = f3(m["auprc"][1])
    N[f"{tag}_tpr1"] = f3(m["tpr_at_1"][0]); N[f"{tag}_tpr1_sd"] = f3(m["tpr_at_1"][1])
    N[f"{tag}_tpr01"] = f3(m["tpr_at_01"][0])
    N[f"{tag}_camp"] = f2(m["campaign_det"][0])
    N[f"{tag}_alerts"] = f2(m["alerts_per_day"][0])
    N[f"{tag}_prec50"] = f3(m["prec_at_50"][0])

names = {"EdgeBank": "eb", "IsoForest": "iso", "LogReg-sup": "lr", "TGN (ours)": "tgn",
         "TGN w/o memory": "nomem", "TGN w/o attention": "noattn",
         "TGN mean-pool": "mean", "TGN w/o node-id": "noid"}
for k, t in names.items():
    if k in S: put(k, t)

# derived comparisons
if "TGN (ours)" in S and "EdgeBank" in S:
    N["alert_reduction_pct"] = round(100 * (1 - S["TGN (ours)"]["alerts_per_day"][0] /
                                            S["EdgeBank"]["alerts_per_day"][0]), 1)
    N["auprc_gain_vs_eb"] = f3(S["TGN (ours)"]["auprc"][0] - S["EdgeBank"]["auprc"][0])
    N["auprc_ratio_vs_eb"] = f2(S["TGN (ours)"]["auprc"][0] / max(S["EdgeBank"]["auprc"][0], 1e-9))
if "TGN (ours)" in S and "TGN w/o node-id" in S:
    N["noid_auprc_drop"] = f3(S["TGN (ours)"]["auprc"][0] - S["TGN w/o node-id"]["auprc"][0])
if "TGN (ours)" in S and "TGN mean-pool" in S:
    N["attn_vs_mean_auprc"] = f3(S["TGN (ours)"]["auprc"][0] - S["TGN mean-pool"]["auprc"][0])
    N["mean_adv_auprc"] = f3(abs(S["TGN mean-pool"]["auprc"][0] - S["TGN (ours)"]["auprc"][0]))
if "TGN (ours)" in S and "TGN w/o memory" in S:
    N["mem_auprc_gain"] = f3(S["TGN (ours)"]["auprc"][0] - S["TGN w/o memory"]["auprc"][0])

json.dump(N, open("results/numbers.json", "w"), indent=1)
print(json.dumps(N, indent=1))
