"""YouTube Data API upload with private-first visibility and resumable retries."""
import os, time, random
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request
from googleapiclient.errors import HttpError

SCOPES=[
 "https://www.googleapis.com/auth/youtube.upload",
 "https://www.googleapis.com/auth/youtube.readonly"
]


def _find_existing_upload(youtube, episode_id, channel_id=None):
    """Recover a prior successful upload if a runner died before saving its ID."""
    marker=f"ORBIT_EPISODE_ID={episode_id}"
    if channel_id:
        channel=youtube.channels().list(part="contentDetails",id=channel_id).execute()
    else:
        channel=youtube.channels().list(part="contentDetails",mine=True).execute()
    items=channel.get("items",[])
    if not items:
        return None
    uploads_id=items[0].get("contentDetails",{}).get("relatedPlaylists",{}).get("uploads")
    if not uploads_id:
        return None
    playlist=youtube.playlistItems().list(
        part="contentDetails",playlistId=uploads_id,maxResults=25
    ).execute()
    ids=[
        item.get("contentDetails",{}).get("videoId")
        for item in playlist.get("items",[])
        if item.get("contentDetails",{}).get("videoId")
    ]
    for start in range(0,len(ids),50):
        chunk=ids[start:start+50]
        if not chunk: continue
        details=youtube.videos().list(part="snippet,status",id=",".join(chunk)).execute()
        for item in details.get("items",[]):
            description=item.get("snippet",{}).get("description","")
            if marker in description:
                print("Recovered existing YouTube upload:",item["id"],flush=True)
                return item["id"]
    return None

def upload_video(path,episode,channel_id=None):
    required=["YT_CLIENT_ID","YT_CLIENT_SECRET","YT_REFRESH_TOKEN"]
    missing=[key for key in required if not os.environ.get(key)]
    if missing:
        raise RuntimeError("Missing GitHub Actions secrets: "+", ".join(missing))
    creds=Credentials(
        None,refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=SCOPES
    )
    creds.refresh(Request())
    youtube=build("youtube","v3",credentials=creds,cache_discovery=False)
    if channel_id:
        result=youtube.channels().list(part="id",mine=True).execute()
        owned=[item["id"] for item in result.get("items",[])]
        if channel_id not in owned:
            raise RuntimeError("Authenticated Google account does not own the configured YT_CHANNEL_ID.")
    # Idempotency guard: look for a previous upload bearing this episode marker.
    existing=_find_existing_upload(youtube,episode["episode_id"],channel_id)
    if existing:
        return existing
    privacy=os.environ.get("PUBLISH_PRIVACY","private").lower()
    if privacy not in ("private","unlisted","public"):
        raise ValueError("PUBLISH_PRIVACY must be private, unlisted or public.")
    description=episode["description"]
    marker=f"ORBIT_EPISODE_ID={episode['episode_id']}"
    if marker not in description:
        description=description.rstrip()+"\n\n"+marker
    body={
        "snippet":{
            "title":episode["title"][:100],
            "description":description[:5000],
            "tags":episode.get("tags",[])[:30],
            "categoryId":"24",
            "defaultLanguage":"en",
            "defaultAudioLanguage":"en-US"
        },
        "status":{"privacyStatus":privacy,"selfDeclaredMadeForKids":False}
    }
    media=MediaFileUpload(path,mimetype="video/mp4",chunksize=8*1024*1024,resumable=True)
    request=youtube.videos().insert(
        part="snippet,status",body=body,media_body=media,notifySubscribers=False
    )
    response=None
    retry=0
    while response is None:
        try:
            status,response=request.next_chunk()
            if status:
                print(f"YouTube upload: {int(status.progress()*100)}%",flush=True)
            retry=0
        except HttpError as exc:
            code=getattr(exc.resp,"status",0)
            if code not in (500,502,503,504,429) or retry>=8:
                raise
            delay=min(60,(2**retry)+random.random())
            print(f"Temporary YouTube API error {code}; retrying in {delay:.1f}s",flush=True)
            time.sleep(delay)
            retry+=1
    video_id=response.get("id")
    if not video_id:
        raise RuntimeError("YouTube API returned no video ID.")
    return video_id
