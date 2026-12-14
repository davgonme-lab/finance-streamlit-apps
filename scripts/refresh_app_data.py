"""Copy the files a notebook exports for an app (its outputs/app_data/ folder) into this repository's data/ folder.

Usage (from the repository root):
    python scripts/refresh_app_data.py fx_forwards "<path to the USD/COP notebook>/outputs/app_data" "<path to the EUR/COP notebook>/outputs/app_data"
    python scripts/refresh_app_data.py bond_portfolio "<path to the bond notebook>/outputs/app_data"

Only the files each app expects are copied; anything missing is reported and nothing else is touched.
Run the tests afterwards (python -m pytest -q tests): they check the app still reproduces the notebook.
"""
from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "fx_forwards": ["usdcop_state.json", "usdcop_reference_ladder.csv", "eurcop_state.json", "eurcop_reference_ladder.csv"],
    "bond_portfolio": ["portfolio_state.json", "history_changes.csv.gz", "reference_valuation.csv"],
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def main(app: str, sources: list[str]) -> int:
    if app not in EXPECTED:
        print(f"Unknown app '{app}'. Choose one of: {', '.join(EXPECTED)}")
        return 1
    target = ROOT / "data" / app
    target.mkdir(parents=True, exist_ok=True)
    missing = []
    for name in EXPECTED[app]:
        found = next((Path(s) / name for s in sources if (Path(s) / name).exists()), None)
        if found is None:
            missing.append(name)
            continue
        old = sha(target / name) if (target / name).exists() else "new"
        shutil.copy2(found, target / name)
        print(f"{name}: {old} -> {sha(target / name)}")
    if missing:
        print("Not found in the source folders:", ", ".join(missing))
    return 1 if missing else 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1], sys.argv[2:]))
