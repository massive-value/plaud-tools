"""Plaud Desktop session reuse without consuming its refresh tokens."""

from __future__ import annotations

import base64
import json
import time
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from plaud_tools.cli.cli import run_cli
from plaud_tools.core.desktop_session import load_desktop_session
from plaud_tools.core.errors import PlaudSessionExpiredError
from plaud_tools.core.session import PlaudSession, SessionManager, SessionStore


def _jwt(expires_in: int) -> str:
    payload = base64.urlsafe_b64encode(json.dumps({"exp": int(time.time()) + expires_in}).encode()).decode()
    return f"eyJhbGciOiJIUzI1NiJ9.{payload.rstrip('=')}.signature"


def _write_desktop_session(path: Path, token: str, api_domain: str) -> None:
    path.mkdir(parents=True, exist_ok=True)
    key = b"k" * 32

    def encrypt(value: str) -> str:
        nonce = b"n" * 12
        return base64.b64encode(b"v10" + nonce + AESGCM(key).encrypt(nonce, value.encode(), None)).decode()

    (path / "Local State").write_text(
        json.dumps({"os_crypt": {"encrypted_key": base64.b64encode(b"DPAPI" + key).decode()}}),
        encoding="utf-8",
    )
    (path / "encryption.json").write_text(
        json.dumps({"wtToken": encrypt(token), "apiDomain": encrypt(api_domain)}), encoding="utf-8"
    )


def test_desktop_session_decrypts_workspace_token_and_region(tmp_path: Path) -> None:
    token = _jwt(3600)
    _write_desktop_session(tmp_path, token, "https://api-apne1.plaud.ai")

    session = load_desktop_session(tmp_path, lambda encrypted: encrypted)

    assert session is not None
    assert session.access_token == token
    assert session.region == "api-apne1.plaud.ai"


def test_desktop_session_rejects_untrusted_api_host(tmp_path: Path) -> None:
    _write_desktop_session(tmp_path, _jwt(3600), "https://api.example.com")

    assert load_desktop_session(tmp_path, lambda encrypted: encrypted) is None


def test_desktop_session_rejects_invalid_ciphertext(tmp_path: Path) -> None:
    _write_desktop_session(tmp_path, _jwt(3600), "https://api-apne1.plaud.ai")
    encrypted = json.loads((tmp_path / "encryption.json").read_text(encoding="utf-8"))
    encrypted["wtToken"] = base64.b64encode(b"v10" + b"x" * 32).decode()
    (tmp_path / "encryption.json").write_text(json.dumps(encrypted), encoding="utf-8")

    assert load_desktop_session(tmp_path, lambda encrypted: encrypted) is None


def test_desktop_mode_never_falls_back_to_another_account(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PLAUD_DESKTOP_SESSION", "1")
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.delenv("PLAUD_ACCESS_TOKEN", raising=False)
    store = SessionStore(tmp_path / "session.json", service_name="test-plaud-desktop", dpapi_path=None)
    store.file_store.save(PlaudSession(_jwt(3600), "us"))

    session, source = store.load_with_source()

    assert session is None
    assert source == "desktop"


def test_desktop_mode_uses_short_expiry_buffer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PLAUD_DESKTOP_SESSION", "1")
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.delenv("PLAUD_ACCESS_TOKEN", raising=False)
    desktop_path = tmp_path / "Plaud"
    _write_desktop_session(desktop_path, _jwt(23 * 3600), "https://api-apne1.plaud.ai")
    monkeypatch.setattr("plaud_tools.core.session._dpapi_unprotect", lambda encrypted: encrypted)
    manager = SessionManager(
        SessionStore(tmp_path / "session.json", service_name="test-plaud-desktop", dpapi_path=None)
    )

    assert manager.require().region == "api-apne1.plaud.ai"
    _write_desktop_session(desktop_path, _jwt(10 * 60), "https://api-apne1.plaud.ai")
    with pytest.raises(PlaudSessionExpiredError):
        manager.require()


def test_enable_desktop_mode_persists_until_another_login(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("PLAUD_DESKTOP_SESSION", raising=False)
    monkeypatch.delenv("PLAUD_ACCESS_TOKEN", raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path))
    _write_desktop_session(tmp_path / "Plaud", _jwt(3600), "https://api-apne1.plaud.ai")
    monkeypatch.setattr("plaud_tools.core.session._dpapi_unprotect", lambda encrypted: encrypted)
    mode_path = tmp_path / "desktop-mode"
    kwargs = {
        "path": tmp_path / "session.json",
        "service_name": "test-plaud-desktop",
        "dpapi_path": None,
        "desktop_mode_path": mode_path,
    }
    store = SessionStore(**kwargs)

    store.enable_desktop()
    assert mode_path.exists()
    session, source = SessionStore(**kwargs).load_with_source()
    assert session is not None and source == "desktop"

    monkeypatch.setattr(store, "_save_to_keyring", lambda session: False)
    monkeypatch.setattr(store, "_save_to_dpapi", lambda session: False)
    monkeypatch.setattr(store, "_delete_keyring_entry", lambda: None)
    store.save(PlaudSession(_jwt(30 * 86400), "us"))
    assert not mode_path.exists()
    assert store.load_with_source()[1] == "file"


def test_enable_desktop_mode_does_not_replace_existing_login_when_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("PLAUD_DESKTOP_SESSION", raising=False)
    monkeypatch.delenv("PLAUD_ACCESS_TOKEN", raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path))
    store = SessionStore(
        tmp_path / "session.json",
        service_name="test-plaud-desktop",
        dpapi_path=None,
        desktop_mode_path=tmp_path / "desktop-mode",
    )

    with pytest.raises(PlaudSessionExpiredError):
        store.enable_desktop()
    assert not (tmp_path / "desktop-mode").exists()


def test_enable_desktop_mode_rejects_an_overriding_env_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PLAUD_ACCESS_TOKEN", _jwt(3600))
    store = SessionStore(
        tmp_path / "session.json",
        service_name="test-plaud-desktop",
        dpapi_path=None,
        desktop_mode_path=tmp_path / "desktop-mode",
    )

    with pytest.raises(ValueError, match="PLAUD_ACCESS_TOKEN"):
        store.enable_desktop()
    assert not (tmp_path / "desktop-mode").exists()


def test_cli_selects_desktop_session_without_exposing_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("PLAUD_DESKTOP_SESSION", raising=False)
    monkeypatch.delenv("PLAUD_ACCESS_TOKEN", raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path))
    token = _jwt(3600)
    _write_desktop_session(tmp_path / "Plaud", token, "https://api-apne1.plaud.ai")
    monkeypatch.setattr("plaud_tools.core.session._dpapi_unprotect", lambda encrypted: encrypted)
    mode_path = tmp_path / "desktop-mode"
    store = SessionStore(
        tmp_path / "session.json",
        service_name="test-plaud-desktop",
        dpapi_path=None,
        desktop_mode_path=mode_path,
    )

    result = json.loads(run_cli(["session", "desktop"], session_store=store))

    assert result == {"ok": True, "source": "desktop", "region": "api-apne1.plaud.ai"}
    assert token not in json.dumps(result)
    assert mode_path.exists()
    monkeypatch.setattr(store, "_delete_keyring_entry", lambda: None)
    run_cli(["session", "clear"], session_store=store)
    assert not mode_path.exists()
