import sys, os, json, time
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from prep import build_graph
from simulate import SimConfig
import train as TR
import baselines as B
from sklearn.metrics import roc_auc_score, average_precision_score

SPLIT = 14
SIM = dict(days=28, n_campaigns=8, n_users=180, n_hosts=260,
           user_daily_logons=5.0, server_touch_prob=0.45)
SEEDS = [0, 1, 2, 3, 4]
EPOCHS = 7
TGN_VARIANTS = ["full", "no_memory", "no_graph", "mean_pool", "no_id"]


def campaign_edges(g):
    # group malicious edges by campaign via time gaps (>2h) as campaign boundaries
    idx = np.where(g["mal"] == 1)[0]
    if len(idx) == 0:
        return []
    groups = [[idx[0]]]
    for k in idx[1:]:
        if g["t"][k] - g["t"][groups[-1][-1]] > 2 * 3600:
            groups.append([k])
        else:
            groups[-1].append(k)
    return groups


def metrics(g, sc, split_day):
    day = (g["t"] // 86400).astype(int)
    te = day >= split_day
    y = g["mal"][te]; s = sc[te]
    neg = s[y == 0]
    thr1 = np.quantile(neg, 0.99)     # 1% FPR
    thr01 = np.quantile(neg, 0.999)   # 0.1% FPR
    order = np.argsort(-s)
    prec50 = y[order[:50]].mean()
    # campaign-level detection at 0.1% FPR (test-window campaigns only)
    groups = campaign_edges(g)
    det = 0; ncamp = 0
    for grp in groups:
        grp = [k for k in grp if day[k] >= split_day]
        if not grp:
            continue
        ncamp += 1
        if np.any(sc[grp] >= thr01):
            det += 1
    ndays = (day.max() - split_day + 1)
    alerts_per_day = (s >= thr01).sum() / max(ndays, 1)
    return dict(
        auroc=float(roc_auc_score(y, s)),
        auprc=float(average_precision_score(y, s)),
        tpr_at_1=float((s[y == 1] >= thr1).mean()),
        tpr_at_01=float((s[y == 1] >= thr01).mean()),
        prec_at_50=float(prec50),
        campaign_det=float(det / ncamp) if ncamp else 0.0,
        n_campaigns_test=int(ncamp),
        alerts_per_day=float(alerts_per_day),
    )


def run():
    t_start = time.time()
    all_res = {}   # method -> list of metric dicts per seed
    per_seed_scores = {}  # seed -> {method: scores over test window}
    for seed in SEEDS:
        g = build_graph(SimConfig(seed=seed, **SIM))
        day = (g["t"] // 86400).astype(int)
        F = B.streaming_features(g)
        methods = {}
        methods["EdgeBank"] = B.edgebank(g, SPLIT)
        methods["IsoForest"] = B.iso_forest(g, F, SPLIT, seed=seed)
        methods["LogReg-sup"] = B.logreg_supervised(g, F, SPLIT, seed=seed)
        for var in TGN_VARIANTS:
            if var == "no_id":
                m = TR.train_model(g, seed=seed, variant="full", epochs=EPOCHS,
                                   lr=8e-3, split_day=SPLIT, neg_mode="uniform")
                # zero out id embedding to ablate identity, keep the rest
                m.P.Eid.data[:] = 0.0
                sc = TR.score_stream(m, g)
            else:
                m = TR.train_model(g, seed=seed, variant=var, epochs=EPOCHS,
                                   lr=8e-3, split_day=SPLIT, neg_mode="uniform")
                sc = TR.score_stream(m, g)
            key = {"full": "TGN (ours)", "no_memory": "TGN w/o memory",
                   "no_graph": "TGN w/o attention", "mean_pool": "TGN mean-pool",
                   "no_id": "TGN w/o node-id"}[var]
            methods[key] = sc
        for name, sc in methods.items():
            all_res.setdefault(name, []).append(metrics(g, sc, SPLIT))
        # store the ours vs edgebank scores for a seed-0 figure
        if seed == 0:
            te = day >= SPLIT
            per_seed_scores["labels"] = g["mal"][te].tolist()
            per_seed_scores["t"] = (g["t"][te] / 86400.0).tolist()
            for name, sc in methods.items():
                per_seed_scores[name] = sc[te].tolist()
        print(f"[seed {seed}] done  ({round(time.time()-t_start)}s elapsed)", flush=True)
        # checkpoint after every seed
        json.dump({"config": {"SIM": SIM, "SPLIT": SPLIT, "SEEDS": SEEDS,
                              "EPOCHS": EPOCHS, "variants": TGN_VARIANTS},
                   "results": all_res, "seed0_scores": per_seed_scores},
                  open("results/results.json", "w"))
    # summary
    summ = {}
    for name, lst in all_res.items():
        summ[name] = {k: [float(np.mean([d[k] for d in lst])),
                          float(np.std([d[k] for d in lst]))]
                      for k in lst[0]}
    json.dump({"config": {"SIM": SIM, "SPLIT": SPLIT, "SEEDS": SEEDS, "EPOCHS": EPOCHS},
               "results": all_res, "summary": summ, "seed0_scores": per_seed_scores},
              open("results/results.json", "w"))
    print("ALL DONE", round(time.time() - t_start), "s", flush=True)
    for name in summ:
        s = summ[name]
        print(f"{name:20s} AUROC={s['auroc'][0]:.3f}±{s['auroc'][1]:.3f} "
              f"AUPRC={s['auprc'][0]:.3f} TPR@1%={s['tpr_at_1'][0]:.3f} "
              f"TPR@.1%={s['tpr_at_01'][0]:.3f} camp={s['campaign_det'][0]:.2f}", flush=True)


if __name__ == "__main__":
    run()
