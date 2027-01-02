import json

from orca_stub import Preset
from windows import FakeWindow

from orion.account_flow import AccountFlow
from orion.selection import selected_preset


def test_only_a_saved_preset_has_its_content(sessions, bundles, tmp_path):
    file = tmp_path / "Draft.json"
    file.write_text(json.dumps({"inherits": "0.20mm Standard @BBL X1C", "wall_loops": "3"}))
    presets = [
        selected_preset("process", Preset("Draft", file=str(file), **state))
        for state in ({}, {"is_dirty": True}, {"from_bundle": True}, {"is_system": True})
    ]
    window = AccountFlow(sessions, bundles, FakeWindow, lambda: {"printer_model": "P1S", "presets": presets}).open()
    saved = {"kind": "process", "name": "Draft", "content": {"inherits": "0.20mm Standard @BBL X1C", "wall_loops": "3"}}
    not_saved = {"kind": "process", "name": "Draft"}
    assert window.call("selection")["result"] == {"printer_model": "P1S", "presets": [saved, *[not_saved] * 3]}
