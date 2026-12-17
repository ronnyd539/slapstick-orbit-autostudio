"""Combinatorial, history-aware original episode generator.

Every episode binds a concrete setting, prop, action and matching script.
It is not literally infinite: it creates a large combination space and refuses
to repeat any previously recorded episode fingerprint.
"""
import hashlib, json, itertools, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "state"
HISTORY_FILE = STATE / "episode_history.json"

# Each scenario is a consistent action/prop/script/visual cue package.
SCENARIOS = [
 {"id":"selfie_slip","location":"park","prop":"phone_banana","action":"slip","title":"The Perfect Selfie Disaster","hook":"Orbit finally found the perfect selfie spot.","setup":"He fixes his hair, checks the light, and smiles for the camera.","escalation":"A banana peel slides under his sneaker just as the timer flashes.","payoff":"The photo is perfect. Orbit is horizontal.","dialogue":"That's… actually my best angle.","voice":["Orbit wanted one perfect selfie.","He found the light. He found the angle. He found the smile.","Then the banana peel found him.","The picture came out perfect. Orbit did not."]},
 {"id":"pizza_drone","location":"delivery_room","prop":"pizza_drone","action":"pizza","title":"The Pizza Drone Disaster","hook":"Orbit ordered pizza by drone. What could go wrong?","setup":"The delivery drone glides in with a hot pizza box.","escalation":"A sudden gust sends the pizza straight toward Orbit.","payoff":"The pizza lands on his head like a very cheesy hat.","dialogue":"Delivery complete. Face first.","voice":["Orbit ordered pizza by drone. Easy.","The little delivery drone arrived right on time.","Then the pizza took a flight of its own.","Delivery complete. Face first."]},
 {"id":"umbrella_wind","location":"city_street","prop":"umbrella","action":"wind_spin","title":"The Umbrella Has Other Plans","hook":"Orbit opened an umbrella on a perfectly calm day.","setup":"He checks the sky. Not a cloud in sight.","escalation":"A giant gust catches the umbrella and spins him around.","payoff":"He stops dizzy, still holding the umbrella upside down.","dialogue":"Forecast says… me.","voice":["Orbit opened his umbrella on a calm day.","Not a single cloud. Not a single breeze.","Then the wind picked him as its favorite toy.","Orbit said, I am now the weather."]},
 {"id":"vending_snack","location":"office_lobby","prop":"vending","action":"vending","title":"The Vending Machine Won","hook":"Orbit paid for one tiny snack.","setup":"The snack gets stuck one inch above the tray.","escalation":"He taps the glass. The machine shakes and drops everything except his snack.","payoff":"One tiny snack rolls out and stops just beyond his reach.","dialogue":"Worth every penny. Not.","voice":["Orbit wanted one snack from the vending machine.","It got stuck. Just one inch away.","He tried a gentle tap. Then a not-so-gentle tap.","The machine won. The snack escaped."]},
 {"id":"treadmill_speed","location":"gym","prop":"treadmill","action":"treadmill","title":"The Treadmill Challenge","hook":"Orbit set the treadmill to beginner mode.","setup":"He takes one careful step and gives a confident thumbs-up.","escalation":"The speed climbs by itself. His legs turn into a blur.","payoff":"The belt stops and Orbit keeps running in place.","dialogue":"I meant to do cardio.","voice":["Orbit picked beginner mode on the treadmill.","One step. Two steps. Looking good.","Then the speed went to rocket mode.","The treadmill stopped. Orbit did not."]},
 {"id":"cart_runaway","location":"supermarket","prop":"cart","action":"cart","title":"The Shopping Cart Escape","hook":"Orbit only needed one item.","setup":"He places it in the cart and turns for a second.","escalation":"The cart rolls away down the aisle. Orbit chases it.","payoff":"The cart stops. Orbit slides past it.","dialogue":"I found the express lane!","voice":["Orbit went shopping for one thing.","He put it in the cart and looked away.","The cart decided to go shopping alone.","Orbit caught up. Eventually."]},
 {"id":"remote_pause","location":"living_room","prop":"remote","action":"remote","title":"The Remote Control Glitch","hook":"Orbit found a remote with one mysterious button.","setup":"He points it at the TV and presses play.","escalation":"Everything freezes except Orbit's blinking eyes.","payoff":"He presses again and his own dramatic pose gets stuck.","dialogue":"I need a better remote.","voice":["Orbit found a remote with one mystery button.","He pressed it. Everything froze.","He pressed it again. Still frozen.","Even his victory pose got stuck."]},
 {"id":"beachball_bounce","location":"beach","prop":"beachball","action":"beachball","title":"The Beach Ball Boomerang","hook":"Orbit served the beach ball like a champion.","setup":"The ball flies away over the sand.","escalation":"A gust sends it looping back from behind.","payoff":"It bounces off his head and lands perfectly in his hands.","dialogue":"I planned that. Obviously.","voice":["Orbit served the beach ball like a pro.","The ball sailed into the sky.","Then the wind sent it right back.","Orbit caught it. His head caught it first."]},
 {"id":"elevator_button","location":"building_lobby","prop":"elevator","action":"elevator","title":"The Elevator Button Marathon","hook":"Orbit pressed the elevator button once.","setup":"The light turns on. He waits politely.","escalation":"The button lights up on every floor and the elevator dings everywhere.","payoff":"The doors open behind him. He has been facing the wrong way.","dialogue":"I was testing the building.","voice":["Orbit pressed the elevator button once.","The light came on. So far, so good.","Then every floor started dinging.","The elevator opened behind him. Classic."]},
 {"id":"balloon_escape","location":"rooftop","prop":"balloon","action":"balloon","title":"The Balloon Took Orbit's Hat","hook":"Orbit tied a balloon to his wrist for safety.","setup":"He poses proudly against the skyline.","escalation":"The balloon lifts his arm, then pulls his whole body onto his toes.","payoff":"The knot slips and the balloon steals his hat instead.","dialogue":"At least it has style.","voice":["Orbit tied a balloon to his wrist.","He thought it would float gently.","It pulled him up onto his toes.","The balloon escaped with his hat."]},
 {"id":"toaster_pop","location":"kitchen","prop":"toaster","action":"toaster","title":"Breakfast Launch Control","hook":"Orbit made toast and waited patiently.","setup":"The toaster starts to rumble like a tiny engine.","escalation":"Two slices launch into the air like rockets.","payoff":"One lands in his hand. The other lands on his head.","dialogue":"Breakfast and a new hairstyle.","voice":["Orbit put two slices of bread in the toaster.","It started rumbling. That seemed normal.","Then breakfast launched into orbit.","One toast landed in his hand. One on his head."]},
 {"id":"office_chair","location":"office","prop":"chair","action":"chair","title":"The Chair That Wouldn't Sit Still","hook":"Orbit bought a smart rolling chair.","setup":"He lines it up and bends his knees to sit.","escalation":"The chair rolls away every single time.","payoff":"Orbit finally sits on the floor and the chair rolls back to him.","dialogue":"Perfect. The floor is ergonomic.","voice":["Orbit bought a smart office chair.","He lined it up. Ready to sit.","The chair rolled away. Again.","Orbit sat on the floor. The chair came back."]},
 {"id":"magnet_mess","location":"workshop","prop":"magnet","action":"magnet","title":"The Super Magnet Mistake","hook":"Orbit found a magnet marked SUPER STRONG.","setup":"He tests it with one tiny screw.","escalation":"Every metal object in the workshop zips toward him.","payoff":"Orbit is covered in tools like a walking toolbox.","dialogue":"I am now a hardware store.","voice":["Orbit found a super strong magnet.","One tiny screw stuck to it.","Then every tool in the room joined in.","Orbit became a walking hardware store."]},
 {"id":"arcade_prize","location":"arcade","prop":"claw","action":"arcade","title":"The Claw Machine Challenge","hook":"Orbit was one coin away from the perfect prize.","setup":"He carefully guides the claw above the toy.","escalation":"The claw grabs his own sneaker lace instead.","payoff":"The machine lifts Orbit just a few inches off the floor.","dialogue":"I won? I think I won.","voice":["Orbit tried the claw machine one last time.","The claw lined up perfectly.","It grabbed something. Not the prize.","Orbit's sneaker was the prize."]},
 {"id":"car_wash","location":"car_wash","prop":"soap","action":"carwash","title":"The Unexpected Car Wash","hook":"Orbit wanted to clean one tiny spot.","setup":"He presses the big green wash button.","escalation":"Foam blasts everywhere and covers the whole scene.","payoff":"The foam clears. Orbit is sparkling clean, holding the tiny sponge.","dialogue":"Good enough. Brand new.","voice":["Orbit wanted to clean one tiny spot.","He pressed the wash button.","A mountain of foam covered everything.","The spot is gone. So is Orbit."]},
]

