"""History-aware combinatorial story engine for Slapstick Orbit.

Each story remains attached to an authored scene/action so visuals match narration.
It produces a very large finite combination space and rejects used fingerprints.
"""
import hashlib, json, random, re, os
from datetime import datetime, timezone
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
{'id': 'skateboard_wobble', 'location': 'skatepark', 'prop': 'skateboard', 'action': 'skateboard', 'title': 'The Skateboard Confidence Test', 'hook': 'Orbit decided he was ready for one smooth skateboard trick.', 'setup': 'He places one sneaker on the board and takes a careful push.', 'escalation': 'The board rolls faster than expected toward a small ramp.', 'payoff': 'Orbit lands safely, but the skateboard rolls away without him.', 'dialogue': 'I meant to do that.', 'voice': ['Orbit decided he was ready for one smooth skateboard trick.', 'He places one sneaker on the board and takes a careful push.', 'The board rolls faster than expected toward a small ramp.', 'Orbit lands safely, but the skateboard rolls away without him.', 'I meant to do that.']},
{'id': 'robot_vacuum', 'location': 'living_room', 'prop': 'robot_vacuum', 'action': 'vacuum', 'title': 'The Robot Vacuum Chase', 'hook': 'Orbit thought the robot vacuum was his new cleaning assistant.', 'setup': 'He steps over it and goes back to relaxing.', 'escalation': 'The vacuum catches his loose shoelace and starts following him.', 'payoff': 'Orbit jumps onto the sofa while the vacuum proudly cleans one sneaker.', 'dialogue': 'At least one of us is productive.', 'voice': ['Orbit thought the robot vacuum was his new cleaning assistant.', 'He steps over it and goes back to relaxing.', 'The vacuum catches his loose shoelace and starts following him.', 'Orbit jumps onto the sofa while the vacuum proudly cleans one sneaker.', 'At least one of us is productive.']},
{'id': 'museum_lasers', 'location': 'museum', 'prop': 'laser_grid', 'action': 'laser', 'title': 'The Museum Laser Maze', 'hook': 'Orbit promised not to touch anything in the museum.', 'setup': 'He carefully tiptoes toward one tiny display button.', 'escalation': 'A row of security lasers lights up around his sneakers.', 'payoff': 'Orbit escapes the maze, only to trigger the motion sensor with a sneeze.', 'dialogue': 'I was looking, not touching!', 'voice': ['Orbit promised not to touch anything in the museum.', 'He carefully tiptoes toward one tiny display button.', 'A row of security lasers lights up around his sneakers.', 'Orbit escapes the maze, only to trigger the motion sensor with a sneeze.', 'I was looking, not touching!']},
{'id': 'photocopier', 'location': 'office', 'prop': 'copier', 'action': 'copier', 'title': 'The Photocopier Surprise', 'hook': 'Orbit needed one quick copy of a single page.', 'setup': 'He places the paper on the glass and presses start.', 'escalation': "The copier starts printing page after page with Orbit's surprised face.", 'payoff': 'The printer stops, leaving Orbit holding a stack taller than his head.', 'dialogue': 'I only asked for one!', 'voice': ['Orbit needed one quick copy of a single page.', 'He places the paper on the glass and presses start.', "The copier starts printing page after page with Orbit's surprised face.", 'The printer stops, leaving Orbit holding a stack taller than his head.', 'I only asked for one!']},
{'id': 'snowball_roll', 'location': 'snowpark', 'prop': 'snowball', 'action': 'snowball', 'title': 'The Snowball That Got Away', 'hook': "Orbit wanted to build the world's tiniest snowman.", 'setup': 'He rolls one little snowball across the fresh snow.', 'escalation': 'The snowball picks up speed and grows into a giant rolling ball.', 'payoff': 'Orbit ducks at the last second and pops out wearing a snowman nose.', 'dialogue': 'That got out of hand.', 'voice': ["Orbit wanted to build the world's tiniest snowman.", 'He rolls one little snowball across the fresh snow.', 'The snowball picks up speed and grows into a giant rolling ball.', 'Orbit ducks at the last second and pops out wearing a snowman nose.', 'That got out of hand.']},
{'id': 'coffee_machine', 'location': 'cafe', 'prop': 'coffee_machine', 'action': 'coffee', 'title': 'The Coffee Machine Volcano', 'hook': 'Orbit asked the cafe machine for one tiny espresso.', 'setup': 'He places a cup beneath the spout and presses the smallest button.', 'escalation': 'The milk frother erupts and sends foam across the counter.', 'payoff': 'Orbit emerges with a perfect foam mustache and an empty cup.', 'dialogue': 'I said a little foam!', 'voice': ['Orbit asked the cafe machine for one tiny espresso.', 'He places a cup beneath the spout and presses the smallest button.', 'The milk frother erupts and sends foam across the counter.', 'Orbit emerges with a perfect foam mustache and an empty cup.', 'I said a little foam!']}
,
{'id': 'automatic_door', 'location': 'mall', 'prop': 'sliding_door', 'action': 'door', 'title': 'The Automatic Door Confusion', 'hook': 'Orbit walked toward a perfectly ordinary automatic door.', 'setup': 'He slows down, waves politely, and waits for the doors to open.', 'escalation': 'The sensor keeps opening one side and closing the other whenever he moves.', 'payoff': 'Orbit finally gets through, then the doors open for an empty shopping bag.', 'dialogue': 'I think it likes the bag more.'},
{'id': 'laundry_pop', 'location': 'laundry_room', 'prop': 'washing_machine', 'action': 'laundry', 'title': 'The Washing Machine Sock Storm', 'hook': 'Orbit put one pair of socks into the washing machine.', 'setup': 'He presses the start button and waits for a quiet cycle.', 'escalation': 'The washer shakes, spins, and launches socks through the open door.', 'payoff': 'Orbit catches one sock and discovers it is wearing his tiny cap.', 'dialogue': 'At least the laundry has style.'},
{'id': 'sprinkler_spin', 'location': 'garden', 'prop': 'sprinkler', 'action': 'sprinkler', 'title': 'The Sprinkler Surprise', 'hook': 'Orbit stepped into the garden to water one tiny flower.', 'setup': 'He turns the hose nozzle a little and checks the flower bed.', 'escalation': 'The rotating sprinkler switches on and follows him in perfect circles.', 'payoff': 'Orbit escapes the spray, but the flower gets a tiny drink from his shoe.', 'dialogue': 'Gardening is a team sport.'},
{'id': 'self_checkout', 'location': 'supermarket', 'prop': 'self_checkout', 'action': 'checkout', 'title': 'The Self Checkout Argument', 'hook': 'Orbit tried to scan one very simple grocery item.', 'setup': 'He scans it once, places it in the bag, and smiles at the screen.', 'escalation': 'The checkout keeps announcing an unexpected item in the bagging area.', 'payoff': 'Orbit removes everything, and the machine finally approves the empty bag.', 'dialogue': 'Great. I bought absolutely nothing.'},
{'id': 'kite_escape', 'location': 'park', 'prop': 'kite', 'action': 'kite', 'title': 'The Kite That Took Control', 'hook': 'Orbit thought flying a kite would be a relaxing afternoon.', 'setup': 'He holds the string carefully and lets the kite catch a gentle breeze.', 'escalation': 'A strong gust pulls the string tight and drags Orbit across the grass.', 'payoff': 'The kite lands safely in a tree while Orbit is holding the empty spool.', 'dialogue': 'The kite had a better flight than me.'},
{'id': 'popcorn_burst', 'location': 'cinema_lobby', 'prop': 'popcorn_machine', 'action': 'popcorn', 'title': 'The Popcorn Machine Explosion', 'hook': 'Orbit ordered one small popcorn before the movie.', 'setup': 'He holds out a tiny bucket and presses the popcorn machine button.', 'escalation': 'The machine keeps popping until popcorn bounces across the whole lobby.', 'payoff': 'Orbit catches one last kernel and finds the bucket is still empty.', 'dialogue': 'That was the preview.'}
]

