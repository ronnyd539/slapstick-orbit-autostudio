import os,sys,json,subprocess,shutil
from pathlib import Path
from datetime import datetime,timezone
from story_engine import make_episode

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/"work";STATE=ROOT/"state";WORK.mkdir(exist_ok=True);STATE.mkdir(exist_ok=True)
STATE_FILE=STATE/"published.json"

def run(cmd):
    print("+"," ".join(map(str,cmd)),flush=True)
    subprocess.run(list(map(str,cmd)),check=True)

def main():
    slot=os.environ.get("EPISODE_SLOT") or datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
    ep=make_episode(slot)
    state=json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {"published":{}}
    if ep["episode_id"] in state["published"]:
        print("Duplicate episode; skipping",ep["episode_id"]);return
    epfile=WORK/"episode.json";epfile.write_text(json.dumps(ep,ensure_ascii=False),encoding="utf-8")
    silent=WORK/"silent.mp4";voice=WORK/"voice.wav";final=WORK/f"orbit-{ep['episode_id']}.mp4"
    blender=shutil.which("blender");ffmpeg=shutil.which("ffmpeg");tts=shutil.which("espeak-ng") or shutil.which("espeak")
    if not all([blender,ffmpeg,tts]):raise RuntimeError("Missing Blender, FFmpeg, or espeak-ng")
    # English US voice; original narration. espeak is synthetic and free.
    run([tts,"-v","en-us","-s","158","-p","48","-a","175","-w",voice,ep["voice_text"]])
    run([blender,"-b","--python",ROOT/"src"/"blender_scene.py","--","--episode",epfile,"--out",silent])
    # Narration + original synthesized comic percussion tones; no borrowed soundtrack.
    filt="[1:a]apad=whole_dur=15,atrim=0:15,volume=1.0[voice];sine=frequency=140:duration=15,volume=0.018[bed];[voice][bed]amix=inputs=2:duration=first:dropout_transition=1[a]"
    run([ffmpeg,"-y","-i",silent,"-i",voice,"-filter_complex",filt,"-map","0:v:0","-map","[a]",
         "-vf","scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p",
         "-c:v","libx264","-preset","medium","-crf","19","-c:a","aac","-b:a","160k","-t","15","-movflags","+faststart",final])
    from youtube_upload import upload_video
    vid=upload_video(str(final),ep,os.environ.get("YT_CHANNEL_ID"))
    state["published"][ep["episode_id"]]={"video_id":vid,"title":ep["title"],"slot":slot,"published_at":datetime.now(timezone.utc).isoformat()}
    STATE_FILE.write_text(json.dumps(state,indent=2),encoding="utf-8")
    print("SUCCESS",vid)

if __name__=="__main__":main()
