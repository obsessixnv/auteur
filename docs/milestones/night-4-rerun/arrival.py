"""Put the same pause between local windows in three builds of the engine.

Run on Linux from the top of the repository with a working display. Supply
the executables from bdc63a1, f06d633 and 8d3b7ed, in that order. Forward the
initial window setup immediately. Hold the first world response for 4.5s.
Both directions preserve every byte and its order. There is no remote address.
"""
import asyncio as io
from contextlib import asynccontextmanager
from pathlib import Path
import re
import sys
import tempfile


LOCAL = "127.0.0.1"
PIPED = {"stdout": io.subprocess.PIPE, "stderr": io.subprocess.PIPE}
GAME = ["scenes/local.world", "--rules", "scenes/local_rules"]
WINDOW = ["--size", "400x225", "--pad", "off"]


async def pipe(source, dest, first=None):
    while chunk := await source.read(65536):
        dest.write(chunk)
        await dest.drain()
        if first:
            first.set()
    if dest.can_write_eof():
        dest.write_eof()


async def connection(reader, writer, port, delay):
    receive, send = await io.open_connection(LOCAL, port)
    try:
        # The lobby sends a length-prefixed description before play starts.
        head = await receive.readexactly(4)
        length = int.from_bytes(head, "big")
        assert 0 < length <= 16 * 1024 * 1024
        writer.write(head + await receive.readexactly(length))
        await writer.drain()
        active = io.Event()

        async def hold():
            await active.wait()
            if delay:
                await io.sleep(delay)
            await pipe(receive, writer)

        await io.gather(pipe(reader, send, first=active), hold())
    finally:
        send.close()
        writer.close()


@asynccontextmanager
async def window(engine, *args):
    proc = await io.create_subprocess_exec(engine, *args, *WINDOW, **PIPED)
    try:
        yield proc
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()


async def session(binary, tag, delay, record):
    async with window(binary, "host", *GAME, "--port", "0", "--for", "180",
                      "--record", record, "--inputs", "scenes/local_host.log") as host:
        first = (await host.stdout.readline()).decode().strip()
        match = re.fullmatch(r"listening 127\.0\.0\.1:(\d+)", first)
        assert match, first
        transfer = []

        def accept(reader, writer):
            transfer.append(io.create_task(connection(reader, writer, int(match[1]), delay)))

        async with await io.start_server(accept, LOCAL, 0) as listener:
            port = str(listener.sockets[0].getsockname()[1])
            async with window(binary, "join", "--port", port,
                              "--inputs", "scenes/local_join.log") as join:
                a, b = await io.gather(host.communicate(), join.communicate())
                assert len(transfer) == 1
                await transfer[0]
                left, right = a[0].decode(), b[0].decode()
                print(tag, delay, "seconds", host.returncode, join.returncode, flush=True)
                print("host\n" + left.strip() + "\njoin\n" + right.strip(), flush=True)
                if a[1] or b[1]:
                    print("stderr", a[1], b[1], flush=True)
                assert a[1] == b""
                assert b[1] == (b"local player 2 of 2\n" if tag == "8d3b7ed" else b"")
                assert host.returncode == join.returncode == 0
    inputs = [line for line in record.read_text().splitlines() if line and not line.startswith("#")]
    print("recorded", inputs, flush=True)
    assert "ok tick 180 from host" in right
    assert left.split("ok tick")[0] == right.split("ok tick")[0]
    end = re.search(r"ok tick 180 hash ([a-f0-9]{16})", left)[1]
    result = await io.create_subprocess_exec(binary, "live", *GAME, "--inputs", record,
                                             stdin=io.subprocess.PIPE, **PIPED)
    try:
        answer, errors = await result.communicate(b"step 180\nstatus\nquit\n")
        assert not errors, errors
    finally:
        if result.returncode is None:
            result.kill()
            await result.wait()
    assert result.returncode == 0 and f"ok tick 180 hash {end}" in answer.decode()
    assert ("outcome won 2" in left) == ("outcome won 2" in answer.decode())
    print("replay", end, flush=True)
    return end, inputs, left, right


async def main():
    if len(sys.argv) != 4 or not __debug__:
        raise SystemExit("Supply three executables and enable assertions")
    cases = {}
    with tempfile.TemporaryDirectory(dir="target") as folder:
        for binary, rev in zip(sys.argv[1:], ("bdc63a1", "f06d633", "8d3b7ed")):
            for delay in (0, 4.5):
                log = Path(folder) / f"{rev}-{delay}.log"
                async with io.timeout(120):
                    cases[rev, delay] = await session(Path(binary).resolve(), rev, delay, log)
    failed = []
    for (rev, delay), (final, inputs, host, guest) in cases.items():
        if rev == "8d3b7ed":
            assert final == "47f530fa2b699855" and final in guest
            assert inputs == ["0 1 +session_players=2 +x", "0 2 +x=-1", "32 1 -x", "32 2 -x"]
        elif "outcome won 2" not in host:
            failed.append((rev, delay))
            assert final == "7081aaea3e09cc7d" and inputs == ["0 1 +x", "32 1 -x"]
            assert "player 2 body 12 position [2.0," in host
            continue
        assert "outcome won 2" in host and "player 2 body 12 position [-0." in host
    print("missing guest controls", failed)
    assert ("bdc63a1", 4.5) in failed
    print("current guest actions, win and host hash preserved through the pause")


if __name__ == "__main__":
    io.run(main())
