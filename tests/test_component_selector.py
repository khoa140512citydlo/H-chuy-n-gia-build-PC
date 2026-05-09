from services.component_selector import ComponentSelector
from services.compatibility_checker import check_compatibility
from utils.data_loader import load_components


def test_component_score_ranking_selects_highest_gpu():
    components = load_components()
    facts = {
        "purpose_gaming": 1.0,
        "resolution_full_hd": 1.0,
        "budget_upper_mid": 1.0,
        "recommend_gpu_rtx4060": 0.9,
        "recommend_gpu_rtx3060": 0.72,
    }

    result = ComponentSelector(components).select(facts)

    assert result["configuration"]["GPU"]["id"] == "gpu_rtx4060"
    assert result["component_scores"]["GPU"][0]["score"] >= result["component_scores"]["GPU"][1]["score"]


def test_component_rejection_for_ai_without_cuda():
    components = load_components()
    facts = {
        "purpose_ai": 1.0,
        "need_ai_pc": 0.95,
        "budget_high": 1.0,
        "recommend_gpu_rx7800xt": 0.86,
        "recommend_gpu_rtx4070": 0.94,
    }

    result = ComponentSelector(components).select(facts)

    rejected_names = [item["component"] for item in result["rejected_components"]]
    assert "AMD Radeon RX 7800 XT" in rejected_names
    assert result["configuration"]["GPU"]["id"] == "gpu_rtx4070"


def test_compatibility_checker_reports_insufficient_psu():
    configuration = {
        "GPU": {"id": "gpu_rx7800xt", "name": "RX 7800 XT", "required_psu": 750, "cuda_support": False, "vram_gb": 16},
        "PSU": {"id": "psu_550w_bronze", "name": "PSU 550W", "watt": 550},
        "CPU": {"id": "cpu_ryzen7_7700", "socket": "AM5"},
        "Mainboard": {"id": "mb_b650_ddr5", "socket": "AM5", "ram_type": "DDR5"},
        "RAM": {"id": "ram_32gb_ddr5", "ram_type": "DDR5", "capacity_gb": 32},
    }

    warnings = check_compatibility(configuration, {})

    assert any("không đủ" in warning for warning in warnings)
