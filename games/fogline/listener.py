"""Echo Fogline's stereo calls through an Auteur player-mcp stdio server."""
import argparse
from array import array
import base64
import io
import json
import subprocess
import sys
import wave


def listen(payload, reverse):
    with wave.open(io.BytesIO(payload), "rb") as wav:
        if wav.getparams()[:3] != (2, 2, 48000):
            raise ValueError("Expected 48 kHz stereo PCM16")
        samples = array("h", wav.readframes(wav.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    if reverse:
        samples[::2], samples[1::2] = samples[1::2], samples[::2]

    # The channel difference cancels centered signals. A call peaks near
    # 9,000 RMS. Ignore quieter echoes and 250 ms of decay after each attack.
    notes = []
    for i in range(0, len(samples), 1600):
        picture = i//1600
        if notes and picture-notes[-1][0] < 15:
            continue
        left, right = samples[i:i+1600:2], samples[i+1:i+1600:2]
        energy = sum((x-y)**2 for x, y in zip(left, right))
        if energy >= 800*6000**2:
            side = "a" if sum(x*x for x in left) > sum(y*y for y in right) else "d"
            notes.append((picture, side))
    return notes


def play(server, wait, reverse):
    number = 0

    def request(method, **params):
        nonlocal number
        number += 1
        query = dict(jsonrpc="2.0", id=number, method=method, params=params)
        print(json.dumps(query), file=server.stdin, flush=True)
        line = server.stdout.readline()
        if not line:
            raise RuntimeError("The player server closed before replying")
        reply = json.loads(line)
        if reply.get("id") != number or "error" in reply:
            raise RuntimeError(reply.get("error", "Unexpected reply ID"))
        return reply["result"]

    def move(name, **args):
        result = request("tools/call", name=name, arguments=args)
        if result.get("isError"):
            raise RuntimeError(result["content"][0]["text"])
        if name == "finish":
            print(result["content"][0]["text"])
            return
        for item in result["content"]:
            if item["type"] == "audio" and item["mimeType"] == "audio/wav":
                return base64.b64decode(item["data"], validate=True)
        raise RuntimeError("No WAV received. Start player-mcp with --keyboard --audio")

    request("initialize", protocolVersion="2025-06-18", capabilities={},
            clientInfo={"name": "fogline-listener", "version": "1"})
    print(json.dumps(dict(jsonrpc="2.0", method="notifications/initialized")),
          file=server.stdin, flush=True)
    move("wait", ticks=wait)
    sound = move("tap", keys=["enter"], ticks=180)
    notes = listen(sound, reverse)
    if not notes:
        raise RuntimeError("No opening bells detected")
    while notes:
        print("Heard", len(notes), "bells (relative picture, key)", notes, flush=True)
        for i, (_, key) in enumerate(notes):
            sound = move("tap", keys=[key], ticks=180 if i+1 == len(notes) else 12)
        # Both endings have centered chords and no further calls.
        notes = listen(sound, reverse)
    move("finish")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait", type=int, default=2, help="Ticks before starting (1–600)")
    parser.add_argument("--reverse", action="store_true", help="Swap the incoming stereo channels")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="Command to launch the player server")
    args = parser.parse_args()
    if not args.command or not 1 <= args.wait <= 600:
        parser.error("Use a wait of 1–600 ticks and supply the player-mcp command")
    with subprocess.Popen(args.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as server:
        try:
            play(server, args.wait, args.reverse)
        finally:
            server.stdin.close()
        if server.wait(timeout=30):
            raise RuntimeError("The player server exited with an error")
