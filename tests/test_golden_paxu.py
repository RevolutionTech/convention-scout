import json
import shutil
import unittest

from cli_helpers import GOLDEN, REPO, Workspace, needs_macos_tools

REAL_CONVENTION = REPO / "data" / "conventions" / "paxu-2026"


@needs_macos_tools
@unittest.skipUnless(GOLDEN.is_dir(), "tests/golden/paxu-2026 is private and absent here")
@unittest.skipUnless((REAL_CONVENTION / "convention.json").is_file(), "data/conventions/paxu-2026/convention.json is private and absent here")
class GoldenPaxuTest(unittest.TestCase):
    def test_build_from_recorded_inputs_reproduces_the_expected_data(self):
        workspace = Workspace()
        self.addCleanup(workspace.cleanup)
        convention = workspace.data / "conventions" / "paxu-2026"
        convention.mkdir(parents=True)
        shutil.copyfile(REAL_CONVENTION / "convention.json", convention / "convention.json")
        shutil.copytree(GOLDEN / "input", convention / "inputs")
        shutil.copytree(GOLDEN / "cache" / "maps", convention / "maps")
        shutil.copytree(GOLDEN / "cache" / "bgg", workspace.cache / "paxu-2026" / "bgg")
        shutil.copytree(GOLDEN / "cache" / "thumbs", workspace.cache / "paxu-2026" / "thumbs")

        result = workspace.run("build", "paxu-2026", "--http-replay", GOLDEN / "http")

        self.assertEqual(result.returncode, 0, result.stderr)
        expected = json.loads((GOLDEN / "expected-data.json").read_text())
        actual = workspace.built_data("paxu-2026")
        for key, value in expected.items():
            if key != "generatedAt":
                self.assertEqual(actual[key], value, f"data.json key {key} differs")


if __name__ == "__main__":
    unittest.main()
