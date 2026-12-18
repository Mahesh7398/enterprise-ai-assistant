import importlib.util, unittest
from fastapi.testclient import TestClient
from assistant.service import create_app
from test_agents import FakeClient, FakeIndex

class ServiceTests(unittest.TestCase):
    def test_api(self):
        client=TestClient(create_app(FakeIndex(),FakeClient()))
        result=client.post("/ask",json={"question":"Revenue NA"})
        self.assertEqual(result.status_code,200)
        self.assertIn("123.45",result.json()["data"]["answer"])
        self.assertEqual(client.post("/ask",json={"question":""}).status_code,422)

    @unittest.skipUnless(importlib.util.find_spec("langgraph"),"LangGraph not installed")
    def test_graph(self):
        from assistant.graph import build_graph
        graph=build_graph(FakeIndex(),FakeClient())
        for question,route in [("Revenue NA","data"),("Refund policy","knowledge"),
                               ("Revenue and refund policy","both"),("Drop table","blocked")]:
            self.assertEqual(graph.invoke({"question":question})["result"]["route"],route)
