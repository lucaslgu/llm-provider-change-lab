import json
from functools import partial
from pathlib import Path

from provider_a import ProviderA
from provider_b import ProviderB
from workflow import generate


def build(transport):
    provider = json.loads(Path(__file__).with_name("config.json").read_text())["provider"]
    adapter = {"a": ProviderA, "b": ProviderB}[provider](transport)
    return partial(generate, adapter)
