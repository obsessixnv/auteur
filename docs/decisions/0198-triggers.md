# 0198. Record trigger pressure through named actions

Provisional, chosen unattended.

Both controller paths already supply sticks and shoulder buttons. To let a rule react to the pressure on a separate trigger, bind `pad_l2` or `pad_r2` in `play.keys`. Both bindings are optional. An unmapped trigger is silent. The input log keeps the resulting action and player number, independent of the device.

## Mapping

Use the trigger bytes from [XInput](https://learn.microsoft.com/en-us/windows/win32/api/xinput/ns-xinput-xinput_gamepad) on Windows. The existing Xbox-style [Linux joystick](https://docs.kernel.org/input/joydev/joystick-api.html) mapping expects left and right triggers on axes 2 and 5, with a released value of −32767 and a full press of 32767. Round each signed sample to the nearest byte. Accept the negative endpoint −32768 as released. A default controller, a disconnected device and an unseen axis all give zero. Initial events have the same meaning as later events.

Use a soft stop of 30 on both paths. Pressure at or below this is silent. Above it, the remaining range maps linearly to 1000 with nearest rounding. Negative bindings invert the sign, as for both sticks. A held key can still supply an action while its trigger is at rest. Use separate action names if a rule needs to distinguish digital input from pressure.

This mapping assumes two independent axes on Linux. A pad with a differently assigned or shared trigger axis needs a remapping before use. The engine does not infer a layout from a device name.

## Checks

Run `cargo test --locked --release -p cli --bin eng play::controller`. The two platform decoders receive an opposing sweep covering every pair of complementary bytes. Check the dead zone, endpoints, negative bindings, split players, keyboard fallback, silent legacy maps and exact restoration of the pressure and release through the input log. These checks inject event data in software. They do not measure a particular controller's physical range.
