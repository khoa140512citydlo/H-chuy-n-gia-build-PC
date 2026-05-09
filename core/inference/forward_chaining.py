"""Forward chaining facade."""

from core.inference_engine import InferenceEngine


def run_forward_chaining(rules: list[dict], working_memory, **kwargs) -> dict:
    """Run the project's forward-chaining inference engine."""
    return InferenceEngine(rules, working_memory, **kwargs).run()
