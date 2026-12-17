import os,sys,json,subprocess,shutil
from pathlib import Path
from datetime import datetime,timezone
from story_engine import make_episode,record_episode
from audio_engine import create_audio
from scene_engine import render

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
  print("Duplicate slot already published. Skipping.");return
 # Save episode JSON for audit and reproducibility.
 (WORK/"episode.json").write_text(json.dumps(ep,indent=2,ensure_ascii=False),encoding="utf-8")
 silent=WORK/"silent.mp4";voice=WORK/"voice.wav";sfx=WORK/"sfx.wav";bed=WORK/"bed.wav"
 final=WORK/f"orbit-{ep['episode_id']}.mp4"
 tts=shutil.which("espeak-ng") or shutil.which("espeak")
 ffmpeg=shutil.which("ffmpeg")
 if not tts or not ffmpeg: raise RuntimeError("Required executable missing: ffmpeg or espeak-ng")
 print("EPISODE:",ep["title"],"| LOCATION:",ep["location"],"| ACTION:",ep["action"],flush=True)
 render(ep,silent)
 run([tts,"-v","en-us","-s","155","-p","48","-a","170","-w",voice,ep["voice_text"]])
 create_audio(sfx,bed,ep["action"],20)
 filt="[1:a]apad=whole_dur=20,atrim=0:20,volume=1.0[voice];[2:a]volume=0.55[sfx];[3:a]volume=0.35[bed];[voice][sfx][bed]amix=inputs=3:duration=first:dropout_transition=1[a]"
 run([ffmpeg,"-y","-i",silent,"-i",voice,"-i",sfx,"-i",bed,"-filter_complex",filt,
      "-map","0:v:0","-map","[a]","-c:v","copy","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",final])
 if not final.exists() or final.stat().st_size<20000: raise RuntimeError("Final video invalid or empty")
 from youtube_upload import upload_video
 vid=upload_video(str(final),ep,os.environ.get("YT_CHANNEL_ID"))
 state["published"][ep["episode_id"]]={"video_id":vid,"title":ep["title"],"slot":slot,"published_at":datetime.now(timezone.utc).isoformat()}
 STATE_FILE.write_text(json.dumps(state,indent=2),encoding="utf-8")
 record_episode(ep,vid)
 print("PUBLISHED:",vid,flush=True)
if __name__=="__main__":main()
