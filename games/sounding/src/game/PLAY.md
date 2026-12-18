# The Last Sounding

A cut bell rope has washed up on the wreck of the Linnet. Climb Saltwake before
the tide turns, find your sister Ora at the heart of the sluice and decide which
side of the floodgates to save.

## Play

On Linux, open the **linux** folder of the playable build and run `./game`.
The game runs locally. Leave the data directory beside the executable and keep
the folder writable so the game can save your progress. In the editable project,
use `./game play` with the supplied Auteur runtime. Escape closes the window.

| Action | Mouse and keyboard | Controller |
| --- | --- | --- |
| Move | W A S D | Left stick |
| Turn or look up and down | Mouse or arrow keys | Right stick |
| Sprint | Hold either Shift | Click left stick while moving. Stop to cancel |
| Lock on or release | Q or middle button | Click right stick or LB |
| Quick cuts | Tap the left button for each cut | Tap RB |
| Heavy blow | Right button | RT |
| Cast the harpoon | F | LT |
| Evade | Space and a direction | B and a direction |
| Drink a cordial | R | X |
| Interact or confirm | E | A |
| Skip a scene | Enter | A |
| Field notes and pause | Tab | Start |

**The duel.** The red bar is your breath of life. Gold-green stamina fuels
attacks, sprints and dodges. Leave enough to escape. The short blue bar shows
when the chain is ready. Face your opponent and close before you swing. A
heavy blow takes longer to land. Cuts can flow into a second and third strike.
Evading just as a weapon reaches you restores stamina and strengthens your
next blow. A gold line under an enemy's life shows posture. Break it and attack
while the guard reels. A heavy attack against a guard with broken posture
deals double damage. Against Ora, all blows gain 60% during that opening.

**Cordials.** Drinking takes just under a second. If a blow interrupts the
drink before you heal, you keep the cordial. A press while reeling from a
hit waits for you to regain your footing. A second command replaces it.

**The chain.** Face a brass anchor or lock on to a foe before casting. Clear the
line between your left arm and the target. Drag lighter enemies within reach,
turn a shield aside or catch a hand raised to summon the sea. Strike promptly
after the pull. You can also evade through the moving crest of a wave.

**The route.** After the strand, find the lantern on the left side of the
courtyard. The foundry lies west and the cloister lies east of the north gate.
Each bell has sworn defenders. The first bell you sound changes the rest of the
run. Fire increases posture damage. Rain hastens stamina recovery. Explore the
strand's side chapel for a fourth cordial. The far winch on the east wall opens
a return route to the yard. From the lookout above the wreck, follow the high
bridge to the last lantern. You can fight the bridge patrol or slip past
and lose them before you enter the sluice.

**Rest and return.** Use a lantern to refill life and cordials and write a save.
The game also saves major discoveries. On defeat, press E or A when prompted
to return. Vanquished guards stay down. Ora can be challenged again directly.
After a win, your decision is final for that save. Start a different run of the
Linux build by passing a new path, for example `./game --progress voyage2.save`.
Progress files are tied to the exact game build.

## Recordings in the editable project

* `./game demo --case open` visits both bells, takes the rain vow and opens the gates.
* `./game demo --case seal` takes the ember vow, opens the shortcut, returns to the yard through it and seals the gates.
* `./game demo --case rematch` shows defeat at the tower and an immediate retry.
* `./game demo --case defeat` shows an ordinary death, return and successful fight.
* `./game check --case helm` exercises both sticks, the shoulder controls, trigger pressure and the first fight.
* `./game check --case rail` exercises the field guide and striking a solid rail.

The complete recordings are instrumented visits made through bound controls.
The controller check supplies gamepad actions to the engine input log. It does
not exercise a physical controller or its device driver.
They include no teleport actions or developer commands. They are separate from
observations of first-time players. To measure game time in the project use
`./game playtime --case open --phases mode:0=scene,1=play,2=falling,3=guide,4=choice,5=retry,6=end`.
All authored scenes are skippable. Mode 1 includes animation commitments and
brief impact pauses. The game clock advances at 60 ticks per second.
