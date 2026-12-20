import json

from ..text import split_people


def load_showcase_list(path):
    """Read the hand-kept list of games in a showcase: {"games": [{name, bggId, people}]}."""
    return json.loads(path.read_text())["games"] if path.exists() else []


def add_showcase_games(showcase, entries, booth_texts, preview_items, selected, notes, load_thing):
    """Mark showcase games in the preview, and add the ones the preview does not have."""
    for entry in entries:
        object_id = str(entry["bggId"])
        matches = [i for i in preview_items if i["objectid"] == object_id]
        matches = matches or [i for i in selected if i["objectid"] == object_id]
        own_id = f"{showcase['idPrefix']}-{object_id}"
        if matches:
            item = next((i for i in matches if i in selected), matches[0])
            if item not in selected:
                selected.append(item)
                notes[item["itemid"]] = {"itemid": item["itemid"], "priority": None, "notes": ""}
        else:
            thing = load_thing(object_id)["item"]
            item = {"itemid": own_id, "objectid": object_id, "geekitem": {"item": thing}, "location": "",
                    "publisher_names": [], "thumbnail": {"src": (thing.get("images") or {}).get("previewthumb")},
                    "inPreview": False}
            selected.append(item)
            notes[item["itemid"]] = {"itemid": item["itemid"], "priority": None, "notes": ""}
        known = split_people(notes[item["itemid"]]["notes"])
        notes[item["itemid"]]["notes"] = "/".join(known + [p for p in entry["people"] if p not in known])
        if showcase["id"] not in item.setdefault("showcases", []):
            item["showcases"].append(showcase["id"])
        item["extraLocations"] = list(dict.fromkeys(item.get("extraLocations", []) + booth_texts.get(object_id, [])))
        # A game seen in a showcase before the preview listed it keeps its Seen marks.
        item.setdefault("extraIds", []).append(own_id)
