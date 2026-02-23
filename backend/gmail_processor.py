# # backend/email_processor_server.py
# import sys
# import os
# import asyncio
# from fastapi import FastAPI, HTTPException, APIRouter
# from google.auth.transport.requests import Request
# from fastapi.responses import JSONResponse
# from pydantic import BaseModel
# from typing import Dict, Optional
# import json
# import logging
# import base64
# import httpx
# import requests

# from dotenv import load_dotenv

# load_dotenv() 

# from email.message import EmailMessage
# from google.oauth2.credentials import Credentials
# from googleapiclient.discovery import build

# # # Add root dir to path to import from `auth/`
# # sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), "events_streaming"))
# # from auth.google_auth import get_credentials  

# from googleapiclient.discovery import build

# start_history_id = "35174"

# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)

# router = APIRouter()

# TOKEN_FILE = "./google_token.json"
# CREDENTIALS_FILE = "./google_credentials.json"

# SCOPES = [
#     'https://www.googleapis.com/auth/gmail.readonly',
#     'https://www.googleapis.com/auth/drive.metadata.readonly',
#     'https://www.googleapis.com/auth/calendar.readonly',
#     # Add more scopes if needed
# ]

# def get_credentials(scopes: Optional[list[str]] = None) -> Credentials:
#     """
#     Loads Google API credentials from google_token.json or initiates a browser login flow
#     if no valid token is found.
#     """
#     scopes = scopes or SCOPES
#     creds = None

#     if os.path.exists(TOKEN_FILE):
#         creds = Credentials.from_authorized_user_file(TOKEN_FILE, scopes)

#     if not creds or not creds.valid:
#         if creds and creds.expired and creds.refresh_token:
#             print("🔄 Refreshing Google access token...")
#             creds.refresh(Request())
#         else:
#             print("🌐 Opening browser for new Google login...")
#             flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, scopes)
#             creds = flow.run_local_server(port=0)

#         with open(TOKEN_FILE, "w") as token:
#             token.write(creds.to_json())

#     return creds

# async def run_mcp(query: str, sender: dict):
#     """Call MCP Agent with email body + sender info."""
#     url = "http://agent_service:8010/mcp/run"
#     try:
#         async with httpx.AsyncClient() as client:
#             response = await client.post(
#                 url,
#                 params={"query": query},
#                 json=sender,
#                 headers={"accept": "application/json", "Content-Type": "application/json"},
#                 timeout=60
#             )
#             response.raise_for_status()
#             return response.json()
#     except Exception as e:
#         return {"error": str(e)}

# def extract_header(headers, key):
#     for h in headers:
#         if h['name'].lower() == key.lower():
#             return h['value']
#     return None

# def decode_base64url(data):
#     # Gmail uses URL-safe base64
#     missing_padding = len(data) % 4
#     if missing_padding:
#         data += '=' * (4 - missing_padding)
#     return base64.urlsafe_b64decode(data).decode('utf-8')

# class Message(BaseModel):
#     data: str
#     messageId: Optional[str]
#     message_id: Optional[str]
#     publishTime: Optional[str]
#     publish_time: Optional[str]

# class EmailNotification(BaseModel):
#     message: Message
#     subscription: Optional[str]

# @router.post("/process-gmail")
# async def process_gmail(notification: EmailNotification):
    
#     try:
#         results = None
#         mcp_result = None
#         payload = notification.dict()
#         # Step 1: Get the JSON string inside `data`
#         data_str = payload["message"]["data"]
#         print(data_str)

#         # Step 2: Parse the JSON string to dictionary
#         data_dict = json.loads(data_str)
#         notification_history_id = str(data_dict["historyId"])
#         creds = get_credentials(SCOPES)
#         service = build('gmail', 'v1', credentials=creds)
#         # results = message = service.users().messages().get(userId='me', id=msg_id, format='full').execute()
#         # results = service.users().messages().list(userId='me').execute()
#         results = service.users().history().list(
#         userId='me',
#         startHistoryId=start_history_id,
#         historyTypes=['messageAdded'],
#         labelId='INBOX'
#         ).execute()

