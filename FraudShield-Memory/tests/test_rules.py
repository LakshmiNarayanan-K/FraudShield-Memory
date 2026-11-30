"""Rule-layer unit tests — pure, no DB, no Meko."""
from datetime import datetime, timezone, timedelta
from src.detection import rules
from src.detection.types import RuleHit

BASE = datetime(2026, 11, 17, 15, 0, tzinfo=timezone.utc)
def ev(eid, etype, minutes=0, amount=None, ip="49.36.10.11", hour=None):
    ts = BASE + timedelta(minutes=minutes)
    if hour is not None:
        ts = ts.replace(hour=hour)
    return {"event_id": eid, "event_type": etype, "ts": ts, "ip_prefix": ip,
            "amount_inr": amount, "device_id": f"DEV-{eid[:3]}", "customer_id": "CUST-T", "account_id": "ACCT-T",
            "metadata": {}}

def test_flagship_kill_chain_weights():
    evs = [ev("E1", "new_device_login", 0, ip="185.220.104.64"),
           ev("E2", "recovery_email_change", 12),
           ev("E3", "beneficiary_added", 30),
           ev("E4", "transfer_attempt", 55, 49900)]
    hits = rules.evaluate_rules(evs, memory_hits=None)
    ids = [h.rule_id for h in hits]
    for rid in ["R1_NEW_DEVICE", "R2_RECOVERY_AFTER_DEVICE", "R3_NEW_BENEFICIARY",
                "R4_MATERIAL_TRANSFER_AFTER_BENEFICIARY", "R5_KILL_CHAIN_ORDER", "R6_UNSEEN_NETWORK",
                "R7_LARGE_AMOUNT", "R8_VELOCITY"]:
        assert rid in ids, rid
    score = rules.score_from_hits(hits)
    assert rules.level_and_action(score)[1] == "step_up"      # frozen design: rules alone stop at challenge

def test_memory_hit_escalates_to_block():
    evs = [ev("E1", "new_device_login", 0, ip="185.220.104.64"),
           ev("E2", "recovery_email_change", 12),
           ev("E3", "beneficiary_added", 30),
           ev("E4", "transfer_attempt", 55, 49900)]
    mem = [RuleHit("MEM_ATO-017", 0.30, "playbook", ["E1", "E2", "E3"])]
    hits = rules.evaluate_rules(evs, memory_hits=mem)
    assert rules.level_and_action(rules.score_from_hits(hits))[1] == "block"

def test_shuffled_order_misses_kill_chain_rule():
    evs = [ev("E4", "transfer_attempt", 0, 49900), ev("E3", "beneficiary_added", 1),
           ev("E2", "recovery_email_change", 2), ev("E1", "new_device_login", 3)]
    hits = rules.evaluate_rules(evs)
    assert "R5_KILL_CHAIN_ORDER" not in [h.rule_id for h in hits]

def test_small_amounts_counter_evidence():
    evs = [ev("E1", "beneficiary_transfer", 0, 500)]
    hits = rules.evaluate_rules(evs)
    assert any(h.rule_id == "C2_SMALL_AMOUNTS" and h.weight < 0 for h in hits)

def test_benign_reset_counter_evidence():
    evs = [ev("E1", "password_reset", 0), ev("E2", "login", 5)]
    hits = rules.evaluate_rules(evs)
    assert any(h.rule_id == "C3_RECENT_RESET_BENIGN" for h in hits)

def test_counter_evidence_does_not_fire_when_beneficiary_present():
    evs = [ev("E1", "password_reset", 0), ev("E2", "new_device_login", 1),
           ev("E3", "beneficiary_added", 2)]
    hits = rules.evaluate_rules(evs)
    assert "C3_RECENT_RESET_BENIGN" not in [h.rule_id for h in hits]

def test_score_clamped_and_level_boundaries():
    hi = rules.score_from_hits([RuleHit("X", 5.0, "x")])
    lo = rules.score_from_hits([RuleHit("X", -5.0, "x")])
    assert hi == 1.0 and lo == 0.0
    assert rules.level_and_action(0.34)[1] == "allow"
    assert rules.level_and_action(0.35)[1] == "step_up"
    assert rules.level_and_action(0.60)[1] == "hold"
    assert rules.level_and_action(0.78)[1] == "block"
