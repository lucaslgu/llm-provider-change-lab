import argparse
import csv
import importlib.metadata
import importlib.util
import json
import math
import os
import platform
import random
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import httpx

from lab.changes import measure
from lab.contract import EXPECTED, TOPICS, require, run_contracts
from lab.processes import providers, service
from lab.states import ROOT

SAMPLES = 10
SEED = 701
REPETITIONS = 2
WARMUP = 2


def request(client, base, topic, scenario):
    start = time.perf_counter()
    try:
        response = client.post(base + "/generate", json={"topic": topic},
                               headers={"X-Lab-Scenario": scenario})
    except httpx.TransportError:
        return 0, "client_transport", (time.perf_counter() - start) * 1000
    elapsed = (time.perf_counter() - start) * 1000
    try:
        body = response.json()
        if response.status_code == 200 and body == {"material": topic}:
            cause = "valid"
        else:
            detail = body.get("detail")
            cause = detail.get("cause") if isinstance(detail, dict) else detail
    except (ValueError, AttributeError):
        cause = "unexpected"
    return response.status_code, cause or "unexpected", elapsed


def k6_samples(out, base, topics, scenario, label):
    raw = out / (label + ".ndjson")
    subprocess.run(["k6", "run", "--quiet", "--out", "json=" + str(raw),
                    str(ROOT / "load/pilot.js")], check=True,
                   env={**os.environ, "K6_NO_USAGE_REPORT": "true",
                        "TARGET": base, "SCENARIO": scenario, "TOPICS": json.dumps(topics)})
    points = []
    for line in raw.read_text().splitlines():
        record = json.loads(line)
        if record["type"] == "Point" and record["metric"] == "lab_request_ms":
            datum = record["data"]
            tags = datum["tags"]
            points.append((int(tags["index"]), int(tags["status"]), tags["cause"], datum["value"]))
    require(sorted(i for i, *_ in points) == list(range(len(topics))), "incomplete k6 sample")
    return sorted(points)


def csv_file(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def bench(out, engine):
    all_rows, summaries = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for rep in range(1, REPETITIONS + 1):
            rng = random.Random(SEED + rep)
            topics = rng.choices(TOPICS, k=SAMPLES)
            order = ("direct", "ports") if rep % 2 else ("ports", "direct")
            for variant in order:
                with providers("b2") as urls, service(variant, "adapt_b",
                        Path(tmp) / f"{variant}-{rep}", urls) as base, httpx.Client(
                            timeout=3, trust_env=False) as client:
                    for scenario in EXPECTED:
                        for topic in topics[:WARMUP]:
                            request(client, base, topic, scenario)
                        if engine == "k6":
                            points = k6_samples(out, base, topics, scenario, f"{rep}-{variant}-{scenario}")
                        else:
                            points = [(i, *request(client, base, topic, scenario))
                                      for i, topic in enumerate(topics)]
                        valid_ms, causes = [], Counter()
                        for i, status, cause, elapsed in points:
                            causes[cause] += 1
                            if cause == "valid":
                                valid_ms.append(elapsed)
                            all_rows.append(dict(repetition=rep, variant=variant, scenario=scenario,
                                                 index=i, topic=topics[i], status=status, outcome=cause,
                                                 elapsed_ms=round(elapsed, 4)))
                        p95 = (round(sorted(valid_ms)[math.ceil(0.95 * len(valid_ms)) - 1], 3)
                               if valid_ms else "N/A")
                        summaries.append(dict(repetition=rep, variant=variant, scenario=scenario,
                                              total=len(points), valid=len(valid_ms), p95_valid_ms=p95,
                                              outcomes=json.dumps(dict(causes), sort_keys=True)))
    csv_file(out / "requests.csv", all_rows)
    csv_file(out / "summary.csv", summaries)
    return all_rows, summaries


def report(out, changes, summaries, engine):
    lines = ["# Pilot results", "", f"Load driver: {engine}. One virtual user, "
             f"{WARMUP} unmeasured warm-ups and {SAMPLES} measured requests per cell.", "",
             "## Source changes", "",
             "| Variant | Task | Changed files | Added | Removed |",
             "|---|---|---:|---:|---:|"]
    for variant in ("direct", "ports"):
        for task in ("initial", "add_b", "select_b", "adapt_b"):
            rows = [r for r in changes if r["variant"] == variant and r["stage"] == task]
            lines.append(f"| {variant} | {task} | {len(rows)} | {sum(r['added'] for r in rows)} | "
                         f"{sum(r['removed'] for r in rows)} |")
    lines += ["", "## Runtime outcomes", "", "| Rep | Variant | Scenario | Valid/total | "
              "p95 of valid responses (ms) | Observed outcomes |", "|---:|---|---|---:|---:|---|"]
    for row in summaries:
        lines.append("| {repetition} | {variant} | {scenario} | {valid}/{total} | "
                     "{p95_valid_ms} | {outcomes} |".format(**row))
    lines += ["", "See changes.csv and each .diff for code roles and exact edits, "
              "contract.json for the mismatch, requests.csv for every timed request, and "
              "environment.json for the protocol. N/A means zero valid observations.", ""]
    (out / "report.md").write_text("\n".join(lines))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", choices=("k6", "python"), required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    if args.engine == "k6" and not shutil.which("k6"):
        parser.error("k6 is required for this driver")
    args.output.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="pilot-", dir=args.output)).resolve()
    print(f"Writing evidence to {out}", flush=True)
    deps = ["fastapi", "httpx", "uvicorn", "pydantic"]
    has_pytest = importlib.util.find_spec("pytest") is not None
    test_command = (["-m", "pytest", "-q", "tests"] if has_pytest
                    else ["-m", "unittest", "discover", "-s", "tests", "-v"])
    subprocess.run([sys.executable, *test_command], cwd=ROOT, check=True)
    contracts = run_contracts()
    (out / "contract.json").write_text(json.dumps(contracts, indent=2, ensure_ascii=False) + "\n")
    env = dict(utc=datetime.now(timezone.utc).isoformat(), platform=platform.platform(),
               python=platform.python_version(), packages={p: importlib.metadata.version(p) for p in deps},
               engine=args.engine, tests="pytest" if has_pytest else "unittest",
               repetitions=REPETITIONS, requests_per_cell=SAMPLES, warmup_per_cell=WARMUP,
               vus=1, seed=SEED, upstream_timeout_seconds=0.20, retries=0,
               simulator_nominal_delay_seconds=0.005, simulator_timeout_delay_seconds=0.65,
               order=[["direct", "ports"], ["ports", "direct"]])
    if args.engine == "k6":
        env["k6_version"] = subprocess.check_output(["k6", "version"], text=True).strip()
    (out / "environment.json").write_text(json.dumps(env, indent=2) + "\n")
    changes = measure(out)
    rows, summaries = bench(out, args.engine)
    report(out, changes, summaries, args.engine)
    for row in rows:
        require((row["status"], row["outcome"]) == EXPECTED[row["scenario"]],
                f"unexpected outcome (retained): {row}")
    print(f"PASS: {len(contracts)} contract states; {len(rows)} measured requests. {out / 'report.md'}")


if __name__ == "__main__":
    main()
