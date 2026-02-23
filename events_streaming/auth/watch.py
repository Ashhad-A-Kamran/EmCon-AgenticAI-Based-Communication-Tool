import os
import json
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'events_streaming', 'auth')))

from google_auth import get_credentials
from googleapiclient.discovery import build

TOPIC_NAME = 'projects/buddy-466104/topics/buddy-gmail-push-notifications'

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
    creds = get_credentials()
    service = build('gmail', 'v1', credentials=creds)

    setup_gmail_watch(service)