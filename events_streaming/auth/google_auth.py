import os
from typing import Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

# Define all required Google API scopes here
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/drive.metadata.readonly',
    'https://www.googleapis.com/auth/calendar.readonly',
    # Add more scopes if needed
]

# Base directory for auth folder (relative to this script)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Token and credentials path
TOKEN_FILE = os.path.join(BASE_DIR, "google_token.json")
CREDENTIALS_FILE = os.path.join(BASE_DIR, "google_credentials.json")  # Adjust as needed

def get_credentials(scopes: Optional[list[str]] = None) -> Credentials:
    """
    Loads Google API credentials from google_token.json or initiates a browser login flow
    if no valid token is found.
    """
    scopes = scopes or SCOPES
    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, scopes)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("🔄 Refreshing Google access token...")
            creds.refresh(Request())
        else:
            print("🌐 Opening browser for new Google login...")
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, scopes)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    return creds

# ✅ RUN THIS TO TEST AUTH FLOW
if __name__ == "__main__":
    creds = get_credentials()
    print("✅ Google credentials acquired successfully!")
    print(f"Access token (short): {creds.token[:20]}...")
