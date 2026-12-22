"""YouTube Data API uploader with scope-isolated optional caption support.

Video publishing uses only the scopes already granted to the existing automation:
  - youtube.upload
  - youtube.readonly

Native captions need youtube.force-ssl. That scope is requested with a SEPARATE
credential refresh after the video is uploaded. If the saved refresh token lacks
that permission, caption insertion is skipped and the MP4 upload still succeeds.
The SRT file remains available in the GitHub Actions artifact.
"""
import os
import time
import random
import re

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google.auth.exceptions import RefreshError
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

VIDEO_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]
CAPTION_SCOPES = [
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def _credentials(scopes):
    required = ["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"]
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        raise RuntimeError("Missing GitHub Actions secrets: " + ", ".join(missing))
    return Credentials(
        None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=scopes,
    )


def clean_public_description(description):
    """Strip internal production notes from new public YouTube descriptions."""
    text = str(description or "")
    unwanted = re.compile(
        r"(?im)^[ \t]*(?:"
        r"Creative planning assisted by ChatGPT\.[^\r\n]*|"
        r"Original Orbit cartoon production by Slapstick Orbit\.?|"
        r"Episode reference:[ \t]*ORBIT-[^\r\n]*|"
        r"ORBIT_EPISODE_ID=[A-Za-z0-9_-]+"
        r")[ \t]*$"
    )
    text = unwanted.sub("", text)
    text = re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", text)
    return text.strip()

def _video_service():
    """Refresh only the scopes known to be granted by the existing token."""
    creds = _credentials(VIDEO_SCOPES)
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def _caption_service():
    """Optional separate force-ssl grant, using its own OAuth client and token.

    These three GitHub secrets are independent from the working video-upload
    credentials. If they are absent or invalid, native captions are skipped.
    """
    required = [
        "YT_CAPTION_CLIENT_ID",
        "YT_CAPTION_CLIENT_SECRET",
        "YT_CAPTION_REFRESH_TOKEN",
    ]
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        raise RuntimeError(
            "Optional native captions are not configured. Add GitHub secrets: "
            + ", ".join(missing)
        )
    creds = Credentials(
        None,
        refresh_token=os.environ["YT_CAPTION_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CAPTION_CLIENT_ID"],
        client_secret=os.environ["YT_CAPTION_CLIENT_SECRET"],
        scopes=CAPTION_SCOPES,
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def episode_recovery_tag(episode_id):
    """Deterministic internal YouTube tag; never appears in the description."""
    safe = re.sub(r"[^a-zA-Z0-9]", "", str(episode_id)).lower()[:20]
    if not safe:
        raise ValueError("Episode ID cannot produce a recovery tag.")
    return "orbit_internal_" + safe


def _find_existing_upload(youtube, episode_id, channel_id=None):
    """Recover a prior upload if a runner died before committing its video ID."""
    marker = f"ORBIT_EPISODE_ID={episode_id}"
    if channel_id:
        channel = youtube.channels().list(part="contentDetails", id=channel_id).execute()
    else:
        channel = youtube.channels().list(part="contentDetails", mine=True).execute()
    items = channel.get("items", [])
    if not items:
        return None
    uploads_id = items[0].get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
    if not uploads_id:
        return None
    playlist = youtube.playlistItems().list(
        part="contentDetails", playlistId=uploads_id, maxResults=50
    ).execute()
    ids = [
        item.get("contentDetails", {}).get("videoId")
        for item in playlist.get("items", [])
        if item.get("contentDetails", {}).get("videoId")
    ]
    for start in range(0, len(ids), 50):
        chunk = ids[start:start + 50]
        if not chunk:
            continue
        details = youtube.videos().list(
            part="snippet,status", id=",".join(chunk)
        ).execute()
        recovery_tag = episode_recovery_tag(episode_id)
        for item in details.get("items", []):
            snippet = item.get("snippet", {})
            description = snippet.get("description", "")
            tags = set(snippet.get("tags", []) or [])
            # New uploads are recovered through hidden tag metadata. The old
            # description marker remains supported for videos uploaded pre-patch.
            if marker in description or recovery_tag in tags:
                print("Recovered existing YouTube upload:", item["id"], flush=True)
                return item["id"]
    return None


def _ensure_caption_track(video_id, caption_path):
    """Try native English captions independently; never fail the video upload."""
    enabled = os.environ.get("YT_UPLOAD_CAPTIONS", "true").strip().lower() in (
        "1", "true", "yes", "on"
    )
    if not enabled:
        print("Native caption upload disabled; SRT remains in the run artifact.", flush=True)
        return False
    if not caption_path or not os.path.isfile(caption_path):
        print("Caption SRT missing; video upload remains successful.", flush=True)
        return False

    try:
        caption_youtube = _caption_service()
    except RefreshError as exc:
        print(
            "Native captions skipped: the optional caption grant is missing or does "
            "not include youtube.force-ssl. Video upload is unaffected; timed SRT "
            f"remains in the Actions artifact. Details: {exc}",
            flush=True,
        )
        return False
    except Exception as exc:
        print(
            "Native caption authorization unavailable; video upload remains successful. "
            f"Details: {exc!r}",
            flush=True,
        )
        return False

    try:
        tracks = caption_youtube.captions().list(
            part="snippet", videoId=video_id
        ).execute().get("items", [])
        for track in tracks:
            snippet = track.get("snippet", {})
            if (
                snippet.get("language") == "en"
                and snippet.get("name") == "English (US) — Slapstick Orbit"
            ):
                print("English (US) caption track already exists; skipping duplicate.", flush=True)
                return True

        media = MediaFileUpload(
            caption_path, mimetype="application/octet-stream", resumable=True
        )
        result = caption_youtube.captions().insert(
            part="snippet",
            body={
                "snippet": {
                    "videoId": video_id,
                    "language": "en",
                    "name": "English (US) — Slapstick Orbit",
                    "isDraft": False,
                }
            },
            media_body=media,
        ).execute()
        print("Native English captions uploaded:", result.get("id", "(no caption id)"), flush=True)
        return True
    except HttpError as exc:
        code = getattr(exc.resp, "status", 0)
        print(
            f"Native captions skipped after HTTP {code}; video remains uploaded "
            "and SRT is retained in the run artifact.",
            flush=True,
        )
        return False
    except Exception as exc:
        print(
            "Native captions skipped; video remains uploaded and SRT is retained. "
            f"Details: {exc!r}",
            flush=True,
        )
        return False


def _video_tags(episode):
    tags = []
    for value in episode.get("tags", []) or []:
        value = str(value).strip()
        if value and value not in tags:
            tags.append(value[:100])
    internal = episode_recovery_tag(episode["episode_id"])
    # YouTube limits tags by count and aggregate characters. Reserve one slot
    # for the internal recovery marker and leave a margin below 500 characters.
    tags = tags[:29]
    while tags and sum(len(x) for x in tags) + len(internal) > 470:
        tags.pop()
    tags.append(internal)
    return tags


def upload_video(path, episode, channel_id=None, caption_path=None):
    # Critical fix: this service does NOT request youtube.force-ssl.
    youtube = _video_service()

    if channel_id:
        result = youtube.channels().list(part="id", mine=True).execute()
        owned = [item["id"] for item in result.get("items", [])]
        if channel_id not in owned:
            raise RuntimeError(
                "Authenticated Google account does not own the configured YT_CHANNEL_ID."
            )

    existing = _find_existing_upload(youtube, episode["episode_id"], channel_id)
    if existing:
        _ensure_caption_track(existing, caption_path)
        return existing

    privacy = os.environ.get("PUBLISH_PRIVACY", "private").lower()
    if privacy not in ("private", "unlisted", "public"):
        raise ValueError("PUBLISH_PRIVACY must be private, unlisted or public.")

    # Public description contains story copy only; identifiers remain in internal state.
    description = clean_public_description(episode.get("description", ""))

    body = {
        "snippet": {
            "title": episode["title"][:100],
            "description": description[:5000],
            # Hidden metadata tag preserves crash-recovery deduplication without
            # exposing internal episode IDs in the public description.
            "tags": _video_tags(episode),
            "categoryId": "24",
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en-US",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(
        path, mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True
    )
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
        notifySubscribers=False,
    )
    response = None
    retry = 0
    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                print(f"YouTube upload: {int(status.progress() * 100)}%", flush=True)
            retry = 0
        except HttpError as exc:
            code = getattr(exc.resp, "status", 0)
            if code not in (429, 500, 502, 503, 504) or retry >= 8:
                raise
            delay = min(60, (2 ** retry) + random.random())
            print(
                f"Temporary YouTube API error {code}; retrying in {delay:.1f}s",
                flush=True,
            )
            time.sleep(delay)
            retry += 1

    video_id = response.get("id")
    if not video_id:
        raise RuntimeError("YouTube API returned no video ID.")

    # Optional step runs only after video upload succeeds.
    _ensure_caption_track(video_id, caption_path)
    return video_id
