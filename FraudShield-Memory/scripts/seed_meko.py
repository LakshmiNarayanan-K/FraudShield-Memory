#!/usr/bin/env python3
"""Seed the fs-confirmed-patterns Meko datapack with SYNTHETIC confirmed pattern cards.

Idempotent: searches for each pattern code first and skips ones already present.
Seeds are labeled synthetic in text and metadata — they are not real criminal intelligence.
"""
import sys
from src.memory.meko_client import MekoClient

PATTERNS = [
    ("ATO-017",
     "CONFIRMED SYNTHETIC attack pattern ATO-017 (fraud-intelligence seed, synthetic corpus): "
     "account takeover kill-chain — (1) login from a previously unseen device from an unseen network, "
     "(2) recovery email/phone changed within ~25 minutes, (3) new payee beneficiary added, "
     "(4) high-value transfer attempt (₹25,000–₹75,000 typical). "
     "Recommended response: step-up authentication AND temporary hold on outbound transfers; analyst review. "
     "Signals are individually weak; the ordered sequence is the attack."),
    ("ATO-104",
     "CONFIRMED SYNTHETIC attack pattern ATO-104 (fraud-intelligence seed, synthetic corpus): "
     "account takeover variant — recovery contact change followed within an hour by a new beneficiary and a "
     "transfer attempt, with or without an intervening new device. "
     "Recommended response: step-up authentication at minimum; hold if a new device is also present."),
    ("OTHER-001",
     "CONFIRMED SYNTHETIC attack pattern OTHER-001 (synthetic corpus): card-not-present cluster — "
     "repeated small card-not-present charges across dispersed merchants in under an hour, "
     "no device or recovery-contact anomaly. Typical value ₹900–₹7,500 per charge. "
     "Recommended response: hold card-not-present channel, notify customer, review merchant dispersion. "
     "Not an account takeover."),
]

def main():
    client = MekoClient()
    h = client.health()
    print("meko health:", h)
    if not h.get("ok"):
        sys.exit("Meko is not available; refusing to seed.")
    for code, text in PATTERNS:
        hits = client.memory_search(code, client.confirmed_datapack_id, "fraudshield:seeder", limit=5)
        if any(code in client.hit_text(x) for x in hits):
            print(f"skip {code}: already present ({len(hits)} candidate(s))")
            continue
        res = client.memory_add(text=text, datapack_id=client.confirmed_datapack_id,
                                agent_id="fraudshield:seeder",
                                metadata={"pattern_code": code, "kind": "synthetic_seed",
                                          "status": "confirmed", "synthetic": True})
        print(f"seeded {code}:", res)
    client.close()

if __name__ == "__main__":
    main()
