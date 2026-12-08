from functools import partial

from provider_a import ProviderA
from workflow import generate


def build(transport):
    return partial(generate, ProviderA(transport))
