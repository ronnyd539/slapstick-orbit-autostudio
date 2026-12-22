#!/usr/bin/env python3
"""Install Slapstick Orbit R6: pre-reservation originality gate + cart cold-open.

Run from the repository root. Creates a timestamped backup before modifying files.
No credentials, schedules, upload visibility, voice, runtime, or workflows are changed.
"""
from __future__ import annotations

import ast
import py_compile
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.cwd()
SRC = ROOT / "src"
PRODUCER = SRC / "producer.py"
STORY = SRC / "story_engine.py"
SCENE = SRC / "scene_engine.py"
GUARD_SOURCE = Path(__file__).resolve().parents[1] / "src" / "originality_guard.py"
GUARD = SRC / "originality_guard.py"

required = (PRODUCER, STORY, SCENE, GUARD_SOURCE)
missing = [str(p) for p in required if not p.is_file()]
if missing:
    raise SystemExit("Required files missing; no changes made:\n" + "\n".join(missing))

producer_text = PRODUCER.read_text(encoding="utf-8")
story_text = STORY.read_text(encoding="utf-8")
scene_text = SCENE.read_text(encoding="utf-8")
guard_text = GUARD_SOURCE.read_text(encoding="utf-8")

# Parse existing modules first. Refuse to patch an unexpected code layout.
try:
    producer_tree = ast.parse(producer_text)
    story_tree = ast.parse(story_text)
    ast.parse(scene_text)
except SyntaxError as exc:
    raise SystemExit(f"Existing source has a syntax error; no files changed: {exc}")
producer_defs = {n.name for n in producer_tree.body if isinstance(n, ast.FunctionDef)}
story_defs = {n.name for n in story_tree.body if isinstance(n, ast.FunctionDef)}
if "main" not in producer_defs or not {"make_episode", "record_episode"}.issubset(story_defs):
    raise SystemExit("Producer/story source layout is not recognised; no files changed.")

# Producer integration: accept either a clean source or a complete previous install.
producer_import = "from originality_guard import choose_episode"
producer_call = 'ep=choose_episode(make_episode,slot,history_file=STATE/"episode_history.json",max_attempts=30)'
producer_old_line = "    ep=make_episode(slot)\n"
has_import = producer_import in producer_text
has_call = producer_call in producer_text
if has_import != has_call:
    raise SystemExit("Partial originality-gate integration detected; inspect source before retrying.")
if not has_import:
    import_anchor = "from story_engine import make_episode,record_episode\n"
    if import_anchor not in producer_text or producer_old_line not in producer_text:
        raise SystemExit("Producer selection lines differ from the expected source; no files changed.")
    producer_text = producer_text.replace(import_anchor, import_anchor + producer_import + "\n", 1)
    producer_text = producer_text.replace(producer_old_line, "    " + producer_call + "\n", 1)

# Store structured plot beats in the existing history file for stronger future checks.
old_history = '''        hist.setdefault("recent_scripts",[]).append({
            "fingerprint":ep["story_fingerprint"],
            "scenario_id":ep["scenario_id"],
            "text":ep.get("voice_text",""),
            "title":ep.get("title",""),
            "hook_style":ep.get("hook_style",""),
            "recorded_at":now
        })'''
new_history = '''        hist.setdefault("recent_scripts",[]).append({
            "fingerprint":ep["story_fingerprint"],
            "scenario_id":ep["scenario_id"],
            "text":ep.get("voice_text",""),
            "title":ep.get("title",""),
            "hook_style":ep.get("hook_style",""),
            # Structured beats let R6 compare plot substance, not only wording.
            "beats":{
                "hook":ep.get("hook",""),
                "setup":ep.get("setup",""),
                "escalation":ep.get("escalation",""),
                "payoff":ep.get("payoff",""),
                "dialogue":ep.get("dialogue",""),
            },
            "action":ep.get("action",""),
            "prop":ep.get("prop",""),
            "location":ep.get("location",""),
            "recorded_at":now
        })'''
if old_history in story_text:
    story_text = story_text.replace(old_history, new_history, 1)
elif '"beats":{' not in story_text or '"action":ep.get("action",""),' not in story_text:
    raise SystemExit("Story-history block differs from the expected source; no files changed.")

# Short cold-open improvement: visibly nudge the cart at 0-0.72s so the opening
# narration and the prop motion agree. The original full chase timing remains intact.
helper = '''def cart_opening_motion(t):
    """Small, readable first-beat roll; reaches 22px by 0.72s and then holds."""
    return 22.0 * ease(0.0, 0.72, t)


'''
character_anchor = 'def character_position(action,t,hook_style="prop-first"):\n'
if "def cart_opening_motion(t):" not in scene_text:
    if character_anchor not in scene_text:
        raise SystemExit("Character-position anchor not found; no files changed.")
    scene_text = scene_text.replace(character_anchor, helper + character_anchor, 1)

