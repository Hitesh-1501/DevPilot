"""Compatibility fixtures for the small legacy root-level unit suite.

The authoritative persisted/API suite lives in ``backend/app/tests``.  These
legacy unit tests are still useful as fast contract checks, but on Windows with
Python 3.13 the default Proactor loop can block while pytest-asyncio creates its
internal socket pair.  Match the guarded backend suite's event-loop policy so
the checks behave consistently on a fresh clone.
"""

from __future__ import annotations

import asyncio
import sys


if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
