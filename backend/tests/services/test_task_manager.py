from __future__ import annotations

import asyncio

import pytest

from app.services.task_manager import TaskManager


@pytest.mark.asyncio
async def test_register_returns_task_and_done_callback_removes() -> None:
    tm = TaskManager()

    async def noop() -> None:
        await asyncio.sleep(0)

    task = tm.register("j-1", noop())
    assert tm.size() == 1
    await task
    await asyncio.sleep(0)
    assert tm.size() == 0


@pytest.mark.asyncio
async def test_cancel_running_task() -> None:
    tm = TaskManager()
    started = asyncio.Event()

    async def long() -> None:
        started.set()
        await asyncio.sleep(10)

    task = tm.register("j-2", long())
    await started.wait()
    cancelled = tm.cancel("j-2")
    assert cancelled is True
    with pytest.raises(asyncio.CancelledError):
        await task
    await asyncio.sleep(0)
    assert tm.size() == 0


@pytest.mark.asyncio
async def test_cancel_unknown_returns_false() -> None:
    tm = TaskManager()
    assert tm.cancel("unknown") is False


@pytest.mark.asyncio
async def test_shutdown_grace_period() -> None:
    tm = TaskManager()

    async def quick() -> None:
        await asyncio.sleep(0.05)

    tm.register("j-3", quick())
    await tm.shutdown(timeout=5.0)
    assert tm.size() == 0


@pytest.mark.asyncio
async def test_shutdown_force_cancels_after_grace() -> None:
    tm = TaskManager()

    async def long() -> None:
        await asyncio.sleep(10)

    task = tm.register("j-4", long())
    await tm.shutdown(timeout=0.1)
    assert task.cancelled() or task.done()
