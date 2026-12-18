import os
from pathlib import Path
from fastapi import FastAPI
from pydantic import BaseModel, Field
from assistant.retrieval import Index,HashEmbedder
from assistant.ollama import Ollama
from assistant.agents import RevenueClient,orchestrate

def components():
    model=Ollama() if os.getenv("USE_OLLAMA")=="1" else None
    index=Index(os.getenv("KNOWLEDGE_INDEX","knowledge.sqlite"),model or HashEmbedder())
    return index,RevenueClient(),model

def create_app(index=None,client=None,llm=None):
    app=FastAPI(title="Enterprise AI Assistant",version="1.0")
    if index is None:
        index,client,llm=components()
    graph=None
    if os.getenv("USE_LANGGRAPH")=="1":
        from assistant.graph import build_graph
        graph=build_graph(index,client,llm)
    class Question(BaseModel):
        question: str=Field(min_length=3,max_length=500)
    @app.post("/ask")
    def ask(body: Question):
        return graph.invoke({"question":body.question})["result"] if graph else orchestrate(body.question,index,client,llm)
    @app.get("/health")
    def health():
        return {"status":"ready" if Path(getattr(index,"path","knowledge.sqlite")).exists() else "index_missing",
                "llm":"ollama" if llm else "extractive","workflow":"langgraph" if graph else "python"}
    return app

app=create_app()
