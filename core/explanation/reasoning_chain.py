"""Reasoning chain builder from fact provenance."""


def trace_fact_chain(fact: str, provenance: dict[str, dict], depth: int = 0) -> list[str]:
    """Trace how a fact was produced using provenance metadata."""
    if depth > 6:
        return [fact]
    info = provenance.get(fact)
    if not info or not info.get("parents"):
        return [fact]
    chains: list[str] = []
    for parent in info["parents"]:
        for parent_chain in trace_fact_chain(parent, provenance, depth + 1):
            chains.append(f"{parent_chain} -> {fact}")
    return chains or [fact]
