"""Exercise independent converter and Doc4CF environments against real TF files."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class EditionTest(unittest.TestCase):
    def test_coverage_and_exports(self):
        converter = Path(__file__).resolve().parents[2] / "tei-to-tf"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            subprocess.run(
                [
                    "uv",
                    "run",
                    "--locked",
                    "--project",
                    str(converter),
                    "tei-to-tf",
                    str(converter / "tests/fixtures/edition.tei.xml"),
                    "--choice",
                    "edited",
                    "--apparatus",
                    "lemma",
                    "--output",
                    str(root / "bundle"),
                ],
                check=True,
            )
            tf = root / "bundle/tf"
            cli = Path(sys.executable).with_name("corpora-doc4cf")

            def run(operation, name, expected=0):
                out = root / name
                result = subprocess.run(
                    [cli, operation, tf, out], capture_output=True, text=True
                )
                self.assertEqual(result.returncode, expected, result.stderr)
                return out

            good = run("validate-tei", "good")
            self.assertTrue(json.loads((good / "verdict.json").read_text())["passed"])
            site = run("markdown", "site")
            for name in (
                "index.html",
                "audit.html",
                "markdown/index.md",
                "knowledge_graph.json",
            ):
                self.assertTrue((site / name).is_file(), name)

            tags = tf / "tei_tag.tf"
            header, rows = tags.read_text().split("\n\n", 1)
            for label, data in (
                ("misplaced", "1\tp\n" + rows),
                ("missing", rows.rstrip().rsplit("\n", 1)[0] + "\n"),
            ):
                tags.write_text(header + "\n\n" + data)
                out = run("validate-tei", label, 1)
                (finding,) = json.loads((out / "verdict.json").read_text())["findings"]
                self.assertEqual(finding["feature"], "tei_tag")
                if label == "misplaced":
                    self.assertEqual(finding["observed"]["character"], 1)
                else:
                    self.assertEqual(
                        finding["observed"]["element"] + 1,
                        finding["expected"]["element"],
                    )

            tags.write_text(header + "\n\n" + rows)
            parents = tf / "parent.tf"
            parents.write_text(parents.read_text().rstrip().rsplit("\n", 1)[0] + "\n")
            out = run("validate-tei", "missing-parent", 1)
            (finding,) = json.loads((out / "verdict.json").read_text())["findings"]
            self.assertEqual(finding["feature"], "parent")
            self.assertEqual(
                finding["sources"]["element"] + 1,
                finding["expected_sources"]["element"],
            )
