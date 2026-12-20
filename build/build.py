"""Build site/data.json, thumbnails and map images for the PAX Unplugged 2026 game guide.

Run from the pax-guide folder:  python3 -I build/build.py
Inputs:
  input/bgg-notes.json        your interest levels and notes (exported from the logged-in BGG preview)
  input/expo-index.txt        exhibitor index text from page 1 of the Expo Hall PDF
  input/exhibitors-extra.txt  exhibitors outside the Expo Hall, from the PAX exhibitor list
  input/overrides.json        optional manual locations: {"<bgg itemid>": "<location text>"}
  input/first-look.json       games shown in First Look, kept by hand: {"games": [{name, bggId, people}]}
  input/pax-library.json      BGG ids in the PAX Unplugged game library, saved from the where_to_play database
"""
import difflib
import html
import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
SITE = ROOT / "site"
PREVIEW_ID = 94
FIRST_LOOK_GEEKLIST_ID = 386835
USER_AGENT = "Mozilla/5.0 (Macintosh) pax-guide-builder"
INTEREST_LABELS = {1: "Must Have", 2: "Interested", 3: "Undecided"}

MAPS = {
    "expo": {"title": "Expo Hall", "pdf": "expo.pdf", "page": 2},
    "gaming": {"title": "Gaming Hall", "pdf": "gaming-hall.pdf", "page": 1},
    "rooms": {"title": "Meeting Rooms", "pdf": "convention-center.pdf", "page": 2},
}

# Gaming Hall blocks form a grid: the tens digit is the column, the units digit the row.
# Positions are fractions of the rendered Gaming Hall map page.
GAMING_COLUMN_X = {1: 288, 2: 444, 3: 578, 4: 743, 5: 885, 6: 1028, 7: 1175, 8: 1327, 9: 1485}
GAMING_ROW_Y = {0: 1305, 1: 1200, 2: 1103, 3: 995, 4: 850, 5: 735, 6: 608, 7: 455}
GAMING_SPECIAL = {26: (467, 608), 27: (467, 455), 80: (1477, 1300), 90: (1790, 1300), 93: (1370, 995)}
GAMING_SIZE = (2000, 1540)

# Rooms on the convention center map are labeled by exhibitor, not by number.
ROOM_POSITIONS = {
    "101": (1240, 315), "105": (1163, 532), "106": (1167, 648), "107": (1167, 648),
    "108B": (1062, 675), "109A": (968, 648), "109B": (896, 648), "110A": (956, 600),
    "110B": (943, 560), "111": (943, 532), "117": (560, 450), "118AB": (659, 530),
    "118C": (659, 560), "120B": (463, 500), "120C": (463, 563), "124": (560, 450),
    "201B": (1677, 940), "202AB": (1683, 1100), "203AB": (1460, 1118),
}
ROOM_GROUP_FALLBACK = {"1": (1050, 480), "2": (1570, 1000)}
ROOMS_SIZE = (2000, 1545)
AVAILABILITY_LABELS = {"forsale": "For Sale", "demo": "Demo", "preorder": "Preorder"}
# The maps have no plan of the upstairs First Look area; the pin marks the Gaming Hall sign at its stairs.
FIRST_LOOK_SPOT = {"id": "first-look", "group": "First Look", "label": "First Look", "detail": "Upstairs from the Gaming Hall",
                   "map": "gaming", "x": 0.048, "y": 0.47, "order": (4, 0)}
LIBRARY_SPOT = {"id": "library", "group": "Gaming Hall", "label": "Game Library", "detail": "Block 14",
                "map": "gaming", "x": GAMING_COLUMN_X[1] / GAMING_SIZE[0], "y": GAMING_ROW_Y[4] / GAMING_SIZE[1]}
NAMED_POINTS = {"broad street lobby": ("rooms", (207, 485), "Broad Street Lobby")}


def fetch_json(url, cache_file=None):
    if cache_file and cache_file.exists():
        return json.loads(cache_file.read_text())
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
    if cache_file:
        cache_file.write_bytes(body)
    time.sleep(0.2)
    return json.loads(body)