LOCATIONS = ["park","delivery_room","city_street","office_lobby","gym","supermarket","living_room","beach","building_lobby","rooftop","kitchen","office","workshop","arcade","car_wash"]
OPENERS = [
 "You are not ready for this.","Orbit had exactly one job.","This looked easy. It was not.",
 "A normal day lasted about three seconds.","Orbit was feeling very confident.",
 "This is why Orbit needs a supervisor.","Everything was going perfectly… briefly.",
 "Orbit called this a genius plan."
]
BUTTONS = [
 "Wait for it…","That escalated quickly.","The plan was flawless. The physics were not.",
 "There was just one tiny problem.","And then it got worse.",
 "This was not in the instruction manual.","Physics had entered the chat.",
 "Orbit immediately regretted everything."
]
CLOSERS = [
 "Would you try this?","Orbit is taking the rest of the day off.",
 "Somehow, that counts as a win.","Please do not try this at home.",
 "Follow for Orbit's next disaster.","Orbit gives this plan zero stars.",
 "The lesson? Maybe read the instructions.","And that is how legends take a day off."
]
TITLE_STYLES = [
 "{title}",
 "When {title} Goes Wrong",
 "Orbit's Worst Day: {title}",
 "Wait Until You See: {title}",
 "One Tiny Problem: {title}",
 "Orbit's Big Moment: {title}"
]

