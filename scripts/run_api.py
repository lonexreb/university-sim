#!/usr/bin/env python3
"""Run the FastAPI server for university-sim."""

import os

import uvicorn


def main():
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=port,
        reload=True,
    )


if __name__ == "__main__":
    main()
