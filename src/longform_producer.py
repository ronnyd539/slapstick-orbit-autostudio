"""Slapstick Orbit long-form studio.

This is an additive pipeline: it reuses the existing 15 action-led 2D scenes,
voice/effects engine and YouTube uploader without changing the Shorts producer.
Each authored beat is a 20-second scene. 30-45 beats produce 10-15 minutes.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import re
import struct
import wave
import shutil
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
LONGFORM = ROOT / "longform"
WORK = ROOT / "work" / "longform"
STATE = ROOT / "state"
STORY_FILE = LONGFORM / "story.json"
PUBLISHED_FILE = STATE / "longform_published.json"
SEGMENT_SECONDS = 20
FPS = 24
WIDTH = 1920
HEIGHT = 1080

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from story_engine import SCENARIOS  # noqa: E402
from scene_engine import render as render_vertical, draw_frame  # noqa: E402
from audio_engine import create_audio  # noqa: E402

SCENARIO_BY_ID = {item["id"]: item for item in SCENARIOS}


def run(command: list[str], *, capture: bool = False) -> str:
    print("+", " ".join(str(x) for x in command), flush=True)
    result = subprocess.run(
        [str(x) for x in command], check=True, text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )
    return result.stdout if capture else ""


def load_json(path: Path) -> dict:
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise RuntimeError(f"Required file is missing: {path.relative_to(ROOT)}") from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Cannot read valid JSON from {path}: {exc}") from exc
    if not isinstance(obj, dict):
        raise RuntimeError(f"Expected a JSON object in {path}")
    return obj


def clean_text(value: object, field: str, max_chars: int, *, required: bool = True) -> str:
    if not isinstance(value, str):
        raise RuntimeError(f"{field} must be a text string")
    value = re.sub(r"\s+", " ", value).strip()
    if required and not value:
        raise RuntimeError(f"{field} cannot be empty")
    if len(value) > max_chars:
        raise RuntimeError(f"{field} is too long ({len(value)} chars; maximum {max_chars})")
    return value


def validate_story(story: dict) -> tuple[list[dict], str]:
    title = clean_text(story.get("title"), "title", 95)
    episode_id = clean_text(story.get("episode_id"), "episode_id", 48)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", episode_id):
        raise RuntimeError("episode_id may contain only letters, numbers, underscores and hyphens")
    description = clean_text(story.get("description", ""), "description", 4500, required=False)
    scenes = story.get("scenes")
    if not isinstance(scenes, list) or not 30 <= len(scenes) <= 45:
        raise RuntimeError("A long-form episode needs 30-45 scenes (10-15 minutes at 20 seconds each)")

    scenario_counts: Counter[str] = Counter()
    chapter_titles: dict[int, str] = {}
    chapter_numbers: list[int] = []
    clean_scenes: list[dict] = []
    for index, raw in enumerate(scenes, 1):
        if not isinstance(raw, dict):
            raise RuntimeError(f"Scene {index} must be a JSON object")
        sid = clean_text(raw.get("scenario_id"), f"scene {index} scenario_id", 40)
        if sid not in SCENARIO_BY_ID:
            raise RuntimeError(f"Scene {index}: unknown scenario_id '{sid}'. See the prompt file for allowed IDs.")
        scenario_counts[sid] += 1
        if index > 1 and sid == clean_scenes[-1]["scenario_id"]:
            raise RuntimeError(f"Scene {index}: do not repeat the same scenario twice in a row")
        if scenario_counts[sid] > 3:
            raise RuntimeError(f"Scenario '{sid}' appears more than three times; use more visual variety")

        chapter = raw.get("chapter")
        if not isinstance(chapter, int) or isinstance(chapter, bool) or chapter not in (1, 2, 3):
            raise RuntimeError(f"Scene {index}: chapter must be 1, 2 or 3")
        chapter_title = clean_text(raw.get("chapter_title"), f"scene {index} chapter_title", 55)
        old_title = chapter_titles.setdefault(chapter, chapter_title)
        if old_title != chapter_title:
            raise RuntimeError(f"Chapter {chapter} must use the same chapter_title in every scene")
        chapter_numbers.append(chapter)

        scene_title = clean_text(raw.get("scene_title"), f"scene {index} scene_title", 52)
        narration = clean_text(raw.get("narration"), f"scene {index} narration", 480)
        words = len(narration.split())
        if not 28 <= words <= 42:
            raise RuntimeError(f"Scene {index}: narration must be 28-42 words (currently {words})")
        caption = clean_text(raw.get("caption"), f"scene {index} caption", 78)
        orbit_line = clean_text(raw.get("orbit_line", ""), f"scene {index} orbit_line", 110, required=False)
        if orbit_line:
            if len(orbit_line.split()) > 12:
                raise RuntimeError(f"Scene {index}: orbit_line must be 12 words or fewer")
            if words + len(orbit_line.split()) + 2 > 42:
                raise RuntimeError(f"Scene {index}: narration plus 'Orbit says' line must total 42 spoken words or fewer")
        clean_scenes.append({
            "scenario_id": sid,
            "chapter": chapter,
            "chapter_title": chapter_title,
            "scene_title": scene_title,
            "narration": narration,
            "caption": caption,
            "orbit_line": orbit_line,
        })

    if set(scenario_counts) != set(SCENARIO_BY_ID):
        missing = sorted(set(SCENARIO_BY_ID) - set(scenario_counts))
        raise RuntimeError("Use all 15 built-in action scenarios at least once. Missing: " + ", ".join(missing))
    if sorted(chapter_titles) != [1, 2, 3]:
        raise RuntimeError("The story must contain all three chapters: 1, 2 and 3")
    if chapter_numbers != sorted(chapter_numbers):
        raise RuntimeError("Scenes must be ordered by chapter: all chapter 1 scenes, then 2, then 3")
    for chapter in (1, 2, 3):
        if chapter not in chapter_numbers:
            raise RuntimeError(f"Chapter {chapter} has no scenes")

    tags = story.get("tags", ["Slapstick Orbit", "2D animation", "cartoon comedy", "slapstick", "funny cartoon"])
    if not isinstance(tags, list) or not all(isinstance(x, str) for x in tags):
        raise RuntimeError("tags must be a list of text strings")
    tags = [re.sub(r"\s+", " ", x).strip()[:30] for x in tags if x.strip()][:15]
    if "Slapstick Orbit" not in tags:
        tags.insert(0, "Slapstick Orbit")

    # Normalise metadata in the in-memory story used later by the YouTube uploader.
    story["episode_id"] = episode_id
    story["title"] = title
    story["description"] = description
    story["tags"] = tags
    payload = {
        "episode_id": episode_id,
        "title": title,
        "description": description,
        "tags": tags,
        "scenes": clean_scenes,
    }
    fingerprint = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return clean_scenes, fingerprint


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in paths:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    rows: list[str] = []
    current = ""
    for word in text.split():
        candidate = (current + " " + word).strip()
        if current and draw.textlength(candidate, font=font) > max_width:
            rows.append(current)
            current = word
        else:
            current = candidate
    if current:
        rows.append(current)
    return rows


def draw_wrapped(draw: ImageDraw.ImageDraw, text: str, xy: tuple[int, int], font: ImageFont.ImageFont,
                 fill: tuple[int, int, int, int], max_width: int, line_gap: int = 12,
                 max_lines: int = 6) -> int:
    x, y = xy
    rows = wrap_text(draw, text, font, max_width)[:max_lines]
    line_height = font.size + line_gap if hasattr(font, "size") else 40
    for row in rows:
        draw.text((x, y), row, font=font, fill=fill)
        y += line_height
    return y



def make_continuous_score(path: Path, duration: int, seed: str, rate: int = 22050) -> None:
    """Stream an original pentatonic synth bed to WAV without allocating a full-episode sample array."""
    rng = random.Random(str(seed))
    scale = [392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0]
    rng.shuffle(scale)
    notes: list[tuple[float, float, float, float]] = []
    t = 0.0
    while t < duration:
        notes.append((t, rng.uniform(0.14, 0.27), rng.choice(scale), rng.uniform(0.025, 0.045)))
        t += rng.choice([0.22, 0.26, 0.30, 0.34])

    total_samples = int(duration * rate)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        # One-second chunks keep memory nearly constant even for 15-minute episodes.
        for chunk_start in range(0, total_samples, rate):
            count = min(rate, total_samples - chunk_start)
            chunk_seconds = chunk_start / rate
            chunk_end = (chunk_start + count) / rate
            samples = [0.0] * count
            for start, length, freq, amp in notes:
                if start >= chunk_end:
                    break
                if start + length <= chunk_seconds:
                    continue
                first = max(0, int((start - chunk_seconds) * rate))
                last = min(count, int((start + length - chunk_seconds) * rate))
                for i in range(first, last):
                    local_t = (chunk_start + i) / rate - start
                    env = min(1.0, local_t * 18.0) * max(0.0, 1.0 - local_t / length)
                    samples[i] += math.sin(2.0 * math.pi * freq * local_t) * env * amp
            pcm = bytearray(count * 2)
            fade_in_end = rate
            fade_out_start = max(0, total_samples - rate)
            for i, value in enumerate(samples):
                absolute = chunk_start + i
                edge = min(1.0, absolute / max(1, fade_in_end), (total_samples - absolute) / max(1, total_samples - fade_out_start))
                value *= max(0.0, edge)
                struct.pack_into("<h", pcm, i * 2, int(max(-1.0, min(1.0, value)) * 32767))
            out.writeframesraw(pcm)


def make_overlay(path: Path, story: dict, scene: dict, scene_no: int, total: int, base_scene: dict) -> None:
    # Build a blurred still backdrop once per scene (not on every frame); this keeps the
    # 1080p encode much faster while preserving a scene-matched widescreen background.
    still = draw_frame(base_scene, 8.0)
    # Blur at a thumbnail resolution, then upscale. This avoids a costly full-HD
    # Gaussian blur while retaining the soft-focus backdrop effect.
    soft = ImageOps.fit(still, (320, 180), method=Image.Resampling.BILINEAR)
    soft = soft.filter(ImageFilter.GaussianBlur(4))
    backdrop = soft.resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC).convert("RGBA")
    shade = Image.new("RGBA", (WIDTH, HEIGHT), (3, 12, 26, 145))
    im = Image.alpha_composite(backdrop, shade)
    d = ImageDraw.Draw(im, "RGBA")
    # Intentional widescreen layout: the original portrait animation remains full-height in the centre.
    d.rounded_rectangle((38, 88, 610, 992), 30, fill=(4, 14, 28, 224), outline=(94, 201, 244, 210), width=3)
    d.rounded_rectangle((1310, 88, 1882, 992), 30, fill=(4, 14, 28, 224), outline=(94, 201, 244, 210), width=3)

    tiny = load_font(25, True)
    medium = load_font(34, True)
    big = load_font(52, True)
    body = load_font(31, False)
    small = load_font(23, False)

    # Left panel: series and three-act story context.
    d.text((82, 142), "SLAPSTICK ORBIT", font=medium, fill=(255, 255, 255, 255))
    d.rounded_rectangle((82, 208, 566, 216), 4, fill=(238, 71, 79, 255))
    d.text((82, 270), f"CHAPTER {scene['chapter']} / 3", font=tiny, fill=(102, 218, 255, 255))
    y = draw_wrapped(d, scene["chapter_title"], (82, 330), big, (255, 255, 255, 255), 470, 14, 4)
    d.text((82, y + 52), "THE ADVENTURE", font=tiny, fill=(102, 218, 255, 255))
    y2 = draw_wrapped(d, story["title"], (82, y + 110), medium, (235, 242, 250, 255), 470, 13, 5)
    d.text((82, 890), "ONE STICKMAN. ZERO EASY DAYS.", font=small, fill=(194, 210, 226, 255))

    # Right panel: current scene, progress and a short on-screen story cue.
    d.text((1354, 142), f"SCENE {scene_no:02d} / {total:02d}", font=tiny, fill=(102, 218, 255, 255))
    d.rounded_rectangle((1354, 208, 1838, 216), 4, fill=(238, 71, 79, 255))
    draw_wrapped(d, scene["scene_title"], (1354, 280), big, (255, 255, 255, 255), 470, 14, 4)
    d.text((1354, 610), "THE MOMENT", font=tiny, fill=(102, 218, 255, 255))
    draw_wrapped(d, scene["caption"], (1354, 670), body, (235, 242, 250, 255), 470, 13, 5)
    d.text((1354, 890), f"ORBIT'S DAY  •  {scene_no}/{total}", font=small, fill=(194, 210, 226, 255))
    im.save(path)


def probe_media(path: Path, ffprobe: str) -> dict:
    output = run([
        ffprobe, "-v", "error", "-show_entries", "format=duration",
        "-show_entries", "stream=codec_type,width,height", "-of", "json", path,
    ], capture=True)
    return json.loads(output)


def render_one(scene: dict, scene_no: int, total: int, story: dict,
               ffmpeg: str, ffprobe: str, tts: str) -> Path:
    base = dict(SCENARIO_BY_ID[scene["scenario_id"]])
    base["palette"] = (scene_no * 3 + scene["chapter"] * 2) % 8
    base["captions"] = [scene["chapter_title"], scene["scene_title"], scene["caption"]]
    base["hook"] = scene["scene_title"]
    base["payoff"] = scene["caption"]

    scene_dir = WORK / "segments"
    scene_dir.mkdir(parents=True, exist_ok=True)
    vertical = scene_dir / f"{scene_no:02d}-vertical.mp4"
    voice = scene_dir / f"{scene_no:02d}-voice.wav"
    sfx = scene_dir / f"{scene_no:02d}-sfx.wav"
    bed = scene_dir / f"{scene_no:02d}-bed.wav"
    overlay = scene_dir / f"{scene_no:02d}-overlay.png"
    output = scene_dir / f"{scene_no:02d}-landscape.mp4"

    narration = scene["narration"]
    if scene["orbit_line"]:
        narration += " Orbit says, " + scene["orbit_line"]
    run([tts, "-v", "en-us", "-s", "155", "-p", "48", "-a", "165", "-w", voice, narration])
    create_audio(sfx, bed, base["action"], SEGMENT_SECONDS, seed=f"{story['episode_id']}-{scene_no}-{scene['scenario_id']}")
    # The episode-wide continuous music bed is mixed after concatenation; discard this
    # short helper bed because create_audio also writes one as part of its API.
    try:
        bed.unlink(missing_ok=True)
    except OSError:
        pass
    render_vertical(base, vertical)
    make_overlay(overlay, story, scene, scene_no, total, base)

    graph = (
        "[1:v]scale=608:1080:flags=lanczos[fg];"
        "[0:v][fg]overlay=(W-w)/2:0:shortest=1,format=yuv420p[v];"
        "[2:a]apad=pad_dur=20,atrim=0:20,volume=1.12[voice];"
        "[3:a]volume=0.52[sfx];"
        "[voice][sfx]amix=inputs=2:duration=longest:dropout_transition=1,"
        "alimiter=limit=0.94[a]"
    )
    run([
        ffmpeg, "-y", "-loglevel", "error",
        "-loop", "1", "-framerate", str(FPS), "-i", overlay,
        "-i", vertical, "-i", voice, "-i", sfx,
        "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
        "-t", str(SEGMENT_SECONDS), "-r", str(FPS),
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", output,
    ])
    info = probe_media(output, ffprobe)
    video = next((x for x in info.get("streams", []) if x.get("codec_type") == "video"), None)
    audio = any(x.get("codec_type") == "audio" for x in info.get("streams", []))
    duration = float(info.get("format", {}).get("duration", 0))
    if not video or video.get("width") != WIDTH or video.get("height") != HEIGHT or not audio:
        raise RuntimeError(f"Scene {scene_no} failed the 1920x1080 + audio quality gate")
    if not 19.5 <= duration <= 20.5:
        raise RuntimeError(f"Scene {scene_no} has an unexpected duration: {duration:.2f}s")
    return output


def main() -> None:
    for exe in ("ffmpeg", "ffprobe"):
        if not shutil.which(exe):
            raise RuntimeError(f"Required executable not found: {exe}")
    tts = shutil.which("espeak-ng") or shutil.which("espeak")
    if not tts:
        raise RuntimeError("Install espeak-ng (or espeak) to create the free US-English narration")

    story = load_json(STORY_FILE)
    scenes, fingerprint = validate_story(story)
    STATE.mkdir(exist_ok=True)
    state = load_json(PUBLISHED_FILE) if PUBLISHED_FILE.exists() else {"episodes": {}, "fingerprints": []}
    state.setdefault("episodes", {})
    state.setdefault("fingerprints", [])
    episode_id = story["episode_id"]
    if episode_id in state["episodes"]:
        print(f"Episode {episode_id} is already recorded as published. Stopping to prevent a duplicate.")
        return
    if fingerprint in state["fingerprints"]:
        raise RuntimeError("This exact story has already been uploaded under another episode_id. Change the story, not just its ID.")

    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "story-audit.json").write_text(json.dumps(story, indent=2, ensure_ascii=False), encoding="utf-8")
    concat_file = WORK / "concat.txt"
    rendered: list[Path] = []
    total = len(scenes)
    total_seconds = total * SEGMENT_SECONDS
    print(f"LONG-FORM EPISODE: {story['title']} | {total} scenes | {total_seconds // 60} min", flush=True)
    # One continuous original procedural music bed avoids a hard music reset at every scene cut.
    # It is streamed in one-second chunks so a 15-minute score does not need gigabytes of RAM.
    full_music = WORK / "continuous-music-bed.wav"
    make_continuous_score(full_music, total_seconds, seed=f"{episode_id}-continuous-score")

    for i, scene in enumerate(scenes, 1):
        print(f"\n=== SCENE {i}/{total}: {scene['scene_title']} ===", flush=True)
        rendered.append(render_one(scene, i, total, story, shutil.which("ffmpeg"), shutil.which("ffprobe"), tts))

    lines = []
    for segment in rendered:
        escaped = str(segment.resolve()).replace("'", "'\\''")
        lines.append(f"file '{escaped}'")
    concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    joined = WORK / "joined-scenes.mp4"
    final = WORK / f"{episode_id}-longform.mp4"
    run([shutil.which("ffmpeg"), "-y", "-f", "concat", "-safe", "0", "-i", concat_file,
         "-c", "copy", "-movflags", "+faststart", joined])
    music_graph = (
        "[0:a]volume=1.0[main];[1:a]volume=1.25[music];"
        "[main][music]amix=inputs=2:duration=first:dropout_transition=2,"
        "alimiter=limit=0.95[a]"
    )
    run([shutil.which("ffmpeg"), "-y", "-i", joined, "-i", full_music,
         "-filter_complex", music_graph, "-map", "0:v:0", "-map", "[a]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", final])

    info = probe_media(final, shutil.which("ffprobe"))
    duration = float(info.get("format", {}).get("duration", 0))
    streams = info.get("streams", [])
    video = next((x for x in streams if x.get("codec_type") == "video"), None)
    audio = any(x.get("codec_type") == "audio" for x in streams)
    expected = total * SEGMENT_SECONDS
    if not video or video.get("width") != WIDTH or video.get("height") != HEIGHT or not audio:
        raise RuntimeError("Final quality gate failed: expected 1920x1080 video with an audio stream")
    if abs(duration - expected) > 2.0:
        raise RuntimeError(f"Final quality gate failed: expected about {expected}s, got {duration:.2f}s")
    if final.stat().st_size < 5_000_000:
        raise RuntimeError("Final MP4 is unexpectedly small; refusing to upload")

    description = story.get("description", "")
    description = (description + "\n\nOriginal Slapstick Orbit 2D cartoon adventure.\n"
                   "One original stickman character, original procedural animation and sound design.\n"
                   "#SlapstickOrbit #CartoonComedy #2DAnimation")[:5000]
    upload_episode = {
        "title": story["title"],
        "description": description,
        "tags": story.get("tags", ["Slapstick Orbit", "2D animation", "cartoon comedy"]),
    }
    print(f"FINAL QUALITY CHECK PASSED: {duration / 60:.2f} minutes, 1920x1080, 24 FPS, audio present", flush=True)

    privacy = os.environ.get("PUBLISH_PRIVACY", "private").lower()
    if privacy not in ("private", "unlisted", "public"):
        raise RuntimeError("PUBLISH_PRIVACY must be private, unlisted or public")
    print(f"YouTube visibility: {privacy}", flush=True)
    from youtube_upload import upload_video
    video_id = upload_video(str(final), upload_episode, os.environ.get("YT_CHANNEL_ID"))

    state["episodes"][episode_id] = {
        "video_id": video_id,
        "title": story["title"],
        "fingerprint": fingerprint,
        "duration_seconds": round(duration, 2),
        "scene_count": total,
        "published_at": datetime.now(timezone.utc).isoformat(),
        "privacy": privacy,
    }
    state["fingerprints"].append(fingerprint)
    tmp = PUBLISHED_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(PUBLISHED_FILE)
    print(f"LONG-FORM UPLOAD COMPLETE: https://www.youtube.com/watch?v={video_id}", flush=True)


if __name__ == "__main__":
    main()
