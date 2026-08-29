"""Shared pytest configuration for asynchronous backend tests."""

import asyncio
import sys

import pytest

if sys.platform != "win32":
    import uvloop


@pytest.fixture(scope="session")
def event_loop_policy() -> asyncio.AbstractEventLoopPolicy:
    """Use the production event-loop implementation on supported platforms."""
    if sys.platform == "win32":
        return asyncio.DefaultEventLoopPolicy()
    return uvloop.EventLoopPolicy()
