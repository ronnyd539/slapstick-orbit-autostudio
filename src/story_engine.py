"""History-aware combinatorial story engine for Slapstick Orbit.

Each story remains attached to an authored scene/action so visuals match narration.
It produces a very large finite combination space and rejects used fingerprints.
"""
import hashlib, json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "state"
HISTORY_FILE = STATE / "episode_history.json"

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

# Action-matched alternate story beats. These change the script without changing
# the underlying physical gag, so narration, prop animation and setting stay coherent.
VARIANTS = {
 "selfie_slip": {
  "hook":["Orbit wanted one flawless selfie.","Orbit found the perfect place for a profile picture.","Today was finally the day for Orbit's best photo."],
  "setup":["He checks the camera, fixes his pose and starts the countdown.","He leans into the light and gives the camera a confident grin.","He holds perfectly still while the timer starts blinking."],
  "escalation":["A banana peel slides into frame at the worst possible moment.","His sneaker meets a tiny yellow surprise on the pavement.","The countdown reaches zero just as his foot finds the peel."],
  "payoff":["The selfie is flawless. Orbit is flat on the ground.","The camera captures a perfect smile and a spectacular slip.","The photo gets a million imaginary likes. His balance gets none."],
  "dialogue":["At least the lighting was good.","Nailed the pose. Missed the floor.","Please crop out the pavement."]
 },
 "pizza_drone": {
  "hook":["Orbit ordered dinner from a flying delivery drone.","Orbit trusted a drone with his extra-cheese pizza.","Dinner was arriving by air. What could possibly go wrong?"],
  "setup":["The drone glides in and carefully lowers the warm pizza box.","A tiny delivery drone hovers above him with dinner on board.","Orbit reaches up as the drone lines up its delivery."],
  "escalation":["A sudden wobble sends the pizza box on an unexpected flight.","The drone tilts and the pizza sails straight toward Orbit.","A gust catches the box and turns the delivery into a frisbee."],
  "payoff":["The pizza lands on his head like the world's cheesiest helmet.","Orbit gets dinner delivered directly to his hair.","The pizza sticks on top of his head. Contactless delivery."],
  "dialogue":["Well, at least it arrived hot.","Five stars for delivery. Zero for aim.","I ordered a pizza, not a hat."]
 },
 "umbrella_wind": {
  "hook":["Orbit opened an umbrella under a perfectly clear sky.","Orbit thought an umbrella was a great fashion accessory.","There was not a cloud in sight when Orbit opened his umbrella."],
  "setup":["He checks the forecast and proudly pops it open.","He gives the umbrella a spin and strikes a pose.","He looks up, sees blue sky and relaxes."],
  "escalation":["A surprise gust catches the canopy and spins him around.","The wind turns the umbrella into a spinning propeller.","A blast of air yanks the umbrella in the opposite direction."],
  "payoff":["He stops dizzy, holding the umbrella upside down.","The umbrella survives. Orbit's sense of direction does not.","Orbit is still standing, but now facing yesterday."],
  "dialogue":["Forecast says: me.","I would like to unsubscribe from wind.","That was not in the weather app."]
 },
 "vending_snack": {
  "hook":["Orbit spotted one snack in the vending machine.","Orbit only wanted a tiny afternoon snack.","A vending machine promised the easiest snack ever."],
  "setup":["He taps the selection and watches the snack begin to drop.","He inserts a coin and presses the glowing button.","He leans close as the snack gets stuck above the tray."],
  "escalation":["One gentle tap turns into a full negotiation with the machine.","The machine shakes, but every snack except his falls.","He presses the button again and the machine ignores him."],
  "payoff":["The snack rolls out and stops just beyond his reach.","The machine keeps the snack. Orbit keeps the receipt.","He finally gets the snack, but it is the wrong one."],
  "dialogue":["Worth every penny. Not.","I think the machine is laughing.","Customer service, please."]
 },
 "treadmill_speed": {
  "hook":["Orbit chose beginner mode at the gym.","Orbit promised himself one easy treadmill session.","Today, Orbit was going to become a fitness legend."],
  "setup":["He steps on carefully and gives a confident thumbs-up.","He starts with a tiny jog and checks his reflection.","He presses start and takes one brave step."],
  "escalation":["The speed climbs until his legs become a blur.","The belt accelerates while Orbit tries to look casual.","The treadmill turns a warm-up into a sprint challenge."],
  "payoff":["The belt stops, but Orbit keeps running in place.","He steps off and his legs are still in workout mode.","The machine stops. Orbit needs another minute."],
  "dialogue":["I meant to do cardio.","Please set it to standing.","New personal best. Probably."]
 },
 "cart_runaway": {
  "hook":["Orbit went shopping for exactly one item.","Orbit promised he would be in and out of the supermarket.","The shopping trip started with one very obedient cart."],
  "setup":["He puts his item in the cart and turns around for a second.","He checks the list while holding the cart handle.","He reaches for one shelf item and lets go."],
  "escalation":["The cart rolls away and Orbit sprints after it.","The cart picks up speed down the aisle like it has plans.","A tiny slope sends the cart on its own shopping trip."],
  "payoff":["The cart stops, but Orbit slides right past it.","He catches the cart just as it reaches the checkout.","The cart returns. Orbit does not know how."],
  "dialogue":["I found the express lane!","That cart needs a driving license.","One item. A thousand steps."]
 },
 "remote_pause": {
  "hook":["Orbit found a remote with one mysterious button.","Orbit discovered a remote that did not come with instructions.","The TV remote had one button Orbit had never seen."],
  "setup":["He points it at the screen and presses carefully.","He tests the button while watching the TV.","He gives the remote a confident click."],
  "escalation":["Everything freezes except Orbit's blinking eyes.","The room pauses while Orbit is still mid-celebration.","Even the clock stops, but Orbit keeps moving."],
  "payoff":["He presses again and gets stuck in a dramatic pose.","The TV unfreezes, but Orbit's arms stay frozen.","He finally finds the button that says undo."],
  "dialogue":["I need a better remote.","Is there a return policy?","Pause my embarrassment too."]
 },
 "beachball_bounce": {
  "hook":["Orbit served a beach ball like a champion.","Orbit was ready to dominate the beach-ball championship.","One sunny afternoon, Orbit challenged a beach ball."],
  "setup":["He swings and sends the ball sailing over the sand.","He takes a dramatic run-up and taps the ball skyward.","He lines up the perfect shot beside the waves."],
  "escalation":["A gust sends the ball looping back from behind him.","The ball disappears, then returns like a boomerang.","A bounce off a beach umbrella sends it straight back."],
  "payoff":["It bonks his head and drops neatly into his hands.","Orbit catches it after his head gets the first touch.","The ball lands in his arms. His hair is now beach-shaped."],
  "dialogue":["I planned that. Obviously.","That counts as a two-touch play.","The ball and I have an understanding."]
 },
 "elevator_button": {
  "hook":["Orbit pressed the elevator button exactly once.","Orbit was trying to get upstairs without drama.","The elevator lobby looked peaceful. Then Orbit arrived."],
  "setup":["The button lights up and he waits politely.","He checks the floor number and stands back.","He gives the button one careful tap."],
  "escalation":["Every floor starts dinging as the elevator gets confused.","The lights flash like a very small disco.","The elevator seems to stop at every floor except his."],
  "payoff":["The doors open behind him while he faces the wrong way.","The elevator arrives, but Orbit has walked past it.","He finally gets in after the doors close once."],
  "dialogue":["I was testing the building.","Is this the scenic route?","Going up. Eventually."]
 },
 "balloon_escape": {
  "hook":["Orbit tied a balloon to his wrist for good luck.","Orbit thought one balloon would make a perfect accessory.","A balloon looked harmless until Orbit held the string."],
  "setup":["He poses proudly against the skyline.","He gives the balloon a little wave.","He ties the string carefully and smiles at the camera."],
  "escalation":["The balloon pulls his arm up and lifts him onto his toes.","A gust tugs the string and steals his balance.","The balloon rises, taking his hat along for the ride."],
  "payoff":["The string slips free and the balloon escapes with his hat.","Orbit keeps the string. The balloon keeps the style.","The balloon floats away while Orbit salutes his hat."],
  "dialogue":["At least it has style.","Come back, tiny sky thief!","That hat had a good run."]
 },
 "toaster_pop": {
  "hook":["Orbit put breakfast in the toaster and waited.","Orbit thought toast was the safest meal to make.","Two slices of bread were about to change his morning."],
  "setup":["The toaster starts rumbling like a tiny engine.","He leans closer as the toaster clicks and vibrates.","He checks the timer and waits for the pop."],
  "escalation":["Both slices launch into the air like rockets.","The toast shoots upward with surprising enthusiasm.","One slice flies left and the other heads for Orbit."],
  "payoff":["One slice lands in his hand. The other lands on his head.","Breakfast is served, including a toast hat.","Orbit catches one slice and wears the other."],
  "dialogue":["Breakfast and a new hairstyle.","That is one way to butter up.","I asked for toast, not takeoff."]
 },
 "office_chair": {
  "hook":["Orbit bought a smart rolling office chair.","Orbit was ready to sit down and be productive.","The new office chair looked extremely comfortable."],
  "setup":["He lines it up and bends his knees to sit.","He checks the height and backs up carefully.","He takes aim and lowers himself toward the seat."],
  "escalation":["The chair rolls away every time he gets close.","The wheels move just as he bends his knees.","The chair keeps escaping by exactly one step."],
  "payoff":["Orbit sits on the floor and the chair rolls back to him.","He finally catches the chair, but it is facing backwards.","The chair stops only after Orbit gives up."],
  "dialogue":["The floor is ergonomic.","I will stand for the rest of the meeting.","That chair has commitment issues."]
 },
 "magnet_mess": {
  "hook":["Orbit found a magnet marked SUPER STRONG.","Orbit wanted to test a mysterious workshop magnet.","A tiny magnet promised a very big result."],
  "setup":["He tests it with one tiny screw.","He holds it near a single metal washer.","He gives the magnet a careful tap."],
  "escalation":["Every metal tool in the workshop starts flying toward him.","Screws, wrenches and bolts begin sticking to the magnet.","The workbench rattles as metal objects slide across it."],
  "payoff":["Orbit is covered in tools like a walking toolbox.","He ends up wearing half the workshop.","The magnet works perfectly. A little too perfectly."],
  "dialogue":["I am now a hardware store.","Do I get employee discount?","Next time, read the label."]
 },
 "arcade_prize": {
  "hook":["Orbit was one coin away from the perfect arcade prize.","Orbit had one last try at the claw machine.","The arcade claw machine looked easy. Orbit disagreed."],
  "setup":["He carefully guides the claw above the toy.","He lines up the claw and holds his breath.","He presses the button with championship confidence."],
  "escalation":["The claw grabs his sneaker lace instead of the prize.","The claw closes around something much closer than the toy.","The machine lifts the wrong target: Orbit's shoe."],
  "payoff":["Orbit rises a few inches off the floor by his shoelace.","The prize stays put while Orbit gets a ride.","He wins a free shoe inspection."],
  "dialogue":["I won? I think I won.","Please count that as a prize.","Best arcade ride ever."]
 },
 "car_wash": {
  "hook":["Orbit wanted to clean one tiny spot.","Orbit found the big green car-wash button.","A tiny smudge was about to become a huge project."],
  "setup":["He presses the wash button and holds a tiny sponge.","He steps into the wash bay with one careful wipe.","He points at the spot and prepares for a quick clean."],
  "escalation":["Foam blasts everywhere and covers the whole scene.","The wash jets turn on at full power.","A wall of bubbles swallows Orbit from head to toe."],
  "payoff":["The foam clears and Orbit is sparkling clean.","The spot is gone, along with every other visible detail.","Orbit emerges polished, holding the tiny sponge."],
  "dialogue":["Good enough. Brand new.","I may have over-cleaned.","Five stars for bubbles."]
 }
}

