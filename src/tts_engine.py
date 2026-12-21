"""Premium free offline US-English narration.

Priority order:
  1. Kokoro-82M ONNX, American English am_michael voice (Apache-2.0 model).
  2. eSpeak NG US English, low-mid synthetic male-style fallback.

Piper's cached LJSpeech voice is a different speaker, so this profile deliberately
does not switch to it and break the reference-like male voice consistency.

Kokoro is the preferred neural voice. Every sentence is rendered with measured
wave duration for captions. The full episode is rendered with one engine only;
if any segment fails, the entire episode retries with the next engine so it never
mixes unrelated voices in one Short.
"""
import os
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

RATE = 22050
CHANNELS = 1
SAMPLE_WIDTH = 2
BASE_SPEED = 170
MAX_ATTEMPTS = 13

_KOKORO = None
_KOKORO_LOAD_ERROR = None

# Slightly livelier hook/escalation and a slower final punchline. These are
# subtle speed changes, not pitch-shifting or artificial voice cloning.
_BEAT_SPEED = (0.055, 0.005, -0.015, 0.075, 0.0, -0.045, -0.025)
_GAPS = (0.10, 0.085, 0.09, 0.12, 0.20, 0.14)
_ESPEAK_BEAT_RATE = (1.055, 1.0, 0.985, 1.075, 1.0, 0.94, 0.97)


def _normalise_wav(source, destination, ffmpeg):
    subprocess.run([
        ffmpeg, "-y", "-loglevel", "error", "-i", str(source),
        "-ac", "1", "-ar", str(RATE), "-sample_fmt", "s16", str(destination)
    ], check=True)


def _kokoro_files():
    model = os.environ.get("KOKORO_MODEL")
    voices = os.environ.get("KOKORO_VOICES")
    if not model or not voices or not Path(model).is_file() or not Path(voices).is_file():
        return None
    return model, voices


def _load_kokoro():
    """Load one CPU ONNX session per production process and reuse it for all beats."""
    global _KOKORO, _KOKORO_LOAD_ERROR
    if _KOKORO is not None:
        return _KOKORO
    if _KOKORO_LOAD_ERROR is not None:
        raise RuntimeError(_KOKORO_LOAD_ERROR)
    files = _kokoro_files()
    if not files:
        raise RuntimeError("Kokoro model/voice bundle is not installed.")
    try:
        import onnxruntime as ort
        from kokoro_onnx import Kokoro
        model, voices = files
        options = ort.SessionOptions()
        options.intra_op_num_threads = max(1, min(4, os.cpu_count() or 2))
        options.inter_op_num_threads = 1
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        session = ort.InferenceSession(
            model, sess_options=options, providers=["CPUExecutionProvider"]
        )
        _KOKORO = Kokoro.from_session(session, voices)
        return _KOKORO
    except Exception as exc:
        _KOKORO_LOAD_ERROR = f"Kokoro initialization failed: {exc!r}"
        raise RuntimeError(_KOKORO_LOAD_ERROR) from exc


def _piper_config():
    piper = os.environ.get("PIPER_BIN") or shutil.which("piper")
    model = os.environ.get("PIPER_MODEL")
    card = os.environ.get("PIPER_MODEL_CARD")
    approved = os.environ.get("PIPER_MODEL_LICENSE_APPROVED", "").lower() == "true"
    repo_license = os.environ.get("PIPER_REPO_LICENSE", "").strip().lower()
    card_text = ""
    if card and Path(card).is_file():
        card_text = Path(card).read_text(encoding="utf-8", errors="replace").lower()
    allowed = ("dataset" in card_text and "public domain" in card_text and repo_license == "mit")
    if piper and model and Path(model).is_file() and approved and allowed:
        return piper, model
    return None


