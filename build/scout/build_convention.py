"""Build dist/<id>/ for one convention: data.json, map images, thumbnails and the page."""
import html
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from . import config as convention_config
from .changes import read_previous_payload, report_changes
from .exhibitors import find_exhibitor, load_exhibitors
from .locate import locate
from .map_images import render_map_jpeg
from .merge import merge_duplicate_entries
from .placement.grid import GridPlacer
from .placement.pdf_labels import PdfLabelsPlacer, find_label_anchors
from .placement.points import PointsPlacer
from .placement.spots import make_spot
from .sources.bgg_preview import fetch_preview_items
from .sources.geeklist import fetch_booth_texts
from .sources.id_list import load_id_list
from .sources.notes import load_notes, load_overrides
from .sources.showcase import add_showcase_games, load_showcase_list
from .sources.thing import load_thing
from .text import html_to_text, normalize_company, split_people

APP_DIR = Path(__file__).resolve().parents[2] / "app"
PREVIEW_ITEM_URL = "https://boardgamegeek.com/geekpreview/{preview_id}/item/{item_id}"
BGG_SITE = "https://boardgamegeek.com"


def optional_path(convention_dir, relative):
    return convention_dir / relative if relative else None


def build_convention(convention_dir, config, cache_dir, dist_dir, fetcher):
    """Build one convention. Return the payload written to data.json."""
    sources = config["sources"]
    preview = sources.get("bggPreview")
    interest_labels = {int(k): v for k, v in config["interestLabels"].items()}
    notes = load_notes(optional_path(convention_dir, sources.get("notes")))
    overrides = load_overrides(optional_path(convention_dir, sources.get("overrides")))
    exhibitors = load_exhibitors(convention_dir, sources["exhibitors"])
    badge_ids = {badge["id"]: {str(i) for i in load_id_list(convention_dir / badge["list"])["bggIds"]} for badge in config["badges"]}

    def thing_for(object_id):
        return load_thing(fetcher, cache_dir, object_id)

    preview_items = fetch_preview_items(fetcher, preview["id"], config["availabilityLabels"]) if preview else []
    selected = [i for i in preview_items if notes.get(i["itemid"], {}).get("priority") in interest_labels]
    for showcase in config["showcases"]:
        booth_texts = fetch_booth_texts(fetcher, showcase["geeklist"]) if showcase.get("geeklist") else {}
        entries = load_showcase_list(convention_dir / showcase["list"])
        add_showcase_games(showcase, entries, booth_texts, preview_items, selected, notes, thing_for)
    selected = merge_duplicate_entries(selected, notes, [s["id"] for s in config["showcases"]])

    raw_games = []
    for item in selected:
        geek = item["geekitem"]["item"]
        location_text = overrides.get(item["itemid"]) or (item.get("location") or "").strip()
        preview_publishers = item["publisher_names"]
        bgg_publishers = [p["name"] for p in geek["links"].get("boardgamepublisher", [])]
        # A game outside the preview is placed only by its showcases; its publisher's booth may not have it.
        in_preview = item.get("inPreview", True)
        exhibitor = find_exhibitor(preview_publishers + bgg_publishers, exhibitors) if in_preview else None
        spot_keys, exhibitor = locate(location_text, exhibitor, exhibitors, config) if in_preview else ([], None)
        for extra_text in item.get("extraLocations", []):
            spot_keys += [k for k in locate(extra_text, exhibitor, exhibitors, config)[0] if k not in spot_keys]
        spot_keys += [("showcase", showcase_id) for showcase_id in item.get("showcases", [])]
        raw_games.append((item, geek, location_text, spot_keys, exhibitor, preview_publishers, bgg_publishers))

    placers = make_placers(convention_dir, config, cache_dir, raw_games)
    showcase_spots = {s["id"]: make_spot(s["id"], **showcase_spot_fields(s)) for s in config["showcases"]}
    thumbs_dir = cache_dir / "thumbs"
    thumbs_dir.mkdir(parents=True, exist_ok=True)
    games, spots = [], {}
    showcase_only_counts = {s["id"]: 0 for s in config["showcases"]}
    for item, geek, location_text, spot_keys, exhibitor, preview_publishers, bgg_publishers in raw_games:
        game_spots = []
        for source, key in dict.fromkeys(spot_keys):
            spot = build_spot(source, key, placers, showcase_spots, config["areaSpot"])
            spots.setdefault(spot["id"], spot)
            game_spots.append(spot["id"])
        object_id = item["objectid"]
        thing = thing_for(object_id)
        thumb_file = thumbs_dir / f"{object_id}.jpg"
        thumb_url = (item.get("thumbnail") or {}).get("src")
        if not thumb_file.exists() and thumb_url:
            thumb_file.write_bytes(fetcher.get_bytes(thumb_url))
        note = notes[item["itemid"]]
        links = geek["links"]
        in_preview = item.get("inPreview", True)
        game = {
            "id": item["itemid"],
            "mergedIds": item.get("mergedIds", []),
            "name": geek["primaryname"]["name"],
            "year": geek.get("yearpublished") or None,
            "url": BGG_SITE + geek["href"],
            "previewUrl": PREVIEW_ITEM_URL.format(preview_id=preview["id"], item_id=item["itemid"]) if preview and in_preview else None,
            "inPreview": in_preview,
        }
        for badge in config["badges"]:
            game[convention_config.badge_flag_name(badge["id"])] = str(object_id) in badge_ids[badge["id"]]
        game.update({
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
            "people": split_people(note["notes"]),
            "locationText": location_text,
            "exhibitor": exhibitor,
            "spots": game_spots,
            "status": item.get("status"),
            "msrp": item.get("msrp") or None,
            "showPrice": item.get("showprice") or None,
        })
        games.append(game)
        if not in_preview:
            for showcase_id in item.get("showcases", []):
                showcase_only_counts[showcase_id] += 1

    payload = make_payload(config, preview, len(preview_items), games, spots, showcase_only_counts, placers, convention_dir)
    previous_payload = read_previous_payload(dist_dir / "data.json")
    write_dist(convention_dir, config, cache_dir, dist_dir, payload)
    report(payload, preview_items)
    report_changes(previous_payload, payload)
    return payload


