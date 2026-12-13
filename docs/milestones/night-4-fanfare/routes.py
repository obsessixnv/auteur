"""Counterexamples from the independent review and perturbations of ordinary input."""
from build import HERE, OUT, build
from bindings import terms
from mechanics import Game

WIN = 1160
LOSS = 599


# Freeze measured checkpoints so two windows agreeing with each
# other on an incorrect outcome is still a failure.
CHECKS = [
    ("win", WIN, "won", "600", "178024f373837ccc"),
    ("lose", LOSS, "lost", "250", "05f0c619876fb536"),
    ("short", 464, "lost", "100", "fbbe7ede932b695d"),
]


def log(events):
    return "".join(f"{tick} {seat} {edge}\n" for tick,seat,edge in sorted(events))


class Flight(Game):
    def __init__(self, path, finish=WIN):
        # The course has no author score. Check the original two proofs'
        # tick and score targets independently of the new state hashes.
        self.game = path
        self.win = (path/"win.log").read_text()
        self.loss = (path/"lose.log").read_text()
        self.events = [(int(t),int(p),key) for t,p,key in terms(path/"win.log")]
        # The two seats overlap. Match each release to the preceding
        # press from that player, then order pairs by the start time.
        self.pairs = []
        for seat in (1,2):
            events = [event for event in self.events if event[1]==seat]
            self.pairs.extend(zip(events[::2],events[1::2],strict=True))
        self.pairs.sort()
        assert len(self.pairs)==10
        for (start,p,key),(end,q,release) in self.pairs:
            assert p==q and start<end and release=="-"+key[1:]
        self.winner = {"ticks": finish, "state": self.run(self.win,finish)["hash"]}
        self.loser = {"ticks": LOSS, "state": self.run(self.loss,LOSS)["hash"]}

    def crew(self, *holds):
        keys = [event for event in self.events if event[1]==1]
        for start,end in holds:
            keys.extend([(start,2,"+haul"), (end,2,"-haul")])
        return log(keys)

    def removed(self, index):
        return log(row for i,pair in enumerate(self.pairs) if i!=index for row in pair)

    def shifted(self, pilot, crew):
        # Keep the launch and the full duration of every action fixed.
        return log((t+(0 if i==0 else pilot if p==1 else crew),p,key)
                   for i,pair in enumerate(self.pairs) for t,p,key in pair)

    def routes(self):
        return dict(win=self.win, lose=self.loss, short=self.crew((61,82)),
                    two=self.crew((61,79),(915,934)), long=self.crew((61,100)),
                    idle=self.crew(), fixed=self.crew((61,1161)),
                    bridge=self.without("vent"), truss=(HERE/"truss.log").read_text())


def outcome(state):
    return (state["result"],state["score"],int(state["gates"]),
            int(state["bells"]),int(state["hit"]))


def first_end(flight, data):
    lo,hi = 0,WIN
    result = flight.run(data,hi)
    assert result["result"] in ("won","lost")
    while hi>lo+1:
        mid=(lo+hi)//2
        if flight.run(data,mid)["result"] == "playing":
            lo=mid
        else:
            hi=mid
    states = flight.observe(data, [lo,hi,hi+1])
    assert states[lo]["outcome"]=="playing"
    assert states[hi]["outcome"]==states[hi+1]["outcome"]==result["result"]
    return hi, states[hi]["hash"]


if __name__ == "__main__":
    flight = Flight(build())
    print("game", flight.game.relative_to(OUT))
    for name,data in flight.routes().items():
        s=flight.run(data, WIN)
        print(name, *outcome(s), s["hash"], flush=True)
    print("Missed bell", *first_end(flight, flight.routes()["short"]))
