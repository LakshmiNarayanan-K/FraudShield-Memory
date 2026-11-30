from src.agents.base import BaseAgent
from src.detection.types import AgentResult, Finding

class PaymentAgent(BaseAgent):
    name = "payment"
    def run(self, case, events, ctx):
        f = []
        ben = [e for e in events if e["event_type"] == "beneficiary_added"]
        transfers = [e for e in events if e["amount_inr"] is not None and e["event_type"] in ("transfer_attempt", "beneficiary_transfer")]
        if ben:
            f.append(Finding(self.name, "New payee beneficiary created during an active session", 0.78, [b["event_id"] for b in ben]))
        for t in transfers:
            amt = float(t["amount_inr"])
            base = float(case.get("avg_txn_inr") or 1200.0)
            if amt >= base * 8:
                f.append(Finding(self.name, f"Transfer of ₹{amt:,.0f} is {amt/base:.1f}x the customer's typical ticket", 0.81, [t["event_id"]], meta={"ratio": amt / base}))
            elif amt >= 20000:
                f.append(Finding(self.name, f"Material transfer of ₹{amt:,.0f}", 0.55, [t["event_id"]]))
        return AgentResult(self.name, f)
