from __future__ import annotations

import csv
import re
import unittest
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ID = re.compile(r"\bSRC-\d{3}\b")


class SourceLedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        with (ROOT / "research" / "source-ledger.csv").open(
            encoding="utf-8", newline=""
        ) as source:
            self.rows = list(csv.DictReader(source))

    def test_source_ids_and_required_evidence_fields_are_valid(self) -> None:
        ids = [row["id"] for row in self.rows]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate source IDs")
        for row in self.rows:
            with self.subTest(source=row["id"]):
                self.assertIsNotNone(SOURCE_ID.fullmatch(row["id"]))
                for field in (
                    "publisher",
                    "title",
                    "url",
                    "published_date",
                    "accessed_date",
                    "claim",
                    "chapter",
                    "freshness",
                    "status",
                ):
                    self.assertTrue(row[field].strip(), f"Missing {field}")
                parsed = urlsplit(row["url"])
                self.assertIn(parsed.scheme, ("http", "https"))
                self.assertTrue(parsed.netloc)
                date.fromisoformat(row["accessed_date"])
                self.assertIn(
                    row["freshness"],
                    ("durable", "evolving", "very recent evolving", "volatile"),
                )

    def test_published_manuscript_source_ids_resolve_to_ledger(self) -> None:
        known = {row["id"] for row in self.rows}
        paths = [
            *ROOT.joinpath("modules").glob("*/chapters/*.md"),
            *ROOT.joinpath("back-matter").glob("appendix-*.md"),
        ]
        for path in paths:
            referenced = set(SOURCE_ID.findall(path.read_text(encoding="utf-8")))
            with self.subTest(path=path.relative_to(ROOT)):
                self.assertEqual(
                    set(), referenced - known, "Unregistered manuscript source IDs"
                )


if __name__ == "__main__":
    unittest.main()
