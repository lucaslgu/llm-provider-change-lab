from lab.common import text_field


def parse_a(payload):
    return text_field(payload, "answer")
