"""PostgreSQL/YSQL access layer (psycopg2). One dialect everywhere: YSQL is the
PostgreSQL wire protocol, so this same code targets YugabyteDB unchanged."""
import json
import os
from pathlib import Path

import psycopg2
import psycopg2.extras
from src.common.config import settings

SCHEMA_PATH = Path(__file__).with_name("schema.sql")

def connect():
    if not settings.db_dsn:
        raise RuntimeError(
            "FRAUDSHIELD_DB_DSN is not set. Copy .env.example to .env and set it. "
            "The local sandbox DSN is documented in .env.example (PostgreSQL 17 on 127.0.0.1:5432). "
            "No database credential is embedded in source code."
        )
    return psycopg2.connect(settings.db_dsn)

def apply_schema(drop: bool = False):
    with connect() as conn:
        with conn.cursor() as cur:
            if drop:
                cur.execute("""
                DROP TABLE IF EXISTS benchmark_results, audit_log, memory_ingestion_log,
                    analyst_reviews, evidence_refs, decisions, graph_edges, fraud_patterns,
                    events, cases, beneficiaries, devices, accounts, customers CASCADE
                """)
            cur.execute(SCHEMA_PATH.read_text())
        conn.commit()

def dict_rows(cur):
    return [dict(r) for r in cur.fetchall()]

def insert(conn, sql: str, params=()):
    with conn.cursor() as cur:
        cur.execute(sql, params)

def fetch_all(conn, sql: str, params=()):
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params)
        return [dict(r) for r in cur.fetchall()]

def fetch_one(conn, sql: str, params=()):
    rows = fetch_all(conn, sql, params)
    return rows[0] if rows else None

def aud(conn, actor: str, action: str, detail: dict | None = None):
    insert(conn, "INSERT INTO audit_log(actor, action, detail) VALUES (%s,%s,%s)",
           (actor, action, json.dumps(detail or {})))
