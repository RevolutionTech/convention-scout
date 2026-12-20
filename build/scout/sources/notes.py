import json


def load_notes(path):
    """Return {preview item id: {itemid, priority, notes}} from the file exported from the BGG preview."""
    if path is None or not path.exists():
        return {}
    return {note["itemid"]: note for note in json.loads(path.read_text())["items"]}


def load_overrides(path):
    return json.loads(path.read_text()) if path is not None and path.exists() else {}
