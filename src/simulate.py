"""
Enterprise authentication-log simulator.

Generates a stream of timestamped authentication events of the form
    (t, src_user, src_host, dst_host, logon_type, success)
for a synthetic Active-Directory-style enterprise, plus a small number of
red-team lateral-movement campaigns whose edges are labelled malicious.

The design goal is a HARD benign background: legitimate activity already
contains rare cross-host logons, admin sweeps, new-host onboarding and
service accounts, so that a detector cannot win just by flagging novelty.
All randomness is seeded; nothing here is real measured data.
"""
import numpy as np
from dataclasses import dataclass, field


@dataclass
class SimConfig:
    n_users: int = 240
    n_hosts: int = 400
    n_servers: int = 25          # shared servers many users touch
    n_admins: int = 12           # admin accounts with broad reach
    n_service: int = 8           # service accounts, machine-to-machine
    days: int = 30
    seed: int = 0
    # per-user daily interactive logon count (Poisson mean)
    user_daily_logons: float = 7.0
    server_touch_prob: float = 0.55   # chance a user session touches a server
    admin_daily_sweep: float = 1.2    # admin management sessions/day
    onboarding_per_week: float = 3.0  # new-host first-time logons (benign novelty)
    fail_rate: float = 0.04
    # red team
    n_campaigns: int = 6
    campaign_len: tuple = (5, 12)     # hops per campaign
    dwell_seconds: tuple = (120, 5400)
    # ---- revision additions (defaults reproduce the corrected base corpus) ----
    legacy_time_bug: bool = False     # True reproduces the submitted (buggy) timestamps
    onboarding_mode: str = "legacy"   # "legacy": <=1 one-off logon/day | "poisson": Poisson/day, new host joins work set
    drift_frac_per_week: float = 0.0  # fraction of regular users whose work set is redrawn each week
    bursty: bool = False              # heterogeneous per-user activity, weekends, night shift
    attack_styles: tuple = ("stealthy", "spray", "smash")
    attack_target: str = "random"     # "random" | "popular" (living-off-the-land mimicry)
    admin_escalation: bool = True


LOGON_TYPES = ["Interactive", "Network", "RemoteInteractive", "Service", "Batch"]


