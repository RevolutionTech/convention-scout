import json
import unittest

from cli_helpers import Workspace


class HubTest(unittest.TestCase):
    def setUp(self):
        self.workspace = Workspace()
        self.addCleanup(self.workspace.cleanup)

    def hub_entries(self):
        return json.loads((self.workspace.dist / "hub" / "conventions.json").read_text())["conventions"]

    def test_hub_lists_every_convention_with_title_and_link(self):
        self.workspace.run("new", "alpha-con")
        self.workspace.run("new", "beta-con")
        self.workspace.edit_convention("alpha-con", title="Alpha Con", artifactUrl="https://example.test/alpha")
        self.workspace.edit_convention("beta-con", title="Beta Con", dates="May 1-2", place="Testville")
        result = self.workspace.run("hub")
        self.assertEqual(result.returncode, 0, result.stderr)
        by_id = {e["id"]: e for e in self.hub_entries()}
        self.assertEqual(sorted(by_id), ["alpha-con", "beta-con"])
        self.assertEqual(by_id["alpha-con"]["title"], "Alpha Con")
        self.assertEqual(by_id["alpha-con"]["url"], "https://example.test/alpha")
        self.assertEqual(by_id["beta-con"]["title"], "Beta Con")
        self.assertEqual(by_id["beta-con"]["url"], "../beta-con/index.html")
        self.assertEqual((by_id["beta-con"]["dates"], by_id["beta-con"]["place"]), ("May 1-2", "Testville"))

    def test_hub_shows_the_game_count_of_a_built_convention(self):
        self.workspace.run("new", "alpha-con")
        self.workspace.run("build", "alpha-con")
        self.workspace.run("hub")
        self.assertEqual(self.hub_entries()[0]["gameCount"], 0)

    def test_hub_leaves_the_game_count_empty_for_a_convention_not_built_yet(self):
        self.workspace.run("new", "alpha-con")
        self.workspace.run("hub")
        self.assertIsNone(self.hub_entries()[0]["gameCount"])


if __name__ == "__main__":
    unittest.main()