def _available_engines():
    engines = []
    if _kokoro_files():
        try:
            _load_kokoro()
            engines.append("kokoro")
            print("TTS: Kokoro neural voice available (" + os.environ.get("KOKORO_VOICE", "am_michael") + ")", flush=True)
        except Exception as exc:
            print("TTS: Kokoro unavailable; checking fallbacks:", exc, flush=True)
    # The cached LJSpeech Piper model is a different-speaker voice. Do not switch
    # to it mid-channel; keeping the reference-like American male voice consistent
    # is more important than using every available model.
    if shutil.which("espeak-ng") or shutil.which("espeak"):
        engines.append("espeak")
    if not engines:
        raise RuntimeError("No free offline TTS engine found. Install Kokoro or eSpeak NG.")
    return engines


def _synth_kokoro(text, output_path, speed, beat_index):
    import soundfile as sf
    engine = _load_kokoro()
    voice = os.environ.get("KOKORO_VOICE", "am_michael").strip() or "am_michael"
    # Reference-informed synthetic US-English male cartoon delivery: mid-low
    # register, crisp consonants, compact pauses and a lightly mechanical cadence.
    # The first/escalation beats are slightly brisker; the final punchline eases back.
    global_speed = 1.0 + (float(speed) - BASE_SPEED) * 0.0032
    beat_adjust = _BEAT_SPEED[min(beat_index, len(_BEAT_SPEED) - 1)]
    tts_speed = max(0.94, min(1.34, global_speed + beat_adjust))
    samples, sample_rate = engine.create(
        text, voice=voice, speed=tts_speed, lang="en-us"
    )
    raw = Path(str(output_path) + ".kokoro.wav")
    sf.write(str(raw), samples, int(sample_rate), subtype="PCM_16")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg required to normalize Kokoro output.")
    _normalise_wav(raw, output_path, ffmpeg)
    raw.unlink(missing_ok=True)
    return f"Kokoro-82M {voice} (US English)"


def _synth_piper(text, output_path, speed):
    piper_config = _piper_config()
    if not piper_config:
        raise RuntimeError("Approved Piper voice model is unavailable.")
    piper, model = piper_config
    raw = Path(str(output_path) + ".piper.wav")
    length_scale = max(0.70, min(1.0, 170.0 / max(170.0, float(speed))))
    subprocess.run([
        piper, "--model", model, "--output_file", str(raw),
        "--length_scale", str(round(length_scale, 3))
    ], input=text, text=True, check=True)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg required to normalize Piper output.")
    _normalise_wav(raw, output_path, ffmpeg)
    raw.unlink(missing_ok=True)
    return "Piper en_US-ljspeech-medium (US English)"


def _synth_espeak(text, output_path, speed, beat_index=0):
    espeak = shutil.which("espeak-ng") or shutil.which("espeak")
    if not espeak:
        raise RuntimeError("eSpeak NG is not installed.")
    beat_rate = _ESPEAK_BEAT_RATE[min(beat_index, len(_ESPEAK_BEAT_RATE) - 1)]
    line_speed = max(145, min(330, int(round(float(speed) * beat_rate))))
    subprocess.run([
        espeak, "-v", "en-us", "-s", str(line_speed), "-p", "45", "-a", "168", "-g", "4",
        "-w", str(output_path), text
    ], check=True)
    return "eSpeak NG US male-style robotic fallback"


def _synth_one(text, output_path, speed, engine, beat_index):
    if engine == "kokoro":
        return _synth_kokoro(text, output_path, speed, beat_index)
    if engine == "piper":
        return _synth_piper(text, output_path, speed)
    if engine == "espeak":
        return _synth_espeak(text, output_path, speed, beat_index)
    raise ValueError("Unknown TTS engine: " + str(engine))


