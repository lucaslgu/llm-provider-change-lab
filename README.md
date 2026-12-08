# LLM Provider Change Lab

When a language-model provider changes its API, which parts of a teaching-material service need to change to preserve its public contract?

The original MBA capstone showed that the service could switch LLM providers through configuration and a restart while keeping the teaching-material use case intact. This pilot compares that design with direct integration and measures which files and layers change when a team adds a provider or adapts to a new response format.

[Try the public API](https://llm-provider-change-lab.onrender.com/docs) · [Read the pilot report](https://llm-provider-change-lab.onrender.com/report)

```sh
make reproduce
```

With Docker Compose v2 and Make, this builds the pinned k6 load driver and runs the contract suite and benchmark in a disposable container. The first build needs internet access for dependencies. All experimental requests stay on loopback. No credentials or paid API calls are required. Each run writes a new directory under `results/`.

| Measured task | Direct integration | Ports and adapters |
|---|---|---|
| Initial variant-specific source and configuration | 4 files, 18 lines | 4 files, 28 lines |
| Add provider B, keep A selected | 3 files, +14/−6; edits the use case | 2 files, +20/−1; preserves the use case |
| Select B and restart | 1 configuration file, +1/−1 | 1 configuration file, +1/−1 |
| Repair B after the wire change | 1 integration file, +9/−2 | 1 integration file, +9/−2 |

These are measurements of the included implementations. The direct implementation starts smaller. The port preserves its use case when adding B. Both isolate the later format change equally well. Inspect the [request outcomes](example/report.md), [file-level counts](example/changes.csv), [direct repair](example/direct-adapt_b.diff) and [adapter repair](example/ports-adapt_b.diff).

## Reproduce the failure

The pilot serves each historical state in a new Python process with the same public `POST /generate` contract. Two HTTP simulators run in separate processes. The experiment uses synthetic topic labels rather than generated lessons. For `{"topic":"Fotossíntese"}` the expected public response is `{"material":"Fotossíntese"}`.

| Wire version | Simulated provider response |
|---|---|
| A | `{"answer":"Fotossíntese"}` |
| B v1 | `{"text":"Fotossíntese"}` |
| B v2 | `{"content":[{"type":"text","text":"Fotossíntese"}]}` |

In both variants the old B parser receives v2 on the *same* provider route. The suite requires HTTP 502 with cause `upstream_schema` and reason `expected non-empty text`. A connection failure, timeout or unexpected success fails the demonstration. Replaying the same inputs against the repaired state must return 200 with the correct topic. Simulator call counts verify that configuration actually switched providers. See the [observed payloads](example/contract.json).

## Measurement protocol

- Source overlays in `evolution/{direct,ports}/` are applied in order: `initial`, `add_b`, `select_b`, `adapt_b`. They can be reconstructed without Git history. The initial diff is relative to an empty tree. Each later diff is relative to the previous state. Counts include blank lines in changed hunks.
- `workflow.py` owns the use case. The direct version calls the wire API and delegates parsing to `wire.py`. The other version defines and calls the provider protocol. Each `provider_*.py` is an adapter. `setup_variant.py` wires integration dependencies. `config.json` selects the provider. The shared contract tests, HTTP gateway and simulators are identical at every stage, with zero incremental changes. Variant-specific counts exclude those shared files, fixtures and generated evidence.
- Two repetitions use alternating order. Each variant gets fresh simulators and a fresh application per repetition. Each of the four scenarios has two unmeasured warm-ups and ten measured requests from one virtual user. Inputs use seed 701 plus the repetition index. Public output is checked against the submitted topic.
- Nominal delay is 5 ms; a simulated timeout sleeps 650 ms against a 200 ms upstream timeout. Retries are disabled. Upstream 429 maps to HTTP 502 with a machine-readable cause. Malformed JSON maps to 502. Timeout maps to 504. All outcomes stay in the denominator.
- The p95 uses nearest rank over valid end-to-end samples in that cell, or `N/A` if none succeeded. With ten valid samples it is the largest observation. The included [raw samples](example/requests.csv) and [environment](example/environment.json) are from the native Python driver. Do not pool latency across drivers or infer throughput, developer-hours saved, semantic quality or real-provider performance from this pilot.

## Run outside Docker

Linux or macOS, Python 3.12 and Make:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make native PYTHON=python
```

`make native` uses the same HTTP services, acceptance checks, inputs, warm-up counts and scenarios as the container. It uses HTTPX as the load client. The suite works with pytest and stdlib unittest. The runner records the actual engine and test framework. When Docker is unavailable, `make reproduce` selects this native path and requires the Python dependencies above.

## Interactive demo and hosting

The public demo runs on Render’s free plan, so the first request after a period of inactivity can take about a minute while the service starts.

Run `make demo` and open `http://localhost:8000/docs`. The default demo serves the repaired ports variant and the two local simulators. Set `LAB_VARIANT=direct` when starting the Python demo to run the direct variant. Try:

```sh
curl -s http://localhost:8000/generate -H 'Content-Type: application/json' \
  -d '{"topic":"Ciclo da água"}'
```

The native service entry point is `python -m lab.demo`; it respects `PORT`. Routes include `/health`, `/generate` and `/report` (the recorded pilot). For a Render web service, use the repository Dockerfile and set the health path to `/health`. The benchmark runs separately in CI, so public requests cannot start benchmark jobs. The GitHub Actions workflow runs `make reproduce` on pushes to main or by manual dispatch and retains the evidence.

## License

The original code in this repository is licensed under the MIT License. See [LICENSE](LICENSE). Third-party components retain their own licenses.
