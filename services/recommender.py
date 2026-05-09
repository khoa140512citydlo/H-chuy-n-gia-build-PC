"""Backward-compatible recommender wrapper.

The old hardcoded tier mapping has been removed. This wrapper delegates to the
symbolic component selector, which ranks components from inferred
``recommend_<component_id>`` facts.
"""

from __future__ import annotations

from .component_selector import ComponentSelector


class PCRecommender(ComponentSelector):
    """Alias kept so older imports continue to work."""