LOCATIONS = ["park","delivery_room","city_street","office_lobby","gym","supermarket","living_room","beach","building_lobby","rooftop","kitchen","office","workshop","arcade","car_wash","skatepark","museum","snowpark","cafe","mall","laundry_room","garden","cinema_lobby"]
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
VARIANTS = {'selfie_slip': {'hook': ['Orbit wanted one flawless selfie.',
                          'Orbit found the perfect place for a profile picture.',
                          "Today was finally the day for Orbit's best photo.",
                          'Orbit spotted a sunny corner and declared it selfie territory.',
                          'Orbit decided this park needed one perfect photo.'],
                 'setup': ['He checks the camera, fixes his pose and starts the countdown.',
                           'He leans into the light and gives the camera a confident grin.',
                           'He holds perfectly still while the timer starts blinking.',
                           'He raises his phone, finds his good side and starts the timer.',
                           'He checks the frame twice, then gives the camera a champion smile.'],
                 'escalation': ['A banana peel slides into frame at the worst possible moment.',
                                'His sneaker meets a tiny yellow surprise on the pavement.',
                                'The countdown reaches zero just as his foot finds the peel.',
                                'A banana peel glides into his path like it planned the whole thing.',
                                'His back foot lands on the peel just as the camera flashes.'],
                 'payoff': ['The selfie is flawless. Orbit is flat on the ground.',
                            'The camera captures a perfect smile and a spectacular slip.',
                            'The photo gets a million imaginary likes. His balance gets none.',
                            'The phone captures the exact moment his feet leave the ground.',
                            "The best selfie of the day is a close-up of Orbit's surprise."],
                 'dialogue': ['At least the lighting was good.',
                              'Nailed the pose. Missed the floor.',
                              'Please crop out the pavement.',
                              'At least the phone survived.',
                              'That is going straight to my blooper reel.']},
 'pizza_drone': {'hook': ['Orbit ordered dinner from a flying delivery drone.',
                          'Orbit trusted a drone with his extra-cheese pizza.',
                          'Dinner was arriving by air. What could possibly go wrong?',
                          'Orbit chose express pizza delivery: straight from the sky.',
                          'A tiny drone promised Orbit a no-contact pizza delivery.'],
                 'setup': ['The drone glides in and carefully lowers the warm pizza box.',
                           'A tiny delivery drone hovers above him with dinner on board.',
                           'Orbit reaches up as the drone lines up its delivery.',
                           'The drone hovers overhead and lowers its little delivery box.',
                           'Orbit steps onto the landing mark and reaches for dinner.'],
                 'escalation': ['A sudden wobble sends the pizza box on an unexpected flight.',
                                'The drone tilts and the pizza sails straight toward Orbit.',
                                'A gust catches the box and turns the delivery into a frisbee.',
                                'The rotor wash flips the box lid and sends the pizza sailing.',
                                'The drone corrects its position a little too aggressively.'],
                 'payoff': ["The pizza lands on his head like the world's cheesiest helmet.",
                            'Orbit gets dinner delivered directly to his hair.',
                            'The pizza sticks on top of his head. Contactless delivery.',
                            'A warm pizza box settles on Orbit like a giant dinner cap.',
                            "The pizza arrives safely. Orbit's hairstyle does not."],
                 'dialogue': ['Well, at least it arrived hot.',
                              'Five stars for delivery. Zero for aim.',
                              'I ordered a pizza, not a hat.',
                              'I should have ordered pickup.',
                              'That is what I call a topping delivery.']},
 'umbrella_wind': {'hook': ['Orbit opened an umbrella under a perfectly clear sky.',
                            'Orbit thought an umbrella was a great fashion accessory.',
                            'There was not a cloud in sight when Orbit opened his umbrella.',
                            'Orbit packed an umbrella for a day with absolutely no rain.',
                            'Orbit wanted to test his new windproof umbrella.'],
                   'setup': ['He checks the forecast and proudly pops it open.',
                             'He gives the umbrella a spin and strikes a pose.',
                             'He looks up, sees blue sky and relaxes.',
                             'He flicks it open and checks that every spoke is straight.',
                             'He plants his feet and poses like a weather presenter.'],
                   'escalation': ['A surprise gust catches the canopy and spins him around.',
                                  'The wind turns the umbrella into a spinning propeller.',
                                  'A blast of air yanks the umbrella in the opposite direction.',
                                  'A sideways gust turns the umbrella inside out.',
                                  'The wind grabs the handle and spins Orbit like a signpost.'],
                   'payoff': ['He stops dizzy, holding the umbrella upside down.',
                              "The umbrella survives. Orbit's sense of direction does not.",
                              'Orbit is still standing, but now facing yesterday.',
                              'Orbit lands facing the wrong direction with the umbrella still open.',
                              'The umbrella wins the tug-of-war and keeps spinning.'],
                   'dialogue': ['Forecast says: me.',
                                'I would like to unsubscribe from wind.',
                                'That was not in the weather app.',
                                'I am moving somewhere indoors.',
                                'Next time, I am wearing a helmet.']},
 'vending_snack': {'hook': ['Orbit spotted one snack in the vending machine.',
                            'Orbit only wanted a tiny afternoon snack.',
                            'A vending machine promised the easiest snack ever.',
                            'Orbit found a vending machine with one snack left.',
                            "Orbit's snack break depended on one glowing button."],
                   'setup': ['He taps the selection and watches the snack begin to drop.',
                             'He inserts a coin and presses the glowing button.',
                             'He leans close as the snack gets stuck above the tray.',
                             'He taps the glass and watches the snack wobble above the tray.',
                             'He feeds the machine a coin and waits for the little spiral.'],
                   'escalation': ['One gentle tap turns into a full negotiation with the machine.',
                                  'The machine shakes, but every snack except his falls.',
                                  'He presses the button again and the machine ignores him.',
                                  'The snack gets stuck while the machine flashes a cheerful error.',
                                  'The machine drops three other snacks, but not the one he chose.'],
                   'payoff': ['The snack rolls out and stops just beyond his reach.',
                              'The machine keeps the snack. Orbit keeps the receipt.',
                              'He finally gets the snack, but it is the wrong one.',
                              'The snack finally falls, bounces out and rolls away.',
                              'Orbit catches the snack after it escapes the tray.'],
                   'dialogue': ['Worth every penny. Not.',
                                'I think the machine is laughing.',
                                'Customer service, please.',
                                'I paid for a snack, not a workout.',
                                'This machine needs a manager.']},
 'treadmill_speed': {'hook': ['Orbit chose beginner mode at the gym.',
                              'Orbit promised himself one easy treadmill session.',
                              'Today, Orbit was going to become a fitness legend.',
                              'Orbit signed up for a gentle five-minute jog.',
                              'Orbit promised himself he would not touch the speed button.'],
                     'setup': ['He steps on carefully and gives a confident thumbs-up.',
                               'He starts with a tiny jog and checks his reflection.',
                               'He presses start and takes one brave step.',
                               'He steps on, adjusts his posture and starts at a walk.',
                               'He gives the treadmill a careful thumbs-up.'],
                     'escalation': ['The speed climbs until his legs become a blur.',
                                    'The belt accelerates while Orbit tries to look casual.',
                                    'The treadmill turns a warm-up into a sprint challenge.',
                                    "The belt speeds up while Orbit's shoes scramble to keep up.",
                                    'The display climbs faster than Orbit can read it.'],
                     'payoff': ['The belt stops, but Orbit keeps running in place.',
                                'He steps off and his legs are still in workout mode.',
                                'The machine stops. Orbit needs another minute.',
                                'He leaps off, but his legs keep jogging on the floor.',
                                'The belt stops and Orbit is still doing tiny running steps.'],
                     'dialogue': ['I meant to do cardio.',
                                  'Please set it to standing.',
                                  'New personal best. Probably.',
                                  'That counts as a personal record.',
                                  'I am switching to stretching.']},
 'cart_runaway': {'hook': ['Orbit went shopping for exactly one item.',
                           'Orbit promised he would be in and out of the supermarket.',
                           'The shopping trip started with one very obedient cart.',
                           'Orbit promised to buy only one thing at the supermarket.',
                           'Orbit found a shopping cart with suspiciously smooth wheels.'],
                  'setup': ['He puts his item in the cart and turns around for a second.',
                            'He checks the list while holding the cart handle.',
                            'He reaches for one shelf item and lets go.',
                            'He puts one item in the basket and checks his list.',
                            'He parks the cart neatly beside the cereal aisle.'],
                  'escalation': ['The cart rolls away and Orbit sprints after it.',
                                 'The cart picks up speed down the aisle like it has plans.',
                                 'A tiny slope sends the cart on its own shopping trip.',
                                 'A loose wheel points downhill and the cart takes off.',
                                 'The cart rolls past the checkout while Orbit chases.'],
                  'payoff': ['The cart stops, but Orbit slides right past it.',
                             'He catches the cart just as it reaches the checkout.',
                             'The cart returns. Orbit does not know how.',
                             'Orbit grabs the handle just before the cart hits a display.',
                             'The cart stops in the perfect place. Orbit does not.'],
                  'dialogue': ['I found the express lane!',
                               'That cart needs a driving license.',
                               'One item. A thousand steps.',
                               'That was an express shopping trip.',
                               'I am walking home.']},
 'remote_pause': {'hook': ['Orbit found a remote with one mysterious button.',
                           'Orbit discovered a remote that did not come with instructions.',
                           'The TV remote had one button Orbit had never seen.',
                           'Orbit found a universal remote with a mystery mode.',
                           'Orbit wanted to pause a show without leaving the couch.'],
                  'setup': ['He points it at the screen and presses carefully.',
                            'He tests the button while watching the TV.',
                            'He gives the remote a confident click.',
                            'He points the remote at the television and presses the blue key.',
                            'He tests the new remote from three different angles.'],
                  'escalation': ["Everything freezes except Orbit's blinking eyes.",
                                 'The room pauses while Orbit is still mid-celebration.',
                                 'Even the clock stops, but Orbit keeps moving.',
                                 'The whole room freezes while Orbit is mid-blink.',
                                 "Even the moving curtains stop, but Orbit's finger keeps twitching."],
                  'payoff': ['He presses again and gets stuck in a dramatic pose.',
                             "The TV unfreezes, but Orbit's arms stay frozen.",
                             'He finally finds the button that says undo.',
                             'He unfreezes the room and finds himself stuck in a dramatic pose.',
                             'The show resumes, but Orbit is still frozen like a statue.'],
                  'dialogue': ['I need a better remote.',
                               'Is there a return policy?',
                               'Pause my embarrassment too.',
                               'That feature needs a warning label.',
                               'I am never pressing that again.']},
 'beachball_bounce': {'hook': ['Orbit served a beach ball like a champion.',
                               'Orbit was ready to dominate the beach-ball championship.',
                               'One sunny afternoon, Orbit challenged a beach ball.',
                               'Orbit challenged the beach ball to a championship rally.',
                               'Orbit spotted a colorful beach ball and planned one perfect serve.'],
                      'setup': ['He swings and sends the ball sailing over the sand.',
                                'He takes a dramatic run-up and taps the ball skyward.',
                                'He lines up the perfect shot beside the waves.',
                                'He takes two steps back, plants one sneaker and winds up.',
                                'He bounces the ball once and lines up the kick.'],
                      'escalation': ['A gust sends the ball looping back from behind him.',
                                     'The ball disappears, then returns like a boomerang.',
                                     'A bounce off a beach umbrella sends it straight back.',
                                     'The ball sails toward the umbrella and ricochets back at him.',
                                     'A gust curves the ball around the umbrella and sends it home.'],
                      'payoff': ['It bonks his head and drops neatly into his hands.',
                                 'Orbit catches it after his head gets the first touch.',
                                 'The ball lands in his arms. His hair is now beach-shaped.',
                                 'The ball bonks Orbit, then drops right into his waiting hands.',
                                 'Orbit catches the rebound after his head gets the first touch.'],
                      'dialogue': ['I planned that. Obviously.',
                                   'That counts as a two-touch play.',
                                   'The ball and I have an understanding.',
                                   'I meant to do that.',
                                   'That was a very advanced return.']},
 'elevator_button': {'hook': ['Orbit pressed the elevator button exactly once.',
                              'Orbit was trying to get upstairs without drama.',
                              'The elevator lobby looked peaceful. Then Orbit arrived.',
                              'Orbit needed one quiet elevator ride to the top floor.',
                              'Orbit found a lobby button with far too many lights.'],
                     'setup': ['The button lights up and he waits politely.',
                               'He checks the floor number and stands back.',
                               'He gives the button one careful tap.',
                               'He presses the call button and steps neatly behind the line.',
                               'He checks the floor display and waits with perfect patience.'],
                     'escalation': ['Every floor starts dinging as the elevator gets confused.',
                                    'The lights flash like a very small disco.',
                                    'The elevator seems to stop at every floor except his.',
                                    'The elevator dings on every floor except his.',
                                    'The floor numbers race up and down like a scoreboard.'],
                     'payoff': ['The doors open behind him while he faces the wrong way.',
                                'The elevator arrives, but Orbit has walked past it.',
                                'He finally gets in after the doors close once.',
                                'The doors open behind Orbit while he is still facing forward.',
                                'The elevator arrives, but Orbit has wandered to the stairs.'],
                     'dialogue': ['I was testing the building.',
                                  'Is this the scenic route?',
                                  'Going up. Eventually.',
                                  'I think I need directions.',
                                  'At least I got my steps in.']},
 'balloon_escape': {'hook': ['Orbit tied a balloon to his wrist for good luck.',
                             'Orbit thought one balloon would make a perfect accessory.',
                             'A balloon looked harmless until Orbit held the string.',
                             'Orbit bought a balloon as a tiny celebration.',
                             'Orbit thought a helium balloon would make a perfect photo prop.'],
                    'setup': ['He poses proudly against the skyline.',
                              'He gives the balloon a little wave.',
                              'He ties the string carefully and smiles at the camera.',
                              'He ties the string around one finger and waves at the camera.',
                              'He holds the balloon carefully against the skyline.'],
                    'escalation': ['The balloon pulls his arm up and lifts him onto his toes.',
                                   'A gust tugs the string and steals his balance.',
                                   'The balloon rises, taking his hat along for the ride.',
                                   'A gust pulls the string tight and lifts his arm skyward.',
                                   'The balloon catches a breeze and tugs Orbit onto his toes.'],
                    'payoff': ['The string slips free and the balloon escapes with his hat.',
                               'Orbit keeps the string. The balloon keeps the style.',
                               'The balloon floats away while Orbit salutes his hat.',
                               'The string slips loose and the balloon floats away with his cap.',
                               'Orbit saves the string but loses the balloon and his hat.'],
                    'dialogue': ['At least it has style.',
                                 'Come back, tiny sky thief!',
                                 'That hat had a good run.',
                                 'Bring back my hat!',
                                 'That balloon owes me an apology.']},
 'toaster_pop': {'hook': ['Orbit put breakfast in the toaster and waited.',
                          'Orbit thought toast was the safest meal to make.',
                          'Two slices of bread were about to change his morning.',
                          'Orbit decided breakfast should be quick and simple.',
                          'Orbit wanted two slices of perfectly golden toast.'],
                 'setup': ['The toaster starts rumbling like a tiny engine.',
                           'He leans closer as the toaster clicks and vibrates.',
                           'He checks the timer and waits for the pop.',
                           'He slides the bread into the toaster and waits for the click.',
                           'He stands back and watches the timer count down.'],
                 'escalation': ['Both slices launch into the air like rockets.',
                                'The toast shoots upward with surprising enthusiasm.',
                                'One slice flies left and the other heads for Orbit.',
                                'The toaster pops both slices higher than expected.',
                                'One slice launches forward while the other spins above him.'],
                 'payoff': ['One slice lands in his hand. The other lands on his head.',
                            'Breakfast is served, including a toast hat.',
                            'Orbit catches one slice and wears the other.',
                            'One slice lands on his plate and the other becomes a hat.',
                            'Breakfast is ready, including an accidental toast helmet.'],
                 'dialogue': ['Breakfast and a new hairstyle.',
                              'That is one way to butter up.',
                              'I asked for toast, not takeoff.',
                              'Extra crispy. Extra surprising.',
                              'I am calling that a balanced breakfast.']},
 'office_chair': {'hook': ['Orbit bought a smart rolling office chair.',
                           'Orbit was ready to sit down and be productive.',
                           'The new office chair looked extremely comfortable.',
                           'Orbit rolled his new chair into the perfect position.',
                           'Orbit wanted to sit down before his coffee got cold.'],
                  'setup': ['He lines it up and bends his knees to sit.',
                            'He checks the height and backs up carefully.',
                            'He takes aim and lowers himself toward the seat.',
                            'He lines up the seat, checks the wheels and bends his knees.',
                            'He reaches for the armrests and carefully lowers himself.'],
                  'escalation': ['The chair rolls away every time he gets close.',
                                 'The wheels move just as he bends his knees.',
                                 'The chair keeps escaping by exactly one step.',
                                 'The chair rolls away at the exact moment he sits.',
                                 'A tiny push sends the chair scooting across the office.'],
                  'payoff': ['Orbit sits on the floor and the chair rolls back to him.',
                             'He finally catches the chair, but it is facing backwards.',
                             'The chair stops only after Orbit gives up.',
                             'Orbit lands safely on the floor while the chair spins away.',
                             'The chair returns after Orbit has already given up.'],
                  'dialogue': ['The floor is ergonomic.',
                               'I will stand for the rest of the meeting.',
                               'That chair has commitment issues.',
                               'The floor has better customer service.',
                               'I am filing a complaint with the wheels.']},
 'magnet_mess': {'hook': ['Orbit found a magnet marked SUPER STRONG.',
                          'Orbit wanted to test a mysterious workshop magnet.',
                          'A tiny magnet promised a very big result.',
                          'Orbit found a shiny magnet in the workshop drawer.',
                          'Orbit wanted to see whether the warning label was serious.'],
                 'setup': ['He tests it with one tiny screw.',
                           'He holds it near a single metal washer.',
                           'He gives the magnet a careful tap.',
                           'He brings one little screw close to the magnet.',
                           'He holds the magnet over a tray of harmless metal pieces.'],
                 'escalation': ['Every metal tool in the workshop starts flying toward him.',
                                'Screws, wrenches and bolts begin sticking to the magnet.',
                                'The workbench rattles as metal objects slide across it.',
                                'The tools begin sliding across the bench toward him.',
                                'A wrench, two bolts and a ruler zip across the room.'],
                 'payoff': ['Orbit is covered in tools like a walking toolbox.',
                            'He ends up wearing half the workshop.',
                            'The magnet works perfectly. A little too perfectly.',
                            'Orbit ends up decorated with workshop tools from head to toe.',
                            'The magnet works so well that Orbit becomes the display stand.'],
                 'dialogue': ['I am now a hardware store.',
                              'Do I get employee discount?',
                              'Next time, read the label.',
                              'I am returning this to the drawer.',
                              'This is not what I meant by hands-free.']},
 'arcade_prize': {'hook': ['Orbit was one coin away from the perfect arcade prize.',
                           'Orbit had one last try at the claw machine.',
                           'The arcade claw machine looked easy. Orbit disagreed.',
                           'Orbit saved one coin for one last claw-machine try.',
                           'Orbit was sure the arcade machine owed him a prize.'],
                  'setup': ['He carefully guides the claw above the toy.',
                            'He lines up the claw and holds his breath.',
                            'He presses the button with championship confidence.',
                            'He moves the claw slowly over a plush toy.',
                            'He leans left, then right, to line up the grab.'],
                  'escalation': ['The claw grabs his sneaker lace instead of the prize.',
                                 'The claw closes around something much closer than the toy.',
                                 "The machine lifts the wrong target: Orbit's shoe.",
                                 'The claw catches his loose sneaker lace instead of the toy.',
                                 "The claw grips the end of Orbit's shoelace and starts lifting."],
                  'payoff': ['Orbit rises a few inches off the floor by his shoelace.',
                             'The prize stays put while Orbit gets a ride.',
                             'He wins a free shoe inspection.',
                             'Orbit rises a little while the toy stays exactly where it was.',
                             'The machine gives Orbit a tiny ride and no prize.'],
                  'dialogue': ['I won? I think I won.',
                               'Please count that as a prize.',
                               'Best arcade ride ever.',
                               'Does this count as a win?',
                               'At least the machine noticed me.']},
 'car_wash': {'hook': ['Orbit wanted to clean one tiny spot.',
                       'Orbit found the big green car-wash button.',
                       'A tiny smudge was about to become a huge project.',
                       'Orbit wanted to clean a tiny splash off his shoes.',
                       'Orbit discovered a self-service wash bay with one big button.'],
              'setup': ['He presses the wash button and holds a tiny sponge.',
                        'He steps into the wash bay with one careful wipe.',
                        'He points at the spot and prepares for a quick clean.',
                        'He grabs a sponge and presses the green start switch.',
                        'He steps under the nozzle, expecting one gentle spray.'],
              'escalation': ['Foam blasts everywhere and covers the whole scene.',
                             'The wash jets turn on at full power.',
                             'A wall of bubbles swallows Orbit from head to toe.',
                             'Foam cannons fire from every side at once.',
                             'A wall of bubbles covers Orbit before he can blink.'],
              'payoff': ['The foam clears and Orbit is sparkling clean.',
                         'The spot is gone, along with every other visible detail.',
                         'Orbit emerges polished, holding the tiny sponge.',
                         'The foam clears and Orbit shines like a freshly polished shoe.',
                         'Orbit emerges spotless, still holding the unused sponge.'],
              'dialogue': ['Good enough. Brand new.',
                           'I may have over-cleaned.',
                           'Five stars for bubbles.',
                           'That was a little more than a rinse.',
                           'At least I smell like lemons.']}}


