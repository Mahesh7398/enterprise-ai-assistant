import unittest
from assistant.agents import route, parse_filters, orchestrate

class FakeClient:
    def get(self,filters):
        return {"rows":[{"month":"2025-01"}],"total_revenue_cents":12345,"total_orders":3}
class FakeIndex:
    def search(self,q):
        return [{"source":"refunds.md#1","text":"Refunds within 30 days.","score":.9}]

class AgentTests(unittest.TestCase):
    def test_data(self):
        result=orchestrate("Revenue APAC January 2025",FakeIndex(),FakeClient())
        self.assertEqual(result["route"],"data")
        self.assertIn("123.45",result["data"]["answer"])
        self.assertEqual(result["data"]["filters"],{"region":"APAC","month":"2025-01"})
    def test_retrieval(self):
        result=orchestrate("What is the refund policy?",FakeIndex(),FakeClient())
        self.assertEqual(result["knowledge"]["sources"][0]["id"],"refunds.md#1")
    def test_both(self):
        result=orchestrate("Revenue APAC and refund policy",FakeIndex(),FakeClient())
        self.assertEqual(result["route"],"both")
        self.assertIsNotNone(result["data"])
        self.assertIsNotNone(result["knowledge"])
    def test_refusal_and_unsupported(self):
        self.assertEqual(route("Drop table revenue"),"blocked")
        for q in ["Revenue last quarter","Revenue 2026","Revenue NA APAC","Revenue 2025-99",
                  "Top customers by revenue","Revenue region Australia"]:
            with self.assertRaises(ValueError):
                parse_filters(q)
    def test_no_data_on_outage(self):
        class Broken:
            def get(self,filters): raise OSError("down")
        result=orchestrate("Revenue NA",FakeIndex(),Broken())
        self.assertIn("unavailable",result["data"]["answer"])
