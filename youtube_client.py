import os
import google.oauth2.credentials
import google_auth_oauthlib.flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google.auth.transport.requests import Request
import json
from dotenv import load_dotenv

load_dotenv()

# Scopes required for fetching and posting comments
SCOPES = ['https://www.googleapis.com/auth/youtube.force-ssl']
CLIENT_SECRET_FILE = 'client_secret.json'
TOKEN_FILE = 'token.json'

def get_authenticated_service():
    """Builds and returns the YouTube service object with error handling."""
    creds = None
    if os.path.exists(TOKEN_FILE):
        try:
            creds = google.oauth2.credentials.Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
        except Exception:
            os.remove(TOKEN_FILE)
            creds = None
    
    try:
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception:
                    # If refresh fails, force re-auth
                    flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
                        CLIENT_SECRET_FILE, SCOPES)
                    creds = flow.run_local_server(port=0, prompt='consent')
            else:
                if not os.path.exists(CLIENT_SECRET_FILE):
                    raise FileNotFoundError(f"Missing {CLIENT_SECRET_FILE}")
                
                flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
                    CLIENT_SECRET_FILE, SCOPES)
                creds = flow.run_local_server(port=0, prompt='consent')
            
            # Save the credentials for the next run
            with open(TOKEN_FILE, 'w') as token:
                token.write(creds.to_json())

        return build('youtube', 'v3', credentials=creds)
    except Exception as e:
        print(f"Authentication Error: {e}")
        return None

def get_channel_id(youtube):
    """Fetches the channel ID of the authenticated user."""
    try:
        request = youtube.channels().list(
            part="id",
            mine=True
        )
        response = request.execute()
        if 'items' in response:
            return response['items'][0]['id']
    except Exception as e:
        print(f"Error getting channel ID: {e}")
    return None

def fetch_latest_comments():
    """Fetches the latest channel comments with quota and auth checks."""
    try:
        youtube = get_authenticated_service()
        if not youtube:
            return "AUTH_FAILED"
            
        channel_id = get_channel_id(youtube)
        if not channel_id:
            return "CHANNEL_NOT_FOUND"

        request = youtube.commentThreads().list(
            part="snippet",
            allThreadsRelatedToChannelId=channel_id,
            order="time",
            maxResults=50
        )
        response = request.execute()
        
        comments = []
        for item in response.get('items', []):
            snippet = item['snippet']['topLevelComment']['snippet']
            comments.append({
                'comment_id': item['snippet']['topLevelComment']['id'],
                'video_id': snippet['videoId'],
                'text': snippet['textDisplay'],
                'author': snippet['authorDisplayName'],
                'published_at': snippet['publishedAt'],
                'total_reply_count': item['snippet'].get('totalReplyCount', 0)
            })
        return comments
    except HttpError as e:
        if e.resp.status == 403:
            return "QUOTA_EXCEEDED"
        return []
    except Exception as e:
        print(f"Fetch error: {e}")
        return []

def post_reply(parent_id, text):
    """Posts a reply to a specific comment ID."""
    try:
        youtube = get_authenticated_service()
        if not youtube:
            return None
            
        request = youtube.comments().insert(
            part="snippet",
            body={
                "snippet": {
                    "parentId": parent_id,
                    "textOriginal": text
                }
            }
        )
        return request.execute()
    except Exception as e:
        print(f"Post error: {e}")
        return None