STOPWORDS = {
    "a","an","the","to","of","and","or","for","on","in","at","as","is","it","he","his",
    "she","they","then","with","from","by","up","down","just","one","very","this","that",
    "was","were","be","are","we","i","you","my","your","me","him","but","so"
}
TITLE_STYLES = [
    "{title}", "When {title} Goes Wrong", "Orbit's Worst Day: {title}",
    "Wait Until You See: {title}", "One Tiny Problem: {title}",
    "Orbit's Big Moment: {title}"
]
NEW_SCENARIO_VARIANTS = {'skateboard_wobble': {'hook': ['Orbit wanted to try one beginner skateboard trick.', 'Orbit watched one tutorial and felt like a pro.', 'Orbit borrowed a skateboard for exactly one minute.', 'Orbit thought the skatepark looked surprisingly easy.', 'Orbit decided a tiny ramp was nothing to worry about.'], 'setup': ['He checks the wheels, places one foot on the deck and pushes gently.', 'He bends his knees and gives the board a cautious kick.', 'He takes a deep breath and rolls toward the painted line.', 'He sets his stance and gives the board a small push.', 'He looks at the ramp, nods twice and starts rolling.'], 'escalation': ["The board shoots down the slope while Orbit's feet scramble to catch up.", 'A pebble sends the board wobbling sideways.', "The front wheels hit the ramp and Orbit's arms start windmilling.", 'The board turns faster than Orbit can turn his feet.', 'One tiny bump launches the board into an unexpected spin.'], 'payoff': ['Orbit lands on his feet as the board rolls away like it has a schedule.', 'The board stops perfectly. Orbit keeps rolling in his socks.', 'He makes it to the end of the ramp, backwards.', 'Orbit sticks the landing, then notices he is holding the board.', 'The trick works, but only because the board leaves first.'], 'dialogue': ['That counts as a first try.', 'I meant to dismount.', 'Ten out of ten for confidence.', 'The board needed more practice.', 'I am calling that a win.']}, 'robot_vacuum': {'hook': ['Orbit thought the robot vacuum was his new cleaning assistant.', 'Orbit left the little robot to handle one crumb.', 'The robot vacuum looked harmless from across the room.', 'Orbit pressed start and expected a quiet clean.', 'Orbit thought the vacuum was smart enough to avoid him.'], 'setup': ['He drops one crumb, points to it and gives the robot a thumbs-up.', 'He steps aside and watches the little machine start its route.', 'He stretches his legs while the vacuum quietly rolls past.', 'He places the charging dock beside the sofa.', "He bends down to inspect the robot's tiny sensor."], 'escalation': ['The robot catches his loose shoelace and follows every step.', "It mistakes Orbit's sneaker for a moving crumb.", 'The vacuum bumps his foot, turns around and returns for another pass.', 'It chases the sock Orbit was about to pick up.', 'The robot circles him until Orbit is doing a confused dance.'], 'payoff': ['Orbit jumps onto the sofa while the robot polishes one sneaker.', "The vacuum cleans a perfect circle around Orbit's feet.", 'Orbit escapes, but the robot proudly parks on his slipper.', 'The little machine finishes its route and gives Orbit a victory beep.', 'Orbit lifts both feet while the vacuum cleans under him.'], 'dialogue': ['At least one of us is productive.', 'I am not part of the floor.', 'It has a very personal cleaning plan.', 'That robot needs a day off.', 'I am moving to a house with a broom.']}, 'museum_lasers': {'hook': ['Orbit promised to be the quietest visitor in the museum.', 'Orbit spotted a shiny display behind a warning sign.', 'The museum guide said not to cross the laser line.', 'Orbit wanted one close look at the tiny exhibit.', 'Orbit thought the security system looked easy to avoid.'], 'setup': ['He tiptoes between the velvet ropes and keeps his hands behind his back.', 'He crouches and looks for a safe path across the gallery.', 'He leans closer to read the tiny label.', 'He takes one careful step toward the display case.', 'He checks the ceiling, floor and both walls.'], 'escalation': ['Red security beams switch on around his sneakers.', 'One beam sweeps across the floor and Orbit freezes mid-step.', 'A sensor blinks and the laser grid lights up like a maze.', 'The final beam moves exactly when Orbit tries to duck.', 'A tiny sneeze makes the sensor flash bright red.'], 'payoff': ['Orbit escapes the grid, then sets off the motion sensor with a sneeze.', 'He gets through safely but his shoelace triggers the final alarm.', 'The guard arrives just as Orbit bows to the display.', 'Orbit ends up standing perfectly still inside a beam-shaped outline.', 'He leaves the gallery with a laser-shaped shadow on his shirt.'], 'dialogue': ['I was looking, not touching!', 'That was a very quiet alarm.', 'I would like the safe route, please.', 'I promise the sneeze was an accident.', 'Does the museum have a gift shop for ninjas?']}, 'photocopier': {'hook': ['Orbit needed one copy before the office meeting.', 'Orbit promised to print just one page.', 'The office copier looked calm and friendly.', 'Orbit found the biggest copy button on the machine.', 'Orbit only had one sheet of paper to duplicate.'], 'setup': ['He places the page on the glass and presses the green button.', 'He lines up the paper, closes the lid and waits.', 'He selects one copy and double-checks the screen.', 'He taps the start button with a confident grin.', 'He steps back as the scanner light begins to move.'], 'escalation': ["The copier starts printing page after page with Orbit's surprised face.", 'The paper tray keeps feeding sheets without stopping.', 'The machine whirs faster every time Orbit presses cancel.', 'A fresh stack slides out and pushes the old stack onto the floor.', 'The copier starts producing copies of the copy button itself.'], 'payoff': ['Orbit holds a stack taller than his head and cannot see over it.', "The printer stops with one final sheet stuck to Orbit's sneaker.", 'Orbit finally gets one page, but it is the size of a wall.', "The paper stack topples and reveals Orbit's tiny original page.", 'He walks away with a paper cape made from misprints.'], 'dialogue': ['I only asked for one!', 'That is a lot of paperwork.', 'I am switching to handwriting.', 'The printer needs a lunch break.', 'Please stop making me famous.']}, 'snowball_roll': {'hook': ["Orbit wanted to build the world's tiniest snowman.", 'Orbit found a perfect patch of fresh snow.', 'Orbit decided to roll one little snowball.', 'The snow looked soft and harmless.', 'Orbit had one simple winter plan.'], 'setup': ['He rolls a tiny snowball between both hands.', 'He pushes the snowball gently across the path.', 'He packs a little snow around the first ball.', 'He kneels down and pats the snow into shape.', 'He steps back to admire his tiny snowman base.'], 'escalation': ['The snowball rolls downhill and grows with every turn.', 'A second layer sticks and turns the ball into a rolling giant.', 'The ball gathers snow faster than Orbit can chase it.', 'A little slope sends the snowball racing toward him.', 'The snowball bounces off a snowbank and returns twice as big.'], 'payoff': ['Orbit ducks at the last second and pops out wearing a carrot nose.', 'The giant snowball stops, leaving Orbit inside a snow cave.', 'Orbit escapes with a tiny snow cap and a huge snowball behind him.', "The ball passes him and builds the world's biggest snowman base.", 'Orbit stands up covered in snow and looks like the snowman.'], 'dialogue': ['That got out of hand.', 'I only wanted a tiny one.', 'Winter is taking this too far.', 'Next time, I am building indoors.', 'At least the snowman is impressive.']}, 'coffee_machine': {'hook': ['Orbit asked the cafe machine for one tiny espresso.', 'Orbit ordered a coffee with just a little foam.', 'The coffee machine looked easy enough to operate.', 'Orbit wanted a quiet coffee before work.', 'The barista machine had one button labelled EXTRA.'], 'setup': ['He places a cup beneath the spout and presses the smallest button.', 'He lines the cup up and waits for one short pour.', 'He checks the menu and chooses a tiny drink.', 'He taps the milk-froth control and steps back.', 'He holds the cup with both hands and smiles.'], 'escalation': ['The milk frother erupts and sends foam across the counter.', 'The espresso streams faster than the cup can fill.', 'The steam wand spins the cup in a tiny circle.', 'A mountain of foam rises over the rim.', 'The machine starts pouring into every cup on the counter.'], 'payoff': ['Orbit emerges with a perfect foam mustache and an empty cup.', 'The cup is full, but Orbit is covered in coffee foam.', 'He gets one tiny sip after cleaning the entire counter.', 'The machine stops with a foam cloud shaped like a hat.', 'Orbit walks away carrying a spoon-sized coffee.'], 'dialogue': ['I said a little foam!', 'That is a very strong latte.', 'I will just have water next time.', 'I need a tiny cup and a big towel.', 'It is art. Probably.']}}
VARIANTS.update(NEW_SCENARIO_VARIANTS)
NEW_R2_VARIANTS = {'automatic_door': {'hook': ['Orbit walked toward a perfectly ordinary automatic door.', 'Orbit was sure the mall doors would open for him.', 'One automatic door stood between Orbit and his snack.', 'Orbit approached the entrance with complete confidence.', 'The mall entrance looked like the easiest obstacle ever.'], 'setup': ['He slows down, waves politely, and waits for the doors to open.', 'He takes one step forward and watches the sensor light blink.', 'He tries a tiny wave and waits for the glass panels to slide apart.', 'He puts one foot forward, then politely steps back.', 'He checks the sensor and gives the door one more careful approach.'], 'escalation': ['The sensor opens one side and closes the other whenever he moves.', 'The doors keep opening just before he reaches them, then closing again.', 'Orbit steps left, and the left panel slides shut.', 'The sensor seems to follow his shopping bag instead of him.', 'Every tiny movement makes the doors change their minds.'], 'payoff': ['Orbit finally gets through, then the doors open for an empty shopping bag.', 'He walks through backwards while the doors politely close on his reflection.', 'Orbit gets inside, but the automatic door keeps applauding with its panels.', 'The doors stay open for the bag and close as Orbit turns around.', 'Orbit gives up and lets the shopping bag enter first.'], 'dialogue': ['I think it likes the bag more.', 'Please tell the door I am a customer.', 'That was a very personal entrance.', 'I will use the other door next time.', 'At least the bag made it.']}, 'laundry_pop': {'hook': ['Orbit put one pair of socks into the washing machine.', 'Orbit wanted a quiet laundry day.', 'The washing machine promised one simple cycle.', 'Orbit loaded the washer with exactly two socks.', 'Orbit thought laundry was the safest household chore.'], 'setup': ['He presses the start button and waits beside the machine.', 'He closes the round door and checks the little timer.', 'He adds one tiny scoop of detergent and steps back.', 'He sets the cycle to gentle and gives a thumbs-up.', 'He listens as the machine begins a very normal spin.'], 'escalation': ['The washer shakes, spins, and launches socks through the open door.', 'One sock flies out, then the rest follow like a tiny parade.', 'The drum speeds up until socks bounce around the laundry room.', 'The washer rattles and sends a sock spinning straight toward Orbit.', 'A foam cloud appears and socks begin popping out one by one.'], 'payoff': ['Orbit catches one sock and discovers it is wearing his tiny cap.', 'He catches the last sock, but it is inside out and twice his size.', "The machine stops with one sock perfectly folded on Orbit's head.", 'Orbit opens the washer and finds only his missing shoelace.', 'The laundry lands in a neat pile, with Orbit buried underneath.'], 'dialogue': ['At least the laundry has style.', 'That was a very energetic wash.', 'I am switching to hand washing.', 'One pair went in. A whole circus came out.', 'The washer deserves a vacation.']}, 'sprinkler_spin': {'hook': ['Orbit stepped into the garden to water one tiny flower.', 'Orbit promised the garden would take only one minute.', 'The sprinkler looked harmless from a safe distance.', 'Orbit wanted to water exactly one flower.', 'Orbit turned the garden tap with full confidence.'], 'setup': ['He turns the hose nozzle a little and checks the flower bed.', 'He bends down to aim a gentle stream at one flower.', 'He places the hose beside the path and steps away.', 'He checks the sprinkler head and gives it a tiny twist.', 'He points the nozzle toward the soil and smiles.'], 'escalation': ['The rotating sprinkler switches on and follows him in perfect circles.', 'The water jet sweeps across the lawn every time Orbit moves.', 'The sprinkler turns faster and sprays Orbit from every direction.', 'A second sprinkler starts and the garden becomes a water maze.', 'Orbit dodges one stream and walks straight into another.'], 'payoff': ['Orbit escapes the spray, but the flower gets a drink from his shoe.', 'He stops moving and the sprinkler finally waters the flower behind him.', 'Orbit hides behind a flowerpot while the sprinkler waters his hat.', 'The sprinkler shuts off just as Orbit turns back toward it.', 'The flower stands tall while Orbit drips beside it.'], 'dialogue': ['Gardening is a team sport.', 'I think the garden won.', 'That flower is very well hydrated.', 'Next time I am using a watering can.', 'At least somebody got watered correctly.']}, 'self_checkout': {'hook': ['Orbit tried to scan one very simple grocery item.', 'Orbit chose the self-checkout because it looked faster.', 'The checkout screen promised a quick and easy purchase.', 'Orbit only had one item and one shopping bag.', 'Orbit was ready to beat the supermarket checkout timer.'], 'setup': ['He scans it once, places it in the bag, and smiles at the screen.', 'He holds the barcode under the scanner and waits for the beep.', 'He puts the item on the scale and checks the total.', 'He scans the item carefully and reaches for the bag.', 'He follows every instruction on the screen exactly.'], 'escalation': ['The checkout announces an unexpected item in the bagging area.', 'The screen asks for assistance every time Orbit touches the bag.', 'The scanner beeps twice and forgets the item completely.', "The scale thinks Orbit's hand is an extra grocery item.", 'The machine refuses to continue until Orbit removes the empty bag.'], 'payoff': ['Orbit removes everything, and the machine finally approves the empty bag.', 'The screen accepts the bag but rejects the one grocery item.', 'Orbit gets help, and the machine immediately scans itself.', 'The checkout finishes after Orbit steps away from the scale.', 'Orbit pays for the item and receives a receipt for the shopping bag.'], 'dialogue': ['Great. I bought absolutely nothing.', 'I would like a human checkout now.', 'That was not the express lane.', 'The bag passed. I did not.', 'I think the machine needs assistance.']}, 'kite_escape': {'hook': ['Orbit thought flying a kite would be a relaxing afternoon.', 'Orbit brought a tiny kite to the park.', 'The wind was gentle, and Orbit felt like a professional kite flyer.', 'Orbit promised he would keep both feet on the ground.', 'The kite looked small enough to handle.'], 'setup': ['He holds the string carefully and lets the kite catch a gentle breeze.', 'He gives the spool one turn and watches the kite rise.', 'He takes two steps back and keeps the string loose.', 'He checks the tail and lets out a little more line.', 'He smiles as the kite floats above the trees.'], 'escalation': ['A strong gust pulls the string tight and drags Orbit across the grass.', 'The kite dives, climbs, and pulls Orbit into a zigzag run.', 'The spool spins faster than Orbit can hold it.', 'The tail catches a branch and the string pulls Orbit sideways.', 'A gust lifts Orbit onto his toes while the kite races higher.'], 'payoff': ['The kite lands safely in a tree while Orbit holds the empty spool.', 'Orbit stops running, but the kite keeps flying without him.', 'The kite gets tangled in a branch and Orbit arrives holding only the ribbon.', 'Orbit catches the string just as the kite lands on his hat.', 'The kite settles on the grass while Orbit keeps spinning the spool.'], 'dialogue': ['The kite had a better flight than me.', 'I am taking a break from the wind.', 'That was not the relaxing part.', 'At least the kite had fun.', 'Next time I am flying a paper plane.']}, 'popcorn_burst': {'hook': ['Orbit ordered one small popcorn before the movie.', 'Orbit wanted a tiny snack for a very long film.', 'The popcorn machine promised a fresh small serving.', 'Orbit held out his smallest popcorn bucket.', 'Orbit thought one button would fill one bucket.'], 'setup': ['He holds out a tiny bucket and presses the popcorn machine button.', 'He checks the serving size and stands beside the glass case.', 'He places the bucket under the chute and waits for the first kernels.', 'He presses the small-size button and steps back politely.', 'He lifts the bucket just as the machine starts popping.'], 'escalation': ['The machine keeps popping until popcorn bounces across the whole lobby.', 'A burst of kernels fills the bucket, then spills over the floor.', 'The popcorn chute launches kernels like tiny bouncing balls.', "The machine shakes and sends popcorn over Orbit's head.", 'The popcorn keeps coming even after Orbit releases the button.'], 'payoff': ['Orbit catches one last kernel and finds the bucket is still empty.', 'He fills the bucket at last, but the lid becomes a popcorn hat.', "The machine stops and one final kernel lands in Orbit's shoe.", 'Orbit leaves with one popcorn and a very full jacket.', 'The bucket is full, but Orbit is covered in popcorn.'], 'dialogue': ['That was the preview.', 'I ordered a snack, not a snowstorm.', 'The movie better be worth it.', 'I will take the small size next time.', 'At least the floor is fed.']}}
VARIANTS.update(NEW_R2_VARIANTS)


