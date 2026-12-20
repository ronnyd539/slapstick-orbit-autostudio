"""License-aware optional assets. External files are opt-in and never scraped.

The built-in visuals and procedural sounds work without any third-party assets.
Only assets whose per-file license is recorded and commercially compatible load.
"""
import json, random, wave
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ASSET_ROOT=ROOT/"assets"
MANIFEST=ASSET_ROOT/"asset_manifest.json"
USED={}
_MANIFEST_CACHE=None
_CHOICE_CACHE={}
ALLOWED={
 "CC0-1.0","CC-BY-4.0","CC-BY-3.0",
 "OGA-BY-4.0","MIT","Apache-2.0","OFL-1.1"
}
ATTRIBUTION={"CC-BY-4.0","CC-BY-SA-4.0","CC-BY-3.0","CC-BY-SA-3.0","OGA-BY-4.0"}

def reset():
    USED.clear()
    _CHOICE_CACHE.clear()

def _manifest():
    global _MANIFEST_CACHE
    if _MANIFEST_CACHE is not None:
        return _MANIFEST_CACHE
    if not MANIFEST.exists():
        _MANIFEST_CACHE=[]
        return _MANIFEST_CACHE
    try: data=json.loads(MANIFEST.read_text(encoding="utf-8"))
    except Exception as exc: raise RuntimeError(f"Asset manifest is unreadable: {exc}")
    if not isinstance(data,list): raise RuntimeError("asset_manifest.json must be a list.")
    _MANIFEST_CACHE=data
    return data

def approved(category,tag=None):
    result=[]
    for item in _manifest():
        if not isinstance(item,dict): continue
        license_id=item.get("license")
        required=("title","creator","source_url","license_url","path")
        if license_id not in ALLOWED or not item.get("commercial_use") or not all(item.get(k) for k in required):
            continue
        rel=Path(str(item["path"]))
        if rel.is_absolute() or ".." in rel.parts: continue
        full=(ROOT/rel).resolve()
        if ASSET_ROOT.resolve() not in full.parents or not full.is_file(): continue
        if item.get("category")!=category: continue
        if tag and tag not in item.get("tags",[]) and "all" not in item.get("tags",[]): continue
        if category=="sound":
            try:
                with wave.open(str(full),"rb") as w:
                    if (w.getnchannels(),w.getsampwidth(),w.getframerate())!=(1,2,22050): continue
            except Exception: continue
        result.append((item,full))
    return result

def choose(category,tag,seed):
    key=(category,tag,str(seed))
    if key in _CHOICE_CACHE:
        choice=_CHOICE_CACHE[key]
        if choice is None:return None
        item,path=choice
        USED[str(path)]=item
        return path
    pool=approved(category,tag)
    if not pool:
        _CHOICE_CACHE[key]=None
        return None
    rng=random.Random(f"{seed}|{category}|{tag}")
    item,path=rng.choice(pool)
    _CHOICE_CACHE[key]=(item,path)
    USED[str(path)]=item
    return path

def credits():
    rows=[]
    for item in USED.values():
        lic=item.get("license")
        if lic in ATTRIBUTION or item.get("credit_requested"):
            rows.append(f'{item["title"]} — {item["creator"]}; {item["source_url"]}; {lic} ({item["license_url"]})')
    return "Third-party asset credits:\n"+"\n".join(f"- {x}" for x in sorted(set(rows))) if rows else ""

def report():
    return [{"title":x.get("title"),"license":x.get("license"),
             "approved":x.get("license") in ALLOWED and bool(x.get("commercial_use"))}
            for x in _manifest()]
