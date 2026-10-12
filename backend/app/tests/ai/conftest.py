import asyncio
import sys

import pytest


@pytest.fixture(scope="session")
def event_loop_policy():
    """Keep isolated AI tests usable with async clients on Windows."""

    if sys.platform == "win32":
        return asyncio.WindowsSelectorEventLoopPolicy()
    return asyncio.get_event_loop_policy()
