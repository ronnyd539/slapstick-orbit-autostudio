"""Generate original, locally synthesized cartoon sound effects and a light music bed.
No stock samples or third-party recordings are bundled.
"""
from __future__ import annotations
import math
import random
import shutil
import subprocess
import wave
from array import array
from pathlib import Path

SAMPLE_RATE = 48000

def synthesize_voice(text: str, output_wav: Path, project_root: Path) -> str:
    """Prefer a locally downloaded Piper US voice; fall back to eSpeak NG."""
    model_dir = project_root / "assets" / "voices" / "en_US-ljspeech-medium"
    model = model_dir / "en_US-ljspeech-medium.onnx"
    piper = shutil.which("piper")
    if piper and model.exists():
        cmd = [piper, "--model", str(model), "--output_file", str(output_wav)]
        subprocess.run(cmd, input=text, text=True, check=True)
        return "Piper en_US-ljspeech-medium"
    espeak = shutil.which("espeak-ng") or shutil.which("espeak")
    if espeak:
        subprocess.run([espeak, "-v", "en-us", "-s", "154", "-p", "47", "-a", "175", "-w", str(output_wav), text], check=True)
        return "eSpeak NG en-US fallback"
    raise RuntimeError("No voice engine found. Install piper-tts or espeak-ng.")

def _env(x: float, attack: float = 0.01, release: float = 0.15) -> float:
    if x < 0.0:
        return 0.0
    if x < attack:
        return x / max(attack, 1e-5)
    if x > 1.0 - release:
        return max(0.0, (1.0 - x) / max(release, 1e-5))
    return 1.0

def make_sfx_bed(duration: float, cues: list, output_wav: Path, seed: int = 0) -> None:
    """Create an original low-volume music bed plus timed cartoon foley."""
    total = int(duration * SAMPLE_RATE)
    audio = array('h', [0]) * total
    rng = random.Random(seed)

    # A simple bright, original plucked-note bed. Keep it quiet below narration.
    scale = [261.63, 329.63, 392.00, 523.25, 392.00, 329.63, 293.66, 349.23]
    beat = 60.0 / 112.0
    for i in range(total):
        t = i / SAMPLE_RATE
        beat_pos = t / beat
        note_idx = int(beat_pos * 2) % len(scale)
        local = (beat_pos * 2) % 1.0
        freq = scale[note_idx]
        decay = math.exp(-local * 5.2)
        note = (math.sin(2 * math.pi * freq * t) + 0.22 * math.sin(2 * math.pi * freq * 2.01 * t)) * decay
        pad = 0.35 * math.sin(2 * math.pi * 130.81 * t) + 0.23 * math.sin(2 * math.pi * 164.81 * t)
        value = (0.026 * note + 0.006 * pad)
        audio[i] = int(max(-1.0, min(1.0, value)) * 32767)

    # Cartoon cue envelopes are added directly to the music bed.
    cue_map = {
        "whoosh": (220.0, 700.0, 0.28, "sweep"),
        "wind": (150.0, 500.0, 0.42, "noise"),
        "pop": (880.0, 220.0, 0.12, "drop"),
        "impact": (95.0, 48.0, 0.32, "thud"),
        "boing": (190.0, 620.0, 0.36, "boing"),
        "tick": (1300.0, 850.0, 0.055, "tick"),
        "sparkle": (1500.0, 2300.0, 0.32, "sparkle"),
        "camera": (1700.0, 700.0, 0.10, "tick"),
        "drone": (240.0, 520.0, 0.48, "sweep"),
        "slip": (320.0, 95.0, 0.22, "drop"),
        "zap": (650.0, 1700.0, 0.18, "sparkle"),
        "creak": (180.0, 115.0, 0.35, "boing"),
        "roll": (130.0, 250.0, 0.32, "sweep"),
        "squeak": (1100.0, 1500.0, 0.13, "tick"),
    }
    for cue_time, cue_name in cues:
        if cue_name not in cue_map:
            cue_name = "pop"
        f0, f1, length, kind = cue_map[cue_name]
        start = max(0, int(float(cue_time) * SAMPLE_RATE))
        count = min(int(length * SAMPLE_RATE), total - start)
        noise_seed = rng.random() * 1000.0
        for j in range(count):
            x = j / SAMPLE_RATE
            p = j / max(1, count - 1)
            if kind == "noise":
                sample = (rng.random() * 2 - 1) * math.sin(math.pi * p) * 0.20
            elif kind == "thud":
                freq = f0 * (1.0 - 0.66 * p)
                sample = math.sin(2 * math.pi * freq * x) * math.exp(-x * 12.0) * 0.48
            elif kind == "boing":
                freq = f0 + (f1 - f0) * p
                sample = math.sin(2 * math.pi * freq * x) * math.exp(-x * 5.5) * 0.28
            elif kind == "tick":
                freq = f0 + (f1 - f0) * p
                sample = math.sin(2 * math.pi * freq * x) * math.exp(-x * 35.0) * 0.25
            elif kind == "sweep":
                freq = f0 + (f1 - f0) * p
                noise = (rng.random() * 2.0 - 1.0) * 0.16
                tone = math.sin(2 * math.pi * freq * x) * 0.5
                sample = (tone + noise) * math.sin(math.pi * p) * 0.34
            elif kind == "sparkle":
                freq = f0 + (f1 - f0) * p
                sample = (math.sin(2 * math.pi * freq * x) + .4 * math.sin(2 * math.pi * freq * 1.5 * x)) * math.exp(-x * 8.0) * 0.17
            else:
                freq = f0 + (f1 - f0) * p
                sample = math.sin(2 * math.pi * freq * x) * math.exp(-x * 10.0) * 0.27
            ix = start + j
            mixed = audio[ix] / 32767.0 + sample
            audio[ix] = int(max(-0.98, min(0.98, mixed)) * 32767)

    output_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(audio.tobytes())
