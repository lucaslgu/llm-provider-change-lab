from lab.common import ContractError, text_field


class ProviderB:
    def __init__(self, transport):
        self.transport = transport

    async def complete(self, topic, scenario):
        payload = await self.transport.request("b", topic, scenario)
        return parse_b(payload)


def parse_b(payload):
    blocks = payload.get("content") if isinstance(payload, dict) else None
    if not isinstance(blocks, list):
        raise ContractError("expected content array")
    parts = [text_field(block, "text") for block in blocks
             if isinstance(block, dict) and block.get("type") == "text"]
    if not parts:
        raise ContractError("expected text block")
    return " ".join(parts)
