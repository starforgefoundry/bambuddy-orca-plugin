"""Locates OrcaSlicer's data directories."""

import os
import sys
from collections.abc import Mapping
from pathlib import Path

PLUGINS_DIR_NAME = "orca_plugins"
APP_DIR_NAME = "OrcaSlicer"
USER_DIR_NAME = "user"
DEFAULT_USER_FOLDER = "default"
# In wxFileName::GetTempDir's order; not tempfile.gettempdir(), which writes a probe file OrcaSlicer would ask about.
TEMP_DIR_ENV_VARS = ("TMPDIR", "TMP", "TEMP", "TEMPDIR")
FALLBACK_TEMP_DIR = "/tmp"
SLICED_MODELS_DIR_NAME = "orcaslicer_model"


def data_dir(module_file: str) -> Path:
    for parent in Path(module_file).parents:
        if parent.name == PLUGINS_DIR_NAME:
            return parent.parent
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_DIR_NAME
    if sys.platform == "win32":
        return Path(os.environ["APPDATA"]) / APP_DIR_NAME
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / APP_DIR_NAME


def sliced_files_dir(env: Mapping[str, str] = os.environ, uid: int | None = None) -> Path:
    """Where OrcaSlicer keeps the sliced project it hands the printer agent; a new subfolder every session."""
    temp_dir = Path(next((env[name] for name in TEMP_DIR_ENV_VARS if env.get(name)), FALLBACK_TEMP_DIR))
    user_temp_dir = temp_dir if uid is None else temp_dir / f"orcaslicer_{uid}"
    return user_temp_dir / SLICED_MODELS_DIR_NAME


def user_dirs(data_dir: Path) -> list[Path]:
    """OrcaSlicer reads the presets of user/<account id> when signed in, and those of user/default when not."""
    user_dir = data_dir / USER_DIR_NAME
    return sorted({user_dir / DEFAULT_USER_FOLDER, *(path for path in user_dir.glob("*") if path.is_dir())})
