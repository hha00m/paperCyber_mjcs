"""Turn the raw event stream into a host->host temporal graph (the
authentication graph). Nodes are computers; an edge (src_host,dst_host,t)
carries the acting user's role, the logon type and success as features.
Same-host interactive logons are self-loops and are dropped from the graph."""
import numpy as np
from simulate import EnterpriseSim, SimConfig, LOGON_TYPES

ROLE = {"regular": 0, "admin": 1, "service": 2}

def build_graph(cfg: SimConfig):
    sim = EnterpriseSim(cfg)
    ev, camp_days, total_mal = sim.generate()
    admins = set(sim.admins); svc = set(sim.service_accounts)
    hosts = sim.hosts
    hid = {h: i for i, h in enumerate(hosts)}
    lt_id = {l: i for i, l in enumerate(LOGON_TYPES)}
    rows = []
    for (t, u, sh, dh, lt, success, mal, camp) in ev:
        if sh == dh:
            continue  # self-loop, not a graph edge
        if sh not in hid or dh not in hid:
            continue
        role = ROLE["admin"] if u in admins else (ROLE["service"] if u in svc else ROLE["regular"])
        rows.append((t, hid[sh], hid[dh], lt_id[lt], success, role, mal, camp))
    rows.sort(key=lambda r: r[0])
    t = np.array([r[0] for r in rows])
    src = np.array([r[1] for r in rows], dtype=np.int64)
    dst = np.array([r[2] for r in rows], dtype=np.int64)
    lt = np.array([r[3] for r in rows], dtype=np.int64)
    succ = np.array([r[4] for r in rows], dtype=np.float64)
    role = np.array([r[5] for r in rows], dtype=np.int64)
    mal = np.array([r[6] for r in rows], dtype=np.int64)
    camp = np.array([r[7] for r in rows], dtype=np.int64)
    return dict(t=t, src=src, dst=dst, lt=lt, succ=succ, role=role, mal=mal, camp=camp,
                camp_meta=sim.camp_meta,
                n_nodes=len(hosts), camp_days=list(map(int, camp_days)),
                total_mal_events=int(total_mal))

if __name__ == "__main__":
    g = build_graph(SimConfig(seed=0, days=45, n_campaigns=12))
    E = len(g["t"]); m = g["mal"].sum()
    print(f"host-graph edges={E} malicious={m} frac={m/E:.5f}")
    print("nodes", g["n_nodes"], "campaign_days", g["camp_days"])
    day = (g["t"]//86400).astype(int)
    import numpy as np
    for split_day in [20]:
        tr = day < split_day; te = day >= split_day
        print(f"split_day={split_day}: train_edges={tr.sum()} train_mal={g['mal'][tr].sum()} "
              f"test_edges={te.sum()} test_mal={g['mal'][te].sum()}")
