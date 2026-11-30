#!/usr/bin/env python3
"""Deterministic synthetic data generator for FraudShield Memory.

Reproducible: same --seed => identical dataset. No real customer data, ever.
24 labeled investigation cases (10 ATO, 14 controls/other) + background noise.
"""
import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg2

from src.common.config import settings
from src.database.db import apply_schema, connect, aud

NOW = datetime(2026, 11, 20, 12, 0, 0, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[1]

FOREIGN_IP_PREFIXES = ["185.220.", "45.148.", "103.75."]
HOME_IP_PREFIXES = ["49.36.", "117.196.", "106.192.", "223.184."]

def ts(base, **delta):
    return base + timedelta(**delta)

def gen(seed: int, reset: bool):
    rng = random.Random(seed)
    if reset:
        apply_schema(drop=True)
    conn = connect()
    conn.autocommit = False
    cur = conn.cursor()

    def ev(eid, case_id, cust, acct, etype, at, channel, device, ip, amount=None, meta=None):
        cur.execute("""INSERT INTO events(event_id, case_id, customer_id, account_id, event_type, ts, channel, device_id, ip_prefix, amount_inr, metadata)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (eid, case_id, cust, acct, etype, at, channel, device, ip, amount, json.dumps(meta or {})))

    def customer(cid, name, segment, city, tier, rng, conn):
        cur.execute("INSERT INTO customers(customer_id, full_name, segment, home_city, home_country, risk_tier) VALUES (%s,%s,%s,%s,'IN',%s)",
                    (cid, name, segment, city, tier))
        cur.execute("INSERT INTO accounts(account_id, customer_id, account_type, balance_inr) VALUES (%s,%s,'savings',%s)",
                    (f"ACCT-{cid[-4:]}", cid, round(rng.uniform(15000, 850000), 2)))
        d1 = f"DEV-{cid[-4:]}-A"
        first = ts(NOW, days=-rng.randint(120, 400))
        cur.execute("INSERT INTO devices(device_id, customer_id, device_fingerprint, device_label, first_seen, last_seen) VALUES (%s,%s,%s,%s,%s,%s)",
                    (d1, cid, f"fp-{rng.getrandbits(48):012x}", rng.choice(["Pixel 8 (Android 15)", "iPhone 14 (iOS 19)", "Galaxy S24 (Android 14)"]),
                     first, NOW - timedelta(days=rng.randint(0, 5))))
        return f"ACCT-{cid[-4:]}", d1

    # ---------- customers ----------
    names = ["Ananya Iyer","Rohit Menon","Divya Krishnan","Karthik Subramanian","Meena Raman","Arjun Nair",
             "Lakshmi Varma","Nithya Balaji","Sanjay Pillai","Devi Lakshmi","Vikram Chandrasekhar","Madhumathi S",
             "Gokul Raj","Preethi Nair","Harish Venkat","Revathi S","Ashwin Kumar","Saranya R","Mohit Verma","Kavya Suresh",
             "Indumathi R","Dinesh Babu","Sowmya V","Naveen Kumar","Bhuvana M","Gautham Raj","Sriram N","Prathika L",
             "Yuvaraj A","Thenmozhi K","Arun Prakash","Meenakshi Gowri","Balaji R","Santhosh Kumar"]
    cities = ["Chennai","Coimbatore","Madurai","Trichy","Salem","Tirunelveli","Bengaluru","Hyderabad"]
    custs = []
    for i, n in enumerate(names, start=1):
        cid = f"CUST-{i:04d}"
        acct, dev = customer(cid, n, rng.choice(["salaried", "self_employed", "senior", "student"]), rng.choice(cities), rng.choice(["standard", "standard", "premium"]), rng, conn)
        custs.append((cid, acct, dev))

    # ---------- background benign noise for all customers (60 days) ----------
    bg_n = 0
    for cid, acct, dev in custs:
        home_ip = rng.choice(HOME_IP_PREFIXES)
        for d in range(0, 60, rng.randint(2, 5)):
            at = ts(NOW, days=-d, hours=-rng.randint(1, 10), minutes=-rng.randint(0, 59))
            ev(f"EV-BG-{bg_n:05d}", None, cid, acct, "login", at, rng.choice(["mobile", "web"]), dev, home_ip + f"{rng.randint(1,254)}.{rng.randint(1,254)}")
            bg_n += 1
            if rng.random() < 0.45:
                ev(f"EV-BG-{bg_n:05d}", None, cid, acct, "beneficiary_transfer", at + timedelta(minutes=rng.randint(3, 40)),
                   rng.choice(["mobile", "web"]), dev, home_ip + f"{rng.randint(1,254)}.{rng.randint(1,254)}",
                   amount=round(rng.uniform(150, 8000), 2), meta={"note": "routine upi/imps"})
                bg_n += 1

    # ---------- case builders ----------
    def new_device(cur, cid):
        did = f"DEV-{cid[-4:]}-B"
        fp = f"fp-{rng.getrandbits(48):012x}"
        first = NOW - timedelta(days=rng.randint(0, 3))
        cur.execute("INSERT INTO devices(device_id, customer_id, device_fingerprint, device_label, first_seen, last_seen) VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                    (did, cid, fp, rng.choice(["Unknown Android (Android 13)", "Emulator x86_64", "iPhone 15 Pro (iOS 19)"]), first, NOW))
        return did

    def case(cur, case_id, cid, scenario, is_attack, truth):
        cur.execute("INSERT INTO cases(case_id, customer_id, scenario, is_attack, ground_truth) VALUES (%s,%s,%s,%s,%s)",
                    (case_id, cid, scenario, is_attack, truth))
        return case_id

    case_no = 0
    # --- 10 ATO kill-chains (flagship = index 7 -> CASE-ATO-0007, exact ₹49,900) ---
    ato_customers = [c for c in custs if int(c[0][-4:]) in (3, 6, 7, 9, 12, 15, 18, 21, 26, 30)]
    for n, (cid, acct, dev) in enumerate(ato_customers):
        case_id = f"CASE-ATO-{int(cid[-4:]):04d}"   # deterministic, unique (customer-derived); flagship = CASE-ATO-0007
        case(cur, case_id, cid, "ato_kill_chain", True, "ATO")
        foreign = rng.choice(FOREIGN_IP_PREFIXES) + f"{rng.randint(1,254)}.{rng.randint(1,254)}"
        t0 = NOW - timedelta(hours=rng.randint(2, 70), minutes=rng.randint(0, 59))
        nd = new_device(cur, cid)
        home_ip = rng.choice(HOME_IP_PREFIXES) + f"{rng.randint(1,254)}.{rng.randint(1,254)}"
        ev(f"EV-{case_id}-1", case_id, cid, acct, "new_device_login", t0, "web", nd, foreign,
           meta={"first_seen_device": True, "asn_note": "unseen network"})
        ev(f"EV-{case_id}-2", case_id, cid, acct, "recovery_email_change", t0 + timedelta(minutes=rng.randint(8, 22)),
           "web", nd, foreign, meta={"old": "***@gmail.com", "new": "***@protonmail.com"})
        ben_id = f"BEN-{case_id}"
        cur.execute("INSERT INTO beneficiaries(beneficiary_id, customer_id, account_id, name, bank, account_last4, added_at) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (ben_id, cid, acct, rng.choice(["R K Trading", "A Sharma", "Global Ventures"]), rng.choice(["HDFC Bank", "Axis Bank", "ICICI Bank"]), f"{rng.randint(1000,9999)}", t0 + timedelta(minutes=rng.randint(24, 42))))
        ev(f"EV-{case_id}-3", case_id, cid, acct, "beneficiary_added", t0 + timedelta(minutes=rng.randint(24, 42)),
           "mobile", nd, foreign, meta={"beneficiary_id": ben_id})
        amt = 49900.00 if cid == "CUST-0007" else round(rng.choice([27500, 31000, 38500, 49900, 56000, 62500, 74900]) + rng.uniform(-400, 400), 2)
        ev(f"EV-{case_id}-4", case_id, cid, acct, "transfer_attempt", t0 + timedelta(minutes=rng.randint(44, 70)),
           "mobile", nd, foreign, amount=amt, meta={"beneficiary_id": ben_id, "channel": "imps", "note": "new payee"})

    # --- 4 benign new-device (new phone, normal activity, NO recovery/beneficiary/high transfer) ---
    for i, (cid, acct, dev) in enumerate([c for c in custs if int(c[0][-4:]) in (2, 11, 17, 33)]):
        case_id = f"CASE-BND-{i:04d}"; case(cur, case_id, cid, "benign_new_device", False, "BENIGN")
        t0 = NOW - timedelta(hours=rng.randint(3, 60))
        nd = new_device(cur, cid)
        ip = rng.choice(HOME_IP_PREFIXES) + f"{rng.randint(1,254)}.{rng.randint(1,254)}"
        ev(f"EV-{case_id}-1", case_id, cid, acct, "new_device_login", t0, "mobile", nd, ip, meta={"reason": "upgraded phone"})
        ev(f"EV-{case_id}-2", case_id, cid, acct, "beneficiary_transfer", t0 + timedelta(hours=3), "mobile", nd, ip,
           amount=round(rng.uniform(400, 4500), 2), meta={"note": "groceries"})

    # --- 4 benign password reset (typo/lockout, no device change, no beneficiary, tiny/no transfer) ---
    for i, (cid, acct, dev) in enumerate([c for c in custs if int(c[0][-4:]) in (5, 13, 24, 28)]):
        case_id = f"CASE-BPR-{i:04d}"; case(cur, case_id, cid, "benign_password_reset", False, "BENIGN")
        t0 = NOW - timedelta(hours=rng.randint(3, 55))
        ip = rng.choice(HOME_IP_PREFIXES) + f"{rng.randint(1,254)}.{rng.randint(1,254)}"
        ev(f"EV-{case_id}-1", case_id, cid, acct, "password_reset", t0, "web", dev, ip, meta={"reason": "forgot password"})
        ev(f"EV-{case_id}-2", case_id, cid, acct, "login", t0 + timedelta(minutes=7), "web", dev, ip)

    # --- 2 benign beneficiary (adding room-mate, small transfer, no device/recovery anomalies) ---
    for i, (cid, acct, dev) in enumerate([c for c in custs if int(c[0][-4:]) in (1, 22)]):
        case_id = f"CASE-BNE-{i:04d}"; case(cur, case_id, cid, "benign_beneficiary", False, "BENIGN")
        t0 = NOW - timedelta(hours=rng.randint(4, 50))
        ip = rng.choice(HOME_IP_PREFIXES) + f"{rng.randint(1,254)}.{rng.randint(1,254)}"
        ben_id = f"BEN-{case_id}"
        cur.execute("INSERT INTO beneficiaries(beneficiary_id, customer_id, account_id, name, bank, account_last4, added_at) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (ben_id, cid, acct, "Room-mate S", "State Bank of India", f"{rng.randint(1000,9999)}", t0))
        ev(f"EV-{case_id}-1", case_id, cid, acct, "beneficiary_added", t0, "mobile", dev, ip, meta={"beneficiary_id": ben_id})
        ev(f"EV-{case_id}-2", case_id, cid, acct, "beneficiary_transfer", t0 + timedelta(minutes=45), "mobile", dev, ip,
           amount=round(rng.uniform(800, 2500), 2), meta={"beneficiary_id": ben_id})

    # --- 2 benign travel (foreign IP + new-ish device + small txn; no recovery/beneficiary) ---
    for i, (cid, acct, dev) in enumerate([c for c in custs if int(c[0][-4:]) in (8, 27)]):
        case_id = f"CASE-BTV-{i:04d}"; case(cur, case_id, cid, "benign_travel", False, "BENIGN")
        t0 = NOW - timedelta(hours=rng.randint(3, 45))
        ip = rng.choice(FOREIGN_IP_PREFIXES) + f"{rng.randint(1,254)}.{rng.randint(1,254)}"
        ev(f"EV-{case_id}-1", case_id, cid, acct, "login", t0, "mobile", dev, ip, meta={"geo": "SG", "note": "business trip"})
        ev(f"EV-{case_id}-2", case_id, cid, acct, "beneficiary_transfer", t0 + timedelta(hours=2), "mobile", dev, ip,
           amount=round(rng.uniform(1500, 6000), 2), meta={"note": "hotel"})

    # --- 2 card-not-present fraud (NOT account takeover; tests ATO-rule specificity) ---
    for i, (cid, acct, dev) in enumerate([c for c in custs if int(c[0][-4:]) in (10, 32)]):
        case_id = f"CASE-CNP-{i:04d}"; case(cur, case_id, cid, "card_not_present_fraud", True, "OTHER_FRAUD")
        t0 = NOW - timedelta(hours=rng.randint(2, 40))
        ip = rng.choice(HOME_IP_PREFIXES) + f"{rng.randint(1,254)}.{rng.randint(1,254)}"
        for k in range(4):
            ev(f"EV-{case_id}-{k+1}", case_id, cid, acct, "card_not_present", t0 + timedelta(minutes=17 * k),
               "web", None, ip, amount=round(rng.uniform(900, 7500), 2), meta={"merchant": f"MERCH-{rng.randint(100,999)}", "cnp": True})

    # ---------- seed confirmed-pattern registry (structured form of Meko seeds) ----------
    patterns = [
        ("ATO-017", "ATO kill-chain v1: new device -> recovery change -> new beneficiary -> high-value transfer",
         ["new_device_login", "recovery_email_change", "beneficiary_added"],
         ["transfer_attempt", "beneficiary_transfer", "password_reset"],
         json.dumps(["new_device_login", "recovery_email_change", "beneficiary_added", "transfer_attempt"]),
         0.35, "hold", "confirmed",
         json.dumps({"kind": "synthetic_seed", "note": "Manufactured training pattern for the synthetic corpus; analyst-promoted flow demonstrated live during demo."})),
        ("ATO-104", "ATO variant: recovery change + new beneficiary + transfer (device age inconclusive)",
         ["recovery_email_change", "beneficiary_added"],
         ["transfer_attempt", "beneficiary_transfer"],
         json.dumps(["recovery_email_change", "beneficiary_added", "transfer_attempt"]),
         0.22, "step_up", "confirmed",
         json.dumps({"kind": "synthetic_seed"})),
        ("OTHER-001", "Card-not-present cluster: repeated small CNP charges, merchant dispersion",
         ["card_not_present"],
         [],
         json.dumps(["card_not_present", "card_not_present", "card_not_present"]),
         0.20, "hold", "confirmed",
         json.dumps({"kind": "synthetic_seed"})),
    ]
    for p in patterns:
        cur.execute("""INSERT INTO fraud_patterns(pattern_code, title, required_signals, optional_signals, sequence, risk_weight, action, status, provenance)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""", p)

    aud(conn, "generator", "synthetic_data_generated", {"seed": seed, "cases": 24})
    conn.commit()
    conn.close()

    # snapshot
    conn = connect()
    rows = []
    from src.database.db import fetch_all
    for r in fetch_all(conn, "SELECT * FROM events ORDER BY ts"):
        r = dict(r); r["ts"] = r["ts"].isoformat(); r["amount_inr"] = float(r["amount_inr"]) if r["amount_inr"] is not None else None
        rows.append(r)
    (ROOT / "data" / "synthetic_snapshot.json").write_text(json.dumps(rows, indent=1, default=str))
    conn.close()
    print(f"generated: customers={len(custs)} bg_events={bg_n} cases=24 seed={seed}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261128)
    ap.add_argument("--reset", action="store_true", help="DROP and recreate the schema first")
    a = ap.parse_args()
    if a.reset:
        print("dropping & recreating schema ...")
    gen(a.seed, a.reset)
    print("snapshot -> data/synthetic_snapshot.json")