class EnterpriseSim:
    def __init__(self, cfg: SimConfig):
        self.cfg = cfg
        self.rng = np.random.default_rng(cfg.seed)
        c = cfg
        self.users = [f"U{i}" for i in range(c.n_users)]
        self.hosts = [f"C{i}" for i in range(c.n_hosts)]
        self.servers = self.hosts[: c.n_servers]           # C0..C24 shared
        self.admins = self.users[: c.n_admins]
        self.service_accounts = self.users[c.n_admins : c.n_admins + c.n_service]
        self.reg_users = self.users[c.n_admins + c.n_service :]
        # each regular user has a "home" workstation and a small work set
        self.home = {}
        self.workset = {}
        ws_hosts = self.hosts[c.n_servers :]               # non-server workstations
        for i, u in enumerate(self.reg_users):
            h = ws_hosts[i % len(ws_hosts)]
            self.home[u] = h
            k = self.rng.integers(1, 4)
            extra = list(self.rng.choice(ws_hosts, size=k, replace=False))
            self.workset[u] = list(dict.fromkeys([h] + extra))
        # admins reach a broad but fixed management scope
        self.admin_scope = {}
        for a in self.admins:
            k = self.rng.integers(25, 60)
            self.admin_scope[a] = list(self.rng.choice(self.hosts, size=k, replace=False))
        # service accounts: fixed machine->machine pairs
        self.service_edges = {}
        for s in self.service_accounts:
            k = self.rng.integers(3, 8)
            srcs = list(self.rng.choice(self.hosts, size=k, replace=False))
            dsts = list(self.rng.choice(self.servers, size=min(k, c.n_servers), replace=False))
            self.service_edges[s] = list(zip(srcs, dsts))
        self.DAY = 86400
        self.camp_counter = 0
        self.camp_meta = []
        if cfg.bursty:
            brng = np.random.default_rng(cfg.seed + 7919)   # separate stream
            self.activity = {u: float(brng.gamma(0.6, 1 / 0.6)) for u in self.reg_users}
            self.night = set(u for u in self.reg_users if brng.random() < 0.2)
        # popularity of destinations for mimicry: shared servers + other users' work sets
        self._pop = None

    def _emit(self, ev, t, u, sh, dh, lt, success, mal=0, camp=-1):
        ev.append((float(t), u, sh, dh, lt, int(success), int(mal), int(camp)))

    def _benign_day(self, ev, day):
        c = self.cfg
        base = day * self.DAY
        # regular users: interactive at home, network to their workset + servers
        weekend = c.bursty and (day % 7 in (5, 6))
        for u in self.reg_users:
            lam = c.user_daily_logons
            if c.bursty:
                lam = lam * self.activity[u] * (0.2 if weekend else 1.0)
            n = self.rng.poisson(lam)
            if n == 0:
                continue
            # working hours skew
            loc = self.DAY * (0.85 if (c.bursty and u in self.night) else 0.5)
            draws = self.rng.normal(loc=loc, scale=self.DAY * 0.12, size=n)
            if c.legacy_time_bug:
                # submitted version: clip applied before adding `base`, so every
                # user event of day d>0 collapsed onto t = 2*d*DAY (bug)
                times = base + np.sort(draws).clip(base, base + self.DAY)
            else:
                times = base + np.sort(draws).clip(0, self.DAY - 1)
            home = self.home[u]
            for t in times:
                self._emit(ev, t, u, home, home, "Interactive",
                           self.rng.random() > c.fail_rate)
                # reach into workset host
                if self.rng.random() < 0.5:
                    dh = self.rng.choice(self.workset[u])
                    if dh != home:
                        self._emit(ev, t + self.rng.integers(1, 300), u, home, dh,
                                   "Network", self.rng.random() > c.fail_rate)
                # touch a shared server (many users do -> hard negatives)
                if self.rng.random() < c.server_touch_prob:
                    sv = self.rng.choice(self.servers)
                    self._emit(ev, t + self.rng.integers(1, 600), u, home, sv,
                               "Network", self.rng.random() > c.fail_rate)
        # admins: broad management sweeps (benign cross-host fan-out)
        for a in self.admins:
            m = self.rng.poisson(c.admin_daily_sweep)
            for _ in range(m):
                t = base + self.rng.random() * self.DAY
                jump = self.hosts[0]  # admin jump box C0
                targets = self.rng.choice(self.admin_scope[a],
                                          size=self.rng.integers(3, 12), replace=False)
                for dh in targets:
                    self._emit(ev, t + self.rng.integers(1, 900), a, jump, dh,
                               "RemoteInteractive", self.rng.random() > c.fail_rate)
        # service accounts: regular machine-to-machine
        for s in self.service_accounts:
            for (sh, dh) in self.service_edges[s]:
                k = self.rng.poisson(6)
                for _ in range(k):
                    t = base + self.rng.random() * self.DAY
                    self._emit(ev, t, s, sh, dh, "Service", self.rng.random() > 0.01)
        # benign novelty: onboarding first-time logons to brand-new host pairs
        if c.onboarding_mode == "legacy":
            if self.rng.random() < c.onboarding_per_week / 7.0:
                u = self.rng.choice(self.reg_users)
                dh = self.rng.choice(self.hosts)
                t = base + self.rng.random() * self.DAY
                self._emit(ev, t, u, self.home[u], dh, "Network",
                           self.rng.random() > c.fail_rate)
        else:
            # realistic onboarding: a user is granted a new host, logs in for the
            # first time, and the host joins the user's work set thereafter
            for _ in range(self.rng.poisson(c.onboarding_per_week / 7.0)):
                u = self.rng.choice(self.reg_users)
                dh = self.rng.choice(self.hosts)
                t = base + self.rng.random() * self.DAY
                self._emit(ev, t, u, self.home[u], dh, "Network",
                           self.rng.random() > c.fail_rate)
                if dh not in self.workset[u]:
                    self.workset[u].append(dh)
        # work-set drift (role changes): redraw some users' work sets weekly
        if c.drift_frac_per_week > 0 and day > 0 and day % 7 == 0:
            ws_hosts = self.hosts[c.n_servers:]
            m = int(round(c.drift_frac_per_week * len(self.reg_users)))
            for u in self.rng.choice(self.reg_users, size=m, replace=False):
                k = self.rng.integers(1, 4)
                extra = list(self.rng.choice(ws_hosts, size=k, replace=False))
                self.workset[u] = list(dict.fromkeys([self.home[u]] + extra))

    def _campaign(self, ev, day):
        """Inject one lateral-movement campaign starting on `day`.
        A compromised regular account (or a harvested admin cred) hops
        host->host with RemoteInteractive/Network logons, occasionally
        failing (credential spraying), reaching toward a server."""
        c = self.cfg
        base = day * self.DAY
        cid = self.camp_counter; self.camp_counter += 1
        style = self.rng.choice(list(c.attack_styles))
        u = self.rng.choice(self.reg_users)
        # foothold: the attacker starts from the user's real home host
        cur = self.home[u]
        L = self.rng.integers(*c.campaign_len)
        t = base + self.rng.random() * self.DAY
        visited = {cur}
        mal_edges = 0
        for hop in range(L):
            # choose a next host the account does NOT normally use
            pool = self.hosts if c.attack_target == "random" else self._popular()
            cand = self.rng.choice(pool)
            tries = 0
            while (cand in visited or cand in self.workset.get(u, [])) and tries < 20:
                cand = self.rng.choice(pool); tries += 1
            lt = "RemoteInteractive" if style != "spray" else "Network"
            if style == "spray":
                # a burst of failed logons to several hosts before success
                for _ in range(self.rng.integers(3, 8)):
                    bad = self.rng.choice(self.hosts)
                    t += self.rng.integers(1, 40)
                    self._emit(ev, t, u, cur, bad, "Network", 0, mal=1, camp=cid); mal_edges += 1
            dwell = self.rng.integers(*c.dwell_seconds) if style == "stealthy" else self.rng.integers(5, 120)
            t += dwell
            self._emit(ev, t, u, cur, cand, lt, 1, mal=1, camp=cid); mal_edges += 1
            visited.add(cand); cur = cand
            # occasionally grab an admin credential and widen
            if c.admin_escalation and hop > L // 2 and self.rng.random() < 0.3:
                a = self.rng.choice(self.admins)
                sv = self.rng.choice(self.servers)
                t += self.rng.integers(10, 300)
                self._emit(ev, t, a, cur, sv, "RemoteInteractive", 1, mal=1, camp=cid); mal_edges += 1
        self.camp_meta.append(dict(id=cid, day=int(day), style=str(style), edges=int(mal_edges)))
        return mal_edges

    def _popular(self):
        # destinations that benign users commonly reach: shared servers and the
        # hosts in many users' work sets (living-off-the-land target choice)
        if self._pop is None:
            cnt = {}
            for u in self.reg_users:
                for h in self.workset[u][1:]:
                    cnt[h] = cnt.get(h, 0) + 1
            top = sorted(cnt, key=lambda h: -cnt[h])[:40]
            self._pop = list(self.servers) + top
        return self._pop

    def generate(self):
        ev = []
        # schedule campaigns on distinct random days after a warm-up
        camp_days = sorted(self.rng.choice(range(5, self.cfg.days),
                                           size=self.cfg.n_campaigns, replace=False))
        total_mal = 0
        for day in range(self.cfg.days):
            self._benign_day(ev, day)
            if day in camp_days:
                total_mal += self._campaign(ev, day)
        ev.sort(key=lambda x: x[0])
        # reindex nodes: users and hosts share one id space (bipartite-ish auth graph)
        return ev, camp_days, total_mal


if __name__ == "__main__":
    cfg = SimConfig(seed=0)
    ev, cd, mal = EnterpriseSim(cfg).generate()
    print(f"events={len(ev)} campaigns_on_days={cd} malicious_edges={mal}")
    import collections
    lt = collections.Counter(e[4] for e in ev)
    print("logon_types", dict(lt))
    print("mal_frac", mal/len(ev))
    print("sample", ev[:3])
