import hashlib
def make_episode(slot_key):
 h=hashlib.sha256(slot_key.encode()).hexdigest()
 return {"episode_id":h[:12],"title":"The Pizza Drone Disaster 😂 #Shorts | Slapstick Orbit",
 "description":"Orbit orders pizza delivery by drone. The delivery goes hilariously wrong! Original 2D cartoon comedy. #Shorts #CartoonComedy #SlapstickOrbit",
 "tags":["Shorts","2D animation","cartoon comedy","funny animation","Slapstick Orbit"]}
