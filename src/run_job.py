"""One (scenario, seed, method) job of the revised benchmark.

Writes results/rev/<scenario>/s<seed>/<method>.npz with the anomaly score of
EVERY edge in the stream (scored causally, before its own update) plus a JSON
sidecar with timing and resource use. All metrics are computed afterwards by
analyze.py from these scores, so thresholds, ties and alert counts can be
re-derived without retraining.

usage: python run_job.py <scenario> <seed> <method>
method in {baselines, full, no_memory, no_graph, mean_pool, no_id, light, id_only}
"""
import os, sys, json, time, resource
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from prep import build_graph
from simulate import SimConfig
import train as TR
import baselines as B

SPLIT = 14
EPOCHS = 7
LR = 8e-3
# base enterprise (identical to the submitted configuration)
SIM = dict(days=28, n_campaigns=8, n_users=180, n_hosts=260,
           user_daily_logons=5.0, server_touch_prob=0.45)

SCENARIOS = {
    "base": {},
    "legacy": dict(legacy_time_bug=True),          # reproduces the submitted corpus
    # host population
    "hosts_small": dict(n_users=100, n_hosts=150, n_servers=15, n_admins=7, n_service=5),
    "hosts_large": dict(n_users=360, n_hosts=520, n_servers=50, n_admins=24, n_service=16),
    # onboarding rate (benign novelty)
    "onboard_none": dict(onboarding_per_week=0.0),
    "onboard_high": dict(onboarding_mode="poisson", onboarding_per_week=35.0),
    # traffic pattern
    "traffic_drift": dict(drift_frac_per_week=0.15),
    "traffic_bursty": dict(bursty=True),
    # attack behaviour
    "attack_stealthy": dict(attack_styles=("stealthy",)),
    "attack_spray": dict(attack_styles=("spray",)),
    "attack_smash": dict(attack_styles=("smash",)),
    "attack_mimicry": dict(attack_styles=("stealthy",), attack_target="popular",
                           admin_escalation=False),
}

D_MEM, D_ID, D_TIME, K = 32, 16, 8, 10


def sim_config(scenario, seed):
    kw = dict(SIM); kw.update(SCENARIOS[scenario])
    return SimConfig(seed=seed, **kw)


def rss_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def state_bytes(model, n_nodes):
    """Analytical size of the per-host streaming state the variant keeps."""
    b = 0
    if model.use_id:
        b += n_nodes * D_ID * 8
    if model.use_memory:
        d_msg = 2 * D_MEM + 9 + D_TIME
        b += n_nodes * D_MEM * 8 + n_nodes * d_msg * 8   # memory + pending message
    if model.agg != "none":
        b += n_nodes * 4 * K * (2 + 9) * 8               # neighbour id, time, edge feat
    b += n_nodes * 8                                      # last-update time
    return int(b)


def main(scenario, seed, method, outroot):
    seed = int(seed)
    out = os.path.join(outroot, scenario, f"s{seed}")
    os.makedirs(out, exist_ok=True)
    fn = os.path.join(out, f"{method}.npz")
    if os.path.exists(fn):
        print("skip", fn); return
    t0 = time.process_time()
    g = build_graph(sim_config(scenario, seed))
    t_build = time.process_time() - t0
    rss0 = rss_mb()
    gfn = os.path.join(out, "graph.npz")
    if not os.path.exists(gfn):
        np.savez_compressed(gfn + ".tmp.npz", t=g["t"], src=g["src"], dst=g["dst"], mal=g["mal"],
                            camp=g["camp"], lt=g["lt"], role=g["role"], succ=g["succ"],
                            n_nodes=g["n_nodes"])
        os.replace(gfn + ".tmp.npz", gfn)
        json.dump(dict(camp_meta=g["camp_meta"], camp_days=g["camp_days"]),
                  open(os.path.join(out, "graph_meta.json"), "w"))
    E = len(g["t"])
    info = dict(scenario=scenario, seed=seed, method=method, n_edges=E,
                n_nodes=int(g["n_nodes"]), build_s=t_build)
    arrays = {}
    if method == "baselines":
        t1 = time.process_time(); arrays["EdgeBank"] = B.edgebank(g, SPLIT)
        info["EdgeBank_score_s"] = time.process_time() - t1
        t1 = time.process_time(); F = B.streaming_features(g)
        info["features_s"] = time.process_time() - t1
        t1 = time.process_time(); arrays["IsoForest"] = B.iso_forest(g, F, SPLIT, seed=seed)
        info["IsoForest_s"] = time.process_time() - t1
        t1 = time.process_time(); arrays["LogReg"] = B.logreg_supervised(g, F, SPLIT, seed=seed)
        info["LogReg_s"] = time.process_time() - t1
    else:
        t1 = time.process_time()
        m = TR.train_model(g, seed=seed, variant=method, epochs=EPOCHS, lr=LR,
                           split_day=SPLIT, neg_mode="uniform")
        info["train_s"] = time.process_time() - t1
        info["n_train_edges"] = int(((g["t"] // 86400).astype(int) < SPLIT).sum())
        t1 = time.process_time()
        arrays["score"] = TR.score_stream(m, g)
        info["score_s"] = time.process_time() - t1
        info["us_per_edge_score"] = 1e6 * info["score_s"] / E
        info["params_used"] = m.n_params_used
        info["params_total"] = m.n_params_total
        info["state_bytes"] = state_bytes(m, g["n_nodes"])
        if method == "full" and scenario in ("base", "legacy"):
            # submitted-version identity ablation: zero the trained identity table
            # at inference only (no retraining) -- kept for comparison with no_id
            m.P.Eid.data[:] = 0.0
            arrays["knockout_noid"] = TR.score_stream(m, g)
    info["peak_rss_mb"] = rss_mb()
    info["rss_after_build_mb"] = rss0
    np.savez_compressed(fn + ".tmp.npz", **{k: v.astype(np.float64) for k, v in arrays.items()})
    json.dump(info, open(os.path.join(out, f"{method}.json"), "w"), indent=1)
    os.replace(fn + ".tmp.npz", fn)
    print("done", scenario, seed, method, {k: round(v, 1) for k, v in info.items()
                                           if isinstance(v, float)}, flush=True)


if __name__ == "__main__":
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "rev")
    main(sys.argv[1], sys.argv[2], sys.argv[3], os.path.abspath(root))
