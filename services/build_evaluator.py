"""Evaluate user-customized PC builds."""

from __future__ import annotations


BUDGET_LIMITS = {
    "budget_low": 10.0,
    "budget_medium": 15.0,
    "budget_upper_mid": 25.0,
    "budget_high": 40.0,
}

PURPOSE_LABELS = {
    "purpose_office": "học tập/văn phòng",
    "purpose_coding": "lập trình",
    "purpose_gaming": "gaming",
    "purpose_render": "đồ họa/render",
    "purpose_ai": "AI/deep learning",
}


def component_price(component: dict) -> float:
    return float(component.get("price_million_vnd", 0.0))


def format_price(value: float) -> str:
    if value == 0:
        return "0 triệu"
    return f"{value:.1f} triệu"


def total_price(configuration: dict[str, dict]) -> float:
    return round(sum(component_price(component) for component in configuration.values()), 1)


def _budget_limit(facts: dict[str, float]) -> float:
    for fact, limit in BUDGET_LIMITS.items():
        if fact in facts:
            return limit
    return 15.0


def _purpose_score(component: dict, facts: dict[str, float]) -> float:
    suitable_for = set(component.get("suitable_for", []))
    score = 0.65
    if "purpose_office" in facts and suitable_for.intersection({"office", "study"}):
        score = max(score, 1.0)
    if "purpose_coding" in facts and suitable_for.intersection({"coding", "heavy_coding", "general"}):
        score = max(score, 1.0)
    if "purpose_gaming" in facts and suitable_for.intersection({"gaming", "gaming_fullhd", "gaming_2k", "gaming_4k", "gaming_4k_light"}):
        score = max(score, 1.0)
    if "purpose_render" in facts and suitable_for.intersection({"render", "render_light"}):
        score = max(score, 1.0)
    if "purpose_ai" in facts and suitable_for.intersection({"ai", "ai_basic"}):
        score = max(score, 1.0)
    return score


def evaluate_custom_build(configuration: dict[str, dict], facts: dict[str, float]) -> dict:
    """Evaluate compatibility, budget fit and workload fit for a user-edited build."""
    cpu = configuration.get("CPU", {})
    gpu = configuration.get("GPU", {})
    ram = configuration.get("RAM", {})
    psu = configuration.get("PSU", {})
    mainboard = configuration.get("Mainboard", {})
    price = total_price(configuration)
    budget_limit = _budget_limit(facts)

    positives: list[str] = []
    issues: list[str] = []
    suggestions: list[str] = []

    if cpu and mainboard:
        if cpu.get("socket") == mainboard.get("socket"):
            positives.append(f"CPU dùng socket {cpu.get('socket')} khớp với mainboard.")
        else:
            issues.append(
                f"CPU socket {cpu.get('socket')} không khớp mainboard {mainboard.get('socket')}; cấu hình này không lắp được."
            )
            suggestions.append("Đổi CPU hoặc mainboard để cùng socket.")

    if ram and mainboard:
        if ram.get("ram_type") == mainboard.get("ram_type"):
            positives.append(f"RAM {ram.get('ram_type')} khớp với mainboard.")
        else:
            issues.append(
                f"RAM {ram.get('ram_type')} không khớp mainboard {mainboard.get('ram_type')}; máy sẽ không chạy."
            )
            suggestions.append("Chọn RAM đúng chuẩn DDR mà mainboard hỗ trợ.")

    if gpu and psu:
        required = int(gpu.get("required_psu", 0))
        watt = int(psu.get("watt", 0))
        if watt >= required:
            positives.append(f"PSU {watt}W đáp ứng yêu cầu GPU {required}W.")
        else:
            issues.append(f"PSU {watt}W không đủ cho GPU yêu cầu tối thiểu {required}W.")
            suggestions.append(f"Nâng PSU lên ít nhất {required}W, tốt hơn nên có thêm dư địa.")

    if "purpose_ai" in facts and gpu and not gpu.get("cuda_support", False):
        issues.append("Nhu cầu AI/deep learning nên ưu tiên GPU NVIDIA có CUDA; GPU đang chọn không hỗ trợ CUDA.")
        suggestions.append("Đổi sang RTX 3060, RTX 4060 hoặc RTX 4070 nếu chạy AI bằng CUDA.")

    if ("purpose_render" in facts or "purpose_ai" in facts) and ram and ram.get("capacity_gb", 0) < 32:
        issues.append("Render/AI với RAM dưới 32GB dễ thiếu bộ nhớ khi mở project lớn hoặc chạy mô hình.")
        suggestions.append("Nâng RAM lên 32GB.")

    if "resolution_2k" in facts or "resolution_4k" in facts:
        if gpu and gpu.get("vram_gb", 0) < 12:
            issues.append("Gaming 2K/4K nên có GPU mạnh hơn và VRAM tối thiểu 12GB.")
            suggestions.append("Cân nhắc RTX 4070 hoặc RX 7800 XT cho 2K/4K.")

    if price <= budget_limit:
        positives.append(f"Tổng giá {format_price(price)} nằm trong mức ngân sách khoảng {format_price(budget_limit)}.")
        budget_score = 1.0
    elif price <= budget_limit * 1.12:
        issues.append(f"Tổng giá {format_price(price)} hơi vượt ngân sách khoảng {format_price(budget_limit)}.")
        suggestions.append("Có thể hạ GPU/CPU hoặc SSD để cân lại chi phí.")
        budget_score = 0.75
    else:
        issues.append(f"Tổng giá {format_price(price)} vượt khá nhiều so với ngân sách khoảng {format_price(budget_limit)}.")
        suggestions.append("Nên giảm một bậc GPU, CPU hoặc nền tảng mainboard/RAM.")
        budget_score = 0.45

    purpose_scores = [_purpose_score(component, facts) for component in configuration.values()]
    purpose_score = sum(purpose_scores) / len(purpose_scores) if purpose_scores else 0.0
    hard_incompatibility = any("không khớp" in issue or "không đủ" in issue for issue in issues)
    compatibility_score = 1.0 if not hard_incompatibility else 0.1
    usage_penalty = 0.75 if any("nên" in issue or "dễ" in issue for issue in issues) else 1.0
    score = round(
        max(0.0, min(1.0, (compatibility_score * 0.45 + budget_score * 0.25 + purpose_score * 0.3) * usage_penalty)),
        3,
    )
    if hard_incompatibility:
        score = min(score, 0.45)

    if score >= 0.85:
        verdict = "Rất ổn"
    elif score >= 0.7:
        verdict = "Ổn, có thể dùng"
    elif score >= 0.5:
        verdict = "Dùng được nhưng chưa cân"
    else:
        verdict = "Không nên dùng cấu hình này"

    purpose = next((label for fact, label in PURPOSE_LABELS.items() if fact in facts), "nhu cầu đã chọn")
    summary = f"Cấu hình này đạt {score * 100:.1f}% cho nhu cầu {purpose}, tổng chi phí khoảng {format_price(price)}."

    return {
        "score": score,
        "verdict": verdict,
        "summary": summary,
        "total_price": price,
        "budget_limit": budget_limit,
        "positives": positives,
        "issues": issues,
        "suggestions": list(dict.fromkeys(suggestions)),
    }
