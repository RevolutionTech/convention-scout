import json
import shutil
import unittest

from cli_helpers import FIXTURE, Workspace, needs_macos_tools


@needs_macos_tools
class FixtureConventionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace = Workspace()
        cls.workspace.install_convention(FIXTURE / "convention", "demo-con")
        cls.result = cls.workspace.run("build", "demo-con", "--http-replay", FIXTURE / "http")
        cls.data = cls.workspace.built_data("demo-con")
        cls.games = {g["name"]: g for g in cls.data["games"]}

    @classmethod
    def tearDownClass(cls):
        cls.workspace.cleanup()

    def labels(self, game_name):
        return [self.data["spots"][s]["label"] for s in self.games[game_name]["spots"]]

    def test_build_succeeds(self):
        self.assertEqual(self.result.returncode, 0, self.result.stderr)

    def test_guide_holds_selected_games_and_showcase_only_games(self):
        self.assertEqual(sorted(self.games), ["Clockwork Garden", "Lantern Tales", "Moonlit Orchard", "Tidepool Tactics"])

    def test_game_without_interest_is_left_out(self):
        self.assertNotIn("Unwanted Game", self.games)

    def test_duplicate_preview_entry_keeps_one_game_with_both_booths(self):
        game = self.games["Tidepool Tactics"]
        self.assertEqual(game["id"], "103")
        self.assertIn("102", game["mergedIds"])
        self.assertEqual(sorted(self.labels("Tidepool Tactics")), ["Booth 1002", "Booth 1003", "Spotlight"])

    def test_people_of_merged_and_showcase_entries_are_joined_without_repeats(self):
        self.assertEqual(self.games["Tidepool Tactics"]["people"], ["Alex", "Sam", "Jo"])

    def test_showcase_only_game_gets_prefixed_id_and_both_spots(self):
        game = self.games["Lantern Tales"]
        self.assertEqual(game["id"], "sp-9005")
        self.assertFalse(game["inPreview"])
        self.assertIsNone(game["previewUrl"])
        self.assertEqual(self.labels("Lantern Tales"), ["Booth 1004", "Spotlight"])

    def test_showcase_only_count_is_reported(self):
        self.assertEqual(self.data["spotlightOnlyCount"], 1)

    def test_badge_flags_the_games_on_its_list(self):
        flagged = sorted(name for name, game in self.games.items() if game["inLoaner"])
        self.assertEqual(flagged, ["Lantern Tales", "Moonlit Orchard"])

    def test_badge_pin_is_on_the_map_with_the_list_date(self):
        self.assertEqual(self.data["loaner"]["map"], "lounge")
        self.assertEqual(self.data["loaner"]["savedAt"], "2026-01-02")

    def test_override_replaces_the_preview_location(self):
        self.assertEqual(self.games["Clockwork Garden"]["locationText"], "Room 2")
        self.assertEqual(self.labels("Clockwork Garden"), ["Room 2"])

    def test_booth_found_in_the_pdf_is_placed_on_its_side_of_the_hall(self):
        west = self.data["spots"]["hall-1001"]
        east = self.data["spots"]["hall-1003"]
        self.assertEqual((west["map"], west["detail"]), ("hall", "West"))
        self.assertEqual((east["map"], east["detail"]), ("hall", "East"))
        self.assertLess(west["x"], 0.5)
        self.assertGreater(east["x"], 0.5)

    def test_point_map_spot_gets_its_level_from_the_room_number(self):
        self.assertEqual(self.data["spots"]["room-2"]["detail"], "Upper")

    def test_every_person_is_listed(self):
        self.assertEqual(sorted(self.data["people"]), ["Alex", "Jo", "Sam"])

    def test_page_text_comes_from_the_convention(self):
        config = self.data["config"]
        self.assertEqual(config["storageKey"], "demo-con:checked")
        self.assertEqual(config["pdf"]["filename"], "Demo Con - {person}.pdf")
        self.assertIn("<title>Demo Con Game Scout</title>", (self.workspace.dist / "demo-con" / "index.html").read_text())

    def test_thumbnails_and_map_images_are_written(self):
        dist = self.workspace.dist / "demo-con"
        self.assertEqual(self.games["Moonlit Orchard"]["thumb"], "thumbs/9001.jpg")
        self.assertTrue((dist / "thumbs" / "9001.jpg").is_file())
        self.assertTrue((dist / "maps" / "hall.jpg").is_file())
        self.assertTrue((dist / "maps" / "lounge.jpg").is_file())


@needs_macos_tools
class ReplayTest(unittest.TestCase):
    def test_build_fails_loudly_when_a_url_is_not_recorded(self):
        workspace = Workspace()
        self.addCleanup(workspace.cleanup)
        workspace.install_convention(FIXTURE / "convention", "demo-con")
        replay = workspace.root / "http"
        shutil.copytree(FIXTURE / "http", replay)
        index = json.loads((replay / "index.json").read_text())
        del index["https://api.geekdo.com/api/geekitems?objecttype=thing&objectid=9003"]
        (replay / "index.json").write_text(json.dumps(index))
        result = workspace.run("build", "demo-con", "--http-replay", replay)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No recorded response", result.stderr)
        self.assertIn("objectid=9003", result.stderr)


if __name__ == "__main__":
    unittest.main()
