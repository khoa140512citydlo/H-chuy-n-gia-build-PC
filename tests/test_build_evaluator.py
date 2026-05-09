from services.build_evaluator import evaluate_custom_build, format_price, total_price


def test_total_price_uses_component_prices():
    configuration = {
        "CPU": {"price_million_vnd": 2.5},
        "GPU": {"price_million_vnd": 7.5},
    }

    assert total_price(configuration) == 10.0
    assert format_price(10.0) == "10.0 triệu"


def test_custom_build_flags_incompatible_socket_and_weak_psu():
    configuration = {
        "CPU": {"name": "Ryzen 5", "socket": "AM4", "suitable_for": ["gaming_fullhd"]},
        "GPU": {
            "name": "RTX 4070",
            "required_psu": 650,
            "cuda_support": True,
            "vram_gb": 12,
            "suitable_for": ["gaming_2k"],
            "price_million_vnd": 14.5,
        },
        "RAM": {"name": "RAM DDR4", "ram_type": "DDR4", "capacity_gb": 16, "suitable_for": ["gaming_fullhd"]},
        "PSU": {"name": "PSU 450W", "watt": 450, "suitable_for": ["office"], "price_million_vnd": 0.8},
        "Mainboard": {
            "name": "B650 DDR5",
            "socket": "AM5",
            "ram_type": "DDR5",
            "suitable_for": ["high_end"],
            "price_million_vnd": 4.6,
        },
    }

    result = evaluate_custom_build(configuration, {"purpose_gaming": 1.0, "budget_medium": 1.0, "resolution_2k": 1.0})

    assert result["score"] < 0.5
    assert result["issues"]
    assert any("không khớp" in issue for issue in result["issues"])
    assert any("không đủ" in issue for issue in result["issues"])
