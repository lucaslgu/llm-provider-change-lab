from wire import parse_a, parse_b


async def generate(transport, provider, topic, scenario):
    payload = await transport.request(provider, topic, scenario)
    return {"a": parse_a, "b": parse_b}[provider](payload)
