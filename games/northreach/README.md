# North Reach

This playable study puts the [Watch 07](../../scenes/look/rescue) character on a wet lifeboat pier. The player walks to a hydraulic pump, gets both hands over the grip and pushes against the return spring. Three seated strokes wake the emergency radio. The station is open for exploration after power returns.

```sh
python3 -B games/northreach/make.py ../station
./auteur batch ../station --jobs 3
./auteur play ../station
```

Walk with **WASD** or the left stick. **Shift** holds the heading for short side steps. **C** toggles the high camera. Hold **W** to reach the red cabinet and **E** to operate it. Releasing early lets the spring lift the handle. Hold E for three strokes or release between them. The third blue lamp and the radio signal mark the end of the interaction. The game leaves the player in control and all four recordings end `unfinished`.

## Mechanics

[The walker](walker.ts) plans foot placements from input, raycasts at boot, waist and shoulder height and drives a free thirteen-body character through joint motors. The landing planner takes the last short steps if the player asks to pump near the handle. [The work pose](pump.ts) changes shoulder and elbow targets. Bodies 24 and 34 include the forearms and gloves. The fingers do not articulate separately.

The spindle and its grip are two moving bodies on revolute joints. The dial reads the grip's travel. A stroke needs a return above 1.205 m, five consecutive ticks with both contact flags and a descent below 1.035 m. The graph records the last step's contacts. It cannot say exactly where a fingertip touches.

The offset recording exposed a kickback with a slender 9 cm wide spindle. The 26.4 cm fork reproduces the visible width and resists roll when the grip is pressed unevenly. An isolated sweep covered 36 approaches and 72 interruptions and departures without falls. Run `prime`, `offset` and `held` to see three strokes. `short` releases too early both times and should leave the pressure at zero.

[The station mix](station_sound.py) synthesizes all 21 local sound files. [Footfall and pump cues](station_audio.ts) follow contacts, lever speed and the pressure ratchet. The shoreline uses the original [Saltline panorama](../saltline/ART.md). The rear half of the sky mirrors the visible weather. Buildings outside the rail are scenery.
