"""Forward-chaining inference engine."""

from __future__ import annotations

from .certainty_factor import calculate_rule_cf, combine_cf, premise_and_cf
from .working_memory import WorkingMemory


class InferenceEngine:
    """Apply IF-THEN rules until no new facts can be inferred."""

    def __init__(
        self,
        rules: list[dict],
        working_memory: WorkingMemory,
        fired_rule_ids: set[str] | None = None,
        phase: str = "reasoning",
    ):
        self.rules = sorted(rules, key=lambda rule: int(rule.get("priority", 5)), reverse=True)
        self.working_memory = working_memory
        self.fired_rule_ids: set[str] = set(fired_rule_ids or set())
        self.phase = phase
        self.fired_rules: list[dict] = []
        self.certainty_scores: dict[str, float] = working_memory.get_all_facts()
        self.reasoning_trace: list[dict] = []
        self.partial_matches: list[dict] = []

    def _conditions_met(self, conditions: list[str]) -> bool:
        return all(self.working_memory.has_fact(condition) for condition in conditions)

    def _premise_cf(self, conditions: list[str]) -> float:
        return premise_and_cf([self.working_memory.get_cf(condition) for condition in conditions])

    def _record_partial_match(self, rule: dict) -> None:
        conditions = rule.get("conditions", [])
        if not conditions:
            return
        matched = [condition for condition in conditions if self.working_memory.has_fact(condition)]
        if not matched or len(matched) == len(conditions):
            return
        missing = [condition for condition in conditions if condition not in matched]
        confidence = len(matched) / len(conditions)
        item = {
            "rule_id": rule.get("id"),
            "rule_name": rule.get("name", ""),
            "matched_conditions": matched,
            "missing_conditions": missing,
            "partial_score": round(confidence, 3),
            "possible_conclusions": rule.get("conclusions", []),
            "explanation": rule.get("explanation", ""),
        }
        key = (item["rule_id"], tuple(matched), tuple(missing))
        existing = {
            (entry["rule_id"], tuple(entry["matched_conditions"]), tuple(entry["missing_conditions"]))
            for entry in self.partial_matches
        }
        if key not in existing:
            self.partial_matches.append(item)

    def run(self) -> dict:
        """Run forward chaining and return final reasoning artifacts."""
        changed = True

        while changed:
            changed = False
            for rule in self.rules:
                rule_id = rule.get("id")
                if rule_id in self.fired_rule_ids:
                    continue

                conditions = rule.get("conditions", [])
                conclusions = rule.get("conclusions", [])
                if not self._conditions_met(conditions):
                    self._record_partial_match(rule)
                    continue

                premise_cf = self._premise_cf(conditions)
                inferred_cf = calculate_rule_cf(float(rule.get("cf", 1.0)), premise_cf)

                produced_new_information = False
                for conclusion in conclusions:
                    previous_cf = self.certainty_scores.get(conclusion, 0.0)
                    combined = combine_cf(previous_cf, inferred_cf) if previous_cf else inferred_cf
                    self.certainty_scores[conclusion] = combined

                    if not self.working_memory.has_fact(conclusion) or combined > self.working_memory.get_cf(conclusion):
                        self.working_memory.add_fact(
                            conclusion,
                            combined,
                            source=rule_id,
                            parents=conditions,
                            explanation=rule.get("explanation", ""),
                        )
                        produced_new_information = True

                self.fired_rule_ids.add(rule_id)
                self.fired_rules.append(rule)
                self.reasoning_trace.append(
                    {
                        "rule_id": rule_id,
                        "rule_name": rule.get("name", ""),
                        "phase": self.phase,
                        "priority": int(rule.get("priority", 5)),
                        "conditions": conditions,
                        "conclusions": conclusions,
                        "premise_cf": round(premise_cf, 3),
                        "rule_cf": round(float(rule.get("cf", 1.0)), 3),
                        "inferred_cf": round(inferred_cf, 3),
                        "explanation": rule.get("explanation", ""),
                    }
                )
                changed = changed or produced_new_information

        return {
            "final_facts": self.working_memory.get_all_facts(),
            "fired_rules": self.fired_rules,
            "certainty_scores": self.certainty_scores,
            "reasoning_trace": self.reasoning_trace,
            "fact_provenance": self.working_memory.get_all_provenance(),
            "partial_matches": sorted(self.partial_matches, key=lambda item: item["partial_score"], reverse=True),
        }
