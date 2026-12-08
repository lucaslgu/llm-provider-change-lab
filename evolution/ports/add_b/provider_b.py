from lab.common import text_field


class ProviderB:
    def __init__(self, transport):
        self.transport = transport

    async def complete(self, topic, scenario):
        payload = await self.transport.request("b", topic, scenario)
        return parse_b(payload)


def parse_b(payload):
    return text_field(payload, "text")
