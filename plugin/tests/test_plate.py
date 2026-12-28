import base64
import zipfile

from orion.plate import local_plates

MODEL_SETTINGS = (
    "<config>"
    '<plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value="Left"/></plate>'
    '<plate><metadata key="plater_id" value="3"/><metadata key="plater_name" value=""/></plate>'
    "</config>"
)


def make_3mf(path, entries):
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return path


def test_lists_the_sliced_plates_with_name_and_small_picture(tmp_path):
    file = make_3mf(
        tmp_path / "plate.gcode.3mf",
        {
            "Metadata/plate_3.gcode": "G1",
            "Metadata/plate_1.gcode": "G1",
            "Metadata/plate_1.gcode.md5": "x",
            "Metadata/plate_1.png": b"big",
            "Metadata/plate_1_small.png": b"small",
            "Metadata/plate_2.png": b"not sliced",
            "Metadata/model_settings.config": MODEL_SETTINGS,
        },
    )
    assert local_plates(file) == [
        {"plate_index": 1, "name": "Left", "picture": "data:image/png;base64," + base64.b64encode(b"small").decode()},
        {"plate_index": 3, "name": "Plate 3"},
    ]


def test_a_file_without_names_still_has_its_plates(tmp_path):
    file = make_3mf(tmp_path / "plate.gcode.3mf", {"Metadata/plate_1.gcode": "G1"})
    assert local_plates(file) == [{"plate_index": 1, "name": "Plate 1"}]


def test_an_unreadable_file_has_no_plates(tmp_path):
    file = tmp_path / "broken.gcode.3mf"
    file.write_bytes(b"not a zip")
    assert local_plates(file) == local_plates(tmp_path / "missing.gcode.3mf") == []
