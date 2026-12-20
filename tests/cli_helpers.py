import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCOUT = REPO / "build" / "scout.py"
FIXTURE = REPO / "tests" / "fixtures" / "demo-con"
GOLDEN = REPO / "tests" / "golden" / "paxu-2026"

needs_macos_tools = unittest.skipUnless(shutil.which("swift") and shutil.which("sips"), "needs the macOS swift and sips tools")
needs_node = unittest.skipUnless(shutil.which("node"), "needs node to run the page")


class Workspace:
    """A temporary data, cache and dist folder, so no test touches the real ones."""

    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix="scout-test-"))
        self.data = self.root / "data"
        self.cache = self.root / "cache"
        self.dist = self.root / "dist"

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def run(self, *args):
        command = [sys.executable, str(SCOUT), *map(str, args)]
        if args[0] in ("build", "build-all", "new", "hub", "refresh-lists"):
            command += ["--data-dir", str(self.data), "--cache-dir", str(self.cache), "--dist-dir", str(self.dist)]
        if args[0] == "refresh-lists":
            command += ["--root", str(self.root)]
        return subprocess.run(command, capture_output=True, text=True)

    def install_convention(self, source_dir, convention_id):
        shutil.copytree(source_dir, self.data / "conventions" / convention_id)

    def convention_file(self, convention_id):
        return self.data / "conventions" / convention_id / "convention.json"

    def edit_convention(self, convention_id, **changes):
        path = self.convention_file(convention_id)
        path.write_text(json.dumps({**json.loads(path.read_text()), **changes}))

    def built_data(self, convention_id):
        return json.loads((self.dist / convention_id / "data.json").read_text())
