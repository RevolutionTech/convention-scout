import re
import unittest

from cli_helpers import REPO

CONVENTION_SPECIFIC = [
    re.compile(r"\bpax", re.I),
    re.compile(r"first look", re.I),
    re.compile(r"386835"),
    re.compile(r"previewid=94"),
]
CODE_SUFFIXES = {".py", ".html", ".swift", ".js", ".css"}
TEXT_SUFFIXES = CODE_SUFFIXES | {".md"}
SCANNED_FOLDERS = ("app", "build", "docs", ".claude/skills")


class EntanglementTest(unittest.TestCase):
    def test_code_docs_and_skills_name_no_convention(self):
        offenders = []
        for folder in SCANNED_FOLDERS:
            for path in (REPO / folder).rglob("*"):
                if path.suffix not in TEXT_SUFFIXES or "__pycache__" in path.parts:
                    continue
                for number, line in enumerate(path.read_text().splitlines(), 1):
                    offenders += [f"{path.relative_to(REPO)}:{number}: {line.strip()[:80]}" for p in CONVENTION_SPECIFIC if p.search(line)]
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
