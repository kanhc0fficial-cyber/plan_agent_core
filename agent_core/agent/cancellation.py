import asyncio


class CancellationRegistry:
    def __init__(self) -> None:
        self._events: dict[str, asyncio.Event] = {}
        self._lock = asyncio.Lock()

    async def register(self, run_id: str) -> asyncio.Event:
        async with self._lock:
            event = asyncio.Event()
            self._events[run_id] = event
            return event

    async def cancel(self, run_id: str) -> bool:
        async with self._lock:
            event = self._events.get(run_id)
            if event is None:
                return False
            event.set()
            return True

    async def unregister(self, run_id: str) -> None:
        async with self._lock:
            self._events.pop(run_id, None)


cancellation_registry = CancellationRegistry()
