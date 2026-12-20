"""Compare the new data.json of a convention with the one from the last build."""
import json


def read_previous_payload(data_json_path):
    """Return the payload of the last build, or None when there is none or it is unreadable."""
    try:
        payload = json.loads(data_json_path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) and "games" in payload and "spots" in payload else None


def game_locations(payload):
    spots = payload["spots"]
    return {game["id"]: (game["name"], sorted(spots[spot_id]["label"] for spot_id in game["spots"])) for game in payload["games"]}


def describe_locations(labels):
    return ", ".join(labels) or "no location"


def change_lines(previous, current):
    """Return the lines that say what changed between two payloads."""
    before, after = game_locations(previous), game_locations(current)
    lines = [f"  Added: {after[i][0]} ({describe_locations(after[i][1])})" for i in after if i not in before]
    lines += [f"  Removed: {before[i][0]}" for i in before if i not in after]
    lines += [f"  Moved: {after[i][0]}: {describe_locations(before[i][1])} -> {describe_locations(after[i][1])}"
              for i in after if i in before and before[i][1] != after[i][1]]
    return lines


def report_changes(previous, current):
    """Print the changes since the last build. Print nothing when there was no last build."""
    if previous is None:
        return
    lines = change_lines(previous, current)
    if not lines:
        print("Changes since the last build: none")
        return
    print("Changes since the last build:")
    print("\n".join(lines))
