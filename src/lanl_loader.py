"""Loader for the real LANL 2015 authentication corpus, emitting the same graph
dictionary as prep.build_graph so the model and baselines run unchanged.

The LANL 'auth.txt' lines are:
  time,src_user@domain,dst_user@domain,src_comp,dst_comp,auth_type,logon_type,
  auth_orientation,success/failure
'redteam.txt' lines are: time,user@domain,src_comp,dst_comp  (the malicious set).

Data are NOT redistributed here; obtain them from https://csr.lanl.gov/data/cyber1/
(registration required). This loader is provided for readers with access.
"""
import gzip, numpy as np

LOGON_MAP = {"Interactive": 0, "Network": 1, "RemoteInteractive": 2,
             "Service": 3, "Batch": 4}


def _open(path):
    return gzip.open(path, "rt") if path.endswith(".gz") else open(path, "r")


def load_lanl(auth_path, redteam_path, max_events=None, day_cap=None):
    # red-team edges: (time, src_comp, dst_comp) tuples
    red = set()
    with _open(redteam_path) as f:
        for line in f:
            p = line.strip().split(",")
            if len(p) >= 4:
                red.add((int(p[0]), p[2], p[3]))
    hid = {}; rows = []
    def nid(h):
        if h not in hid:
            hid[h] = len(hid)
        return hid[h]
    with _open(auth_path) as f:
        for k, line in enumerate(f):
            p = line.strip().split(",")
            if len(p) < 9:
                continue
            t = int(p[0])
            if day_cap and t > day_cap * 86400:
                break
            sc, dc = p[3], p[4]
            if sc == dc:
                continue
            lt = LOGON_MAP.get(p[6], 1)
            succ = 1.0 if p[8].lower().startswith("succ") else 0.0
            role = 1 if p[1].lower().startswith("admin") else 0   # coarse
            mal = 1 if (t, sc, dc) in red else 0
            rows.append((t, nid(sc), nid(dc), lt, succ, role, mal))
            if max_events and len(rows) >= max_events:
                break
    rows.sort(key=lambda r: r[0])
    arr = lambda i, dt: np.array([r[i] for r in rows], dtype=dt)
    return dict(t=arr(0, float), src=arr(1, np.int64), dst=arr(2, np.int64),
                lt=arr(3, np.int64), succ=arr(4, float), role=arr(5, np.int64),
                mal=arr(6, np.int64), n_nodes=len(hid),
                camp_days=[], total_mal_events=int(sum(r[6] for r in rows)))


if __name__ == "__main__":
    import sys
    g = load_lanl(sys.argv[1], sys.argv[2], day_cap=int(sys.argv[3]) if len(sys.argv) > 3 else None)
    print("edges", len(g["t"]), "nodes", g["n_nodes"], "malicious", int(g["mal"].sum()))
