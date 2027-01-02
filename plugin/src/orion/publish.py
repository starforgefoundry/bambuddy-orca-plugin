"""Makes a hosted preset from a preset that the staff member saved in OrcaSlicer."""

import json
from pathlib import Path
from typing import Any, NotRequired, TypedDict, cast

from .contract import PresetKind, PublishPreset

NOT_SETTINGS = frozenset(
    {
        "type",
        "name",
        "from",
        "instantiation",
        "inherits",
        "version",
        "setting_id",
        "user_id",
        "base_id",
        "updated_time",
        "is_custom_defined",
        "printer_settings_id",
        "print_settings_id",
        "filament_settings_id",
        "printer_agent",
        "print_host",
        "bbl_use_printhost",
    }
)


class SelectedPreset(TypedDict):
    kind: PresetKind
    name: str
    saved: bool
    file: str


class Selection(TypedDict):
    printer_model: NotRequired[str]
    presets: list[SelectedPreset]


def selected_preset(kind: PresetKind, preset: Any) -> SelectedPreset:
    """`saved` is false for a system preset, a hosted preset and a preset with unsaved changes."""
    saved = preset.is_user() and not preset.is_from_bundle() and not preset.is_dirty
    return {"kind": kind, "name": preset.name, "saved": saved, "file": preset.file}


def publication(selected: SelectedPreset, printer_model: str, choice: dict[str, Any]) -> PublishPreset:
    """`choice` has the product and the brim confirmation of the staff member."""
    content = json.loads(Path(selected["file"]).read_text(encoding="utf-8"))
    preset: PublishPreset = {
        "kind": selected["kind"],
        "printer_model": printer_model,
        "inherits": content["inherits"],
        "settings": {key: value for key, value in content.items() if key not in NOT_SETTINGS},
    }
    return cast(PublishPreset, {**preset, **choice})
