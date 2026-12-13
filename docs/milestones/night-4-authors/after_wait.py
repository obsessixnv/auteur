"""Continue only the five unfinished hesitation runs, keeping input fixed.

Confirm each state at the original tick. Keep every held action unchanged
for eleven seconds, including the diver’s ascent. Check the original tail too.
"""
import re
from bindings import terms
from challenge import Trial
from hesitate import shifted
from starts import audit
from studio import HERE

if not __debug__:
    raise RuntimeError("Run with assertions enabled")

rooms = [audit(HERE / "new" / f"{n:02}") for n in range(1,11)]
assert [i for i,row in enumerate(rooms,1) if row[-2]] == [2,5,7,8]
assert [i for i,row in enumerate(rooms,1) if row[-1]] == [2,5,7,8,9]
assert rooms[8][-3] == ["44:check.log/none","59:win.log/won"]
print("First two named launches include Reedlight's four-tick preview at wire line 44")

original = (HERE / "new/d5.txt").read_text()
cases = re.findall(r"^(\d\d) +\d+ P\d+ at .*",original,re.M)
assert len(cases)==10
observed=[]
for line in original.splitlines():
    if "unfinished " not in line or " P" not in line:
        continue
    for d, h in re.findall(r"\+(\d+) unfinished ([\da-f]{16})",line):
        n = int(line[:2])
        game=Trial(n)
        _,_,log = shifted(list(terms(game.game / "win.log")),int(d))
        start=game.winner["ticks"]+int(d)
        then=game.run(log,start)
        assert then["hash"]==h and then["result"]=="playing"
        # Pearl Run's log releases rise thirty ticks after the observed win.
        # Compare leaving that release in place to freezing the held input.
        frozen = "".join(line for line in log.splitlines(True) if int(line.split()[0]) < start)
        assert game.run(frozen,start)["hash"]==h
        later=game.run(frozen,start+660)
        if log != frozen:
            with_release=game.run(log,start+660)
            assert (with_release["result"],with_release["score"])==(later["result"],later["score"])
            print(f"{n:02} +{d} with scheduled release {with_release['hash']} {with_release['result']}")
        if n==4:
            assert later["result"]=="playing" and (later["catches"],later["falls"])==(2,1)
            evidence="two catches and one fall"
        elif n==5:
            assert later["result"]=="won" and later["score"]=="9"
            evidence="nine pearls at home"
        elif n==9:
            assert later["result"]=="playing" and (later["album"],later["goldfinch"])==(2,0)
            evidence="two species, missing goldfinch"
        else:
            raise AssertionError(n)
        print(f"{n:02} +{d} tick {start} {h} -> tick {start+660} {later['hash']} {later['result']}, {evidence}")
        observed.append((n,int(d)))
assert observed==[(4,6),(5,1),(5,3),(5,6),(9,6)]
