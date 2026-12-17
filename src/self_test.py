"""Fast pre-publish checks: story uniqueness and scene renderer compatibility."""
import tempfile
from pathlib import Path
import story_engine
import scene_engine

old_history=story_engine.HISTORY_FILE
with tempfile.TemporaryDirectory() as td:
    story_engine.HISTORY_FILE=Path(td)/"episode_history.json"
    fingerprints=set()
    scenarios=[]
    for i in range(1000):
        ep=story_engine.make_episode(f"ci-self-test-{i}")
        if ep["story_fingerprint"] in fingerprints:
            raise SystemExit("Duplicate story fingerprint during self-test")
        fingerprints.add(ep["story_fingerprint"])
        scenarios.append(ep["scenario_id"])
        story_engine.record_episode(ep,"test-only")
    if len(set(scenarios[:15])) != 15:
        raise SystemExit("First 15 episodes did not cover all 15 core scenarios")
    # Draw one representative frame for every core scenario to catch missing fields/actions.
    for item in story_engine.SCENARIOS:
        ep=dict(item)
        ep["palette"]=0
        ep["captions"]=["Orbit has a plan.","Then physics happens."]
        frame=scene_engine.draw_frame(ep,3.0)
        if frame.size != (720,1280):
            raise SystemExit(f"Wrong frame size for {item['id']}")
    print("SELF-TEST PASSED: 1,000 unique scripts; 15/15 scenarios; 15/15 scene renders.")
story_engine.HISTORY_FILE=old_history
