import networkx as nx
from src.agents.base import BaseAgent
from src.detection.types import AgentResult, Finding

class GraphCorrelationAgent(BaseAgent):
    """Connects events that share artifacts (device, network, beneficiary, account)."""
    name = "graph_correlation"
    def run(self, case, events, ctx):
        g = nx.Graph()
        ev_nodes = {}
        for e in events:
            ev_nodes[e["event_id"]] = e
            g.add_node(e["event_id"], kind="event")
            for kind, key in (("device", e.get("device_id")), ("account", e.get("account_id")),
                              ("ip", e.get("ip_prefix")), ("customer", e.get("customer_id"))):
                if key:
                    g.add_node(f"{kind}:{key}", kind=kind)
                    g.add_edge(e["event_id"], f"{kind}:{key}")
            ben = (e.get("metadata") or {}).get("beneficiary_id") if isinstance(e.get("metadata"), dict) else None
            if ben:
                g.add_node(f"beneficiary:{ben}", kind="beneficiary")
                g.add_edge(e["event_id"], f"beneficiary:{ben}")
        suspicious_types = {"new_device_login", "recovery_email_change", "recovery_phone_change", "beneficiary_added", "transfer_attempt"}
        sus_events = [eid for eid, e in ev_nodes.items() if e["event_type"] in suspicious_types]
        component = set()
        for eid in sus_events:
            if eid in g:
                component |= nx.node_connected_component(g, eid)
        linked_events = sorted(n for n in component if n in ev_nodes)
        f = []
        if len(linked_events) >= 3:
            f.append(Finding(self.name,
                             f"Connected cluster of {len(linked_events)} suspicious events sharing device/network/payee context",
                             0.83, linked_events,
                             meta={"nodes": len(component), "edges": g.number_of_edges()}))
        return AgentResult(self.name, f,
                           notes=f"graph: {g.number_of_nodes()} nodes / {g.number_of_edges()} edges")

    def edges(self, events):
        """Entity edges for persistence/visualization."""
        out = []
        for e in events:
            if e.get("device_id"):
                out.append((e["customer_id"], "customer", e["device_id"], "device", "owns_device_in_case"))
            if e.get("account_id") and e.get("device_id"):
                out.append((e["account_id"], "account", e["device_id"], "device", "session_device"))
            if e.get("account_id") and e.get("ip_prefix"):
                out.append((e["account_id"], "account", e["ip_prefix"], "ip_prefix", "accessed_from"))
            ben = (e.get("metadata") or {}).get("beneficiary_id") if isinstance(e.get("metadata"), dict) else None
            if ben and e.get("account_id"):
                out.append((e["account_id"], "account", ben, "beneficiary", "transfers_to"))
        return out
