# 0158. Directional spray

Provisional, chosen unattended.

The causeway looked dry under moving tyres, and a truck could enter the sea without a splash. The game already knows where the contact is, how fast it moves and which way the surface faces. Keep those decisions in the rules. A native effect can draw a burst without hundreds of new bodies or a dependency on a water simulation.

## Contract

`w.effect("spray", position, direction)` uses the [existing launch record](../../crates/kernel/src/effect.rs). A burst first appears one picture after launch and lasts 42 ticks. All effect kinds share the eight-launch budget per tick. The optional direction defaults to up. A zero direction is invalid. The renderer uses the length, limited to 0.125 through 2, to scale the speed.

The [renderer](../../crates/render/src/effects/spray.rs) derives droplets and mist from the launch and its age. It uses no previous picture. Solid droplets use up to 720 triangles per burst. `world.particles soft` uses up to 456 per burst in the existing batch, with a generated 256 × 128 sheet of two mipmapped brushes. Dust and sparks sample a fixed white texel. A local height approximation clips the falloff. Droplets do not test for collisions or push other bodies.

The active launches are part of the state hash. The existing effect names retain their encodings. The script prelude now accepts the new name, which changes the rules revision even in games that do not use spray. Keep an older player with its progress files. An old save can fail a new player's revision check.

## Checks

Run `cargo test --locked --release -p cli --test effects` and `cargo test --locked --release -p render --lib effects`. The [game test](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/test_game.py) includes the road, entry into water and retry. At the launch budget the stress recording reached 336 active bursts, fell to eight on picture 111 and cleared on picture 112. With no active bursts its hash matched the control.

On an RTX 3060, a 55-picture offscreen comparison at 1280 × 720 took 8.49 ms per picture without spray and 10.45 ms with it. These are averages on one approach. They exclude window presentation. The water entry at picture 569 matched in a cold and a sequential 1080p render. A distant patch of the road scene at 493 differed in 721 pixels on both engines, outside the spray. See the [subsequent lighting fix](0160-lamp-depth.md).
