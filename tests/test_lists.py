import json
import os
import subprocess
import sys
import unittest
from datetime import date

from cli_helpers import FIXTURE, REPO, Workspace, needs_macos_tools

PRINT_IDS = REPO / "tests" / "fixtures" / "print_ids.py"
LIBRARY_SPOT = {"group": "Lounge", "map": "lounge", "x": 0.1, "y": 0.9}


def command_source():
    return {"type": "command", "command": [sys.executable, str(PRINT_IDS)]}


class WorkspaceTestCase(unittest.TestCase):
    def setUp(self):
        self.workspace = Workspace()
        self.addCleanup(self.workspace.cleanup)
        self.workspace.install_convention(FIXTURE / "convention", "demo-con")

    def convention_path(self, relative):
        return self.workspace.data / "conventions" / "demo-con" / relative

    def add_loaner_source(self, source):
        path = self.workspace.convention_file("demo-con")
        config = json.loads(path.read_text())
        config["badges"][0]["source"] = source
        path.write_text(json.dumps(config))


class RefreshListsTest(WorkspaceTestCase):
    def test_command_list_is_saved_sorted_and_without_repeats_using_the_env_file(self):
        self.add_loaner_source(command_source())
        (self.workspace.root / ".env").write_text('# the ids\n\nLIST_IDS="9005,9001,9005"\n')
        result = self.workspace.run("refresh-lists", "demo-con")
        self.assertEqual(result.returncode, 0, result.stderr)
        saved = json.loads(self.convention_path("inputs/loaners.json").read_text())
        self.assertEqual(saved, {"savedAt": date.today().isoformat(), "bggIds": [9001, 9005]})
        self.assertIn("Loaner Shelf: 2 games saved to inputs/loaners.json", result.stdout)

    def test_environment_variable_wins_over_the_env_file(self):
        self.add_loaner_source(command_source())
        (self.workspace.root / ".env").write_text("LIST_IDS=1,2\n")
        command = [sys.executable, str(REPO / "build" / "scout.py"), "refresh-lists", "demo-con", "--data-dir", str(self.workspace.data),
                   "--root", str(self.workspace.root)]
        result = subprocess.run(command, capture_output=True, text=True, env={**os.environ, "LIST_IDS": "9003"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.convention_path("inputs/loaners.json").read_text())["bggIds"], [9003])

    def test_manual_list_stays_unchanged_and_its_note_is_printed(self):
        self.add_loaner_source({"type": "manual", "note": "Copy the shelf list from the help desk."})
        before = self.convention_path("inputs/loaners.json").read_bytes()
        result = self.workspace.run("refresh-lists", "demo-con")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.convention_path("inputs/loaners.json").read_bytes(), before)
        self.assertIn("Loaner Shelf: edit by hand, last saved 2026-01-02. Copy the shelf list from the help desk.", result.stdout)

    def test_list_with_no_source_counts_as_manual(self):
        before = self.convention_path("inputs/loaners.json").read_bytes()
        result = self.workspace.run("refresh-lists", "demo-con")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.convention_path("inputs/loaners.json").read_bytes(), before)
        self.assertIn("last saved 2026-01-02", result.stdout)

    def test_failing_command_exits_with_1_and_keeps_the_file(self):
        self.add_loaner_source(command_source())
        (self.workspace.root / ".env").write_text("LIST_IDS=1\nLIST_FAIL=1\n")
        before = self.convention_path("inputs/loaners.json").read_bytes()
        result = self.workspace.run("refresh-lists", "demo-con")
        self.assertEqual(result.returncode, 1)
        self.assertIn("exit code 3", result.stderr)
        self.assertIn("the library server is down", result.stderr)
        self.assertEqual(self.convention_path("inputs/loaners.json").read_bytes(), before)

    def test_command_that_prints_bad_ids_exits_with_1_and_keeps_the_file(self):
        self.add_loaner_source({"type": "command", "command": [sys.executable, "-c", "print('{\"bggIds\": [\"x\"]}')"]})
        before = self.convention_path("inputs/loaners.json").read_bytes()
        result = self.workspace.run("refresh-lists", "demo-con")
        self.assertEqual(result.returncode, 1)
        self.assertIn("bggIds must be a list of whole numbers", result.stderr)
        self.assertEqual(self.convention_path("inputs/loaners.json").read_bytes(), before)

    def test_command_that_prints_no_json_exits_with_1(self):
        self.add_loaner_source({"type": "command", "command": [sys.executable, "-c", "print('hello')"]})
        result = self.workspace.run("refresh-lists", "demo-con")
        self.assertEqual(result.returncode, 1)
        self.assertIn("must print JSON", result.stderr)

    def test_unknown_source_type_is_a_config_error(self):
        self.add_loaner_source({"type": "carrier-pigeon"})
        result = self.workspace.run("refresh-lists", "demo-con")
        self.assertEqual(result.returncode, 1)
        self.assertIn("source.type must be one of", result.stderr)

    def test_command_source_needs_a_command_list(self):
        self.add_loaner_source({"type": "command", "command": "python3 script.py"})
        result = self.workspace.run("refresh-lists", "demo-con")
        self.assertEqual(result.returncode, 1)
        self.assertIn("non-empty list", result.stderr)

    @needs_macos_tools
    def test_build_never_runs_a_command(self):
        marker = self.workspace.root / "ran.txt"
        self.add_loaner_source({"type": "command", "command": [sys.executable, "-c", f"open({str(marker)!r}, 'w')"]})
        result = self.workspace.run("build", "demo-con", "--http-replay", FIXTURE / "http")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(marker.exists())


