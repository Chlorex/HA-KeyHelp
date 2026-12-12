"""Pace large registry/state bursts and coalesce repeated entity updates."""

import asyncio
import logging
from collections import deque

from homeassistant.core import callback

BATCH_SIZE = 20
BATCH_DELAY = 0.1
LOGGER = logging.getLogger(__name__)


class EntityWorkQueue:
    """One shared queue for both platforms of a hub; no unbounded task fan-out."""

    def __init__(self, hass):
        self.hass = hass
        self.jobs = deque()
        self.pending = set()
        self.task = None
        self.closed = False

    def wrap_add(self, callback):
        def enqueue(entities):
            if self.closed:
                return
            entities = list(entities)
            for start in range(0, len(entities), BATCH_SIZE):
                self.jobs.append((callback, entities[start : start + BATCH_SIZE]))
            self._start()

        return enqueue

    def update(self, entity):
        if self.closed or entity in self.pending:
            return
        self.pending.add(entity)
        self.jobs.append((None, entity))
        self._start()

    def _start(self):
        if self.task is None and self.jobs:
            self.task = self.hass.async_create_task(self._run(), "KeyHelp paced entity work")

    async def _run(self):
        try:
            # Coalesce callbacks before writing, including eager task creation.
            await asyncio.sleep(0)
            while self.jobs and not self.closed:
                count = 0
                while self.jobs and count < BATCH_SIZE:
                    callback, value = self.jobs.popleft()
                    if callback is not None:
                        try:
                            callback(value)
                        except Exception:
                            LOGGER.exception("Error registering a KeyHelp entity batch")
                        count += len(value)
                    else:
                        self.pending.discard(value)
                        try:
                            value._write_changed_state()
                        except Exception:
                            LOGGER.exception("Error writing a KeyHelp entity state")
                        count += 1
                if self.jobs:
                    await asyncio.sleep(BATCH_DELAY)
        finally:
            self.task = None

    def cancel(self):
        self.closed = True
        self.jobs.clear()
        self.pending.clear()
        if self.task is not None:
            self.task.cancel()
            self.task = None


class ChangedStateMixin:
    """Write only when this entity's value or availability actually changed."""

    def init_changed_state(self, entry):
        self._work_queue = getattr(entry.runtime_data, "work_queue", None)
        self._last_written = object()
        self._state_active = False

    def _snapshot(self):
        value = self.raw_value() if hasattr(self, "raw_value") else self.value()
        return self.available, value

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self._state_active = True
        self._last_written = self._snapshot()

    async def async_will_remove_from_hass(self):
        self._state_active = False
        await super().async_will_remove_from_hass()

    @callback
    def _handle_coordinator_update(self):
        if not self._state_active or self._snapshot() == self._last_written:
            return
        if self._work_queue is not None:
            self._work_queue.update(self)
        else:
            self._write_changed_state()

    def _write_changed_state(self):
        if self._state_active and (snapshot := self._snapshot()) != self._last_written:
            self.async_write_ha_state()
            self._last_written = snapshot
