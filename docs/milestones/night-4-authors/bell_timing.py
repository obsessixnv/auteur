"""Vary the timing of both flippers using ordinary Bell Tower inputs.

Rows and columns are independent offsets in ticks. Neither the launch
time nor how long a flipper is held changes. Also follow the three
unfinished hesitation checks for eleven seconds without new input.
"""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from bindings import terms
from hesitate import shifted
from mechanics import games


def main():
    with games(10) as (_, game):
        rows = list(terms(game.game / "win.log"))
        n = game.winner["ticks"]
        assert n == 349
        offsets = range(-6, 7)

        def timing(right, left):
            delay = {"launch":0, "right":right, "left":left}
            return "".join(f"{int(t)+delay[action[1:]]} {p} {action}\n" for t,p,action in rows)

        for d in (1, 3, 6):
            _, _, order = shifted(rows, d)
            assert order == timing(d, d)
            assert max(int(s.split()[0]) for s in order.splitlines()) < n+d
            a, b = game.observe(order, [n+d, n+d+660]).values()
            assert a["outcome"] == "playing"
            print(f"+{d} tick {n+d} {a['hash']} {a['outcome']} -> tick {n+d+660} {b['hash']}",
                  b["outcome"], "bells", int(b["bells"]), "balls left", int(b["balls"]), flush=True)

        def play(pair):
            r,l = pair
            observed = game.run(timing(r,l), n+660)
            if observed["result"] == "won":
                assert observed["bells"] == 3 and observed["balls"] == 3
                return pair, "W"
            assert observed["result"] == "playing" and observed["bells"] < 3
            return pair, str(int(observed["bells"]))

        print("Rows shift the right flipper, columns the left. Ticks at 60 Hz. W = won, digits = bells.")
        print("    ", " ".join(f"{v:2d}" for v in offsets))
        with ThreadPoolExecutor(max_workers=4) as pool:
            board = dict(pool.map(play, product(offsets, repeat=2)))
        assert board[0,0] == "W" and len(board) == 169
        for r in offsets:
            print(f"{r:3d} ", " ".join(f"{board[r,l]:>2}" for l in offsets))
        print("Wins by tick", n+660, list(board.values()).count("W"), "/", len(board))
        print("Winning right offsets", sorted({r for (r, l), value in board.items() if value == "W"}))
        print("Winning left offsets", sorted({l for (r, l), value in board.items() if value == "W"}))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
