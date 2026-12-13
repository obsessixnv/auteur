# Round 7 review of the loaded walk

The [96 measured deliveries](night-4-rack/README.md) at `d160205`
matched the recorded results. The fresh critic checked four controls
through independent processes. Changing one setting by half a
millimetre or changing two within their tested ranges broke the
two-person carry. Both boxes were lifted. Both fell later in the walk.

| Box displacement | Floor Z displacement | Height at 300 | First tick below 1.19 m in transit | Final height | Final state |
| ---: | ---: | ---: | ---: | ---: | --- |
| −6.5 mm | 0 mm | 1.3040 m | 1406 | 0.1280 m | `9ddd26a8e11c9c6f` |
| −22 mm | −1 mm | 1.3051 m | 1406 | 0.1280 m | `1109e2a67fdcbabd` |

The critic compared all 2,910 post-start hashes from `eng live` and
`eng run` for each case. The [trace excerpts](night-4-rack/critic.txt)
include the final digests. I reproduced both results independently.
The −6 and −7 mm box starts pass either side of the first failure.
A box at −22 mm passes on its own. So does a floor shift of −1 mm
with the box centred.

## Reproduce on the round 7 revision

```sh
out=target/night4/rack-challenge
mkdir -p "$out"
for name in half both
do
    z=0.3155
    floor=5
    if test "$name" = both
    then
        z=0.300
        floor=4.999
    fi
    cp scenes/body/tandem.director "$out/$name.director"
    sed -e "s/^4\\.position 0 1.19 0.322$/4.position 0 1.19 $z/" \
        -e "s/^1\\.position 0 -0.06 5$/1.position 0 -0.06 $floor/" \
        scenes/body/tandem.world > "$out/$name.world"
    printf 'step 300\nbody 4\nstep 1106\nbody 4\nstep 1504\nbody 4\nquit\n' |
        target/debug/eng live "$out/$name.world" --rules scenes/body/haul
done
```

**Open at review.** Require the same full delivery checks on both
counterexamples, with the original 96 trials retained. Test combined
floor changes and half-millimetre positions on both loads. Do not
tune to a particular starting depth or floor. Check each start through
a decimal world file as well.

[The round 8 retest](night-4-contacts/README.md) delivered both
boxes, measured all four shoes independently and compared the
old and new walks in a [synchronised film](night-4-films/contacts.mp4).
