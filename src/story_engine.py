import hashlib, json, os
from datetime import datetime, timezone

# Original reusable premises; each slot selects a different premise deterministically.
IDEAS = [
    ("The Self-Opening Door", "Orbit discovers a door that opens only when he walks away.", "door"),
    ("The runaway sandwich", "Orbit builds a tiny robot to guard his lunch. The robot declares the lunch its boss.", "sandwich"),
    ("The invisible treadmill", "Orbit tries a futuristic treadmill that keeps moving after he steps off.", "treadmill"),
    ("The dramatic umbrella", "Orbit opens an umbrella indoors and gets carried around by a tiny gust.", "umbrella"),
    ("The overconfident robot", "Orbit asks a robot to make him look cool. The robot puts him in a display pose.", "robot"),
    ("The suspicious button", "Orbit finds a big red button marked DO NOT PRESS and tries every way around it.", "button"),
    ("The world's slowest race", "Orbit challenges a snail, then discovers the finish line is on his own shoe.", "race"),
    ("The pizza delivery", "Orbit's delivery drone brings the pizza to the top of his head and refuses to land.", "pizza"),
    ("The smart chair", "Orbit buys a chair that follows him everywhere except when he wants to sit.", "chair"),
    ("The perfect selfie", "Orbit sets a camera timer, then spends the entire countdown trying to look casual.", "selfie"),
    ("The tiny vacuum", "Orbit's mini vacuum cleaner mistakes his sneakers for two giant dust piles.", "vacuum"),
    ("The magic remote", "Orbit's remote pauses everything except his own panic.", "remote"),
]

def make_episode(slot_key: str):
    digest = hashlib.sha256(slot_key.encode()).hexdigest()
    idx = int(digest[:8], 16) % len(IDEAS)
    title, premise, gag = IDEAS[idx]
    episode_id = digest[:12]
    lines = [
        f"Orbit had one simple plan: {premise}",
        "He took a deep breath. This was going to be easy.",
        "One tiny thing went wrong. Then another. Then absolutely everything.",
        "Orbit stared at the camera and said: I meant to do that.",
    ]
    # Keep titles unique per run while retaining readable titles.
    youtube_title = f"{title} 😂 | Slapstick Orbit #Shorts"
    description = (
        f"{premise}\n\n"
        "An original Slapstick Orbit 3D comedy short. New animated misadventures from Orbit.\n"
        "#Shorts #3DAnimation #Stickman #SlapstickOrbit #AnimationComedy"
    )
    return {
        "episode_id": episode_id,
        "title": youtube_title[:95],
        "premise": premise,
        "gag": gag,
        "voice_text": " ".join(lines),
        "description": description,
        "tags": ["Shorts", "3D animation", "stickman", "cartoon comedy", "Slapstick Orbit"],
    }
