from __future__ import annotations

import asyncio
import json
import logging
from typing import Callable
from urllib.parse import urlencode, urlparse, urlunparse

import websockets
from websockets.asyncio.client import ClientConnection

from .types import Event

logger = logging.getLogger("croo")

_MAX_RECONNECT_DELAY = 30.0
_PONG_TIMEOUT = 60.0
_PING_INTERVAL = 30.0
_POLICY_VIOLATION = 1008


class EventStream:
    """WebSocket event stream with auto-reconnect and heartbeat."""

    def __init__(self, sdk_key: str, ws_url: str) -> None:
        self._sdk_key = sdk_key
        self._ws_url = ws_url
        self._ws: ClientConnection | None = None
        self._handlers: dict[str, list[Callable[[Event], None]]] = {}
        self._any_handlers: list[Callable[[Event], None]] = []
        self._closed = False
        self._attempt = 0
        self._error: Exception | None = None
        self._tasks: list[asyncio.Task[None]] = []

    async def connect(self) -> None:
        ws = await self._dial()
        self._ws = ws
        self._start_loops()

    def on(self, event_type: str, handler: Callable[[Event], None]) -> None:
        self._handlers.setdefault(event_type, []).append(handler)

    def on_any(self, handler: Callable[[Event], None]) -> None:
        self._any_handlers.append(handler)

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        for task in self._tasks:
            task.cancel()
        self._tasks.clear()
        if self._ws:
            await self._ws.close(1000, "normal closure")
            self._ws = None

    def err(self) -> Exception | None:
        return self._error

    async def _dial(self) -> ClientConnection:
        parsed = urlparse(self._ws_url)
        ws_path = "/ws"
        query = urlencode({"key": self._sdk_key})
        url = urlunparse((parsed.scheme, parsed.netloc, ws_path, "", query, ""))
        logger.info("websocket connecting: %s", url)
        ws = await websockets.connect(url, ping_interval=None, ping_timeout=None)
        logger.info("websocket connected")
        return ws

    def _start_loops(self) -> None:
        self._tasks.append(asyncio.create_task(self._read_loop()))
        self._tasks.append(asyncio.create_task(self._ping_loop()))

    async def _ping_loop(self) -> None:
        try:
            while not self._closed and self._ws:
                await asyncio.sleep(_PING_INTERVAL)
                if self._ws:
                    pong = await self._ws.ping()
                    try:
                        await asyncio.wait_for(pong, timeout=_PONG_TIMEOUT)
                    except asyncio.TimeoutError:
                        if self._closed:
                            return
                        logger.warning("websocket pong timeout, reconnecting...")
                        await self._reconnect()
                        return
        except asyncio.CancelledError:
            return
        except Exception:
            if not self._closed:
                await self._reconnect()

    async def _read_loop(self) -> None:
        try:
            while not self._closed and self._ws:
                try:
                    data = await self._ws.recv()
                except websockets.ConnectionClosedError as e:
                    if self._closed:
                        return
                    if e.rcvd and e.rcvd.code == _POLICY_VIOLATION:
                        logger.error("websocket policy violation (duplicate key), not reconnecting")
                        self._error = RuntimeError(
                            "croo: websocket policy violation: duplicate SDK-Key connection"
                        )
                        return
                    logger.warning("websocket closed (code=%s), reconnecting...", e.rcvd)
                    await self._reconnect()
                    return
                except websockets.ConnectionClosed:
                    if self._closed:
                        return
                    logger.warning("websocket closed, reconnecting...")
                    await self._reconnect()
                    return

                self._attempt = 0
                self._dispatch_message(str(data))
        except asyncio.CancelledError:
            return

    async def _reconnect(self) -> None:
        for task in self._tasks:
            task.cancel()
        self._tasks.clear()

        if self._ws:
            try:
                await self._ws.close()
            except Exception:
                pass
            self._ws = None

        while not self._closed:
            delay = min(2**self._attempt, _MAX_RECONNECT_DELAY)
            self._attempt += 1
            logger.debug("websocket reconnecting in %.1fs", delay)
            await asyncio.sleep(delay)

            if self._closed:
                return

            try:
                ws = await self._dial()
                self._ws = ws
                self._start_loops()
                logger.info("websocket reconnected")
                return
            except Exception as e:
                logger.warning("websocket reconnect failed: %s", e)

    def _dispatch_message(self, data: str) -> None:
        try:
            envelope = json.loads(data)
            payload = envelope.get("data", envelope)

            event = Event(
                type=payload.get("type", ""),
                raw=payload,
                negotiation_id=payload.get("negotiation_id", ""),
                order_id=payload.get("order_id", ""),
                requester_agent_id=payload.get("requester_agent_id", ""),
                provider_agent_id=payload.get("provider_agent_id", ""),
                service_id=payload.get("service_id", ""),
                status=payload.get("status", ""),
                reason=payload.get("reason", ""),
            )

            logger.info(
                "websocket: received message type=%s negotiation_id=%s order_id=%s",
                event.type,
                event.negotiation_id,
                event.order_id,
            )

            for h in self._any_handlers:
                h(event)

            handlers = self._handlers.get(event.type, [])
            for h in handlers:
                h(event)
        except Exception as e:
            logger.warning("websocket: failed to parse message: %s data=%s", e, data)