# Retention-first cold opens and scenario-specific titles; no generic series-prefix template.
COLD_OPEN_VARIANTS = {'selfie_slip': ['Who put a banana there?!', 'The selfie timer is at zero—oh no!', 'Orbit, watch your foot!', 'That was the worst time to take a selfie!', 'One more step and the photo is ruined!'], 'pizza_drone': ['Duck! the pizza is coming in hot!', 'That drone has lost the pizza!', 'Why is the pizza flying at him?!', 'The delivery is going completely sideways!', 'Orbit, incoming dinner!'], 'umbrella_wind': ['The umbrella just turned inside out!', 'Orbit is losing to the wind!', 'That umbrella has a mind of its own!', 'The weather just changed its mind!', 'Hold that umbrella tight!'], 'vending_snack': ['It is stuck! again!', 'The snack is escaping!', 'The machine just ate his money!', 'That snack is one inch from freedom!', 'The machine is not cooperating today!'], 'treadmill_speed': ['Why is the treadmill so fast?!', 'Orbit, those legs are not ready!', 'The speed button is out of control!', 'He only wanted a gentle jog!', 'Somebody stop that treadmill!'], 'cart_runaway': ['The shopping cart is escaping!', 'Orbit! the cart! the cart!', 'That cart has places to be!', 'The cart is faster than Orbit!', 'This shopping trip just became a race!'], 'remote_pause': ['Why did everything freeze?!', 'Orbit pressed the wrong button!', 'The remote just paused reality!', 'The entire living room just stopped!', 'Orbit, what did that button do?!'], 'beachball_bounce': ['Watch out! the ball is coming back!', 'That beach ball has a boomerang!', 'Orbit did not see that rebound!', 'Incoming beach ball!', 'That bounce is heading straight back!'], 'elevator_button': ['Why is every floor dinging?!', 'The elevator has gone confused!', 'Orbit just summoned every floor!', 'The elevator is ringing everywhere!', 'Orbit only wanted the top floor!'], 'balloon_escape': ['The balloon is taking his hat!', 'Orbit, hold on to that string!', 'That balloon is going somewhere!', 'His hat is about to take off!', 'That balloon is pulling him upward!'], 'toaster_pop': ['Breakfast is launching!', 'That toast is airborne!', 'Orbit, incoming toast!', 'The toast is flying in every direction!', 'Breakfast has officially left the toaster!'], 'office_chair': ['The chair is running away!', 'Orbit cannot catch his own seat!', 'That chair refuses to sit still!', 'He just wanted to sit down!', 'That chair has wheels and attitude!'], 'magnet_mess': ['Every tool is flying at orbit!', 'That magnet is way too strong!', 'The workshop is coming together!', 'The tools are coming right at him!', 'Orbit should have read the warning!'], 'arcade_prize': ['The claw grabbed his shoe!', 'That is not the prize, orbit!', 'Why is the machine lifting him?!', 'The claw is lifting the wrong thing!', 'Orbit wanted a toy, not a shoe-lift!'], 'car_wash': ['Foam! way too much foam!', 'Orbit pressed the big button!', 'The car wash has no off switch!', 'The bubbles are taking over!', 'That button started a foam storm!'], 'skateboard_wobble': ['That board is wobbling!', 'Orbit, stay on the skateboard!', 'The trick is going very wrong!', 'That skateboard trick is getting shaky!', 'Orbit is one wobble from trouble!'], 'robot_vacuum': ['The vacuum is chasing him!', 'Orbit, it has your sock!', 'That robot cleaner is too fast!', 'That vacuum is not stopping!', "Orbit's sock is on the run!"], 'museum_lasers': ['Do not touch the lasers!', 'Orbit is in the laser maze!', 'One more step and the alarm goes off!', 'The laser grid is waking up!', 'Orbit is running out of safe steps!'], 'photocopier': ['The copier will not stop!', 'Why is it printing his face?!', 'Orbit, that is way too many copies!', 'The copier is making copies of everything!', 'Orbit, stop pressing copy!'], 'snowball_roll': ['That snowball is getting huge!', 'Orbit, run! the snowball!', 'The hill just made a snowball monster!', 'The snowball is growing by the second!', 'That little snowball is not little anymore!'], 'coffee_machine': ['The coffee is erupting!', 'Orbit, that is not a latte!', 'The coffee machine has exploded with foam!', 'The coffee foam is overflowing!', 'Orbit ordered a coffee, not a geyser!']}
TITLE_VARIANTS = {'selfie_slip': ['One Selfie. One Banana. TOTAL Disaster. 📸😂', 'He Wanted ONE Perfect Selfie… Then THIS! 🍌', 'The Banana Ruined His Best Photo! 😂'], 'pizza_drone': ['The Pizza Drone Had ONE Job… 🍕🚁', 'His Pizza Delivery Went AIRBORNE! 😂', 'Why Is The Pizza Flying Back?! 🍕'], 'umbrella_wind': ['His Umbrella Turned Against Him! ☂️😂', 'The Wind Won This Fight…', 'He Opened An Umbrella. BIG Mistake!'], 'vending_snack': ['The Vending Machine Won AGAIN! 🍫', 'He Paid For ONE Snack… Nope! 😂', 'This Snack Machine Is Personal!'], 'treadmill_speed': ['The Treadmill Suddenly Hit TURBO! 🏃😂', 'He Chose Beginner Mode… BIG Mistake!', 'Orbit vs. The Fastest Treadmill!'], 'cart_runaway': ['The Shopping Cart ESCAPED! 🛒😂', 'He Needed ONE Item. Then The Cart Ran!', "Orbit's Shopping Trip Went Full Speed!"], 'remote_pause': ['He Paused The WHOLE ROOM?! 📺', 'One Remote Button Froze Everything! 😂', 'Orbit Found The WRONG Button!'], 'beachball_bounce': ['That Beach Ball Came Back For REVENGE! 🏖️', 'One Perfect Serve… Then BONK! 😂', 'Orbit vs. The Boomerang Beach Ball!'], 'elevator_button': ['He Pressed ONE Elevator Button… 😳', 'Why Did EVERY Floor Start Dinging?!', 'Orbit Broke The Elevator Logic! 😂'], 'balloon_escape': ['The Balloon Stole His HAT! 🎈😂', 'Orbit Tried To Hold One Balloon…', 'His Hat Is Going To SPACE!'], 'toaster_pop': ['Breakfast Just Launched Into ORBIT! 🍞', 'The Toaster Went FULL ROCKET! 😂', "Orbit's Toast Has No Brakes!"], 'office_chair': ['His Office Chair Just RAN AWAY! 🪑', 'Orbit Tried To Sit. The Chair Said NO!', "The World's Most Uncooperative Chair! 😂"], 'magnet_mess': ['The Magnet Attracted EVERYTHING! 🧲', 'Orbit Became A Walking Toolbox! 😂', 'That Was NOT A Normal Magnet!'], 'arcade_prize': ['The Claw Machine Picked The WRONG Prize!', 'It Grabbed His SNEAKER! 😂', 'Orbit Finally Won… Sort Of!'], 'car_wash': ['He Wanted One Tiny Clean… FOAM! 🫧', 'The Car Wash Went WAY Too Far! 😂', 'Orbit Pressed The WRONG Button!'], 'skateboard_wobble': ['Orbit Tried ONE Skateboard Trick… 😳', 'The Skateboard Had Other Plans!', 'That Landing Was NOT In The Plan! 😂'], 'robot_vacuum': ['The Robot Vacuum Stole His Sock! 😂', 'Orbit vs. The Runaway Vacuum!', 'The Smart Vacuum Got TOO Smart!'], 'museum_lasers': ['Orbit Entered The Museum Laser Maze!', 'One Wrong Step… LASER ALARM! 😳', 'Can Orbit Cross Without Touching A Laser?'], 'photocopier': ['The Copier Printed WAY Too Many Orbits!', 'Orbit Made One Copy… Then THIS! 😂', 'The Photocopier Would Not STOP!'], 'snowball_roll': ['The Snowball Got OUT OF CONTROL! ⛄', 'Orbit Started A Tiny Snowball… OOPS!', 'That Snowball Is Bigger Than Orbit! 😂'], 'coffee_machine': ['The Coffee Machine Became A VOLCANO! ☕', 'Orbit Ordered A Coffee. Got A Foam Storm!', 'That Is NOT How You Make A Latte! 😂']}

