from src.agents.base import BaseAgent
from src.detection.types import AgentResult, Finding

FOREIGN = ("185.220.", "45.148.", "103.75.")

class DeviceSessionAgent(BaseAgent):
    name = "device_session"
    def run(self, case, events, ctx):
        f = []
        nd = [e for e in events if e["event_type"] == "new_device_login"]
        if nd:
            f.append(Finding(self.name, "Login from a previously unseen device", 0.80, [nd[0]["event_id"]],
                             meta={"first_seen_device": True}))
        foreign = [e for e in events if str(e.get("ip_prefix", "")).startswith(FOREIGN)]
        if foreign:
            f.append(Finding(self.name, f"{len(foreign)} event(s) from an unseen network prefix", 0.72, [e["event_id"] for e in foreign]))
        if len(events) >= 4:
            span = (events[-1]["ts"] - events[0]["ts"]).total_seconds() / 3600
            if span <= 3:
                f.append(Finding(self.name, f"Unusual velocity: {len(events)} events in {span:.1f}h", 0.60, [e["event_id"] for e in events]))
        return AgentResult(self.name, f)
