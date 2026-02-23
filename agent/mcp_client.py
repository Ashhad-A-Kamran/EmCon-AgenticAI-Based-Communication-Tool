# import asyncio
# from fastmcp import Client
# import json
# from react_agent import ReactAgent, llm

# query = '''Hi,

# Just wanted to confirm our meeting scheduled for tomorrow at 5:00 PM. Please let me know if this time still works for you.
# and today is saturday wit date 08-09-2025. pl;ease when you use google_calender tooll then pass parameters as input {{"date": "Tuesday", "time": "3:00 PM"}}
# when meet link created then send back email response to sender using send_emal tool sender email is
# muhammadosama.hq@gmail.com
# Best regards,'''

# sender = {
#         "name": "Osama",
#         "designation": "Developer",
#         "email": "muhammadosama.hq@gmail.com"
#     }

# # config = {
# #         "mcpServers": {
# #             "google_calendar": {"url": "http://127.0.0.1:8000/calendar_mcp_server"},
# #             "gmail": {"url":"http://127.0.0.1:8001/gmail_mcp_server"},
# #             "drive": {"url":"http://127.0.0.1:8002/drive_mcp_server"},  # use 127.0.0.1 to access
# #             "date": {"url":"http://127.0.0.1:8006/date_mcp_server"},    # outside container
# #             "doc_": {"url":"http://127.0.0.1:8003/doc_report_server"},   
# #         }
# #     }

# config = {
#     "mcpServers": {
#         "google_calendar": {"url": "http://calendar_server:8000/calendar_mcp_server"},
#         "gmail": {"url": "http://gmail_server:8001/gmail_mcp_server"},
#         "drive": {"url": "http://drive_server:8002/drive_mcp_server"},
#         "date": {"url": "http://date_server:8006/date_mcp_server"},
#         "doc_": {"url": "http://docs_server:8003/doc_report_server"},   
#     }
# }

# client = Client(config)

# async def mcp_entry_point():
#     async with client:
#         await client.ping()
#         tools = await client.list_tools()

#         tool_names = [tool.name for tool in tools]
#         print("TTTTTTTTTTTTOOOOOOOOOOLLLLLLLLLLLLLSSSSSSSSSSS")
#         print(tool_names)

#         agent = ReactAgent(llm, tool_names, client)

#         result = await agent.run(query, sender)
#         print(result)

# if __name__ == "__main__":
#     asyncio.run(mcp_entry_point())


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
