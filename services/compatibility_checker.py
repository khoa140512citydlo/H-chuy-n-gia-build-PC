"""Compatibility analysis for selected builds."""

from __future__ import annotations


def _component_id(configuration: dict, component_type: str) -> str:
    return configuration.get(component_type, {}).get("id", "")


def check_compatibility(configuration: dict, facts: dict[str, float], working_memory=None) -> list[str]:
    """Return warnings and optionally add compatibility facts to working memory."""
    warnings: list[str] = []
    cpu = configuration.get("CPU", {})
    gpu = configuration.get("GPU", {})
    ram = configuration.get("RAM", {})
    psu = configuration.get("PSU", {})
    mainboard = configuration.get("Mainboard", {})

    def add_fact(fact: str, explanation: str) -> None:
        if working_memory is not None:
            working_memory.add_fact(
                fact,
                1.0,
                source="compatibility_checker",
                parents=[_component_id(configuration, key) for key in configuration],
                explanation=explanation,
            )

    if cpu and mainboard and cpu.get("socket") != mainboard.get("socket"):
        message = f"CPU socket {cpu.get('socket')} không khớp mainboard {mainboard.get('socket')}."
        warnings.append(message)
        add_fact("incompatible_socket", message)
    elif cpu and mainboard:
        add_fact("compatible_socket", "CPU khớp socket với mainboard.")

    if ram and mainboard and ram.get("ram_type") != mainboard.get("ram_type"):
        message = f"RAM {ram.get('ram_type')} không khớp mainboard {mainboard.get('ram_type')}."
        warnings.append(message)
        add_fact("incompatible_ram", message)
    elif ram and mainboard:
        add_fact("compatible_ram_type", "RAM khớp chuẩn với mainboard.")
        add_fact("compatible_ram", "RAM khớp chuẩn với mainboard.")

    if gpu and psu and psu.get("watt", 0) < gpu.get("required_psu", 0):
        message = f"PSU {psu.get('watt')}W không đủ cho GPU yêu cầu {gpu.get('required_psu')}W."
        warnings.append(message)
        add_fact("insufficient_psu", message)
    elif gpu and psu:
        add_fact("sufficient_psu", "PSU đáp ứng công suất GPU.")

    if "need_ai_pc" in facts and gpu and not gpu.get("cuda_support", False):
        message = "AI/deep learning nên dùng GPU NVIDIA hỗ trợ CUDA."
        warnings.append(message)
        add_fact("no_cuda_support", message)

    if ("need_gaming_2k" in facts or "need_gaming_4k" in facts) and gpu and gpu.get("vram_gb", 0) < 12:
        message = "Gaming 2K/4K nên có GPU mạnh hơn và VRAM tối thiểu 12GB."
        warnings.append(message)
        add_fact("low_vram_for_4k", "VRAM chưa thật sự lý tưởng cho gaming độ phân giải cao.")
    elif gpu and gpu.get("vram_gb", 0) >= 12:
        add_fact("enough_vram", "GPU có VRAM phù hợp cho workload nặng hơn.")

    if ("need_render_pc" in facts or "need_ai_pc" in facts) and ram and ram.get("capacity_gb", 0) < 32:
        warnings.append("Render/AI nên có tối thiểu 32GB RAM.")

    if "warning_budget_too_low" in facts:
        warnings.append("Ngân sách đang thấp hơn mức hợp lý cho nhu cầu hiệu năng cao.")

    return warnings
