import os
from urllib.parse import urlsplit

import orca

from .bundle import BundleStore
from .paths import data_dir, sliced_files_dir
from .session import SessionStore

ORION_URL = os.environ.get("ORION_URL", "https://orion.starforgefoundry.com").rstrip("/")
QUEUE_URL = f"{ORION_URL}/staff/print_requests/queue"
DATA_DIR = data_dir(__file__)
PLUGIN_DIR = DATA_DIR / "orion"
SLICED_FILES_DIR = sliced_files_dir(uid=os.getuid() if hasattr(os, "getuid") else None)
SESSIONS = SessionStore(PLUGIN_DIR / "session.json", ORION_URL)
BUNDLES = BundleStore(
    DATA_DIR,
    PLUGIN_DIR / "bundle.json",
    urlsplit(ORION_URL).netloc,
    lambda bundle_id: orca.host.preset.bundles.reload_local(bundle_id),
)
