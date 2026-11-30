"""Shared data structures for agents and the decision engine."""
from dataclasses import dataclass, field, asdict
from typing import Any

@dataclass
class Finding:
    agent: str
    claim: str
    confidence: float               # 0..1
    evidence_event_ids: list[str] = field(default_factory=list)
    weight_hint: float | None = None   # optional suggested risk weight (used by historical agent)
    meta: dict[str, Any] = field(default_factory=dict)

    def to_dict(self):
        return asdict(self)

@dataclass
class AgentResult:
    agent: str
    findings: list[Finding] = field(default_factory=list)
    notes: str = ""

    def to_dict(self):
        return {"agent": self.agent, "notes": self.notes, "findings": [f.to_dict() for f in self.findings]}

@dataclass
class RuleHit:
    rule_id: str
    weight: float                   # signed; negative = counter-evidence
    note: str
    evidence_event_ids: list[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)

@dataclass
class Decision:
    case_id: str
    risk_score: float
    risk_level: str
    recommended_action: str
    rule_ids: list[str]
    evidence_event_ids: list[str]
    retrieved_memory_ids: list[str]
    explanation: str
    components: list[RuleHit] = field(default_factory=list)
    engine_version: str = "weighted-rules-1.0"

    def to_dict(self):
        d = asdict(self)
        d["components"] = [c.to_dict() for c in self.components]
        return d
