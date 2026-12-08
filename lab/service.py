import os
from contextlib import asynccontextmanager
from typing import Literal

import httpx
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field, field_validator

from lab.common import ContractError, Transport


class Input(BaseModel):
    topic: str = Field(min_length=1, max_length=120)

    @field_validator("topic")
    @classmethod
    def strip_topic(cls, value):
        if not value.strip():
            raise ValueError("topic must contain text")
        return value.strip()


class Output(BaseModel):
    material: str


@asynccontextmanager
async def lifespan(app):
    from setup_variant import build
    async with httpx.AsyncClient(timeout=float(os.environ.get("UPSTREAM_TIMEOUT", "0.20")),
                                 trust_env=False) as client:
        app.state.generate = build(Transport(client))
        yield


app = FastAPI(title="LLM Provider Change Lab", lifespan=lifespan)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/generate", response_model=Output)
async def generate(data: Input, x_lab_scenario: Literal["nominal", "rate_limit", "malformed",
                                                        "timeout", "empty"] = Header("nominal")):
    try:
        text = await app.state.generate(data.topic, x_lab_scenario)
    except ContractError as exc:
        raise HTTPException(502, detail={"cause": "upstream_schema", "reason": str(exc)}) from exc
    return Output(material=text)
