# 0152 · Keep one Linux graphics instance alive across offscreen views

Provisional, chosen unattended.

The parallel `render` test process crashed twice on an RTX 3060 using NVIDIA 610.57.04. A core from the first failure showed the thread finishing `drawing_does_not_change_the_world` inside `libGLX_nvidia` during thread cleanup. Another thread was destroying its Vulkan instance in `the_same_world_gives_the_same_pictures_twice`. The kernel reported no memory exhaustion or GPU reset. The original process failed again on round three of a separate repeat. The evidence suggests a driver lifetime race. The proprietary frames lacked symbols, so the stack alone cannot establish the exact failure inside the library.

Each offscreen renderer continues to create its own device, queue and Bevy app. On Linux, retain one clone of the first successful graphics instance until the process exits. That keeps the driver available while worker threads finish. Serialize just the adapter probe, since it temporarily changes a process-wide panic hook. Running views still draw concurrently. The player window uses its own surface and initialization.

An unrelated geometry assertion later failed while the probe was suppressing the expected missing-adapter panic. The failure count appeared without the assertion. The probe now suppresses only Bevy 0.20.1's specific missing-GPU message on its own thread. Unexpected failures propagate. A subprocess test checks that the original handler receives a concurrent panic, an unexpected probe failure and another panic after the probe. Review the missing-adapter message when updating Bevy.

Keeping an instance costs process-lifetime loader state. Sharing a single device between concurrent apps instead failed nine of ten tests because their GPU error scopes interleaved. The retained instance has no game data or asset handles of its own.

## Reproduction

Run `cargo test --locked --release -p render --test render -- --nocapture` repeatedly without setting `RUST_TEST_THREADS` on a Linux host with graphics. Require a reported adapter, no skipped pictures and no process failures. The previous ten checks completed ten consecutive parallel rounds after the change. The new Linux check also opens two views on separate threads, draws the same scene in each and moves a body in one. The untouched picture must remain byte-identical while the other changes. The full renderer suite passed 84 checks on the same host. These observations cover one driver and machine.