R2_COLD_OPEN_VARIANTS = {'automatic_door': ['The doors keep changing their minds!', 'Orbit cannot get through the entrance!', 'That automatic door is ignoring him!', 'The sensor is following the shopping bag!', 'Orbit is losing a fight with a doorway!'], 'laundry_pop': ['The washing machine is launching socks!', 'Orbit, watch out for flying laundry!', 'That washer is shaking way too much!', 'The socks are escaping!', 'Laundry day just turned into a storm!'], 'sprinkler_spin': ['The sprinkler is chasing Orbit!', 'That garden hose has a mind of its own!', 'Orbit is running from the water!', 'The sprinkler just changed direction!', 'One flower caused a water disaster!'], 'self_checkout': ['The checkout says there is an extra item!', 'Orbit, the scanner is confused!', 'The self-checkout is arguing again!', 'That bag is causing a problem!', 'The machine refuses to approve the purchase!'], 'kite_escape': ['The kite is pulling Orbit away!', 'That breeze just became a storm!', 'Orbit, hold on to the kite string!', 'The kite is flying him now!', 'The spool is spinning out of control!'], 'popcorn_burst': ['The popcorn machine will not stop!', 'That is too much popcorn!', 'Orbit ordered a small bucket!', 'The popcorn is taking over the lobby!', 'The snack machine has gone pop-crazy!']}
COLD_OPEN_VARIANTS.update(R2_COLD_OPEN_VARIANTS)
R2_TITLE_VARIANTS = {'automatic_door': ['The Automatic Door Would NOT Let Him In!', 'Orbit vs. One Very Confused Door 😂', 'He Tried To Walk Through… The Door Said NO!'], 'laundry_pop': ['The Washing Machine Started Launching Socks! 🧦', "Orbit's Laundry Day Went FULL CHAOS!", 'One Load Of Laundry. Twenty Flying Socks!'], 'sprinkler_spin': ['The Sprinkler Started Chasing Orbit! 💦', 'He Tried To Water ONE Flower…', 'Orbit vs. The Garden Sprinkler 😂'], 'self_checkout': ['The Self-Checkout Rejected EVERYTHING!', 'Orbit Scanned ONE Item… Then THIS! 😂', 'The Shopping Bag Failed The Test!'], 'kite_escape': ['The Kite Took Orbit For A RUN! 🪁', 'He Tried To Fly A Kite… The Kite Flew HIM!', 'Orbit vs. The Strongest Breeze Ever!'], 'popcorn_burst': ['He Ordered SMALL Popcorn… BIG Mistake! 🍿', 'The Popcorn Machine Would NOT Stop!', 'Orbit Started A Popcorn Explosion! 😂']}
TITLE_VARIANTS.update(R2_TITLE_VARIANTS)

