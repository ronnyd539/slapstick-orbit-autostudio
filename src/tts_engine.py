"""Slapstick Orbit: one fixed reference-style neural narrator.

Only voice: Piper en_US-ljspeech-medium (US English, single-speaker female preset).
No eSpeak, Kokoro, cloud TTS or alternative speaker fallback is allowed.
The speaker identity stays fixed; only phoneme length and beat pauses are adjusted.
"""
from __future__ import annotations

import os
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = Path(os.environ.get(
    "PIPER_MODEL",
    str(ROOT / ".voices" / "en_US-ljspeech-medium.onnx"),
)).expanduser()

VOICE_NAME = "en_US-ljspeech-medium"
SAMPLE_RATE = 22050
CHANNELS = 1
SAMPLE_WIDTH = 2
MAX_LENGTH_SCALE = 1.0       # natural reference pace
MIN_LENGTH_SCALE = 0.74      # faster than this can damage intelligibility
LENGTH_SCALE_STEP = 0.05

# Piper length_scale < 1 speaks faster; > 1 speaks slower.
# Opening/action beats are brisker; the final punchline relaxes slightly.
BEAT_LENGTH = (0.94, 1.00, 1.02, 0.91, 1.00, 1.07, 1.03)
BEAT_GAP = (0.09, 0.08, 0.09, 0.11, 0.18, 0.15, 0.14)


def _load_voice():
    if not MODEL_PATH.is_file():
        raise RuntimeError(
            f"The one approved Orbit voice model is missing: {MODEL_PATH}. "
            "Install the fixed Piper en_US-ljspeech-medium model; no alternate "
            "voice will be selected."
        )
    config_path = MODEL_PATH.with_suffix(MODEL_PATH.suffix + ".json")
    if not config_path.is_file():
        raise RuntimeError(f"Piper voice configuration is missing: {config_path}")
    try:
        from piper_tts import PiperVoice, SynthesisConfig
    except ImportError as exc:
        raise RuntimeError(
            "Piper TTS is not installed. Install piper-tts; Orbit will not "
            "switch to eSpeak, Kokoro or another speaker."
        ) from exc
    voice = PiperVoice.load(str(MODEL_PATH))
    return voice, SynthesisConfig


def _read_wav(path: Path):
    with wave.open(str(path), "rb") as wav:
        params = (wav.getframerate(), wav.getnchannels(), wav.getsampwidth())
        if params != (SAMPLE_RATE, CHANNELS, SAMPLE_WIDTH):
            raise RuntimeError(
                f"Unexpected {VOICE_NAME} WAV format {params}; expected "
                f"({SAMPLE_RATE}, {CHANNELS}, {SAMPLE_WIDTH})."
            )
        frames = wav.readframes(wav.getnframes())
        duration = wav.getnframes() / wav.getframerate()
    return frames, duration


def _synthesize_one(voice, SynthesisConfig, text: str, output_path: Path,
                    base_length_scale: float, beat_index: int):
    beat_factor = BEAT_LENGTH[min(beat_index, len(BEAT_LENGTH) - 1)]
    length_scale = max(0.68, min(1.15, base_length_scale * beat_factor))
    settings = SynthesisConfig(
        volume=1.0,
        length_scale=length_scale,
        noise_scale=0.667,
        noise_w_scale=0.8,
        normalize_audio=True,
        sentence_silence=0.0,
    )
    with wave.open(str(output_path), "wb") as wav_file:
        voice.synthesize_wav(text, wav_file, syn_config=settings)
    frames, duration = _read_wav(output_path)
    return frames, duration, length_scale


def synthesize_lines(lines, output_path, max_duration=19.6):
    """Synthesize every narration beat using the one fixed Piper voice."""
    clean_lines = [str(line).strip() for line in lines if str(line).strip()]
    if not clean_lines:
        raise ValueError("Episode has no narration lines.")
    if len(clean_lines) > 7:
        raise ValueError("Orbit narration supports up to seven beats.")
    if max_duration <= 0:
        raise ValueError("max_duration must be positive.")

    voice, SynthesisConfig = _load_voice()
    last_duration = None
    chosen = None

    with tempfile.TemporaryDirectory(prefix="orbit-piper-ljspeech-") as temp_dir:
        temp = Path(temp_dir)
        base_length = MAX_LENGTH_SCALE
        while base_length >= MIN_LENGTH_SCALE - 1e-9:
            parts = []
            for index, line in enumerate(clean_lines):
                line_path = temp / f"beat-{index + 1}.wav"
                frames, duration, scale = _synthesize_one(
                    voice, SynthesisConfig, line, line_path, base_length, index
                )
                parts.append((frames, duration, scale))

            gaps = [BEAT_GAP[min(i, len(BEAT_GAP) - 1)]
                    for i in range(len(parts) - 1)]
            total = sum(part[1] for part in parts) + sum(gaps)
            last_duration = total
            if total <= max_duration:
                chosen = (parts, gaps, base_length)
                break
            base_length -= LENGTH_SCALE_STEP

    if chosen is None:
        raise RuntimeError(
            f"The fixed {VOICE_NAME} narration needs {last_duration:.2f}s even "
            f"at the fastest quality guard ({MIN_LENGTH_SCALE:.2f}). Shorten "
            "the script; Orbit will not switch to another voice or discard beats."
        )

    parts, gaps, used_base_length = chosen
    audio = bytearray()
    timings = []
    cursor = 0.0
    scales = []
    for index, (frames, duration, scale) in enumerate(parts):
        start = cursor
        audio.extend(frames)
        cursor += duration
        timings.append({
            "start": round(start, 3),
            "end": round(cursor, 3),
            "text": clean_lines[index],
        })
        scales.append(round(scale, 3))
        if index < len(parts) - 1:
            gap_frames = int(round(gaps[index] * SAMPLE_RATE))
            audio.extend(b"\x00\x00" * gap_frames)
            cursor += gap_frames / SAMPLE_RATE

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_path), "wb") as output:
        output.setnchannels(CHANNELS)
        output.setsampwidth(SAMPLE_WIDTH)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(bytes(audio))

    return {
        "engine": "Piper TTS (single fixed neural voice)",
        "voice": VOICE_NAME,
        "language": "en_US",
        "speaker_count": 1,
        "base_length_scale": round(used_base_length, 3),
        "beat_length_scales": scales,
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
