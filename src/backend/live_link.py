"""Genuine Open Industry Project (OIP) Live Link v1 HTTP/SSE client.

Implements the official OIP Live Link v1 loopback interface:
- Base URL: http://127.0.0.1:5190 (strictly loopback; rejects non-loopback URLs)
- Auth: Authorization: Bearer <token> read from TEAM07_OIP_TOKEN or runtime memory (never persisted or logged)
- GET /v1/hello: verify simulator, program identity, source hash and permissions
- GET /v1/variables: discover typed PLC variables
- POST /v1/stream: SSE subscription with atomic snapshot merging & freshness tracking
- POST /v1/write: allowlisted virtual tag writes with program_id verification
- POST /v1/control: run / pause / resume / stop / speed

Strict honesty invariant:
- Never reports CONNECTED until valid /v1/hello AND fresh telemetry arrive.
- Never substitutes synthetic or reference values when OIP is offline or stale.
"""
from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlparse


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

from .config import OIP_LIVE_LINK_URL, OIP_TOKEN_ENV

ALLOWED_WRITE_TAGS = {
    "Cmd_Start",
    "Cmd_Pause",
    "Cmd_Resume",
    "Cmd_Reset",
    "Cmd_FaultInject_M2",
    "Cmd_ScenarioId",
}


def _assert_loopback(url: str) -> str:
    parsed = urlparse(url)
    if (parsed.scheme not in ("http", "https") or parsed.hostname not in ("127.0.0.1", "localhost", "::1")
            or parsed.username is not None or parsed.password is not None or parsed.path not in ("", "/")
            or parsed.query or parsed.fragment):
        raise ValueError("OIP Live Link URL must be a loopback origin without credentials, path, query or fragment")
    if parsed.port is not None and not 1 <= parsed.port <= 65535:
        raise ValueError("Invalid OIP Live Link port")
    return url.rstrip("/")


