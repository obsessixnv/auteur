# 0020. Put the existing host and client in separate windows

12 December 2026. **provisional, chosen unattended**. Local sockets
and gamepad support were requested by the director.

Run these from two terminals. Give focus to the keyboard player's window.

```sh
eng host scenes/local.world --rules scenes/local_rules
eng join
```

The blue ball uses the host's right arrow, the orange ball the guest's
left stick. Cross the white line in both lanes. Escape in either window
ends the pair. For a recorded test add `--for 180 --inputs scenes/local_host.log
--record combined.log` to host and `--inputs scenes/local_join.log` to join.

* The port defaults to 43179. Each command accepts `--port N`, never an
  address. Both ends are bound to 127.0.0.1. Port zero on the host
  asks the OS for a free port, printed on startup. A single guest joins.
  No discovery or external services. TCP carries bounded length-prefixed
  messages. The test link in 0014 continues to use Lightyear.
* The window setup carries the host's world, view and key table. Use
  `--keys FILE` on join to override. The simulation starts when the
  second window signals readiness. Each window reads player 1 of its
  own input log and merges its own controls. Host and Client from 0014
  reassign the guest to player 2. Only the host runs rules, and only the
  host records the combined log. As in 0015 the windows can run at
  different rates. A replay uses that combined log.
* During play the client predicts its own body. At exit the host sends
  the final tick after all its edits. The guest shows that exact tick
  and acknowledges it, with an eight-second budget. The host reports
  its own hash. An abrupt disconnection can end a session without that
  final handshake.
* `--pad 0` through `--pad 3` chooses a device. `--pad off` disables it.
  Defaults are off on host and 0 on join and solo play. This lets two
  people share a keyboard and a single controller. Linux reads the
  joystick API at `/dev/input/jsN`. Windows uses system XInput. The Bevy
  gilrs backend was unavailable in the local crate cache. No crate was
  downloaded. Other platforms have keyboard support only.

A game's key table can bind the controls below directly. Otherwise they
act as these keys. Sticks are digital outside a dead zone of 12,000.

| Control name | Default key |
| --- | --- |
| `pad_left`, `pad_right`, `pad_up`, `pad_down` | Arrows |
| `pad_south`, `pad_east`, `pad_west`, `pad_north` | Space, Q, E, 1 |
| `pad_start` | Enter |

On Linux the layout assumes stick axes 0 and 1, hat axes 6 and 7, face
buttons 0 through 3 and Start at 7. A device with another mapping may
need an adapter. Testing used generated input events and a real pair of
windows, with no physical gamepad available.

To undo the transport choice replace `net::local` behind `Line`.
To change the handshake or default port edit `play::together`.
To change the gamepad backend or mapping replace `play::controller`.
