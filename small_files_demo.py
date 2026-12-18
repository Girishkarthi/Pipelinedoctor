"""Failure 3: too many small files. Writes to /tmp inside the container."""
import os, time
from pyspark.sql import SparkSession, functions as F

spark = (SparkSession.builder.master("local[4]").appName("small_files")
         .config("spark.sql.adaptive.enabled", "false").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")

df = spark.range(1_000_000).select(
    F.col("id").alias("trip_id"), (F.rand(1) * 80).alias("fare"),
    (F.rand(2) * 265).cast("int").alias("zone_id"))

def files_and_mb(path):
    fs = [f for f in os.listdir(path) if f.endswith(".parquet")]
    mb = sum(os.path.getsize(os.path.join(path, f)) for f in fs) / 1e6
    return len(fs), round(mb, 1)

def read_time(path):
    t = time.time()
    spark.read.parquet(path).agg(F.sum("fare")).collect()
    return round(time.time() - t, 2)

df.repartition(800).write.mode("overwrite").parquet("/tmp/many_small")
n, mb = files_and_mb("/tmp/many_small")
print(f"BAD : {n} files, {mb} MB total, avg {mb / n * 1000:.0f} KB/file, read {read_time('/tmp/many_small')}s")

spark.read.parquet("/tmp/many_small").coalesce(4).write.mode("overwrite").parquet("/tmp/compacted")
n, mb = files_and_mb("/tmp/compacted")
print(f"GOOD: {n} files, {mb} MB total, avg {mb / n:.1f} MB/file, read {read_time('/tmp/compacted')}s")
spark.stop()
