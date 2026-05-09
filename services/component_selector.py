"""Component scoring and selection from inferred recommendation facts."""

from __future__ import annotations

from core.certainty_factor import combine_cf


BUDGET_LEVELS = {"budget_low": 1, "budget_medium": 2, "budget_upper_mid": 3, "budget_high": 4}
PURPOSE_TAGS = {
    "purpose_office": ["office", "study"],
    "purpose_coding": ["coding", "heavy_coding", "general"],
    "purpose_gaming": ["gaming", "gaming_fullhd", "gaming_2k", "gaming_4k", "gaming_4k_light"],
    "purpose_render": ["render", "render_light"],
    "purpose_ai": ["ai", "ai_basic"],
}
RESOLUTION_TAGS = {
    "resolution_full_hd": ["gaming_fullhd"],
    "resolution_2k": ["gaming_2k", "gaming_2k_light"],
    "resolution_4k": ["gaming_4k", "gaming_4k_light"],
}
COMPONENT_TYPES = ["CPU", "GPU", "RAM", "SSD", "PSU", "Mainboard"]


class ComponentSelector:
    """Rank every component and select the best build."""

    def __init__(self, components: dict):
        self.components = components
        self.index = {item["id"]: item for items in components.values() for item in items}

    def _budget_level(self, facts: dict[str, float]) -> int:
        for fact, level in BUDGET_LEVELS.items():
            if fact in facts:
                return level
        return 2

    def _recommendation_cf(self, component_id: str, facts: dict[str, float]) -> float:
        exact_fact = f"recommend_{component_id}"
        if exact_fact in facts:
            return facts[exact_fact]
        kind = component_id.split("_", 1)[0]
        weak = [cf * 0.35 for fact, cf in facts.items() if fact.startswith(f"recommend_{kind}_")]
        return max(weak) if weak else 0.0

    def _budget_match(self, component: dict, budget_level: int) -> float:
        price_level = int(component.get("price_level", budget_level))
        if price_level <= budget_level:
            return 1.0
        if price_level == budget_level + 1:
            return 0.65
        return 0.25

    def _purpose_match(self, component: dict, facts: dict[str, float]) -> float:
        suitable_for = set(component.get("suitable_for", []))
        scores = []
        for fact, tags in PURPOSE_TAGS.items():
            if fact in facts:
                scores.append(1.0 if suitable_for.intersection(tags) else 0.45)
        for fact, tags in RESOLUTION_TAGS.items():
            if fact in facts:
                scores.append(1.0 if suitable_for.intersection(tags) else 0.55)
        return max(scores) if scores else 0.6

    def _component_penalty(self, component: dict, facts: dict[str, float]) -> tuple[float, list[str]]:
        reasons = []
        multiplier = 1.0
        ctype = component["type"]
        reject_fact = f"reject_{component['id']}"

        if reject_fact in facts:
            multiplier = 0.0
            reasons.append("Linh kiện này bị loại bởi luật chuyên gia.")

        if ctype == "GPU" and "need_ai_pc" in facts and not component.get("cuda_support", False):
            multiplier *= 0.25
            reasons.append("AI/deep learning cần CUDA; GPU này không hỗ trợ CUDA.")
        if ctype == "GPU" and ("need_gaming_2k" in facts or "need_gaming_4k" in facts):
            if component.get("vram_gb", 0) < 12:
                multiplier *= 0.55
                reasons.append("Gaming 2K/4K nên có GPU mạnh và VRAM từ 12GB.")
        if ctype == "RAM" and ("need_ai_pc" in facts or "need_render_pc" in facts):
            if component.get("capacity_gb", 0) < 32:
                multiplier *= 0.35
                reasons.append("Render/AI nên có tối thiểu 32GB RAM.")
        if ctype == "PSU":
            required = (
                750
                if "require_psu_750w" in facts
                else 650
                if "require_psu_650w" in facts
                else 550
                if "require_psu_550w" in facts
                else 0
            )
            if required and component.get("watt", 0) < required:
                multiplier = 0.0
                reasons.append(f"PSU {component.get('watt')}W không đáp ứng yêu cầu {required}W.")
        if "need_power_efficient" in facts and ctype == "GPU" and component.get("power_level", 1) >= 4:
            multiplier *= 0.65
            reasons.append("Người dùng cần tiết kiệm điện; GPU này tiêu thụ điện cao.")
        return multiplier, reasons

    def _rerank_mainboards_for_selected_parts(self, scored: list[dict], configuration: dict) -> list[dict]:
        """Prefer boards that actually match the selected CPU socket and RAM type."""
        cpu = configuration.get("CPU", {})
        ram = configuration.get("RAM", {})
        adjusted: list[dict] = []

        for row in scored:
            item = dict(row)
            board = self.index[item["id"]]
            reasons = list(item.get("rejection_reasons", []))
            score = item["score"]

            if cpu:
                if board.get("socket") == cpu.get("socket"):
                    score += 0.12
                else:
                    score *= 0.2
                    reasons.append(f"Socket mainboard {board.get('socket')} không khớp CPU {cpu.get('socket')}.")

            if ram:
                if board.get("ram_type") == ram.get("ram_type"):
                    score += 0.08
                else:
                    score *= 0.35
                    reasons.append(f"Mainboard dùng {board.get('ram_type')} không khớp RAM {ram.get('ram_type')}.")

            item["score"] = round(max(0.0, min(1.0, score)), 3)
            item["rejection_reasons"] = reasons
            item["status"] = "Rejected" if reasons and item["score"] < 0.5 else item["status"]
            adjusted.append(item)

        adjusted.sort(key=lambda item: item["score"], reverse=True)
        return adjusted

    def _score_component(self, component: dict, facts: dict[str, float], budget_level: int) -> dict:
        reasoning_cf = self._recommendation_cf(component["id"], facts)
        budget_match = self._budget_match(component, budget_level)
        purpose_match = self._purpose_match(component, facts)
        compatibility_multiplier, rejection_reasons = self._component_penalty(component, facts)
        compatibility_score = compatibility_multiplier
        weighted_score = (
            reasoning_cf * 0.35
            + compatibility_score * 0.30
            + purpose_match * 0.20
            + budget_match * 0.15
        )
        if reasoning_cf == 0:
            weighted_score *= 0.45
        weighted_score *= compatibility_multiplier

        status = "Alternative"
        if compatibility_multiplier == 0 or weighted_score < 0.35:
            status = "Rejected"
        elif reasoning_cf < 0.45:
            status = "Weak match"

        return {
            "id": component["id"],
            "name": component["name"],
            "type": component["type"],
            "score": round(max(0.0, min(1.0, weighted_score)), 3),
            "reasoning_cf": round(reasoning_cf, 3),
            "compatibility_score": round(compatibility_score, 3),
            "budget_match": round(budget_match, 3),
            "purpose_match": round(purpose_match, 3),
            "status": status,
            "rejection_reasons": rejection_reasons,
            "recommendation_fact": f"recommend_{component['id']}",
        }

    def _compatibility_bonus_facts(self, configuration: dict) -> dict[str, float]:
        cpu = configuration.get("CPU", {})
        ram = configuration.get("RAM", {})
        psu = configuration.get("PSU", {})
        gpu = configuration.get("GPU", {})
        mainboard = configuration.get("Mainboard", {})
        facts: dict[str, float] = {}
        if cpu and mainboard:
            facts["compatible_socket" if cpu.get("socket") == mainboard.get("socket") else "incompatible_socket"] = 1.0
        if ram and mainboard:
            if ram.get("ram_type") == mainboard.get("ram_type"):
                facts["compatible_ram_type"] = 1.0
                facts["compatible_ram"] = 1.0
            else:
                facts["incompatible_ram"] = 1.0
        if gpu and psu:
            facts["sufficient_psu" if psu.get("watt", 0) >= gpu.get("required_psu", 0) else "insufficient_psu"] = 1.0
        if gpu and gpu.get("cuda_support"):
            facts["selected_cuda_gpu"] = 1.0
        if gpu:
            facts["enough_vram" if gpu.get("vram_gb", 0) >= 12 else "low_vram_for_4k"] = 1.0
        return facts

    def select(self, facts: dict[str, float]) -> dict:
        budget_level = self._budget_level(facts)
        score_tables: dict[str, list[dict]] = {}
        configuration: dict[str, dict] = {}
        for component_type in COMPONENT_TYPES:
            scored = [
                self._score_component(component, facts, budget_level)
                for component in self.components.get(component_type, [])
            ]
            if component_type == "Mainboard":
                scored = self._rerank_mainboards_for_selected_parts(scored, configuration)
            scored.sort(key=lambda item: item["score"], reverse=True)
            if scored:
                selected_row = next((row for row in scored if row["status"] != "Rejected"), scored[0])
                for row in scored:
                    if row["id"] == selected_row["id"]:
                        row["status"] = "Selected"
                    elif row["status"] == "Selected":
                        row["status"] = "Alternative"

                selected = dict(self.index[selected_row["id"]])
                selected["confidence"] = selected_row["score"]
                selected["matched_facts"] = [selected_row["recommendation_fact"]] if selected_row["recommendation_fact"] in facts else []
                configuration[component_type] = selected
            score_tables[component_type] = scored

        selected_facts = self._compatibility_bonus_facts(configuration)
        rejected_components = []
        for rows in score_tables.values():
            for row in rows:
                if row["status"] == "Rejected" or row["rejection_reasons"]:
                    rejected_components.append(
                        {
                            "component": row["name"],
                            "type": row["type"],
                            "score": row["score"],
                            "reason": "; ".join(row["rejection_reasons"]) or "Điểm phù hợp thấp hơn ngưỡng.",
                        }
                    )
        return {
            "configuration": configuration,
            "component_scores": score_tables,
            "rejected_components": rejected_components,
            "selection_facts": selected_facts,
            "overall_score": self._overall_score(score_tables, selected_facts),
        }

    def _overall_score(self, score_tables: dict[str, list[dict]], compatibility_facts: dict[str, float]) -> float:
        selected_rows = [
            next((row for row in rows if row.get("status") == "Selected"), rows[0])
            for rows in score_tables.values()
            if rows
        ]
        if not selected_rows:
            return 0.0
        reasoning_cf = sum(row["reasoning_cf"] for row in selected_rows) / len(selected_rows)
        budget_match = sum(row["budget_match"] for row in selected_rows) / len(selected_rows)
        purpose_match = sum(row["purpose_match"] for row in selected_rows) / len(selected_rows)
        compatibility_score = 1.0
        if "insufficient_psu" in compatibility_facts:
            compatibility_score = 0.0
        elif "incompatible_socket" in compatibility_facts or "incompatible_ram" in compatibility_facts:
            compatibility_score = 0.2
        score = reasoning_cf * 0.35 + compatibility_score * 0.30 + purpose_match * 0.20 + budget_match * 0.15
        return round(max(0.0, min(1.0, score)), 3)


def merge_selection_facts(facts: dict[str, float], selection_facts: dict[str, float]) -> dict[str, float]:
    """Merge post-selection compatibility facts with existing CF facts."""
    merged = dict(facts)
    for fact, cf in selection_facts.items():
        merged[fact] = combine_cf(merged.get(fact, 0.0), cf) if fact in merged else cf
    return merged
