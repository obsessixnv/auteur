"""Exercise the motion scoring code directly with deliberately false evidence."""
from pathlib import Path
import random
import tempfile
from types import SimpleNamespace
import measure
from courses import Board


def track(cadence,dz,mode):
    rows = []
    for t in range(1,370):
        stride,phase = divmod(t,cadence)
        contact = phase<cadence-7
        a = int(contact and (mode=="hops" or stride%2==0))
        b = int(contact and (mode=="hops" or stride%2==1))
        x = .001*t if mode!="sideways" else dz*t
        z = dz*t if mode!="sideways" else 0
        rows.append(dict(t=t,px=x,pz=z,left=a,right=b,lsole=.06*(1-a),rsole=.06*(1-b),
                         lz=dz*t,rz=dz*t))
    return rows


def rail(length):
    # Both soles are in contact even as they slide straight up the riser.
    boards = [Board(-2,.6,0,0,0),Board(.6,1.59,.30,.30,0),
              Board(1.59,3.21,.30,.734078,15),Board(3.21,9,.734078,.734078,0)]
    rows = []
    for i,b in enumerate(boards,1):
        for k in range(length):
            z = b.start+.1+(b.end-b.start-.2)*k/length
            h = b.low+(b.high-b.low)*k/length
            rows.append(dict(t=len(rows)+1,px=.25*k/length,left=i,right=i,
                             lsole=h,rsole=h,lz=z,rz=z,lboards=1<<i,rboards=1<<i))
    return rows,boards


def main():
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        trial = SimpleNamespace(origin=(0.,0.,0.),path=Path(tmp))
        (trial.path/"play.log").write_text("1 1 +forward\n150 1 +left\n206 1 -left\n")
        accepted = []
        rejected = []
        for seed in range(64601,64621):
            rng = random.Random(seed)
            cadence = rng.randint(17,25)
            dz = rng.uniform(.026,.034)
            measure.sprint(trial,track(cadence,dz,"run"),[],None)
            rows,boards = rail(rng.randint(80,132))
            for kind,check,data in [("hops",measure.sprint,track(cadence,dz,"hops")),
                                    ("sideways",measure.sprint,track(cadence,dz,"sideways")),
                                    ("rail",measure.ascent,rows)]:
                try:
                    info = check(trial,data,boards,None)
                    accepted.append((seed,kind))
                    print(seed,kind,"false pass",info)
                except ValueError as err:
                    print(seed,kind,"rejected",err)
                    rejected.append((seed,kind))
        print("20 controls accepted,",len(rejected),"rejected,",len(accepted),"false passes")
        if accepted:
            raise SystemExit(1)


if __name__=="__main__":
    main()
