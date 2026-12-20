import json

from .config import ID_PATTERN, ConfigError, convention_file


def new_convention(data_dir, convention_id):
    """Write a convention folder that builds at once and shows a page with zero games."""
    if not ID_PATTERN.match(convention_id):
        raise ConfigError(f"Convention id '{convention_id}' must use lowercase letters, digits and dashes")
    path = convention_file(data_dir, convention_id)
    if path.exists():
        raise ConfigError(f"{path} exists already")
    title = " ".join(word.capitalize() for word in convention_id.split("-"))
    template = {
        "id": convention_id,
        "title": title,
        "subtitle": "",
        "dates": "",
        "place": "",
        "storageKey": f"{convention_id}-game-scout:checked",
        "sources": {"notes": "inputs/bgg-notes.json"},
        "maps": [],
        "textRules": [],
        "showcases": [],
        "badges": [],
    }
    (path.parent / "inputs").mkdir(parents=True)
    (path.parent / "maps").mkdir()
    path.write_text(json.dumps(template, indent=2) + "\n")
    (path.parent / "inputs" / "bgg-notes.json").write_text('{"items": []}\n')
    return path
