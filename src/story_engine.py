import hashlib

# One recurring original mascot: Orbit. Same orange character in every episode.
IDEAS = [
    {
        "title": "The Perfect Selfie",
        "gag": "banana",
        "lines": [
            "Orbit wanted the perfect selfie.",
            "He found the perfect angle. The perfect light. The perfect smile.",
            "Then he stepped on a banana peel.",
            "At least the camera got the whole thing."
        ],
        "description": "Orbit is chasing the perfect selfie… but the park has other plans."
    },
    {
        "title": "The Selfie That Wouldn't End",
        "gag": "phone",
        "lines": [
            "Orbit set a timer for one perfect selfie.",
            "He posed. He smiled. He waited.",
            "The timer went off… on the wrong phone.",
            "Orbit said, I was photogenic five seconds ago."
        ],
        "description": "One selfie timer. One very confused Orbit."
    },
    {
        "title": "The Bench Betrayal",
        "gag": "bench",
        "lines": [
            "Orbit spotted an empty park bench.",
            "He walked over like a champion.",
            "The bench squeaked and tilted at the worst moment.",
            "Orbit said, That's not what I meant by a moving seat."
        ],
        "description": "Orbit tries to take a relaxing break. The bench disagrees."
    },
    {
        "title": "The Flying Snack",
        "gag": "snack",
        "lines": [
            "Orbit finally got his favourite snack.",
            "He opened the bag very carefully.",
            "A tiny breeze launched the snack into the sky.",
            "Orbit said, Five-second rule… for birds?"
        ],
        "description": "Orbit's snack has plans of its own."
    },
]

def make_episode(slot_key):
    digest = hashlib.sha256(slot_key.encode("utf-8")).hexdigest()
    idea = IDEAS[int(digest[:8], 16) % len(IDEAS)]
    title = idea["title"]
    return {
        "episode_id": digest[:12],
        "title": f"{title} 😂 #Shorts | Slapstick Orbit"[:95],
        "short_title": title[:28],
        "gag": idea["gag"],
        "voice_text": " ".join(idea["lines"]),
        "description": (
            idea["description"] +
            "\\n\\nOriginal 3D cartoon comedy featuring Orbit, the Slapstick Orbit mascot.\\n"
            "#Shorts #3DAnimation #CartoonComedy #SlapstickOrbit"
        ),
        "tags": ["Shorts", "3D animation", "cartoon comedy", "funny animation", "Slapstick Orbit"],
    }
