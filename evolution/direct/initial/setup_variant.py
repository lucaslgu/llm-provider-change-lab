from workflow import generate
from functools import partial


def build(transport):
    return partial(generate, transport)