WEATHER_BY_LOCATION = {
    "beach":["clear","breezy","sparkles","mist"],
    "park":["clear","breezy","light_rain","snow","autumn_leaves","mist","sparkles"],
    "city_street":["clear","breezy","light_rain","snow","mist","sparkles"],
    "rooftop":["clear","breezy","light_rain","snow","mist","sparkles"],
    "delivery_room":["clear","breezy","mist","sparkles"],
    "office_lobby":["clear","breezy","mist","sparkles"],
    "gym":["clear","mist","sparkles"],
    "supermarket":["clear","breezy","mist","sparkles"],
    "living_room":["clear","mist","sparkles"],
    "building_lobby":["clear","mist","sparkles"],
    "kitchen":["clear","mist","sparkles"],
    "office":["clear","mist","sparkles"],
    "workshop":["clear","mist","sparkles"],
    "arcade":["clear","mist","sparkles"],
    "car_wash":["clear","breezy","mist","sparkles"],
    "skatepark":["clear","breezy","light_rain","sunset","mist"],
    "museum":["clear","mist","sparkles","night"],
    "snowpark":["snow","mist","clear","sparkles"],
    "cafe":["clear","mist","sparkles","breezy"],
    "mall":["clear","mist","sparkles","neon"],
    "laundry_room":["clear","mist","sparkles"],
    "garden":["clear","breezy","light_rain","mist","sparkles"],
    "cinema_lobby":["clear","mist","neon","sparkles"]
}
TIME_OF_DAY = ["sunrise","day","golden_hour","sunset","night","neon"]
SEASONS = ["spring","summer","autumn","winter"]
CAMERA_MODES = ["gentle_push","drift_left","drift_right","reaction_punch","documentary"]

def _normalize_script(text):
    return re.sub(r"[^a-z0-9 ]","",text.lower()).split()

def _similarity(a,b):
    aa={w for w in _normalize_script(a) if w not in STOPWORDS}
    bb={w for w in _normalize_script(b) if w not in STOPWORDS}
    if not aa or not bb:
        return 0.0
    return len(aa&bb)/max(1,len(aa|bb))

def _history():
    STATE.mkdir(exist_ok=True)
    if HISTORY_FILE.exists():
        try:
            data=json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            data.setdefault("episode_ids",[])
            data.setdefault("story_fingerprints",[])
            data.setdefault("scenario_ids",[])
            data.setdefault("scenario_cycle",0)
            data.setdefault("counter",0)
            data.setdefault("recent_scripts",[])
            data.setdefault("reservations",{})
            return data
        except (OSError, ValueError, TypeError):
            raise RuntimeError("Episode history is corrupt. Restore state/episode_history.json before publishing.")
    return {
        "episode_ids":[],"story_fingerprints":[],"scenario_ids":[],
        "scenario_cycle":0,"counter":0,"recent_scripts":[],"reservations":{}
    }

