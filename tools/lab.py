"""Measures single notes of the real plugin (build/lab.exe, tests/lab.cpp).  python tools/lab.py [section ...]
Sections: strings pickup reeds tabs levels. Dry: no room, no drive, no squeeze."""
import subprocess, sys, os, pathlib, concurrent.futures as cf
import numpy as np
root = pathlib.Path(__file__).resolve().parents[1]
exe = root / "build" / ("lab.exe" if os.name == "nt" else "lab")
SR = 44100
DRY = "rmix=0,drive=0,squeeze=0,human=0,volume=-6"
count = [0]


def render(params, notes, seconds=2.0):
    import tempfile
    fd, n = tempfile.mkstemp(suffix=".f32"); os.close(fd)
    r = subprocess.run([str(exe), n, str(seconds), DRY + ("," + params if params else ""), notes], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    x = np.fromfile(n, np.float32).reshape(-1, 2); os.unlink(n)
    return x.astype(float)


def db(v): return 20 * np.log10(v + 1e-12)
def rms(x): return float(np.sqrt(np.mean(x ** 2)))
def cent(x):
    s = np.abs(np.fft.rfft(x * np.hanning(len(x)), 65536)); f = np.arange(len(s)) * SR / 65536
    return float((s * f).sum() / (s.sum() + 1e-12))
def partials(x, f0, n=8, B=0.0):
    s = np.abs(np.fft.rfft(x * np.blackman(len(x)), 131072)); o = []
    for k in range(1, n + 1):
        f = k * f0 * np.sqrt(1 + B * k * k); a, b = int(f * .97 * 131072 / SR), int(f * 1.03 * 131072 / SR) + 2
        o.append(db(s[a:b].max()) if b < len(s) else -200)
    m = max(o); return " ".join("%4.0f" % (v - m) for v in o)
def one(tag, params, note, vel, seconds=2.2):
    x = render(params, "%d:%d:0.1:9" % (note, vel), seconds).mean(1)[4410:]
    e = np.sqrt(np.convolve(x ** 2, np.ones(264) / 264, "same")); pk = int(e[:SR].argmax())
    f0 = 440 * 2 ** ((note - 69) / 12)
    t = lambda a, b: db(rms(x[int(a * SR):int(b * SR)]))
    return "%-26s n%3d v%3d  peak %.3f loud %6.1f  cent %5.0f late %5.0f  at %4.0f ms  first %5.1f second %5.1f dB/s | %s" % (
        tag, note, vel, np.abs(x).max(), t(0, .2), cent(x[:3528]), cent(x[SR:SR + 8820]), pk / SR * 1000, (t(.05, .1) - t(.55, .6)) * 2, (t(.9, 1) - t(1.9, 2)), partials(x[1000:17384], f0))


def show(rows):
    with cf.ThreadPoolExecutor(6) as ex:
        for r in ex.map(lambda a: one(*a), rows): print(r, flush=True)


HARPS = ["Stage 88", "Stage 73", "Road 88", "Road 64", "Club Upright", "Long Haul"]
want = sys.argv[1:] or ["strings", "pickup", "reeds", "tabs"]
if __name__ == "__main__":
    if "strings" in want:
        show([("stage crystal", "", n, v) for n in (28, 40, 52, 60, 72, 84, 96) for v in (40, 80, 120)])
    if "pickup" in want:
        show([("%s %s" % (HARPS[h], "mag" if p else "cry"), "harp=%d,pickup=%d" % (h, p * 100), n, 90) for h in range(6) for p in (0, 1) for n in (36, 60, 79)])
    if "reeds" in want:
        show([("reed %s" % ("coil" if p else "plate"), "grand=0,reeds=100,rpick=%d" % (p * 100), n, v) for p in (0, 1) for n in (41, 53, 65, 77, 89) for v in (50, 110)])
    if "tabs" in want:
        T = ["t%d=%d" % (i, 0) for i in range(1, 9)]
        for i, nm in enumerate(["Piano", "Soft Piano", "Harpsi", "Soft Harpsi", "Lute", "4 Foot", "Organ", "Accent"]):
            t = list(T); t[i] = "t%d=1" % (i + 1)
            if i > 4: t[0] = "t1=1"
            show([("tab " + nm, "grand=0,tabs=100," + ",".join(t), n, 90) for n in (41, 60, 79)])
