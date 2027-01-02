"""The account window: sign in, publish the selected presets, sign out."""

from collections.abc import Callable, Mapping
from typing import Any

from .bundle import BundleStore
from .flow import Call, Flow, OpenWindow
from .selection import Selection
from .session import SessionStore


class AccountFlow(Flow):
    page = "/orca/account"

    def __init__(
        self,
        sessions: SessionStore,
        bundles: BundleStore,
        open_window: OpenWindow,
        read_selection: Callable[[], Selection],
    ):
        super().__init__(sessions, bundles, open_window)
        self._read_selection = read_selection

    def ui_calls(self) -> Mapping[str, Call]:
        return {"selection": self._selection}

    def _selection(self, args: dict[str, Any]) -> Selection:
        return self._read_selection()