class OipLiveLinkClient:
    def __init__(self, base_url: str = OIP_LIVE_LINK_URL, stale_after_sec: float = 5.0) -> None:
        self.base_url = _assert_loopback(base_url)
        self.stale_after_sec = stale_after_sec
        self._lock = threading.RLock()
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
        self._token: str = os.environ.get(OIP_TOKEN_ENV, "").strip()
        self._connected: bool = False
        self._program_id: str | None = None
        self._source_hash: str | None = None
        self._simulator_version: str | None = None
        self._permissions: list[str] = []
        self._variables: list[dict[str, Any]] = []
        self._snapshot: dict[str, Any] = {}
        self._last_telemetry_epoch: float = 0.0
        self._last_error: str = "Not connected (OIP Live Link standby)"
        self._stream_thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._seq: int = 0
        self._first_telemetry = threading.Event()
        self._session_lock = threading.RLock()

    def configure(self, base_url: str | None = None, token: str | None = None) -> None:
        validated_url = _assert_loopback(base_url) if base_url else None
        with self._session_lock, self._lock:
            if ((validated_url and validated_url != self.base_url) or
                    (token is not None and token.strip() != self._token)):
                self.disconnect()
            if validated_url:
                self.base_url = validated_url
            if token is not None:
                self._token = token.strip()

    def _headers(self) -> dict[str, str]:
        h = {"Accept": "application/json", "Content-Type": "application/json"}
        if self._token:
            h["Authorization"] = f"Bearer {self._token}"
        return h

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None, timeout: float = 2.5) -> dict[str, Any]:
        data = json.dumps(payload, allow_nan=False).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(self.base_url + path, data=data, method=method, headers=self._headers())
        with self._opener.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw.strip() else {}

    def connect(self, subscribe_tags: list[str] | None = None) -> dict[str, Any]:
        """Authenticate via /v1/hello, discover /v1/variables, and start SSE stream."""
        with self._session_lock:
            return self._connect(subscribe_tags)

    def _connect(self, subscribe_tags: list[str] | None) -> dict[str, Any]:
        self.disconnect()
        try:
            hello = self._request("GET", "/v1/hello", timeout=2.5)
            vars_resp = self._request("GET", "/v1/variables", timeout=2.5)
            var_list = vars_resp if isinstance(vars_resp, list) else vars_resp.get("variables", [])
            if not isinstance(hello, dict) or not (hello.get("program_id") or hello.get("programId")):
                raise ValueError("Missing OIP program identity")
            if not isinstance(var_list, list) or not var_list:
                raise ValueError("Missing OIP variable discovery")
            with self._lock:
                self._program_id = hello.get("program_id") or hello.get("programId")
                self._source_hash = hello.get("source_hash") or hello.get("sourceHash")
                self._simulator_version = hello.get("version") or hello.get("simulator")
                self._permissions = list(hello.get("permissions", []))
                self._variables = var_list if isinstance(var_list, list) else []
                self._connected = True
                self._last_telemetry_epoch = 0.0
                self._last_error = "Waiting for first telemetry"
            # Start background SSE listener if tags provided or discovered
            tags = subscribe_tags or [v.get("name") for v in self._variables if isinstance(v, dict) and v.get("name")]
            if tags:
                self._start_stream(tags)
                self._first_telemetry.wait(timeout=0.5)
            return self.status()
        except urllib.error.HTTPError as exc:
            with self._lock:
                self._connected = False
                self._last_error = f"HTTP {exc.code}: {exc.reason} (verify OIP Live Link token & permissions)"
            return self.status()
        except Exception as exc:
            with self._lock:
                self._connected = False
                self._last_error = f"OIP Live Link unreachable at {self.base_url}: {exc}"
            return self.status()

    def _start_stream(self, tags: list[str]) -> None:
        stop_event = self._stop_event = threading.Event()
        payload = json.dumps({"variables": tags}).encode("utf-8")
        headers = self._headers()
        headers["Accept"] = "text/event-stream"
        req = urllib.request.Request(self.base_url + "/v1/stream", data=payload, method="POST", headers=headers)

        def _worker() -> None:
            try:
                with self._opener.open(req, timeout=10.0) as resp:
                    for raw_line in resp:
                        if stop_event.is_set():
                            break
                        line = raw_line.decode("utf-8", errors="replace").strip()
                        if not line.startswith("data:"):
                            continue
                        body = line[5:].strip()
                        if not body:
                            continue
                        try:
                            msg = json.loads(body)
                        except json.JSONDecodeError:
                            continue
                        self._apply_stream_message(msg, stop_event=stop_event)
            except Exception as exc:
                with self._lock:
                    if stop_event is self._stop_event and not stop_event.is_set():
                        self._connected = False
                        self._last_error = f"SSE stream closed: {exc}"
                        self._first_telemetry.set()
            else:
                with self._lock:
                    if stop_event is self._stop_event and not stop_event.is_set():
                        self._connected = False
                        self._last_error = "SSE stream ended; reconnect required"
                        self._first_telemetry.set()

        self._stream_thread = threading.Thread(target=_worker, name="oip-livelink-sse", daemon=True)
        self._stream_thread.start()

    def _apply_stream_message(self, msg: dict[str, Any], *, stop_event=None) -> None:
        with self._lock:
            if not self._connected or not isinstance(msg, dict) or (stop_event is not None and
                    (stop_event is not self._stop_event or stop_event.is_set())):
                return
            msg_type = msg.get("type", "values")
            if msg_type in ("values", "snapshot", "delta") or "values" in msg:
                vals = msg.get("values", {})
                if isinstance(vals, dict) and vals:
                    known = {v.get("name") for v in self._variables if isinstance(v, dict)}
                    vals = {name: value for name, value in vals.items() if name in known}
                    if not vals:
                        return
                    try:
                        json.dumps(vals, allow_nan=False)
                    except (ValueError, TypeError):
                        return
                    self._snapshot.update(vals)
                    self._seq += 1
                    self._last_telemetry_epoch = time.monotonic()
                    self._last_error = ""
                    self._first_telemetry.set()
            elif msg_type == "hello":
                program = msg.get("program_id", msg.get("programId", self._program_id))
                source = msg.get("source_hash", msg.get("sourceHash", self._source_hash))
                if program != self._program_id or source != self._source_hash:
                    self._connected = False
                    self._snapshot.clear()
                    self._last_error = "OIP program identity changed; reconnect required"
                    self._first_telemetry.set()
            elif msg_type == "error":
                self._connected = False
                self._snapshot.clear()
                self._last_error = str(msg.get("message", "OIP stream error"))
                self._first_telemetry.set()

    def disconnect(self) -> None:
        with self._session_lock, self._lock:
            self._stop_event.set()
            self._connected = False
            self._snapshot.clear()
            self._program_id = self._source_hash = self._simulator_version = None
            self._permissions = []
            self._variables = []
            self._last_telemetry_epoch = 0.0
            self._seq = 0
            self._first_telemetry.clear()
            self._last_error = "Disconnected"

    def write_tags(self, writes: dict[str, Any]) -> dict[str, Any]:
        with self._session_lock:
            with self._lock:
                if not self.status()["connected"] or "write" not in self._permissions:
                    return {"ok": False, "error": "Fresh OIP telemetry and write permission required"}
                disallowed = [k for k in writes if k not in ALLOWED_WRITE_TAGS]
                if not writes or disallowed:
                    return {"ok": False, "error": f"Empty or disallowed write tags: {disallowed}"}
                payload = {"program_id": self._program_id, "values": writes}
            try:
                resp = self._request("POST", "/v1/write", payload=payload, timeout=2.5)
                # A successful HTTP response is not proof of an accepted write.
                confirmed = isinstance(resp, dict) and resp.get("ok") is True and not resp.get("refused") and not resp.get("rejected")
                return {"ok": confirmed, "response": resp,
                        **({} if confirmed else {"error": "OIP did not confirm all requested writes"})}
            except Exception as exc:
                return {"ok": False, "error": str(exc)}

    def send_control(self, command: str, speed: float | None = None) -> dict[str, Any]:
        with self._session_lock:
            with self._lock:
                if not self.status()["connected"] or "control" not in self._permissions:
                    return {"ok": False, "error": "Fresh OIP telemetry and control permission required"}
            if command not in {"run", "pause", "resume", "stop", "speed"}:
                return {"ok": False, "error": f"Unsupported OIP control command '{command}'"}
            if command == "speed" and (type(speed) not in (int, float) or not 0.25 <= speed <= 60.0):
                return {"ok": False, "error": "Invalid virtual speed"}
            payload: dict[str, Any] = {"command": command}
            if command == "speed":
                payload["speed"] = float(speed)
            try:
                resp = self._request("POST", "/v1/control", payload=payload, timeout=2.5)
                confirmed = isinstance(resp, dict) and resp.get("ok") is True
                return {"ok": confirmed, "response": resp,
                        **({} if confirmed else {"error": "OIP did not confirm control request"})}
            except Exception as exc:
                return {"ok": False, "error": str(exc)}

    def status(self) -> dict[str, Any]:
        with self._lock:
            age = (time.monotonic() - self._last_telemetry_epoch) if self._last_telemetry_epoch > 0 else None
            fresh = bool(self._connected and age is not None and age <= self.stale_after_sec)
            return {
                "base_url": self.base_url,
                "token_configured": bool(self._token),
                "connected": fresh,
                "raw_connected": self._connected,
                "stale": bool(self._connected and not fresh),
                "telemetry_age_sec": round(age, 2) if age is not None else None,
                "program_id": self._program_id,
                "source_hash": self._source_hash,
                "simulator_version": self._simulator_version,
                "permissions": list(self._permissions),
                "variable_count": len(self._variables),
                "sequence": self._seq,
                "snapshot": dict(self._snapshot) if fresh else {},
                "last_error": self._last_error,
            }