def synthesize_lines(lines, output_path, max_duration=19.6):
    """Create consistent-voice narration and measured SRT timings for each beat."""
    lines = [str(x).strip() for x in lines if str(x).strip()]
    if not lines:
        raise ValueError("Episode has no narration lines.")
    if len(lines) > 7:
        raise ValueError("Narration has too many beats; maximum is seven.")
    engines = _available_engines()
    last_error = None
    with tempfile.TemporaryDirectory(prefix="orbit-tts-") as td:
        td = Path(td)
        for engine in engines:
            speed = BASE_SPEED
            for attempt in range(MAX_ATTEMPTS):
                parts = []
                try:
                    for index, line in enumerate(lines):
                        path = td / f"{engine}-line-{index}.wav"
                        engine_name = _synth_one(line, path, speed, engine, index)
                        with wave.open(str(path), "rb") as wav:
                            if (wav.getframerate() != RATE or wav.getnchannels() != CHANNELS
                                    or wav.getsampwidth() != SAMPLE_WIDTH):
                                normal = td / f"{engine}-normal-{index}.wav"
                                ffmpeg = shutil.which("ffmpeg")
                                if not ffmpeg:
                                    raise RuntimeError("FFmpeg required to normalize TTS audio.")
                                _normalise_wav(path, normal, ffmpeg)
                                path = normal
                            with wave.open(str(path), "rb") as wav:
                                frames = wav.readframes(wav.getnframes())
                                duration = wav.getnframes() / wav.getframerate()
                        parts.append((path, frames, duration))
                except Exception as exc:
                    last_error = exc
                    parts = []
                    print(f"TTS: {engine} failed; retrying full episode with next engine: {exc!r}", flush=True)
                    break

                gaps = [_GAPS[min(i, len(_GAPS) - 1)] for i in range(len(parts) - 1)]
                total = sum(x[2] for x in parts) + sum(gaps)
                if total <= max_duration:
                    break
                speed += 10
                parts = []
            else:
                total = float("inf")

            if parts:
                gaps = [_GAPS[min(i, len(_GAPS) - 1)] for i in range(len(parts) - 1)]
                total = sum(x[2] for x in parts) + sum(gaps)
                if total <= max_duration:
                    break
                last_error = RuntimeError(
                    f"Narration is too long ({total:.1f}s) at safe {engine} speed."
                )
                parts = []
                print(f"TTS: {engine} is too long; trying the next free engine.", flush=True)
        else:
            raise RuntimeError(
                f"No narration engine could fit the full script in {max_duration:.1f}s. "
                f"Last issue: {last_error!r}. Shorten the script instead of dropping beats."
            )

        # `parts` contains a complete episode synthesized by one engine only.
        gaps = [_GAPS[min(i, len(_GAPS) - 1)] for i in range(len(parts) - 1)]
        timings = []
        cursor = 0.0
        audio = bytearray()
        for i, (_, frames, duration) in enumerate(parts):
            start = cursor
            audio.extend(frames)
            cursor += duration
            timings.append({"start": round(start, 3), "end": round(cursor, 3), "text": lines[i]})
            if i < len(parts) - 1:
                gap_frames = int(gaps[i] * RATE)
                audio.extend(b"\x00\x00" * gap_frames)
                cursor += gap_frames / RATE
        with wave.open(str(output_path), "wb") as out:
            out.setnchannels(CHANNELS)
            out.setsampwidth(SAMPLE_WIDTH)
            out.setframerate(RATE)
            out.writeframes(bytes(audio))
    return {
        "engine": engine_name,
        "speed": speed,
        "duration": round(cursor, 3),
        "timings": timings,
        "voice": os.environ.get("KOKORO_VOICE", "am_michael") if engine == "kokoro" else None,
    }


def write_srt(timings, path):
    def stamp(seconds):
        ms = round(seconds * 1000)
        h = ms // 3600000
        ms %= 3600000
        m = ms // 60000
        ms %= 60000
        s = ms // 1000
        ms %= 1000
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    rows = []
    for i, item in enumerate(timings, 1):
        rows.extend([
            str(i),
            f'{stamp(item["start"])} --> {stamp(item["end"])}',
            item["text"],
            "",
        ])
    Path(path).write_text("\n".join(rows), encoding="utf-8")
