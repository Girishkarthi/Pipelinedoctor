# PipelineDoctor

Break a data pipeline on purpose, fix it, and measure the result.
Stack: PySpark, Snowflake, dbt.

## 1. Duplicates and bad data (PySpark)
Input: 10,500 rows. Output: 9,700 clean, 300 quarantined, 500 duplicates removed.

## 2. Reruns and data quality (Snowflake + dbt)
| Case | Rows | Unique trips |
|---|---|---|
| Plain INSERT, run twice | 19,400 | 9,700 |
| MERGE, run twice | 9,700 | 9,700 |

| Bad data added | dbt test that caught it |
|---|---|
| Negative fare | fare_not_negative |
| Missing pickup time | not_null on pickup_time |
| Duplicate trip | unique on trip_id |

The dbt files are in the `dbt/` folder.

## 3. SQL performance (100M rows)
| Version | Partitions scanned | Bytes scanned | Duration |
|---|---|---|---|
| TO_CHAR filter | 32 of 32 | 877 MB | 1.7 s |
| Plain date range, random order | 32 of 32 | 877 MB | 1.0 s |
| Plain date range, sorted table | 4 of 32 | 25.91 MB | 0.56 s |

Lesson: rewriting the query alone did not reduce data scanned. Storing the
table in date order did (about 34x less data).
Note: the first run may include warm-up time.

## 4. Spark failures (Spark 4.3 in Docker)
| Failure | Evidence | Fix | Result |
|---|---|---|---|
| Data skew (80% of rows in one zone) | 4,996,073 rows in one partition vs about 120k-190k in the others | Broadcast join of the small table | Join 4.6 s -> 0.8 s |
| Driver out of memory | OutOfMemoryError: Java heap space, collect() of 30M rows at 512 MB | Aggregate in Spark, return only the result | Completes: 30,000,000 rows, avg fare 39.99 |
| Too many small files | 800 files (about 20 KB each), read 2.96 s | Compact to 4 files with coalesce | 4 files (about 3.5 MB each), read 0.34 s |

Note: single runs on a laptop in local mode. A salted aggregation was also tried
and gave no speed-up, so it is not claimed as a fix.
