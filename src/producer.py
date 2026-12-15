import os, sys, json, subprocess, shutil
from pathlib import Path
from datetime import datetime, timezone
from config import WIDTH, HEIGHT, FPS, SECONDS, CHANNEL_NAME, PUBLISH_PRIVACY
from story_engine import make_episode
from youtube_upload import upload_video

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
STATE = ROOT / "state"
STATE.mkdir(exist_ok=True); WORK.mkdir(exist_ok=True)
STATE_FILE = STATE / "published.json"

def run(cmd):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(list(map(str, cmd)), check=True)

def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"published": {}}

def main():
    slot = os.environ.get("EPISODE_SLOT") or datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
    episode = make_episode(slot)
    state = load_state()
    if episode["episode_id"] in state["published"]:
        print("Duplicate slot already published; skipping:", episode["episode_id"])
        return
    ep_json = WORK / "episode.json"
    ep_json.write_text(json.dumps({**episode, "short_title": episode["short_title"]}, ensure_ascii=False), encoding="utf-8")
    silent = WORK / "silent.mp4"
    final = WORK / f"slapstick-orbit-{episode['episode_id']}.mp4"
    voice = WORK / "voice.wav"
    blender = shutil.which("blender"); ffmpeg = shutil.which("ffmpeg")
    espeak = shutil.which("espeak-ng") or shutil.which("espeak")
    if not blender or not ffmpeg or not espeak:
        raise RuntimeError("Required executable missing: Blender, FFmpeg, or espeak-ng")
    run([espeak, "-v", "en-us", "-s", "150", "-p", "48", "-a", "165", "-w", voice, episode["voice_text"]])
    run([blender, "-b", "--python", ROOT/"src"/"blender_scene.py", "--", "--episode", ep_json, "--out", silent])
    audio_filter = f"[1:a]apad=whole_dur={SECONDS},atrim=0:{SECONDS},volume=1.0[voice];sine=frequency=110:duration={SECONDS},volume=0.018[bed];[voice][bed]amix=inputs=2:duration=first:dropout_transition=2[a]"
    run([ffmpeg, "-y", "-i", silent, "-i", voice, "-filter_complex", audio_filter,
         "-map", "0:v:0", "-map", "[a]", "-vf", f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,fps={FPS},format=yuv420p",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "160k",
         "-t", str(SECONDS), "-movflags", "+faststart", final])
    video_id = upload_video(str(final), episode, os.environ.get("YT_CHANNEL_ID"))
    state["published"][episode["episode_id"]] = {
        "video_id": video_id, "title": episode["title"], "slot": slot,
        "published_at": datetime.now(timezone.utc).isoformat()
    }
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    print("SUCCESS:", video_id)

if __name__ == "__main__":
    main()
