# 0159. Test and transfer an earned save

Provisional, chosen unattended.

The [checkpoint test](../../authoring/checkpoint.py) compares recorded campaigns. A player's own path can be different. Adding an effect to the script API changed the program identity even in games that never used it. Direct loading correctly rejected these old files. Editing the identity in the file would bypass what the engine checks.

## Proof

The [upgrade command](../../authoring/upgrade.py) takes a real save and either a trusted local build selected by the caller or a saved project and a matching engine. No path in the save selects an executable. A native build is relocated with only its data. Each run works on private copies. The command accepts format 1 up to 16 MiB and the ordinary 36,000-tick take budget. Each replay has a 300-second timeout.

1. Extract the input history and requested picture. Replay it from zero in the old game. Require the exact original bytes, then restore that file in another process at the same tick and hash.
2. Replay from zero in the new game. Compare **every** numbered state and the ordered checkpoint, exit and result events. A changed checkpoint can leave the state hashes unchanged. The new save must also agree byte for byte except for the game identity and its checksum.
3. Reopen the new save in another process. Check that the inputs, source, binaries, assets and live save stayed intact. Only now can `--out` publish a new copy of the project, its new save and a report. A preview writes nothing to the project.

The two engines earn their own saves. Normal load checks stay intact. The proof covers recorded states and events through the save. It does not compare the pictures or audio, authenticate the player, or constrain decisions after that point. A harmless visual launch can change intermediate hashes. Such transfers remain refused.

## Trials

The original packaged [Saltline](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md) at `3513639` earned a win on picture 2,306. With the same game sources and the newer script prelude, direct loading reported a different revision. All 2,307 states matched on replay and the new save reopened at 6,275 points. On the revised driving mission the same inputs still won, but the first difference was picture 1. No output project was created.

Run `python3 -B -m unittest -v authoring.test_upgrade`. Switchback tests a later score change, a changed carried value, the removal of an earlier checkpoint, a modified live save, damaged input, incorrect engine selection and output collisions.
