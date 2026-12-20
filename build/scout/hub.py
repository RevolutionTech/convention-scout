import json
import shutil
from pathlib import Path

from .config import ConfigError, list_convention_ids, load_convention

HUB_PAGE = Path(__file__).resolve().parents[2] / "app" / "hub.html"


def build_hub(data_dir, dist_dir):
    """Write dist/hub: the hub page and conventions.json, one entry per convention folder."""
    entries = []
    for convention_id in list_convention_ids(data_dir):
        _, config = load_convention(data_dir, convention_id)
        built = dist_dir / convention_id / "data.json"
        built_payload = json.loads(built.read_text()) if built.exists() else None
        entries.append({
            "id": convention_id,
            "title": config["title"],
            "subtitle": config.get("subtitle", ""),
            "dates": config.get("dates", ""),
            "place": config.get("place", ""),
            "url": config.get("artifactUrl") or f"../{convention_id}/index.html",
            "gameCount": built_payload and len(built_payload["games"]),
            "updatedAt": built_payload and built_payload["generatedAt"],
        })
    hub_dir = dist_dir / "hub"
    shutil.rmtree(hub_dir, ignore_errors=True)
    hub_dir.mkdir(parents=True)
    shutil.copyfile(HUB_PAGE, hub_dir / "index.html")
    (hub_dir / "conventions.json").write_text(json.dumps({"conventions": entries}, ensure_ascii=False, indent=1))
    return entries