#         gmail_processor_history_id = str(results["historyId"])

#         print("gmail_processor_history_id", gmail_processor_history_id)
#         print("notification_history_id", notification_history_id)

#         if notification_history_id == gmail_processor_history_id:
#             history = results.get("history", [])

#             if not history:
#                 return None
            
#             latest_change = history[-1]
#             messages_added = latest_change.get("messagesAdded", [])

#             if not messages_added:
#                 return None
            
#             print(messages_added)
#             latest_message = messages_added[-1]["message"]

#             msg_id = latest_message["id"]

#             message = service.users().messages().get(userId='me', id=msg_id, format='full').execute()
            
#             payload = message.get("payload", {})
#             headers = payload.get("headers", [])

#             body = ""
#             if "parts" in payload:
#                 for part in payload["parts"]:
#                     if part["mimeType"] == "text/plain":
#                         body_data = part["body"].get("data")
#                         if body_data:
#                             body = decode_base64url(body_data)
#                             break  # stop at first text/plain
#             else:
#                 body_data = payload["body"].get("data")
#                 if body_data:
#                     body = decode_base64url(body_data)

#             from_email = extract_header(headers, "From")
#             to_email = extract_header(headers, "To")
#             subject = extract_header(headers, "Subject")
#             date = extract_header(headers, "Date")
#             msg_id = extract_header(headers, "Message-ID")

#             print("from_email: ", from_email)
#             print("to_email: ", to_email)
#             print("subject: ", subject)
#             print("date: ", date)
#             print("msg_id: ", msg_id)
#             print("body: ", body)

#             sender = {
#                 "name": "Osama",
#                 "designation": "Developer",
#                 "email": "muhammadosama.hq@gmail.com"
#             }

#             mcp_result = await run_mcp(body, sender)
#             print("MCP Result:", mcp_result)

#         return JSONResponse(content={"status": "processed", "mcp_result": mcp_result}, status_code=200)
#         #return JSONResponse(content={"status": "processed"}, status_code=200)

#     except Exception as e:
#         logger.exception("❌ Failed to process Gmail notification")
#         raise HTTPException(status_code=500, detail="Email processing error")





from fastapi import FastAPI, HTTPException, APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
import logging
import base64
import json
import httpx
import os
from typing import Optional
from pydantic import BaseModel
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google.auth.transport.requests import Request

from dotenv import load_dotenv
load_dotenv()

# ---------------- Logging ----------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

# ---------------- Google Config ----------------
TOKEN_FILE = "./google_token.json"
CREDENTIALS_FILE = "./google_credentials.json"

SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/drive.metadata.readonly',
    'https://www.googleapis.com/auth/calendar.readonly',
]

start_history_id = "35174"

# ---------------- Pydantic Models ----------------
class Message(BaseModel):
    data: str
    messageId: Optional[str]
    message_id: Optional[str]
    publishTime: Optional[str]
    publish_time: Optional[str]

class EmailNotification(BaseModel):
    message: Message
    subscription: Optional[str]

# ---------------- Gmail Auth ----------------
def get_credentials(scopes: Optional[list[str]] = None) -> Credentials:
    scopes = scopes or SCOPES
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, scopes)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            logger.info("🔄 Refreshing Google access token...")
            creds.refresh(Request())
        else:
            raise Exception("⚠️ Google credentials not found or invalid. Run auth flow.")
    return creds

# ---------------- MCP Call ----------------
async def run_mcp(query: str, sender: dict):
    url = "http://agent_service:8010/mcp/run"
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                params={"query": query},
                json=sender,
                headers={"accept": "application/json", "Content-Type": "application/json"},
                timeout=60
            )
            response.raise_for_status()
            return response.json()
    except Exception as e:
        return {"error": str(e)}

# ---------------- Gmail Helpers ----------------
def extract_header(headers, key):
    for h in headers:
        if h['name'].lower() == key.lower():
            return h['value']
    return None

