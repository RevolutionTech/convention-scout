import re

from .text import PEOPLE_SEPARATORS


def merge_duplicate_entries(items, notes, showcase_ids):
    """Publishers sometimes add a game to the preview twice; keep one entry with the people and locations of all."""
    by_object = {}
    for item in items:
        by_object.setdefault(item["objectid"], []).append(item)
    merged = []
    for entries in by_object.values():
        entries.sort(key=lambda i: (not (i.get("location") or "").strip(), -int(i["itemid"]) if i["itemid"].isdigit() else 0))
        keep = entries[0]
        if len(entries) > 1:
            people = []
            for entry in entries:
                people += [p for p in re.split(PEOPLE_SEPARATORS, notes[entry["itemid"]]["notes"]) if p.strip() and p.strip() not in people]
            notes[keep["itemid"]] = {**notes[keep["itemid"]], "notes": "/".join(p.strip() for p in people)}
            print(f"Merged duplicate preview entries {[e['itemid'] for e in entries]} into {keep['itemid']}")
        keep["mergedIds"] = [e["itemid"] for e in entries[1:]] + [x for e in entries for x in e.get("extraIds", []) if x != keep["itemid"]]
        keep["showcases"] = [s for s in showcase_ids if any(s in e.get("showcases", []) for e in entries)]
        extra_locations = list(keep.get("extraLocations", []))
        for entry in entries[1:]:
            extra_locations += [(entry.get("location") or "").strip()] + entry.get("extraLocations", [])
        keep["extraLocations"] = list(dict.fromkeys(text for text in extra_locations if text))
        merged.append(keep)
    return merged
