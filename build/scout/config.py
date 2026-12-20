"""Read and check a convention folder: data/conventions/<id>/convention.json."""
import json
import re

PLACEMENT_TYPES = ("pdf-labels", "grid", "points")
RESERVED_SOURCES = ("area", "showcase")
RESERVED_PAYLOAD_KEYS = {
    "generatedAt", "previewUrl", "previewGameCount", "reviewedCount", "interestLabels", "people",
    "maps", "spots", "games", "config",
}
ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]*$")

DEFAULT_INTEREST_LABELS = {"1": "Must Have", "2": "Interested", "3": "Undecided"}
DEFAULT_AVAILABILITY_LABELS = {"forsale": "For Sale", "demo": "Demo", "preorder": "Preorder"}
DEFAULT_AREA_SPOT = {"group": "Other areas", "rank": 3}
DEFAULT_LIBRARY_BADGE = {
    "id": "library",
    "icon": "book",
    "label": "Game Library",
    "filterLabel": "Only games in the Game Library",
    "tooltip": "This game is in the convention's game library, so you can borrow it.",
    "mapNote": "The book pin is the game library.",
    "list": "inputs/library.json",
}
SOURCE_TYPES = ("manual", "command")
DEFAULT_PDF = {"footer": "Pin numbers match the checklist.", "filename": "{title} - {person}.pdf"}


class ConfigError(Exception):
    pass


def camel_case(identifier):
    first, *rest = identifier.split("-")
    return first + "".join(word.capitalize() for word in rest)


def badge_flag_name(badge_id):
    """The per-game boolean key for a badge, for example "library" -> "inLibrary"."""
    name = camel_case(badge_id)
    return "in" + name[0].upper() + name[1:]


def showcase_count_name(showcase_id):
    return camel_case(showcase_id) + "OnlyCount"


def convention_file(data_dir, convention_id):
    return data_dir / "conventions" / convention_id / "convention.json"


def list_convention_ids(data_dir):
    root = data_dir / "conventions"
    if not root.is_dir():
        return []
    return sorted(p.name for p in root.iterdir() if (p / "convention.json").is_file())


def load_convention(data_dir, convention_id):
    """Return (convention folder, config with defaults filled in)."""
    path = convention_file(data_dir, convention_id)
    if not path.is_file():
        raise ConfigError(f"No convention '{convention_id}': {path} does not exist. Create it with: scout.py new {convention_id}")
    try:
        config = json.loads(path.read_text())
    except json.JSONDecodeError as error:
        raise ConfigError(f"{path} is not valid JSON: {error}") from error
    if config.get("id") != convention_id:
        raise ConfigError(f"{path}: id must be '{convention_id}', not {config.get('id')!r}")
    if not config.get("title"):
        raise ConfigError(f"{path}: title is required")
    return path.parent, with_defaults(config, path)


def with_defaults(config, path):
    config = {
        "storageKey": f"{config['id']}-game-scout:checked",
        "sources": {},
        "maps": [],
        "textRules": [],
        "interestLabels": DEFAULT_INTEREST_LABELS,
        "availabilityLabels": DEFAULT_AVAILABILITY_LABELS,
        "areaSpot": DEFAULT_AREA_SPOT,
        "showcases": [],
        "badges": [],
        **config,
        "pdf": {**DEFAULT_PDF, **config.get("pdf", {})},
    }
    config["sources"] = {"exhibitors": [], **config["sources"]}
    config["badges"] = badges_with_library(config, path)
    check(config, path)
    config["groups"] = config.get("groups") or default_groups(config)
    config.setdefault("noLocationGroup", "No location yet")
    return config


def badges_with_library(config, path):
    """Return the badges, with the optional `library` entry turned into the first badge."""
    badges = config["badges"]
    if "library" not in config:
        return badges
    if any(badge.get("id") == "library" for badge in badges):
        raise ConfigError(f"{path}: 'library' and a badge with id 'library' cannot both exist")
    return [{**DEFAULT_LIBRARY_BADGE, **config["library"]}, *badges]


def check_source(source, owner, path):
    if source is None:
        return
    kind = source.get("type") if isinstance(source, dict) else None
    if kind not in SOURCE_TYPES:
        raise ConfigError(f"{path}: {owner} source.type must be one of {SOURCE_TYPES}")
    if kind == "manual" and not isinstance(source.get("note", ""), str):
        raise ConfigError(f"{path}: {owner} source.note must be text")
    if kind == "command":
        command = source.get("command")
        if not (isinstance(command, list) and command and all(isinstance(part, str) for part in command)):
            raise ConfigError(f"{path}: {owner} source.command must be a non-empty list of text")


def check(config, path):
    map_ids = [m["id"] for m in config["maps"]]
    if len(set(map_ids)) != len(map_ids) or any(m in RESERVED_SOURCES for m in map_ids):
        raise ConfigError(f"{path}: map ids must be unique and not one of {RESERVED_SOURCES}")
    for map_config in config["maps"]:
        kind = map_config.get("placement", {}).get("type")
        if kind not in PLACEMENT_TYPES:
            raise ConfigError(f"{path}: map '{map_config['id']}' needs placement.type, one of {PLACEMENT_TYPES}")
        if kind == "pdf-labels" and not map_config["source"]["file"].lower().endswith(".pdf"):
            raise ConfigError(f"{path}: map '{map_config['id']}' uses pdf-labels, so its source must be a PDF")
    for rule in config["textRules"]:
        if rule["map"] not in map_ids:
            raise ConfigError(f"{path}: text rule {rule['pattern']!r} names unknown map '{rule['map']}'")
    for kind, entries in (("showcase", config["showcases"]), ("badge", config["badges"])):
        ids = [e["id"] for e in entries]
        if len(set(ids)) != len(ids) or not all(ID_PATTERN.match(i) for i in ids):
            raise ConfigError(f"{path}: {kind} ids must be unique and use lowercase letters, digits and dashes")
    for badge in config["badges"]:
        check_source(badge.get("source"), f"badge '{badge['id']}'", path)
        if badge["id"] in RESERVED_PAYLOAD_KEYS:
            raise ConfigError(f"{path}: badge id '{badge['id']}' is reserved")
        grid_maps = [m for m in config["maps"] if m["id"] == badge.get("spot", {}).get("map")]
        if "gridBlock" in badge.get("spot", {}) and not (grid_maps and grid_maps[0]["placement"]["type"] == "grid"):
            raise ConfigError(f"{path}: badge '{badge['id']}' uses gridBlock, so its spot map must be a grid map")
    for showcase in config["showcases"]:
        if "idPrefix" not in showcase:
            raise ConfigError(f"{path}: showcase '{showcase['id']}' needs idPrefix")


def default_groups(config):
    names = [m["placement"]["group"] for m in config["maps"]]
    names += [s["spot"]["group"] for s in config["showcases"]]
    names.append(config["areaSpot"]["group"])
    return [{"name": name} for name in dict.fromkeys(names)]
