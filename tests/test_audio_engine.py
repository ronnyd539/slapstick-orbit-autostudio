import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studio"))
from audio_engine import make_sfx_bed

class AudioEngineTests(unittest.TestCase):
    def test_audio_bed_is_valid_wav(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "bed.wav"
            make_sfx_bed(2.0, [[0.5, "whoosh"], [1.2, "impact"]], out, 7)
            self.assertGreater(out.stat().st_size, 1000)
            with wave.open(str(out), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getframerate(), 48000)
                self.assertEqual(wf.getnframes(), 96000)

if __name__ == "__main__":
    unittest.main()
