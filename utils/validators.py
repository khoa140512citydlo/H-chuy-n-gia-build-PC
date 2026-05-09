"""Lightweight validation helpers."""


def ensure_list(value, label: str) -> list:
    if not isinstance(value, list):
        raise ValueError(f"{label} phải là danh sách.")
    return value


def ensure_dict(value, label: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{label} phải là object.")
    return value