def _choose_hook_style(rng,counter):
    """Use measured per-video results only after a balanced minimum sample."""
    path=STATE/"hook_performance.json"
    styles=["impact-first","prop-first","reaction-first"]
    if path.exists():
        try:
            data=json.loads(path.read_text(encoding="utf-8"))
            sizes=data.get("sample_sizes",{})
            weights=data.get("weights",{})
            if all(int(sizes.get(k,0))>=4 for k in styles) and all(float(weights.get(k,0))>0 for k in styles):
                return rng.choices(styles,weights=[float(weights[k]) for k in styles],k=1)[0]
        except (OSError,ValueError,TypeError):
            pass
    # Balanced cold-open experiment until sufficient per-style results exist.
    return styles[counter%len(styles)]


# Compact spoken lines keep six complete story beats within a 20-second Short.
# This is a narration-only edit; full story text/title/visual actions remain intact.
_COMPACT_REWRITES = {'kite_escape': {'Orbit thought flying a kite would be a relaxing afternoon.': 'Orbit wanted a relaxing kite flight.', 'The wind was gentle, and Orbit felt like a professional kite flyer.': 'Orbit felt like a kite expert.', 'He holds the string carefully and lets the kite catch a gentle breeze.': 'He lets the kite catch a breeze.', 'He smiles as the kite floats above the trees.': 'The kite floats above the trees.', 'The spool spins faster than Orbit can hold it.': 'The spool spins out of control.', 'Orbit catches the string just as the kite lands on his hat.': "The kite lands on Orbit's hat.", 'The kite lands safely in a tree while Orbit holds the empty spool.': 'The kite lands. Orbit keeps the spool.', 'I am taking a break from the wind.': "I'm taking a break from wind.", 'The kite had a better flight than me.': 'That kite flew better than me.'}, 'office_chair': {'Orbit was ready to sit down and be productive.': 'Orbit was ready to sit.', 'He reaches for the armrests and carefully lowers himself.': 'He reaches for the armrests.', 'The chair returns after Orbit has already given up.': 'The chair returns after Orbit quits.'}, 'photocopier': {'The office copier looked calm and friendly.': 'The copier looked harmless.', 'He lines up the paper, closes the lid and waits.': 'He closes the lid and waits.', "The copier starts printing page after page with Orbit's surprised face.": "The copier prints Orbit's face again.", "The printer stops with one final sheet stuck to Orbit's sneaker.": "One final page sticks to Orbit's shoe."}, 'cart_runaway': {'Orbit went shopping for exactly one item.': 'Orbit went shopping for one item.', 'He reaches for one shelf item and lets go.': 'He grabs one item, then lets go.', 'The cart rolls past the checkout while Orbit chases.': 'The cart races past checkout.', 'The cart stops in the perfect place. Orbit does not.': 'The cart stops. Orbit slides past.'}, 'balloon_escape': {'Orbit bought a balloon as a tiny celebration.': 'Orbit bought a balloon to celebrate.', 'He ties the string carefully and smiles at the camera.': 'He ties the string and smiles.', 'The balloon catches a breeze and tugs Orbit onto his toes.': 'A gust lifts Orbit onto his toes.', 'The balloon floats away while Orbit salutes his hat.': 'The balloon escapes with his hat.'}, 'robot_vacuum': {'Orbit left the little robot to handle one crumb.': 'Orbit left the robot one crumb.', 'He steps aside and watches the little machine start its route.': 'The vacuum starts its cleaning route.', 'Orbit escapes, but the robot proudly parks on his slipper.': 'Orbit escapes. The robot steals his slipper.'}, 'car_wash': {'Orbit wanted to clean a tiny splash off his shoes.': 'Orbit wanted clean shoes.', 'He steps under the nozzle, expecting one gentle spray.': 'He expects one gentle spray.', 'A wall of bubbles swallows Orbit from head to toe.': 'Foam swallows Orbit from head to toe.'}, 'elevator_button': {'Orbit was trying to get upstairs without drama.': 'Orbit wanted a quiet elevator ride.', 'The elevator seems to stop at every floor except his.': 'The elevator stops at every floor.', 'The elevator arrives, but Orbit has wandered to the stairs.': 'The doors open. Orbit took the stairs.', 'At least I got my steps in.': 'At least I got my steps!'}, 'skateboard_wobble': {'Orbit wanted to try one beginner skateboard trick.': 'Orbit tried one beginner trick.', 'He looks at the ramp, nods twice and starts rolling.': 'He nods and rolls toward the ramp.', "The front wheels hit the ramp and Orbit's arms start windmilling.": 'The wheels hit. Orbit windmills.', 'The board stops perfectly. Orbit keeps rolling in his socks.': 'The board stops. Orbit keeps rolling.'}, 'pizza_drone': {'Dinner was arriving by air. What could possibly go wrong?': 'Dinner arrived by air. Bad idea.', 'Orbit steps onto the landing mark and reaches for dinner.': 'Orbit reaches for the pizza.', 'A gust catches the box and turns the delivery into a frisbee.': 'A gust sends the box flying.', 'The pizza sticks on top of his head. Contactless delivery.': "The pizza lands on Orbit's head.", 'That is what I call a topping delivery.': "That's a topping delivery!"}, 'selfie_slip': {'He raises his phone, finds his good side and starts the timer.': 'He raises the phone and starts the timer.', 'His back foot lands on the peel just as the camera flashes.': 'His foot hits the peel. Flash!', "The best selfie of the day is a close-up of Orbit's surprise.": "Orbit's perfect selfie catches his shocked face.", 'That is going straight to my blooper reel.': "That's going in my blooper reel."}, 'remote_pause': {'The TV remote had one button Orbit had never seen.': 'The remote had one mystery button.', "Even the moving curtains stop, but Orbit's finger keeps twitching.": "The curtains freeze. Orbit's finger twitches.", 'He unfreezes the room and finds himself stuck in a dramatic pose.': 'The room unfreezes. Orbit stays frozen.'}, 'treadmill_speed': {'Orbit promised himself he would not touch the speed button.': 'Orbit promised not to touch speed.', 'The display climbs faster than Orbit can read it.': 'The display climbs too fast to read.', 'He steps off and his legs are still in workout mode.': 'He steps off. His legs keep running.'}, 'popcorn_burst': {'Orbit wanted a tiny snack for a very long film.': 'Orbit wanted a movie snack.', 'He checks the serving size and stands beside the glass case.': 'He checks the serving size.', "The machine shakes and sends popcorn over Orbit's head.": "Popcorn explodes over Orbit's head.", 'Orbit catches one last kernel and finds the bucket is still empty.': 'Orbit catches one kernel. The bucket is empty.', 'I ordered a snack, not a snowstorm.': 'I ordered a snack, not a storm!'}, 'self_checkout': {'Orbit tried to scan one very simple grocery item.': 'Orbit scanned one grocery item.', 'Orbit chose the self-checkout because it looked faster.': 'Orbit chose the faster checkout.', 'The checkout screen promised a quick and easy purchase.': 'The screen promised a quick checkout.', 'Orbit only had one item and one shopping bag.': 'Orbit had one item and one bag.', 'Orbit was ready to beat the supermarket checkout timer.': 'Orbit raced the checkout timer.', 'He scans it once, places it in the bag, and smiles at the screen.': 'He scans it and smiles at the screen.', 'He holds the barcode under the scanner and waits for the beep.': 'He scans the barcode and waits.', 'He puts the item on the scale and checks the total.': 'He weighs the item and checks the total.', 'He scans the item carefully and reaches for the bag.': 'He scans it and reaches for the bag.', 'He follows every instruction on the screen exactly.': "He follows the screen's instructions.", 'The checkout announces an unexpected item in the bagging area.': 'The checkout flags an extra bag item.', 'The screen asks for assistance every time Orbit touches the bag.': 'The screen keeps asking for help.', 'The scanner beeps twice and forgets the item completely.': 'The scanner beeps, then forgets the item.', "The scale thinks Orbit's hand is an extra grocery item.": "The scale counts Orbit's hand as groceries.", 'The machine refuses to continue until Orbit removes the empty bag.': 'The machine rejects the empty bag.', 'Orbit removes everything, and the machine finally approves the empty bag.': 'The machine approves an empty bag.', 'The screen accepts the bag but rejects the one grocery item.': 'The screen accepts the bag, not the item.', 'Orbit gets help, and the machine immediately scans itself.': 'The machine scans itself instead.', 'The checkout finishes after Orbit steps away from the scale.': 'The checkout works when Orbit steps away.', 'Orbit pays for the item and receives a receipt for the shopping bag.': 'Orbit gets a receipt for the empty bag.', 'I would like a human checkout now.': 'I need a human checkout!'}, 'museum_lasers': {'Orbit promised to be the quietest visitor in the museum.': 'Orbit wanted a quiet museum visit.', 'Orbit escapes the grid, then sets off the motion sensor with a sneeze.': 'He escapes, then sneezes at the sensor.'}, 'magnet_mess': {'Orbit found a shiny magnet in the workshop drawer.': 'Orbit found a shiny workshop magnet.', 'Orbit ends up decorated with workshop tools from head to toe.': 'Tools cover Orbit from head to toe.'}, 'vending_snack': {'Orbit found a vending machine with one snack left.': 'Orbit found one snack left.', 'He leans close as the snack gets stuck above the tray.': 'The snack sticks above the tray.', 'He presses the button again and the machine ignores him.': 'He presses again. The machine ignores him.', 'The snack finally falls, bounces out and rolls away.': 'The snack bounces out and rolls away.', 'I paid for a snack, not a workout.': 'I paid for a workout!'}, 'automatic_door': {'He puts one foot forward, then politely steps back.': 'He steps forward, then backs away.', 'Every tiny movement makes the doors change their minds.': 'Each tiny step confuses the doors.', 'He walks through backwards while the doors politely close on his reflection.': 'He walks through backward. The doors close.', 'Please tell the door I am a customer.': "Tell the door I'm a customer!"}, 'beachball_bounce': {'He takes a dramatic run-up and taps the ball skyward.': 'He taps the ball into the sky.', 'A gust sends the ball looping back from behind him.': 'The wind sends it looping back.', 'Orbit catches it after his head gets the first touch.': 'Orbit catches it after a head bounce.'}, 'laundry_pop': {'He presses the start button and waits beside the machine.': 'He presses start and waits.', 'The drum speeds up until socks bounce around the laundry room.': 'The drum sends socks bouncing everywhere.', 'The laundry lands in a neat pile, with Orbit buried underneath.': 'Laundry buries Orbit in a neat pile.', 'One pair went in. A whole circus came out.': 'Two socks in. A circus out!'}, 'sprinkler_spin': {'That garden hose has a mind of its own!': 'The garden hose has gone wild!', 'He checks the sprinkler head and gives it a tiny twist.': 'He twists the sprinkler head.', 'Orbit dodges one stream and walks straight into another.': 'He dodges one stream, then another.', 'The flower stands tall while Orbit drips beside it.': 'The flower stands tall. Orbit drips.'}, 'snowball_roll': {'Orbit escapes with a tiny snow cap and a huge snowball behind him.': 'The giant snowball chases Orbit.'}, 'coffee_machine': {'Orbit emerges with a perfect foam mustache and an empty cup.': 'Orbit emerges with a foam mustache.'}}
_BEAT_WORD_LIMITS = (8, 8, 8, 8, 8, 7)

