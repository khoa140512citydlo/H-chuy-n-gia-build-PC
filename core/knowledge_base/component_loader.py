"""Component knowledge-base loader."""

from __future__ import annotations

import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
COMPONENT_DIR = BASE_DIR / "data" / "components"
LEGACY_COMPONENT_FILE = BASE_DIR / "data" / "components.json"
COMPONENT_FILES = {
    "CPU": "cpu.json",
    "GPU": "gpu.json",
    "RAM": "ram.json",
    "SSD": "ssd.json",
    "PSU": "psu.json",
    "Mainboard": "mainboard.json",
}


def _load_json(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file dữ liệu: {path}")
    try:
        with path.open("r", encoding="utf-8-sig") as file:
            return json.load(file)
    except json.JSONDecodeError as exc:
        raise ValueError(f"File JSON không hợp lệ: {path}") from exc


def load_components() -> dict[str, list[dict]]:
    """Load components from split files, with legacy fallback."""
    if COMPONENT_DIR.exists():
        components: dict[str, list[dict]] = {}
        for component_type, filename in COMPONENT_FILES.items():
            path = COMPONENT_DIR / filename
            if path.exists():
                data = _load_json(path)
                if not isinstance(data, list):
                    raise ValueError(f"File linh kiện phải là danh sách: {path}")
                components[component_type] = data
        if components:
            return components

    data = _load_json(LEGACY_COMPONENT_FILE)
    if not isinstance(data, dict):
        raise ValueError("components.json phải là object theo nhóm linh kiện.")
    return data
