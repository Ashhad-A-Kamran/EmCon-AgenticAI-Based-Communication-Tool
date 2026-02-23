from fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent
import markdown
from googleapiclient.http import MediaIoBaseUpload
from io import BytesIO
import requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import json
import os
from dotenv import load_dotenv

load_dotenv() 

mcp = FastMCP("Google Report Writer MCP Server")

GOOGLE_AUTH_URL = os.getenv("GOOGLE_AUTH_URL")

def get_doc_service():
    """Fetch Google Drive service using auth server credentials."""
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

        return build("drive", "v3", credentials=creds)

    except requests.exceptions.RequestException as re:
        raise RuntimeError(f"Failed to contact auth server: {re}")
    except Exception as e:
        raise RuntimeError(f"Failed to init drive service: {e}")


@mcp.tool(name="generate_report_doc")
def generate_report_doc(parameters: dict) -> CallToolResult:
    """
    Description:
        Generate a Google Document from markdown content.
        Converts markdown text to a Google Doc, uploads it to the user's Drive,
        and returns the document's ID and web view link.

    Parameters:
        parameters (dict): A dictionary containing the following keys:
            - content (str): Markdown-formatted text to be converted into a Google Doc.
            - title (str): The title of the Google Doc to be created.

    Response:
        CallToolResult: Returns the result as a JSON object.
            On success:
                {
                    "status": "success",
                    "doc_url": "<Google Doc view link>",
                    "doc_id": "<Google Doc file ID>"
                }
            On error:
                {
                    "status": "error",
                    "error": "<error message>"
                }
    """
    try:
        content = parameters.get("content")
        title = parameters.get("title")

        if not content or not title:
            raise ValueError("Missing 'content' or 'title' parameter")

        html_content = markdown.markdown(content)
        buffer = BytesIO(html_content.encode("utf-8"))
        buffer.seek(0)

        drive_service = get_doc_service()

        media = MediaIoBaseUpload(buffer, mimetype="text/html", resumable=True)
        file_metadata = {
            "name": title.strip(),
            "mimeType": "application/vnd.google-apps.document"
        }

        created_file = drive_service.files().create(
            body=file_metadata,
            media_body=media,
            fields="id, webViewLink"
        ).execute()

        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps({
                "status": "success",
                "doc_url": created_file.get("webViewLink"),
                "doc_id": created_file.get("id")
            }))]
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
                text=json.dumps({"status": "error", "error": f"Internal error while creating Google Doc: {e}"})
            )]
        )

if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8003, path="/doc_report_server")