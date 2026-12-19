"""Rule-based error triage for PipelineDoctor. No AI service needed.
Matches an error message to a known failure pattern. A person reviews the fix."""
import re

RULES = [
    (r"OutOfMemoryError|Java heap space", "Out of memory",
     "The driver or an executor ran out of memory, often after collect() on a big result.",
     "Aggregate or filter in Spark and return only the result. Raise memory only as a last resort."),
    (r"timed out|timeout|connection reset", "Timeout or flaky source",
     "An upstream API or network call did not answer in time.",
     "Keep retries with a delay (Airflow retries/retry_delay) and make the load safe to rerun (MERGE)."),
    (r"unique.*(failed|fail)|duplicate", "Duplicate records",
     "The same business key arrived more than once.",
     "Deduplicate on the key, and load with MERGE instead of a plain INSERT."),
    (r"not_null|is null|missing", "Missing values",
     "Required fields arrived empty.",
     "Quarantine the bad rows with a reject reason and alert the data owner."),
    (r"fare_not_negative|negative", "Invalid values",
     "A numeric field is outside its allowed range.",
     "Quarantine the rows and check the source system for a sign or unit error."),
    (r"time travel data is not available|retention", "Time Travel window passed",
     "The point in time you want is older than the table's retention period.",
     "Restore from a backup or reload from source, and consider a longer retention period."),
]

def triage(message):
    for pattern, label, cause, fix in RULES:
        if re.search(pattern, message, re.IGNORECASE):
            return label, cause, fix
    return "Unknown", "No known pattern matched.", "Escalate to an engineer with the full log."

samples = [
    "RuntimeError: Simulated failure: source API timed out",
    "java.lang.OutOfMemoryError: Java heap space",
    "Failure in test source_unique_raw_trips_trip_id: got 1 result, configured to fail if != 0",
    "Failure in test fare_not_negative: got 2 results",
    "SQL compilation error: object 'TRIPS_X' does not exist",
]
for m in samples:
    label, cause, fix = triage(m)
    print(f"ERROR : {m}\n  type : {label}\n  cause: {cause}\n  fix  : {fix}\n  note : suggestion only, human review required\n")
