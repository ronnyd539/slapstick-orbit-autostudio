from __future__ import annotations
import json
import importlib.util
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GODOT_PROJECT = ROOT / "godot_studio"
WORK = ROOT / "work"
STATE_DIR = ROOT / "state"
STATE_FILE = STATE_DIR / "published.json"
FPS = 24
DURATION = 18
FRAMES = FPS * DURATION

# Keep the existing repository's YouTube uploader available.
sys.path.insert(0, str(ROOT / "src"))

def load_module_from_path(module_name: str, module_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {module_name}: {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

# Prefer the user's existing V4 story generator; fall back to the bundled one
# when installing this studio into a clean repository.
repo_story_engine = ROOT / "src" / "story_engine.py"
story_engine_path = repo_story_engine if repo_story_engine.exists() else ROOT / "studio" / "story_engine.py"
story_engine = load_module_from_path("slapstick_godot_story_engine", story_engine_path)
make_episode = story_engine.make_episode

# Load this package's audio engine by file path so an older src/audio_engine.py
# in the user's repository cannot shadow the required synthesize_voice function.
audio_engine = load_module_from_path("slapstick_godot_audio_engine", ROOT / "studio" / "audio_engine.py")
synthesize_voice = audio_engine.synthesize_voice
make_sfx_bed = audio_engine.make_sfx_bed

def run(cmd, *, env=None, cwd=None):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(list(map(str, cmd)), check=True, env=env, cwd=cwd)

def read_state():
    if STATE_FILE.exists():
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("published"), dict):
                return data
        except json.JSONDecodeError:
            raise RuntimeError("state/published.json is invalid JSON; restore from backup before publishing.")
    return {"published": {}}

def validate_video(path: Path):
    if not path.exists() or path.stat().st_size < 250_000:
        raise RuntimeError("Final MP4 is missing or unexpectedly small; refusing upload.")
    probe = shutil.which("ffprobe")
    if not probe:
        raise RuntimeError("ffprobe is required to validate the final MP4.")
    result = subprocess.run([probe, "-v", "error", "-show_entries", "format=duration", "-show_entries", "stream=codec_type,width,height", "-of", "json", str(path)], capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = float(data.get("format", {}).get("duration", 0))
    if not video or not audio:
        raise RuntimeError("MP4 must contain both video and audio streams.")
    if (video.get("width"), video.get("height")) != (720, 1280):
        raise RuntimeError(f"Unexpected video size: {video.get('width')}x{video.get('height')}")
    if not 17.0 <= duration <= 19.2:
        raise RuntimeError(f"Unexpected video duration: {duration:.2f}s")
    print(f"VALIDATED MP4: {video['width']}x{video['height']} {duration:.2f}s, audio present, {path.stat().st_size} bytes")

def main():
    WORK.mkdir(exist_ok=True)
    STATE_DIR.mkdir(exist_ok=True)
    slot = os.environ.get("EPISODE_SLOT") or datetime.now(timezone.utc).strftime("manual-%Y%m%d-%H%M%S")
    episode = make_episode(slot)
    state = read_state()
    if episode["episode_id"] in state["published"]:
        print("Already published; skipping duplicate episode:", episode["episode_id"])
        return

    episode_path = GODOT_PROJECT / "episode.json"
    episode_path.write_text(json.dumps(episode, ensure_ascii=False, indent=2), encoding="utf-8")
    visual = WORK / f"orbit-{episode['episode_id']}-visual.avi"
    voice = WORK / f"orbit-{episode['episode_id']}-voice.wav"
    bed = WORK / f"orbit-{episode['episode_id']}-sfx.wav"
    final = WORK / f"slapstick-orbit-{episode['episode_id']}.mp4"

    godot = os.environ.get("GODOT_BIN") or shutil.which("godot")
    if not godot:
        raise RuntimeError("Godot executable not found. Install the pinned Godot editor build or set GODOT_BIN.")
    xvfb = shutil.which("xvfb-run")
    if not xvfb:
        raise RuntimeError("xvfb-run is required for Movie Maker rendering on GitHub's Linux runner.")

    # Import project resources once. Movie Maker needs a real window; don't use --headless for capture.
    run([godot, "--headless", "--editor", "--path", GODOT_PROJECT, "--import", "--quit"], cwd=ROOT)
    run([xvfb, "-a", "-s", "-screen 0 1280x1600x24", godot, "--path", GODOT_PROJECT,
         "--rendering-method", "gl_compatibility", "--write-movie", visual,
         "--fixed-fps", str(FPS), "--quit-after", str(FRAMES)],
        env={**os.environ, "LIBGL_ALWAYS_SOFTWARE": "1", "GALLIUM_DRIVER": "llvmpipe"}, cwd=ROOT)
    if not visual.exists() or visual.stat().st_size < 250_000:
        raise RuntimeError("Godot Movie Maker did not create a valid visual AVI.")

    voice_engine = synthesize_voice(episode["voice_text"], voice, ROOT)
    print("Voice engine:", voice_engine)
    make_sfx_bed(DURATION, episode.get("sound_cues", []), bed, int(episode["seed"]))
    # Normalize speech gently and tuck the original synthesized music/foley underneath it.
    filt = "[1:a]aresample=48000,apad=whole_dur=18,atrim=0:18, loudnorm=I=-16:TP=-2:LRA=7,volume=1.0[v];[2:a]aresample=48000,volume=0.50[s];[v][s]amix=inputs=2:duration=first:dropout_transition=1[a]"
    run(["ffmpeg", "-y", "-i", visual, "-i", voice, "-i", bed,
         "-filter_complex", filt, "-map", "0:v:0", "-map", "[a]",
         "-vf", "fps=24,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-c:a", "aac", "-b:a", "160k", "-t", str(DURATION), "-movflags", "+faststart", final], cwd=ROOT)
    validate_video(final)

    from youtube_upload import upload_video
    # First runs remain private. Public publishing is a separate deliberate configuration change.
    os.environ["PUBLISH_PRIVACY"] = os.environ.get("PUBLISH_PRIVACY", "private")
    video_id = upload_video(str(final), episode, os.environ.get("YT_CHANNEL_ID"))
    state["published"][episode["episode_id"]] = {
        "video_id": video_id, "title": episode["title"],
        "story_signature": episode.get("story_signature"), "slot": slot,
        "published_at": datetime.now(timezone.utc).isoformat(),
        "renderer": "Godot Movie Maker 2D/2.5D",
    }
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    print("SUCCESS uploaded video:", video_id, flush=True)

if __name__ == "__main__":
    main()