@needs_macos_tools
class LibraryTest(WorkspaceTestCase):
    def build_with(self, workspace, **changes):
        workspace.edit_convention("demo-con", **changes)
        (workspace.data / "conventions" / "demo-con" / "inputs" / "library.json").write_text('{"savedAt": "2026-03-04", "bggIds": [9002]}')
        result = workspace.run("build", "demo-con", "--http-replay", FIXTURE / "http")
        self.assertEqual(result.returncode, 0, result.stderr)
        return workspace.built_data("demo-con")

    def test_library_becomes_the_first_badge_with_general_defaults(self):
        built = self.build_with(self.workspace, library={"spot": LIBRARY_SPOT})
        badge = built["config"]["badges"][0]
        self.assertEqual((badge["id"], badge["icon"], badge["flag"]), ("library", "book", "inLibrary"))
        self.assertEqual(badge["label"], "Game Library")
        self.assertEqual(badge["filterLabel"], "Only games in the Game Library")
        self.assertEqual([b["id"] for b in built["config"]["badges"]], ["library", "loaner"])
        self.assertEqual(built["library"]["savedAt"], "2026-03-04")

    def test_library_flags_the_games_on_its_list(self):
        built = self.build_with(self.workspace, library={"spot": LIBRARY_SPOT})
        flagged = sorted(game["name"] for game in built["games"] if game["inLibrary"])
        self.assertEqual(flagged, ["Tidepool Tactics"])

    def test_explicit_fields_override_the_defaults(self):
        built = self.build_with(self.workspace, library={"label": "Lending Shelf", "tooltip": "Borrow it."})
        badge = built["config"]["badges"][0]
        self.assertEqual((badge["label"], badge["tooltip"]), ("Lending Shelf", "Borrow it."))
        self.assertEqual(badge["filterLabel"], "Only games in the Game Library")

    def test_library_builds_the_same_payload_as_an_equivalent_explicit_badge(self):
        other = Workspace()
        self.addCleanup(other.cleanup)
        other.install_convention(FIXTURE / "convention", "demo-con")
        shorthand = self.build_with(self.workspace, library={"spot": LIBRARY_SPOT})
        explicit_badge = {
            "id": "library", "icon": "book", "label": "Game Library", "filterLabel": "Only games in the Game Library",
            "tooltip": "This game is in the convention's game library, so you can borrow it.",
            "mapNote": "The book pin is the game library.", "list": "inputs/library.json", "spot": LIBRARY_SPOT,
        }
        loaner = json.loads(other.convention_file("demo-con").read_text())["badges"]
        explicit = self.build_with(other, badges=[explicit_badge, *loaner])
        for payload in (shorthand, explicit):
            payload.pop("generatedAt")
        self.assertEqual(json.dumps(shorthand, indent=1), json.dumps(explicit, indent=1))

    def test_library_and_a_badge_with_id_library_cannot_both_exist(self):
        self.workspace.edit_convention("demo-con", library={}, badges=[{"id": "library", "label": "L", "filterLabel": "F", "list": "inputs/loaners.json"}])
        result = self.workspace.run("build", "demo-con", "--http-replay", FIXTURE / "http")
        self.assertEqual(result.returncode, 1)
        self.assertIn("cannot both exist", result.stderr)

    def test_library_spot_with_grid_block_needs_a_grid_map(self):
        self.workspace.edit_convention("demo-con", library={"spot": {"group": "Lounge", "map": "lounge", "gridBlock": 3}})
        result = self.workspace.run("build", "demo-con", "--http-replay", FIXTURE / "http")
        self.assertEqual(result.returncode, 1)
        self.assertIn("gridBlock", result.stderr)

    def test_library_command_source_refreshes_its_default_list_file(self):
        self.workspace.edit_convention("demo-con", library={"source": command_source()})
        (self.workspace.root / ".env").write_text("LIST_IDS=9002\n")
        result = self.workspace.run("refresh-lists", "demo-con")
        self.assertEqual(result.returncode, 0, result.stderr)
        saved = json.loads(self.convention_path("inputs/library.json").read_text())
        self.assertEqual(saved["bggIds"], [9002])
        self.assertIn("Game Library: 1 games saved to inputs/library.json", result.stdout)


if __name__ == "__main__":
    unittest.main()
