"""Backward-compatible data loading helpers."""

from __future__ import annotations

from core.knowledge_base.component_loader import load_components
from core.knowledge_base.rule_loader import load_rules


__all__ = ["load_components", "load_rules"]
