"""Helpers for custom build state."""


def replace_component(configuration: dict[str, dict], component_type: str, component: dict) -> dict[str, dict]:
    """Return a new configuration with one component replaced."""
    updated = dict(configuration)
    updated[component_type] = dict(component)
    return updated
