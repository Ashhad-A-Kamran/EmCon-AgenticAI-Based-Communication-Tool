from fastapi import FastAPI
from api.routes import router as api_router
#from core.config import settings
import uvicorn

app = FastAPI(title="Event Listener", version="1.0")

app.include_router(api_router)

if __name__ == "__main__":
    # uvicorn.run("app.main:app", host="0.0.0.0", port=settings.PORT, reload=True)
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
