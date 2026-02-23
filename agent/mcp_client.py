from fastapi import FastAPI
from contextlib import asynccontextmanager
from fastmcp import Client
from react_agent import ReactAgent, llm

config = {
    "mcpServers": {
        "google_calendar": {"url": "http://calendar_server:8000/calendar_mcp_server"},
        "gmail": {"url": "http://gmail_server:8001/gmail_mcp_server"},
        "drive": {"url": "http://drive_server:8002/drive_mcp_server"},
        "date": {"url": "http://date_server:8006/date_mcp_server"},
        "doc_": {"url": "http://docs_server:8003/doc_report_server"},
    }
}

client = Client(config)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup
    await client.__aenter__()
    await client.ping()
    print("✅ MCP client connected")
    yield
    # shutdown
    await client.__aexit__(None, None, None)
    print("🛑 MCP client disconnected")

app = FastAPI(lifespan=lifespan)

@app.post("/mcp/run")
async def run_mcp(query: str, sender: dict):
    tools = await client.list_tools()
    agent = ReactAgent(llm, [tool.name for tool in tools], client)
    result = await agent.run(query, sender)
    print("result", result)
    return {"result": result}



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("mcp_client:app", host="0.0.0.0", port=8010, reload=False)
