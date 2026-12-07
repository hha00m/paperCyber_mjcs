"""Derive every number quoted in the revised manuscript, supplement and
response letter from results/rev_metrics.json (written by analyze.py).
Writes results/numbers_rev.json (scalar tokens) and results/tables_rev.json
(table rows). Prose references tokens only; the builder hard-errors on an
unknown token."""
import os, sys, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import collect, paired, get, SPLIT, TEST_DAYS

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.abspath(os.path.join(HERE, "..", "results"))
R, C = collect()
json.dump(dict(metrics=R, cost=C), open(os.path.join(RES, "rev_metrics.json"), "w"), default=float)
N, T = {}, {}

def f2(x): return f"{x:.2f}"
def f3(x): return f"{x:.3f}"
def ms(v, d=3): return f"{np.mean(v):.{d}f} ± {np.std(v, ddof=0):.{d}f}"

# ---------------- corpus (base, mean over seeds) ----------------
stats_ = []
for s in range(5):
    g = np.load(os.path.join(RES, "rev", "base", f"s{s}", "graph.npz"))
    day = (g["t"] // 86400).astype(int); te = day >= SPLIT
    camp_te = set(np.unique(g["camp"][te & (g["mal"] == 1)]))
    stats_.append(dict(E=len(day), tr=int((~te).sum()), te=int(te.sum()), mal=int(g["mal"].sum()),
                       te_mal=int(g["mal"][te].sum()), te_camp=len(camp_te),
                       days=int(day.max()) + 1))
for k in stats_[0]:
    v = [d[k] for d in stats_]
    N[f"corp_{k}_mean"] = f"{np.mean(v):,.0f}"
    N[f"corp_{k}_min"] = f"{min(v):,}"; N[f"corp_{k}_max"] = f"{max(v):,}"
N["corp_malpct"] = f"{100*np.mean([d['mal']/d['E'] for d in stats_]):.2f}"
N["corp_te_camp_total"] = str(sum(d["te_camp"] for d in stats_))
N["corp_s0_E"] = f"{stats_[0]['E']:,}"; N["corp_s0_tr"] = f"{stats_[0]['tr']:,}"
N["corp_s0_te"] = f"{stats_[0]['te']:,}"; N["corp_s0_te_mal"] = str(stats_[0]["te_mal"])
N["corp_s0_mal"] = str(stats_[0]["mal"])

# legacy corpus facts (submitted version)
gl = np.load(os.path.join(RES, "rev", "legacy", "s0", "graph.npz"))
dl = (gl["t"] // 86400).astype(int)
N["legacy_daymax"] = str(int(dl.max()))
N["legacy_ndays_denominator"] = str(int(dl.max()) - SPLIT + 1)
N["legacy_tr"] = f"{int((dl < SPLIT).sum()):,}"; N["legacy_te"] = f"{int((dl >= SPLIT).sum()):,}"
N["legacy_beyond27"] = f"{int((dl > 27).sum()):,}"

# ---------------- main table (base) ----------------
MAIN = [("EdgeBank", "EdgeBank (memorization)"), ("IsoForest", "Isolation Forest"),
        ("LogReg", "Logistic regression (supervised)†"), ("full", "Full TGN"),
        ("light", "ID+R (identity + recency)"), ("id_only", "ID-only")]
TAG = {"EdgeBank": "eb", "IsoForest": "iso", "LogReg": "lr", "full": "tgn", "light": "idr",
       "id_only": "ido", "no_memory": "nomem", "mean_pool": "mean", "no_graph": "noattn",
       "no_id": "noid", "knockout_noid": "ko"}
KEYS = [("auroc", "auroc"), ("auprc", "auprc"), ("rand_1.tpr", "tpr1"), ("rand_01.tpr", "tpr01"),
        ("rand_01.camp_det", "camp"), ("rand_01.fp_per_day", "fpd"), ("rand_01.alerts_per_day", "apd"),
        ("prec_at_50", "p50"), ("deploy_01.alerts_per_day", "dep_apd"), ("deploy_01.fpr", "dep_fpr"),
        ("deploy_01.tpr", "dep_tpr"), ("deploy_01.camp_det", "dep_camp"),
        ("cons_01.tpr", "cons_tpr01"), ("cons_01.camp_det", "cons_camp"),
        ("cons_01.alerts_per_day", "cons_apd")]
for m, tag in TAG.items():
    if m not in R["base"]:
        continue
    for key, kt in KEYS:
        _, v = get(R, "base", m, key)
        N[f"{tag}_{kt}"] = f3(v.mean()) if kt not in ("fpd", "apd", "dep_apd", "cons_apd") else f2(v.mean())
        N[f"{tag}_{kt}_sd"] = f3(v.std())
rows = []
for m, disp in MAIN:
    t = TAG[m]
    rows.append([disp, f"{N[t+'_auroc']} ± {N[t+'_auroc_sd']}", f"{N[t+'_auprc']} ± {N[t+'_auprc_sd']}",
                 N[t+"_tpr1"], N[t+"_tpr01"], f"{float(N[t+'_camp']):.2f}", N[t+"_fpd"], N[t+"_apd"]])
T["main"] = rows

# EdgeBank native operating point (flag every novel pair) & conservative rule
for key, kt in [("native_max.fpr", "nat_fpr"), ("native_max.tpr", "nat_tpr"),
                ("native_max.alerts_per_day", "nat_apd"), ("native_max.camp_det", "nat_camp"),
                ("native_max.fp_per_day", "nat_fpd")]:
    _, v = get(R, "base", "EdgeBank", key)
    N[f"eb_{kt}"] = f"{100*v.mean():.1f}" if kt == "nat_fpr" else (f2(v.mean()) if "apd" in kt or "fpd" in kt else f3(v.mean()))
N["auprc_ratio_tgn_eb"] = f"{float(N['tgn_auprc'])/float(N['eb_auprc']):.1f}"
N["auprc_ratio_idr_eb"] = f"{float(N['idr_auprc'])/float(N['eb_auprc']):.1f}"

# ---------------- legacy reconciliation (submitted numbers) ----------------
leg = {}
for m in ["EdgeBank", "IsoForest", "LogReg"]:
    seeds, fpr = get(R, "legacy", m, "native_max.fpr") if m == "EdgeBank" else (None, None)
    leg[m] = seeds
# submitted metric = threshold s >= q_0.999(neg) (ties included), alerts / 41 "days"
sub = json.load(open(os.path.join(HERE, "..", "submitted_version", "results_submitted.json")))
SR = sub["results"]
N["sub_eb_apd"] = f"{np.mean([d['alerts_per_day'] for d in SR['EdgeBank']]):.2f}"
N["sub_tgn_apd"] = f"{np.mean([d['alerts_per_day'] for d in SR['TGN (ours)']]):.2f}"
N["sub_eb_tpr01"] = f"{np.mean([d['tpr_at_01'] for d in SR['EdgeBank']]):.3f}"
leg_rows = []
for s in range(5):
    m = R["legacy"]["EdgeBank"][s]
    nat = m["native_max"]
    denom = int(N["legacy_ndays_denominator"])  # 41 in every seed? recomputed below
    g = np.load(os.path.join(RES, "rev", "legacy", f"s{s}", "graph.npz"))
    dd = (g["t"] // 86400).astype(int); denom = int(dd.max()) - SPLIT + 1
    alerts = nat["tp"] + nat["fp"]
    leg_rows.append(dict(seed=s, fpr=nat["fpr"], tp=nat["tp"], fp=nat["fp"], alerts=alerts,
                         denom=denom, sub_apd=alerts / denom, true_apd=alerts / TEST_DAYS,
                         rand_tpr=m["rand_01"]["tpr"], rand_apd=m["rand_01"]["alerts_per_day"],
                         sub_reported=SR["EdgeBank"][s]["alerts_per_day"]))
T["legacy_eb"] = leg_rows
N["leg_eb_fpr"] = f"{100*np.mean([r['fpr'] for r in leg_rows]):.1f}"
N["leg_eb_fpr_min"] = f"{100*min(r['fpr'] for r in leg_rows):.1f}"
N["leg_eb_fpr_max"] = f"{100*max(r['fpr'] for r in leg_rows):.1f}"
N["leg_eb_true_apd"] = f"{np.mean([r['true_apd'] for r in leg_rows]):.1f}"
N["leg_eb_rand_tpr"] = f"{np.mean([r['rand_tpr'] for r in leg_rows]):.3f}"
N["leg_eb_rand_apd"] = f"{np.mean([r['rand_apd'] for r in leg_rows]):.2f}"
assert all(abs(r["sub_apd"] - r["sub_reported"]) < 1e-9 for r in leg_rows), "legacy reconciliation mismatch"
# TGN legacy seed 0 true alerts
gl0 = np.load(os.path.join(RES, "rev", "legacy", "s0", "graph.npz")); dl0 = (gl0["t"] // 86400).astype(int)
sl0 = np.load(os.path.join(RES, "rev", "legacy", "s0", "full.npz"))["score"][dl0 >= SPLIT]
yl0 = gl0["mal"][dl0 >= SPLIT]
n_sub = int((sl0 >= np.quantile(sl0[yl0 == 0], 0.999)).sum())          # submitted rule
assert abs(n_sub / (int(dl0.max()) - SPLIT + 1) - SR["TGN (ours)"][0]["alerts_per_day"]) < 1e-9
N["leg_tgn_s0_alerts"] = str(n_sub)
N["leg_tgn_s0_true_apd"] = f"{n_sub/TEST_DAYS:.2f}"
N["sub_tgn_s0_apd"] = f"{SR['TGN (ours)'][0]['alerts_per_day']:.2f}"
N["sub_tgn_true_apd_mean"] = f"{np.mean([d['alerts_per_day'] for d in SR['TGN (ours)']])*int(N['legacy_ndays_denominator'])/TEST_DAYS:.2f}"

# ---------------- per-seed operating points (supplement) ----------------
ps = []
for m, disp in MAIN:
    for s in sorted(R["base"][m]):
        e = R["base"][m][s]; r = e["rand_01"]; c = e["cons_01"]
        ps.append([disp.replace("†", ""), s, f"{r['thr']:.6g}", f"{r['q']:.4f}" if r["q"] < 1 else "1",
                   f"{r['tp']:.2f}" if r["q"] not in (0.0, 1.0) else f"{r['tp']:.0f}",
                   f"{r['fp']:.2f}" if r["q"] not in (0.0, 1.0) else f"{r['fp']:.0f}",
                   f"{100*r['fpr']:.3f}", f"{r['camp_detected']:.2f}/{r['n_camp']}",
                   f"{r['alerts_per_day']:.2f}", f"{c['tp']:.0f}", f"{c['fp']:.0f}",
                   f"{c['camp_detected']:.0f}/{c['n_camp']}", e["n_pos"], e["n_neg"]])
T["per_seed"] = ps
# EdgeBank tie block facts
eb_tie = [R["base"]["EdgeBank"][s]["native_max"]["fpr"] for s in range(5)]
N["eb_novel_benign_pct_min"] = f"{100*min(eb_tie):.1f}"; N["eb_novel_benign_pct_max"] = f"{100*max(eb_tie):.1f}"
N["eb_q_mean"] = f"{np.mean([R['base']['EdgeBank'][s]['rand_01']['q'] for s in range(5)]):.4f}"

# ---------------- ablation + paired + cost ----------------
ABL = [("full", "Full TGN (attention + GRU + identity)"), ("mean_pool", "− attention → time-decayed mean"),
       ("no_graph", "− neighbour aggregation"), ("no_memory", "− GRU memory"),
       ("no_id", "− identity (retrained)"), ("knockout_noid", "− identity (zeroed at test, as submitted)"),
       ("light", "ID+R: − attention − GRU"), ("id_only", "ID-only: − neighbours − GRU")]
PM = [("auprc", "auprc"), ("rand_1.tpr", "tpr1"), ("rand_01.tpr", "tpr01"), ("rand_01.camp_det", "camp"),
      ("auroc", "auroc"), ("prec_at_50", "p50")]
PAIR = {}
for m, _ in ABL[1:]:
    if m not in R["base"]:
        continue
    PAIR[m] = {}
    for key, kt in PM:
        _, a = get(R, "base", "full", key); _, b = get(R, "base", m, key)
        PAIR[m][kt] = paired(a, b)
        p = PAIR[m][kt]
        t = TAG[m]
        N[f"d_{t}_{kt}"] = f"{p['mean']:+.3f}"
        N[f"d_{t}_{kt}_lo"] = f"{p['ci95'][0]:+.3f}"; N[f"d_{t}_{kt}_hi"] = f"{p['ci95'][1]:+.3f}"
        N[f"d_{t}_{kt}_lo90"] = f"{p['ci90'][0]:+.3f}"; N[f"d_{t}_{kt}_hi90"] = f"{p['ci90'][1]:+.3f}"
        N[f"d_{t}_{kt}_wins"] = str(p["wins"]); N[f"d_{t}_{kt}_p"] = f"{p['wilcoxon_p']:.4f}"
        N[f"d_{t}_{kt}_perm"] = f"{p['perm_p']:.4f}"
json.dump(PAIR, open(os.path.join(RES, "paired_base.json"), "w"), indent=1)

def cost(sc, m):
    I = C[sc][m]
    tr = np.mean([I[s]["train_s"] for s in I]); us = np.mean([I[s]["us_per_edge_score"] for s in I])
    pu = I[0]["params_used"]; sb = I[0]["state_bytes"]; rss = np.mean([I[s]["peak_rss_mb"] for s in I])
    ntr = np.mean([I[s]["n_train_edges"] for s in I])
    return dict(train_s=tr, us=us, params=pu, state_kb=sb / 1024, rss=rss,
                us_train_edge_epoch=1e6 * tr / (ntr * 7))
abl_rows = []
for m, disp in ABL:
    if m not in R["base"]:
        continue
    _, ap = get(R, "base", m, "auprc"); _, t01 = get(R, "base", m, "rand_01.tpr")
    _, cp = get(R, "base", m, "rand_01.camp_det")
    if m == "full":
        dcell = "—"
    else:
        p = PAIR[m]["auprc"]; dcell = f"{p['mean']:+.3f} [{p['ci95'][0]:+.3f}, {p['ci95'][1]:+.3f}] ({p['wins']}/5)"
    cm = "full" if m == "knockout_noid" else m
    if cm in C["base"]:
        cc = cost("base", cm)
        cstr = [f"{cc['train_s']:.0f}", f"{cc['us']:.0f}", f"{cc['params']:,}", f"{cc['state_kb']:.0f}"]
        if m == "knockout_noid":
            cstr = ["(full)"] * 4
    else:
        cstr = ["—"] * 4
    abl_rows.append([disp, f"{ap.mean():.3f} ± {ap.std():.3f}", f"{t01.mean():.3f}", f"{cp.mean():.2f}", dcell] + cstr)
T["ablation"] = abl_rows
for m in ["full", "light", "id_only", "no_memory", "mean_pool", "no_graph", "no_id"]:
    if m in C["base"]:
        cc = cost("base", m); t = TAG[m]
        N[f"{t}_train_s"] = f"{cc['train_s']:.0f}"; N[f"{t}_us"] = f"{cc['us']:.0f}"
        N[f"{t}_params"] = f"{cc['params']:,}"; N[f"{t}_state_kb"] = f"{cc['state_kb']:.0f}"
        N[f"{t}_rss"] = f"{cc['rss']:.0f}"
for t in ["idr", "ido"]:
    if f"{t}_train_s" in N:
        N[f"{t}_train_speedup"] = f"{float(N['tgn_train_s'])/float(N[t+'_train_s']):.1f}"
        N[f"{t}_score_speedup"] = f"{float(N['tgn_us'])/float(N[t+'_us']):.1f}"
        N[f"{t}_param_frac"] = f"{100*int(N[t+'_params'].replace(',',''))/int(N['tgn_params'].replace(',','')):.0f}"
bl = C["base"]["baselines"]
N["eb_us"] = f"{1e6*np.mean([bl[s]['EdgeBank_score_s']/bl[s]['n_edges'] for s in bl]):.1f}"

# ---------------- scope ----------------
SCOPE = [("base", "Base enterprise"), ("hosts_small", "Hosts: small (100 users / 150 hosts)"),
         ("hosts_large", "Hosts: large (360 users / 520 hosts)"),
         ("onboard_none", "Onboarding: none"), ("onboard_high", "Onboarding: high (35/week, persistent)"),
         ("traffic_drift", "Traffic: work-set drift (15%/week)"),
         ("traffic_bursty", "Traffic: bursty / weekends / night shift"),
         ("attack_stealthy", "Attack: stealthy only"), ("attack_spray", "Attack: spraying only"),
         ("attack_smash", "Attack: smash-and-grab only"),
         ("attack_mimicry", "Attack: mimicry (popular targets)")]
SM = ["EdgeBank", "IsoForest", "LogReg", "full", "light", "id_only"]
scope_rows, scope_full = [], []
allpairs = {"light": [], "id_only": [], "eb": [], "idr_eb": []}
for sc, disp in SCOPE:
    if sc not in R or not all(m in R[sc] and len(R[sc][m]) == 5 for m in SM):
        continue
    vals = {m: get(R, sc, m, "auprc")[1] for m in SM}
    t01 = {m: get(R, sc, m, "rand_01.tpr")[1] for m in SM}
    cmp_ = {m: get(R, sc, m, "rand_01.camp_det")[1] for m in SM}
    pl = paired(vals["full"], vals["light"]); pi = paired(vals["full"], vals["id_only"])
    pe = paired(vals["EdgeBank"], vals["full"])
    allpairs["light"] += list(vals["light"] - vals["full"])
    allpairs["id_only"] += list(vals["id_only"] - vals["full"])
    allpairs["eb"] += list(vals["full"] - vals["EdgeBank"])
    allpairs["idr_eb"] += list(vals["light"] - vals["EdgeBank"])
    g = np.load(os.path.join(RES, "rev", sc, "s0", "graph.npz"))
    scope_rows.append(dict(sc=sc, disp=disp, auprc={m: [float(vals[m].mean()), float(vals[m].std())] for m in SM},
                           tpr01={m: float(t01[m].mean()) for m in SM},
                           camp={m: float(cmp_[m].mean()) for m in SM},
                           d_light=pl, d_idonly=pi, d_tgn_eb=pe,
                           n_edges=int(np.mean([C[sc]["baselines"][s]["n_edges"] for s in range(5)]))))
T["scope"] = scope_rows
N["n_scope"] = str(len(scope_rows))
for r in scope_rows:
    sc = r["sc"]
    for m in SM:
        N[f"sc_{sc}_{TAG[m]}_auprc"] = f"{r['auprc'][m][0]:.3f}"
        N[f"sc_{sc}_{TAG[m]}_tpr01"] = f"{r['tpr01'][m]:.2f}"
        N[f"sc_{sc}_{TAG[m]}_camp"] = f"{r['camp'][m]:.2f}"
    for key, lab in [("d_light", "didr"), ("d_idonly", "dido"), ("d_tgn_eb", "dtgneb")]:
        p = r[key]
        N[f"sc_{sc}_{lab}"] = f"{p['mean']:+.3f}"; N[f"sc_{sc}_{lab}_wins"] = str(p["wins"])
        N[f"sc_{sc}_{lab}_lo"] = f"{p['ci95'][0]:+.3f}"; N[f"sc_{sc}_{lab}_hi"] = f"{p['ci95'][1]:+.3f}"
if scope_rows:
    dl = [r["d_light"]["mean"] for r in scope_rows]; di = [r["d_idonly"]["mean"] for r in scope_rows]
    de = [r["d_tgn_eb"]["mean"] for r in scope_rows]
    N["n_sc_idr_pos"] = str(sum(x > 0 for x in dl)); N["n_sc_ido_pos"] = str(sum(x > 0 for x in di))
    N["n_sc_tgneb_pos"] = str(sum(x > 0 for x in de))
    N["n_sc_idr_ci_pos"] = str(sum(r["d_light"]["ci95"][0] > 0 for r in scope_rows))
    N["n_sc_idr_ci_neg"] = str(sum(r["d_light"]["ci95"][1] < 0 for r in scope_rows))
    N["n_sc_ido_ci_pos"] = str(sum(r["d_idonly"]["ci95"][0] > 0 for r in scope_rows))
    N["n_sc_ido_ci_neg"] = str(sum(r["d_idonly"]["ci95"][1] < 0 for r in scope_rows))
    N["min_sc_didr"] = f"{min(dl):+.3f}"; N["max_sc_didr"] = f"{max(dl):+.3f}"
    lab_free = ["EdgeBank", "IsoForest", "full", "light", "id_only"]
    lrv = [r["auprc"]["LogReg"][0] for r in scope_rows]
    N["sc_lr_min"] = f"{min(lrv):.2f}"; N["sc_lr_max"] = f"{max(lrv):.2f}"
    N["n_sc_tgneb_ci0"] = str(sum(r["d_tgn_eb"]["ci95"][0] <= 0 for r in scope_rows))
    N["sc_tgneb_ci0_names"] = ", ".join(r["disp"].split(" (")[0].lower() for r in scope_rows if r["d_tgn_eb"]["ci95"][0] <= 0)
    N["n_sc_ido_gt_eb"] = str(sum(r["auprc"]["id_only"][0] > r["auprc"]["EdgeBank"][0] for r in scope_rows))
    N["n_sc_idr_gt_eb"] = str(sum(r["auprc"]["light"][0] > r["auprc"]["EdgeBank"][0] for r in scope_rows))
    N["n_sc_ido_best"] = str(sum(max(lab_free, key=lambda m: r["auprc"][m][0]) == "id_only" for r in scope_rows))

def cluster_boot(diffs_by_sc, B=20000, seed=0):
    rng = np.random.default_rng(seed); arr = np.array(diffs_by_sc)  # (S,5)
    S = arr.shape[0]; out = np.empty(B)
    for b in range(B):
        idx = rng.integers(0, S, S)
        sub = arr[idx]; cols = rng.integers(0, sub.shape[1], sub.shape)
        out[b] = np.take_along_axis(sub, cols, 1).mean()
    return np.percentile(out, [2.5, 97.5])
def seed_block_boot(diffs_by_sc, B=20000, seed=1):
    rng = np.random.default_rng(seed); arr = np.array(diffs_by_sc); out = np.empty(B)
    for b in range(B):
        idx = rng.integers(0, arr.shape[1], arr.shape[1])     # same seeds for every scenario
        out[b] = arr[:, idx].mean()
    return np.percentile(out, [2.5, 97.5])
if scope_rows:
    for key, lab in [("light", "idr"), ("id_only", "ido"), ("eb", "tgneb"), ("idr_eb", "idreb")]:
        d = np.array(allpairs[key]).reshape(len(scope_rows), 5)
        lo1, hi1 = cluster_boot(d); lo2, hi2 = seed_block_boot(d)
        lo, hi = min(lo1, lo2), max(hi1, hi2)     # conservative envelope
        N[f"pool_{lab}_mean"] = f"{d.mean():+.3f}"; N[f"pool_{lab}_lo"] = f"{lo:+.3f}"; N[f"pool_{lab}_hi"] = f"{hi:+.3f}"
        N[f"pool_{lab}_wins"] = str(int((d > 0).sum())); N[f"pool_{lab}_n"] = str(d.size)
        N[f"pool_{lab}_sc_wins"] = str(int((d.mean(1) > 0).sum()))
json.dump(N, open(os.path.join(RES, "numbers_rev.json"), "w"), indent=1)
json.dump(T, open(os.path.join(RES, "tables_rev.json"), "w"), indent=1, default=float)
print(json.dumps(N, indent=0)[:6000])
