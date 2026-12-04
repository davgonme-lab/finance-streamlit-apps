"""Named stress scenarios for the bond portfolio.

Each scenario sets, for every currency, a parallel shift and a twist in basis points (the twist pivots at 5 years:
-0.2 x twist at the short end, +1 x twist at 30 years; see shared.bond_math.shocked_curve), plus moves in the exchange
rates against the dollar in percent. The values are illustrative round numbers in the range of large historical moves.
"""
from __future__ import annotations

SCENARIOS = {
    "Base (no shock)": dict(rates=(0, 0), fx={}, story="Today's curves and exchange rates."),
    "Parallel +100 bp": dict(rates=(100, 0), fx={}, story="Every curve shifts up by 100 bp."),
    "Parallel −100 bp": dict(rates=(-100, 0), fx={}, story="Every curve shifts down by 100 bp."),
    "Bear steepener": dict(rates=(25, 75), fx={}, story="Long rates rise far more than short rates (about +10 bp at 0 and +100 bp at 30 years)."),
    "Bull steepener": dict(rates=(-75, 75), fx={}, story="Short rates fall while long rates hold (about −90 bp at 0 and 0 at 30 years), as when rate cuts are priced."),
    "Bear flattener": dict(rates=(75, -75), fx={}, story="Short rates rise while long rates hold (about +90 bp at 0 and 0 at 30 years), as in a hiking cycle."),
    "Bull flattener": dict(rates=(-25, -75), fx={}, story="Long rates fall far more than short rates (about −10 bp at 0 and −100 bp at 30 years)."),
    "Inflation shock": dict(rates=(75, 25), fx={}, story="Rates rise across the curve, a little more at the long end, as inflation surprises up."),
    "Flight to quality": dict(rates=(-50, -25), fx={"EUR": -5, "GBP": -5, "SEK": -6, "JPY": 3},
                              story="Yields fall, the dollar and the yen strengthen, European currencies weaken."),
}


def apply(name: str, currencies: list[str]) -> dict:
    """Session-state values (slider keys of the bond page) that reproduce a scenario."""
    s = SCENARIOS[name]
    out = {}
    for c in currencies:
        out[f"p_{c}"], out[f"t_{c}"] = s["rates"]
        if c != "USD":
            out[f"fx_{c}"] = s["fx"].get(c, 0)
    return out
