"""Phase 5 ML demo: (1) Isolation Forest on run metrics, (2) error-message classifier.
Simulated data and tiny training sets: a demonstration, not a benchmark."""
import random
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

# ---------- 1. Isolation Forest on pipeline run metrics ----------
random.seed(7)
runs = [[int(random.gauss(9700, 120)), int(random.gauss(300, 15)), round(random.gauss(12, 1.2), 1)]
        for _ in range(30)]
runs[11][0] = 4100     # half the data missing
runs[19][1] = 1450     # bad-data spike
runs[25][2] = 41.0     # slow run
X = np.array(runs, dtype=float)
model = IsolationForest(n_estimators=200, contamination=0.1, random_state=0).fit(X)
flagged = [i + 1 for i, p in enumerate(model.predict(X)) if p == -1]
print("Isolation Forest flagged days:", flagged, "| injected problems on days: [12, 20, 26]")

# ---------- 2. Error-message classifier ----------
train = [
 ("source API timed out", "timeout"), ("connection reset by peer", "timeout"),
 ("read timeout after 30 seconds", "timeout"), ("request timed out waiting for response", "timeout"),
 ("java.lang.OutOfMemoryError Java heap space", "memory"), ("container killed memory limit exceeded", "memory"),
 ("GC overhead limit exceeded", "memory"), ("executor lost out of memory", "memory"),
 ("unique test failed duplicate trip_id", "duplicates"), ("duplicate key value violates constraint", "duplicates"),
 ("got 3 duplicate rows for key", "duplicates"), ("unique constraint failed on trip_id", "duplicates"),
 ("not_null test failed pickup_time is null", "missing"), ("column fare contains null values", "missing"),
 ("missing required field zone_id", "missing"), ("null value in required column", "missing"),
]
texts, labels = zip(*train)
clf = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)).fit(texts, labels)
tests = [
 ("upstream service did not respond in time, timeout", "timeout"),
 ("OutOfMemoryError: Java heap space while collecting rows", "memory"),
 ("duplicate rows found for trip_id", "duplicates"),
 ("pickup_time is null for 5 rows", "missing"),
 ("job failed: memory limit exceeded in executor", "memory"),
 ("request timed out, connection reset", "timeout"),
]
hits = 0
for msg, truth in tests:
    pred = clf.predict([msg])[0]
    hits += pred == truth
    print(f"{'OK ' if pred == truth else 'MISS'} predicted={pred:<10} actual={truth:<10} | {msg}")
print(f"correct: {hits}/{len(tests)} (6 hand-written test messages)")
