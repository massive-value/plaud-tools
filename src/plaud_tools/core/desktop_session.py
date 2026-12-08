"""Read Plaud Desktop's current workspace token without refreshing its session."""

from __future__ import annotations

import base64
import json
import os
import sys
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlsplit

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .models import region_for_api_domain
from .session import PlaudSession


def desktop_data_dir() -> Path:
    if sys.platform != "win32":
        raise OSError("Plaud Desktop session reuse is supported on Windows only")
    return Path(os.environ["APPDATA"]) / "Plaud"


def load_desktop_session(path: Path, unprotect: Callable[[bytes], bytes]) -> PlaudSession | None:
    """Return the signed-in Desktop workspace token, or None if unavailable.

    Plaud Desktop owns token renewal. This function never reads or uses its
    refresh tokens and never writes to its files.
    """
    try:
        local_state = json.loads((path / "Local State").read_text(encoding="utf-8"))
        encrypted = json.loads((path / "encryption.json").read_text(encoding="utf-8"))
        wrapped_key = base64.b64decode(local_state["os_crypt"]["encrypted_key"], validate=True)
        if not wrapped_key.startswith(b"DPAPI"):
            return None
        key = unprotect(wrapped_key[5:])

        def decrypt(name: str) -> str:
            blob = base64.b64decode(encrypted[name], validate=True)
            if not blob.startswith(b"v10"):
                raise ValueError("Unsupported Plaud Desktop encryption format")
            return AESGCM(key).decrypt(blob[3:15], blob[15:], None).decode("utf-8")

        token = decrypt("wtToken")
        parsed = urlsplit(decrypt("apiDomain"))
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.port is not None
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in ("", "/")
            or parsed.query
            or parsed.fragment
        ):
            return None
        region = region_for_api_domain(parsed.hostname)
        if not region or not token:
            return None
        return PlaudSession(access_token=token, region=region)
    except (OSError, KeyError, TypeError, ValueError, InvalidTag):
        return None
