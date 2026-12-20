import re

from .exhibitors import find_exhibitor
from .placement.text_rules import parse_location_text


def locate(location_text, exhibitor, exhibitors, config):
    """Return the spot keys for one location text, and the exhibitor that hosts the game."""
    rules = config["textRules"]
    spot_keys = parse_location_text(location_text, rules)
    if not spot_keys:
        # Text such as "Asmodee booth" names a host exhibitor instead of a booth.
        first_word = location_text.split(" ")[0] if location_text else ""
        is_event_area = config.get("notAHostPattern") and re.search(config["notAHostPattern"], location_text, re.I)
        host = None if not location_text or is_event_area else find_exhibitor(
            [location_text] + ([first_word] if len(first_word) >= 5 else []), exhibitors)
        if host:
            exhibitor = host
        elif location_text:
            spot_keys.append(("area", location_text))
        if exhibitor:
            # Exhibitors with a booth on a preferred map sell there; their other spots are demos and events.
            exhibitor_spots = parse_location_text(exhibitors[exhibitor], rules)
            preferred_maps = {m["id"] for m in config["maps"] if m.get("preferredForExhibitors")}
            spot_keys += [k for k in exhibitor_spots if k[0] in preferred_maps] or exhibitor_spots
    return spot_keys, exhibitor
