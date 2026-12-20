import json
import unittest

from cli_helpers import FIXTURE, Workspace, needs_macos_tools


@needs_macos_tools
class ChangeReportTest(unittest.TestCase):
    def setUp(self):
        self.workspace = Workspace()
        self.addCleanup(self.workspace.cleanup)
        self.workspace.install_convention(FIXTURE / "convention", "demo-con")
        self.inputs = self.workspace.data / "conventions" / "demo-con" / "inputs"

    def build(self):
        result = self.workspace.run("build", "demo-con", "--http-replay", FIXTURE / "http")
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def set_priority(self, item_id, priority):
        path = self.inputs / "bgg-notes.json"
        notes = json.loads(path.read_text())
        for item in notes["items"]:
            if item["itemid"] == item_id:
                item["priority"] = priority
        path.write_text(json.dumps(notes))

    def set_override(self, item_id, location):
        path = self.inputs / "overrides.json"
        overrides = json.loads(path.read_text())
        overrides[item_id] = location
        path.write_text(json.dumps(overrides))

    def test_first_build_prints_no_change_section(self):
        self.assertNotIn("Changes since the last build", self.build())

    def test_second_build_without_edits_says_none(self):
        self.build()
        self.assertIn("Changes since the last build: none", self.build())

    def test_added_removed_and_moved_games_are_listed_by_name(self):
        self.build()
        self.set_priority("105", 2)
        self.set_priority("104", 4)
        self.set_override("101", "Room 1")
        output = self.build()
        self.assertIn("Changes since the last build:\n", output)
        self.assertIn("  Added: Unwanted Game (", output)
        self.assertIn("  Removed: Clockwork Garden\n", output)
        self.assertIn("  Moved: Moonlit Orchard: Booth 1001 -> Room 1\n", output)
        self.assertNotIn("Tidepool Tactics", output.split("Changes since the last build:")[1])

    def test_unreadable_old_data_json_counts_as_no_last_build(self):
        self.build()
        (self.workspace.dist / "demo-con" / "data.json").write_text("not json")
        self.assertNotIn("Changes since the last build", self.build())


if __name__ == "__main__":
    unittest.main()
