import collections
import sys

P = {"fable": (8, 40), "sonnet": (2, 10), "opus": (4, 20), "haiku": (0.1, 0.5)}
tot = collections.defaultdict(lambda: [0, 0, 0, 0])
for line in sys.stdin:
    m = next((k for k in P if k in line), None)
    if not m:
        continue
    v = line.split("|")[2].replace(",", "")
    if line.startswith("| Output"):
        tot[m][0] += int(v)
    else:
        a, b, u = [int(x) for x in v.split("/")]
        tot[m][1] += a
        tot[m][2] += b
        tot[m][3] += u
lo = hi = 0
for m, (o, r, w, u) in tot.items():
    i, op = P[m]
    base = o * op / 1e6 + r * i * 0.1 / 1e6 + u * i / 1e6
    a = base + w * i * 1.25 / 1e6
    b = base + w * i * 2 / 1e6
    lo += a
    hi += b
    print(
        f"{m:7s} out {o / 1e6:6.2f}M  read {r / 1e6:7.1f}M  written {w / 1e6:6.2f}M  ${a:6.1f} to ${b:6.1f}"
    )
print(f"total ${lo:.0f} to ${hi:.0f}")