def _history():
    STATE.mkdir(exist_ok=True)
    if HISTORY_FILE.exists():
        try:
            data=json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            data.setdefault("episode_ids",[]); data.setdefault("story_fingerprints",[])
            data.setdefault("scenario_ids",[]); data.setdefault("scenario_cycle",0); data.setdefault("counter",0)
            return data
        except (OSError, ValueError, TypeError):
            raise RuntimeError("Episode history is corrupt. Restore state/episode_history.json before publishing.")
    return {"episode_ids":[],"story_fingerprints":[],"scenario_ids":[],"scenario_cycle":0,"counter":0}

def make_episode(slot_key):
    hist=_history()
    used_ids=set(hist["episode_ids"])
    used_fp=set(hist["story_fingerprints"])
    counter=int(hist["counter"])
    seed=int(hashlib.sha256(slot_key.encode()).hexdigest()[:12],16)
    rng=random.Random(seed+counter)
    used_scenarios=set(hist["scenario_ids"])
    cycle=int(hist["scenario_cycle"])
    available=[i for i,item in enumerate(SCENARIOS) if item["id"] not in used_scenarios]
    if not available:
        available=list(range(len(SCENARIOS)))
        cycle += 1
    rng.shuffle(available)
    for idx in available:
        base=SCENARIOS[idx]
        variants=VARIANTS[base["id"]]
        for attempt in range(10000):
            opener=rng.choice(OPENERS)
            button=rng.choice(BUTTONS)
            closer=rng.choice(CLOSERS)
            title_style=rng.choice(TITLE_STYLES)
            palette=rng.randrange(8)
            hook=rng.choice(variants["hook"])
            setup=rng.choice(variants["setup"])
            escalation=rng.choice(variants["escalation"])
            payoff=rng.choice(variants["payoff"])
            dialogue=rng.choice(variants["dialogue"])
            title=title_style.format(title=base["title"])
            story_text=" ".join([opener,hook,setup,button,escalation,payoff,dialogue,closer])
            fp=hashlib.sha256((base["id"]+"|"+story_text).encode()).hexdigest()
            eid=hashlib.sha256((slot_key+"|"+fp).encode()).hexdigest()[:20]
            if eid in used_ids or fp in used_fp:
                continue
            ep=dict(base)
            ep.update({
                "episode_id":eid,"story_fingerprint":fp,"palette":palette,
                "title":(title+" 😂 #Shorts | Slapstick Orbit")[:95],
                "short_title":title[:30],
                "hook":hook,"setup":setup,"escalation":escalation,
                "payoff":payoff,"dialogue":dialogue,
                "voice_text":" ".join([hook,setup,escalation,payoff,dialogue]),
                "captions":[opener,hook,setup,button,escalation,payoff,dialogue,closer],
                "description":hook+" "+payoff+"\n\nOriginal 2D cartoon comedy starring Orbit.\n#Shorts #2DAnimation #CartoonComedy #SlapstickOrbit",
                "tags":["Shorts","2D animation","cartoon comedy","funny animation","Slapstick Orbit"],
                "history_counter":counter+1,"scenario_id":base["id"],"scenario_cycle":cycle
            })
            return ep
    raise RuntimeError("No unused story combination found. Expand the matching VARIANTS for this scenario.")

def record_episode(ep, video_id=None):
    hist=_history()
    if ep["episode_id"] in hist["episode_ids"]:
        return
    if int(ep.get("scenario_cycle",0)) > int(hist["scenario_cycle"]):
        hist["scenario_ids"]=[]
        hist["scenario_cycle"]=int(ep["scenario_cycle"])
    hist["episode_ids"].append(ep["episode_id"])
    hist["story_fingerprints"].append(ep["story_fingerprint"])
    hist["scenario_ids"].append(ep["scenario_id"])
    hist["counter"]=max(int(hist["counter"]),int(ep["history_counter"]))
    hist["last_episode"]={"id":ep["episode_id"],"title":ep["title"],"video_id":video_id}
    tmp=HISTORY_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(hist,indent=2,ensure_ascii=False),encoding="utf-8")
    tmp.replace(HISTORY_FILE)
