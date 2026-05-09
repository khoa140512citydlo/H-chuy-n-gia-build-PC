"""Working memory for storing known and inferred facts."""

from __future__ import annotations


class WorkingMemory:
    """Store facts, certainty factors and provenance metadata."""

    def __init__(self, initial_facts: dict[str, float] | None = None):
        self._facts: dict[str, float] = {}
        self._provenance: dict[str, dict] = {}
        for fact, cf in (initial_facts or {}).items():
            self.add_fact(fact, cf, source="user_input", parents=[])

    def add_fact(
        self,
        fact: str,
        cf: float = 1.0,
        source: str = "system",
        parents: list[str] | None = None,
        explanation: str = "",
    ) -> None:
        """Add or update a fact with the strongest certainty value."""
        if not fact:
            return
        cf = max(0.0, min(1.0, cf))
        previous_cf = self._facts.get(fact, -1.0)
        if cf >= previous_cf:
            self._facts[fact] = cf
            self._provenance[fact] = {
                "fact": fact,
                "cf": cf,
                "generated_by": source,
                "parents": parents or [],
                "explanation": explanation,
            }

    def has_fact(self, fact: str) -> bool:
        """Return True if the fact exists in working memory."""
        return fact in self._facts

    def get_cf(self, fact: str) -> float:
        """Return the CF for a fact, or 0 if unknown."""
        return self._facts.get(fact, 0.0)

    def get_all_facts(self) -> dict[str, float]:
        """Return a copy of all facts and their certainty values."""
        return dict(self._facts)

    def get_provenance(self, fact: str) -> dict:
        """Return provenance for a fact."""
        return dict(self._provenance.get(fact, {}))

    def get_all_provenance(self) -> dict[str, dict]:
        """Return provenance for all known facts."""
        return dict(self._provenance)
