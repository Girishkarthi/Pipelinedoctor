"""Failure 2: out of memory. Pulling too much data into the driver."""
import sys
from pyspark.sql import SparkSession, functions as F

mode = sys.argv[1] if len(sys.argv) > 1 else "bad"
spark = SparkSession.builder.master("local[2]").appName("oom").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

df = spark.range(30_000_000).select(
    F.col("id").alias("trip_id"),
    (F.rand(1) * 80).alias("fare"),
    F.sha2(F.col("id").cast("string"), 256).alias("payload"))

if mode == "bad":
    rows = df.collect()                 # brings all 30M rows into driver memory
    print("collected", len(rows))
else:
    # Fix: let Spark do the work and bring back only the small result
    out = df.agg(F.count("*").alias("n"), F.avg("fare").alias("avg_fare")).collect()[0]
    print("aggregated in Spark:", out["n"], round(out["avg_fare"], 2))
spark.stop()
