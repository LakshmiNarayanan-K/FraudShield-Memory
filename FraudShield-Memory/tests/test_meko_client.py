import pytest
from src.memory.meko_client import FallbackMekoClient, MekoClient, MekoUnavailable

def test_fallback_is_explicitly_labeled():
    c = FallbackMekoClient()
    h = c.health()
    assert h["mode"] == "fallback"
    assert "not live meko" in h["note"].lower()

def test_fallback_roundtrip():
    c = FallbackMekoClient()
    r = c.memory_add("test hypothesis ATO-017", "fallback-confirmed", "test:agent", {"status": "hypothesis"})
    hits = c.memory_search("ATO-017", "fallback-confirmed", "test:agent")
    assert hits and hits[0]["id"] == r["id"]

def test_live_client_unreachable_raises_not_fakes():
    c = MekoClient(base_url="http://127.0.0.1:1/mcp", token="x")
    with pytest.raises(MekoUnavailable):
        c.datapacks()

def test_meko_live_health():
    import os
    if os.getenv("MEKO_LIVE") != "1":
        pytest.skip("set MEKO_LIVE=1 for live Meko smoke test")
    c = MekoClient()
    h = c.health()
    assert h["ok"] and h["mode"] == "live"
    hits = c.memory_search("ATO-017 account takeover", c.confirmed_datapack_id, "fraudshield:test", limit=5)
    assert any("ATO-017" in c.hit_text(x) for x in hits)
    c.close()
