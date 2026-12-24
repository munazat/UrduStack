"""Start the API: `uv run python app.py` (or `uv run uvicorn app.main:app`).

The Gradio playground was removed from the product (see legacy/README.md).
"""

import os

import uvicorn

if __name__ == "__main__":
    uvicorn.run("app.main:app", host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8000")))
