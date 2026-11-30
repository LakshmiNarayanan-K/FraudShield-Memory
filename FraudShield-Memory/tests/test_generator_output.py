"""Dataset contract tests (run against the seeded DB from scripts/generate_synthetic_data.py)."""
import psycopg2
from src.common.config import settings
from src.database import db

def _conn():
    return db.connect()

def test_dataset_shape():
    with _conn() as conn:
        n_cases = db.fetch_one(conn, "SELECT count(*) n FROM cases")["n"]
        n_ato = db.fetch_one(conn, "SELECT count(*) n FROM cases WHERE ground_truth='ATO'")["n"]
        n_ev = db.fetch_one(conn, "SELECT count(*) n FROM events")["n"]
    assert (n_cases, n_ato) == (24, 10)
    assert n_ev > 900

def test_flagship_case_integrity():
    with _conn() as conn:
        rows = db.fetch_all(conn, "SELECT event_type, amount_inr FROM events WHERE case_id='CASE-ATO-0007' ORDER BY ts")
    assert [r["event_type"] for r in rows] == ["new_device_login", "recovery_email_change", "beneficiary_added", "transfer_attempt"]
    assert float(rows[-1]["amount_inr"]) == 49900.00

def test_labels_present_for_all_cases():
    with _conn() as conn:
        rows = db.fetch_all(conn, "SELECT DISTINCT ground_truth FROM cases")
    assert {r["ground_truth"] for r in rows} == {"ATO", "BENIGN", "OTHER_FRAUD"}
