"""Refresh the BGG id lists of a convention, with the local commands named in convention.json."""
import json
import os
import subprocess
from datetime import date

from .config import ConfigError
from .sources.id_list import load_id_list


def parse_env_file(text):
    """Read KEY=VALUE lines. Skip blank lines and `#` comments. Remove quotes around a value."""
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        values[key.strip()] = value
    return values


def command_environment(root):
    """The environment of a command: the .env file under the real environment."""
    env_file = root / ".env"
    from_file = parse_env_file(env_file.read_text()) if env_file.is_file() else {}
    return {**from_file, **os.environ}


def run_command(command, root, list_label):
    try:
        result = subprocess.run(command, cwd=root, env=command_environment(root), capture_output=True, text=True)
    except OSError as error:
        raise ConfigError(f"{list_label}: cannot start {command[0]}: {error}") from error
    if result.returncode != 0:
        raise ConfigError(f"{list_label}: command failed with exit code {result.returncode}: {result.stderr.strip()}")
    try:
        ids = json.loads(result.stdout)["bggIds"]
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise ConfigError(f"{list_label}: command must print JSON like {{\"bggIds\": [1, 2]}}") from error
    if not isinstance(ids, list) or not all(isinstance(i, int) and not isinstance(i, bool) for i in ids):
        raise ConfigError(f"{list_label}: bggIds must be a list of whole numbers")
    return sorted(set(ids))


def list_entries(config):
    """Every badge, with the library first, as (badge, source) pairs."""
    return [(badge, badge.get("source") or {"type": "manual"}) for badge in config["badges"]]


def refresh_lists(convention_dir, config, root):
    """Refresh every list that has a command. Return the lines to print.

    All commands run before any file changes, so one failure leaves every file as it was.
    """
    fresh_ids = {}
    for badge, source in list_entries(config):
        if source["type"] == "command":
            fresh_ids[badge["id"]] = run_command(source["command"], root, badge["label"])
    lines = []
    for badge, source in list_entries(config):
        list_path = convention_dir / badge["list"]
        if badge["id"] in fresh_ids:
            ids = fresh_ids[badge["id"]]
            list_path.parent.mkdir(parents=True, exist_ok=True)
            list_path.write_text(json.dumps({"savedAt": date.today().isoformat(), "bggIds": ids}, indent=1) + "\n")
            lines.append(f"{badge['label']}: {len(ids)} games saved to {badge['list']}")
        else:
            saved_at = load_id_list(list_path)["savedAt"] or "never"
            note = source.get("note")
            lines.append(f"{badge['label']}: edit by hand, last saved {saved_at}" + (f". {note}" if note else ""))
    return lines
