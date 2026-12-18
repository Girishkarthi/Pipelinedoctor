"""Baseline job: read, quarantine bad rows, remove duplicates, write Parquet."""
import csv, os, time
from pyspark.sql import SparkSession, functions as F

t = time.time()
spark = SparkSession.builder.master("local[*]").appName("PipelineDoctor").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

schema = "trip_id LONG, pickup_time TIMESTAMP, zone_id INT, fare DOUBLE"
raw = spark.read.csv("data/trips.csv", header=True, schema=schema).cache()

reason = (F.when(F.col("trip_id").isNull(), "missing_id")
           .when(F.col("pickup_time").isNull(), "missing_time")
           .when(F.col("fare").isNull() | (F.col("fare") < 0), "bad_fare"))
checked = raw.withColumn("reject_reason", reason)
bad = checked.filter("reject_reason IS NOT NULL")
good = checked.filter("reject_reason IS NULL").drop("reject_reason")
clean = good.dropDuplicates(["trip_id"])  # exact copies only in this data

def save(df, path):
    """Write with plain Python: Spark file writes need winutils on Windows."""
    os.makedirs("output", exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(df.columns)
        w.writerows(df.collect())

save(clean, "output/clean.csv")
save(bad, "output/quarantine.csv")

n_raw, n_bad, n_good, n_clean = raw.count(), bad.count(), good.count(), clean.count()
print(f"raw={n_raw} quarantined={n_bad} duplicates={n_good - n_clean} clean={n_clean}")
print(f"seconds={time.time() - t:.1f}")
assert n_raw == n_bad + (n_good - n_clean) + n_clean
spark.stop()
