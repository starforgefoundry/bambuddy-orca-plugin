"""The base of a window: a page of Orion calls the plugin by name, and each call gets one reply.

`src/routes/orca/bridge.ts` in Orion has the definition of the calls.
"""

import hmac
import platform
import secrets
import threading
import webbrowser
from collections.abc import Callable, Mapping
from concurrent.futures import Future
from enum import StrEnum
from http import HTTPStatus
from typing import Any, ClassVar, Protocol

from .bundle import BundleStore
from .client import NetworkPermissionError, OrionError, OrionUnavailable
from .contract import DeviceAuthorization
from .session import SessionStore
from .shell import render_shell
from .sign_in import SignInCanceled, sign_in

BRIDGE_VERSION = 1
KEY_BYTES = 32
DEFAULT_DEVICE_NAME = "OrcaSlicer"
UNAUTHORIZED = "unauthorized"


class LocalError(StrEnum):
    UNAVAILABLE = "unavailable"
    BLOCKED = "blocked"
    CANCELED = "canceled"
    FAILED = "failed"


class Window(Protocol):
    def post(self, data: Any) -> None: ...
    def close(self) -> None: ...
    def is_open(self) -> bool: ...


OpenWindow = Callable[[str, Callable[[Any], None], Callable[[], None]], Window]
Call = Callable[[dict[str, Any]], Any]


class Flow:
    page: ClassVar[str]

    def __init__(self, sessions: SessionStore, bundles: BundleStore, open_window: OpenWindow):
        self._sessions = sessions
        self._bundles = bundles
        self._open_window = open_window
        self._window: Future[Window] = Future()
        self._key = secrets.token_urlsafe(KEY_BYTES)
        self.closed = threading.Event()

    def worker_calls(self) -> Mapping[str, Call]:
        return {
            "available": self._available,
            "session": self._session,
            "signIn": self._sign_in,
            "signOut": self._sign_out,
            "openBrowser": self._open_browser,
            "syncBundle": self._sync_bundle,
        }

    def ui_calls(self) -> Mapping[str, Call]:
        """The calls that must run on the UI thread of OrcaSlicer."""
        return {}

    def open(self) -> Window:
        html = render_shell(f"{self._sessions.url}{self.page}#{self._key}")
        window = self._open_window(html, self.on_message, self.closed.set)
        self._window.set_result(window)
        return window

    def post(self, message: dict[str, Any]) -> None:
        self._window.result().post(message)

    def on_message(self, message: Any) -> None:
        if not hmac.compare_digest(str(message.get("key")).encode(), self._key.encode()):
            return
        ui_call = self.ui_calls().get(message["call"])
        if ui_call:
            self._reply(ui_call, message)
        else:
            call = self.worker_calls()[message["call"]]
            threading.Thread(target=self._reply, args=(call, message), daemon=True).start()

    def _reply(self, call: Call, message: dict[str, Any]) -> None:
        try:
            answer = {"result": call(message["args"])}
        except OrionError as error:
            answer = {"error": error.problem}
        except OrionUnavailable as error:
            answer = {"error": _problem(LocalError.UNAVAILABLE, error)}
        except NetworkPermissionError as error:
            answer = {"error": _problem(LocalError.BLOCKED, error)}
        except SignInCanceled as error:
            answer = {"error": _problem(LocalError.CANCELED, error)}
        except Exception as error:
            answer = {"error": _problem(LocalError.FAILED, error)}
        self.post({"type": "reply", "id": message["id"], **answer})

    def _available(self, args: dict[str, Any]) -> None:
        self._sessions.client().check_page(self.page)

    def _session(self, args: dict[str, Any]) -> dict[str, Any]:
        session: dict[str, Any] = {"version": BRIDGE_VERSION}
        identity = self._sessions.identity()
        if identity:
            session |= {"token": self._sessions.token(), "identity": identity._asdict()}
        return session

    def _sign_in(self, args: dict[str, Any]) -> dict[str, Any]:
        device_name = platform.node() or DEFAULT_DEVICE_NAME
        self._sessions.save(sign_in(self._sessions.client(), device_name, self._show_code, self.closed))
        return self._session({})

    def _show_code(self, authorization: DeviceAuthorization) -> None:
        code = {"user_code": authorization["user_code"], "expires_in": authorization["expires_in"]}
        self.post({"type": "sign-in-code", **code})

    def _sign_out(self, args: dict[str, Any]) -> None:
        try:
            self._sessions.client().revoke_token()
        except OrionError as error:
            if error.problem["type"] != UNAUTHORIZED:
                raise
        self._sessions.clear()

    def _open_browser(self, args: dict[str, Any]) -> None:
        webbrowser.open(self.orion_url(args["url"]))

    def orion_url(self, url: str) -> str:
        if not url.startswith(f"{self._sessions.url}/"):
            raise ValueError("The address is not an address of Orion.")
        return url

    def _sync_bundle(self, args: dict[str, Any]) -> dict[str, str]:
        try:
            self._bundles.sync(self._sessions.client())
        except RuntimeError as error:
            return {"reload_error": str(error)}
        return {}


def _problem(kind: LocalError, error: Exception) -> dict[str, Any]:
    return {"type": kind, "title": str(error), "status": HTTPStatus.SERVICE_UNAVAILABLE}
