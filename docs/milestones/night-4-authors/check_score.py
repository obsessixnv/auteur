"""Try to pass off incomplete or edited evidence as a first playable pair."""
import json
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch
import windows
from score import candidates, check, revision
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


if __name__ == "__main__":
    attack()
    wrong_window()
