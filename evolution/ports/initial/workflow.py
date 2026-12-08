from typing import Protocol


class LLMProvider(Protocol):
    async def complete(self, topic: str, scenario: str) -> str: ...


async def generate(provider: LLMProvider, topic: str, scenario: str) -> str:
    return await provider.complete(topic, scenario)
