"""Slapstick Orbit production pipeline: reserve -> narrate -> render -> QC -> upload."""
import os,sys,json,subprocess,shutil,re
from pathlib import Path
from datetime import datetime,timezone
from story_engine import make_episode,record_episode
from audio_engine import create_audio
from scene_engine import render
from tts_engine import synthesize_lines,write_srt
import asset_manager

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/"work";STATE=ROOT/"state"
WORK.mkdir(exist_ok=True);STATE.mkdir(exist_ok=True)
STATE_FILE=STATE/"published.json"

def run(cmd):
    print("+"," ".join(map(str,cmd)),flush=True)
    subprocess.run(list(map(str,cmd)),check=True)

def atomic_json(path,data):
    path=Path(path);tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8")
    tmp.replace(path)

def validate_video(path,ffprobe):
    result=subprocess.run([
        ffprobe,"-v","error","-show_entries",
        "format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate",
        "-of","json",str(path)
    ],check=True,capture_output=True,text=True)
    data=json.loads(result.stdout)
    duration=float(data.get("format",{}).get("duration",0))
    streams=data.get("streams",[])
    video=next((s for s in streams if s.get("codec_type")=="video"),None)
    audio=next((s for s in streams if s.get("codec_type")=="audio"),None)
    if not video or (video.get("width"),video.get("height"))!=(720,1280):
        raise RuntimeError("Quality gate failed: output must be vertical 720x1280.")
    if video.get("avg_frame_rate") not in ("24/1","24/1"):
        raise RuntimeError(f"Quality gate failed: expected 24 FPS, got {video.get('avg_frame_rate')}.")
    if not audio:
        raise RuntimeError("Quality gate failed: no audio stream.")
    if not 19.0<=duration<=21.0:
        raise RuntimeError(f"Quality gate failed: expected 20s, got {duration:.2f}s.")
    if int(audio.get("sample_rate",0)) not in (22050,44100,48000):
        raise RuntimeError("Quality gate failed: unsupported audio sample rate.")

    ffmpeg=shutil.which("ffmpeg")
    black=subprocess.run(
        [ffmpeg,"-hide_banner","-i",str(path),"-vf","blackdetect=d=2:pix_th=0.08",
         "-an","-f","null","-"],capture_output=True,text=True,check=False)
    for match in re.finditer(r"black_start:([0-9.]+) black_end:([0-9.]+)",black.stderr):
        start,end=float(match.group(1)),float(match.group(2))
        if end-start>=2.0:
            raise RuntimeError(f"Quality gate failed: black scene from {start:.1f}s to {end:.1f}s.")
    volume=subprocess.run(
        [ffmpeg,"-hide_banner","-i",str(path),"-vn","-af","volumedetect","-f","null","-"],
        capture_output=True,text=True,check=False)
    m=re.search(r"mean_volume:\s*(-?[\d.]+) dB",volume.stderr)
    if not m or float(m.group(1)) < -38:
        raise RuntimeError("Quality gate failed: audio is missing or too quiet.")
    print(f"QUALITY PASS: {duration:.2f}s, 720x1280@24, audio present, mean {m.group(1)} dB",flush=True)
    return data

def make_preview_assets(final,episode):
    ffmpeg=shutil.which("ffmpeg")
    thumb=WORK/f"thumbnail-{episode['episode_id']}.jpg"
    subprocess.run([ffmpeg,"-y","-loglevel","error","-ss","0.75","-i",str(final),
                    "-frames:v","1","-q:v","2",str(thumb)],check=True)
    return thumb

