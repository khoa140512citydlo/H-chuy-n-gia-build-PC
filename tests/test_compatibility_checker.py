from core.working_memory import WorkingMemory
from services.compatibility_checker import check_compatibility


def test_compatibility_checker_adds_positive_facts():
    configuration = {
        "CPU": {"id": "cpu", "socket": "AM4"},
        "GPU": {"id": "gpu", "required_psu": 550, "cuda_support": True, "vram_gb": 12},
        "RAM": {"id": "ram", "ram_type": "DDR4", "capacity_gb": 32},
        "PSU": {"id": "psu", "watt": 650},
        "Mainboard": {"id": "mb", "socket": "AM4", "ram_type": "DDR4"},
    }
    wm = WorkingMemory({"need_ai_pc": 1.0})

    warnings = check_compatibility(configuration, wm.get_all_facts(), wm)

    assert warnings == []
    assert wm.has_fact("compatible_socket")
    assert wm.has_fact("compatible_ram_type")
    assert wm.has_fact("sufficient_psu")


def test_compatibility_checker_detects_conflicts():
    configuration = {
        "CPU": {"id": "cpu", "socket": "AM4"},
        "GPU": {"id": "gpu", "required_psu": 750, "cuda_support": False, "vram_gb": 8},
        "RAM": {"id": "ram", "ram_type": "DDR4", "capacity_gb": 16},
        "PSU": {"id": "psu", "watt": 450},
        "Mainboard": {"id": "mb", "socket": "LGA1700", "ram_type": "DDR5"},
    }
    wm = WorkingMemory({"need_ai_pc": 1.0, "need_gaming_2k": 1.0})

    warnings = check_compatibility(configuration, wm.get_all_facts(), wm)

    assert warnings
    assert wm.has_fact("incompatible_socket")
    assert wm.has_fact("incompatible_ram")
    assert wm.has_fact("insufficient_psu")
    assert wm.has_fact("no_cuda_support")
