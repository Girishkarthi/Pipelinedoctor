-- PipelineDoctor: Isolation Forest inside Snowflake (scikit-learn, simulated data)
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE PD_WH;
USE SCHEMA PIPELINE_DOCTOR.PUBLIC;

CREATE OR REPLACE TABLE PIPELINE_RUNS (run_day NUMBER, rows_loaded NUMBER, quarantined NUMBER, seconds FLOAT);
INSERT INTO PIPELINE_RUNS VALUES
  (1,9669,307,11.7),
  (2,9662,286,11.7),
  (3,9833,306,13.2),
  (4,9729,305,12.2),
  (5,9500,312,12.6),
  (6,9759,274,9.9),
  (7,9593,292,12.4),
  (8,9694,307,11.2),
  (9,9737,305,11.2),
  (10,9906,308,13.4),
  (11,9625,288,11.6),
  (12,4100,309,12.3),
  (13,9646,285,11.4),
  (14,9846,287,12.3),
  (15,9751,277,12.1),
  (16,9856,269,11.6),
  (17,9687,287,12.6),
  (18,9692,278,13.0),
  (19,9780,314,13.7),
  (20,9743,1450,10.4),
  (21,9773,290,11.5),
  (22,9548,285,11.4),
  (23,9854,269,10.3),
  (24,9728,321,12.7),
  (25,9472,262,12.4),
  (26,9611,283,41.0),
  (27,9832,302,12.3),
  (28,9752,323,12.7),
  (29,9762,308,10.1),
  (30,9853,314,12.6);

CREATE OR REPLACE PROCEDURE DETECT_ANOMALIES()
RETURNS STRING
LANGUAGE PYTHON
RUNTIME_VERSION = '3.11'
PACKAGES = ('snowflake-snowpark-python', 'scikit-learn', 'numpy')
HANDLER = 'run'
AS
$$
import numpy as np
from sklearn.ensemble import IsolationForest

def run(session):
    rows = session.table("PIPELINE_RUNS").collect()
    days = [int(r["RUN_DAY"]) for r in rows]
    X = np.array([[float(r["ROWS_LOADED"]), float(r["QUARANTINED"]), float(r["SECONDS"])] for r in rows])
    model = IsolationForest(n_estimators=200, contamination=0.1, random_state=0).fit(X)
    scores = model.score_samples(X)
    pred = model.predict(X)
    out = [[days[i], int(X[i][0]), int(X[i][1]), float(X[i][2]), float(scores[i])]
           for i in range(len(days)) if pred[i] == -1]
    session.create_dataframe(
        out, schema=["RUN_DAY", "ROWS_LOADED", "QUARANTINED", "SECONDS", "ANOMALY_SCORE"]
    ).write.mode("overwrite").save_as_table("ANOMALIES_ML")
    return "flagged days: " + ", ".join(str(o[0]) for o in sorted(out))
$$;

CALL DETECT_ANOMALIES();
SELECT * FROM ANOMALIES_ML ORDER BY run_day;
