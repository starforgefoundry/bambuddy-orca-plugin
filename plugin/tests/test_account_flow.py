import json

from orca_stub import Preset
from windows import FakeWindow

from orion.account_flow import AccountFlow
from orion.selection import selected_preset


def test_only_a_saved_preset_has_its_content(sessions, bundles, tmp_path):
    file = tmp_path / "Draft.json"
    file.write_text(json.dumps({"inherits": "Bambu Lab P1S 0.4 nozzle", "machine_start_gcode": "G28"}))
    presets = [
        selected_preset("machine", Preset("Draft", file=str(file), **state))
        for state in ({}, {"is_dirty": True}, {"from_bundle": True}, {"is_system": True})
    ]
    window = AccountFlow(sessions, bundles, FakeWindow, lambda: {"printer_model": "P1S", "presets": presets}).open()
    saved = {"kind": "machine", "name": "Draft", "content": {"inherits": "Bambu Lab P1S 0.4 nozzle", "machine_start_gcode": "G28"}}
    not_saved = {"kind": "machine", "name": "Draft"}
    assert window.call("selection")["result"] == {"printer_model": "P1S", "presets": [saved, *[not_saved] * 3]}
