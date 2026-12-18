#!/usr/bin/env python3
"""Gemini-powered 10–15 minute Orbit script and storyboard generator."""
import argparse, difflib, hashlib, json, os, re, sys, time
from datetime import datetime, timezone
from pathlib import Path
from google import genai
from google.genai import types
from json_repair import loads as repair_json_loads

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"longform/episodes"
HISTORY=ROOT/"longform/episode_history.json"
DEFAULT_MODEL=os.getenv("GEMINI_MODEL","gemini-3.5-flash-lite")
MIN_WORDS,MAX_WORDS=1250,1950

SYSTEM="""You are the head writer, comedy showrunner and animation director for Slapstick Orbit.
ONLY character: Orbit, the same white stickman with round white head, large expressive black eyes,
small mouth, thin limbs and bright red sneakers. No other humans, animals, mascots, crowds or
speaking characters. Props and non-character machines may appear but never become characters.
Write original family-friendly 2D cartoon comedy for English-speaking US viewers. Do not copy
existing cartoons, movies, creators or supplied videos. Create a complete 10–15 minute episode:
12–16 scenes, total duration 600–900 seconds, 1,250–1,950 spoken words. Story structure:
visual cold open, clear goal, plan, 3 escalating physical comedy complications, midpoint reversal,
inventive climax and final punchline. Every narrated action must be visible in action_beats.
No teleporting props: track where Orbit and every important object begin/end each scene.
For each scene include scene_number, scene_title, location, duration_seconds, exact narration,
orbit_dialogue, action_beats (at least 3 ordered concrete actions), props, background_and_lighting,
camera, sound_cues (original SFX/music notes), continuity_notes. Include title, logline,
central_comedy_engine, synopsis, thumbnail_concept, character_bible, complete narration_only,
youtube_description and youtube_tags. Natural American English. No repeated filler or generic
subscribe interruptions. Return JSON only."""

def load_history():
    try:
        d=json.loads(HISTORY.read_text(encoding="utf-8"))
        return d if isinstance(d,dict) and isinstance(d.get("episodes"),list) else {"episodes":[]}
    except (OSError,json.JSONDecodeError):
        return {"episodes":[]}

def norm(s): return re.sub(r"[^a-z0-9 ]+"," ",s.lower()).strip()

def duplicate(title,logline,hist):
    cand=norm(title+" "+logline)
    for old in hist["episodes"][-150:]:
        oldtext=norm(str(old.get("title",""))+" "+str(old.get("logline","")))
        if oldtext and (difflib.SequenceMatcher(None,cand,oldtext).ratio()>=.78 or
            difflib.SequenceMatcher(None,norm(title),norm(str(old.get("title","")))).ratio()>=.82):
            return old.get("title","previous episode")
    return None

def parse_json(s):
    s=s.strip()
    if s.startswith("```"):
        s=re.sub(r"^```(?:json)?\s*","",s)
        s=re.sub(r"\s*```$","",s)
    a,b=s.find("{"),s.rfind("}")
    if a<0 or b<=a: raise ValueError("Gemini returned no JSON object")
    return repair_json_loads(s[a:b+1])

def spoken_words(d):
    return len(re.findall(r"\b[\w’'-]+\b",str(d.get("narration_only",""))))

def validate(d):
    e=[]
    scenes=d.get("scenes",[])
    if not isinstance(scenes,list) or not 12<=len(scenes)<=16: e.append("Need 12–16 scenes")
    else:
        total=sum(int(x.get("duration_seconds",0)) for x in scenes)
        if not 600<=total<=900: e.append(f"Scene duration total {total}; need 600–900 seconds")
        for i,s in enumerate(scenes,1):
            for k in ("scene_title","location","narration","action_beats","background_and_lighting","camera","sound_cues","continuity_notes"):
                if not s.get(k): e.append(f"Scene {i} missing {k}")
            if len(s.get("action_beats",[]))<3: e.append(f"Scene {i} needs 3+ action beats")
    wc=spoken_words(d)
    if not MIN_WORDS<=wc<=MAX_WORDS: e.append(f"Narration-only script has {wc} words; need {MIN_WORDS}–{MAX_WORDS}")
    for k in ("title","logline","synopsis","narration_only"): 
        if not d.get(k): e.append(f"Missing {k}")
    return e

def prompt(theme,seed,hist):
    recent="\n".join(f"- {x.get('title','')} | {x.get('logline','')}" for x in hist["episodes"][-40:]) or "- None yet"
    return f"""Create one new full Slapstick Orbit episode.
Theme: {theme or "choose a fresh, surprising comedy premise"}
Generation seed: {seed}
Avoid these recent premises and titles:
{recent}
Return valid JSON with fields:
title, logline, central_comedy_engine, runtime_seconds, estimated_spoken_word_count,
thumbnail_concept, synopsis, character_bible {{orbit_appearance,personality,continuity_rules}},
scenes [12–16 objects with scene_number,scene_title,location,duration_seconds,narration,
orbit_dialogue,action_beats,props,background_and_lighting,camera,sound_cues,continuity_notes],
narration_only, youtube_description, youtube_tags.
Constraints: 1,250–1,950 spoken words, scenes sum 600–900 seconds. One character only: Orbit.
Every prop/action is physically continuous. Each scene has changing and specific background/camera.
Do not provide an outline instead of a complete script. JSON only."""

