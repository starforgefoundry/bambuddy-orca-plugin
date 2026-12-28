from pathlib import Path

import pytest

from orion.paths import data_dir, sliced_files_dir


def test_data_dir_from_installed_plugin():
    assert data_dir("/data/OrcaSlicer/orca_plugins/orion.whl/x.whl/orion/__init__.py") == Path("/data/OrcaSlicer")


@pytest.mark.parametrize(
    ("env", "uid", "expected"),
    [
        ({"TMPDIR": "/var/folders/x/T", "TMP": "/other"}, 501, "/var/folders/x/T/orcaslicer_501/orcaslicer_model"),
        ({"TEMP": "C:/Users/a/Temp"}, None, "C:/Users/a/Temp/orcaslicer_model"),
        ({}, 1000, "/tmp/orcaslicer_1000/orcaslicer_model"),
    ],
)
def test_sliced_files_dir_matches_orcaslicer_temp_layout(env, uid, expected):
    assert sliced_files_dir(env, uid) == Path(expected)