old_character_cart = '''    elif action=="cart":
        x-=145*ease(6,8,t)*(1-ease(11,13,t))
        y-=25*abs(math.sin(t*10))*ease(6,8,t)*(1-ease(11,13,t))
        tilt=-.35*ease(6,8,t)*(1-ease(11,12,t))'''
new_character_cart = '''    elif action=="cart":
        # Orbit notices the cart immediately, then the original chase starts later.
        opening_react=ease(.05,.22,t)*(1-ease(.62,.92,t))
        x+=9*opening_react
        x-=145*ease(6,8,t)*(1-ease(11,13,t))
        y-=25*abs(math.sin(t*10))*ease(6,8,t)*(1-ease(11,13,t))
        tilt=-.14*opening_react-.35*ease(6,8,t)*(1-ease(11,12,t))'''
if old_character_cart in scene_text:
    scene_text = scene_text.replace(old_character_cart, new_character_cart, 1)
elif "opening_react=ease(.05,.22,t)" not in scene_text:
    raise SystemExit("Cart character-motion block differs; no files changed.")

old_cart_prop = '''    elif act=="cart":
        q=ease(5,11,t);x=590-340*q
        rr(d,(x-62,830,x+62,916),12,(115,166,198,210),(242,249,255,255),4)'''
new_cart_prop = '''    elif act=="cart":
        q=ease(5,11,t)
        opening_roll=cart_opening_motion(t)
        x=590-opening_roll-340*q
        if t<1.0:
            trail_alpha=int(150*(1-t))
            for k in range(3):
                yy=840+k*25
                d.line((x+76,yy,x+116,yy-5),fill=(255,255,255,trail_alpha),width=4)
        rr(d,(x-62,830,x+62,916),12,(115,166,198,210),(242,249,255,255),4)'''
if old_cart_prop in scene_text:
    scene_text = scene_text.replace(old_cart_prop, new_cart_prop, 1)
elif "opening_roll=cart_opening_motion(t)" not in scene_text:
    raise SystemExit("Cart prop-motion block differs; no files changed.")

# Guard imports have to remain clean and the original six-beat format is unchanged.
if "def cart_opening_motion(t):" not in scene_text or "opening_roll=cart_opening_motion(t)" not in scene_text:
    raise SystemExit("Cart cold-open check failed; no files changed.")

stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
backup = ROOT / f"backup-r6-retention-{stamp}"
for path in (PRODUCER, STORY, SCENE, GUARD):
    if path.exists():
        dest = backup / path.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)

try:
    SRC.mkdir(exist_ok=True)
    GUARD.write_text(guard_text, encoding="utf-8")
    PRODUCER.write_text(producer_text, encoding="utf-8")
    STORY.write_text(story_text, encoding="utf-8")
    SCENE.write_text(scene_text, encoding="utf-8")

    for path in (GUARD, PRODUCER, STORY, SCENE):
        py_compile.compile(str(path), doraise=True)

    subprocess.run([sys.executable, str(GUARD), "--self-test"], cwd=ROOT, check=True)
    probe = (
        "import sys; from pathlib import Path; "
        f"sys.path.insert(0, {str(SRC)!r}); import scene_engine; "
        "f=scene_engine.cart_opening_motion; "
        "v=[f(x) for x in (0.0,0.18,0.36,0.72,1.0)]; "
        "assert v[0] == 0.0 and 0 < v[1] < v[2] <= 22.001 and abs(v[3]-22.0) < 0.01 and abs(v[4]-22.0) < 0.01, v; "
        "print('CART COLD-OPEN SELF-TEST PASS:', v)"
    )
    subprocess.run([sys.executable, "-c", probe], cwd=ROOT, check=True)
except Exception as exc:
    for path in (PRODUCER, STORY, SCENE, GUARD):
        saved = backup / path.relative_to(ROOT)
        if saved.exists():
            shutil.copy2(saved, path)
        elif path == GUARD and path.exists():
            path.unlink()
    raise SystemExit(f"R6 install failed; originals restored from {backup}: {exc}")

print("R6 RETENTION + ORIGINALITY UPGRADE INSTALLED")
print(f"Backup: {backup}")
print("Changed: producer.py, story_engine.py, scene_engine.py, originality_guard.py")
print("Unchanged: Piper voice, 20-second runtime, two-daily schedule, upload privacy, OAuth credentials, and YouTube upload code")
print("Next validation: python src/self_test.py && git diff --check")