def decode_base64url(data):
    missing_padding = len(data) % 4
    if missing_padding:
        data += '=' * (4 - missing_padding)
    return base64.urlsafe_b64decode(data).decode('utf-8')

# ---------------- WebSocket Management ----------------
active_connections: list[WebSocket] = []

async def connect_socket(websocket: WebSocket):
    await websocket.accept()
    active_connections.append(websocket)

def disconnect_socket(websocket: WebSocket):
    if websocket in active_connections:
        active_connections.remove(websocket)

async def broadcast_message(message: dict):
    disconnected = []
    for connection in active_connections:
        try:
            await connection.send_json(message)
        except WebSocketDisconnect:
            disconnected.append(connection)
    for conn in disconnected:
        disconnect_socket(conn)

# @router.websocket("/ws/mcp")
# async def websocket_endpoint(websocket: WebSocket):
#     """Frontend connects here to listen for MCP results"""
#     await connect_socket(websocket)
#     try:
#         while True:
#             data = await websocket.receive_text()  # optional
#             print("📩 Received from frontend:", data)
#     except WebSocketDisconnect:
#         disconnect_socket(websocket)
#         print("❌ Client disconnected")

@router.websocket("/ws/mcp")
async def websocket_endpoint(websocket: WebSocket):
    await connect_socket(websocket)
    try:
        # Send welcome/test message right away
        await websocket.send_json({"status": "connected", "msg": "👋 Hello from backend"})

        while True:
            data = await websocket.receive_text()
            print("📩 Received from frontend:", data)
            # Echo back just to confirm
            await websocket.send_json({"echo": data})
    except WebSocketDisconnect:
        disconnect_socket(websocket)
        print("❌ Client disconnected")

# ---------------- Gmail Notification Handler ----------------
@router.post("/process-gmail")
async def process_gmail(notification: EmailNotification):
    try:
        payload = notification.dict()
        data_str = payload["message"]["data"]
        data_dict = json.loads(data_str)
        notification_history_id = str(data_dict["historyId"])

        creds = get_credentials(SCOPES)
        service = build('gmail', 'v1', credentials=creds)

        results = service.users().history().list(
            userId='me',
            startHistoryId=start_history_id,
            historyTypes=['messageAdded'],
            labelId='INBOX'
        ).execute()

        gmail_processor_history_id = str(results["historyId"])
        logger.info(f"gmail_processor_history_id={gmail_processor_history_id}, notification_history_id={notification_history_id}")

        if notification_history_id == gmail_processor_history_id:
            print('backend me hon')
            history = results.get("history", [])
            if not history:
                return None

            latest_change = history[-1]
            messages_added = latest_change.get("messagesAdded", [])
            if not messages_added:
                return None

            latest_message = messages_added[-1]["message"]
            msg_id = latest_message["id"]

            message = service.users().messages().get(userId='me', id=msg_id, format='full').execute()
            payload = message.get("payload", {})
            headers = payload.get("headers", [])

            body = ""
            if "parts" in payload:
                for part in payload["parts"]:
                    if part["mimeType"] == "text/plain":
                        body_data = part["body"].get("data")
                        if body_data:
                            body = decode_base64url(body_data)
                            break
            else:
                body_data = payload["body"].get("data")
                if body_data:
                    body = decode_base64url(body_data)

            from_email = extract_header(headers, "From")
            subject = extract_header(headers, "Subject")

            sender = {
                "name": "Osama",
                "designation": "Developer",
                "email": "muhammadosama.hq@gmail.com"
            }

            mcp_result = await run_mcp(body, sender)
            logger.info(f"MCP Result: {mcp_result}")

            # ✅ Broadcast result to all connected websocket clients
            await broadcast_message({
                "status": "processed",
                "from": from_email,
                "subject": subject,
                "mcp_result": mcp_result
            })

        return JSONResponse(content={"status": "processed"}, status_code=200)

    except Exception:
        logger.exception("❌ Failed to process Gmail notification")
        raise HTTPException(status_code=500, detail="Email processing error")
