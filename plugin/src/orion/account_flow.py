"""The account window: sign in, publish the selected presets, sign out."""

from collections.abc import Callable, Mapping
from typing import Any

from .bundle import BundleStore
from .client import OrionError
from .contract import PublishResult
from .flow import Call, Flow, OpenWindow
from .publish import Selection, publication
from .session import SessionStore

UNAUTHORIZED = "unauthorized"


class AccountFlow(Flow):
    def __init__(
        self,
        sessions: SessionStore,
        bundles: BundleStore,
        open_window: OpenWindow,
        read_selection: Callable[[], Selection],
    ):
        super().__init__(sessions, bundles, open_window)
        self._read_selection = read_selection
        self._selection: Selection = {"presets": []}

    def boot(self) -> dict[str, Any]:
        return {"view": "account", **super().boot()}

    def worker_calls(self) -> Mapping[str, Call]:
        return {**super().worker_calls(), "signOut": self._sign_out, "publish": self._publish}

    def ui_calls(self) -> Mapping[str, Call]:
        return {"selection": self._read}

    def _read(self, args: dict[str, Any]) -> Selection:
        self._selection = self._read_selection()
        return self._selection

    def _publish(self, args: dict[str, Any]) -> PublishResult:
        preset = next(
            p for p in self._selection["presets"] if p["kind"] == args["kind"] and p["name"] == args["name"]
        )
        choice = {key: args[key] for key in ("product_id", "confirm_brim") if key in args}
        return self._sessions.client().publish(publication(preset, self._selection.get("printer_model", ""), choice))

    def _sign_out(self, args: dict[str, Any]) -> None:
        try:
            self._sessions.client().revoke_token()
        except OrionError as error:
            if error.problem["type"] != UNAUTHORIZED:
                raise
        self._sessions.clear()
