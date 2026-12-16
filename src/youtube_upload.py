import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request

SCOPES=["https://www.googleapis.com/auth/youtube.upload","https://www.googleapis.com/auth/youtube.readonly"]

def upload_video(path,episode,channel_id=None):
    keys=["YT_CLIENT_ID","YT_CLIENT_SECRET","YT_REFRESH_TOKEN"]
    missing=[k for k in keys if not os.environ.get(k)]
    if missing:raise RuntimeError("Missing GitHub secrets: "+", ".join(missing))
    c=Credentials(None,refresh_token=os.environ["YT_REFRESH_TOKEN"],
      token_uri="https://oauth2.googleapis.com/token",client_id=os.environ["YT_CLIENT_ID"],
      client_secret=os.environ["YT_CLIENT_SECRET"],scopes=SCOPES)
    c.refresh(Request());yt=build("youtube","v3",credentials=c,cache_discovery=False)
    if channel_id:
        items=yt.channels().list(part="id",mine=True).execute().get("items",[])
        if channel_id not in [x["id"] for x in items]:
            raise RuntimeError("Authenticated Google account does not own configured YT_CHANNEL_ID")
    privacy=os.environ.get("PUBLISH_PRIVACY","private").lower()
    if privacy not in ("private","unlisted","public"):raise ValueError("Invalid PUBLISH_PRIVACY")
    body={"snippet":{"title":episode["title"],"description":episode["description"],
       "tags":episode["tags"],"categoryId":"24","defaultLanguage":"en",
       "defaultAudioLanguage":"en-US"},
       "status":{"privacyStatus":privacy}}
    media=MediaFileUpload(path,mimetype="video/mp4",chunksize=8*1024*1024,resumable=True)
    req=yt.videos().insert(part="snippet,status",body=body,media_body=media,notifySubscribers=False)
    response=None
    while response is None:
        status,response=req.next_chunk()
        if status:print("Upload progress:",int(status.progress()*100),"%")
    return response["id"]
