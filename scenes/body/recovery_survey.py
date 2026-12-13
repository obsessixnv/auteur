"""Report recovery at tick 440 over the original grids and 200 new starts.

Build with cargo build --locked --workspace --example rise. Run this from
the repository root. WORKERS sets the number of simultaneous worlds.
The short runs do not count as successes for A4. Only --test rise measures
the full ten seconds and continuous support in each complete episode.
"""
from itertools import product
from pathlib import Path
import os
import subprocess as sp


def grid(loads, offsets, yaws, extra=""):
    return [f"440 {force} z={z} turn={a}{extra}" for force,z,a in product(loads,offsets,yaws)]


def sets():
    return {
        "straight": [f"440 {f}" for f in range(420,621)],
        "small turns": grid([490,520],[0,.85,1.9,3,4.7],[0,.002,.006,.015,.025,.05,.1,-.03]),
        "wider turns": grid([580,535,610],[.8,1.6,2.4,3.2,4,4.7],
                            [-.15,-.075,0,.03,.05,.08,.105,.15,.18,.2]),
        "long floor": grid([450,520,610,470,540,560,505],[2.5,4.2,6.1,7.8,9.3],
                           [0,.05,.1,.15,.2,.26,-.1,-.2]," runway=34"),
        # No random library or search over seeds. Vary all three coordinates.
        "extra starts": [
            f"440 {430+17*i%181} z={53*i%997/100:.2f} turn={((83*i+37)%501-250)/1000:.3f} runway=34"
            for i in range(200)],
    }


def results(cases, file):
    rows = {}
    for line in file.read_text().splitlines():
        w = line.split()
        i = int(w[0])
        assert len(w)==22 and i not in rows
        rows[i] = w
    assert sorted(rows) == list(range(sum(map(len,cases.values()))))
    n = 0
    for name, items in cases.items():
        failed = []
        for case in items:
            r = rows[n]
            n += 1
            assert int(r[2]) == int(case.split()[1])
            # Chest, pitch, peak joint violation, unsupported ticks,
            # both soles touching, maximum anchor separation.
            if not (float(r[8]) >= 1.22 and abs(float(r[10])) < .25 and float(r[17]) < .01
                    and int(r[19]) == 0 and r[20] == "true" and float(r[21]) < .01):
                failed.append(f"{case}   chest {r[8]} pitch {r[10]} limit {r[17]} free {r[19]} feet {r[20]} gap {r[21]}")
        print(f"{name} {len(items)-len(failed)}/{len(items)}")
        for miss in failed:
            print(miss)


def main():
    cases = sets()
    text = "".join(case+"\n" for items in cases.values() for case in items)
    path = Path("target/recovery-survey.txt")
    env = dict(os.environ, WORKERS=os.environ.get("WORKERS","4"), TRACE="0")
    env.pop("FOLLOW",None)
    with path.open("w") as out:
        sp.run(["target/debug/examples/rise"],input=text,text=True,stdout=out,check=True,
               env=env)
    results(cases,path)


if __name__=="__main__":
    main()
