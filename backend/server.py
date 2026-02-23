from fastapi import FastAPI
from gmail_processor import router as gmail_router
#from outlook_processor import router as outlook_router

app = FastAPI(title="Backend Server", version="1.0")

# Register routers for Gmail and Outlook
app.include_router(gmail_router, prefix="/gmail", tags=["Gmail"])
#app.include_router(outlook_router, prefix="/outlook", tags=["Outlook"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=9000, reload=True)
