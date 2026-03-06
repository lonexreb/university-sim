#!/usr/bin/env python3
"""Run the FastAPI server for university-sim."""

import uvicorn


def main():
    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    main()
