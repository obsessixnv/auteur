# Shield counter and paired pursuit

This study drives the existing [armoured rigs](../combat/README.md) with
[two decisions](../../authoring/tactics/README.md) and a player input log.
A fixed view keeps changes in spacing easy to compare between takes. Neither
controller uses a camera.

## Run both branches

From the repository root, set `AUTEUR_ENGINE` to an absolute release binary
and choose fresh outputs. Build a [district](../../authoring/architecture/README.md)
once or reuse an existing build. Omit `--district target/district` for an
isolated floor. The `--draft` flag uses small texture tiles.

```sh
python3 -B -m authoring.architecture build scenes/architecture/district.json target/district
python3 -B scenes/tactics/make.py target/counter --duel --district target/district
python3 -B scenes/tactics/make.py target/pair --district target/district
for study in counter pair
do
  (
    cd "target/$study" || exit 1
    if [ "$study" = counter ]
    then
      ticks=154
    else
      ticks=520
    fi
    for take in trial fork
    do
      "$AUTEUR_ENGINE" run scene.world --levels game.levels --rules rules \
        --ticks "$ticks" --inputs "$take.log" --hashes "$take.hashes" --trace "$take.tsv"
    done
  )
done
python3 -B scenes/tactics/check.py target/counter/trial.tsv target/counter/fork.tsv --duel
python3 -B scenes/tactics/check.py target/pair/trial.tsv target/pair/fork.tsv
```

In the counter exercise, `trial.log` contains a single cut press at tick 24.
The shield catches it and the sentinel strikes during the opening. The
alternative leaves the player idle and elicits a thrust. For the pair the
main log leaves the player idle so the exchange can develop. The alternate
log supplies the same cut. Check the different first contacts, the response
delay, the pursuer's forward and backward travel and which fighter attacks
at each opening. The checker uses the native poses, movement and contact
trace. The declared launch spacing alone cannot satisfy it.

From `target/counter`, record the side view of the block.

```sh
"$AUTEUR_ENGINE" film scene.world --levels game.levels --rules rules --inputs trial.log \
  --ticks 154 --size 960x540 --render pbr --out motion
```

For the second exercise use `target/pair` and `--ticks 520`. Switch to
`--inputs fork.log` to see the alternate opening. To take control use the
same files with `eng play` and `--keys play.keys`. WASD moves across the
floor. J cuts, K chops, L thrusts, U guards, I parries and Space evades.
Hold T to face the swordsman. The camera stays on the training floor.
