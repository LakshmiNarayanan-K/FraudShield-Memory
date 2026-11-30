import os
import pytest
from src.detection.pipeline import investigate

def test_flagship_baseline_stops_at_step_up():
    d = investigate("CASE-ATO-0007", memory_enabled=False, persist=False, record_meko=False)
    assert d["recommended_action"] == "step_up"
    assert d["retrieved_memory_ids"] == []

@pytest.mark.skipif(os.getenv("MEKO_LIVE") != "1", reason="live Meko test; set MEKO_LIVE=1")
def test_flagship_with_live_memory_blocks():
    d = investigate("CASE-ATO-0007", memory_enabled=True, persist=False, record_meko=False)
    assert d["recommended_action"] in ("hold", "block")
    assert d["retrieved_memory_ids"], "expected Meko retrieval ids"
    assert any("MEM_ATO-017" == r for r in d["rule_ids"])

def test_benign_case_allows():
    d = investigate("CASE-BND-0000", memory_enabled=False, persist=False, record_meko=False)
    assert d["recommended_action"] == "allow"
