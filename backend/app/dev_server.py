"""Cross-platform local development server entry point."""

from __future__ import annotations

import asyncio
import sys

import uvicorn


def configure_event_loop_policy() -> None:
    """Use the event loop required by psycopg's async driver on Windows."""

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


def main() -> None:
    configure_event_loop_policy()
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
