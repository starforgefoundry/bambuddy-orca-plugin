"""The presets that are selected in OrcaSlicer."""

import json
from pathlib import Path
from typing import Any, NotRequired, TypedDict

from .contract import PresetKind


class SelectedPreset(TypedDict):
    kind: PresetKind
    name: str
    content: NotRequired[dict[str, Any]]


class Selection(TypedDict):
    printer_model: NotRequired[str]
    presets: list[SelectedPreset]


def selected_preset(kind: PresetKind, preset: Any) -> SelectedPreset:
    """A system preset, a hosted preset and a preset with unsaved changes have no `content`."""
    selected: SelectedPreset = {"kind": kind, "name": preset.name}
    if preset.is_user() and not preset.is_from_bundle() and not preset.is_dirty:
        selected["content"] = json.loads(Path(preset.file).read_text(encoding="utf-8"))
    return selected
