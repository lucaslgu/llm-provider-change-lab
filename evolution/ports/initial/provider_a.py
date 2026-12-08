from lab.common import text_field


class ProviderA:
    def __init__(self, transport):
        self.transport = transport

    async def complete(self, topic, scenario):
        payload = await self.transport.request("a", topic, scenario)
        return text_field(payload, "answer")
