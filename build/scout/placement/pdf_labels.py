import json
import re
import subprocess
from pathlib import Path

from .spots import make_spot

FIND_SCRIPT = Path(__file__).resolve().parents[2] / "find.swift"


def find_label_anchors(pdf_path, page, labels, work_dir, map_id):
    """Locate printed labels on a PDF page. Return {label: (x, y)} as fractions of the page.

    A label can appear several times on a page; the biggest text is the booth marker."""
    if not labels:
        return {}
    work_dir.mkdir(parents=True, exist_ok=True)
    queries = work_dir / f"{map_id}-queries.txt"
    found = work_dir / f"{map_id}-anchors.json"
    queries.write_text("\n".join(sorted(labels)))
    subprocess.run(["swift", str(FIND_SCRIPT), str(pdf_path), str(page), str(queries), str(found)], check=True)
    anchors = {}
    for label, hits in json.loads(found.read_text()).items():
        if hits:
            x, y, _ = max(hits, key=lambda hit: hit[2])
            anchors[label] = (x, y)
    return anchors


class PdfLabelsPlacer:
    def __init__(self, map_config, anchors):
        self.map_id = map_config["id"]
        self.placement = map_config["placement"]
        self.anchors = anchors

    def build_spot(self, key):
        placement = self.placement
        anchor = self.anchors.get(key)
        split = placement.get("split")
        detail = None
        if anchor and split:
            detail = split["left"] if anchor[0] < split["x"] else split["right"]
        leading_digits = re.match(r"\d*", key).group()
        return make_spot(
            f"{placement['idPrefix']}-{key}", placement["group"], placement["label"].format(key=key), detail,
            self.map_id if anchor else None, anchor and anchor[0], anchor and anchor[1],
            [placement["rank"], int(leading_digits or 0)])
