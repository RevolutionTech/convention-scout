"""The single place where the build touches the network."""
import json
import time
import urllib.request
from pathlib import Path

USER_AGENT = "Mozilla/5.0 (Macintosh) convention-scout"
POLITE_DELAY_SECONDS = 0.2


class ReplayMiss(Exception):
    """A replayed build asked for a URL that has no recorded response."""


class Fetcher:
    def __init__(self, replay_dir=None):
        self.replay_dir = Path(replay_dir) if replay_dir else None
        self.recorded = None
        if self.replay_dir:
            index_file = self.replay_dir / "index.json"
            if not index_file.exists():
                raise ReplayMiss(f"No replay index at {index_file}")
            self.recorded = json.loads(index_file.read_text())

    def get_bytes(self, url):
        if self.recorded is not None:
            if url not in self.recorded:
                raise ReplayMiss(f"No recorded response for {url} in {self.replay_dir}")
            return (self.replay_dir / self.recorded[url]).read_bytes()
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
        time.sleep(POLITE_DELAY_SECONDS)
        return body

    def get_json(self, url):
        return json.loads(self.get_bytes(url))
