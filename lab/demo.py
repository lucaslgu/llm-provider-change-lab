"""Serve one interactive fixed variant and the recorded evidence."""
import os
import tempfile
from pathlib import Path

import uvicorn
from fastapi.responses import FileResponse, RedirectResponse

from lab.processes import providers
from lab.service import app
from lab.states import ROOT, materialize


@app.get("/", include_in_schema=False)
async def landing():
    return RedirectResponse("/docs")


@app.get("/report", response_class=FileResponse)
async def report():
    return FileResponse(ROOT / "example/report.md", media_type="text/plain; charset=utf-8")


def main():
    import sys
    with tempfile.TemporaryDirectory() as temp, providers("b2") as urls:
        directory = Path(temp) / "current"
        materialize(os.environ.get("LAB_VARIANT", "ports"), "adapt_b", directory)
        sys.path.insert(0, str(directory))
        os.environ.update(urls)
        uvicorn.run(app, host=os.environ.get("HOST", "0.0.0.0"),
                    port=int(os.environ.get("PORT", "8000")), log_level="info")


if __name__ == "__main__":
    main()
