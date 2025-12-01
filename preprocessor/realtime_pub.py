from __future__ import annotations
from collections import deque
from typing import Deque, Dict, Literal

import json
import zmq


SendPolicy = Literal["single", "window"]


class ZMQTimeSeriesPublisher:
    def __init__(
        self,
        endpoint: str,
        window: int = 60,
        send_policy: SendPolicy = "window",
    ) -> None:
        self.endpoint = endpoint
        self.window = int(max(1, window))
        self.send_policy = send_policy

        self._buf: Deque[Dict] = deque(maxlen=self.window)

        self._ctx = zmq.Context.instance()
        self._sock = self._ctx.socket(zmq.PUB)
        self._sock.setsockopt(zmq.SNDHWM, 100)
        self._sock.bind(self.endpoint)
        self._pack = lambda obj: json.dumps(obj, separators=(",", ":")).encode("utf-8")

    def publish(self, record: Dict) -> None:
        self._buf.append(record)

        if self.send_policy == "single":
            payload = {"schema": "ts-v1", "type": "record", "data": record}
        else:
            payload = {"schema": "ts-v1", "type": "window", "data": list(self._buf)}

        try:
            self._sock.send(self._pack(payload), flags=zmq.DONTWAIT)
        except zmq.Again:
            pass

    def close(self) -> None:
        try:
            self._sock.close(0)
        except Exception:
            pass
