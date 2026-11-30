from datetime import timedelta
from src.agents.base import BaseAgent
from src.detection.types import AgentResult, Finding

class IdentityAgent(BaseAgent):
    name = "identity"
    def run(self, case, events, ctx):
        f = []
        rec = [e for e in events if e["event_type"] in ("recovery_email_change", "recovery_phone_change")]
        resets = [e for e in events if e["event_type"] == "password_reset"]
        nd = [e for e in events if e["event_type"] == "new_device_login"]
        if rec and nd:
            dt = (rec[0]["ts"] - nd[0]["ts"]).total_seconds() / 60
            f.append(Finding(self.name, f"Recovery contact changed {dt:.0f} minutes after a new-device login",
                             0.86, [nd[0]["event_id"], rec[0]["event_id"]],
                             meta={"minutes_after_device": dt}))
        elif rec:
            f.append(Finding(self.name, "Recovery contact changed without an adjacent new device", 0.45, [rec[0]["event_id"]]))
        if resets and not rec:
            f.append(Finding(self.name, "Standalone password reset, no contact-change escalation", 0.30, [resets[0]["event_id"]]))
        return AgentResult(self.name, f)
