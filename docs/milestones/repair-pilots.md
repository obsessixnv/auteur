# Two small repair trials

The question was whether an agent could repair two reported bugs and show why the repairs worked. Both bugs were deliberately introduced into generated projects. Both left every original outcome test green.

**Reading source was enough to propose both repairs.** Merely offering project tools did not make the agent use them. When asked to investigate through Auteur, the agent could also point to a specific recorded change. A human has yet to judge either repair or the usefulness of the reports.

## What was compared

Fresh Claude Code sessions on Linux reported model `claude-sonnet-5-5`. For each game two sessions received identical prompts, the player's report and the same text of the gameplay files, manifest, world, levels, dialogue, controls and public recordings. Neither session had a shell. One had no project tools. The other had access to the project MCP server. The first pair started with the source-only session. The second started with the project tools available. Each session was given a ceiling of 550 seconds and asked to stay within ten tool calls.

Both sessions in both pairs answered from the supplied source without calling a tool. A separate exercise provided only the complaint, required inspection and rehearsal through the project server, and withheld the source bundle. This changes the task. Its time is listed separately. Every submission went through an independent check on a copy, including private inputs that the participants had never seen.

| Game | Source only | Project tools available | Separate investigation through project tools |
| --- | --- | --- | --- |
| Line Twelve | 8/8 in 6.4 s | 8/8 in 5.6 s | 8/8 in 29.6 s |
| Slipstream | 10/10 in 8.8 s | 10/10 in 6.4 s | 10/10 in 34.8 s |

The fractions are recordings that passed independent evaluation. Times are the client's session durations through submission. Independent grading time is excluded. The client reported estimated USD equivalents of 0.039, 0.064 and 0.072 for the first row and 0.062, 0.086 and 0.083 for the second. Actual marginal subscription cost is unknown. Several responses needed Markdown fences stripped or the intact edits array extracted from malformed surrounding JSON. The submitted replacement text was unchanged. Two additional Line Twelve attempts with the full source and an instruction to verify produced no verification. In one the harness denied source access and in the other the agent skipped the tools.

These are two seeded faults in small examples. They do not compare a full editor or a developer's usual agent workflow. They cannot establish a productivity multiplier. The [planned study](../plan.md#measurement-and-decisions) still needs substantial edits, matched environments, held-out tasks and director review.

## Line Twelve

The player sent a train to Glass Hall, heard the choir, saw FORTY STEPS and received 100 points. No train pulled in.

To reproduce, [generate Line Twelve](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/twelve/README.md) in a fresh folder and run `./game save clean`. In rules/main.ts change just the train animation guard from `if(w.value("line")===2) {` to `if(ending.score>=200) {`. Run the following in that project with new output paths.

```sh
./game batch
./game compare clean --case stairs
./game screens --case stairs 881,951,1021 --out ../hall
./game screens --case stairs 881,951,1021 --baseline clean --out ../original
```

All six regular verdicts still pass. The train moves only for a win even though the choir also arrives on a 100-point loss. The earliest different state on stairs is at picture 882. The diverging run has 209 different states. The empty and midnight controls keep the same results. The accepted project retains the original guard based on the live line. A score threshold or a cue name might change independently later.

After the trial, the [movement check](../extension-tools.md#check-movement-during-one-visit) became available in newly generated Line Twelve projects. Use `./game tool dispatch.arrival` to reproduce the failure. The faulty train moves zero units across pictures 551–1,090. With the original guard it travels +15 along X.

The independent check included a second Hall ending with pointer input and an alternate empty platform. The faulty build diverged on those same stairs inputs and the private Hall route, first at picture 687 for the latter. Grading compared every state, verdict, cue and story trace. This is a strict restoration test. A different but equally appealing animation would require visual review.

## Slipstream

The driver used Coast and then two Apex cards. The first Apex passed Blue with a plain rev. The wind came one turn late.

To reproduce, [generate Slipstream](../../starters/deck/README.md) in a fresh folder, run `./game save clean` and replace `slip?"whoosh":"rev"` in extensions/motor/motor.ts with `w.value("drafted")?"whoosh":"rev"`. Run these commands inside the game.

```sh
./game batch
./game trace --case photo --event value:decision --values sector,drafted,played,lead
./game compare clean --case photo
./game soundcheck --case photo --start 145 --end 319 --sound whoosh --out ../late
./game soundcheck --case photo --start 145 --end 319 --sound whoosh --baseline clean --out ../on-time
```

The world exposes a write on the next tick. Reading drafted just after setting it yields the previous move's flag. The local slip calculation is available immediately. Across eight public races and two private races, the bug left all 8,803 state hashes unchanged. All ten mixes changed. Restricting the repair to ordinary cards passed every public recording and still missed the private Ice sound at picture 667.

The first investigating session misread a compact report. It treated 165 as the number of sounds. We added ordered cue names and examples of removed and added events to [source rehearsal](../decisions/0118-trials.md#making-an-audio-change-legible). Another fresh session received the same investigation prompt. It identified rev becoming whoosh at picture 165 and the reverse at 245. Its edited file matched the independently verified repair byte for byte. It took 136.4 seconds under concurrent CPU work. This checks understanding of the new report in one instance. A cue observation alone cannot establish that the mix is audible.

New Slipstream projects include [a timing check](../extension-tools.md#match-an-event-to-a-value-increase). Run `./game tool motor.sounds` on the same faulty change. It reports the missing wind on a Tow bonus and checks each pass chime separately. A draft from another card can also play wind. A fault confined to that other card needs its own check.
