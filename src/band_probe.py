"""Diagnose the constant-score band visible in Fig. 2(b,c): retrain ID+R seed 0
(deterministic), confirm it reproduces the stored scores, and check whether
banded edges are those for which the decoder's hidden layer is fully inactive."""
import sys, numpy as np
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), ))
from run_job import sim_config
from prep import build_graph
import train as TR
from autograd import concat

g = build_graph(sim_config('base', 0))
m = TR.train_model(g, seed=0, variant='light', epochs=7, lr=8e-3, split_day=14, neg_mode='uniform')
efeats = TR.make_efeats(g); m.reset_state(); pend = [None] * g['n_nodes']
sc = np.zeros(len(g['t'])); dead = np.zeros(len(g['t']), bool); za = np.zeros((len(g['t']), 2))
for k in range(len(g['t'])):
    i, j, t = int(g['src'][k]), int(g['dst'][k]), float(g['t'][k]); ef = efeats[k]
    mi = TR.apply_pending(m, i, pend); mj = TR.apply_pending(m, j, pend)
    zi = m.embed_with(i, t, mi, m.P); zj = m.embed_with(j, t, mj, m.P)
    h = (concat([zi, zj]) @ m.P.Wd1 + m.P.bd1).relu()
    sc[k] = 1 - m.score_pair(zi, zj, m.P).sigmoid().data.item()
    dead[k] = (h.data > 0).sum() == 0; za[k] = [(zi.data > 0).sum(), (zj.data > 0).sum()]
    TR.commit(m, i, mi); TR.commit(m, j, mj); TR.set_pending(m, i, j, t, ef, pend)
    m.nbr[i].append((j, t, ef)); m.nbr[j].append((i, t, ef)); TR.trim(m, i); TR.trim(m, j)
    m.last_t[i] = t; m.last_t[j] = t
ref = np.load(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'results', 'rev', 'base', 's0', 'light.npz'))['score']
print('max |diff| vs stored scores:', np.abs(sc - ref).max())
te = (g['t'] // 86400) >= 14
vals, cnt = np.unique(sc[te], return_counts=True); mode = vals[cnt.argmax()]
band = np.isclose(sc, mode, atol=1e-12) & te
print('band score', mode, 'edges in band (test)', band.sum(), 'malicious in band', g['mal'][band].sum())
print('decoder hidden layer fully inactive: in band', dead[band].mean(), ' outside band (test)', dead[te & ~band].mean())
print('active units src/dst embedding in band', za[band].mean(0), 'outside', za[te & ~band].mean(0))
print('dst is shared server in band', (g['dst'][band] < 25).mean(), 'outside', (g['dst'][te & ~band] < 25).mean())
print('role in band', np.bincount(g['role'][band], minlength=3), 'lt', np.bincount(g['lt'][band], minlength=5))
