"""Single fixed Slapstick Orbit robotic narrator.

There is deliberately ONE TTS engine and ONE voice:
  eSpeak NG, en-us, pitch 50.

No cloud TTS, speaker alternatives or engine switching.
The voice identity and pitch remain fixed. Only speaking rate and pauses are
adjusted per story beat and, when needed, per complete episode to fit the
20-second Short. Captions use measured WAV durations.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

RATE = 22050
CHANNELS = 1
SAMPLE_WIDTH = 2
VOICE = "en-us"       # Fixed American-English robotic voice
PITCH = 50             # Tuned against the uploaded Shopping Cart reference
AMPLITUDE = 168        # Fixed loudness setting
BASE_SPEED = 170       # Words per minute before scene adjustments
MAX_BASE_SPEED = 298   # Same voice; rate may rise to fit the short
SPEED_STEP = 8

# Beat index: cold open, context, setup, escalation, payoff, punchline.
# The speaker stays the same. Only rate and silence vary with the scene.
BEAT_RATE = (1.055, 1.000, 0.985, 1.075, 1.000, 0.940, 0.970)
BEAT_GAP = (0.10, 0.085, 0.09, 0.12, 0.20, 0.14, 0.14)
WORD_GAP = 4


def _find_espeak_ng():
    exe = shutil.which("espeak-ng")
    if not exe:
        raise RuntimeError(
            "The fixed Orbit robotic voice requires the espeak-ng executable. "
            "Install it with: sudo apt-get install espeak-ng"
        )
    return exe


def _synth_line(exe, text, output_path, base_speed, beat_index):
    rate = int(round(base_speed * BEAT_RATE[min(beat_index, len(BEAT_RATE) - 1)]))
    rate = max(150, min(330, rate))
    subprocess.run(
        [
            exe,
            "-v", VOICE,
            "-s", str(rate),
            "-p", str(PITCH),
            "-a", str(AMPLITUDE),
            "-g", str(WORD_GAP),
            "-w", str(output_path),
            text,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    with wave.open(str(output_path), "rb") as wav:
        if (wav.getframerate() != RATE or wav.getnchannels() != CHANNELS
                or wav.getsampwidth() != SAMPLE_WIDTH):
            raise RuntimeError(
                f"Unexpected eSpeak WAV format: {wav.getframerate()} Hz, "
                f"{wav.getnchannels()} channels, {wav.getsampwidth()} bytes/sample."
            )
        frames = wav.readframes(wav.getnframes())
        duration = wav.getnframes() / wav.getframerate()
    return frames, duration, rate


def synthesize_lines(lines, output_path, max_duration=19.6):
    """Synthesize all beats using the one fixed robotic voice; return SRT timings."""
    clean_lines = [str(line).strip() for line in lines if str(line).strip()]
    if not clean_lines:
        raise ValueError("Episode has no narration lines.")
    if len(clean_lines) > 7:
        raise ValueError("Orbit narration supports up to seven beats.")
    if max_duration <= 0:
        raise ValueError("max_duration must be positive.")

    exe = _find_espeak_ng()
    last_duration = None
    chosen = None

    with tempfile.TemporaryDirectory(prefix="orbit-single-robot-") as temp_dir:
        temp = Path(temp_dir)
        base_speed = BASE_SPEED
        while base_speed <= MAX_BASE_SPEED:
            parts = []
            try:
                for index, line in enumerate(clean_lines):
                    line_path = temp / f"beat-{index + 1}.wav"
                    frames, duration, line_rate = _synth_line(
                        exe, line, line_path, base_speed, index
                    )
                    parts.append((frames, duration, line_rate))
            except Exception as exc:
                raise RuntimeError(
                    "The single fixed eSpeak NG en-us robotic voice failed to "
                    f"synthesize a beat: {exc!r}"
                ) from exc

            gaps = [BEAT_GAP[min(i, len(BEAT_GAP) - 1)]
                    for i in range(len(parts) - 1)]
            total = sum(part[1] for part in parts) + sum(gaps)
            last_duration = total
            if total <= max_duration:
                chosen = (parts, gaps, base_speed)
                break
            base_speed += SPEED_STEP

    if chosen is None:
        raise RuntimeError(
            f"The fixed Orbit robotic voice needs {last_duration:.2f}s even at "
            f"the maximum safe rate ({MAX_BASE_SPEED} WPM). Shorten the script; "
            "no alternate voice will be selected."
        )

    parts, gaps, used_base_speed = chosen
    audio = bytearray()
    timings = []
    cursor = 0.0
    used_rates = []
    for index, (frames, duration, line_rate) in enumerate(parts):
        start = cursor
        audio.extend(frames)
        cursor += duration
        timings.append({
            "start": round(start, 3),
            "end": round(cursor, 3),
            "text": clean_lines[index],
        })
        used_rates.append(line_rate)
        if index < len(parts) - 1:
            gap_frames = int(round(gaps[index] * RATE))
            audio.extend(b"\x00\x00" * gap_frames)
            cursor += gap_frames / RATE

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_path), "wb") as output:
        output.setnchannels(CHANNELS)
        output.setsampwidth(SAMPLE_WIDTH)
        output.setframerate(RATE)
        output.writeframes(bytes(audio))

    return {
        "engine": "eSpeak NG (single fixed engine)",
        "voice": "en-us robotic US English",
        "pitch": PITCH,
        "base_speed": used_base_speed,
        "beat_speeds": used_rates,
        "duration": round(cursor, 3),
        "timings": timings,
    }


def write_srt(timings, path):
    def stamp(seconds):
        milliseconds = round(float(seconds) * 1000)
        hours = milliseconds // 3_600_000
        milliseconds %= 3_600_000
        minutes = milliseconds // 60_000
        milliseconds %= 60_000
        whole_seconds = milliseconds // 1000
        milliseconds %= 1000
        return f"{hours:02}:{minutes:02}:{whole_seconds:02},{milliseconds:03}"

    rows = []
    for index, item in enumerate(timings, 1):
        rows.extend([
            str(index),
            f"{stamp(item['start'])} --> {stamp(item['end'])}",
            str(item["text"]),
            "",
        ])
    Path(path).write_text("\n".join(rows), encoding="utf-8")
