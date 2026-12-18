# The Last Toll

The court of bells has one rule. Every dawn costs a life.

Cross two barred arches to reach the keeper. The gold seal is on the right of the first arch and the left of the second. Move close and strike. Stone columns shelter you from the waves. They leave gaps you can see.

## Controls

| Key | Action |
| --- | --- |
| W A S D | Move relative to the camera |
| Mouse | Look around |
| Left Shift | Run |
| Left click or F | Strike, or hold to chain strikes |
| Space or right click | Dodge in your movement direction |
| Tab | Toggle target lock in the duel |
| E | Skip the reveal, rise after defeat, or hold to ring |
| Q | Hold to cut the rope |
| P | Pause and read the field guide |
| Esc | Leave the game |

The short blue gauge under your health refills between dodges. With no movement key, you dodge away from your duel target. The gold ward on the keeper's chest stops ordinary blows during his windup. When it flashes, slip through the mace and strike back. When he drives his weapon into the ground, dodge through the wave or take shelter. A successful dodge charges a double hit. Every third such riposte restores one life.

## The prayer bell

When control returns at the tower gate, step left with A toward the small bronze bell. Watch for the keeper to lift his mace overhead. The bell chimes, its cord shines blue and a short blue line runs out beneath the prayer bell icon. Press left click or F while in reach and before the line empties. The blade needs a moment to reach the knot.

A timely cut silences this wave and briefly leaves the keeper open. A cut before the call wastes the bell. If the wave is already moving, dodge it. The fallen bell stays down until your next duel. It has no effect on a swinging mace or on the waves sent by the tower itself. You can also ignore it.

## The second movement

At half strength the keeper binds himself to two gold seals. Cut both tethers by striking the seals. Each returns a life if you need it. Target lock follows them. The darkening sun measures daylight. Once it is gone, the keeper moves faster and spends less time recovering.

After the keeper falls, find the brass handle below the bell. Hold your choice for just under a second. Let go before the line fills to reconsider.

## Running

The sibling `../playable/linux/game` executable runs the built game offline at 1280 × 720. The checkpoint at the tower gate survives quitting and defeat. A finished game opens at the ending. Use `../play --slot second` to start another journey or return to that slot later.

With the matching Auteur toolchain configured, `./game play` runs this editable version. Use `./game play --fresh` to play from the crossing, `./game demo --case cut` for the recorded defeat and retry, and `./game batch --jobs 1` for all five recorded runs. Source and built versions use separate saves. See the parent README for the full verification procedure.

Use `../play --demo early` and `../play --demo late` to watch the two timing trials on the native build. The second player dies, returns to a fresh hanging bell and uses it successfully.
