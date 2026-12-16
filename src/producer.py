"""Safe producer: story -> illustrated render -> voice/SFX -> validated MP4 -> YouTube."""
import json, os, shutil, subprocess, sys
from pathlib import Path
from datetime import datetime, timezone
from story_engine import make_episode
from config import DURATION, UPSCALE_WIDTH, UPSCALE_HEIGHT

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/"work"; STATE=ROOT/"state"; WORK.mkdir(exist_ok=True); STATE.mkdir(exist_ok=True)
STATE_FILE=STATE/"published.json"

def run(cmd):
    print("+", " ".join(map(str,cmd)), flush=True)
    subprocess.run(list(map(str,cmd)), check=True)

def read_state():
    if not STATE_FILE.exists(): return {"published":{}}
    try:
        data=json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if not isinstance(data.get("published"),dict): raise ValueError("published is not an object")
        return data
    except Exception as exc:
        raise RuntimeError(f"Duplicate-prevention state is unreadable; refusing to publish: {exc}")

def probe_media(path):
    ffprobe=shutil.which("ffprobe")
    if not ffprobe:return None
    r=subprocess.run([ffprobe,"-v","error","-show_streams","-show_format","-of","json",str(path)],capture_output=True,text=True,check=True)
    return json.loads(r.stdout)

def duration_of(path):
    info=probe_media(path)
    return float(info["format"]["duration"]) if info else None

def validate_final(path):
    info=probe_media(path)
    if not info:raise RuntimeError("ffprobe is required to validate the final MP4")
    streams=info.get("streams",[])
    video=next((x for x in streams if x.get("codec_type")=="video"),None)
    audio=next((x for x in streams if x.get("codec_type")=="audio"),None)
    if not video or not audio:raise RuntimeError("Final MP4 must contain both video and audio streams")
    if (int(video.get("width",0)),int(video.get("height",0)))!=(UPSCALE_WIDTH,UPSCALE_HEIGHT):
        raise RuntimeError(f"Final video dimensions are {video.get('width')}x{video.get('height')}, expected {UPSCALE_WIDTH}x{UPSCALE_HEIGHT}")
    vd=float(video.get("duration") or info["format"]["duration"])
    if abs(vd-DURATION)>.7:raise RuntimeError(f"Final video stream duration {vd:.2f}s is invalid; expected {DURATION}s")

def main():
    slot=os.environ.get("EPISODE_SLOT") or datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
    state=read_state()
    # Slot-level idempotency protects scheduled reruns, even if GitHub starts late.
    if any(item.get("slot")==slot for item in state["published"].values() if isinstance(item,dict)):
        print("This scheduled slot has already been uploaded; skipping:",slot);return
    # Avoid recently used story combinations, not just repeated timestamps.
    recent_signatures={item.get("story_signature") for item in list(state["published"].values())[-120:] if isinstance(item,dict)}
    episode=None
    for attempt in range(500):
        candidate=make_episode(slot if attempt==0 else f"{slot}-variation-{attempt}")
        if candidate.get("story_signature") not in recent_signatures:
            episode=candidate;break
    if episode is None:
        raise RuntimeError("Could not generate a fresh story after 500 variations; refusing to repeat recent content")
    if episode["episode_id"] in state["published"]:
        print("Episode ID already exists; skipping:",episode["episode_id"]);return
    epfile=WORK/"episode.json";epfile.write_text(json.dumps(episode,ensure_ascii=False,indent=2),encoding="utf-8")
    silent=WORK/"silent.mp4";voice=WORK/"voice.wav";fx=WORK/"original_music_sfx.wav"
    final=WORK/f"slapstick-orbit-{episode['episode_id']}.mp4"
    ffmpeg=shutil.which("ffmpeg");tts=shutil.which("espeak-ng") or shutil.which("espeak")
    if not ffmpeg or not tts:raise RuntimeError("FFmpeg and espeak-ng are required")
    run([sys.executable,ROOT/"src"/"2d_scene.py",epfile,silent])
    if not silent.exists() or silent.stat().st_size<150000:raise RuntimeError("Scene renderer produced no valid video; upload cancelled")
    vd=duration_of(silent)
    if vd is not None and abs(vd-DURATION)>.7:raise RuntimeError(f"Silent video duration {vd:.2f}s; expected {DURATION}s")
    run([tts,"-v","en-us","-s","195","-p","48","-a","170","-w",voice,episode["voice_text"]])
    run([sys.executable,ROOT/"src"/"audio_engine.py",epfile,fx])
    # Dialogue is kept forward; backing track/SFX sits beneath it, then loudness is normalized.
    mix=f"[1:a]apad=whole_dur={DURATION},atrim=0:{DURATION},volume=1.0[voice];[2:a]volume=0.46[fx];[voice][fx]amix=inputs=2:duration=longest:dropout_transition=1,loudnorm=I=-16:TP=-1.5:LRA=11[a]"
    run([ffmpeg,"-hide_banner","-y","-i",silent,"-i",voice,"-i",fx,"-filter_complex",mix,
         "-map","0:v:0","-map","[a]","-vf",f"scale={UPSCALE_WIDTH}:{UPSCALE_HEIGHT}:flags=bicubic,format=yuv420p",
         "-c:v","libx264","-preset","fast","-crf","20","-c:a","aac","-b:a","160k","-t",str(DURATION),"-movflags","+faststart",final])
    if not final.exists() or final.stat().st_size<150000:raise RuntimeError("Final MP4 missing or too small; upload cancelled")
    validate_final(final)
    if os.environ.get("SKIP_UPLOAD")=="1":
        print("DRY RUN SUCCESS: validated MP4; YouTube upload skipped:",final);return
    from youtube_upload import upload_video
    video_id=upload_video(str(final),episode,os.environ.get("YT_CHANNEL_ID"))
    state["published"][episode["episode_id"]]={"video_id":video_id,"title":episode["title"],"slot":slot,"story_signature":episode.get("story_signature"),"gag":episode.get("gag"),"published_at":datetime.now(timezone.utc).isoformat()}
    tmp=STATE_FILE.with_suffix(".tmp");tmp.write_text(json.dumps(state,indent=2,ensure_ascii=False),encoding="utf-8");tmp.replace(STATE_FILE)
    print("SUCCESS: uploaded",video_id,"privacy",os.environ.get("PUBLISH_PRIVACY","private"),flush=True)

if __name__=="__main__":main()
