"""Build profile and real-world capability summaries."""

from __future__ import annotations


def estimate_power_draw(configuration: dict[str, dict]) -> int:
    cpu = configuration.get("CPU", {})
    gpu = configuration.get("GPU", {})
    base_system = 80
    return int(cpu.get("tdp", 0) + gpu.get("required_psu", 0) * 0.55 + base_system)


def infer_build_profile(configuration: dict[str, dict], facts: dict[str, float]) -> dict:
    gpu = configuration.get("GPU", {})
    ram = configuration.get("RAM", {})
    mainboard = configuration.get("Mainboard", {})
    total_vram = int(gpu.get("vram_gb", 0))
    ram_capacity = int(ram.get("capacity_gb", 0))

    if "purpose_ai" in facts:
        if gpu.get("cuda_support") and total_vram >= 12 and ram_capacity >= 32:
            profile = "Máy AI cá nhân"
            profile_fact = "build_ai_workstation"
        else:
            profile = "Máy học AI cơ bản"
            profile_fact = "build_ai_starter"
    elif "purpose_render" in facts:
        profile = "Máy sáng tạo nội dung"
        profile_fact = "build_creator"
    elif "purpose_gaming" in facts:
        if "resolution_4k" in facts or total_vram >= 12:
            profile = "Gaming hiệu năng cao"
            profile_fact = "build_performance"
        else:
            profile = "Gaming cân bằng"
            profile_fact = "build_balanced"
    elif "purpose_coding" in facts:
        profile = "Máy lập trình đa nhiệm"
        profile_fact = "build_balanced"
    else:
        profile = "Máy học tập/văn phòng"
        profile_fact = "build_budget"

    upgrade_friendly = (
        "future_upgrade_yes" in facts
        or mainboard.get("ram_type") == "DDR5"
        or mainboard.get("pcie_gen") == "Gen5"
    )
    power_draw = estimate_power_draw(configuration)

    return {
        "profile": profile,
        "profile_fact": profile_fact,
        "upgrade_friendly": upgrade_friendly,
        "estimated_power_watt": power_draw,
        "recommended_usage": _recommended_usage(profile, facts),
    }


def estimate_usage_capability(configuration: dict[str, dict], facts: dict[str, float]) -> list[dict]:
    gpu = configuration.get("GPU", {})
    ram = configuration.get("RAM", {})
    cpu = configuration.get("CPU", {})
    vram = int(gpu.get("vram_gb", 0))
    ram_capacity = int(ram.get("capacity_gb", 0))
    cpu_tier = cpu.get("tier", "medium")
    cuda = bool(gpu.get("cuda_support", False))

    full_hd = "Rất tốt" if vram >= 8 else "Chỉ phù hợp game nhẹ"
    gaming_2k = "Tốt" if vram >= 12 else "Chơi được nếu giảm thiết lập" if vram >= 8 else "Hạn chế"
    gaming_4k = "Tốt" if vram >= 16 else "Hạn chế" if vram >= 12 else "Không khuyến nghị"
    ai = "Hỗ trợ mức nhập môn" if cuda and vram >= 8 else "Hạn chế nếu thiếu CUDA"
    if cuda and vram >= 16 and ram_capacity >= 32:
        ai = "Tốt cho thử nghiệm AI cục bộ"
    rendering = "Phù hợp project vừa" if ram_capacity >= 32 and cpu_tier in {"medium", "high"} else "Nên dùng cho project cơ bản"
    multitasking = "Rất tốt" if ram_capacity >= 32 else "Ổn" if ram_capacity >= 16 else "Hạn chế"

    return [
        {"usage": "Gaming Full HD", "capability": full_hd},
        {"usage": "Gaming 2K", "capability": gaming_2k},
        {"usage": "Gaming 4K", "capability": gaming_4k},
        {"usage": "AI Training", "capability": ai},
        {"usage": "Render/đồ họa", "capability": rendering},
        {"usage": "Đa nhiệm", "capability": multitasking},
    ]


def top_component_comparisons(component_scores: dict[str, list[dict]], limit: int = 3) -> dict[str, list[dict]]:
    comparisons: dict[str, list[dict]] = {}
    for component_type, rows in component_scores.items():
        comparisons[component_type] = [
            {
                "name": row["name"],
                "score": row["score"],
                "status": _status_label(row["status"]),
                "reasoning_cf": row["reasoning_cf"],
                "budget_match": row["budget_match"],
                "compatibility_score": row["compatibility_score"],
                "notes": "; ".join(row.get("rejection_reasons", [])) or _comparison_note(row),
            }
            for row in rows[:limit]
        ]
    return comparisons


def _status_label(status: str) -> str:
    labels = {
        "Selected": "Được chọn",
        "Alternative": "Phương án khác",
        "Weak match": "Gần phù hợp",
        "Rejected": "Bị loại",
    }
    return labels.get(status, status)


def _comparison_note(row: dict) -> str:
    if row["status"] == "Selected":
        return "Cân bằng tốt nhất với nhu cầu và ngân sách hiện tại."
    if row["reasoning_cf"] < 0.45:
        return "Ít được các luật chuyên gia ủng hộ trong lần tư vấn này."
    if row["budget_match"] < 0.8:
        return "Chưa thật sự cân với mức ngân sách đã chọn."
    return "Vẫn dùng được, nhưng điểm tổng thấp hơn lựa chọn chính."


def _recommended_usage(profile: str, facts: dict[str, float]) -> str:
    if "purpose_gaming" in facts:
        if "resolution_full_hd" in facts:
            return "Rất hợp để chơi game Full HD, học tập và dùng hằng ngày."
        if "resolution_2k" in facts:
            return "Tập trung cho gaming 2K với hiệu năng ổn định và chi phí cân bằng."
        return "Ưu tiên độ phân giải cao; GPU và PSU là hai điểm cần chú ý nhất."
    if "purpose_ai" in facts:
        return "Phù hợp để thử nghiệm AI cá nhân, học CUDA và chạy workflow mô hình nhỏ."
    if "purpose_render" in facts:
        return "Cân bằng cho dựng hình, thiết kế, render và đa nhiệm nặng."
    if "purpose_coding" in facts:
        return "Tốt cho lập trình, nhiều tab, IDE, Docker và công cụ phát triển cục bộ."
    return "Gọn, tiết kiệm và đủ ổn cho học tập, văn phòng, lướt web và tác vụ nhẹ."
