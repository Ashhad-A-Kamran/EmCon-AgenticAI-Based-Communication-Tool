import os
from googleapiclient.discovery import build
from typing import Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
import json

TOPIC_NAME = 'projects/buddy-466104/topics/buddy-gmail-push-notifications'

TOKEN_FILE = "./google_token.json"
CREDENTIALS_FILE = "./google_credentials.json"

SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/drive.metadata.readonly',
    'https://www.googleapis.com/auth/calendar.readonly',
    # Add more scopes if needed
]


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

def setup_gmail_watch(service):
    """
    Send a watch request to Gmail to listen for INBOX updates.
    """
    request_body = {
        'labelIds': ['INBOX'],
        'topicName': TOPIC_NAME,
        'labelFilterBehavior': 'INCLUDE'
    }

    try:
        response = service.users().watch(userId='me', body=request_body).execute()
        print("✅ Watch request successful!")
        print(json.dumps(response, indent=2))
        # Save the returned historyId for future delta tracking
        with open('history_id.txt', 'w') as f:
            f.write(str(response.get('historyId')))
    except Exception as e:
        print("❌ Error setting up Gmail watch:")
        print(e)

if __name__ == '__main__':
    creds = get_credentials(SCOPES)
    service = build('gmail', 'v1', credentials=creds)

    setup_gmail_watch(service)



