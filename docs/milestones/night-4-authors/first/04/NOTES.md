# Six Suns

Water two distinct trees each day for six days. Press A for apple, S for peach or D for plum, or click a tree or sign. Repeat to undo. Blue outlines and drops show the plan. Flowers and a gold date mark double yield. Press Space or Enter or click the bottom button to commit. At closing, use the same controls to toggle the sales breakdown.

Run these from the room. Each invocation opens a fresh `../server` stdio MCP session in `game/` and uses the same world and rules.

```sh
cd game
python3 -B ../check.py win.log step:360 status
python3 -B ../check.py lose.log step:360 status
```

- **Win** — AS, AS, AS, SD, AD, SD. All three orders turn green with 6 apples, 7 peaches and 5 plums. The banner reads “ORDER FILLED! 18/18 SOLD” and MCP reports `outcome won 18`.
- **Loss** — AD, AS, AS, SD, AD, SD. Six of each fruit leaves the peach order short. The banner reads “MARKET CLOSED! 17/18 SOLD” and MCP reports `outcome lost 17`. The extra plum cannot fill the missing peach order.

Use `film:1` after `status` for one additional tick and a PNG. I checked the opening, water preview, both endings and the totals screen. The guide covers the inputs and replay flow. Button captions can clip without warning, and the guide gives no character width. I widened the footer after checking a preview. Single-frame films exceeded the 40 ms budget during renderer startup.
