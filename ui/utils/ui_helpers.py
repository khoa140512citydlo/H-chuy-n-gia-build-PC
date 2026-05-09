"""Small UI formatting helpers."""


def percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def badge_class(kind: str = "default") -> str:
    variants = {
        "primary": "cyber-chip-active",
        "default": "cyber-chip",
    }
    return variants.get(kind, variants["default"])
