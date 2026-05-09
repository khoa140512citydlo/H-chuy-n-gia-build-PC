"""Certainty Factor utilities.

The project uses a small positive-CF model:
- AND premises use min
- OR premises use max
- Rule propagation multiplies rule CF by premise CF
- Repeated positive evidence is combined with CF1 + CF2 - CF1 * CF2
"""

from __future__ import annotations


def combine_cf(cf1: float, cf2: float) -> float:
    """Combine two positive certainty factors."""
    cf1 = max(0.0, min(1.0, cf1))
    cf2 = max(0.0, min(1.0, cf2))
    return cf1 + cf2 - cf1 * cf2


def calculate_rule_cf(rule_cf: float, premise_cf: float) -> float:
    """Calculate the certainty of a conclusion inferred by a rule."""
    return max(0.0, min(1.0, rule_cf)) * max(0.0, min(1.0, premise_cf))


def premise_and_cf(list_cf: list[float]) -> float:
    """AND premise certainty uses the minimum CF."""
    return min(list_cf) if list_cf else 0.0


def premise_or_cf(list_cf: list[float]) -> float:
    """OR premise certainty uses the maximum CF."""
    return max(list_cf) if list_cf else 0.0