def fetch_preview_items():
    items, page = [], 1
    while True:
        batch = fetch_json(f"https://api.geekdo.com/api/previewitem?previewid={PREVIEW_ID}&pageid={page}&pagesize=50")
        publisher_names = batch.get("publisherMap") or {}
        for raw in batch["data"]:
            items.append({
                "itemid": raw["id"],
                "objectid": raw["item"]["id"],
                "geekitem": raw["geekitem"],
                "location": raw.get("location"),
                "publisher_names": [publisher_names[p] for p in raw.get("publisherids") or [] if p in publisher_names],
                "thumbnail": (raw.get("imageSets") or {}).get("previewthumb"),
                "status": AVAILABILITY_LABELS.get(raw.get("availabilityStatus"), raw.get("availabilityStatus")),
                "msrp": raw.get("msrp"),
                "showprice": raw.get("showprice"),
            })
        if page >= batch["pagination"]["totalPages"]:
            return items
        page += 1


def merge_duplicate_entries(items, notes):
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
                people += [p for p in re.split(r"[/,&+]", notes[entry["itemid"]]["notes"]) if p.strip() and p.strip() not in people]
            notes[keep["itemid"]] = {**notes[keep["itemid"]], "notes": "/".join(p.strip() for p in people)}
            print(f"Merged duplicate preview entries {[e['itemid'] for e in entries]} into {keep['itemid']}")
        keep["mergedIds"] = [e["itemid"] for e in entries[1:]] + [x for e in entries for x in e.get("extraIds", []) if x != keep["itemid"]]
        keep["firstLook"] = any(e.get("firstLook") for e in entries)
        extra_locations = list(keep.get("extraLocations", []))
        for entry in entries[1:]:
            extra_locations += [(entry.get("location") or "").strip()] + entry.get("extraLocations", [])
        keep["extraLocations"] = list(dict.fromkeys(text for text in extra_locations if text))
        merged.append(keep)
    return merged


def locate(location_text, exhibitor, exhibitors):
    """Return the spot keys for one location text, and the exhibitor that hosts the game."""
    spot_keys = parse_location_text(location_text)
    if not spot_keys:
        # Text such as "Asmodee booth" or "Allplay Partner Store" names a host exhibitor instead of a booth.
        first_word = location_text.split(" ")[0] if location_text else ""
        is_event_area = re.search(r"night market|showcase|pavilion|demo area|lounge", location_text, re.I)
        host = None if not location_text or is_event_area else find_exhibitor(
            [location_text] + ([first_word] if len(first_word) >= 5 else []), exhibitors)
        if host:
            exhibitor = host
        elif location_text:
            spot_keys.append(("area", location_text))
        if exhibitor:
            # Exhibitors with an Expo Hall booth sell there; their Gaming Hall or room spots are demos and events.
            exhibitor_spots = parse_location_text(exhibitors[exhibitor])
            spot_keys += [k for k in exhibitor_spots if k[0] == "expo"] or exhibitor_spots
    return spot_keys, exhibitor


def fetch_first_look_booths():
    """Map BGG ids to "Booth …" texts from the First Look showcase geeklist ("Available at X, Booth GH-63A")."""
    booths, page = {}, 1
    while True:
        batch = fetch_json(f"https://api.geekdo.com/api/listitem?listid={FIRST_LOOK_GEEKLIST_ID}&page={page}")
        for list_item in batch["data"]:
            texts = [f"Booth {m.group(1)}" for m in re.finditer(r"\bBooth\s+#?((?:GH-?)?\d{2,4}[A-Z]?)\b", list_item.get("body") or "", re.I)]
            if texts:
                booths.setdefault(str(list_item["item"]["id"]), []).extend(texts)
        if page * batch["pagination"]["perPage"] >= batch["pagination"]["total"]:
            return booths
        page += 1


def add_first_look(first_look, preview_items, selected, notes):
    """Mark First Look games in the preview, and add the ones the preview does not have."""
    showcase_booths = fetch_first_look_booths()
    for entry in first_look:
        object_id = str(entry["bggId"])
        matches = [i for i in preview_items if i["objectid"] == object_id]
        if matches:
            item = next((i for i in matches if i in selected), matches[0])
            if item not in selected:
                selected.append(item)
                notes[item["itemid"]] = {"itemid": item["itemid"], "priority": None, "notes": ""}
        else:
            thing = fetch_json(f"https://api.geekdo.com/api/geekitems?objecttype=thing&objectid={object_id}",
                               CACHE / "bgg" / f"thing_{object_id}.json")["item"]
            item = {"itemid": f"fl-{object_id}", "objectid": object_id, "geekitem": {"item": thing}, "location": "",
                    "publisher_names": [], "thumbnail": {"src": (thing.get("images") or {}).get("previewthumb")},
                    "inPreview": False}
            selected.append(item)
            notes[item["itemid"]] = {"itemid": item["itemid"], "priority": None, "notes": ""}
        known = [p.strip() for p in re.split(r"[/,&+]", notes[item["itemid"]]["notes"]) if p.strip()]
        notes[item["itemid"]]["notes"] = "/".join(known + [p for p in entry["people"] if p not in known])
        item["firstLook"] = True
        item["extraLocations"] = list(dict.fromkeys(item.get("extraLocations", []) + showcase_booths.get(object_id, [])))
        # A game seen at First Look before the preview listed it keeps its Seen marks.
        item.setdefault("extraIds", []).append(f"fl-{object_id}")


