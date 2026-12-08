import csv
import difflib
import tempfile
from pathlib import Path

from lab.states import STAGES, materialize


def source_tree(path):
    return {p.name: p.read_text().splitlines(keepends=True) for p in path.iterdir()}


def category(name):
    if name == "config.json":
        return "configuration"
    if name == "workflow.py":
        return "use_case"
    return "integration"


def measure(out):
    rows = []
    with tempfile.TemporaryDirectory() as temporary:
        for variant in ("direct", "ports"):
            old = {}
            for stage in STAGES:
                root = Path(temporary) / variant / stage
                materialize(variant, stage, root)
                new = source_tree(root)
                patch = []
                for name in sorted(old.keys() | new.keys()):
                    before, after = old.get(name, []), new.get(name, [])
                    diff = list(difflib.unified_diff(before, after,
                                fromfile=f"a/{name}" if name in old else "/dev/null",
                                tofile=f"b/{name}" if name in new else "/dev/null"))
                    if not diff:
                        continue
                    patch.extend(diff)
                    rows.append({"variant": variant, "stage": stage, "file": name,
                                 "role": category(name),
                                 "added": sum(line.startswith("+") for line in diff[2:]),
                                 "removed": sum(line.startswith("-") for line in diff[2:])})
                (out / f"{variant}-{stage}.diff").write_text("".join(patch))
                old = new
    with (out / "changes.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows
