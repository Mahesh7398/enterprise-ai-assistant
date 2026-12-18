import tempfile, unittest
from pathlib import Path
from assistant.retrieval import Index, HashEmbedder, cosine

class RetrievalTests(unittest.TestCase):
    def test_retrieval(self):
        with tempfile.TemporaryDirectory() as tmp:
            idx=Index(Path(tmp)/"index.sqlite",HashEmbedder())
            idx.build(Path(__file__).resolve().parents[1]/"knowledge")
            hits=idx.search("refund policy refund request")
            self.assertTrue(hits)
            self.assertTrue(hits[0]["source"].startswith("refunds.md"))
            self.assertEqual(idx.search(""),[])
            self.assertEqual(cosine([1,0],[1,0]),1)
    def test_dimension_mismatch(self):
        with self.assertRaises(ValueError):
            cosine([1],[1,2])
