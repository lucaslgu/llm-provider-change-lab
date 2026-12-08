from wire import parse_a


async def generate(transport, topic, scenario):
    payload = await transport.request("a", topic, scenario)
    return parse_a(payload)
