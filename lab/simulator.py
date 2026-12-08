import asyncio
import os

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import Response

from lab.service import Input

app = FastAPI(title="Synthetic provider")
app.state.calls = 0


@app.get("/health")
async def health():
    return {"status": "ok", "calls": app.state.calls}


@app.post("/complete")
async def complete(data: Input, x_lab_scenario: str = Header("nominal")):
    app.state.calls += 1
    if x_lab_scenario == "rate_limit":
        raise HTTPException(429, "quota exhausted")
    if x_lab_scenario == "timeout":
        await asyncio.sleep(0.65)
    if x_lab_scenario == "malformed":
        return Response("{", media_type="application/json")
    await asyncio.sleep(0.005)
    text = " " if x_lab_scenario == "empty" else data.topic
    wire = os.environ["WIRE_FORMAT"]
    if wire == "a":
        return {"answer": text}
    if wire == "b1":
        return {"text": text}
    if wire == "b2":
        return {"content": [{"type": "text", "text": text}]}
    raise RuntimeError("unknown wire format")
