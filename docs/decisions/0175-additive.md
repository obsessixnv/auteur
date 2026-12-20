# 0175. Luminous trails with a controllable envelope

Provisional, chosen unattended.

A glowing stroke of magic used to hide a whole strip of a character and the street behind it. The game could only make that strip disappear by moving its geometry. A particle burst is useful for flecks. It cannot describe the exact sweep of a curved filament or the engraving on a fading seal.

### World fields

```text
42.emission 4 .65 .08 mask
42.additive on
42.fade flare
value.flare .625
```

`additive on` requires emission. The PBR and balanced renderers use a forward additive pass with opaque depth testing. If a lamp, robe or wall lies in front, it still hides the filament. The filament adds its colour over anything behind it and other filaments. A black region adds no light. Both painted colour and an optional red-channel emission mask still move with the authored UV flow. A solid surface using `relief` cannot also be additive. The new pass receives no surface illumination or distance fog, casts no shadow and creates no light source. To illuminate other objects, provide a separate light. The judge view retains the ordinary geometry for measurements.

An optional `fade` names one existing world value. Display clamps it to 0 through 1 without editing the value. At zero the contribution is invisible, at one it reaches the authored linear multipliers. Each controlled body and mount has its own material even if its images are shared. The [surface update](../../crates/render/src/surfaces.rs) reads the current snapshot before drawing and only changes a material when its multiplier changes. No age accumulator or time delta is needed after a reverse seek. A rule can shape a quick ignition and a slower decay from a single action phase. Avoid adding large overlapping sheets. Their fill cost and brightness accumulate.

### Acceptance

Run `cargo test --locked --release -p store --lib --test textures` and `cargo test --locked --release -p render --test additive -- --nocapture`. Do not count a skipped graphics adapter. One red stroke must increase red by over 30 levels compared to the clear backdrop and keep blue within 16 levels. Blue must exceed the solid version by over 30 levels. The foreground occluder must remain within five levels in all three channels. At half gain require a strictly intermediate red level. Clamp both extremes and repeat the same half-gain frame exactly after changing the value. Judge mode must match its opaque reference. Check the text round trip for independently driven bodies and mounts, locked director fields and rejection of missing state or incompatible finishes.

[Vesper Keep](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper/rites.ts) uses the field for a travelling arc, sparks, the moment a spell hits and the flash from a healing flask. The [artist's generator](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper/rite_light.py) lays out luminous filaments and dust in the geometry's own coordinates. Solid chips and the edges painted on stone remain opaque.
