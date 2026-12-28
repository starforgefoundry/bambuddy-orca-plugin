"""The base of a window: the page calls the plugin by name, and each call gets one reply."""

import platform
import threading
import webbrowser
from collections.abc import Callable, Mapping
from concurrent.futures import Future
from contextlib import suppress
from enum import StrEnum
from http import HTTPStatus
from typing import Any, Protocol

from .bundle import BundleStore
from .client import NetworkPermissionError, OrionError, OrionUnavailable
from .contract import DeviceAuthorization
from .session import SessionStore
from .sign_in import SignInCanceled, sign_in

DEFAULT_DEVICE_NAME = "OrcaSlicer"


class LocalError(StrEnum):
    UNAVAILABLE = "unavailable"
    BLOCKED = "blocked"
    CANCELED = "canceled"
    FAILED = "failed"


class Window(Protocol):
    def post(self, data: Any) -> None: ...
    def close(self) -> None: ...
    def is_open(self) -> bool: ...


OpenWindow = Callable[[dict[str, Any], Callable[[Any], None], Callable[[], None]], Window]
Call = Callable[[dict[str, Any]], Any]


class Flow:
    def __init__(self, sessions: SessionStore, bundles: BundleStore, open_window: OpenWindow):
        self._sessions = sessions
        self._bundles = bundles
        self._open_window = open_window
        self._window: Future[Window] = Future()
        self._verification_uri = ""
        self.closed = threading.Event()

    def boot(self) -> dict[str, Any]:
        identity = self._sessions.identity()
        return {"identity": identity._asdict()} if identity else {}

    def worker_calls(self) -> Mapping[str, Call]:
        return {"signIn": self._sign_in, "openBrowser": self._open_browser, "syncBundle": self._sync_bundle}

    def ui_calls(self) -> Mapping[str, Call]:
        """The calls that OrcaSlicer permits only on its UI thread."""
        return {}

    def open(self) -> Window:
        window = self._open_window(self.boot(), self.on_message, self.closed.set)
        self._window.set_result(window)
        return window

    def post(self, message: dict[str, Any]) -> None:
        self._window.result().post(message)

    def on_message(self, message: Any) -> None:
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

    def _sign_in(self, args: dict[str, Any]) -> dict[str, str]:
        device_name = platform.node() or DEFAULT_DEVICE_NAME
        token = sign_in(self._sessions.client(), device_name, self._show_code, self.closed)
        self._sessions.save(token)
        return {"email": token["email"], "name": token["name"]}

    def _show_code(self, authorization: DeviceAuthorization) -> None:
        self._verification_uri = authorization["verification_uri"]
        code = {"user_code": authorization["user_code"], "expires_in": authorization["expires_in"]}
        self.post({"type": "sign-in-code", **code})
        with suppress(PermissionError):
            self._open_browser({})

    def _open_browser(self, args: dict[str, Any]) -> None:
        webbrowser.open(self._verification_uri)

    def _sync_bundle(self, args: dict[str, Any]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        try:
            self._bundles.sync(self._sessions.client())
        except RuntimeError as error:
            result["reload_error"] = str(error)
        return {"products": self._bundles.products, **result}


def _problem(kind: LocalError, error: Exception) -> dict[str, Any]:
    return {"type": kind, "title": str(error), "status": HTTPStatus.SERVICE_UNAVAILABLE}
