import json
from importlib.resources import files
from typing import Any

BOOT_PLACEHOLDER = "__ORION_BOOT__"


def render_page(boot: dict[str, Any]) -> str:
    template = files(__package__).joinpath("web/index.html").read_text(encoding="utf-8")
    # The boot JSON sits inside a <script> element, so "</" must not appear verbatim.
    return template.replace(BOOT_PLACEHOLDER, json.dumps(boot).replace("</", "<\\/"), 1)
