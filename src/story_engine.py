import hashlib

# Each episode has a visual gag supported by the Blender scene builder.
IDEAS = [
    {
        "title": "The Pizza Drone Disaster",
        "premise": "Orbit orders one pizza, but the delivery drone mistakes his head for the landing pad.",
        "gag": "pizza",
        "lines": [
            "Orbit ordered one pizza. Easy delivery, right?",
            "The drone spotted a perfect landing pad.",
            "Unfortunately, it was Orbit's head.",
            "Orbit said, I meant to order a hat."
        ],
    },
    {
        "title": "The Door That Plays Hard to Get",
        "premise": "Orbit approaches an automatic door that only opens when he walks away.",
        "gag": "door",
        "lines": [
            "Orbit found an automatic door. Finally, convenience.",
            "He walked forward. Nothing happened.",
            "He walked away. The door opened wide.",
            "Orbit said, Great. Now I live outside."
        ],
    },
    {
        "title": "The Button He Shouldn't Press",
        "premise": "Orbit finds a giant red button and tries every possible way not to press it.",
        "gag": "button",
        "lines": [
            "Orbit found a button marked do not press.",
            "He used a stick. The stick pressed it.",
            "He tried to escape. The floor pressed it.",
            "Orbit said, Technically, I didn't."
        ],
    },
    {
        "title": "The Runaway Office Chair",
        "premise": "Orbit's smart chair follows him everywhere except when he tries to sit down.",
        "gag": "chair",
        "lines": [
            "Orbit bought a chair with smart tracking.",
            "It followed him across the room.",
            "The second he tried to sit, it rolled away.",
            "Orbit said, This relationship is over."
        ],
    },
    {
        "title": "The Robot's Helpful Advice",
        "premise": "Orbit asks a robot to make him look cool, and the robot puts him in a ridiculous pose.",
        "gag": "robot",
        "lines": [
            "Orbit asked a robot how to look cool.",
            "The robot scanned him carefully.",
            "Then it froze him in the world's weirdest pose.",
            "Orbit said, Nailed it. Don't move."
        ],
    },
    {
        "title": "The Umbrella Launch",
        "premise": "Orbit opens an umbrella indoors and a tiny gust sends him spinning around.",
        "gag": "umbrella",
        "lines": [
            "Orbit opened an umbrella indoors.",
            "A tiny breeze caught it.",
            "Suddenly, Orbit was the weather forecast.",
            "Orbit said, Mostly cloudy with a chance of regret."
        ],
    },
]

def make_episode(slot_key: str):
    digest = hashlib.sha256(slot_key.encode("utf-8")).hexdigest()
    idea = IDEAS[int(digest[:8], 16) % len(IDEAS)]
    title = idea["title"]
    premise = idea["premise"]
    return {
        "episode_id": digest[:12],
        "title": f"{title} 😂 | Slapstick Orbit #Shorts"[:95],
        "short_title": title[:34],
        "premise": premise,
        "gag": idea["gag"],
        "voice_text": " ".join(idea["lines"]),
        "description": (
            premise + "\n\nAn original Slapstick Orbit 3D cartoon comedy short.\n"
            "#Shorts #3DAnimation #CartoonComedy #SlapstickOrbit"
        ),
        "tags": ["Shorts", "3D animation", "cartoon comedy", "Slapstick Orbit"],
    }
