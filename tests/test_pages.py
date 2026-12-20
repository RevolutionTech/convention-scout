import json
import subprocess
import unittest

from cli_helpers import FIXTURE, REPO, Workspace, needs_macos_tools, needs_node

HARNESS = REPO / "tests" / "page_harness.js"
APP = REPO / "app"


def render(page, data_file):
    result = subprocess.run(["node", str(HARNESS), str(page), str(data_file)], capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


@needs_node
@needs_macos_tools
class DetailPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace = Workspace()
        cls.workspace.install_convention(FIXTURE / "convention", "demo-con")
        cls.workspace.run("build", "demo-con", "--http-replay", FIXTURE / "http")
        cls.workspace.run("new", "empty-con")
        cls.workspace.run("build", "empty-con")
        cls.demo = render(cls.workspace.dist / "demo-con" / "index.html", cls.workspace.dist / "demo-con" / "data.json")
        cls.empty = render(cls.workspace.dist / "empty-con" / "index.html", cls.workspace.dist / "empty-con" / "data.json")

    @classmethod
    def tearDownClass(cls):
        cls.workspace.cleanup()

    def test_list_groups_follow_the_convention_group_order_and_split(self):
        groups = self.demo["html"]["groups"]
        order = [groups.index(f"<h2>{name} ") for name in ("Main Hall West", "Main Hall East", "Lounge")]
        self.assertEqual(order, sorted(order))

    def test_meta_line_counts_preview_picks_and_showcase_only_games(self):
        meta = self.demo["html"]["meta"]
        self.assertIn("3 picked from 5 in the", meta)
        self.assertIn("+ 1 from the spotlight", meta)

    def test_badge_gets_its_own_filter_label(self):
        self.assertIn("Only loaner games", self.demo["html"]["badge-filters"])

    def test_badge_shows_on_the_card_of_a_flagged_game(self):
        self.assertIn("Loaner Shelf</button>", self.demo["html"]["groups"])

    def test_map_tabs_list_the_maps_of_the_convention(self):
        tabs = self.demo["html"]["map-tabs"]
        self.assertIn("Main Hall", tabs)
        self.assertIn("Lounge", tabs)

    def test_convention_with_no_games_says_so(self):
        self.assertIn("no games yet", self.empty["html"]["groups"])

    def test_convention_with_no_maps_hides_the_map_panel(self):
        self.assertIn("no-maps", self.empty["bodyClasses"])


@needs_node
class HubPageTest(unittest.TestCase):
    def setUp(self):
        self.workspace = Workspace()
        self.addCleanup(self.workspace.cleanup)

    def test_hub_page_shows_a_card_with_title_and_link_for_each_convention(self):
        self.workspace.run("new", "alpha-con")
        self.workspace.run("new", "beta-con")
        self.workspace.edit_convention("alpha-con", title="Alpha Con")
        self.workspace.edit_convention("beta-con", title="Beta Con")
        self.workspace.run("hub")
        page = render(self.workspace.dist / "hub" / "index.html", self.workspace.dist / "hub" / "conventions.json")
        cards = page["html"]["cards"]
        self.assertIn("Alpha Con", cards)
        self.assertIn("Beta Con", cards)
        self.assertIn('href="../alpha-con/index.html"', cards)

    def test_hub_page_with_no_conventions_shows_an_empty_message(self):
        self.workspace.run("hub")
        page = render(self.workspace.dist / "hub" / "index.html", self.workspace.dist / "hub" / "conventions.json")
        self.assertIn("No conventions yet", page["html"]["cards"])


if __name__ == "__main__":
    unittest.main()
