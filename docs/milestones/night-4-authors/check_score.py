"""Try to pass off incomplete or edited evidence as a first playable pair."""
import json
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch
import windows
from score import candidates, check, revision, replay
from studio import HERE, ENG, ROOT


def attack():
    original = HERE / "first/01"
    with tempfile.TemporaryDirectory(dir=ROOT / "target") as temp:
        dest = Path(temp)
        rows = [json.loads(row) for row in (original/"wire.jsonl").read_text().splitlines()]
        channels = {row["channel"]: row["launch"]["input"] for row in rows if "launch" in row}
        tape = dest / "wire.jsonl"

        def write(entries):
            tape.write_text("".join(json.dumps(row)+"\n" for row in entries))
            return candidates(dest)

        assert write(rows)
        backdated=[dict(r,ns=1) if "reply" in r and "outcome won" in r["reply"] else r for r in rows]
        for kind,bad in [("backdated reply",backdated),("repeated launch",[rows[0],*rows]),
                         ("response after exit",[*rows,dict(rows[1],ns=rows[-1]["ns"]+10)])]:
            try:
                write(bad)
            except ValueError:
                print(kind,"rejected")
            else:
                raise RuntimeError(kind+" accepted")
        stripped=json.loads(json.dumps(rows))
        for row in stripped:
            if "launch" in row:
                files=row["launch"]["files"]
                files.pop("play.keys",None)
                row["launch"]["revision"]=revision(files)
        assert not write(stripped)
        print("missing play keys rejected")
        assert not write(row for row in rows if channels[row["channel"]] != "lose.log")
        print("one outcome rejected")
        assert not write(dict(row, exit=1) if "exit" in row else row for row in rows)
        print("failed exits rejected")
        for row in rows:
            if "launch" in row and channels[row["channel"]] == "lose.log":
                launch = row["launch"]
                launch["files"]["game.world"] += "\n# other version\n"
                launch["revision"] = revision(launch["files"])
        assert not write(rows)
        print("different versions rejected")
        shutil.copyfile(original/"wire.jsonl", tape)
        game = dest/"game"
        shutil.copytree(original/"game", game)
        check(dest, ENG)
        shutil.copyfile(game/"win.log", game/"lose.log")
        try:
            check(dest, ENG)
        except AssertionError:
            print("swapped recording rejected")
        else:
            raise RuntimeError("swapped recording accepted")


def wrong_window():
    # A self-consistent window capture and replay can still be the
    # wrong run. Simulate both answering with a different state.
    data = json.loads((HERE / "first/01/score.json").read_text())
    for name in ("won","lost"):
        proof = data["observed"][name]
        assert proof["state"] != "feed0000"
    def forged_run(command, **_):
        name = "won" if Path(command[command.index("--inputs")+1]).name == "win.log" else "lost"
        observation = data["observed"][name]
        answer = f'outcome {name} {observation["score"]}\nok tick {observation["ticks"]} hash feed0000\n'
        return windows.sp.CompletedProcess(command, 0, stdout=answer)

    def forged_replay(_, item, program):
        name = next(a for a, record in data["observed"].items() if item["ticks"] == record["ticks"])
        return name, item["score"], item["ticks"], "feed0000"

    with patch.object(windows.sp,"run",forged_run), patch.object(windows,"replay",forged_replay):
        try:
            windows.display("first",1)
        except AssertionError as error:
            assert error.args[0][2] == "feed0000"
            print("window and replay agreeing on the wrong hash rejected")
        else:
            raise RuntimeError("an unauthored window hash passed")


def replay_lines():
    # eng live step and status emit separate replies. A world value ending
    # in "_error" or a caption can contain the word without being an error.
    state = "a20062dcd068291b"
    report = "outcome won 120\n"
    end = f"ok tick 575 hash {state}\n"
    step = report + end
    status = 'value outer_error -2.95\nbutton retry "error count" hovered false\n' + step

    def observe(text, code=0):
        response = windows.sp.CompletedProcess(["eng"], code, stdout=text, stderr="")
        with patch.object(windows.sp, "run", return_value=response):
            return replay(".", dict(input="win.log", ticks=575), ENG)

    assert observe(step + status) == ("won", "120", 575, state)
    print("outer_error and a caption with error in it accepted as data")
    for problem, text, code in [
        ("error line before", "error failed\n" + step + status, 0),
        ("error line during", step + "error failed\n" + status, 0),
        ("error line after", step + status + "error failed\n", 0),
        ("unsuccessful exit", step + status, 1),
        ("no status", step, 0),
        ("extra status", step + status * 2, 0),
        ("wrong tick", (step + status).replace("575", "574"), 0),
        ("different tick", step + status.replace("575", "576"), 0),
        ("short hash", (step + status).replace(state, "feed0000"), 0),
        ("different hash", step + status.replace(state, "0"*16), 0),
        ("different result", step + status.replace("won", "lost"), 0),
        ("different score", step + status.replace("120", "122"), 0),
        ("reversed lines", end + report + status, 0),
    ]:
        try:
            observe(text, code)
        except ValueError:
            print(problem, "rejected")
        else:
            raise AssertionError(problem)


if __name__ == "__main__":
    attack()
    wrong_window()
    replay_lines()