def showcase_spot_fields(showcase):
    spot = showcase["spot"]
    return {"group": spot["group"], "label": spot["label"], "detail": spot.get("detail"), "map_id": spot["map"],
            "x": spot["x"], "y": spot["y"], "order": spot["order"]}


def make_placers(convention_dir, config, cache_dir, raw_games):
    placers = {}
    for map_config in config["maps"]:
        kind = map_config["placement"]["type"]
        if kind == "pdf-labels":
            labels = {key for _, _, _, spot_keys, _, _, _ in raw_games for source, key in spot_keys if source == map_config["id"]}
            anchors = find_label_anchors(convention_dir / map_config["source"]["file"], map_config["source"].get("page", 1),
                                         labels, cache_dir, map_config["id"])
            placers[map_config["id"]] = PdfLabelsPlacer(map_config, anchors)
        elif kind == "grid":
            placers[map_config["id"]] = GridPlacer(map_config)
        else:
            placers[map_config["id"]] = PointsPlacer(map_config)
    return placers


def build_spot(source, key, placers, showcase_spots, area_spot):
    if source == "showcase":
        return dict(showcase_spots[key])
    if source == "area":
        return make_spot(f"area-{normalize_company(key)}", area_spot["group"], key, None, None, None, None, [area_spot["rank"], 0])
    return placers[source].build_spot(key)


def badge_spot(badge, placers):
    """Return the badge's pin on a map, or None when the badge has no place on a map."""
    spec = badge.get("spot")
    if not spec:
        return None
    x, y = placers[spec["map"]].position(spec["gridBlock"]) if "gridBlock" in spec else (spec["x"], spec["y"])
    return {"id": badge["id"], "group": spec["group"], "label": spec.get("label", badge["label"]),
            "detail": spec.get("detail"), "map": spec["map"], "x": x, "y": y}


def make_payload(config, preview, preview_game_count, games, spots, showcase_only_counts, placers, convention_dir):
    people_counts = {}
    for game in games:
        for person in game["people"]:
            people_counts[person] = people_counts.get(person, 0) + 1
    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "previewUrl": preview and preview.get("url"),
        "previewGameCount": preview_game_count,
        "reviewedCount": sum(1 for g in games if g["inPreview"]),
    }
    for showcase_id, count in showcase_only_counts.items():
        payload[convention_config.showcase_count_name(showcase_id)] = count
    payload.update({
        "interestLabels": config["interestLabels"],
        "people": sorted(people_counts, key=lambda p: -people_counts[p]),
        "maps": {m["id"]: {"title": m["title"], "image": f"maps/{m['id']}.jpg"} for m in config["maps"]},
        "spots": spots,
    })
    badges = []
    for badge in config["badges"]:
        spot = badge_spot(badge, placers)
        saved_at = load_id_list(convention_dir / badge["list"])["savedAt"]
        payload[badge["id"]] = spot and {**spot, "savedAt": saved_at}
        badges.append({"id": badge["id"], "label": badge["label"], "filterLabel": badge["filterLabel"],
                       "icon": badge.get("icon", "star"), "flag": convention_config.badge_flag_name(badge["id"]),
                       "tooltip": badge.get("tooltip", ""), "mapNote": badge.get("mapNote", "")})
    payload["games"] = games
    payload["config"] = {
        "id": config["id"],
        "title": config["title"],
        "storageKey": config["storageKey"],
        "groups": config["groups"],
        "noLocationGroup": config["noLocationGroup"],
        "badges": badges,
        "showcases": [{"id": s["id"], "label": s["label"], "metaTemplate": s.get("metaTemplate", ""),
                       "onlyCount": showcase_only_counts[s["id"]]} for s in config["showcases"]],
        "pdf": {"footer": config["pdf"]["footer"],
                "filename": config["pdf"]["filename"].replace("{title}", config["title"])},
    }
    return payload


def write_dist(convention_dir, config, cache_dir, dist_dir, payload):
    shutil.rmtree(dist_dir, ignore_errors=True)
    for map_config in config["maps"]:
        render_map_jpeg(convention_dir, map_config, cache_dir, dist_dir / "maps" / f"{map_config['id']}.jpg")
    (dist_dir / "thumbs").mkdir(parents=True, exist_ok=True)
    for game in payload["games"]:
        if game["thumb"]:
            shutil.copyfile(cache_dir / game["thumb"], dist_dir / game["thumb"])
    page = (APP_DIR / "detail.html").read_text().replace("{{title}}", html.escape(config["title"]))
    (dist_dir / "index.html").write_text(page)
    (dist_dir / "data.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1))


def report(payload, preview_items):
    games, spots = payload["games"], payload["spots"]
    unplaced = [g["name"] for g in games if not any(spots[s]["map"] for s in g["spots"])]
    print(f"{len(preview_items)} preview games, {len(games)} games in the guide, {len(spots)} locations")
    print("Not on any map:", unplaced or "none")
    for badge in payload["config"]["badges"]:
        print(f"{badge['label']}:", [g["name"] for g in games if g[badge["flag"]]] or "none")
    for game in games:
        print(f"  {game['name'][:40]:40} | {game['locationText'][:30]:30} | {game['exhibitor'] or '-':28} | {', '.join(spots[s]['label'] for s in game['spots'])}")
