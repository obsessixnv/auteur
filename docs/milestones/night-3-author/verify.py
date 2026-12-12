"""Run from games/skywire with eng on PATH. All engine access uses MCP."""
import json
import re
from pathlib import Path
from client import Session


def call(game, name, **args):
    reply = game.tool(name, **args)
    result = "\n".join(b["text"] for b in reply["content"] if b["type"] == "text")
    if reply.get("isError") or "error " in result or "FAIL" in result:
        raise RuntimeError(result)
    return result


def state(game, tick, amber, blue, caught, outcome=None):
    raw = call(game, "status")
    values = {k: float(v) for k, v in re.findall(r"^value (\w+) (\S+)", raw, re.M)}
    mark = re.search(r"^ok tick (\d+) hash (\w+)", raw, re.M)
    assert mark and int(mark[1]) == tick, raw
    assert (values["period"], values["beats"], values["margin"]) == (180, 6, 0.16), raw
    assert (values["amber"], values["blue"], values["caught"]) == (amber, blue, caught), raw
    assert values["miss"] == (1 if outcome == "lost" else 0), raw
    assert values["seconds"] == (0 if outcome else 3 - tick % 180 // 60), raw
    expected = [] if outcome is None else [f"{outcome} {caught}"]
    assert re.findall(r"^outcome (.*)", raw, re.M) == expected, raw
    return mark[2]


def position(game, body):
    raw = call(game, "body", id=body)
    line = re.search(r"^position (\[.*\])", raw, re.M)
    assert line, raw
    return json.loads(line[1])


def step(game, count):
    call(game, "step", ticks=count)


def filtered(name, predicate):
    src = Path("duet.log").read_text().splitlines()
    assert [s for s in src if predicate(*s.split())] == Path(name + ".log").read_text().splitlines()


def run():
    if not __debug__:
        raise RuntimeError("Run without -O so every assertion executes")
    for number, name in (("1", "amber"), ("2", "blue")):
        filtered(name, lambda t, p, a: p == number)
        filtered(name + "-finish", lambda t, p, a: int(t) < 900 or p == number)
    filtered("partial", lambda t, p, a: int(t) < 900)
    route = [(2, 1), (-2, -1), (1, 0), (-1, -2), (2, -1), (-2, 1)]
    targets = [(0, 2.25), (-3, -2.625), (3, 0.375),
               (0, -2.25), (3, -0.375), (-3, -1.875)]
    with Session("duet.log") as g:
        state(g, 0, 0, 0, 0)
        for i, ((a, b), (x, y)) in enumerate(zip(route, targets)):
            step(g, 179)
            boundary = (i + 1) * 180
            state(g, boundary - 1, a, b, i)
            assert position(g, 10) == [-6, a * 1.5, 0]
            assert position(g, 11) == [6, b * 1.5, 0]
            assert position(g, 111 + 2 * x) == [x, y, 0]
            assert position(g, 200) == [x + 0.46, y, 0.3]
            assert position(g, 304)[2] == 0
            step(g, 1)
            final = state(g, boundary, a, b, i + 1, "won" if i == 5 else None)
            print(f"duet       tick {boundary:4}   pilots {a:2} {b:2}   rings {i+1}   {final}")
        step(g, 60)
        assert state(g, 1140, -2, 1, 6, "won") == final
    for log in ["duet", "keyboard"]:
        with Session(log + ".log") as g:
            step(g, 1080)
            assert state(g, 1080, -2, 1, 6, "won") == final
            print(f"{log:12}  won 6   hash {final}")
    for log, a, b in [("amber", 2, 0), ("blue", 0, 1), (None, 0, 0), ("late", 2, 0)]:
        with Session(log + ".log" if log else None) as g:
            step(g, 179)
            state(g, 179, a, b, 0)
            step(g, 1)
            loss = state(g, 180, a, b, 0, "lost")
            assert position(g, 306)[2] == 0
            step(g, 900)
            assert state(g, 1080, a, b, 0, "lost") == loss
            print(f"{log or 'idle':12} lost 0   hash {loss}")
    for log, a, b in [("partial", 2, -1), ("amber-finish", -2, -1), ("blue-finish", 2, 1)]:
        with Session(log + ".log") as g:
            step(g, 1079)
            state(g, 1079, a, b, 5)
            step(g, 1)
            loss = state(g, 1080, a, b, 5, "lost")
            print(f"{log:12} lost 5   hash {loss}")
    with Session("last.log") as g:
        step(g, 179)
        state(g, 179, 2, 0, 0)
        step(g, 1)
        state(g, 180, 2, 1, 1)
        step(g, 180)
        state(g, 360, 2, 1, 1, "lost")
        print("last         caught ring 1 with tick 179 input, lost 1 on the next beat")
    with Session("hold.log") as g:
        step(g, 68)
        state(g, 68, 1, -1, 0)
        step(g, 3)
        state(g, 71, 2, -2, 0)
        step(g, 5)
        state(g, 76, 2, -2, 0)
        step(g, 104)
        state(g, 180, 2, -2, 0, "lost")
        print("hold         held, repeated and opposing keys respect the five stops")
    print("All checks passed.")


if __name__ == "__main__":
    run()
