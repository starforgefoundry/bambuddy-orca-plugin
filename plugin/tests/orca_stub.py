"""A stand-in for OrcaSlicer's embedded `orca` module, enough to import and drive the plugin."""

import sys
import types


class PrinterAgentBase:
    pass


class ScriptPluginCapabilityBase:
    pass


class AgentInfo:
    def __init__(self, id, name, version, description):
        self.id, self.name, self.version, self.description = id, name, version, description


class ExecutionResult:
    @staticmethod
    def success(message=""):
        return ("success", message)


class Preset:
    def __init__(self, name, values=None, file="", is_system=False, is_dirty=False, from_bundle=False):
        self.name, self._values, self.file = name, values or {}, file
        self.is_system, self.is_dirty, self._from_bundle = is_system, is_dirty, from_bundle

    def config_value(self, key):
        return self._values.get(key)

    def is_user(self):
        return not self.is_system

    def is_from_bundle(self):
        return self._from_bundle


class Bundle:
    def __init__(self, printer, process, filaments):
        self.printer, self.process, self.filaments_in_use = printer, process, filaments

    def current_printer_preset(self):
        return self.printer

    def current_process_preset(self):
        return self.process

    def current_filament_presets(self):
        return self.filaments_in_use


class Ui:
    WINDOW_MODAL = 1
    NotificationLevel = types.SimpleNamespace(RegularNotificationLevel="regular")

    def __init__(self):
        self.windows = []
        self.notifications = []

    def push_notification(self, level, text, hyper_text="", on_click=None):
        self.notifications.append((text, hyper_text, on_click))

    def create_window(self, **kwargs):
        self.windows.append(kwargs)
        return types.SimpleNamespace(post=lambda data: None, close=lambda: None, is_open=lambda: False)


def install(bundle):
    orca = types.ModuleType("orca")
    printer_agent = types.ModuleType("orca.printer_agent")
    printer_agent.PrinterAgentBase = PrinterAgentBase
    printer_agent.AgentInfo = AgentInfo
    printer_agent.DialogMode = types.SimpleNamespace(Takeover="takeover")
    orca.printer_agent = printer_agent
    orca.script = types.SimpleNamespace(ScriptPluginCapabilityBase=ScriptPluginCapabilityBase)
    orca.ExecutionResult = ExecutionResult
    orca.base = object
    orca.plugin = lambda cls: cls
    orca.registered = []
    orca.register_capability = orca.registered.append
    orca.permission_requests = []
    orca.request_permissions = lambda **kwargs: orca.permission_requests.append(kwargs)
    orca.host = types.SimpleNamespace(preset_bundle=lambda: bundle, ui=Ui())
    sys.modules["orca"] = orca
    sys.modules["orca.printer_agent"] = printer_agent
    return orca
