"""Shared formatting helpers."""


def format_vnd_million(value: float) -> str:
    return "0 triệu" if value == 0 else f"{value:.1f} triệu"


def format_percent(value: float) -> str:
    return f"{value * 100:.1f}%"
