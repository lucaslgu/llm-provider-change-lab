import os

import httpx
from fastapi import HTTPException


class ContractError(ValueError):
    """The upstream JSON does not satisfy the wire contract."""


def text_field(obj, key):
    value = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ContractError(f"expected non-empty {key}")
    return value


class Transport:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client

    async def request(self, provider, topic, scenario):
        url = os.environ[f"PROVIDER_{provider.upper()}_URL"] + "/complete"
        try:
            response = await self.client.post(url, json={"topic": topic},
                                              headers={"X-Lab-Scenario": scenario})
            if response.status_code == 429:
                raise HTTPException(502, "upstream_rate_limit")
            response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise HTTPException(504, "upstream_timeout") from exc
        except httpx.HTTPError as exc:
            raise HTTPException(502, "upstream_http_error") from exc
        try:
            return response.json()
        except ValueError as exc:
            raise ContractError("expected JSON") from exc
