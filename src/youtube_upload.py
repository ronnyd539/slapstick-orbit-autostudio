"""Resumable YouTube uploader. Secrets are read only from environment variables."""
import os, time, random
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request
from googleapiclient.errors import HttpError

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
        token=None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"], scopes=SCOPES,
    )
    creds.refresh(Request())
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    if channel_id:
        items = youtube.channels().list(part="id", mine=True).execute().get("items", [])
        if channel_id not in [x["id"] for x in items]:
            raise RuntimeError("Authenticated Google account does not own YT_CHANNEL_ID")
    privacy = os.environ.get("PUBLISH_PRIVACY", "private").lower()
    if privacy not in ("private", "unlisted", "public"):
        raise ValueError("PUBLISH_PRIVACY must be private, unlisted, or public")
    body = {
        "snippet": {
            "title": episode["title"], "description": episode["description"],
            "tags": episode["tags"], "categoryId": "24",
            "defaultLanguage": "en", "defaultAudioLanguage": "en-US",
        },
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    media = MediaFileUpload(path, mimetype="video/mp4", chunksize=8*1024*1024, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media, notifySubscribers=False)
    response = None; retries = 0
    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                print(f"YouTube upload: {int(status.progress()*100)}%", flush=True)
        except HttpError as exc:
            code = getattr(exc.resp, "status", 0)
            if code not in (429, 500, 502, 503, 504) or retries >= 5:
                raise
            retries += 1
            delay = min(60, (2 ** retries) + random.random())
            print(f"Transient YouTube upload error {code}; retrying in {delay:.1f}s", flush=True)
            time.sleep(delay)
    print("Uploaded video ID:", response["id"], flush=True)
    return response["id"]
