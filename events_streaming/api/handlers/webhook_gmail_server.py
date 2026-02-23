from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict
import requests
import base64
import logging
import httpx

router = APIRouter()

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Gmail backend endpoint
BACKEND_URL = "http://backend:9000/gmail/process-gmail"

class PubSubMessage(BaseModel):
    message: Dict[str, str]
    subscription: Optional[str]

@router.get("/health")
async def health():
    return {"status": "ok"}

@router.post("/pubsub-handler")
async def pubsub_handler(envelope: PubSubMessage):
    try:
        message = envelope.message
        if "data" not in message:
            raise HTTPException(status_code=400, detail="Missing 'data' in message")

        # Decode base64 message body
        decoded_data = base64.b64decode(message["data"]).decode("utf-8")
        message["data"] = decoded_data
        envelope = envelope.dict()
        logger.info(f"📩 Received Pub/Sub Message: {envelope}")

        # Push to backend
        # async with httpx.AsyncClient() as client:
        #     response = await client.post(BACKEND_URL, json=envelope)
        #     if response.status_code != 200:
        #         logger.warning(f"⚠️ Backend rejected message: {response.status_code} - {response.text}")

        response = requests.post(BACKEND_URL, json=envelope)
        if response.status_code != 200:
            logger.warning(f"⚠️ Backend rejected message: {response.status_code} - {response.text}")
            
        return JSONResponse(content={"status": "ok"}, status_code=200)

    except Exception as e:
        logger.exception("❌ Error while handling Pub/Sub message")
        raise HTTPException(status_code=500, detail="Internal server error")
