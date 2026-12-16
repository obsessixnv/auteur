"""Build from an empty project and check the recorded driving and winching."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))

from authoring.project import Project


def cable(row):
    """Use the native poses of each visible section to reconstruct both ends."""
    lengths={int(k):float(v) for k,v in (s.split("=") for s in row["stretch"].split())}
    poses=row["mounts"].split()
    for i in range(0,len(poses),8):
        ident=int(poses[i])
        if not 20<=ident<30:
            continue
        x,y,z,qx,qy,qz,qw=map(float,poses[i+1:i+8])
        length=lengths[ident]
        dx=-2*(qx*qz+qw*qy)*length
        dy=2*(qw*qx-qy*qz)*length
        dz=-(1-2*(qx*qx+qy*qy))*length
        yield ident,(x,y,z),(x+dx,y+dy,z+dz)


def clearance(a,b):
    # The only change of grade on this part of the road is at station 213.
    for t in (0,1,(-213-a[2])/(b[2]-a[2]) if b[2]!=a[2] else -1):
        if 0<=t<=1:
            y=a[1]+(b[1]-a[1])*t
            z=a[2]+(b[2]-a[2])*t
            yield y-.035-(2.6-.206*max(0,-z-213))


class Saltline(unittest.TestCase):
    def test_from_empty(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)/"North Reach"
            subprocess.run([sys.executable,"-B",HERE/"make.py",folder],check=True,timeout=180)
            checked=subprocess.run([ROOT/"auteur","batch",folder,"--jobs","3"],
                                   text=True,capture_output=True,timeout=360)
            self.assertEqual(checked.returncode,0,checked.stderr+checked.stdout[:900])
            check=json.loads(checked.stdout)
            self.assertTrue(check["passed"])
            results={r["case"]:r for r in check["reports"]}
            expected=dict(rescue=1,crew=1,ease=1,snap=3,wash=2,reset=2,idle=0,timeout=4)
            self.assertEqual(set(results),set(expected))
            for name,end in expected.items():
                case=results[name]
                peaks=case["peaks"]
                self.assertEqual(peaks["end"],end,name)
                self.assertEqual(set(case["physics"]),{"speed","spin"})
                for key,limit in (("speed",36),("spin",10)):
                    metric=case["physics"][key]
                    self.assertTrue(metric["passed"],(name,key))
                    self.assertLessEqual(metric["peak"]["value"],limit)
                    self.assertEqual(metric["samples"],2*(case["ticks"]+1))
                if case["result"]=="won":
                    self.assertEqual(peaks["rescued"],90)
                    self.assertLess(peaks["load"],21000)
                    self.assertGreater(case["score"],1000)
            self.assertEqual(results["idle"]["peaks"]["elapsed"],0)
            self.assertEqual(results["timeout"]["peaks"]["elapsed"],7200)
            self.assertEqual(results["rescue"]["peaks"]["operator"],0)
            self.assertEqual(results["crew"]["peaks"]["operator"],1)
            self.assertGreater(results["ease"]["peaks"]["slack"],.2)
            self.assertGreater(results["snap"]["peaks"]["load"],21000)
            self.assertGreaterEqual(results["snap"]["peaks"]["strain"],7)
            self.assertGreater(results["wash"]["peaks"]["truck_wet"],.95)
            self.assertEqual(results["reset"]["score"],results["rescue"]["score"])
            self.assertEqual(results["reset"]["events"][0],"exit coast retry coast tick 750 local 0")
            self.check_line(folder,Path(work))

    def check_line(self,folder,work):
        game=Project(folder)
        trace=work/"trace"
        game.run("run",["--inputs",folder/"takes/ease.log","--from","1040","--ticks","570",
                         "--trace",trace,"--details","mounted","--hashes",work/"states"],
                 capture_output=True,text=True,timeout=120)
        with trace.open() as stream:
            count=0
            for row in csv.DictReader(stream,delimiter="\t"):
                count+=1
                sections=list(cable(row))
                self.assertEqual([s[0] for s in sections],list(range(20,30)))
                last=None
                for ident,a,b in sections:
                    if last is not None:
                        self.assertLess(max(abs(v-u) for v,u in zip(last,a)),.00005)
                    self.assertGreater(min(clearance(a,b)),.03,(row["tick"],ident))
                    last=b
            self.assertEqual(count,571)


if __name__=="__main__":
    unittest.main()