def html_to_text(markup):
    text = re.sub(r"<br\s*/?>|</p>|</li>", "\n", markup or "", flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    paragraphs = [re.sub(r"[ \t]+", " ", p).strip() for p in text.split("\n")]
    return "\n\n".join(p for p in paragraphs if p)


def normalize_company(name):
    name = re.sub(r"\(.*?\)", "", name.lower())
    name = re.sub(r"\b(llc|inc|ltd|corp|co|sp\. z o\.o\.|the|games?|gaming|publishing|studios?|entertainment|press|usa)\b", "", name)
    return re.sub(r"[^a-z0-9]", "", name)


def load_exhibitors():
    exhibitors = {}
    for line in (ROOT / "input" / "expo-index.txt").read_text().splitlines():
        match = re.match(r"^(.+?)\s+(\d{4}(?:, \d{4})*)\s*$", line.strip())
        if match:
            exhibitors[match.group(1)] = match.group(2)
    for line in (ROOT / "input" / "exhibitors-extra.txt").read_text().splitlines():
        if "|" in line:
            name, where = line.split("|", 1)
            exhibitors[name.strip()] = where.strip()
    return exhibitors


def parse_location_text(text):
    """Turn free-text location into spot keys: ("expo", "2626"), ("gaming", "43C"), ("room", "108B"), ("area", label)."""
    spots, remaining = [], text or ""
    for match in re.finditer(r"\bGH-?\s*(\d{2})([A-Z]?)\b|\bBlock\s+(\d{2})\b", remaining, re.I):
        spots.append(("gaming", (match.group(1) or match.group(3)) + (match.group(2) or "").upper()))
    for match in re.finditer(r"\bRooms?\s+(\d{3}[A-Z]{0,2})(?:\s*(?:&|and)\s*(\d{3}[A-Z]{0,2}))?", remaining, re.I):
        spots += [("room", r.upper()) for r in match.groups() if r]
    for match in re.finditer(r"(?<![\d-])U?(\d{4})\b", remaining):
        spots.append(("expo", match.group(1)))
    if re.search(r"pax rising", remaining, re.I):
        spots.append(("expo", "2933"))
    for key, (_, _, label) in NAMED_POINTS.items():
        if key in remaining.lower():
            spots.append(("named", key))
    if re.search(r"gaming hall demo", remaining, re.I) and not any(s[0] == "gaming" for s in spots):
        spots.append(("gaming", "73"))
    return spots


def find_exhibitor(names, exhibitors):
    index = {normalize_company(n): n for n in exhibitors}
    for name in names:
        key = normalize_company(name)
        if not key:
            continue
        if key in index:
            return index[key]
        close = difflib.get_close_matches(key, index.keys(), 1, 0.85)
        if close:
            return index[close[0]]
        prefixed = [k for k in index if len(key) >= 4 and (k.startswith(key) or key.startswith(k)) and len(k) >= 4]
        if len(prefixed) == 1:
            return index[prefixed[0]]
    return None


def locate_expo_booths(booths):
    queries = CACHE / "expo-queries.txt"
    queries.write_text("\n".join(sorted(booths)))
    out = CACHE / "expo-anchors.json"
    subprocess.run(["swift", str(ROOT / "build" / "find.swift"), str(CACHE / "maps" / "expo.pdf"), "2", str(queries), str(out)], check=True)
    anchors = {}
    for booth, hits in json.loads(out.read_text()).items():
        if hits:
            x, y, _ = max(hits, key=lambda h: h[2])
            anchors[booth] = (x, y)
    return anchors


def build_spot(kind, key, expo_anchors):
    if kind == "first-look":
        return dict(FIRST_LOOK_SPOT)
    if kind == "expo":
        anchor = expo_anchors.get(key)
        hall = None if not anchor else ("Hall B" if anchor[0] < 0.488 else "Hall A")
        return {"id": f"expo-{key}", "group": "Expo Hall", "label": f"Booth {key}", "detail": hall,
                "map": "expo" if anchor else None, "x": anchor and anchor[0], "y": anchor and anchor[1],
                "order": (0, int(key))}
    if kind == "gaming":
        block = int(key[:2])
        if block in GAMING_SPECIAL:
            px, py = GAMING_SPECIAL[block]
        else:
            px, py = GAMING_COLUMN_X.get(block // 10), GAMING_ROW_Y.get(block % 10)
        placed = px is not None and py is not None
        return {"id": f"gaming-{key}", "group": "Gaming Hall", "label": f"GH-{key}", "detail": f"Block {block}",
                "map": "gaming" if placed else None, "x": placed and px / GAMING_SIZE[0], "y": placed and py / GAMING_SIZE[1],
                "order": (1, block)}
    if kind == "room":
        px, py = ROOM_POSITIONS.get(key) or ROOM_GROUP_FALLBACK[key[0]]
        level = "Level 1" if key.startswith("1") else "Level 2"
        return {"id": f"room-{key}", "group": "Meeting Rooms", "label": f"Room {key}", "detail": level,
                "map": "rooms", "x": px / ROOMS_SIZE[0], "y": py / ROOMS_SIZE[1], "order": (2, int(key[:3]))}
    if kind == "named":
        map_id, (px, py), label = NAMED_POINTS[key]
        return {"id": f"named-{normalize_company(label)}", "group": "Meeting Rooms", "label": label, "detail": "Level 1",
                "map": map_id, "x": px / ROOMS_SIZE[0], "y": py / ROOMS_SIZE[1], "order": (2, 99)}
    return {"id": f"area-{normalize_company(key)}", "group": "Other areas", "label": key, "detail": None,
            "map": None, "x": None, "y": None, "order": (3, 0)}


def render_maps():
    for map_id, spec in MAPS.items():
        target = SITE / "maps" / f"{map_id}.jpg"
        if target.exists():
            continue
        png = CACHE / f"{map_id}.png"
        subprocess.run(["swift", str(ROOT / "build" / "render_page.swift"), str(CACHE / "maps" / spec["pdf"]), str(spec["page"]), "2.6", str(png)], check=True)
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "72", str(png), "--out", str(target)], check=True, capture_output=True)


