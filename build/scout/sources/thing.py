import json

THING_URL = "https://api.geekdo.com/api/geekitems?objecttype=thing&objectid={object_id}"


def load_thing(fetcher, cache_dir, object_id):
    """Return the BGG thing JSON for a game, cached on disk because it rarely changes."""
    cache_file = cache_dir / "bgg" / f"thing_{object_id}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text())
    body = fetcher.get_bytes(THING_URL.format(object_id=object_id))
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_bytes(body)
    return json.loads(body)
