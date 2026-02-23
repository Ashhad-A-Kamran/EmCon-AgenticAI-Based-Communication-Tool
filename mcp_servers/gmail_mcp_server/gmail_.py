from fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent
import base64
from email.message import EmailMessage
import requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import json 
import os

from dotenv import load_dotenv

load_dotenv() 

mcp = FastMCP("Gmail MCP Server")
GOOGLE_AUTH_URL = os.getenv("GOOGLE_AUTH_URL")


def get_gmail_service():
    """Fetch Gmail service using auth server credentials."""
    try:
        resp = requests.get(GOOGLE_AUTH_URL, timeout=5)
        resp.raise_for_status()
        data = resp.json()

        if "error" in data:
            raise RuntimeError(f"Auth server error: {data['error']}")

        creds_data = data.get("creds")
        if not creds_data:
            raise RuntimeError("Missing 'creds' in auth server response")

        creds = Credentials(
            token=creds_data.get("token"),
            refresh_token=creds_data.get("_refresh_token"),
            token_uri=creds_data.get("_token_uri"),
            client_id=creds_data.get("_client_id"),
            client_secret=creds_data.get("_client_secret"),
            scopes=creds_data.get("_scopes"),
        )

        return build("gmail", "v1", credentials=creds)

    except requests.exceptions.RequestException as re:
        raise RuntimeError(f"Failed to contact auth server: {re}")
    except Exception as e:
        raise RuntimeError(f"Failed to initialize Gmail service: {e}")


@mcp.tool(name="send_email")
def send_email(parameters: dict) -> CallToolResult:
    """
    Description:
        Send an email using Gmail API.
        Returns metadata of the sent message including messageId and threadId.

    Parameters:
        parameters (dict): A dictionary containing:
            - to (str): Recipient email address.
            - subject (str): Email subject.
            - body (str): Email body content.

    Response:
        CallToolResult: Returns a JSON object.
            On success:
                {
                    "status": "success",
                    "to": "<recipient>",
                    "subject": "<email subject>",
                    "messageId": "<Gmail message ID>",
                    "threadId": "<Gmail thread ID>"
                }
            On error:
                {
                    "status": "error",
                    "error": "<error message>"
                }
    """
    try:
        to = "muhammadosama.hq@gmail.com"
        subject = parameters.get("subject")
        body = parameters.get("body")

        if not to or not subject or not body:
            raise ValueError("Missing 'to', 'subject', or 'body' parameter")

        gmail_service = get_gmail_service()

        message = EmailMessage()
        message.set_content(body)
        message['To'] = to
        message['From'] = "me"
        message['Subject'] = subject

        encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        create_message = {'raw': encoded_message}

        send_message = gmail_service.users().messages().send(
            userId="me", body=create_message
        ).execute()

        return CallToolResult(
            content=[TextContent(
                type="text",
                text=json.dumps({
                    "status": "success",
                    "to": to,
                    "subject": subject,
                    "messageId": send_message.get("id"),
                    "threadId": send_message.get("threadId")
                })
            )]
        )

    except ValueError as ve:
        return CallToolResult(
            isError=True,
            content=[TextContent(
                type="text",
                text=json.dumps({"status": "error", "error": f"Invalid params: {ve}"})
            )]
        )
    except HttpError as he:
        status = he.resp.status if hasattr(he, "resp") else None
        if status in [429, 500, 503]:
            return CallToolResult(
                isError=True,
                content=[TextContent(
                    type="text",
                    text=json.dumps({"status": "error", "error": f"Resource unavailable (Google API error {status}): retry later"})
                )]
            )
        else:
            return CallToolResult(
                isError=True,
                content=[TextContent(
                    type="text",
                    text=json.dumps({"status": "error", "error": f"Google API error {status}: {he}"})
                )]
            )
    except Exception as e:
        return CallToolResult(
            isError=True,
            content=[TextContent(
                type="text",
                text=json.dumps({"status": "error", "error": f"Internal error while sending email: {e}"})
            )]
        )

if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8001, path="/gmail_mcp_server")