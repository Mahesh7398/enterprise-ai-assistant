"""Read-only MCP tool, callable by compatible local clients over stdio."""
from mcp.server.fastmcp import FastMCP
from assistant.service import components
from assistant.agents import orchestrate

mcp=FastMCP("Portfolio enterprise analytics")
index,client,llm=components()

@mcp.tool()
def ask_portfolio_assistant(question:str)->dict:
    """Query synthetic aggregate revenue and fictional business policies."""
    if not 3<=len(question)<=500:
        return {"error":"Question must contain 3–500 characters."}
    return orchestrate(question,index,client,llm)

if __name__=="__main__":
    mcp.run(transport="stdio")
