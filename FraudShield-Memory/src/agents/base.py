from src.detection.types import AgentResult, Finding

class BaseAgent:
    name = "base"
    def run(self, case, events, ctx):  # pragma: no cover - interface
        raise NotImplementedError
