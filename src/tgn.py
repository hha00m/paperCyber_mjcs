"""Temporal Graph Network for authentication-edge anomaly scoring.

Per-node memory (GRU-updated) + temporal-attention embedding over recent
neighbours + a link decoder trained self-supervised by temporal link
prediction. At inference an edge's anomaly score is 1 - p(edge): a logon to
a host pair the network's temporal structure makes unlikely scores high.

No BPTT across the stream: memory is stored as detached numpy and fed as
constant leaves each step, exactly as TGN detaches memory between batches.
Gradients flow through: the current message->GRU update, the attention
embedding (over detached neighbour memories) and the decoder.
"""
import numpy as np
from autograd import T, concat, xavier

N_LT = 5           # logon types
EDGE_FEAT = N_LT + 1 + 3   # onehot(logon) + success + onehot(role) = 9


def time_encoding_matrix(dim, rng):
    # fixed log-spaced frequencies over minutes..weeks (Δt given in hours)
    freqs = np.logspace(-2, 1.2, dim)   # ~0.01 .. ~16 cycles/hour range
    phase = rng.uniform(0, np.pi, dim)
    return freqs, phase


def phi_time(dt_hours, freqs, phase):
    # dt_hours: (B,) -> (B, dim) cos features, bounded, non-trainable
    x = np.outer(dt_hours, freqs) + phase[None, :]
    return np.cos(x)


class Params:
    def __init__(self, rng, d_mem=32, d_time=8, d_emb=32, d_hid=32, n_nodes=1, d_id=16):
        self.d_mem, self.d_time, self.d_emb, self.d_id = d_mem, d_time, d_hid, d_id
        self.Eid = T(rng.normal(0, 0.1, size=(n_nodes, d_id)))
        z = lambda a, b: T(xavier(rng, a, b))
        zb = lambda b: T(np.zeros((1, b)))
        # ---- GRU memory update: input m = [mem_self, mem_other, edge_feat, phi_dt]
        d_msg = d_mem + d_mem + EDGE_FEAT + d_time
        self.Wz = z(d_msg, d_mem); self.Uz = z(d_mem, d_mem); self.bz = zb(d_mem)
        self.Wr = z(d_msg, d_mem); self.Ur = z(d_mem, d_mem); self.br = zb(d_mem)
        self.Wh = z(d_msg, d_mem); self.Uh = z(d_mem, d_mem); self.bh = zb(d_mem)
        # ---- temporal attention embedding
        d_key = EDGE_FEAT + d_time + d_mem     # neighbour key/value raw dim
        self.Wq = z(d_mem + d_time, d_hid)
        self.Wk = z(d_key, d_hid)
        self.Wv = z(d_key, d_hid)
        self.Wo = z(d_hid + d_mem + d_id, d_emb); self.bo = zb(d_emb)
        # ---- decoder MLP on [z_i, z_j]
        self.Wd1 = z(2 * d_emb, d_hid); self.bd1 = zb(d_hid)
        self.Wd2 = z(d_hid, 1); self.bd2 = zb(1)

    def tensors(self):
        return [v for v in self.__dict__.values() if isinstance(v, T)]


def edge_feature_vec(lt, succ, role):
    v = np.zeros(EDGE_FEAT)
    v[lt] = 1.0
    v[N_LT] = succ
    v[N_LT + 1 + role] = 1.0
    return v


