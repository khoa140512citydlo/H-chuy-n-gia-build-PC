from services.build_profile import estimate_usage_capability, infer_build_profile


def test_ai_profile_for_cuda_build():
    configuration = {
        "CPU": {"tdp": 65, "tier": "high"},
        "GPU": {"required_psu": 650, "cuda_support": True, "vram_gb": 12},
        "RAM": {"capacity_gb": 32},
        "Mainboard": {"ram_type": "DDR5", "pcie_gen": "Gen5"},
    }

    profile = infer_build_profile(configuration, {"purpose_ai": 1.0, "future_upgrade_yes": 1.0})
    capability = estimate_usage_capability(configuration, {"purpose_ai": 1.0})

    assert profile["profile"] == "Máy AI cá nhân"
    assert profile["profile_fact"] == "build_ai_workstation"
    assert profile["upgrade_friendly"] is True
    assert any(item["usage"] == "AI Training" for item in capability)
