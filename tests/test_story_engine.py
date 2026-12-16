import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studio"))
from story_engine import make_episode, theoretical_story_combinations

class StoryEngineTests(unittest.TestCase):
    def test_large_combinatorial_space(self):
        self.assertGreater(theoretical_story_combinations(), 1_000_000)

    def test_deterministic_by_slot(self):
        self.assertEqual(make_episode("slot-a"), make_episode("slot-a"))

    def test_different_slots_create_different_episode_ids(self):
        ids = {make_episode(f"slot-{i}")["episode_id"] for i in range(100)}
        self.assertEqual(len(ids), 100)

    def test_required_youtube_fields(self):
        ep = make_episode("test-slot")
        for key in ("episode_id", "title", "description", "tags", "voice_text", "gag", "captions", "sound_cues"):
            self.assertIn(key, ep)
        self.assertTrue(ep["voice_text"].strip())
        self.assertGreaterEqual(len(ep["captions"]), 4)

if __name__ == "__main__":
    unittest.main()
