"""Independent Plaud Web session backed by a Windows DPAPI-protected file.

The user signs in to web.plaud.ai with Google and imports its two session
cookies locally. PlaudTools then owns renewal of that session. Never import
cookies from the user's everyday browser automatically: refreshing a shared
URT can invalidate the browser's copy.
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from errno import EACCES
from http.cookies import SimpleCookie
from pathlib import Path
from time import monotonic, sleep, time
from urllib.parse import quote

from .errors import PlaudApiError, PlaudSessionExpiredError
from .models import BROWSER_USER_AGENT, base_url, redirect_api_domain, region_for_api_domain
from .session import PlaudSession, _decode_jwt_segment, _dpapi_protect, _dpapi_unprotect
from .transport import Transport, UrllibTransport

_UT_BUFFER = 60 * 60
_WT_BUFFER = 15 * 60


def _expiry(token: str) -> int:
    claims = _decode_jwt_segment(token, 1)
    exp = claims.get("exp") if claims else None
    if not isinstance(exp, int):
        raise PlaudSessionExpiredError("Plaud Web token has no valid expiry.")
    return exp


def _subject(token: str) -> str | None:
    claims = _decode_jwt_segment(token, 1)
    sub = claims.get("sub") if claims else None
    return sub if isinstance(sub, str) else None


def _cookie_values(headers: list[str]) -> dict[str, str]:
    values: dict[str, str] = {}
    for header in headers:
        cookie = SimpleCookie()
        try:
            cookie.load(header)
        except Exception:
            continue
        for name in ("pld_ut", "pld_urt"):
            if name in cookie and cookie[name].value:
                morsel = cookie[name]
                if morsel["max-age"] in {"0", "-1"} or "1970" in morsel["expires"]:
                    continue
                values[name] = morsel.value
    return values


@dataclass(slots=True)
class WebTokens:
    ut: str
    urt: str
    wt: str
    workspace_id: str
    region: str


class WebSessionStore:
    """Own the Web refresh chain; use a dedicated browser login for import."""

    def __init__(self, path: Path, transport: Transport | None = None) -> None:
        if sys.platform != "win32":
            raise OSError("Plaud Web session storage currently requires Windows DPAPI.")
        self.path = path
        self.transport = transport or UrllibTransport()

    @contextmanager
    def _locked(self) -> Iterator[None]:
        """Serialize refresh across CLI and MCP processes before rotating URT."""
        import msvcrt

        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock_path = self.path.with_suffix(".lock")
        with lock_path.open("a+b") as handle:
            deadline = monotonic() + 70
            while True:
                try:
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError as exc:
                    if exc.errno != EACCES or monotonic() >= deadline:
                        raise
                    sleep(0.2)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)

    def _read(self) -> WebTokens | None:
        try:
            data = json.loads(_dpapi_unprotect(self.path.read_bytes()))
            return WebTokens(**data)
        except (OSError, ValueError, TypeError, KeyError):
            return None

    def refresh_expiry(self) -> int | None:
        tokens = self._read()
        return _expiry(tokens.urt) if tokens is not None else None

    def _write(self, tokens: WebTokens) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        encrypted = _dpapi_protect(json.dumps(asdict(tokens)).encode("utf-8"))
        temporary = self.path.with_suffix(".tmp")
        temporary.write_bytes(encrypted)
        os.replace(temporary, self.path)

    def _request(
        self,
        method: str,
        path: str,
        region: str,
        *,
        bearer: str | None = None,
        cookie: str | None = None,
        body: bytes | None = None,
    ) -> tuple[dict[str, object], list[str], str]:
        headers = {"Accept": "application/json", "User-Agent": BROWSER_USER_AGENT}
        if bearer:
            headers["Authorization"] = f"Bearer {bearer}"
        if cookie:
            headers["Cookie"] = cookie
        if body is not None:
            headers["Content-Type"] = "application/json"
        for attempt in range(2):
            response = self.transport.request(method, f"{base_url(region)}{path}", headers, body)
            try:
                payload = response.json()
            except (ValueError, UnicodeError) as exc:
                raise PlaudApiError("Plaud Web returned an invalid JSON response.") from exc
            if not isinstance(payload, dict):
                raise PlaudApiError("Plaud Web returned an invalid response.")
            if payload.get("status") == -302 and attempt == 0:
                redirected = region_for_api_domain(redirect_api_domain(payload))
                if not redirected:
                    raise PlaudApiError("Plaud Web redirected to an unknown host.")
                region = redirected
                continue
            if response.status_code < 200 or response.status_code >= 300 or payload.get("status") != 0:
                raise PlaudApiError("Plaud Web authentication was rejected.")
            return payload, response.set_cookies, region
        raise PlaudApiError("Plaud Web region redirect loop.")

    def _refresh_user(self, tokens: WebTokens) -> WebTokens:
        payload, cookies, region = self._request(
            "POST",
            "/auth/refresh-user-token",
            tokens.region,
            cookie=f"pld_ut={tokens.ut}; pld_urt={tokens.urt}",
            body=b"{}",
        )
        found = _cookie_values(cookies)
        data = payload.get("data")
        if isinstance(data, dict):
            found.setdefault("pld_ut", str(data.get("access_token") or ""))
            found.setdefault("pld_urt", str(data.get("refresh_token") or ""))
        ut = found.get("pld_ut") or tokens.ut
        urt = found.get("pld_urt") or tokens.urt
        if _subject(ut) != _subject(tokens.ut) or _subject(urt) != _subject(ut):
            raise PlaudApiError("Plaud Web refresh changed accounts; refusing the session.")
        if _expiry(ut) <= int(time()) + _UT_BUFFER:
            raise PlaudSessionExpiredError("Plaud Web user token could not be renewed.")
        return WebTokens(ut, urt, tokens.wt, tokens.workspace_id, region)

    def _mint_workspace(self, tokens: WebTokens) -> WebTokens:
        payload, _, region = self._request(
            "POST",
            f"/user-app/auth/workspace/token/{quote(tokens.workspace_id, safe='')}",
            tokens.region,
            bearer=tokens.ut,
            body=b"{}",
        )
        data = payload.get("data")
        wt = data.get("workspace_token") if isinstance(data, dict) else None
        if not isinstance(wt, str) or not wt or _expiry(wt) <= int(time()) + _WT_BUFFER:
            raise PlaudSessionExpiredError("Plaud Web did not issue a usable workspace token.")
        return WebTokens(tokens.ut, tokens.urt, wt, tokens.workspace_id, region)

    def import_cookies(self, ut: str, urt: str, region: str = "us") -> PlaudSession:
        """Import tokens supplied via a hidden local prompt, then verify them."""
        ut = ut.strip()
        urt = urt.strip()
        if not _subject(ut) or _subject(ut) != _subject(urt):
            raise PlaudApiError("Plaud Web cookies belong to different accounts or are invalid.")
        if _expiry(urt) <= int(time()):
            raise PlaudSessionExpiredError("Plaud Web refresh cookie has expired.")
        if _expiry(ut) <= int(time()) + _UT_BUFFER:
            raise PlaudSessionExpiredError("Sign in to Plaud Web again to get a fresh user cookie.")
        payload, _, region = self._request(
            "GET",
            "/team-app/workspaces/list?need_personal_workspace=true",
            region,
            bearer=ut,
        )
        data = payload.get("data")
        workspaces = data.get("workspaces") if isinstance(data, dict) else None
        if not isinstance(workspaces, list) or not workspaces:
            raise PlaudApiError("Plaud Web account has no workspaces.")
        personal = next(
            (w for w in workspaces if isinstance(w, dict) and str(w.get("workspace_type")) == "0"),
            workspaces[0],
        )
        wid = personal.get("workspace_id") if isinstance(personal, dict) else None
        if not isinstance(wid, str) or not wid:
            raise PlaudApiError("Plaud Web returned no workspace ID.")
        with self._locked():
            tokens = self._mint_workspace(WebTokens(ut, urt, "", wid, region))
            self._write(tokens)
        return PlaudSession(tokens.wt, tokens.region)

    def load(self) -> PlaudSession | None:
        with self._locked():
            return self._load_locked()

    def _load_locked(self) -> PlaudSession | None:
        tokens = self._read()
        if tokens is None:
            return None
        now = int(time())
        if _expiry(tokens.urt) <= now:
            raise PlaudSessionExpiredError("Plaud Web refresh token expired; sign in again.")
        if _expiry(tokens.wt) > now + _WT_BUFFER:
            return PlaudSession(tokens.wt, tokens.region)
        if _expiry(tokens.ut) <= now + _UT_BUFFER:
            tokens = self._refresh_user(tokens)
            self._write(tokens)  # Persist a rotated URT before the next network call.
        tokens = self._mint_workspace(tokens)
        self._write(tokens)
        return PlaudSession(tokens.wt, tokens.region)
