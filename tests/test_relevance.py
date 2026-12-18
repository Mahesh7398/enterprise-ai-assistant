import tempfile
import unittest
from pathlib import Path
from assistant.retrieval import Index, HashEmbedder


class RelevanceTests(unittest.TestCase):

    def test_unrelated_policy_is_filtered(self):
        with tempfile.TemporaryDirectory() as tmp:
            index = Index(
                Path(tmp) / "test.sqlite",
                HashEmbedder()
            )

            index.build(
                Path(__file__).resolve().parents[1] / "knowledge"
            )

            hits = index.search("What is the refund policy?")

            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0]["source"], "refunds.md#1")

    def test_no_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            index = Index(
                Path(tmp) / "test.sqlite",
                HashEmbedder()
            )

            index.build(
                Path(__file__).resolve().parents[1] / "knowledge"
            )

            self.assertEqual(index.search(""), [])
