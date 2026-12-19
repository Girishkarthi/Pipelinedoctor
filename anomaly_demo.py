"""Phase 5: flag unusual pipeline runs with a robust z-score (median and MAD).
Simulated run history with three injected problems. Standard library only."""
import random, statistics

random.seed(7)
runs = []
for day in range(1, 31):
    runs.append({"day": day,
                 "rows_loaded": int(random.gauss(9700, 120)),
                 "quarantined": int(random.gauss(300, 15)),
                 "seconds": round(random.gauss(12, 1.2), 1)})
runs[11]["rows_loaded"] = 4100      # injected: half the data missing
runs[19]["quarantined"] = 1450      # injected: bad-data spike
runs[25]["seconds"] = 41.0          # injected: slow run

def robust_z(values):
    med = statistics.median(values)
    mad = statistics.median(abs(v - med) for v in values) or 1e-9
    return [0.6745 * (v - med) / mad for v in values]

THRESHOLD = 3.5
flags = []
for metric in ("rows_loaded", "quarantined", "seconds"):
    zs = robust_z([r[metric] for r in runs])
    for r, z in zip(runs, zs):
        if abs(z) > THRESHOLD:
            flags.append((r["day"], metric, r[metric], round(z, 1)))

print(f"{len(runs)} runs checked, threshold |z| > {THRESHOLD}")
for day, metric, value, z in flags:
    print(f"day {day:2d}: {metric} = {value} (z = {z})")
print(f"flagged: {len(flags)}")
