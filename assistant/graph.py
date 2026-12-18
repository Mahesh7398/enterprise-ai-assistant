"""Optional LangGraph implementation with an explicit supervisor and bounded branches."""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from assistant.agents import route, orchestrate

class State(TypedDict,total=False):
    question: str
    intent: str
    result: dict

def build_graph(index,client,llm=None):
    graph=StateGraph(State)
    graph.add_node("supervisor",lambda s:{"intent":route(s["question"])})
    # Distinct branches are explicit in the compiled graph; each uses the same tested tools.
    for name in ("data","knowledge","both","blocked"):
        graph.add_node(name,lambda s:{"result":orchestrate(s["question"],index,client,llm)})
        graph.add_edge(name,END)
    graph.add_edge(START,"supervisor")
    graph.add_conditional_edges("supervisor",lambda s:s["intent"],
                                {k:k for k in ("data","knowledge","both","blocked")})
    return graph.compile()
