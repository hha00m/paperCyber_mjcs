import numpy as np, time
from autograd import T, concat
from tgn import TGN, edge_feature_vec, phi_time

def bce_with_logits(logit, y):   # logit,(1,1) T ; y scalar 0/1
    # -[y*log s + (1-y)*log(1-s)], numerically stable
    p = logit.sigmoid()
    eps = 1e-7
    pc = T(np.clip(p.data, eps, 1 - eps), (p,))
    def bw():
        p._acc(out.grad * (pc.data - 0) / 0.0 if False else out.grad * np.ones_like(pc.data))
    # simpler: build loss algebraically
    yT = T(np.array([[y]]), req=False)
    one = T(np.ones((1, 1)), req=False)
    loss = -(yT * logT(p) + (one - yT) * logT(one - p))
    return loss

def logT(x):
    d = np.clip(x.data, 1e-7, 1.0)
    out = T(np.log(d), (x,))
    def bw():
        x._acc(out.grad / d)
    out._backward = bw
    return out

class Adam:
    def __init__(self, params, lr=3e-3):
        self.p = params; self.lr = lr
        self.m = [np.zeros_like(t.data) for t in params]
        self.v = [np.zeros_like(t.data) for t in params]
        self.t = 0
        self.used = set()
    def step(self):
        self.t += 1
        for i, tp in enumerate(self.p):
            if tp.grad is None: continue
            self.used.add(i)
            g = tp.grad
            self.m[i] = 0.9 * self.m[i] + 0.1 * g
            self.v[i] = 0.999 * self.v[i] + 0.001 * (g * g)
            mh = self.m[i] / (1 - 0.9 ** self.t)
            vh = self.v[i] / (1 - 0.999 ** self.t)
            tp.data -= self.lr * mh / (np.sqrt(vh) + 1e-8)
    def zero(self):
        for tp in self.p: tp.grad = None


def make_efeats(g):
    return [edge_feature_vec(int(g["lt"][k]), float(g["succ"][k]), int(g["role"][k]))
            for k in range(len(g["t"]))]


def train_model(g, seed=0, variant="full", epochs=3, batch=64, lr=3e-3, verbose=False, split_day=14, neg_mode="mix"):
    rng = np.random.default_rng(seed + 100)
    N = g["n_nodes"]
    efeats = make_efeats(g)
    day = (g["t"] // 86400).astype(int)
    train_idx = np.where(day < split_day)[0]
    model = TGN(N, seed=seed, variant=variant)
    opt = Adam(model.P.tensors(), lr=lr)

    for ep in range(epochs):
        model.reset_state()
        pend = [None] * N
        # stream train window in order, mini-batched
        losses = []
        b_losses = []
        for pos, k in enumerate(train_idx):
            i, j, t = int(g["src"][k]), int(g["dst"][k]), float(g["t"][k])
            ef = efeats[k]
            # apply pending messages (from strictly earlier events)
            mi = apply_pending(model, i, pend)
            mj = apply_pending(model, j, pend)
            zi = model.embed_with(i, t, mi, model.P)
            zj = model.embed_with(j, t, mj, model.P)
            # hard negative: half historical (a past dst of i, not current j), half uniform
            jn = None
            if neg_mode=="mix" and rng.random() < 0.5 and len(model.nbr[i]) > 0:
                cand = model.nbr[i][int(rng.integers(len(model.nbr[i])))][0]
                if cand != j and cand != i:
                    jn = int(cand)
            if jn is None:
                jn = int(rng.integers(N))
            zn = model.embed_with(jn, t, T(model.mem[jn:jn+1].copy(), req=False), model.P)
            lp = model.score_pair(zi, zj, model.P)
            ln = model.score_pair(zi, zn, model.P)
            b_losses.append(bce(lp, 1.0)); b_losses.append(bce(ln, 0.0))
            # write back updated memories (detached) & set new pending
            commit(model, i, mi); commit(model, j, mj)
            set_pending(model, i, j, t, ef, pend)
            model.nbr[i].append((j, t, ef)); model.nbr[j].append((i, t, ef))
            trim(model, i); trim(model, j)
            model.last_t[i] = t; model.last_t[j] = t
            if len(b_losses) >= 2 * batch or pos == len(train_idx) - 1:
                L = b_losses[0]
                for x in b_losses[1:]: L = L + x
                L = L * (1.0 / len(b_losses))
                opt.zero(); L.backward(); clip(opt.p, 5.0); opt.step()
                losses.append(L.data.item()); b_losses = []
        if verbose:
            print(f"  [{variant} s{seed}] epoch {ep+1}/{epochs} loss={np.mean(losses):.4f}")
    model.n_params_used = int(sum(opt.p[i].data.size for i in opt.used))
    model.n_params_total = int(sum(p.data.size for p in opt.p))
    return model


def apply_pending(model, node, pend):
    """Return a T memory for `node` after applying its pending message (if any)."""
    P = model.P
    mem_a = T(model.mem[node:node+1].copy(), req=True)
    if pend[node] is None or not model.use_memory:
        return mem_a
    m = T(pend[node][None, :], req=False)   # stored message vector
    zt = (m @ P.Wz + mem_a @ P.Uz + P.bz).sigmoid()
    rt = (m @ P.Wr + mem_a @ P.Ur + P.br).sigmoid()
    htil = (m @ P.Wh + (rt * mem_a) @ P.Uh + P.bh).tanh()
    one = T(np.ones((1, model.d_mem)), req=False)
    return (one - zt) * mem_a + zt * htil


def commit(model, node, memT):
    model.mem[node] = memT.data[0]


def set_pending(model, i, j, t, ef, pend):
    if not model.use_memory:
        return
    for a, b in ((i, j), (j, i)):
        dt = (t - model.last_t[a]) / 3600.0
        phit = phi_time(np.array([dt]), model.freqs, model.phase)[0]
        pend[a] = np.concatenate([model.mem[a], model.mem[b], ef, phit])


def trim(model, node):
    if len(model.nbr[node]) > 4 * model.K:
        model.nbr[node] = model.nbr[node][-4 * model.K:]


def clip(params, c):
    for tp in params:
        if tp.grad is not None:
            n = np.linalg.norm(tp.grad)
            if n > c: tp.grad *= c / n


def bce(logit, y):
    p = logit.sigmoid()
    yT = T(np.array([[y]]), req=False); one = T(np.ones((1, 1)), req=False)
    return -(yT * logT(p) + (one - yT) * logT(one - p))


# ---- inference: stream whole graph, score every edge (pre-update) ----
def score_stream(model, g):
    N = g["n_nodes"]
    efeats = make_efeats(g)
    model.reset_state()
    pend = [None] * N
    E = len(g["t"])
    scores = np.zeros(E)
    for k in range(E):
        i, j, t = int(g["src"][k]), int(g["dst"][k]), float(g["t"][k])
        ef = efeats[k]
        mi = apply_pending(model, i, pend); mj = apply_pending(model, j, pend)
        zi = model.embed_with(i, t, mi, model.P); zj = model.embed_with(j, t, mj, model.P)
        p = model.score_pair(zi, zj, model.P).sigmoid().data.item()
        scores[k] = 1.0 - p   # anomaly
        commit(model, i, mi); commit(model, j, mj)
        set_pending(model, i, j, t, ef, pend)
        model.nbr[i].append((j, t, ef)); model.nbr[j].append((i, t, ef))
        trim(model, i); trim(model, j)
        model.last_t[i] = t; model.last_t[j] = t
    return scores
