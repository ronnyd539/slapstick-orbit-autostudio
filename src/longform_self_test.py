"""Fast, upload-free validation of longform/story.json."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

import longform_producer as studio

story = studio.load_json(studio.STORY_FILE)
scenes, fingerprint = studio.validate_story(story)
counts = [len(item["narration"].split()) for item in scenes]
minutes = len(scenes) * studio.SEGMENT_SECONDS / 60
print(
    "LONG-FORM STORY PASSED:",
    len(scenes), "scenes |",
    f"{minutes:.1f} minutes |",
    sum(counts), "narration words |",
    f"{min(counts)}-{max(counts)} words per scene |",
    "all 15 action scenarios | 3 ordered chapters | fingerprint", fingerprint[:16],
)
