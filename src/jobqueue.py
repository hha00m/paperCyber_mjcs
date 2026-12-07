"""Resumable two-worker job queue. Each worker claims jobs with an O_EXCL lock
file and skips jobs whose result file already exists."""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "results", "rev"))
SEEDS = [0, 1, 2, 3, 4]
BASE_VARIANTS = ["full", "light", "id_only", "no_memory", "mean_pool", "no_graph", "no_id"]
SCOPE = ["hosts_small", "onboard_high", "attack_mimicry", "traffic_drift", "onboard_none",
         "traffic_bursty", "attack_stealthy", "attack_spray", "attack_smash", "hosts_large"]
SCOPE_METHODS = ["baselines", "full", "light", "id_only"]

def jobs():
    J = [("base", s, "baselines") for s in SEEDS] + [("legacy", s, "baselines") for s in SEEDS]
    for v in BASE_VARIANTS:
        J += [("base", s, v) for s in SEEDS]
    for sc in SCOPE:
        for s in SEEDS:
            J += [(sc, s, m) for m in SCOPE_METHODS]
    return J

def main(wid):
    os.makedirs(os.path.join(ROOT, "_locks"), exist_ok=True)
    for sc, s, m in jobs():
        res = os.path.join(ROOT, sc, f"s{s}", f"{m}.npz")
        if os.path.exists(res):
            continue
        lock = os.path.join(ROOT, "_locks", f"{sc}_{s}_{m}.lock")
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.close(fd)
        except FileExistsError:
            continue
        r = subprocess.run([sys.executable, os.path.join(HERE, "run_job.py"), sc, str(s), m],
                           capture_output=True, text=True)
        with open(os.path.join(ROOT, f"worker{wid}.log"), "a") as f:
            f.write(r.stdout[-400:] + (("\nERR " + r.stderr[-2000:]) if r.returncode else "") + "\n")
        if r.returncode:
            os.remove(lock)   # allow retry
    open(os.path.join(ROOT, f"worker{wid}.done"), "w").write("ok")

if __name__ == "__main__":
    main(sys.argv[1])
