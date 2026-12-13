# Six Sunsets

Collect at least six apples, six pears and six plums by the sixth harvest. Choose two different trees each day. Each gives one fruit, or two if you watered it yesterday. Blue drops show your allocation. The buttons show today's yields.

Press A, S or D for apple, pear or plum. Press again to undo. Space or Enter picks the fruit and advances the day. Press R after closing to replay. Mouse buttons work too.

## Reproduce

From `game/`, start `../server win.log` and `../server lose.log` in separate fresh processes. For each, use the guide's MCP handshake, then call `step {"ticks":550}`, `film {"ticks":1}` and `status {}`. The last pick is at tick 520. The picture shows tick 551.

| Recording | Daily pairs, then Space each day | Result | Crates in order |
|---|---|---|---|
| win.log | AS AS AD AD SD SD | won 20, ORDER FILLED! | 7, 6, 7 |
| lose.log | AS SD AD AS SD AD | lost 17, ORDER SHORT! | 5, 6, 6 |

Both views show MARKET CLOSED and PLAY AGAIN. I also checked replay, mouse selection, undo, early picking and the two-bucket limit.

## Authoring notes

The crates cast shadows over the hint until I moved its panel closer to the camera. One-frame previews flagged the documented warmup cost. A useful addition to the guide would be a projection example. For this straight-on camera, one pixel at depth z spans (24 - z) / 960 metres. That kept the crates aligned with the screen buttons.
