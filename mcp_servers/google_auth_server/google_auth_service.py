from fastapi import FastAPI
import os, pickle
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

app = FastAPI()

SCOPES = [
    'https://www.googleapis.com/auth/calendar',
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/documents'
]

TOKEN_FILE = "token.pickle"
CREDENTIALS_FILE = "credentials.json"

def init_services():
    """Authenticate and return credentials object with standard error handling."""
    try:
        creds = None

        if os.path.exists(TOKEN_FILE):
            try:
                with open(TOKEN_FILE, "rb") as token:
                    creds = pickle.load(token)
            except Exception as e:
                raise RuntimeError(f"Failed to load {TOKEN_FILE}: {e}")

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    raise RuntimeError(f"Failed to refresh credentials: {e}")
            else:
                if not os.path.exists(CREDENTIALS_FILE):
                    raise FileNotFoundError(f"{CREDENTIALS_FILE} not found for new credentials.")
                try:
                    flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
                    creds = flow.run_local_server(port=0, prompt="consent")
                except Exception as e:
                    raise RuntimeError(f"Failed to create new credentials: {e}")

            try:
                with open(TOKEN_FILE, "wb") as token:
                    pickle.dump(creds, token)
            except Exception as e:
                raise RuntimeError(f"Failed to save {TOKEN_FILE}: {e}")

        return creds

    except Exception as e:
        raise RuntimeError(f"init_services failed: {e}")


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/get_services")
def get_google_services():
    try:
        creds = init_services()
        return {
            "creds": {
                "token": creds.token,
                "_refresh_token": creds.refresh_token,
                "_token_uri": creds.token_uri,
                "_client_id": creds.client_id,
                "_client_secret": creds.client_secret,
                "_scopes": list(creds.scopes) if creds.scopes else [],
            }
        }
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("google_auth_service:app", host="0.0.0.0", port=9010, reload=True)