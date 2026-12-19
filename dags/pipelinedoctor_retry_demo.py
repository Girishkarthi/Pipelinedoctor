"""PipelineDoctor recovery demo: a task that fails once, then recovers via retry."""
from datetime import datetime, timedelta
from airflow.sdk import dag, task, get_current_context


@dag(
    dag_id="pipelinedoctor_retry_demo",
    start_date=datetime(2026, 1, 1),
    schedule=None,          # run it by hand from the UI
    catchup=False,
    max_active_runs=1,      # concurrency lock: no overlapping runs
    tags=["pipelinedoctor"],
)
def pipelinedoctor_retry_demo():

    @task(retries=2, retry_delay=timedelta(seconds=10))
    def flaky_load():
        ti = get_current_context()["ti"]
        print(f"flaky_load attempt number {ti.try_number}")
        if ti.try_number == 1:
            raise RuntimeError("Simulated failure: source API timed out")
        print("flaky_load succeeded on the retry")
        return "loaded"

    @task
    def report(status: str):
        print(f"downstream task ran after recovery, upstream said: {status}")

    report(flaky_load())


pipelinedoctor_retry_demo()