def main():
    asset_manager.reset()
    slot=os.environ.get("EPISODE_SLOT") or datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
    ep=make_episode(slot)
    # Reserve story before any slow work. The workflow's always() step commits this
    # reservation even if rendering or uploading fails, preventing the same script
    # from being selected on the next run.
    record_episode(ep,status="reserved")
    print("RESERVED:",ep["episode_id"],ep["title"],"|",ep["location"],"|",ep["action"],flush=True)
    (WORK/"episode.json").write_text(json.dumps(ep,indent=2,ensure_ascii=False),encoding="utf-8")
    silent=WORK/f"silent-{ep['episode_id']}.mp4"
    voice=WORK/f"voice-{ep['episode_id']}.wav"
    sfx=WORK/f"sfx-{ep['episode_id']}.wav"
    bed=WORK/f"bed-{ep['episode_id']}.wav"
    srt=WORK/f"captions-{ep['episode_id']}.srt"
    final=WORK/f"orbit-{ep['episode_id']}.mp4"
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("FFmpeg and FFprobe are required.")
    try:
        # Build actual voice line durations first, then synchronise captions to them.
        voice_info=synthesize_lines(ep.get("voice_lines") or [ep["voice_text"]],voice,max_duration=19.6)
        ep["caption_timeline"]=voice_info["timings"]
        ep["captions"]=[x["text"] for x in voice_info["timings"]]
        ep["voice_engine"]=voice_info["engine"]
        ep["voice_duration"]=voice_info["duration"]
        write_srt(ep["caption_timeline"],srt)
        (WORK/"episode.json").write_text(json.dumps(ep,indent=2,ensure_ascii=False),encoding="utf-8")
        print("VOICE:",voice_info["engine"],"| duration:",voice_info["duration"],flush=True)

        render(ep,silent)
        create_audio(sfx,bed,ep["action"],20,seed=ep["episode_id"],weather=ep.get("weather","clear"))
        credits=asset_manager.credits()
        if credits:
            ep["description"] += "\n\n"+credits
        ep["description"] += f"\n\nEpisode reference: ORBIT-{ep['episode_id']}"
        (WORK/"episode.json").write_text(json.dumps(ep,indent=2,ensure_ascii=False),encoding="utf-8")
        filt=(
            # Split the normalized voice: sidechaincompress consumes one copy to
            # duck the music, while amix consumes the other copy as the foreground.
            # Reusing one labelled FFmpeg output pad twice causes "matches no streams"
            # / "Error initializing complex filters: Invalid argument".
            "[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,apad=whole_dur=20,"
            "atrim=0:20,aresample=48000,asplit=2[voice_mix][voice_sc];"
            "[2:a]volume=0.52,aresample=48000[sfx];"
            "[3:a]volume=0.16,aresample=48000[music];"
            "[music][voice_sc]sidechaincompress=threshold=0.018:ratio=5:attack=18:release=260[ducked_music];"
            "[voice_mix][sfx][ducked_music]amix=inputs=3:duration=first:dropout_transition=0.6[mixed];"
            "[mixed]alimiter=limit=0.94[a]"
        )
        run([ffmpeg,"-y","-loglevel","error","-i",silent,"-i",voice,"-i",sfx,"-i",bed,
             "-filter_complex",filt,"-map","0:v:0","-map","[a]",
             "-c:v","copy","-c:a","aac","-b:a","160k","-t","20",
             "-movflags","+faststart",final])
        if not final.exists() or final.stat().st_size<50000:
            raise RuntimeError("Final MP4 is missing or unexpectedly small.")
        validate_video(final,ffprobe)
        thumb=make_preview_assets(final,ep)

        from youtube_upload import upload_video
        video_id=upload_video(str(final),ep,os.environ.get("YT_CHANNEL_ID"),caption_path=str(srt))
        # Persist the YouTube ID to the fingerprint ledger immediately. If the
        # next JSON write or Actions git commit fails, a retry can recover it.
        record_episode(ep,video_id,status="published")
        state=json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {"published":{}}
        if not isinstance(state,dict): state={"published":{}}
        state.setdefault("published",{})
        state["published"][ep["episode_id"]]={
            "video_id":video_id,"title":ep["title"],"slot":slot,
            "published_at":datetime.now(timezone.utc).isoformat(),
            "story_fingerprint":ep["story_fingerprint"],
            "scenario_id":ep.get("scenario_id"),
            "hook_style":ep.get("hook_style"),
            "cold_open":ep.get("cold_open"),
            "visibility":os.environ.get("PUBLISH_PRIVACY","private")
        }
        atomic_json(STATE_FILE,state)
        print("PUBLISHED:",video_id,"EPISODE:",ep["episode_id"],flush=True)
    except Exception as exc:
        record_episode(ep,status="failed_reserved")
        print("PRODUCTION FAILED; story remains reserved to prevent reuse:",repr(exc),flush=True)
        raise

if __name__=="__main__":
    main()
