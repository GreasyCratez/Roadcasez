"""Runs the probe's independent parts side by side, then the speed test alone. python tools/probe_all.py [--wav]
Joins the shares' level lists into build/levels.txt for tools/bank.py --level."""
import os, subprocess, sys, threading
from pathlib import Path
root = Path(__file__).resolve().parents[1]
exe = str(root / "build" / ("probe.exe" if os.name == "nt" else "probe"))
n = max(2, min(6, (os.cpu_count() or 4) // 2 - 1))                 # leave the computer some room
names = ["strings", "tone", "touch", "harps", "reeds", "tabs", "pedals", "hands", "stress"] + ["parts@%d/%d" % (k, n) for k in range(n)] + ["bank@%d/%d" % (k, n) for k in range(n)] + ["cutoff@%d/%d" % (k, n) for k in range(n)]
gate, out = threading.Semaphore(n + 1), {}


def job(name):
    with gate:
        extra = ["--wav"] if name.startswith("bank") and "--wav" in sys.argv else []
        r = subprocess.run([exe, name] + extra, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        out[name] = (r.returncode, r.stdout)


ts = [threading.Thread(target=job, args=(m,)) for m in names]
[t.start() for t in ts]
[t.join() for t in ts]
bad = 0
for m in names:
    print(out[m][1].replace("probe: all checks passed\n", ""), end="")
    bad += out[m][0] != 0
rows = [x for k in range(n) for x in (root / ("build/levels_%d.txt" % k)).read_text().splitlines()]
(root / "build/levels.txt").write_text("\n".join(rows) + "\n")
r = subprocess.run([exe, "speed"], cwd=root)
sys.exit(1 if bad or r.returncode else 0)
