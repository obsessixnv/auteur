# 0138 · Follow a moving body through a shot

Provisional, chosen unattended.

A director can change a camera without changing the course. The same delivery can still succeed while the cargo leaves the shot. Use the existing `motion` command and project MCP tool to inspect that failure in any game.

## Measurement

Read the dynamic center and active view from every verified state in one stage visit. Use the same projection as `moment` and `layout`. The top and left edges are inclusive. The bottom and right edges are exclusive. Points nearer than the camera's near plane are outside. Coordinates refer to the 960×540 agent picture.

Report the longest uninterrupted absence, the closest an on-screen center came to an edge and the largest step between adjacent on-screen centers. Keep the earliest equal result. Never bridge a missing picture. A fixed camera and a moving camera can both produce a large jump, as can a cut. Use the reported picture numbers to inspect the cause. The test covers at most 3,600 intervals and requires every sampled pose.

The measurement describes one projected point. It cannot certify framing of a silhouette, occlusion by scenery or obstruction by a control. Use `sightline`, `layout` and rendered pictures for those questions. No game-specific margin belongs in the engine.

## Sunwake

[Sunwake](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/sunwake/README.md) applies a 60-pixel minimum margin to both tugs and their cargo during pictures 180–520 of the first close crossing. The camera moves toward the chart as a towline stretches. The close setting follows the crew across ports. A second recording reuses the steering, adding a tap of C. Require identical events, score and outcome across the two views.

The water chart samples the actual island and reef positions when generating a course. Base color, tangent-space wave normals and surface roughness are local PNGs. The shared mesh writer accepts named normal and finish textures. Existing callers keep their previous texture names. Hull wakes follow velocity. The water material itself is static. Changing a reef in a generated world requires regenerating the chart to move the painted surf with it.
