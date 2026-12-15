import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]

def upload_video(path, episode, channel_id=None):
    required = ["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        raise RuntimeError("Missing GitHub Actions secrets: " + ", ".join(missing))
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=SCOPES,
    )
    creds.refresh(Request())
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    if channel_id:
        mine = youtube.channels().list(part="id", mine=True).execute()
        ids = [x["id"] for x in mine.get("items", [])]
        if channel_id not in ids:
            raise RuntimeError("Authenticated Google account does not own expected channel ID.")
    privacy = os.environ.get("PUBLISH_PRIVACY", "private").lower()
    if privacy not in ("private", "unlisted", "public"):
        raise ValueError("PUBLISH_PRIVACY must be private, unlisted, or public")
    body = {
        "snippet": {
            "title": episode["title"],
            "description": episode["description"],
            "tags": episode["tags"],
            "categoryId": "24",
            "defaultLanguage": "en",
        },
        "status": {"privacyStatus": privacy},
    }
    media = MediaFileUpload(path, mimetype="video/mp4", chunksize=8*1024*1024, resumable=True)
    request = youtube.videos().insert(
        part="snippet,status", body=body, media_body=media, notifySubscribers=False
    )
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Upload progress: {int(status.progress()*100)}%", flush=True)
    print("Uploaded video ID:", response["id"])
    return response["id"]
