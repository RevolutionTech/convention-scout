import json
import unittest

from cli_helpers import Workspace, needs_macos_tools


class NewConventionTest(unittest.TestCase):
    def setUp(self):
        self.workspace = Workspace()
        self.addCleanup(self.workspace.cleanup)

    def test_new_build_and_hub_work_with_no_data_folder_at_the_start(self):
        self.assertFalse(self.workspace.data.exists())
        results = [self.workspace.run("new", "demo"), self.workspace.run("build", "demo"), self.workspace.run("hub")]
        for result in results:
            self.assertEqual(result.returncode, 0, result.stderr)
        built = self.workspace.built_data("demo")
        self.assertEqual(built["games"], [])
        self.assertTrue((self.workspace.dist / "demo" / "index.html").is_file())
        hub = json.loads((self.workspace.dist / "hub" / "conventions.json").read_text())
        self.assertEqual([c["id"] for c in hub["conventions"]], ["demo"])

    def test_new_refuses_an_id_that_exists(self):
        self.workspace.run("new", "demo")
        result = self.workspace.run("new", "demo")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("exists already", result.stderr)

    def test_build_of_a_missing_convention_fails_with_a_message(self):
        result = self.workspace.run("build", "nowhere")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No convention 'nowhere'", result.stderr)

    def test_build_all_without_a_data_folder_succeeds_and_says_so(self):
        result = self.workspace.run("build-all")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No conventions", result.stdout)

    def test_hub_without_a_data_folder_succeeds_with_an_empty_list(self):
        result = self.workspace.run("hub")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No conventions", result.stdout)
        hub = json.loads((self.workspace.dist / "hub" / "conventions.json").read_text())
        self.assertEqual(hub["conventions"], [])
        self.assertTrue((self.workspace.dist / "hub" / "index.html").is_file())


if __name__ == "__main__":
    unittest.main()
