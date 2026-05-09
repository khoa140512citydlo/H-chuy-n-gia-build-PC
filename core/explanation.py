"""Explanation helpers for recommendations and fired rules."""

from __future__ import annotations


def explain_recommendation(configuration: dict, fired_rules: list[dict], certainty_scores: dict[str, float]) -> dict:
    """Create human-readable explanations for each selected component."""
    explanations: dict[str, list[str]] = {}

    for component_type, component in configuration.items():
        related_notes = []
        facts = set(component.get("matched_facts", []))
        for rule in fired_rules:
            if facts.intersection(rule.get("conclusions", [])):
                related_notes.append(
                    f"{rule.get('id')} - {rule.get('name')}: {rule.get('explanation')}"
                )

        if not related_notes:
            suitable_for = ", ".join(component.get("suitable_for", []))
            related_notes.append(f"Phù hợp với: {suitable_for}. {component.get('notes', '')}")

        explanations[component_type] = related_notes

    explanations["certainty_summary"] = [
        f"{fact}: {cf:.2f}" for fact, cf in sorted(certainty_scores.items(), key=lambda item: item[0])
    ]
    return explanations


def explain_component_selection(
    configuration: dict,
    component_scores: dict[str, list[dict]],
    fact_provenance: dict[str, dict],
    rejected_components: list[dict],
) -> dict:
    """Explain selected and rejected components using provenance and score rows."""
    explanations: dict[str, list[str]] = {}
    rejection_by_name = {item["component"]: item["reason"] for item in rejected_components}

    for component_type, component in configuration.items():
        rows = component_scores.get(component_type, [])
        selected_row = next((row for row in rows if row["id"] == component["id"]), {})
        recommendation_fact = selected_row.get("recommendation_fact", f"recommend_{component['id']}")
        provenance = fact_provenance.get(recommendation_fact, {})
        notes = [
            f"{component['name']} được chọn vì đạt điểm phù hợp {selected_row.get('score', component.get('confidence', 0)):.2f}.",
            (
                "Điểm này cân bằng giữa mức phù hợp theo luật chuyên gia, độ tương thích, "
                "nhu cầu sử dụng và ngân sách."
            ),
        ]
        if provenance:
            parents = ", ".join(provenance.get("parents", []))
            notes.append(f"Hệ thống suy luận ra lựa chọn này từ các dấu hiệu: {parents}.")
            if provenance.get("explanation"):
                notes.append(provenance["explanation"])
        else:
            notes.append("Không có luật đề xuất trực tiếp, nhưng linh kiện vẫn là phương án phù hợp nhất sau khi chấm điểm.")

        rejected_same_type = [
            f"{row['name']} bị loại: {rejection_by_name.get(row['name'], 'điểm phù hợp thấp hơn lựa chọn hiện tại')}"
            for row in rows
            if row["status"] == "Rejected"
        ]
        notes.extend(rejected_same_type[:3])
        explanations[component_type] = notes

    return explanations


def format_fired_rules(fired_rules: list[dict]) -> list[dict]:
    """Return compact rule details for UI display."""
    return [
        {
            "id": rule.get("id"),
            "name": rule.get("name"),
            "priority": rule.get("priority", 5),
            "conditions": rule.get("conditions", []),
            "conclusions": rule.get("conclusions", []),
            "cf": rule.get("cf", 1.0),
            "explanation": rule.get("explanation", ""),
        }
        for rule in fired_rules
    ]
