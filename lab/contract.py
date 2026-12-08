import tempfile
from pathlib import Path

import httpx

from lab.processes import providers, service

TOPICS = ["Fotossíntese", "Ciclo da água", "Energia solar"]
EXPECTED = {"nominal": (200, "valid"), "rate_limit": (502, "upstream_rate_limit"),
            "malformed": (502, "upstream_schema"), "timeout": (504, "upstream_timeout")}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def run_contracts():
    events = []
    sequence = [("initial", "b1", False), ("add_b", "b1", False),
                ("select_b", "b1", False), ("select_b", "b2", True), ("adapt_b", "b2", False)]
    with tempfile.TemporaryDirectory() as temp, httpx.Client(timeout=3, trust_env=False) as client:
        for index, (stage, wire, broken) in enumerate(sequence):
            with providers(wire) as urls:
                for variant in ("direct", "ports"):
                    directory = Path(temp) / f"{index}-{variant}"
                    provider_key = "a" if stage in ("initial", "add_b") else "b"
                    with service(variant, stage, directory, urls) as base:
                        counts = {key: client.get(url + "/health").json()["calls"]
                                  for key, url in urls.items()}
                        for topic in TOPICS:
                            response = client.post(base + "/generate", json={"topic": topic})
                            expected = (502, {"detail": {"cause": "upstream_schema",
                                                         "reason": "expected non-empty text"}}) if broken else (
                                200, {"material": topic})
                            require((response.status_code, response.json()) == expected,
                                    f"{variant}/{stage}/{wire}: {response.text}")
                        for key, url in urls.items():
                            calls = client.get(url + "/health").json()["calls"] - counts[key]
                            require(calls == (len(TOPICS) if key == f"PROVIDER_{provider_key.upper()}_URL" else 0),
                                    f"unexpected provider selection: {key}")
                        if not broken:
                            empty = client.post(base + "/generate", json={"topic": TOPICS[0]},
                                                headers={"X-Lab-Scenario": "empty"})
                            require(empty.status_code == 502 and empty.json()["detail"]["cause"] ==
                                    "upstream_schema", "empty output accepted")
                        bad = client.post(base + "/generate", json={"topic": " "})
                        require(bad.status_code == 422, "blank topic accepted")
                        events.append(dict(variant=variant, stage=stage, wire=wire,
                                           provider=provider_key, cases=len(TOPICS),
                                           observed=expected[0], body=response.json()))
    return events
