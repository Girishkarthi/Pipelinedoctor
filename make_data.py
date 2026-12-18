"""Create sample taxi trips with known duplicates and bad rows."""
import csv, os, random
from datetime import datetime, timedelta

random.seed(42)
os.makedirs("data", exist_ok=True)
start = datetime(2026, 1, 1)
rows = []
for i in range(1, 10001):
    pickup = start + timedelta(minutes=random.randint(0, 43000))
    rows.append([i, pickup.isoformat(sep=" "), random.randint(1, 265), round(random.uniform(3, 80), 2)])
for r in rows[:200]:      # 200 negative fares
    r[3] = -r[3]
for r in rows[200:300]:   # 100 missing pickup times
    r[1] = ""
rows += random.sample(rows[300:], 500)  # 500 duplicates of good rows
random.shuffle(rows)
with open("data/trips.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["trip_id", "pickup_time", "zone_id", "fare"])
    w.writerows(rows)
print(len(rows), "rows written")
