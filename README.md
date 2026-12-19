# PipelineDoctor

Break a data pipeline on purpose, fix it, and measure the result.
Stack: PySpark, Snowflake, dbt, Airflow, Docker.

All numbers come from test data and single runs on a laptop. They are
demonstrations, not production benchmarks.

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

Note: a salted aggregation was also tried and gave no speed-up, so it is not
claimed as a fix.

## 5. Recovery
| Failure | Recovery | Evidence |
|---|---|---|
| Accidental DELETE of 3,695 rows | Snowflake Time Travel clone | Restored table had 9,700 rows |
| Task fails on attempt 1 (simulated API timeout) | Airflow retries=2, retry_delay 10 s | Attempt 1 failed, attempt 2 succeeded 10 s later |

DAG: `dags/pipelinedoctor_retry_demo.py` (max_active_runs=1 prevents overlapping runs).

## 6. Monitoring
`anomaly_demo.py` flags unusual runs with a robust z-score (threshold 3.5) on
simulated run history. It caught all 3 injected problems: missing rows, a
bad-data spike and a slow run.

## 7. Error triage
`triage_demo.py` matches an error message to a known failure pattern and
suggests a cause and a fix. It is rule-based, not AI, and a person reviews every
suggestion. Snowflake AI functions are not available on trial accounts, so they
are not used here.

## 8. ML experiments (scikit-learn, simulated data)
`ml_demo.py`: an Isolation Forest flagged the same 3 bad runs and nothing else
(30 runs). A TF-IDF + logistic regression classifier labels error messages
(16 training examples, 6 test messages, 6/6 correct). The data is tiny and
hand-written, so this is a demonstration, not a benchmark.
Also run inside Snowflake: snowflake_ml.sql trains the same Isolation Forest in a
Python stored procedure (scikit-learn 1.9.1 on the Snowflake warehouse) and writes
flagged runs to a table. Simulated data. Snowflake AI functions are not available
on trial accounts, so this uses scikit-learn instead.
Also run inside Snowflake: snowflake_ml.sql trains the same Isolation Forest in a
Python stored procedure (scikit-learn 1.9.1 on the Snowflake warehouse) and writes
flagged runs to a table. It flagged the same 3 runs (days 12, 20 and 26) on simulated
data. The first version failed because pandas was not available in the procedure's
environment, so the final version uses only NumPy and scikit-learn.
Snowflake AI functions are not available on trial accounts, so this uses
scikit-learn instead.