"""Keeps the local preset bundle of OrcaSlicer equal to the hosted presets."""

import json
import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, NotRequired, TypedDict

from .client import NetworkPermissionError, OrionClient, OrionError, OrionUnavailable
from .contract import Bundle, Preset, Product
from .paths import user_dirs

BUNDLE_ID = "orionfarm"
AGENT_ID = "orion"
MACHINE_KIND = "machine"
BUNDLE_VERSION = "2.5.0.0"
LOCAL_BUNDLES_DIR_NAME = "_local"
METADATA_FILE_NAME = "bundle_metadata.json"
START_DELAYS_SECONDS = (1, 2, 4, 8, 16, 32)

Reload = Callable[[str], None]


class UnknownBundle(Exception):
    def __init__(self) -> None:
        super().__init__("Update the Orion plugin.")


class BundleState(TypedDict):
    etag: NotRequired[str]
    products: list[Product]


class BundleStore:
    def __init__(self, data_dir: Path, state_path: Path, print_host: str, reload: Reload):
        self._data_dir = data_dir
        self._state_path = state_path
        self._print_host = print_host
        self._reload = reload

    @property
    def products(self) -> list[Product]:
        return self._state()["products"]

    def sync(self, client: OrionClient) -> None:
        directories = [path / LOCAL_BUNDLES_DIR_NAME / BUNDLE_ID for path in user_dirs(self._data_dir)]
        complete = all(directory.is_dir() for directory in directories)
        fetched = client.bundle(self._state().get("etag") if complete else None)
        if fetched is None:
            return
        if fetched.bundle["bundle_id"] != BUNDLE_ID:
            raise UnknownBundle()
        for directory in directories:
            self._write(directory, fetched.bundle)
        products = fetched.bundle["products"]
        # The ETag is stored only after the reload, so that a refused reload is done again at the next sync.
        self._save_state({"products": products})
        self._reload(BUNDLE_ID)
        self._save_state({"etag": fetched.etag, "products": products})

    def sync_when_ready(self, client: OrionClient) -> None:
        """At the start of OrcaSlicer, a reload is refused until the main window is there."""
        for delay in START_DELAYS_SECONDS:
            time.sleep(delay)
            try:
                return self.sync(client)
            except RuntimeError:
                continue
            except (NetworkPermissionError, OrionError, OrionUnavailable):
                return

    def _write(self, directory: Path, bundle: Bundle) -> None:
        metadata = {"id": BUNDLE_ID, "name": bundle["name"], "version": BUNDLE_VERSION}
        files = {directory / METADATA_FILE_NAME: metadata}
        for preset in bundle["presets"]:
            files[directory / preset["kind"] / f"{preset['name']}.json"] = self._content(preset)
        for path, content in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            _replace(path, content)
        for path in directory.glob("*/*.json"):
            if path not in files:
                path.unlink()

    def _content(self, preset: Preset) -> dict[str, Any]:
        if preset["kind"] != MACHINE_KIND:
            return preset["content"]
        return {
            **preset["content"],
            "printer_agent": AGENT_ID,
            "print_host": self._print_host,
            "bbl_use_printhost": "0",
        }

    def _state(self) -> BundleState:
        try:
            return json.loads(self._state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"products": []}

    def _save_state(self, state: BundleState) -> None:
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        _replace(self._state_path, state)


def _replace(path: Path, content: Any) -> None:
    """OrcaSlicer can read the folder at the same time, so a file is never there in part."""
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(draft, path)