def call_gemini(model,api_key,p,hist):
    client=genai.Client(api_key=api_key)
    for attempt in range(5):
        try:
            r=client.models.generate_content(
                model=model,contents=p,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM,temperature=.9,
                    response_mime_type="application/json",max_output_tokens=20000))
            if not r.text: raise RuntimeError("Empty Gemini response")
            return parse_json(r.text)
        except Exception as ex:
            msg=str(ex).lower()
            retry=any(x in msg for x in ("429","resource_exhausted","503","500","unavailable","timeout","deadline"))
            if not retry or attempt==4: raise
            wait=min(90,8*2**attempt)
            print(f"Temporary Gemini error; retrying in {wait}s",flush=True)
            time.sleep(wait)

def markdown(d,eid):
    b=d.get("character_bible",{})
    out=[f"# {d['title']}","",f"Episode ID: `{eid}`",
         f"Runtime: {d.get('runtime_seconds')} seconds","", "## Logline",d["logline"],"",
         "## Synopsis",d["synopsis"],"", "## Character continuity",
         str(b.get("orbit_appearance","White stickman, round white head, expressive black eyes, red sneakers.")),
         str(b.get("personality","Curious, optimistic, impulsive and expressive.")),""]
    for s in d["scenes"]:
        out += [f"## Scene {s['scene_number']}: {s['scene_title']}",
                f"**Location:** {s['location']} | **Duration:** {s['duration_seconds']} sec","",
                "### Narration",s["narration"],"","### Orbit dialogue",s.get("orbit_dialogue",""),"",
                "### Action beats"]+[f"{i}. {a}" for i,a in enumerate(s["action_beats"],1)]
        out += ["","### Props",", ".join(s.get("props",[])),"",
                "### Background and lighting",s["background_and_lighting"],"",
                "### Camera",s["camera"],"","### Sound cues"]+[f"- {x}" for x in s["sound_cues"]]
        out += ["","### Continuity",s["continuity_notes"],""]
    out += ["## Narration-only recording script",d["narration_only"],"",
            "## YouTube description",d.get("youtube_description",""),"",
            "## YouTube tags",", ".join(d.get("youtube_tags",[]))]
    return "\n".join(out)+"\n"

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--theme",default="")
    ap.add_argument("--model",default=DEFAULT_MODEL)
    ap.add_argument("--seed",default=os.getenv("EPISODE_SEED",""))
    a=ap.parse_args()
    key=os.getenv("GEMINI_API_KEY")
    if not key:
        print("ERROR: GEMINI_API_KEY is not set",file=sys.stderr);return 2
    OUT.mkdir(parents=True,exist_ok=True)
    hist=load_history()
    seed=a.seed or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    theme=a.theme
    for attempt in range(1,6):
        d=call_gemini(a.model,key,prompt(theme,f"{seed}-{attempt}",hist),hist)
        errors=validate(d)
        old=duplicate(str(d.get("title","")),str(d.get("logline","")),hist)
        if old: errors.append(f"Too similar to prior episode: {old}")
        if not errors: break
        print("Quality gate: "+"; ".join(errors),file=sys.stderr)
        theme += "\nRevise the previous attempt to fix these errors: "+"; ".join(errors)
    else:
        print("No valid unique script after 3 attempts",file=sys.stderr);return 3
    eid=hashlib.sha256((seed+d["title"]+d["logline"]).encode()).hexdigest()[:12]
    slug=re.sub(r"[^a-z0-9]+","-",d["title"].lower()).strip("-")[:50] or "orbit-episode"
    filename=datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")+"-"+slug+"-"+eid
    (OUT/f"{filename}.json").write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/f"{filename}.md").write_text(markdown(d,eid),encoding="utf-8")
    hist["episodes"].append({"episode_id":eid,"title":d["title"],"logline":d["logline"],
        "created_at":datetime.now(timezone.utc).isoformat(),"word_count":spoken_words(d),
        "runtime_seconds":d.get("runtime_seconds"),"script_file":f"longform/episodes/{filename}.md"})
    HISTORY.write_text(json.dumps(hist,ensure_ascii=False,indent=2),encoding="utf-8")
    print("SUCCESS:",d["title"],"|",spoken_words(d),"words |",d.get("runtime_seconds"),"seconds")
    print("Saved:",f"longform/episodes/{filename}.md")
    return 0

if __name__=="__main__": raise SystemExit(main())



0

