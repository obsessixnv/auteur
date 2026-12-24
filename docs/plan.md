# Development plan

## Product boundary

Unreal owns the running game. Auteur owns the brief, evidence and repeatable checks that let a new agent continue the work. Blender owns editable models. A game must remain playable without the Auteur checkout or an agent subscription. Keep the review format independent of engine types.

## Baseline verified on Linux

A development build using the AuteurObserver plugin recorded 300 input ticks, 60 frames of footage, solid depth and stereo audio. A fresh standalone replay preserved the action sequence and the 38-tick hit reaction. A separate pair of recordings reproduced the 7/54 to 0/54 visibility change. A factory Blender cube verified the measurement path at 12 triangles and two meters on each axis. These are integration checks. They say little about the artistic quality of a new game.

## Production tools verified on 24 December

The blank C++ project generator and UE 5.9 Linux build were exercised from a new directory. A separate gameplay project produced 3,600 frames and 60 seconds of stereo audio. A missing retry and three missing reviews blocked its gate. BVH and FBX imports preserved a known 3 cm displacement. Two local mixes matched within 0.03 LU after level adjustment. These are engineering checks. Assess artistic quality through real gameplay and independent review.

## Next production milestones

1. **Start a new game in a separate repository.** Write a short visual and gameplay brief. Build one lit environment and one meaningful interaction. A second agent must recover the brief, replay the moment and explain a change without chat history.
2. **Close the asset loop.** Add repeatable Blender export and Unreal reimport, with units, pivots, collision, texture budgets, material slots and provenance checks. Replace a prop twice and verify stable placement and references in a recorded shot.
3. **Review motion and sound together.** Extend timecoded reviews and offline level matching with cue onset and contact alignment checks. Seed an audible offset and a foot slide. Require the report to identify both intervals and retain the original media.
4. **Broaden playable coverage.** Add analog input, camera motion, checkpoints and repeatable starting states. Test a fight, a traversal route and an interaction across fresh processes. Measure natural drift before setting tolerances.
5. **Harden delivery.** Test installation and upgrade on clean projects, run the recorder on additional platforms and verify a packaged build launches without the plugin. Add a storage policy for large references and explicit director sign-off history.

At each milestone run the same change once with ordinary agent tools and once with Auteur. Compare elapsed time, retries, missed regressions and what a fresh reviewer can reconstruct. Keep features that materially help the team ship a stronger game.
