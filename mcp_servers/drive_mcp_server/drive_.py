from fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent
import requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import json
import os
from dotenv import load_dotenv

load_dotenv() 

mcp = FastMCP("Google Drive MCP Server")

GOOGLE_AUTH_URL = os.getenv("GOOGLE_AUTH_URL")

def get_drive_service():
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



@mcp.tool(name="get_drive_file")
def get_drive_file(parameters: dict) -> CallToolResult:
    """
    Description:
        Search Google Drive for a single file by name.
        Returns metadata including file ID, MIME type, and view/download links.

    Parameters:
        parameters (dict): A dictionary containing:
            - filename (str): Name of the file to search for.

    Response:
        CallToolResult: Returns a JSON object.
            On success:
                {
                    "status": "success",
                    "file_id": "<file id>",
                    "file_name": "<file name>",
                    "mime_type": "<mime type>",
                    "web_view_link": "<view link>",
                    "web_content_link": "<download link if available>"
                }
            On error:
                {
                    "status": "error",
                    "error": "<error message>"
                }
    """
    try:
        filename = parameters.get("filename")
        if not filename:
            raise ValueError("Filename must be provided")

        drive_service = get_drive_service()
        response = drive_service.files().list(
            q=f"name contains '{filename}' and trashed = false",
            spaces='drive',
            fields='files(id, name, mimeType, webViewLink, webContentLink)',
            pageSize=1
        ).execute()

        files = response.get("files", [])
        if not files:
            return CallToolResult(
                isError=True,
                content=[TextContent(
                    type="text",
                    text=json.dumps({"status": "error", "error": f"No file found with name: {filename}"})
                )]
            )

        file = files[0]
        return CallToolResult(
            content=[TextContent(
                type="text",
                text=json.dumps({
                    "status": "success",
                    "file_id": file["id"],
                    "file_name": file["name"],
                    "mime_type": file["mimeType"],
                    "web_view_link": file.get("webViewLink"),
                    "web_content_link": file.get("webContentLink") or None
                })
            )]
        )

    except ValueError as ve:
        return CallToolResult(
            isError=True,
            content=[TextContent(type="text", text=json.dumps({"status": "error", "error": f"Invalid params: {ve}"}))]
        )
    except HttpError as he:
        status = he.resp.status if hasattr(he, "resp") else None
        if status in [429, 500, 503]:
            return CallToolResult(
                isError=True,
                content=[TextContent(type="text", text=json.dumps({
                    "status": "error",
                    "error": f"Resource unavailable (Google API error {status}): retry later"
                }))]
            )
        else:
            return CallToolResult(
                isError=True,
                content=[TextContent(type="text", text=json.dumps({
                    "status": "error",
                    "error": f"Google API error {status}: {he}"
                }))]
            )
    except Exception as e:
        return CallToolResult(
            isError=True,
            content=[TextContent(type="text", text=json.dumps({
                "status": "error",
                "error": f"Internal error while fetching file: {e}"
            }))]
        )


@mcp.tool(name="list_all_drive_files")
def list_all_drive_files() -> CallToolResult:
    """
    Description:
        List up to 100 non-trashed files in Google Drive with metadata.

    Parameters:
        None

    Response:
        CallToolResult: Returns a JSON object.
            On success:
                {
                    "status": "success",
                    "files": [
                        {"file_id": "...", "file_name": "...", "mime_type": "...", "web_view_link": "..."},
                        ...
                    ]
                }
            On error:
                {
                    "status": "error",
                    "error": "<error message>"
                }
    """
    try:
        drive_service = get_drive_service()
        response = drive_service.files().list(
            q="trashed = false",
            spaces='drive',
            fields='files(id, name, mimeType, webViewLink)',
            pageSize=100
        ).execute()

        files = response.get("files", [])
        if not files:
            return CallToolResult(
                isError=True,
                content=[TextContent(type="text", text=json.dumps({"status": "error", "error": "No files found in Google Drive."}))]
            )

        file_list = [
            {
                "file_id": f["id"],
                "file_name": f["name"],
                "mime_type": f["mimeType"],
                "web_view_link": f.get("webViewLink")
            }
            for f in files
        ]

        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps({
                "status": "success",
                "files": file_list
            }))]
        )

    except ValueError as ve:
        return CallToolResult(
            isError=True,
            content=[TextContent(type="text", text=json.dumps({"status": "error", "error": f"Invalid params: {ve}"}))]
        )
    except HttpError as he:
        status = he.resp.status if hasattr(he, "resp") else None
        if status in [429, 500, 503]:
            return CallToolResult(
                isError=True,
                content=[TextContent(type="text", text=json.dumps({
                    "status": "error",
                    "error": f"Resource unavailable (Google API error {status}): retry later"
                }))]
            )
        else:
            return CallToolResult(
                isError=True,
                content=[TextContent(type="text", text=json.dumps({
                    "status": "error",
                    "error": f"Google API error {status}: {he}"
                }))]
            )
    except Exception as e:
        return CallToolResult(
            isError=True,
            content=[TextContent(type="text", text=json.dumps({
                "status": "error",
                "error": f"Internal error while listing files: {e}"
            }))]
        )

if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8002, path="/drive_mcp_server")