def _compact_narration_line(text, scenario_id, beat_index):
    text = str(text).strip()
    text = _COMPACT_REWRITES.get(scenario_id, {}).get(text, text)
    if len(text.split()) <= _BEAT_WORD_LIMITS[min(beat_index, 5)]:
        return text
    # Remove low-information modifiers without changing the main action.
    for word in ("carefully", "gently", "proudly", "perfectly", "surprised",
                 "exactly", "really", "very", "tiny", "little", "just",
                 "suddenly", "politely", "dramatic", "confident"):
        text = re.sub(rf"\b{re.escape(word)}\b\s*", "", text, flags=re.I)
        if len(text.split()) <= _BEAT_WORD_LIMITS[min(beat_index, 5)]:
            break
    limit = _BEAT_WORD_LIMITS[min(beat_index, 5)]
    if len(text.split()) <= limit:
        return text
    # Prefer a complete clause over clipping a sentence in the middle.
    clauses = [c.strip(" ,;:-") for c in re.split(
        r"\s+(?:but|while|and|then|because|so|as|when|just as)\s+|[,;:]\s*", text, flags=re.I
    ) if c.strip()]
    valid = [c for c in clauses if len(c.split()) <= limit]
    if valid:
        # Keep the most informative complete clause; prefer one with an explicit subject.
        explicit = [c for c in valid if re.match(r"^(Orbit|He|She|It|The|A|An|One|That|This|His|Her|They|We|I)\b", c, re.I)]
        chosen = max(explicit or valid, key=lambda c: len(c.split()))
        chosen = chosen[0].upper() + chosen[1:]
        return chosen.rstrip(".!?") + ("!" if "!" in text else ".")
    words = text.split()[:limit]
    # Avoid an orphaned conjunction at the end.
    while words and words[-1].lower().strip(",.!?;:") in {"and","or","but","to","with","of","the","a","an"}:
        words.pop()
    return " ".join(words).rstrip(",;:") + "…"

def compact_narration_lines(lines, scenario_id):
    compact = [_compact_narration_line(line, scenario_id, i) for i, line in enumerate(lines)]
    if len(compact) != 6:
        raise RuntimeError(f"Expected six narration beats, got {len(compact)}")
    total_words = sum(len(line.split()) for line in compact)
    if total_words > 48:
        raise RuntimeError(f"Compacted narration still exceeds 48 words ({total_words}) for {scenario_id}")
    return compact

def make_episode(slot_key):
    hist=_history()
    used_ids=set(hist["episode_ids"])
    used_fp=set(hist["story_fingerprints"])
    recent=[x.get("text","") for x in hist["recent_scripts"][-50:] if isinstance(x,dict)]
    recent_titles={x.get("title","") for x in hist["recent_scripts"][-50:] if isinstance(x,dict)}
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
        for _attempt in range(5000):
            opener=rng.choice(OPENERS)
            button=rng.choice(BUTTONS)
            closer=rng.choice(CLOSERS)
            palette=rng.randrange(8)
            hook=rng.choice(variants["hook"])
            cold_open=rng.choice(COLD_OPEN_VARIANTS[base["id"]])
            raw_title=rng.choice(TITLE_VARIANTS[base["id"]])
            title=(raw_title+" #Shorts | Slapstick Orbit")[:100]
            if title in recent_titles:
                continue
            setup=rng.choice(variants["setup"])
            escalation=rng.choice(variants["escalation"])
            payoff=rng.choice(variants["payoff"])
            dialogue=rng.choice(variants["dialogue"])
            # Six complete story beats: fast cold open, context, setup, escalation,
            # payoff and punchline. The speech engine adjusts pace only as needed.
            voice_lines=compact_narration_lines([cold_open,hook,setup,escalation,payoff,dialogue],base["id"])
            cold_open,hook,setup,escalation,payoff,dialogue=voice_lines
            voice_text=" ".join(voice_lines)
            fingerprint=hashlib.sha256((base["id"]+"|"+voice_text.lower()).encode()).hexdigest()
            if fingerprint in used_fp:
                continue
            if any(_similarity(voice_text,old)>0.88 for old in recent):
                continue
            scene_seed=rng.randrange(0,2**31-1)
            weather=rng.choice(WEATHER_BY_LOCATION.get(base["location"],["clear","breezy"]))
            time_of_day=rng.choice(TIME_OF_DAY)
            season=rng.choice(SEASONS)
            camera_mode=rng.choice(CAMERA_MODES)
            background_variant=rng.randrange(1_000_000)
            action_style=rng.choice(["snappy","elastic","chaotic","cinematic"])
            shot_plan=[
                {"start":0.0,"end":3.2,"shot":"wide","camera":"establish"},
                {"start":3.2,"end":7.0,"shot":"medium","camera":"track"},
                {"start":7.0,"end":12.2,"shot":"close","camera":"react"},
                {"start":12.2,"end":16.0,"shot":"action","camera":"impact"},
                {"start":16.0,"end":20.0,"shot":"medium","camera":"payoff"}
            ]
            eid=hashlib.sha256((slot_key+"|"+fingerprint+"|"+str(scene_seed)).encode()).hexdigest()[:20]
            if eid in used_ids:
                continue
            ep=dict(base)
            ep.update({
                "episode_id":eid,"story_fingerprint":fingerprint,
                "palette":palette,"scene_seed":scene_seed,
                "weather":weather,"time_of_day":time_of_day,"season":season,
                "camera_mode":camera_mode,"background_variant":background_variant,
                "action_style":action_style,"shot_plan":shot_plan,
                "title":title,
                "short_title":raw_title[:42],
                "cold_open":cold_open,
                # Balanced three-way hook experiment; later per-video analytics can
                # identify which opening style earns more "stayed to watch".
                "hook_style":_choose_hook_style(rng,counter),
                "hook":hook,"setup":setup,"escalation":escalation,
                "payoff":payoff,"dialogue":dialogue,
                "voice_lines":voice_lines,"voice_text":voice_text,
                "captions":voice_lines,"caption_timeline":[],
                "opening_caption":cold_open,"bridge_caption":button,"closing_caption":closer,
                "description":(
                    hook+" "+payoff+
                    "\n\nOriginal Slapstick Orbit cartoon comedy.\n"
                    "#Shorts #2DAnimation #CartoonComedy"
                    + ("\n\nCreative planning assisted by ChatGPT. Original Orbit cartoon production by Slapstick Orbit." if os.environ.get("INCLUDE_CHATGPT_CREDIT", "true").lower() in ("1","true","yes") else "")
                ),
                "tags":["Shorts","2D animation","cartoon comedy","funny animation","Slapstick Orbit"],
                "history_counter":counter+1,
                "scenario_id":base["id"],"scenario_cycle":cycle,"status":"generated"
            })
            return ep
    raise RuntimeError("No sufficiently original story combination found. Add new scene families or more beat variants.")

def record_episode(ep, video_id=None, status=None):
    hist=_history()
    eid=ep["episode_id"]
    now=datetime.now(timezone.utc).isoformat()
    if eid not in hist["episode_ids"]:
        if int(ep.get("scenario_cycle",0)) > int(hist.get("scenario_cycle",0)):
            hist["scenario_ids"]=[]
            hist["scenario_cycle"]=int(ep["scenario_cycle"])
        hist["episode_ids"].append(eid)
        hist["story_fingerprints"].append(ep["story_fingerprint"])
        hist["scenario_ids"].append(ep["scenario_id"])
        hist["counter"]=max(int(hist.get("counter",0)),int(ep.get("history_counter",0)))
        hist.setdefault("recent_scripts",[]).append({
            "fingerprint":ep["story_fingerprint"],
            "scenario_id":ep["scenario_id"],
            "text":ep.get("voice_text",""),
            "title":ep.get("title",""),
            "hook_style":ep.get("hook_style",""),
            "recorded_at":now
        })
        hist["recent_scripts"]=hist["recent_scripts"][-1000:]
    hist.setdefault("reservations",{})
    entry=hist["reservations"].setdefault(eid,{})
    previous_video_id=entry.get("video_id")
    entry.update({
        "title":ep.get("title",""),
        "scenario_id":ep.get("scenario_id",""),
        "fingerprint":ep.get("story_fingerprint",""),
        "status":status or ("published" if video_id or previous_video_id else "reserved"),
        "updated_at":now
    })
    if video_id:
        entry["video_id"]=video_id
        entry["status"]="published"
    elif previous_video_id:
        entry["video_id"]=previous_video_id
        entry["status"]="published"
    tmp=HISTORY_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(hist,indent=2,ensure_ascii=False),encoding="utf-8")
    tmp.replace(HISTORY_FILE)
