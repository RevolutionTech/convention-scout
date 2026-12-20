import re


def parse_location_text(text, rules):
    """Turn free-text location into spot keys: (map id, key). Rules apply in order."""
    text = text or ""
    spots = []
    for rule in rules:
        skip_if_on_map = rule.get("onlyIfNoSpotOnMap")
        if skip_if_on_map and any(map_id == skip_if_on_map for map_id, _ in spots):
            continue
        flags = re.I if rule.get("ignoreCase") else 0
        for match in re.finditer(rule["pattern"], text, flags):
            for template in rule["keys"]:
                key = re.sub(r"\$(\d)", lambda ref: match.group(int(ref.group(1))) or "", template)
                if rule.get("upper"):
                    key = key.upper()
                if key:
                    spots.append((rule["map"], key))
    return spots