def _history():
    STATE.mkdir(exist_ok=True)
    if HISTORY_FILE.exists():
        try: return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception: return {"episode_ids":[],"story_fingerprints":[],"scenario_ids":[],"scenario_cycle":0,"counter":0}
    return {"episode_ids":[],"story_fingerprints":[],"scenario_ids":[],"scenario_cycle":0,"counter":0}

def make_episode(slot_key):
    hist=_history()
    used=set(hist.get("episode_ids",[]))
    used_fp=set(hist.get("story_fingerprints",[]))
    counter=int(hist.get("counter",0))
    # Search through deterministic permutation of the scenario and wording/setting combinations.
    seed=int(hashlib.sha256(slot_key.encode()).hexdigest()[:12],16)
    rng=random.Random(seed+counter)
    used_scenarios=set(hist.get("scenario_ids",[]))
    cycle=int(hist.get("scenario_cycle",0))
    available=[i for i,item in enumerate(SCENARIOS) if item["id"] not in used_scenarios]
    if not available:
        # Start a new scenario cycle only after every central action has appeared.
        available=list(range(len(SCENARIOS)))
        cycle += 1
    order=list(available); rng.shuffle(order)
    total = len(order)*len(OPENERS)*len(BUTTONS)*len(CLOSERS)*len(TITLE_STYLES)*8
    for offset in range(total):
        idx=order[offset%len(order)]
        base=SCENARIOS[idx]
        opener=OPENERS[(counter+offset//len(order))%len(OPENERS)]
        button=BUTTONS[(counter+offset//(len(order)*len(OPENERS)))%len(BUTTONS)]
        closer=CLOSERS[(counter+offset//(len(order)*len(OPENERS)*len(BUTTONS)))%len(CLOSERS)]
        title_style=TITLE_STYLES[(counter+offset//(len(order)*len(OPENERS)*len(BUTTONS)*len(CLOSERS)))%len(TITLE_STYLES)]
        palette=(counter+offset//(len(order)*len(OPENERS)*len(BUTTONS)*len(CLOSERS)*len(TITLE_STYLES)))%8
        story_text=" ".join([opener,base["hook"],base["setup"],button,base["escalation"],base["payoff"],base["dialogue"],closer])
        title=title_style.format(title=base["title"])
        fp=hashlib.sha256((title+"|"+base["id"]+"|"+base["location"]+"|"+str(palette)+"|"+story_text).encode()).hexdigest()
        eid=hashlib.sha256((slot_key+"|"+fp).encode()).hexdigest()[:16]
        if eid in used or fp in used_fp: continue
        ep=dict(base)
        ep.update({"episode_id":eid,"story_fingerprint":fp,"palette":palette,
          "title":(title+" 😂 #Shorts | Slapstick Orbit")[:95],
          "short_title":title[:30],
          "voice_text":" ".join([opener,*base["voice"],button,closer]),
          "captions":[opener,base["hook"],base["setup"],base["escalation"],base["payoff"],base["dialogue"]],
          "description":base["hook"]+" "+base["payoff"]+"\\n\\nOriginal 2D cartoon comedy starring Orbit.\\n#Shorts #2DAnimation #CartoonComedy #SlapstickOrbit",
          "tags":["Shorts","2D animation","cartoon comedy","funny animation","Slapstick Orbit"]})
        ep["history_counter"]=counter+1
        ep["scenario_id"]=base["id"]
        ep["scenario_cycle"]=cycle
        return ep
    raise RuntimeError("No unused episode combination found. Expand SCENARIOS/wording pools.")

def record_episode(ep, video_id=None):
    hist=_history()
    if ep["episode_id"] in hist.get("episode_ids",[]): return
    hist.setdefault("episode_ids",[]).append(ep["episode_id"])
    hist.setdefault("story_fingerprints",[]).append(ep["story_fingerprint"])
    if int(ep.get("scenario_cycle",0)) > int(hist.get("scenario_cycle",0)):
        hist["scenario_ids"]=[]
        hist["scenario_cycle"]=int(ep["scenario_cycle"])
    hist.setdefault("scenario_ids",[]).append(ep.get("scenario_id"))
    hist["counter"]=max(int(hist.get("counter",0)),int(ep.get("history_counter",0)))
    hist["last_episode"]={"id":ep["episode_id"],"title":ep["title"],"video_id":video_id}
    HISTORY_FILE.write_text(json.dumps(hist,indent=2,ensure_ascii=False),encoding="utf-8")
