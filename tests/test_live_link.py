"""Genuine OIP Live Link v1 Client Tests using a Local Mock HTTP/SSE Server."""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from backend.live_link import OipLiveLinkClient


def _start_mock_oip(expected_token: str = "test-secret-token"):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def _auth_ok(self) -> bool:
            return self.headers.get("Authorization") == f"Bearer {expected_token}"

        def do_GET(self):
            if not self._auth_ok():
                self.send_response(401)
                self.end_headers()
                return
            if self.path == "/v1/hello":
                body = json.dumps({
                    "simulator": "OIP-Mock",
                    "version": "0.9.0-mock",
                    "program_id": "PRG-TEAM07",
                    "source_hash": "abc123def456",
                    "permissions": ["read", "write", "control"],
                }).encode()
            elif self.path == "/v1/variables":
                body = json.dumps({
                    "variables": [
                        {"name": "SimTimeMin", "type": "REAL"},
                        {"name": "Jobs_Completed", "type": "DINT"},
                    ]
                }).encode()
            else:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if not self._auth_ok():
                self.send_response(401)
                self.end_headers()
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length else b"{}"
            if self.path == "/v1/stream":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                msg = json.dumps({"type": "values", "values": {"SimTimeMin": 12.5, "Jobs_Completed": 2}})
                self.wfile.write(f"data: {msg}\n\n".encode())
                self.wfile.flush()
                time.sleep(0.8)
                return
            if self.path in ("/v1/write", "/v1/control"):
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": True, "echo": json.loads(raw.decode())}).encode())
                return
            self.send_response(404)
            self.end_headers()

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}"


def test_live_link_rejects_non_loopback():
    with pytest.raises(ValueError):
        OipLiveLinkClient(base_url="http://192.168.1.50:5190")


def test_live_link_auth_stream_write_and_disconnect():
    srv, url = _start_mock_oip("valid-token")
    try:
        # Bad token -> rejected honestly
        bad = OipLiveLinkClient(base_url=url)
        bad.configure(token="wrong-token")
        st_bad = bad.connect()
        assert st_bad["connected"] is False
        assert "401" in st_bad["last_error"]

        # Good token -> hello + variables + SSE stream
        ok = OipLiveLinkClient(base_url=url, stale_after_sec=5.0)
        ok.configure(token="valid-token")
        st_ok = ok.connect()
        assert st_ok["connected"] is True
        assert st_ok["program_id"] == "PRG-TEAM07"
        assert st_ok["variable_count"] == 2
        time.sleep(0.15)
        st_after = ok.status()
        assert st_after["snapshot"].get("SimTimeMin") == 12.5
        assert st_after["snapshot"].get("Jobs_Completed") == 2

        # Allowlisted write succeeds; non-allowlisted tag blocked
        w_ok = ok.write_tags({"Cmd_Start": True})
        assert w_ok["ok"] is True
        w_bad = ok.write_tags({"Force_Physical_Relay": True})
        assert w_bad["ok"] is False

        ok.disconnect()
        assert ok.status()["connected"] is False
        assert ok.status()["snapshot"] == {}
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.mark.parametrize('url', ['http://user:secret@localhost:5190', 'http://localhost:5190/path',
    'http://localhost:5190?token=secret', 'http://localhost:5190/#fragment', 'http://localhost:0'])
def test_live_link_rejects_ambiguous_origins(url):
    with pytest.raises(ValueError):
        OipLiveLinkClient(base_url=url)


def test_live_link_does_not_follow_redirects():
    class Redirect(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(302)
            self.send_header('Location', '/redirected')
            self.end_headers()
    srv = ThreadingHTTPServer(('127.0.0.1', 0), Redirect)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        client = OipLiveLinkClient(base_url=f'http://127.0.0.1:{srv.server_address[1]}')
        status = client.connect()
        assert not status['connected']
        assert '302' in status['last_error']
    finally:
        srv.shutdown()
        srv.server_close()


def test_no_telemetry_or_changed_program_never_reports_fresh():
    client = OipLiveLinkClient()
    with client._lock:
        client._connected = True
        client._program_id = 'original'
        client._source_hash = 'hash'
        client._variables = [{'name': 'SimTimeMin'}]
    assert not client.status()['connected']
    client._apply_stream_message({'type': 'hello', 'program_id': 'original'})
    assert not client.status()['connected']
    client._apply_stream_message({'type': 'values', 'values': {'unknown': 7}})
    assert not client.status()['connected']
    client._apply_stream_message({'type': 'values', 'values': {'SimTimeMin': 3}})
    assert client.status()['connected']
    client._apply_stream_message({'type': 'hello', 'program_id': 'changed'})
    assert not client.status()['connected']
    assert client.status()['snapshot'] == {}
    client.disconnect()
    client._apply_stream_message({'type': 'values', 'values': {'SimTimeMin': 99}})
    assert not client.status()['connected']


def test_stale_permission_and_unconfirmed_writes_fail_closed(monkeypatch):
    client = OipLiveLinkClient()
    client._connected = True
    client._program_id = 'program'
    client._variables = [{'name': 'SimTimeMin'}]
    client._permissions = ['read', 'write', 'control']
    client._apply_stream_message({'values': {'SimTimeMin': 10}})
    monkeypatch.setattr(client, '_request', lambda *args, **kwargs: {'ok': False})
    assert not client.write_tags({'Cmd_Start': True})['ok']
    assert not client.send_control('run')['ok']
    monkeypatch.setattr(client, '_request', lambda *args, **kwargs: {'ok': True, 'refused': ['Cmd_Start']})
    assert not client.write_tags({'Cmd_Start': True})['ok']
    client._permissions = ['read']
    assert not client.send_control('run')['ok']
    client._permissions = ['read', 'write', 'control']
    client._last_telemetry_epoch -= 60
    assert not client.write_tags({'Cmd_Start': True})['ok']
