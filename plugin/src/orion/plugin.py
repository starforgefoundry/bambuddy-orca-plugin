import threading
from collections.abc import Callable
from typing import Any

import orca

from .account_flow import AccountFlow
from .agent import OrionAgent
from .models import MODELS
from .publish import Selection, selected_preset
from .runtime import BUNDLES, ORION_URL, SESSIONS, SLICED_FILES_DIR
from .web import render_page

ACCOUNT_WINDOW_SIZE = (560, 760)


def read_selection() -> Selection:
    bundle = orca.host.preset_bundle()
    printer = bundle.current_printer_preset()
    filaments = {preset.name: preset for preset in bundle.current_filament_presets()}
    selection: Selection = {
        "presets": [
            selected_preset("machine", printer),
            selected_preset("process", bundle.current_process_preset()),
            *(selected_preset("filament", preset) for preset in filaments.values()),
        ]
    }
    model = MODELS.get(printer.config_value("printer_model") or "")
    if model:
        selection["printer_model"] = model.short_name
    return selection


def open_account_window(boot: dict[str, Any], on_message: Callable[[Any], None], on_close: Callable[[], None]) -> Any:
    width, height = ACCOUNT_WINDOW_SIZE
    return orca.host.ui.create_window(
        html=render_page(boot), title="Orion", width=width, height=height, on_message=on_message, on_close=on_close
    )


class AccountCapability(orca.script.ScriptPluginCapabilityBase):
    def get_name(self) -> str:
        return "Orion account"

    def execute(self) -> Any:
        AccountFlow(SESSIONS, BUNDLES, open_account_window, read_selection).open()
        return orca.ExecutionResult.success("Orion opened.")


def sync_at_start() -> None:
    if SESSIONS.identity():
        BUNDLES.sync_when_ready(SESSIONS.client())


@orca.plugin
class OrionPlugin(orca.base):
    def register_capabilities(self) -> None:
        # Asked once at load and saved, so a send never stops on a prompt. Already-saved grants aren't asked again.
        orca.request_permissions(fs_read=[str(SLICED_FILES_DIR / "*")], network=[ORION_URL], threading=True)
        orca.register_capability(OrionAgent)
        orca.register_capability(AccountCapability)
        threading.Thread(target=sync_at_start, daemon=True).start()
