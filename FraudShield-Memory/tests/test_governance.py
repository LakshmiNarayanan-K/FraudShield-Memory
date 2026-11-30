"""Memory governance: hypothesis -> analyst promotion is the only path to shared memory."""
import hashlib
import psycopg2
from src.database import db
from src.detection.types import Finding
from src.detection import pipeline
from src.memory.meko_client import FallbackMekoClient

def test_hypothesis_dedupe(tmp_path):
    case_id = "CASE-GOVTEST-1"
    with db.connect() as conn:
        db.insert(conn, "INSERT INTO customers(customer_id, full_name, segment, home_city) VALUES ('CUST-GT1','Gov Test','salaried','Chennai') ON CONFLICT DO NOTHING")
        db.insert(conn, "INSERT INTO cases(case_id, customer_id, scenario, is_attack, ground_truth) VALUES (%s,'CUST-GT1','govtest',true,'ATO') ON CONFLICT DO NOTHING", (case_id,))
        conn.commit()
    client = FallbackMekoClient()
    f = [Finding("identity", "test claim for dedupe", 0.9, ["EV-1"])]
    with db.connect() as conn:
        pipeline._write_hypotheses(conn, client, case_id, f)
        pipeline._write_hypotheses(conn, client, case_id, f)  # second call must NOT duplicate
        conn.commit()
        n = db.fetch_one(conn, "SELECT count(*) n FROM memory_ingestion_log WHERE case_id=%s", (case_id,))["n"]
        assert n == 1
        # cleanup
        db.insert(conn, "DELETE FROM memory_ingestion_log WHERE case_id=%s", (case_id,))
        db.insert(conn, "DELETE FROM audit_log WHERE detail->>'case_id' = %s", (case_id,))
        db.insert(conn, "DELETE FROM cases WHERE case_id=%s", (case_id,))
        db.insert(conn, "DELETE FROM customers WHERE customer_id='CUST-GT1'")
        conn.commit()
