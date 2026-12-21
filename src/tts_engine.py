"""Free offline, beat-synchronised English voice generation.

Default: eSpeak NG / eSpeak.
Optional: Piper only when the model repository license is verified as MIT,
the model card identifies the LJSpeech dataset as public domain, and the
workflow has independently approved the model checksum. No paid service is used.
"""
import os, shutil, subprocess, tempfile, wave, struct
from pathlib import Path

RATE=22050
CHANNELS=1
SAMPLE_WIDTH=2
LINE_GAP_SECONDS=0.06

def _normalise_wav(source, destination, ffmpeg):
    subprocess.run([
        ffmpeg,"-y","-loglevel","error","-i",str(source),
        "-ac","1","-ar",str(RATE),"-sample_fmt","s16",str(destination)
    ],check=True)

def _synth_one(text, output_path, speed, piper=None, model=None, model_card=None):
    approved=os.environ.get("PIPER_MODEL_LICENSE_APPROVED","").lower()=="true"
    repo_license=os.environ.get("PIPER_REPO_LICENSE","").strip().lower()
    card_text=""
    if model_card and Path(model_card).is_file():
        card_text=Path(model_card).read_text(encoding="utf-8",errors="replace").lower()
    # The model repository is marked MIT; the MODEL_CARD separately says the
    # LJSpeech training dataset is public domain. Do not confuse these licenses.
    model_repo_allows=(repo_license=="mit")
    dataset_allows=("dataset" in card_text and "public domain" in card_text)
    if (piper and model and model_card and approved and model_repo_allows and dataset_allows
        and Path(model).is_file() and Path(model_card).is_file()):
        raw=Path(str(output_path)+".piper.wav")
        try:
            length_scale=max(0.82,min(1.0,170.0/max(170.0,float(speed))))
            subprocess.run([piper,"--model",model,"--output_file",str(raw),
                            "--length_scale",str(round(length_scale,3))],
                           input=text,text=True,check=True)
            ffmpeg=shutil.which("ffmpeg")
            if not ffmpeg: raise RuntimeError("FFmpeg is required to normalise Piper output.")
            _normalise_wav(raw,output_path,ffmpeg)
            raw.unlink(missing_ok=True)
            return "Piper en_US-ljspeech-medium (US English)"
        except Exception as exc:
            print(f"Piper voice unavailable; falling back to eSpeak NG: {exc}",flush=True)
            raw.unlink(missing_ok=True)
    espeak=shutil.which("espeak-ng") or shutil.which("espeak")
    if not espeak:
        raise RuntimeError("No free offline TTS found. Install espeak-ng or configure a licensed Piper voice.")
    subprocess.run([espeak,"-v","en-us","-s",str(speed),"-p","48","-a","168","-g","8",
                    "-w",str(output_path),text],check=True)
    return "eSpeak NG (US English)"

def synthesize_lines(lines, output_path, max_duration=19.6):
    """Create one WAV and return caption timings based on measured line durations."""
    lines=[str(x).strip() for x in lines if str(x).strip()]
    if not lines: raise ValueError("Episode has no narration lines.")
    if len(lines)>7: raise ValueError("Narration has too many beats; maximum is seven.")
    piper=os.environ.get("PIPER_BIN") or shutil.which("piper")
    model=os.environ.get("PIPER_MODEL")
    card=os.environ.get("PIPER_MODEL_CARD")
    with tempfile.TemporaryDirectory(prefix="orbit-tts-") as td:
        td=Path(td)
        speed=170
        chosen_engine=None
        parts=[]
        # Up to 230 WPM is the absolute fallback ceiling for six-beat scripts.
        # The generator keeps each beat distinct; it never silently drops a story beat.
        for attempt in range(7):
            parts=[]
            for i,line in enumerate(lines):
                path=td/f"line-{i}.wav"
                chosen_engine=_synth_one(line,path,speed,piper,model,card)
                with wave.open(str(path),"rb") as w:
                    if w.getframerate()!=RATE or w.getnchannels()!=CHANNELS or w.getsampwidth()!=SAMPLE_WIDTH:
                        normal=td/f"normal-{i}.wav"
                        ffmpeg=shutil.which("ffmpeg")
                        if not ffmpeg: raise RuntimeError("FFmpeg required to normalise TTS audio.")
                        _normalise_wav(path,normal,ffmpeg);path=normal
                    with wave.open(str(path),"rb") as w2:
                        frames=w2.readframes(w2.getnframes())
                        duration=w2.getnframes()/w2.getframerate()
                parts.append((path,frames,duration))
            total=sum(x[2] for x in parts)+LINE_GAP_SECONDS*(len(parts)-1)
            if total<=max_duration: break
            speed += 10
        if total>max_duration:
            raise RuntimeError(f"Narration is too long ({total:.1f}s). Shorten the script instead of rushing speech.")
        gap_frames=int(LINE_GAP_SECONDS*RATE)
        timings=[];cursor=0.0;audio=bytearray()
        for i,(path,frames,duration) in enumerate(parts):
            start=cursor;audio.extend(frames);cursor+=duration
            end=cursor
            timings.append({"start":round(start,3),"end":round(end,3),"text":lines[i]})
            if i<len(parts)-1:
                audio.extend(b"\x00\x00"*gap_frames);cursor+=gap_frames/RATE
        with wave.open(str(output_path),"wb") as out:
            out.setnchannels(CHANNELS);out.setsampwidth(SAMPLE_WIDTH);out.setframerate(RATE)
            out.writeframes(bytes(audio))
    return {"engine":chosen_engine,"speed":speed,"duration":round(cursor,3),"timings":timings}

def write_srt(timings,path):
    def stamp(seconds):
        ms=round(seconds*1000);h=ms//3600000;ms%=3600000;m=ms//60000;ms%=60000;s=ms//1000;ms%=1000
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    rows=[]
    for i,item in enumerate(timings,1):
        rows.extend([str(i),f'{stamp(item["start"])} --> {stamp(item["end"])}',item["text"],""])
    Path(path).write_text("\n".join(rows),encoding="utf-8")
