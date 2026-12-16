import unittest
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
EXPECTED=["idle","wave","selfie","proud","shocked","worried","run_a","run_b","reach","slip","fall","dazed","dizzy","recover","celebrate"]

class AssetTests(unittest.TestCase):
    def test_mascot_pose_library_present_and_transparent(self):
        for name in EXPECTED:
            path=ROOT/"assets"/"mascot"/f"{name}.png"
            self.assertTrue(path.exists(),f"Missing mascot pose: {path}")
            with Image.open(path) as im:
                self.assertEqual(im.mode,"RGBA")
                self.assertEqual(im.size,(420,420))
                self.assertIsNotNone(im.getchannel("A").getbbox())

    def test_cinematic_park_background_present(self):
        path=ROOT/"assets"/"backgrounds"/"park_cinematic.png"
        self.assertTrue(path.exists())
        with Image.open(path) as im:
            self.assertGreaterEqual(im.width,900)
            self.assertGreaterEqual(im.height,1500)

if __name__=="__main__":unittest.main()
