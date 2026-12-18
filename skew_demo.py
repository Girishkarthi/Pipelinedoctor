"""Failure 1: data skew. One zone holds 80% of the rows."""
import sys, time
from pyspark.sql import SparkSession, functions as F

N = 6_000_000
spark = (SparkSession.builder.master("local[4]").appName("skew")
         .config("spark.sql.shuffle.partitions", "8")
         .config("spark.sql.adaptive.enabled", "false")
         .config("spark.driver.memory", "1g").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")

df = spark.range(N).select(
    F.col("id").alias("trip_id"),
    F.when(F.rand(1) < 0.8, F.lit(1)).otherwise((F.rand(2) * 264 + 2).cast("int")).alias("zone_id"),
    (F.rand(3) * 80).alias("fare"))
df = df.cache(); df.count()

def sizes(d):
    rows = (d.repartition(8, "zone_id").withColumn("p", F.spark_partition_id())
              .groupBy("p").count().collect())
    return sorted(r["count"] for r in rows)

print("rows per partition, by zone_id:", sizes(df))

def timed(label, fn):
    t = time.time(); fn(); print(f"{label}: {time.time() - t:.1f}s")

dim = spark.range(1, 266).select(F.col("id").cast("int").alias("zone_id"),
                                 F.concat(F.lit("zone_"), F.col("id")).alias("zone_name"))
spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "-1")   # force a shuffle join

def shuffle_join():
    df.join(dim, "zone_id").groupBy("zone_name").agg(F.sum("fare")).collect()

def broadcast_join():
    df.join(F.broadcast(dim), "zone_id").groupBy("zone_name").agg(F.sum("fare")).collect()

timed("shuffle join (skewed)", shuffle_join)
timed("broadcast join (fix)", broadcast_join)
spark.stop()
