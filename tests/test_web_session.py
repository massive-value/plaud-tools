from __future__ import annotations

import base64
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from time import sleep, time

import pytest

from plaud_tools.core.errors import PlaudApiError, PlaudSessionExpiredError
from plaud_tools.core.session import PlaudSession, SessionManager, SessionStore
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
        self.fail_mint = False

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
            if self.fail_mint:
                raise PlaudApiError("temporary mint failure")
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
    (tmp_path / "web-mode").touch()
    web = WebSessionStore(tmp_path / "web-session.dat")
    web._write(WebTokens(jwt(now + 86400), jwt(now + 30 * 86400), jwt(now + 86400), "personal", "us"))
    session = SessionManager(store).require()
    assert session.access_token == web._read().wt  # type: ignore[union-attr]


@pytest.mark.parametrize("web_data", [None, b"invalid DPAPI data"])
def test_web_mode_never_falls_back_to_another_account(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, web_data: bytes | None
) -> None:
    monkeypatch.setattr("plaud_tools.core.session.appdata.data_dir", lambda: tmp_path)
    store = SessionStore(
        tmp_path / "session.json", desktop_mode_path=tmp_path / "desktop-mode", dpapi_path=None
    )
    store.file_store.save(PlaudSession(jwt(int(time()) + 86400)))
    (tmp_path / "web-mode").touch()
    if web_data is not None:
        (tmp_path / "web-session.dat").write_bytes(web_data)

    session, source = store.load_with_source()
    assert session is None and source == "web"
    with pytest.raises(PlaudSessionExpiredError):
        SessionManager(store).require()


def test_refresh_cookie_parser_ignores_deleted_values() -> None:
    assert _cookie_values(
        [
            "pld_urt=old; Max-Age=0; Path=/",
            "pld_ut=fresh; Path=/",
            "pld_urt=rotated; Path=/",
        ]
    ) == {"pld_ut": "fresh", "pld_urt": "rotated"}


def test_rotated_refresh_token_is_saved_before_workspace_mint(tmp_path: Path) -> None:
    now = int(time())
    fresh_ut = jwt(now + 86400)
    rotated_urt = jwt(now + 30 * 86400 + 60)
    transport = FakeTransport(fresh_ut, rotated_urt, jwt(now + 86400))
    store = WebSessionStore(tmp_path / "web-session.dat", transport)
    store.import_cookies(jwt(now + 2 * 3600), jwt(now + 30 * 86400))
    tokens = store._read()
    assert tokens is not None
    tokens.ut = jwt(now + 60)
    tokens.wt = jwt(now + 60)
    store._write(tokens)
    transport.fail_mint = True

    with pytest.raises(PlaudApiError, match="temporary mint failure"):
        store.load()

    saved = store._read()
    assert saved is not None
    assert saved.ut == fresh_ut
    assert saved.urt == rotated_urt


def test_refresh_rejects_a_different_account(tmp_path: Path) -> None:
    now = int(time())
    transport = FakeTransport(
        jwt(now + 86400, sub="other"), jwt(now + 30 * 86400, sub="other"), jwt(now + 86400)
    )
    store = WebSessionStore(tmp_path / "web-session.dat", transport)
    store.import_cookies(jwt(now + 2 * 3600), jwt(now + 30 * 86400))
    tokens = store._read()
    assert tokens is not None
    tokens.ut = jwt(now + 60)
    tokens.wt = jwt(now + 60)
    store._write(tokens)

    with pytest.raises(PlaudApiError, match="changed accounts"):
        store.load()
    assert store._read().urt == tokens.urt  # type: ignore[union-attr]


def test_invalid_json_from_plaud_is_an_api_error(tmp_path: Path) -> None:
    class InvalidJsonTransport:
        def request(self, method, url, headers, body=None, *, timeout=None):  # type: ignore[no-untyped-def]
            return HttpResponse(200, b"invalid", {})

    store = WebSessionStore(tmp_path / "web-session.dat", InvalidJsonTransport())
    with pytest.raises(PlaudApiError, match="invalid JSON"):
        store._request("GET", "/team-app/workspaces/list", "us")


def test_second_reader_waits_for_refresh_lock(tmp_path: Path) -> None:
    now = int(time())
    store = WebSessionStore(tmp_path / "web-session.dat")
    store._write(WebTokens(jwt(now + 86400), jwt(now + 30 * 86400), jwt(now + 86400), "personal", "us"))
    started = Event()

    def read_session():
        started.set()
        return store.load()

    with ThreadPoolExecutor(max_workers=1) as executor:
        with store._locked():
            future = executor.submit(read_session)
            assert started.wait(timeout=2)
            sleep(0.3)
            assert not future.done()
        assert future.result(timeout=3) is not None
