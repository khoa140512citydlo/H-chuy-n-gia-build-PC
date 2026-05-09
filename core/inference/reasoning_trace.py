"""Reasoning trace formatting helpers."""


def summarize_trace(trace: list[dict]) -> list[str]:
    """Return a compact human-readable trace summary."""
    return [
        f"{step.get('rule_id')} tạo {', '.join(step.get('conclusions', []))}"
        for step in trace
    ]
