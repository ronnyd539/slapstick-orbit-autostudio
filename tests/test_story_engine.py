import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from story_engine import make_episode

class StoryEngineTests(unittest.TestCase):
    def test_episode_shape_and_metadata(self):
        ep=make_episode("unit-test-episode")
        self.assertEqual(len(ep["episode_id"]),16)
        self.assertLessEqual(len(ep["title"]),95)
        self.assertTrue(ep["voice_text"])
        self.assertTrue(ep["story_signature"])
        self.assertGreaterEqual(len(ep["captions"]),4)

    def test_story_pool_is_large_and_recent_samples_vary(self):
        from story_engine import theoretical_story_combinations
        self.assertGreater(theoretical_story_combinations(), 1_000_000_000)
        sample = [make_episode(f"scale-test-{i}")["story_signature"] for i in range(250)]
        self.assertEqual(len(sample), len(set(sample)))

    def test_scheduled_slots_are_deterministic_but_distinct(self):
        a=make_episode("20261216-1317")
        b=make_episode("20261216-1517")
        self.assertNotEqual(a["episode_id"],b["episode_id"])
        self.assertEqual(make_episode("20261216-1317")["episode_id"],a["episode_id"])

if __name__=="__main__":unittest.main()
