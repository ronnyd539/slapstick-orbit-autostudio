import os,sys,json,subprocess,shutil
from pathlib import Path
from datetime import datetime,timezone
from story_engine import make_episode
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/"work";STATE=ROOT/"state";WORK.mkdir(exist_ok=True);STATE.mkdir(exist_ok=True)
STATE_FILE=STATE/"published.json"
def run(cmd): 
 print("+"," ".join(map(str,cmd)),flush=True);subprocess.run(list(map(str,cmd)),check=True)
def main():
 slot=os.environ.get("EPISODE_SLOT") or datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
 ep=make_episode(slot); state=json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {"published":{}}
 if ep["episode_id"] in state["published"]: print("Duplicate; skipping");return
 silent=WORK/"silent.mp4";voice=WORK/"voice.wav";final=WORK/f"orbit-{ep['episode_id']}.mp4"
 py=sys.executable; tts=shutil.which("espeak-ng") or shutil.which("espeak")
 if not tts: raise RuntimeError("espeak-ng missing")
 run([py,ROOT/"src"/"2d_scene.py",silent])
 run([tts,"-v","en-us","-s","155","-p","48","-a","175","-w",voice,
      "Orbit ordered a pizza by drone. The delivery looked perfect. Then the drone went crazy. The pizza flew straight back at Orbit. Delivery complete. Face first!"])
 filt="[1:a]apad=whole_dur=18,atrim=0:18,volume=1.0[v];sine=frequency=155:duration=18,volume=0.018[b];[v][b]amix=inputs=2:duration=first[a]"
 run(["ffmpeg","-y","-i",silent,"-i",voice,"-filter_complex",filt,"-map","0:v:0","-map","[a]","-c:v","copy","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",final])
 from youtube_upload import upload_video
 vid=upload_video(str(final),ep,os.environ.get("YT_CHANNEL_ID"))
 state["published"][ep["episode_id"]]={"video_id":vid,"title":ep["title"],"slot":slot,"published_at":datetime.now(timezone.utc).isoformat()}
 STATE_FILE.write_text(json.dumps(state,indent=2),encoding="utf-8")
 print("SUCCESS",vid)
if __name__=="__main__":main()
