"""Non-temporal and simple-temporal baselines for auth-edge anomaly scoring."""
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler


def streaming_features(g):
    """Per-edge features computable online from strictly-earlier events."""
    E = len(g["t"]); N = g["n_nodes"]
    out_deg = np.zeros(N); in_deg = np.zeros(N)
    pair_cnt = {}; pair_last = {}; node_last = np.zeros(N)
    src_seen = np.zeros(N, bool); dst_seen = np.zeros(N, bool)
    F = []
    for k in range(E):
        i, j, t = int(g["src"][k]), int(g["dst"][k]), float(g["t"][k])
        key = (i, j)
        pc = pair_cnt.get(key, 0)
        dt_pair = (t - pair_last[key]) / 3600.0 if key in pair_last else 1e6
        hour = (t % 86400) / 3600.0
        feat = [out_deg[i], in_deg[j], pc, np.log1p(dt_pair),
                np.sin(2*np.pi*hour/24), np.cos(2*np.pi*hour/24),
                float(g["lt"][k]), g["succ"][k], float(g["role"][k]),
                float(pc == 0), float(not src_seen[i]), float(not dst_seen[j]),
                np.log1p(t - node_last[i] if node_last[i] else 1e6)/1.0]
        F.append(feat)
        # update
        out_deg[i] += 1; in_deg[j] += 1
        pair_cnt[key] = pc + 1; pair_last[key] = t
        node_last[i] = t; node_last[j] = t
        src_seen[i] = True; dst_seen[j] = True
    return np.array(F)


def edgebank(g, split_day, window_hours=None):
    """Memorisation baseline (Poursafaei): anomaly=1 if (src,dst) not seen
    (within an optional sliding window) in the past, else recency score."""
    E = len(g["t"]); day = (g["t"] // 86400).astype(int)
    seen = {}; sc = np.zeros(E)
    for k in range(E):
        i, j, t = int(g["src"][k]), int(g["dst"][k]), float(g["t"][k])
        key = (i, j); last = seen.get(key)
        if last is None:
            sc[k] = 1.0
        elif window_hours is not None and (t - last) > window_hours * 3600:
            sc[k] = 1.0
        else:
            sc[k] = 0.0
        seen[key] = t
    return sc


def iso_forest(g, F, split_day, seed=0):
    day = (g["t"] // 86400).astype(int)
    tr = day < split_day
    sca = StandardScaler().fit(F[tr])
    Fs = sca.transform(F)
    clf = IsolationForest(n_estimators=200, contamination="auto",
                          random_state=seed).fit(Fs[tr])
    return -clf.score_samples(Fs)   # higher = more anomalous


def logreg_supervised(g, F, split_day, seed=0):
    """Supervised reference: trained on labelled train-window campaign edges."""
    day = (g["t"] // 86400).astype(int); tr = day < split_day
    sca = StandardScaler().fit(F[tr]); Fs = sca.transform(F)
    y = g["mal"]
    if y[tr].sum() == 0:
        return np.zeros(len(F))
    clf = LogisticRegression(max_iter=1000, class_weight="balanced",
                             random_state=seed).fit(Fs[tr], y[tr])
    return clf.predict_proba(Fs)[:, 1]
