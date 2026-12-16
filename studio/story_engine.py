"""Large combinatorial original-story engine for Slapstick Orbit.

The generator creates distinct short scripts from curated, scene-compatible story
beats. It is deterministic per slot key, supports deduplication, and requires no
paid AI API. It is a large finite combination space, not literally infinite.
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

HOOKS = [
    "Orbit had one tiny plan.",
    "Today, Orbit felt unstoppable.",
    "Orbit spotted an easy shortcut.",
    "This looked like a brilliant idea.",
    "Orbit promised no chaos today.",
    "One tiny problem changed everything.",
    "Orbit was ready to look cool.",
    "He had practiced absolutely nothing.",
    "Orbit ignored the obvious warning.",
    "It was supposed to be simple.",
    "Orbit felt lucky for once.",
    "The plan was almost perfect.",
    "Orbit wanted one peaceful moment.",
    "A little surprise was waiting.",
    "Orbit saw a golden opportunity.",
    "Confidence was high. Common sense, missing.",
    "Orbit said, 'Watch this!'",
    "Nothing could possibly go wrong.",
]

LOCATIONS = [
    "the sunny city park", "the fountain-side walkway", "the flower garden path",
    "the neighborhood playground", "the park café patio", "the riverside promenade",
    "the botanical garden entrance", "the quiet bench area",
]

LIGHTING = ["bright noon", "warm golden hour", "soft morning", "cool spring shade", "sunset glow"]

MOODS = [
    "overconfident", "curious", "dramatic", "sleepy but ambitious",
    "way too excited", "proud of himself", "easily distracted", "determined",
]

TITLE_FORMS = [
    "Orbit vs. {prop}", "The {prop} Disaster", "This Was NOT the Plan: {prop}",
    "One Tiny Mistake… {prop}", "Orbit's Worst Idea: {prop}",
    "The Day {prop} Went WRONG", "A Perfect Plan? Think Again: {prop}",
    "Orbit's Most Unlucky Moment: {prop}",
]

CAPTION_HOOKS = [
    "ORBIT HAS A PLAN…", "TODAY IS THE DAY!", "WATCH THIS…",
    "THIS LOOKS EASY!", "HE'S FEELING CONFIDENT!",
]
CAPTION_MIDS = [
    "JUST ONE LITTLE THING…", "WAIT… WHAT?!", "THAT ESCALATED!",
    "UH-OH…", "THIS CAN'T BE GOOD!",
]
CAPTION_CHAOS = [
    "FULL CHAOS!", "OH, NO!", "BRACE YOURSELF!",
    "TOO LATE!", "NOT THE PLAN!",
]
CAPTION_ENDS = [
    "NAILED IT?!", "WORTH IT.", "ORBIT, NO!", "PROBLEM SOLVED…?", "TRY AGAIN?",
]

# Every gag has compatible props already implemented by the renderer.
# Multiple setups/actions/twists/punchlines multiply story variety while keeping
# the visuals coherent with the selected gag.
GAGS = [
    {
        "kind": "pizza", "prop": "pizza delivery drone", "object": "a pizza delivery drone",
        "setups": [
            "a drone carrying a fresh pizza box", "a delivery drone hovering over the path",
            "a buzzing pizza drone with a very suspicious landing light",
            "a tiny drone carrying a box almost bigger than itself",
        ],
        "actions": [
            "the drone mistakes Orbit's head for the official landing pad",
            "the drone follows Orbit every time he tries to dodge it",
            "the drone lowers the pizza, changes its mind, and chases him",
            "the drone makes a perfect landing on the worst possible target",
            "the pizza box swings like a pendulum while Orbit tries to catch it",
        ],
        "twists": [
            "the delivery scanner proudly announces: destination found",
            "the drone's little camera flashes at exactly the wrong moment",
            "the pizza box lands neatly while Orbit is still spinning",
            "the drone returns for a signature just as Orbit loses his balance",
        ],
        "punches": [
            "Orbit blinked. At least the delivery was on top.",
            "Orbit sighed. Five stars for delivery, zero for dignity.",
            "Orbit said, 'I ordered dinner, not a new hairstyle.'",
            "Orbit nodded. 'Contactless delivery. Extremely contactless.'",
            "Orbit whispered, 'Please tell me that counts as a helmet.'",
        ],
        "sfx": [[2.0,"drone"],[5.1,"whoosh"],[8.9,"slip"],[11.6,"impact"],[14.4,"sparkle"]],
    },
    {
        "kind": "selfie", "prop": "perfect selfie", "object": "his phone camera",
        "setups": [
            "his phone's ten-second camera timer", "a phone camera with portrait mode",
            "a selfie angle that looked absolutely perfect", "a tiny phone tripod on the path",
        ],
        "actions": [
            "the timer flashes just as a banana peel sends Orbit into a ridiculous pose",
            "Orbit keeps changing poses while the timer keeps resetting",
            "the phone slides away just as Orbit finds his good side",
            "the camera captures every expression except the one he practiced",
            "Orbit lunges for the phone and accidentally creates an action shot",
        ],
        "twists": [
            "the phone takes the picture during the biggest wobble",
            "the timer finishes while Orbit is upside down",
            "the preview shows a perfect photo of the empty bench",
            "the camera's face detection locks onto the banana peel",
        ],
        "punches": [
            "Orbit checked the photo. Somehow, it was his best angle.",
            "Orbit said, 'That's not a selfie. That's a documentary.'",
            "Orbit smiled. 'At least the phone understood the assignment.'",
            "Orbit whispered, 'Post it. Nobody needs context.'",
            "Orbit declared, 'Ten out of ten. No retakes.'",
        ],
        "sfx": [[1.3,"camera"],[4.5,"tick"],[8.2,"slip"],[10.8,"impact"],[14.7,"camera"]],
    },
    {
        "kind": "banana", "prop": "banana peel", "object": "a suspicious banana peel",
        "setups": [
            "a bright yellow banana peel on the path", "a banana peel near the bench",
            "one tiny yellow obstacle", "a banana peel that looked harmless",
        ],
        "actions": [
            "one tiny step becomes an accidental three-spin dance routine",
            "Orbit tries to step over it and performs an unexpected split",
            "the peel slides under his sneaker at exactly the wrong moment",
            "Orbit dodges left, right, and somehow returns to the same spot",
            "his feet start moving faster than his plan can keep up",
        ],
        "twists": [
            "Orbit lands in a perfect pose that looks completely intentional",
            "the peel spins away like it has somewhere important to be",
            "a dramatic pause makes the tiniest slip feel like an action movie",
            "Orbit's final spin points him directly at the camera",
        ],
        "punches": [
            "Orbit bowed. The banana peel got a standing ovation.",
            "Orbit said, 'I meant to invent the slippery shuffle.'",
            "Orbit nodded. 'That was choreography. Obviously.'",
            "Orbit whispered, 'Nobody saw that. Right?'",
            "Orbit called it modern dance and walked away proudly.",
        ],
        "sfx": [[3.0,"slip"],[6.0,"whoosh"],[9.2,"boing"],[12.0,"impact"],[14.4,"sparkle"]],
    },
    {
        "kind": "snack", "prop": "runaway snack", "object": "his favourite snack",
        "setups": [
            "a snack bag he had been saving all morning", "the last cookie in the park",
            "a bag of crunchy treats", "one very tempting snack",
        ],
        "actions": [
            "a little gust sends the snack flying like a championship trophy",
            "the bag pops open and the snacks scatter in every direction",
            "Orbit reaches for one treat while the rest escape",
            "the snack bounces away each time Orbit gets close",
            "a tiny bird-shaped shadow sends Orbit into a full rescue mission",
        ],
        "twists": [
            "the last snack lands safely inside his pocket",
            "the bag lands on his head like a tiny hat",
            "Orbit catches the empty bag and celebrates too early",
            "the snack bounces right past his open hand",
        ],
        "punches": [
            "Orbit sighed. The birds had better delivery service.",
            "Orbit said, 'I wanted a snack, not a fitness test.'",
            "Orbit saluted the escaping cookie. 'Fly free.'",
            "Orbit looked at the camera. 'That was my lunch.'",
            "Orbit declared the chase a very active picnic.",
        ],
        "sfx": [[2.4,"pop"],[5.4,"wind"],[9.1,"whoosh"],[12.3,"boing"]],
    },
    {
        "kind": "umbrella", "prop": "inside-out umbrella", "object": "a brand-new umbrella",
        "setups": [
            "a bright umbrella on a cloudless day", "an umbrella with a suspiciously loose handle",
            "a tiny umbrella that looked easy to control", "a folded umbrella beside the path",
        ],
        "actions": [
            "a gentle breeze turns it into a tiny parachute and pulls Orbit sideways",
            "the umbrella flips inside out and spins him around",
            "the handle catches the breeze like a sail",
            "Orbit tries to close it, but it opens with even more confidence",
            "a small gust turns a calm walk into a wild ride",
        ],
        "twists": [
            "the umbrella lands perfectly while Orbit keeps spinning",
            "it closes just as the wind stops",
            "Orbit ends up holding the handle like a trophy",
            "the umbrella turns him toward the camera for a dramatic pose",
        ],
        "punches": [
            "Orbit announced, 'I meant to test the wind.'",
            "Orbit said, 'Forecast: one hundred percent regret.'",
            "Orbit looked up. 'At least it isn't raining.'",
            "Orbit called it a portable flight lesson.",
            "Orbit whispered, 'Next time, I'm bringing a paper hat.'",
        ],
        "sfx": [[2.8,"wind"],[6.2,"whoosh"],[10.2,"boing"],[13.6,"impact"]],
    },
    {
        "kind": "remote", "prop": "mysterious remote", "object": "a strange red remote",
        "setups": [
            "a red remote with one giant button", "a remote covered in mystery symbols",
            "a tiny remote that hummed softly", "a remote with a label that said DO NOT PRESS",
        ],
        "actions": [
            "the remote moves everything except the thing Orbit is trying to control",
            "every button makes the park's sprinklers react",
            "the remote changes the wrong thing at the worst moment",
            "Orbit presses pause and freezes in the middle of a jump",
            "the remote keeps switching modes while Orbit panics",
        ],
        "twists": [
            "the last button activates a tiny disco light",
            "the remote pauses the camera but not Orbit",
            "Orbit discovers the button only controls the bench",
            "the remote beeps proudly and does absolutely nothing",
        ],
        "punches": [
            "Orbit pressed the last button. It ordered more problems.",
            "Orbit said, 'Warranty? Hello? Anybody?'",
            "Orbit nodded. 'Exactly as confusing as expected.'",
            "Orbit put it down. The remote beeped in victory.",
            "Orbit whispered, 'I'm switching to manual everything.'",
        ],
        "sfx": [[2.1,"pop"],[5.2,"zap"],[9.4,"whoosh"],[13.2,"impact"]],
    },
    {
        "kind": "chair", "prop": "runaway park bench", "object": "an empty park bench",
        "setups": [
            "a beautiful empty bench", "a bench with suspiciously shiny wheels",
            "a cozy seat beside the flower beds", "the perfect place for a quick rest",
        ],
        "actions": [
            "the bench rolls away at the exact moment Orbit tries to sit",
            "the bench slides one inch every time Orbit gets close",
            "Orbit lines up the perfect sit and misses by a mile",
            "the seat tilts just as he relaxes",
            "the bench rolls away like it has somewhere else to be",
        ],
        "twists": [
            "Orbit lands standing perfectly still and pretends it was planned",
            "the bench returns when Orbit finally gives up",
            "the seat stops moving the instant he looks away",
            "Orbit ends up giving the bench a polite little bow",
        ],
        "punches": [
            "Orbit said, 'Great. A standing appointment.'",
            "Orbit sighed. 'This bench has commitment issues.'",
            "Orbit looked at the camera. 'I'll just stand here.'",
            "Orbit called it an advanced mobility feature.",
            "Orbit announced, 'Five stars for cardio.'",
        ],
        "sfx": [[2.5,"creak"],[6.0,"roll"],[9.5,"slip"],[13.1,"impact"]],
    },
    {
        "kind": "balloon", "prop": "runaway balloon", "object": "a bright balloon",
        "setups": [
            "a shiny balloon tied to a tiny ribbon", "a balloon that floated just out of reach",
            "a bright balloon bobbing beside the path", "a balloon with a very loose knot",
        ],
        "actions": [
            "the balloon tugs Orbit into an accidental dance across the path",
            "the ribbon wraps around his glove and starts pulling",
            "Orbit jumps for the string and gets gently spun around",
            "the balloon escapes every grab by a few inches",
            "Orbit tries to look casual while being pulled sideways",
        ],
        "twists": [
            "the balloon loops back and taps him on the head",
            "the string slips free just as he celebrates",
            "Orbit lands in a perfect bow beneath the balloon",
            "the balloon floats back down like nothing happened",
        ],
        "punches": [
            "Orbit gave the flight five stars and the landing zero.",
            "Orbit said, 'I was not emotionally prepared for helium.'",
            "Orbit waved goodbye. The balloon waved back. Probably.",
            "Orbit decided to walk instead of float.",
            "Orbit called it a very light workout.",
        ],
        "sfx": [[2.2,"pop"],[5.0,"wind"],[8.7,"whoosh"],[12.5,"boing"]],
    },
    {
        "kind": "skate", "prop": "tiny skateboard", "object": "a tiny skateboard",
        "setups": [
            "a little skateboard on the path", "a board that looked easy to ride",
            "a tiny skateboard with very fast wheels", "a shiny board beside the bench",
        ],
        "actions": [
            "the board rolls away before Orbit can put one foot on it",
            "Orbit steps on and the board shoots forward",
            "he tries to balance while the board wiggles wildly",
            "the board rolls in a circle and returns behind him",
            "Orbit chases the board as if it were a runaway pet",
        ],
        "twists": [
            "the board stops perfectly beside his sneaker",
            "Orbit lands in a pose that looks like a professional trick",
            "the board rolls away while Orbit stands proudly",
            "the wheels stop just as he says 'easy'",
        ],
        "punches": [
            "Orbit called it a successful demonstration of gravity.",
            "Orbit said, 'That was the warm-up. Obviously.'",
            "Orbit nodded. 'The board needs more practice.'",
            "Orbit declared victory over the stationary ground.",
            "Orbit whispered, 'I'm taking the stairs next time.'",
        ],
        "sfx": [[2.7,"roll"],[5.9,"whoosh"],[9.6,"slip"],[13.8,"impact"]],
    },
    {
        "kind": "dogtoy", "prop": "squeaky toy", "object": "a squeaky toy",
        "setups": [
            "a tiny squeaky toy near the bench", "a bright toy shaped like a bone",
            "a toy that made a suspicious little noise", "a soft toy with one giant squeaker",
        ],
        "actions": [
            "one squeak startles Orbit into the most dramatic jump in park history",
            "the toy squeaks every time Orbit tries to look cool",
            "Orbit squeezes it once and jumps twice",
            "the toy rolls toward him with a tiny squeak",
            "a surprise squeak interrupts his victory pose",
        ],
        "twists": [
            "the toy squeaks one last time after Orbit walks away",
            "Orbit's sneaker makes the exact same sound",
            "the toy lands softly in his hands like a prize",
            "the final squeak makes him strike a superhero pose",
        ],
        "punches": [
            "Orbit whispered, 'That toy knows too much.'",
            "Orbit said, 'I'm filing a noise complaint.'",
            "Orbit nodded. 'Clearly, the toy won.'",
            "Orbit called it an unexpected sound check.",
            "Orbit tiptoed away. The toy squeaked again.",
        ],
        "sfx": [[2.9,"squeak"],[6.0,"boing"],[10.0,"whoosh"],[13.5,"impact"]],
    },
    {
        "kind": "hat", "prop": "windblown hat", "object": "a fancy floppy hat",
        "setups": [
            "a fancy hat on the bench", "a floppy hat caught in a tiny breeze",
            "a new hat that looked perfect for photos", "a hat with an oversized brim",
        ],
        "actions": [
            "the wind keeps dropping the hat over Orbit's eyes at the worst moments",
            "the hat lifts off just as Orbit poses",
            "he catches the hat, only for it to fly off again",
            "the brim covers his eyes while he tries to look cool",
            "the hat circles him like a tiny flying saucer",
        ],
        "twists": [
            "the hat lands perfectly on his head backwards",
            "Orbit catches it without looking and celebrates",
            "the hat settles on the bench like it owns the place",
            "a final gust turns the brim into a silly mask",
        ],
        "punches": [
            "Orbit said, 'Fashion is a dangerous sport.'",
            "Orbit nodded. 'The hat has more energy than I do.'",
            "Orbit declared the wind officially uninvited.",
            "Orbit whispered, 'At least it matches my shoes.'",
            "Orbit gave the hat a tiny round of applause.",
        ],
        "sfx": [[2.2,"wind"],[5.8,"whoosh"],[9.6,"pop"],[13.9,"impact"]],
    },
    {
        "kind": "cone", "prop": "traffic cone", "object": "an orange traffic cone",
        "setups": [
            "a traffic cone placed in the middle of the path", "a little orange cone beside the flowers",
            "a cone that looked easy to step around", "a cone with a very official warning stripe",
        ],
        "actions": [
            "Orbit tries to dodge it and gets tangled in a zigzag of tiny steps",
            "he steps around it and somehow circles back",
            "the cone rolls just enough to block his next step",
            "he tries a dramatic leap and lands beside it",
            "Orbit treats the cone like a final boss",
        ],
        "twists": [
            "the cone stays perfectly still while Orbit spins around it",
            "he finally steps past it and celebrates too soon",
            "the cone tips over after he has already walked away",
            "Orbit bows to the cone like it deserves a medal",
        ],
        "punches": [
            "Orbit announced, 'Obstacle defeated. Eventually.'",
            "Orbit said, 'That cone was clearly moving.'",
            "Orbit declared the path a level-two challenge.",
            "Orbit looked at the camera. 'No witnesses.'",
            "Orbit walked away in slow motion. Very slowly.",
        ],
        "sfx": [[2.4,"tick"],[5.7,"whoosh"],[9.7,"boing"],[13.8,"impact"]],
    },
]

def _choose(seq, digest, label):
    # Independent deterministic choice per field avoids correlated low-bit selections.
    value = int(hashlib.sha256((digest + "|" + label).encode("utf-8")).hexdigest()[:16], 16)
    return seq[value % len(seq)]


def theoretical_story_combinations():
    caption_choices = len(CAPTION_HOOKS) * (len(CAPTION_MIDS) ** 2) * len(CAPTION_CHAOS) * len(CAPTION_ENDS)
    shared = len(HOOKS) * len(LOCATIONS) * len(MOODS) * len(TITLE_FORMS) * caption_choices
    return shared * sum(
        len(g["setups"]) * len(g["actions"]) * len(g["twists"]) * len(g["punches"])
        for g in GAGS
    )

def make_episode(slot_key: str):
    digest = hashlib.sha256(slot_key.encode("utf-8")).hexdigest()
    n = int(digest[:16], 16)
    hook = _choose(HOOKS, digest, "hook")
    gag = _choose(GAGS, digest, "gag")
    location = _choose(LOCATIONS, digest, "location")
    mood = _choose(MOODS, digest, "mood")
    setup = _choose(gag["setups"], digest, "setup")
    action = _choose(gag["actions"], digest, "action")
    twist = _choose(gag["twists"], digest, "twist")
    punch = _choose(gag["punches"], digest, "punchline")
    title_form = _choose(TITLE_FORMS, digest, "title")
    title = title_form.format(prop=gag["prop"].title())
    # Five narrative beats: distinct setup, action, escalation, reversal, punchline.
    lines = [
        hook,
        f"At {location}, Orbit spotted {setup}.",
        action[:1].upper() + action[1:] + ".",
        twist[:1].upper() + twist[1:] + ". " + punch,
    ]
    sig_text = "|".join([hook, gag["kind"], location, mood, setup, action, twist, punch, title])
    story_signature = hashlib.sha256(sig_text.encode("utf-8")).hexdigest()[:20]
    captions = [
        [0.0, 3.0, _choose(CAPTION_HOOKS, digest, "caption_hook")],
        [3.0, 6.4, _choose(CAPTION_MIDS, digest, "caption_mid_1")],
        [6.4, 10.7, _choose(CAPTION_MIDS, digest, "caption_mid_2")],
        [10.7, 14.8, _choose(CAPTION_CHAOS, digest, "caption_chaos")],
        [14.8, 18.0, _choose(CAPTION_ENDS, digest, "caption_end")],
    ]
    # This is a combinatorial template engine, not an AI model. The exact theoretical
    # cross-product is available from theoretical_story_combinations(); actual story
    # quality still depends on reviewing/expanding authored beats.
    return {
        "episode_id": digest[:16], "seed": n,
        "story_signature": story_signature,
        "title": f"{title} 😂 | Slapstick Orbit #Shorts"[:95],
        "short_title": title[:32], "description": (
            f"{hook} In {location}, Orbit was feeling {mood}. {action.capitalize()}. "
            f"{twist} {punch}\n\n"
            "An original Slapstick Orbit illustrated cartoon comedy episode starring Orbit.\n"
            "#Shorts #CartoonComedy #FunnyAnimation #SlapstickOrbit"
        ),
        "tags": ["Shorts", "cartoon comedy", "funny animation", "Slapstick Orbit", "animated comedy"],
        "voice_text": " ".join(lines), "voice_lines": lines,
        "captions": captions, "location": location, "mood": mood,
        "lighting": _choose(LIGHTING, digest, "lighting"),
        "gag": gag["kind"], "prop_name": gag["prop"],
        "sound_cues": gag["sfx"],
    }

if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    if count < 1 or count > 10000:
        raise SystemExit("count must be between 1 and 10000")
    rows = []
    seen = set()
    for i in range(count):
        episode = None
        for attempt in range(500):
            ep = make_episode(f"script-bank-{i}-variation-{attempt}-{hashlib.sha256(str(i).encode()).hexdigest()}")
            if ep["story_signature"] not in seen:
                episode = ep
                break
        if episode is None:
            raise RuntimeError(f"Could not find a unique script for batch item {i}")
        seen.add(episode["story_signature"])
        rows.append(episode)
    payload = "\n".join(json.dumps(x, ensure_ascii=False) for x in rows) + "\n"
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
