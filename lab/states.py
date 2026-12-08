import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGES = ("initial", "add_b", "select_b", "adapt_b")


def materialize(variant, stage, destination):
    """Apply the ordered source overlays to an empty directory."""
    if variant not in ("direct", "ports") or stage not in STAGES:
        raise ValueError("unknown variant or stage")
    destination.mkdir(parents=True, exist_ok=False)
    for step in STAGES[:STAGES.index(stage) + 1]:
        for source in sorted((ROOT / "evolution" / variant / step).glob("*")):
            if source.is_file():
                shutil.copyfile(source, destination / source.name)
    return json.loads((destination / "config.json").read_text())["provider"]
