import subprocess
from pathlib import Path

RENDER_SCRIPT = Path(__file__).resolve().parents[1] / "render_page.swift"
JPEG_QUALITY = "72"


def source_path(convention_dir, map_config):
    return convention_dir / map_config["source"]["file"]


def render_map_jpeg(convention_dir, map_config, cache_dir, target):
    """Write the map as a JPEG at target. A PDF page goes through a cached PNG, because rendering is slow."""
    source = source_path(convention_dir, map_config)
    if not source.is_file():
        raise FileNotFoundError(f"Map '{map_config['id']}': source file {source} does not exist")
    if source.suffix.lower() == ".pdf":
        png = cache_dir / "maps" / f"{map_config['id']}.png"
        png.parent.mkdir(parents=True, exist_ok=True)
        if not png.exists() or png.stat().st_mtime < source.stat().st_mtime:
            scale = str(map_config["source"].get("scale", 2.6))
            subprocess.run(["swift", str(RENDER_SCRIPT), str(source), str(map_config["source"].get("page", 1)), scale, str(png)], check=True)
        source = png
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", JPEG_QUALITY, str(source), "--out", str(target)],
                   check=True, capture_output=True)
