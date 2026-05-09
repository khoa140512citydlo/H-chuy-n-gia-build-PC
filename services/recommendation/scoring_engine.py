"""Component scoring facade."""

from services.component_selector import ComponentSelector


def score_components(components: dict, facts: dict[str, float]) -> dict:
    """Return score tables without exposing UI code."""
    return ComponentSelector(components).select(facts)["component_scores"]
