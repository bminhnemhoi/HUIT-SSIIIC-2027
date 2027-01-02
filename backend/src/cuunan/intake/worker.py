"""Run queued intake through the existing supervisor outside the event loop."""

import asyncio
import logging
from contextlib import suppress
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)


class IntakeWorker:
    def __init__(self, center: "CommandCenter") -> None:
        self.center = center
        self._stop = asyncio.Event()

    async def run(self) -> None:
        """Two lanes: transcribing a voice note takes seconds and must not hold back written messages (F20)."""
        await asyncio.gather(self._drain(voice=False), self._drain(voice=True))

    async def _drain(self, *, voice: bool) -> None:
        while not self._stop.is_set():
            try:
                if await asyncio.to_thread(self.center.run_once, voice=voice) is not None:
                    continue
            except Exception as exc:
                # Error strings from providers can contain source text.
                log.error("Tác vụ tiếp nhận lỗi (%s)", type(exc).__name__)
            with suppress(TimeoutError):
                await asyncio.wait_for(self._stop.wait(), timeout=0.1)

    def stop(self) -> None:
        self._stop.set()
