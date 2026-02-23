# from authlib.integrations.starlette_client import OAuth
# from app.core.config import settings

# oauth = OAuth()
# oauth.register(
#     name='google',
#     client_id=settings.GOOGLE_CLIENT_ID,
#     client_secret=settings.GOOGLE_CLIENT_SECRET,
#     access_token_url='https://oauth2.googleapis.com/token',
#     authorize_url='https://accounts.google.com/o/oauth2/auth',
#     api_base_url='https://www.googleapis.com/oauth2/v1/',
#     client_kwargs={'scope': 'https://www.googleapis.com/auth/gmail.readonly'}
# )


# import os
# import pickle
# from google.auth.transport.requests import Request
# from google.oauth2.credentials import Credentials
# from google_auth_oauthlib.flow import InstalledAppFlow
# from googleapiclient.discovery import build
# from googleapiclient.errors import HttpError

# # If modifying these scopes, delete the file token.json or token.pickle.
# SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

# def get_credentials():
#     """
#     Loads user credentials from token.json or initiates a browser login flow
#     if token is missing or expired.
#     """
#     creds = None

#     # Check for existing token
#     if os.path.exists("token.json"):
#         creds = Credentials.from_authorized_user_file("token.json", SCOPES)

#     # Refresh or initiate browser auth if needed
#     if not creds or not creds.valid:
#         if creds and creds.expired and creds.refresh_token:
#             print("🔄 Refreshing expired token...")
#             creds.refresh(Request())
#         else:
#             print("🌐 Opening browser for new login...")
#             flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
#             creds = flow.run_local_server(port=0)

#         # Save the credentials for future runs
#         with open("token.json", "w") as token:
#             token.write(creds.to_json())

#     return creds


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
