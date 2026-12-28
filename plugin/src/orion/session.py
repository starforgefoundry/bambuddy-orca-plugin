"""The signed-in staff member. The token is only in the key store of the operating system."""

import json
from pathlib import Path
from typing import NamedTuple

import keyring
from keyring.errors import PasswordDeleteError

from .client import OrionClient
from .contract import DeviceToken

KEY_STORE_SERVICE = "OrcaSlicer Orion"


class Identity(NamedTuple):
    email: str
    name: str


class SessionStore:
    def __init__(self, path: Path, url: str):
        self._path = path
        self._url = url

    def client(self) -> OrionClient:
        return OrionClient(self._url, self._token())

    def identity(self) -> Identity | None:
        """None when signed out."""
        try:
            identity = Identity(**json.loads(self._path.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError):
            return None
        return identity if self._token() else None

    def save(self, token: DeviceToken) -> None:
        keyring.set_password(KEY_STORE_SERVICE, self._url, token["access_token"])
        self._path.parent.mkdir(parents=True, exist_ok=True)
        identity = Identity(token["email"], token["name"])
        self._path.write_text(json.dumps(identity._asdict()), encoding="utf-8")

    def clear(self) -> None:
        self._path.unlink(missing_ok=True)
        try:
            keyring.delete_password(KEY_STORE_SERVICE, self._url)
        except PasswordDeleteError:
            pass

    def _token(self) -> str | None:
        return keyring.get_password(KEY_STORE_SERVICE, self._url)
