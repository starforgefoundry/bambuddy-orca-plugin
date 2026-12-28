"""Reads the names and the pictures of the sliced plates from a .gcode.3mf, to show them before the upload ends."""

import base64
import re
import zipfile
from pathlib import Path
from typing import NotRequired, TypedDict
from xml.etree import ElementTree

MODEL_SETTINGS = "Metadata/model_settings.config"
PLATE_ID_KEY = "plater_id"
PLATE_NAME_KEY = "plater_name"
PLATE_GCODE = re.compile(r"^Metadata/plate_(\d+)\.gcode$")
PNG_DATA_URI = "data:image/png;base64,"


class LocalPlate(TypedDict):
    plate_index: int
    name: str
    picture: NotRequired[str]


def local_plates(path: Path) -> list[LocalPlate]:
    try:
        with zipfile.ZipFile(path) as archive:
            names = _plate_names(archive)
            indexes = sorted(int(match[1]) for name in archive.namelist() if (match := PLATE_GCODE.match(name)))
            return [_local_plate(archive, index, names.get(index) or f"Plate {index}") for index in indexes]
    except (OSError, zipfile.BadZipFile):
        return []


def _local_plate(archive: zipfile.ZipFile, index: int, name: str) -> LocalPlate:
    plate: LocalPlate = {"plate_index": index, "name": name}
    for picture in (f"Metadata/plate_{index}_small.png", f"Metadata/plate_{index}.png"):
        if picture in archive.namelist():
            plate["picture"] = PNG_DATA_URI + base64.b64encode(archive.read(picture)).decode()
            break
    return plate


def _plate_names(archive: zipfile.ZipFile) -> dict[int, str]:
    try:
        root = ElementTree.fromstring(archive.read(MODEL_SETTINGS))
    except (KeyError, ElementTree.ParseError):
        return {}
    names: dict[int, str] = {}
    for plate in root.iter("plate"):
        meta = {m.get("key"): m.get("value") or "" for m in plate.findall("metadata")}
        if meta.get(PLATE_ID_KEY, "").isdigit():
            names[int(meta[PLATE_ID_KEY])] = meta.get(PLATE_NAME_KEY, "")
    return names
