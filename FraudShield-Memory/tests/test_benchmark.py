import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location("run_benchmark", Path(__file__).parents[1] / "scripts" / "run_benchmark.py")

def _mod():
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def test_metrics_math():
    m = _mod()
    rows = [
        {"predicted_alert": True, "ground_truth": "ATO", "blocked_or_held": True, "delay_events": 3, "retrieved": ["x"], "n_evidence": 6, "runtime_ms": 10},
        {"predicted_alert": True, "ground_truth": "ATO", "blocked_or_held": False, "delay_events": 4, "retrieved": ["y"], "n_evidence": 2, "runtime_ms": 12},
        {"predicted_alert": False, "ground_truth": "BENIGN", "blocked_or_held": False, "delay_events": None, "retrieved": [], "n_evidence": 0, "runtime_ms": 8},
        {"predicted_alert": True, "ground_truth": "BENIGN", "blocked_or_held": False, "delay_events": None, "retrieved": [], "n_evidence": 2, "runtime_ms": 9},
    ]
    out = m.metrics(rows, memory_enabled=True)
    assert out["tp"] == 2 and out["fp"] == 1 and out["fn"] == 0 and out["tn"] == 1
    assert abs(out["precision"] - round(2 / 3, 4)) < 1e-9
    assert out["recall"] == 1.0
    assert out["false_positive_rate"] == 0.5
    assert out["ato_cashout_stopped_rate"] == 0.5
    assert out["ato_detection_delay_events_mean"] == 3.5
    assert out["pattern_retrieval_hit_rate"] == 1.0
    assert out["evidence_completeness_tp"] == 0.5
