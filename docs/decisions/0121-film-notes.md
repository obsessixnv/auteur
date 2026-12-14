# 0121 · Review a recorded moment

Provisional, chosen unattended. Ship a local HTML viewer next to A/B reviews. Embed escaped, bounded observation data in the page and use the native PNGs for still pictures. Use the selected WAV clock for real-time playback. This works over a file URL without an account, model, web server, server-side writes or browser storage. At playback speed the browser may skip pictures. Pausing and stepping addresses the original frame.

A browser cannot safely overwrite the game or its director's decisions. A reviewer explicitly exports JSON containing the case, engine, source, baseline and recording digests, the two frame hashes, the comment and an optional normalised point. The project tool verifies the revisions and replay hashes before joining observations to a note. These checks cover state correspondence. They do not authenticate the reviewer or attest to unaltered image files. No comment is a formal director approval.

Test with `python3 -B -m unittest authoring.test_media`. For the browser, open a real review folder and try seek, step, both audio mixes, a pinned comment and an export. Keep the downloaded file outside active source.

Compare player choices separately using `review-takes`. This renders the same current source twice, using two distinct named recordings from a common starting stage. Keep the two input digests and case names in exported notes. Verify both histories and report both sets of controls. The original `review` command still refuses any change to a recording across source versions. A first difference in the cut need not be the first in the entire game.
