# Moonwell

An offline deck builder for one player. The game has eleven turns, two free drafts and a choice of three cards on every move. [How to play](PLAY.md)

From the repository root with a release build, use a fresh destination.

```sh
python3 -B games/moonwell/make.py projects/moonwell
cd projects/moonwell
./game play --fresh
./game demo --case orchid
./game batch
./game tool deck.readable
./game tool deck.garden
./game parameters
./game panel deck.flare ../flare.html
./game build ../../dist/Moonwell
./game verify-build ../../dist/Moonwell/linux/game
```

## A balance change

```sh
./game align --case orchid --other slow --event value:decision --values choice,played,turn,dew,sun,blooms
./game align --case orchid --other flood --event value:decision --values choice,played,turn,dew,sun,blooms
./game experiment ../flare
cd ../flare
```

Change `value.yield4 4` to `value.yield4 1` in scene.world to reduce Flare's sun yield. The card caption and resource calculation read the same value.

```sh
./game compare base --case orchid
./game align --case orchid --baseline base --event value:decision --values choice,played,turn,dew,sun,blooms
./game trace --case orchid --at 589 --values choice,played,turn,dew,sun,blooms
```

The world differs immediately because the card definition changed. Decision 11 is the first time the change affects the selected resources. A different choice in the unedited game, drafting Storm instead of Flare, changes decision 10. The slow and mouse routes make identical choices on different inputs. The retry recording resets after two plays, then wins. Wilt and Flood are expected losses.

## Construction

The generator calls the public empty template and extension commands. The draw pile, hand and draft state live in named world values. The deck extension cycles cards and computes their effects. The main rule implements the garden, sound cues, keyboard and pointer input. Static models turn in 3D without any collision-driven gameplay. The print and music recipes use the standard library and the existing glTF writer. Run `python3 -B -m unittest -v games.moonwell.test_game` to regenerate the project and run the balance experiment.

This is a fixed opening deck and a single round. The tests exercise rules, presentation and recovery. Replay variety, difficulty and visual appeal remain player questions.
