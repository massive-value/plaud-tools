from __future__ import annotations

import base64
import json
import sys
from pathlib import Path
from time import time

import pytest

from plaud_tools.core.session import SessionManager, SessionStore
from plaud_tools.core.transport import HttpResponse
from plaud_tools.core.web_session import WebSessionStore, WebTokens, _cookie_values

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="DPAPI Web sessions are Windows-only")


def jwt(exp: int, *, sub: str = "account-1") -> str:
    def part(value: dict[str, object]) -> str:
        return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")

    return f"{part({'alg': 'none'})}.{part({'exp': exp, 'sub': sub})}.signature"


class FakeTransport:
    def __init__(self, ut: str, urt: str, wt: str) -> None:
        self.ut = ut
        self.urt = urt
        self.wt = wt
        self.calls: list[str] = []

    def request(self, method, url, headers, body=None, *, timeout=None):  # type: ignore[no-untyped-def]
        self.calls.append(url)
        if "/team-app/workspaces/list" in url:
            payload = {
                "status": 0,
                "data": {"workspaces": [{"workspace_id": "personal", "workspace_type": "0"}]},
            }
            return HttpResponse(200, json.dumps(payload).encode(), {})
        if "/auth/refresh-user-token" in url:
            return HttpResponse(
                200, b'{"status":0}', {}, [f"pld_ut={self.ut}; Path=/", f"pld_urt={self.urt}; Path=/"]
            )
        if "/user-app/auth/workspace/token/" in url:
            payload = {"status": 0, "data": {"workspace_token": self.wt}}
            return HttpResponse(200, json.dumps(payload).encode(), {})
        raise AssertionError(url)


def test_import_and_refresh_without_desktop(tmp_path: Path) -> None:
    now = int(time())
    old_ut = jwt(now + 2 * 3600)
    old_urt = jwt(now + 30 * 86400)
    first_wt = jwt(now + 1800)
    new_ut = jwt(now + 86400)
    new_urt = jwt(now + 30 * 86400 + 100)
    new_wt = jwt(now + 86400)
    transport = FakeTransport(new_ut, new_urt, first_wt)
    store = WebSessionStore(tmp_path / "web-session.dat", transport)

    imported = store.import_cookies(old_ut, old_urt)
    assert imported.access_token == first_wt
    transport.wt = new_wt
    # The first WT is still valid for 30 minutes, but the 15-minute buffer
    # will trigger renewal only when the test substitutes an expiring WT.
    tokens = store._read()
    assert tokens is not None
    tokens.wt = jwt(now + 60)
    tokens.ut = jwt(now + 60)
    store._write(tokens)

    renewed = store.load()
    assert renewed is not None and renewed.access_token == new_wt
    assert any("/auth/refresh-user-token" in call for call in transport.calls)
    assert store._read().urt == new_urt  # type: ignore[union-attr]
    before = len(transport.calls)
    assert store.load().access_token == new_wt  # type: ignore[union-attr]
    assert len(transport.calls) == before


def test_store_prefers_web_session_to_desktop_marker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("plaud_tools.core.session.appdata.data_dir", lambda: tmp_path)
    now = int(time())
    store = SessionStore(path=None, desktop_mode_path=tmp_path / "desktop-mode", dpapi_path=None)
    store.desktop_mode_path.touch()
    web = WebSessionStore(tmp_path / "web-session.dat")
    web._write(WebTokens(jwt(now + 86400), jwt(now + 30 * 86400), jwt(now + 86400), "personal", "us"))
    session = SessionManager(store).require()
    assert session.access_token == web._read().wt  # type: ignore[union-attr]


def test_refresh_cookie_parser_ignores_deleted_values() -> None:
    assert _cookie_values(
        [
            "pld_urt=old; Max-Age=0; Path=/",
            "pld_ut=fresh; Path=/",
            "pld_urt=rotated; Path=/",
        ]
    ) == {"pld_ut": "fresh", "pld_urt": "rotated"}
