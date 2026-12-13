"""Stage the uninterrupted recovery test for filming from the repo root.

python3 -B scenes/body/ten.py
Run the two engine commands this script prints. Save a serial test log
and verify each episode against the camera-free and filmed runs with

cargo test --locked --workspace --test rise -- --test-threads=1 --nocapture > target/rise-series/log
python3 -B scenes/body/ten.py --check target/rise-series/log

To compare cold renders, rerun the film command with a second output
directory and --hashes path. Supply that path as --repeat and the two
PNG directories as --pictures DIR1 DIR2.
"""
from pathlib import Path
import argparse
import hashlib
import re
import shutil

HERE = Path(__file__).parent
HITS = [(72,430),(105,490),(97,580),(66,450),(90,520),
        (121,610),(114,470),(82,540),(128,560),(79,505)]
STAGE = Path("target/rise-series")

# One observer. Keep the standing head and the floor in frame. A gentle
# pan along the runway follows the hips. There are no other camera cuts.
FOLLOW = """rule("watch",w=>{
  const cam=w.view(90)!;
  const hip=w.body(12)!.position;
  const z=cam.target.z+.032*(hip.z+.62-cam.target.z);
  const x=cam.target.x+.032*(hip.x-cam.target.x);
  cam.look({x:x+3.81,y:1.63,z:z+1.63},{x,y:.86,z});
});
"""


def stage():
    rules = STAGE / "film"
    rules.mkdir(exist_ok=True, parents=True)
    source = (HERE / "rise.world").read_text()
    assert source.count("1.shape box 8 0.12 14") == 1
    world = STAGE / "ten.world"
    world.write_text(source.replace("1.shape box 8 0.12 14","1.shape box 8 0.12 34"))
    shutil.copyfile(HERE / "rise.director",world.with_suffix(".director"))
    shutil.copyfile(HERE / "recover/rise.ts",rules / "rise.ts")
    (rules/"follow.ts").write_text(FOLLOW)
    inputs = []
    end = 0
    for i,(rest,force) in enumerate(HITS,1):
        start = end + rest
        end = start + 720
        inputs.extend([f"{start} 2 +force_z={force}",f"{start+15} 2 -force_z"])
        print(f"blow {i:2}, {force} N, start {start:4}, compare tick {end:4}")
    log = STAGE / "hits.log"
    log.write_text("\n".join(inputs)+"\n")
    for mode,path in [("run",HERE/"recover"),("film",rules)]:
        cmd = f"target/debug/eng {mode} {world} --rules {path} --inputs {log} --ticks {end} --hashes {STAGE}/{mode}.hashes"
        if mode=="film":
            cmd += f" --out {STAGE}/pictures --size 960x540"
        print(cmd)
    print(f"cmp {STAGE}/run.hashes {STAGE}/film.hashes")


def verify(log, pictures):
    baseline = (STAGE/"run.hashes").read_text().splitlines()
    movie = pictures.read_text().splitlines()
    assert movie == baseline, "the camera changed the run"
    duration = sum(rest+720 for rest,_ in HITS)
    assert len(baseline) == duration+1
    for i,line in enumerate(baseline):
        assert re.fullmatch(rf"{i} [0-9a-f]{{16}}",line), line
    output = log.read_text()
    assert "test result: ok. 5 passed" in output and "FAILED" not in output
    assert "10/10 recoveries in one world" in output
    rows = [line.split() for line in output.splitlines() if line.startswith("series ")]
    assert len(rows) == len(HITS)
    t = 0
    for i,((wait,force),words) in enumerate(zip(HITS,rows,strict=True),1):
        t += wait+720
        assert words == ["series",str(i),str(force),*baseline[t].split()],(words,baseline[t])
    print(f"{len(movie)} film hashes match the camera-free run and all {len(rows)} test episodes.")


def compare(first, second):
    digest = hashlib.sha256()
    count = 1+sum(rest+720 for rest,_ in HITS)
    assert first.resolve() != second.resolve()
    for folder in (first,second):
        assert len(list(folder.glob("tick_*.png"))) == count, folder
    for i in range(count):
        name = f"tick_{i:06}.png"
        a,b = [(directory/name).read_bytes() for directory in (first,second)]
        assert a.startswith(b"\x89PNG\r\n\x1a\n") and a == b, name
        digest.update(a)
    print(f"{count} PNGs identical. SHA256 {digest.hexdigest()}")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="test log from cargo test --test rise -- --nocapture")
    parser.add_argument("--film", type=Path, default=STAGE/"film.hashes")
    parser.add_argument("--repeat",type=Path,help="second film hash log")
    parser.add_argument("--pictures",nargs=2,type=Path,help="two cold render folders")
    args = parser.parse_args()
    if args.repeat or args.pictures:
        if not (args.check and args.repeat and args.pictures):
            parser.error("use --check, --repeat and --pictures together")
    if args.check:
        verify(args.check,args.film)
        if args.repeat:
            verify(args.check,args.repeat)
            compare(*args.pictures)
    else:
        stage()
