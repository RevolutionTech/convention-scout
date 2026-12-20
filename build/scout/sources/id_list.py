import json


def load_id_list(path):
    """Read a file of BGG ids: {"bggIds": [...], "savedAt": optional text}."""
    if not path.exists():
        return {"bggIds": [], "savedAt": None}
    saved = json.loads(path.read_text())
    return {"bggIds": saved["bggIds"], "savedAt": saved.get("savedAt")}
