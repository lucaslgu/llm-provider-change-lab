import json
from functools import partial
from pathlib import Path

from workflow import generate


def build(transport):
    provider = json.loads(Path(__file__).with_name("config.json").read_text())["provider"]
    return partial(generate, transport, provider)