class TGN:
    def __init__(self, n_nodes, seed=0, d_mem=32, d_time=8, d_emb=32,
                 K=10, variant="full", d_id=16):
        self.n = n_nodes
        self.rng = np.random.default_rng(seed)
        self.P = Params(self.rng, d_mem, d_time, d_emb, n_nodes=n_nodes, d_id=d_id)
        self.d_id = d_id
        self.d_mem, self.d_time, self.K = d_mem, d_time, K
        self.variant = variant
        # component switches; variants: full | no_memory | no_graph | mean_pool |
        # no_id | light (identity + recency: mean-pool, no GRU) | id_only
        VAR = {"full": (True, "attn", True), "no_memory": (False, "attn", True),
               "no_graph": (True, "none", True), "mean_pool": (True, "mean", True),
               "no_id": (True, "attn", False), "light": (False, "mean", True),
               "id_only": (False, "none", True)}
        self.use_memory, self.agg, self.use_id = VAR[variant]
        self.freqs, self.phase = time_encoding_matrix(d_time, self.rng)
        self.reset_state()

    def reset_state(self):
        self.mem = np.zeros((self.n, self.d_mem))
        self.last_t = np.zeros(self.n)          # seconds
        # recent-neighbour store: per node list of (nbr, t, edge_feat)
        self.nbr = [[] for _ in range(self.n)]

    # ---------- embedding ----------
    def embed(self, node, t, P):
        """Temporal-attention embedding of `node` at time t as a T-graph node.
        Returns a T of shape (1, d_emb). Neighbour memories are detached."""
        mem_self = T(self.mem[node:node + 1].copy(), req=False)
        if self.variant == "no_graph":
            # z = ReLU(Wo[mem, 0])  -> memory only, no neighbours
            pad = T(np.zeros((1, P.Wo.data.shape[0] - self.d_mem)), req=False)
            h = concat([pad, mem_self]) @ P.Wo + P.bo
            return h.relu()
        nb = self.nbr[node][-self.K:]
        if len(nb) == 0:
            agg = T(np.zeros((1, P.Wv.data.shape[1])), req=False)
        else:
            nbr_ids = np.array([x[0] for x in nb])
            dts = (t - np.array([x[1] for x in nb])) / 3600.0
            ef = np.stack([x[2] for x in nb])
            phit = phi_time(dts, self.freqs, self.phase)
            nbr_mem = self.mem[nbr_ids]                     # (k,d_mem) detached
            key_raw = T(np.concatenate([ef, phit, nbr_mem], axis=1), req=False)
            V = key_raw @ P.Wv                              # (k, d_hid)
            if self.variant == "mean_pool":
                # time-decayed mean instead of attention (ablation)
                w = np.exp(-dts / 24.0); w = w / (w.sum() + 1e-9)
                agg = (V * T(w[:, None], req=False)).sum(axis=0, keepdims=True)
            else:
                q_raw = concat([mem_self, T(phi_time(np.array([0.0]),
                                self.freqs, self.phase), req=False)])
                Q = q_raw @ P.Wq                            # (1,d_hid)
                Kk = key_raw @ P.Wk                         # (k,d_hid)
                scores = (Q @ Kk_T(Kk)) * (1.0 / np.sqrt(P.Wk.data.shape[1]))
                a = scores.softmax(axis=1)                  # (1,k)
                agg = a @ V                                 # (1,d_hid)
        h = concat([agg, mem_self]) @ P.Wo + P.bo
        return h.relu()


    def embed_with(self, node, t, mem_self, P):
        """Embedding of `node` using a provided (possibly grad-carrying) memory T."""
        if self.use_id:
            idv = P.Eid.gather(np.array([node]))
        else:
            idv = T(np.zeros((1, self.d_id)), req=False)
        if self.agg == "none":
            pad = T(np.zeros((1, P.Wo.data.shape[0] - self.d_mem - self.d_id)), req=False)
            return (concat([pad, mem_self, idv]) @ P.Wo + P.bo).relu()
        nb = self.nbr[node][-self.K:]
        if len(nb) == 0:
            agg = T(np.zeros((1, P.Wv.data.shape[1])), req=False)
        else:
            nbr_ids = np.array([x[0] for x in nb])
            dts = (t - np.array([x[1] for x in nb])) / 3600.0
            ef = np.stack([x[2] for x in nb])
            phit = phi_time(dts, self.freqs, self.phase)
            nbr_mem = self.mem[nbr_ids]
            key_raw = T(np.concatenate([ef, phit, nbr_mem], axis=1), req=False)
            V = key_raw @ P.Wv
            if self.agg == "mean":
                w = np.exp(-dts / 24.0); w = w / (w.sum() + 1e-9)
                agg = (V * T(w[:, None], req=False)).sum(axis=0, keepdims=True)
            else:
                q_raw = concat([mem_self, T(phi_time(np.array([0.0]), self.freqs, self.phase), req=False)])
                Q = q_raw @ P.Wq
                Kk = key_raw @ P.Wk
                scores = (Q @ Kk_T(Kk)) * (1.0 / np.sqrt(P.Wk.data.shape[1]))
                a = scores.softmax(axis=1)
                agg = a @ V
        return (concat([agg, mem_self, idv]) @ P.Wo + P.bo).relu()

    def score_pair(self, zi, zj, P):
        h = (concat([zi, zj]) @ P.Wd1 + P.bd1).relu()
        return h @ P.Wd2 + P.bd2                            # logit (1,1)

    # ---------- memory update (one detached GRU step) ----------
    def update_memory(self, i, j, t, efeat, P, grads=True):
        for a, b in ((i, j), (j, i)):
            dt = (t - self.last_t[a]) / 3600.0
            phit = phi_time(np.array([dt]), self.freqs, self.phase)
            mem_a = T(self.mem[a:a + 1].copy(), req=grads)
            mem_b = T(self.mem[b:b + 1].copy(), req=False)
            msg = T(np.concatenate([[np.concatenate([efeat, phit[0]])]], axis=0), req=False)
            m = concat([mem_a, mem_b, msg])                 # (1, d_msg)
            if self.variant == "no_memory":
                # memory frozen at zero: skip update entirely
                new = mem_a
            else:
                zt = (m @ P.Wz + mem_a @ P.Uz + P.bz).sigmoid()
                rt = (m @ P.Wr + mem_a @ P.Ur + P.br).sigmoid()
                htil = (m @ P.Wh + (rt * mem_a) @ P.Uh + P.bh).tanh()
                new = (T(np.ones((1, self.d_mem)), req=False) - zt) * mem_a + zt * htil
            self.mem[a] = new.data[0]
        # neighbour store (both directions)
        self.nbr[i].append((j, t, efeat)); self.nbr[j].append((i, t, efeat))
        if len(self.nbr[i]) > 4 * self.K: self.nbr[i] = self.nbr[i][-4 * self.K:]
        if len(self.nbr[j]) > 4 * self.K: self.nbr[j] = self.nbr[j][-4 * self.K:]
        self.last_t[i] = t; self.last_t[j] = t


def Kk_T(Kk):
    # transpose a (k,h) T to (h,k) as a constant view for Q@K^T
    out = T(Kk.data.T, (Kk,))
    def bw():
        Kk._acc(out.grad.T)
    out._backward = bw
    return out
