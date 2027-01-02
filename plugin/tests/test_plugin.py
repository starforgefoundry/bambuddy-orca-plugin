import importlib
import json
import sys
import types

import pytest
from orca_stub import Bundle, Preset, install

P1S = {"printer_model": "Bambu Lab P1S", "nozzle_diameter": "0.4", "nozzle_type": "stainless_steel"}
H2S = {"printer_model": "Bambu Lab H2S", "nozzle_diameter": "0.4", "nozzle_type": "hardened_steel"}

DRAFT = {"inherits": "Generic PLA @BBL P1P"}


@pytest.fixture
def orca(monkeypatch, tmp_path):
    """The plugin, loaded with a stand-in for OrcaSlicer."""
    installed = [name for name in sys.modules if name.split(".")[0] == "orion"]
    saved = {name: sys.modules.pop(name) for name in installed}
    monkeypatch.setenv("ORION_URL", "https://orion.example.org/")
    (tmp_path / "Draft.json").write_text(json.dumps(DRAFT))
    bundle = Bundle(
        Preset("Farm P1S 0.4", P1S, from_bundle=True),
        [
            Preset("Generic PLA", is_system=True),
            Preset("Draft", file=str(tmp_path / "Draft.json")),
            Preset("Soft", is_dirty=True),
            Preset("Soft", is_dirty=True),
        ],
    )
    orca = install(bundle)
    importlib.import_module("orion")
    yield orca
    for name in [name for name in sys.modules if name.split(".")[0] in ("orion", "orca")]:
        del sys.modules[name]
    sys.modules.update(saved)


@pytest.fixture
def agent(orca):
    from orion.agent import OrionAgent

    agent = OrionAgent()
    agent.events = []
    agent.set_on_local_connect_fn(lambda *args: agent.events.append(args))
    agent.set_on_local_message_fn(lambda dev_id, message: agent.events.append(json.loads(message)))
    assert agent.connect_printer(types.SimpleNamespace(dev_id="orion.example.org")) == 0
    yield agent
    agent.disconnect_printer()


def test_load_registers_and_asks_all_permissions_one_time(orca):
    from orion import OrionPlugin
    from orion.runtime import SLICED_FILES_DIR

    OrionPlugin().register_capabilities()
    assert [cls().get_name() for cls in orca.registered] == ["orion", "Orion account"]
    assert orca.permission_requests == [
        {"fs_read": [str(SLICED_FILES_DIR / "*")], "network": ["https://orion.example.org"], "threading": True}
    ]


def test_orion_looks_like_an_idle_printer_of_the_selected_model(orca, agent):
    assert agent.events == [(0, "orion.example.org", "0")]
    agent.send_message_to_printer("orion.example.org", '{"info":{"command":"get_version","sequence_id":"1"}}', 0, 0)
    assert agent.events[-1]["info"]["module"][0]["sw_ver"] >= "01.01.01.00"
    agent.send_message_to_printer("orion.example.org", '{"pushing":{"command":"pushall"}}', 0, 0)
    assert agent.events[-1]["print"]["printer_type"] == "C12"
    orca.host.preset_bundle().printer = Preset("Farm H2S 0.4", H2S, from_bundle=True)
    agent.send_message_to_printer("orion.example.org", '{"pushing":{"command":"pushall"}}', 0, 0)
    assert agent.events[-1]["print"]["printer_type"] == "O1S"
    assert "home_flag" not in agent.events[-1]["print"]


def test_verify_job_sends_nothing(orca, agent):
    job = types.SimpleNamespace(project_name="verify_job")
    assert agent.start_send_gcode_to_sdcard(job, None, None, None) == 0
    assert orca.host.ui.windows == []


def test_the_send_dialogs_of_orcaslicer_are_replaced(agent):
    assert (agent.print_dialog_mode(), agent.send_dialog_mode()) == ("takeover", "takeover")


def test_a_send_reports_only_the_upload_stage_and_shows_a_toast(orca, agent, monkeypatch):
    from orion import agent as agent_module

    class SentFlow:
        notice = agent_module.Notice("Sent to Orion: Arm left × 3", "Open Orion", "https://orion.example.org/queue")

        def __init__(self, sessions, bundles, open_window, job):
            assert job.project_name == "Rover arm"

        def run(self, is_canceled, on_progress):
            on_progress(100)
            return 0

    opened, stages = [], []
    monkeypatch.setattr(agent_module, "SendFlow", SentFlow)
    monkeypatch.setattr(agent_module.webbrowser, "open", opened.append)
    job = types.SimpleNamespace(project_name="Rover arm", filename="plate.gcode.3mf")
    assert agent.start_local_print(job, lambda stage, percent, text: stages.append(stage), lambda: False) == 0
    assert stages == [agent_module.STAGE_UPLOAD]
    [(text, link, on_click)] = orca.host.ui.notifications
    assert (text, link) == ("Sent to Orion: Arm left × 3", "Open Orion")
    assert on_click() is True
    assert opened == ["https://orion.example.org/queue"]


def test_the_account_window_reads_the_selected_presets(orca):
    from orion.plugin import AccountCapability, read_selection

    assert AccountCapability().execute()[0] == "success"
    assert "https://orion.example.org/orca/account#" in orca.host.ui.windows[0]["html"]
    assert read_selection() == {
        "printer_model": "P1S",
        "presets": [
            {"kind": "machine", "name": "Farm P1S 0.4"},
            {"kind": "filament", "name": "Generic PLA"},
            {"kind": "filament", "name": "Draft", "content": DRAFT},
            {"kind": "filament", "name": "Soft"},
        ],
    }
