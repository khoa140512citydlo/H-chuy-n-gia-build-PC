"""Rule knowledge-base loader."""

from __future__ import annotations

import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
RULE_DIR = BASE_DIR / "data" / "rules"
LEGACY_RULE_FILE = BASE_DIR / "data" / "rules.json"
RULE_FILES = [
    "build_profile_rules.json",
    "cpu_rules.json",
    "gpu_rules.json",
    "ram_rules.json",
    "ssd_rules.json",
    "psu_rules.json",
    "mainboard_rules.json",
    "compatibility_rules.json",
    "rejection_rules.json",
    "warning_rules.json",
]


def _load_json(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file dữ liệu: {path}")
    try:
        with path.open("r", encoding="utf-8-sig") as file:
            return json.load(file)
    except json.JSONDecodeError as exc:
        raise ValueError(f"File JSON không hợp lệ: {path}") from exc


def load_rules() -> list[dict]:
    """Load rules from split files, with legacy fallback."""
    if RULE_DIR.exists():
        rules: list[dict] = []
        seen_ids: set[str] = set()
        for filename in RULE_FILES:
            path = RULE_DIR / filename
            if not path.exists():
                continue
            data = _load_json(path)
            if isinstance(data, dict):
                data = [data]
            if not isinstance(data, list):
                raise ValueError(f"File luật phải là danh sách: {path}")
            for rule in data:
                rule_id = rule.get("id")
                if rule_id and rule_id not in seen_ids:
                    rules.append(rule)
                    seen_ids.add(rule_id)
        if rules:
            return rules

    data = _load_json(LEGACY_RULE_FILE)
    if not isinstance(data, list):
        raise ValueError("rules.json phải là danh sách luật.")
    return data
