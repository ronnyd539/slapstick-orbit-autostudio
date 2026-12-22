"""Pre-publish QA: story uniqueness, scenario coverage, scene output and licenses."""
import tempfile, hashlib, json, gc
from pathlib import Path
import story_engine, scene_engine, asset_manager, audio_engine
from youtube_upload import clean_public_description, episode_recovery_tag

old_history=story_engine.HISTORY_FILE
old_history_fn=story_engine._history
old_record_fn=story_engine.record_episode
with tempfile.TemporaryDirectory() as td:
    story_engine.HISTORY_FILE=Path(td)/"episode_history.json"
    # Use an in-memory ledger for the 1,000-case generator test. The production
    # ledger remains JSON-backed; this avoids 1,000 repeated full-file rewrites in CI.
    memory={"episode_ids":[],"story_fingerprints":[],"scenario_ids":[],
            "scenario_cycle":0,"counter":0,"recent_scripts":[],"reservations":{}}
    story_engine._history=lambda: memory
    def memory_record(ep,video_id=None,status=None):
        eid=ep["episode_id"]
        if eid not in memory["episode_ids"]:
            if int(ep.get("scenario_cycle",0))>int(memory["scenario_cycle"]):
                memory["scenario_ids"]=[]
                memory["scenario_cycle"]=int(ep["scenario_cycle"])
            memory["episode_ids"].append(eid)
            memory["story_fingerprints"].append(ep["story_fingerprint"])
            memory["scenario_ids"].append(ep["scenario_id"])
            memory["counter"]=max(memory["counter"],int(ep.get("history_counter",0)))
            memory["recent_scripts"].append({"text":ep.get("voice_text",""),"title":ep.get("title",""),"hook_style":ep.get("hook_style","")})
            memory["recent_scripts"]=memory["recent_scripts"][-1000:]
        entry=memory["reservations"].setdefault(eid,{})
        entry.update({"title":ep.get("title",""),"scenario_id":ep.get("scenario_id",""),
                      "status":status or ("published" if video_id else "reserved")})
        if video_id: entry.update({"video_id":video_id,"status":"published"})
    story_engine.record_episode=memory_record
    fingerprints=set(); scripts=set(); scenarios=[]; seeds=set(); hook_styles=[]; title_set=set()
    scenario_count=len(story_engine.SCENARIOS)
    print("QA: generating 1,000 scripts", flush=True)
    for i in range(1000):
        ep=story_engine.make_episode(f"qa-{i}")
        assert ep["story_fingerprint"] not in fingerprints, "Repeated story fingerprint"
        assert ep["voice_text"] not in scripts, "Repeated spoken text"
        assert len(ep["voice_lines"])==6, "Expected six narrative beats (cold open + context + 4 story beats)"
        assert ep["voice_lines"][0]==ep["cold_open"], "First spoken beat must be the cold open"
        assert ep["voice_lines"][1]==ep["hook"], "Second spoken beat must provide story context"
        assert "#Shorts" not in ep["title"] and "| Slapstick Orbit" not in ep["title"], "Boilerplate title suffix must stay out of the title"
        assert 1 <= len(ep["title"]) <= 100, "YouTube title length is invalid"
        fingerprints.add(ep["story_fingerprint"]);scripts.add(ep["voice_text"])
        scenarios.append(ep["scenario_id"]);seeds.add(ep["scene_seed"])
        hook_styles.append(ep["hook_style"]);title_set.add(ep["title"])
        story_engine.record_episode(ep,status="test")
        if (i+1)%250==0: print(f"QA: generated {i+1}/1000", flush=True)
    print("QA: checking scene renderers", flush=True)
    assert len(set(scenarios[:scenario_count]))==scenario_count, (
        f"First {scenario_count} episodes must cover every core scenario"
    )
    assert len(seeds)>=990, "Scene seeds need broad variation"
    assert set(hook_styles)=={"impact-first","prop-first","reaction-first"}, "All three hook styles must be tested"
    assert len(title_set)>=55, "Scenario-specific title pool should be exercised across the test set"

    # All 27 scenarios must have script variants. Render one real frame for each
    # of the six newly-added action families; the previous 21 base renderers were
    # validated in the preceding Retention Premium release.
    new_action_ids={"automatic_door","laundry_pop","sprinkler_spin","self_checkout","kite_escape","popcorn_burst"}
    for item in story_engine.SCENARIOS:
        assert item["id"] in story_engine.VARIANTS, f"Missing story variants: {item['id']}"
    for item in story_engine.SCENARIOS:
        if item["id"] not in new_action_ids:
            continue
        ep=dict(item)
        ep.update({
            "palette":2,"scene_seed":17329,"background_variant":521,
            "weather":"clear","time_of_day":"day","season":"summer",
            "camera_mode":"gentle_push","hook_style":"reaction-first","captions":["Orbit makes a plan."],
            "caption_timeline":[{"start":0,"end":3,"text":"Orbit makes a plan."}]
        })
        frame=scene_engine.draw_frame(ep,9.5)
        assert frame.size==(720,1280), f"Invalid scene size for {item['id']}"
        extrema=frame.getextrema()
        assert any(high-low>5 for low,high in extrema), f"Blank frame for {item['id']}"
        del frame
        scene_engine.clear_render_caches()
        gc.collect()
        print(f"QA: new scene {item['id']} passed", flush=True)

    print("QA: checking automatic-door geometry across its full animation", flush=True)
    door_item=next(x for x in story_engine.SCENARIOS if x["id"]=="automatic_door")
    door_ep=dict(door_item)
    door_ep.update({
        "palette":2,"scene_seed":17329,"background_variant":521,
        "weather":"clear","time_of_day":"day","season":"summer",
        "camera_mode":"gentle_push","hook_style":"reaction-first",
        "captions":["Orbit makes a plan."],
        "caption_timeline":[{"start":0,"end":3,"text":"Orbit makes a plan."}]
    })
    # Exercise closed, fully-open, closing, and second-open states. The original
    # invalid geometry occurred near the first full-open portion (~3 seconds).
    for moment in (0.0,1.2,2.1,2.8,3.5,4.8,5.5,6.3,7.0,8.0,9.0,12.0,19.5):
        door_frame=scene_engine.draw_frame(door_ep,moment)
        assert door_frame.size==(720,1280), f"Door frame invalid at {moment}s"
        del door_frame
    scene_engine.clear_render_caches()
    gc.collect()
    print("QA: automatic-door geometry passed across 13 animation times", flush=True)

    print("QA: checking world variation", flush=True)
    # Backgrounds must respond to seeded weather/time/world variations.
    ep=dict(story_engine.SCENARIOS[0])
    ep.update({"palette":1,"scene_seed":1234,"weather":"clear","time_of_day":"day",
               "season":"summer","camera_mode":"gentle_push","captions":["Test"],
               "caption_timeline":[{"start":0,"end":2,"text":"Test"}]})
    frame1=scene_engine.draw_frame(ep,4.0)
    ep.update({"scene_seed":8765,"weather":"snow","time_of_day":"night","season":"winter","palette":5})
    frame2=scene_engine.draw_frame(ep,4.0)
    assert hashlib.sha256(frame1.tobytes()).digest()!=hashlib.sha256(frame2.tobytes()).digest()

    print("QA: checking persistent reservation", flush=True)
    # Switch back to the real JSON-backed functions for durable reservation testing.
    story_engine._history=old_history_fn
    story_engine.record_episode=old_record_fn
    # Reservation is durable; a retry must never downgrade a completed upload.
    reserved=story_engine.make_episode("qa-reservation-persistence")
    story_engine.record_episode(reserved,status="reserved")
    story_engine.record_episode(reserved,video_id="QA_VIDEO_ID",status="published")
    story_engine.record_episode(reserved,status="failed_reserved")
    ledger=json.loads(story_engine.HISTORY_FILE.read_text(encoding="utf-8"))
    saved=ledger["reservations"][reserved["episode_id"]]
    assert saved["status"]=="published" and saved["video_id"]=="QA_VIDEO_ID"

    print("QA: checking clean public descriptions and internal recovery", flush=True)
    sample_description = "\n".join([
        "The machine ate his money!",
        "Creative planning assisted by ChatGPT. Original Orbit cartoon production by Slapstick Orbit.",
        "",
        "Episode reference: ORBIT-abc123",
        "ORBIT_EPISODE_ID=abc123",
        "",
        "Third-party asset credits:",
        "- Test Asset — Creator; https://example.com; CC-BY-4.0",
    ])
    clean = clean_public_description(sample_description)
    assert "ChatGPT" not in clean and "Episode reference:" not in clean and "ORBIT_EPISODE_ID=" not in clean
    assert "Third-party asset credits:" in clean and "CC-BY-4.0" in clean
    tag_a = episode_recovery_tag("abc123")
    tag_b = episode_recovery_tag("abc123")
    assert tag_a == tag_b and tag_a.startswith("orbit_internal_")
    assert "abc123" not in clean, "Internal ID leaked into public description"

    print("QA: checking audio and licenses", flush=True)
    # Optional asset registry fails closed on non-commercial/unknown licenses.
    denied={"CC-BY-NC-4.0","CC-BY-ND-4.0","CC-BY-SA-4.0","All-Rights-Reserved","UNKNOWN"}
    assert not (denied & asset_manager.ALLOWED)
    # Exercise the six newly-added scenario-specific audio cue generators.
    audio_actions={"door","laundry","sprinkler","checkout","kite","popcorn"}
    with tempfile.TemporaryDirectory() as ad:
        for action in audio_actions:
            sfx=Path(ad)/f"{action}.wav"
            music=Path(ad)/f"{action}-music.wav"
            # Short smoke WAVs validate each action cue without rendering six
            # full 20-second music beds during every GitHub Actions run.
            audio_engine.create_audio(sfx,music,action,1.5,seed="qa-"+action)
            assert sfx.stat().st_size>1000 and music.stat().st_size>1000
            print(f"QA: audio {action} passed", flush=True)
    print(f"SELF-TEST PASSED: 1,000 distinct six-beat scripts; {scenario_count}/{scenario_count} scenario coverage; "
          f"three hook styles; six new action-scene smoke renders; audio, world-variation, reservation and license checks.")
story_engine.HISTORY_FILE=old_history
story_engine._history=old_history_fn
story_engine.record_episode=old_record_fn
