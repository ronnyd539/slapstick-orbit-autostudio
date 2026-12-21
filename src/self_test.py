"""Pre-publish QA: story uniqueness, scenario coverage, scene output and licenses."""
import tempfile, hashlib, json
from pathlib import Path
import story_engine, scene_engine, asset_manager, audio_engine

old_history=story_engine.HISTORY_FILE
with tempfile.TemporaryDirectory() as td:
    story_engine.HISTORY_FILE=Path(td)/"episode_history.json"
    fingerprints=set(); scripts=set(); scenarios=[]; seeds=set(); hook_styles=[]; title_set=set()
    for i in range(1000):
        ep=story_engine.make_episode(f"qa-{i}")
        assert ep["story_fingerprint"] not in fingerprints, "Repeated story fingerprint"
        assert ep["voice_text"] not in scripts, "Repeated spoken text"
        assert len(ep["voice_lines"])==5, "Expected five narrative beats"
        assert ep["voice_lines"][0]==ep["cold_open"], "First spoken beat must be the cold open"
        assert ep["title"].endswith("| Slapstick Orbit"), "Scenario-specific title missing channel suffix"
        fingerprints.add(ep["story_fingerprint"]);scripts.add(ep["voice_text"])
        scenarios.append(ep["scenario_id"]);seeds.add(ep["scene_seed"])
        hook_styles.append(ep["hook_style"]);title_set.add(ep["title"])
        story_engine.record_episode(ep,status="test")
    scenario_count=len(story_engine.SCENARIOS)
    assert len(set(scenarios[:scenario_count]))==scenario_count, (
        f"First {scenario_count} episodes must cover every core scenario"
    )
    assert len(seeds)>=990, "Scene seeds need broad variation"
    assert set(hook_styles)=={"impact-first","prop-first","reaction-first"}, "All three hook styles must be tested"
    assert len(title_set)>=55, "Scenario-specific title pool should be exercised across the test set"

    # Check multiple timing points for every action renderer, not just one idle frame.
    for item in story_engine.SCENARIOS:
        ep=dict(item)
        ep.update({
            "palette":2,"scene_seed":17329,"background_variant":521,
            "weather":"clear","time_of_day":"day","season":"summer",
            "camera_mode":"gentle_push","hook_style":"reaction-first","captions":["Orbit makes a plan."],
            "caption_timeline":[{"start":0,"end":3,"text":"Orbit makes a plan."}]
        })
        for moment in (1.0,5.5,9.5,13.5,17.5):
            frame=scene_engine.draw_frame(ep,moment)
            assert frame.size==(720,1280), f"Invalid scene size for {item['id']} at {moment}s"
            extrema=frame.getextrema()
            assert any(high-low>5 for low,high in extrema), f"Blank frame for {item['id']} at {moment}s"

    # Backgrounds must respond to seeded weather/time/world variations.
    ep=dict(story_engine.SCENARIOS[0])
    ep.update({"palette":1,"scene_seed":1234,"weather":"clear","time_of_day":"day",
               "season":"summer","camera_mode":"gentle_push","captions":["Test"],
               "caption_timeline":[{"start":0,"end":2,"text":"Test"}]})
    frame1=scene_engine.draw_frame(ep,4.0)
    ep.update({"scene_seed":8765,"weather":"snow","time_of_day":"night","season":"winter","palette":5})
    frame2=scene_engine.draw_frame(ep,4.0)
    assert hashlib.sha256(frame1.tobytes()).digest()!=hashlib.sha256(frame2.tobytes()).digest()

    # Reservation is durable; a retry must never downgrade a completed upload.
    reserved=story_engine.make_episode("qa-reservation-persistence")
    story_engine.record_episode(reserved,status="reserved")
    story_engine.record_episode(reserved,video_id="QA_VIDEO_ID",status="published")
    story_engine.record_episode(reserved,status="failed_reserved")
    ledger=json.loads(story_engine.HISTORY_FILE.read_text(encoding="utf-8"))
    saved=ledger["reservations"][reserved["episode_id"]]
    assert saved["status"]=="published" and saved["video_id"]=="QA_VIDEO_ID"

    # Optional asset registry fails closed on non-commercial/unknown licenses.
    denied={"CC-BY-NC-4.0","CC-BY-ND-4.0","CC-BY-SA-4.0","All-Rights-Reserved","UNKNOWN"}
    assert not (denied & asset_manager.ALLOWED)
    # Exercise the six newly-added scenario-specific audio cue generators.
    audio_actions={"skateboard","vacuum","laser","copier","snowball","coffee"}
    with tempfile.TemporaryDirectory() as ad:
        for action in audio_actions:
            sfx=Path(ad)/f"{action}.wav"
            music=Path(ad)/f"{action}-music.wav"
            audio_engine.create_audio(sfx,music,action,20,seed="qa-"+action)
            assert sfx.stat().st_size>1000 and music.stat().st_size>1000
    print(f"SELF-TEST PASSED: 1,000 distinct cold-open scripts; {scenario_count}/{scenario_count} scenario coverage; "
          f"three hook styles; {scenario_count}/{scenario_count} scene renders; audio, world-variation, reservation and license checks.")
story_engine.HISTORY_FILE=old_history