def main():
    (CACHE / "bgg").mkdir(parents=True, exist_ok=True)
    (SITE / "thumbs").mkdir(parents=True, exist_ok=True)
    (SITE / "maps").mkdir(parents=True, exist_ok=True)
    render_maps()

    notes = {n["itemid"]: n for n in json.loads((ROOT / "input" / "bgg-notes.json").read_text())["items"]}
    overrides_file = ROOT / "input" / "overrides.json"
    overrides = json.loads(overrides_file.read_text()) if overrides_file.exists() else {}
    exhibitors = load_exhibitors()
    library_file = ROOT / "input" / "pax-library.json"
    library = json.loads(library_file.read_text()) if library_file.exists() else {"bggIds": [], "savedAt": None}
    library_ids = {str(i) for i in library["bggIds"]}
    preview_items = fetch_preview_items()
    selected = [i for i in preview_items if notes.get(i["itemid"], {}).get("priority") in INTEREST_LABELS]
    first_look_file = ROOT / "input" / "first-look.json"
    first_look = json.loads(first_look_file.read_text())["games"] if first_look_file.exists() else []
    add_first_look(first_look, preview_items, selected, notes)
    selected = merge_duplicate_entries(selected, notes)

    raw_games, booths_needed = [], set()
    for item in selected:
        geek = item["geekitem"]["item"]
        location_text = overrides.get(item["itemid"]) or (item.get("location") or "").strip()
        preview_publishers = item["publisher_names"]
        bgg_publishers = [p["name"] for p in geek["links"].get("boardgamepublisher", [])]
        # A game outside the preview is placed only at First Look; its publisher's booth may not have it.
        in_preview = item.get("inPreview", True)
        exhibitor = find_exhibitor(preview_publishers + bgg_publishers, exhibitors) if in_preview else None
        spot_keys, exhibitor = locate(location_text, exhibitor, exhibitors) if in_preview else ([], None)
        for extra_text in item.get("extraLocations", []):
            spot_keys += [k for k in locate(extra_text, exhibitor, exhibitors)[0] if k not in spot_keys]
        if item.get("firstLook"):
            spot_keys.append(("first-look", "first-look"))
        booths_needed |= {k for kind, k in spot_keys if kind == "expo"}
        raw_games.append((item, geek, location_text, spot_keys, exhibitor, preview_publishers, bgg_publishers))

    expo_anchors = locate_expo_booths(booths_needed)
    games, spots = [], {}
    for item, geek, location_text, spot_keys, exhibitor, preview_publishers, bgg_publishers in raw_games:
        game_spots = []
        for kind, key in dict.fromkeys(spot_keys):
            spot = build_spot(kind, key, expo_anchors)
            spots.setdefault(spot["id"], spot)
            game_spots.append(spot["id"])
        object_id = item["objectid"]
        thing = fetch_json(f"https://api.geekdo.com/api/geekitems?objecttype=thing&objectid={object_id}",
                           CACHE / "bgg" / f"thing_{object_id}.json")
        thumb_file = SITE / "thumbs" / f"{object_id}.jpg"
        thumb_url = (item.get("thumbnail") or {}).get("src")
        if not thumb_file.exists() and thumb_url:
            request = urllib.request.Request(thumb_url, headers={"User-Agent": USER_AGENT})
            thumb_file.write_bytes(urllib.request.urlopen(request, timeout=30).read())
        note = notes[item["itemid"]]
        people = [p.strip() for p in re.split(r"[/,&+]", note["notes"]) if p.strip()]
        links = geek["links"]
        games.append({
            "id": item["itemid"],
            "mergedIds": item.get("mergedIds", []),
            "name": geek["primaryname"]["name"],
            "year": geek.get("yearpublished") or None,
            "url": "https://boardgamegeek.com" + geek["href"],
            "previewUrl": f"https://boardgamegeek.com/geekpreview/{PREVIEW_ID}/item/{item['itemid']}" if item.get("inPreview", True) else None,
            "inPreview": item.get("inPreview", True),
            "inLibrary": str(object_id) in library_ids,
            "thumb": f"thumbs/{object_id}.jpg" if thumb_file.exists() else None,
            "publishers": list(dict.fromkeys(preview_publishers + bgg_publishers)),
            "designers": [d["name"] for d in links.get("boardgamedesigner", [])],
            "minPlayers": int(geek.get("minplayers") or 0) or None,
            "maxPlayers": int(geek.get("maxplayers") or 0) or None,
            "minTime": int(geek.get("minplaytime") or 0) or None,
            "maxTime": int(geek.get("maxplaytime") or 0) or None,
            "categories": [c["name"] for c in links.get("boardgamecategory", [])],
            "mechanics": [m["name"] for m in links.get("boardgamemechanic", [])],
            "summary": geek.get("short_description") or "",
            "description": html_to_text(thing.get("item", {}).get("description", "")),
            "interest": note["priority"],
            "people": people,
            "locationText": location_text,
            "exhibitor": exhibitor,
            "spots": game_spots,
            "status": item.get("status"),
            "msrp": item.get("msrp") or None,
            "showPrice": item.get("showprice") or None,
        })

    for spot in spots.values():
        spot["order"] = list(spot["order"])
    people_counts = {}
    for game in games:
        for person in game["people"]:
            people_counts[person] = people_counts.get(person, 0) + 1
    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "previewUrl": f"https://boardgamegeek.com/geekpreview/{PREVIEW_ID}/pax-unplugged-2026-preview",
        "previewGameCount": len(preview_items),
        "reviewedCount": sum(1 for g in games if g["inPreview"]),
        "firstLookOnlyCount": sum(1 for g in games if not g["inPreview"]),
        "interestLabels": INTEREST_LABELS,
        "people": sorted(people_counts, key=lambda p: -people_counts[p]),
        "maps": {k: {"title": v["title"], "image": f"maps/{k}.jpg"} for k, v in MAPS.items()},
        "spots": spots,
        "library": {**LIBRARY_SPOT, "savedAt": library["savedAt"]},
        "games": games,
    }
    (SITE / "data.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1))

    unplaced = [g["name"] for g in games if not any(spots[s]["map"] for s in g["spots"])]
    print(f"{len(preview_items)} preview games, {len(games)} games in the guide, {len(spots)} locations")
    print("Not on any map:", unplaced or "none")
    print("In the game library:", [g["name"] for g in games if g["inLibrary"]] or "none")
    for game in games:
        print(f"  {game['name'][:40]:40} | {game['locationText'][:30]:30} | {game['exhibitor'] or '-':28} | {', '.join(spots[s]['label'] for s in game['spots'])}")


if __name__ == "__main__":
    sys.exit(main())
