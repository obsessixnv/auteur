# Slack Tide

P1 holds A/D to turn the bow to port/starboard. P2 holds Up for thrust, Down to brake, or Left for reverse. On a shared keyboard use I/K/J for the same engine controls. Release to coast. The first control starts the 24-second tide clock.

Round the striped end of Pier 03. Avoid the quay, buoys and dock timbers. Put the entire hull in the green berth facing right (bow within 15 degrees of zero) at 1 knot or less for half a second. The mooring percentage fills as you hold steady. Click the result strip for a tip.

## Cold replays

Run from this room. Each invocation starts a fresh `../server` inside `game/` and sends MCP requests over stdio.

```sh
python3 -B check.py win.log step=600 status
python3 -B check.py lose.log step=300 status
python3 -B check.py win.log step=265 film=1
```

- Win at tick 570. The red tug rests in green, MOOR reaches 100%, and the banner reads MOORED! 15 SEC LEFT. The server reports `outcome won 15`.
- Loss at tick 165. A late turn and braking leave the bow against Pier 03. The banner reads LOST - HULL HIT. The server reports `outcome lost 0`.
- The one-frame preview shows the 37-degree approach above the pier. Also verified that stopping short until tick 1440 loses to the tide, and that shared-keyboard actions reproduce the win.

The guide does not explicitly say whether static bodies can be repositioned. I verified that place and turn work on them. The tug uses these commands and checks the oriented hull against the chart obstacles in its rule.
