"""Build from an empty project and check the recorded driving and winching."""
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))

from authoring.project import Project
from authoring.sightline import project
from games.saltline import braking, line_check
from games.saltline.line_check import SECTIONS, cable, clearance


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
            expected=dict(rescue=1,cab=1,crew=1,ease=1,snap=3,wash=2,reset=2,idle=0,timeout=4,
                          overrun=3,recover=1)
            self.assertEqual(set(results),set(expected))
            for name,end in expected.items():
                case=results[name]
                peaks=case["peaks"]
                self.assertEqual(peaks["end"],end,name)
                self.assertEqual(peaks["loose"],int(name in ("overrun","recover","snap")),name)
                self.assertEqual(set(case["physics"]),{"speed","spin"})
                for key,limit in (("speed",36),("spin",10)):
                    metric=case["physics"][key]
                    self.assertTrue(metric["passed"],(name,key))
                    self.assertLessEqual(metric["peak"]["value"],limit)
                    self.assertEqual(metric["samples"],2*(case["ticks"]+1))
                if case["result"]=="won":
                    self.assertEqual(peaks["rescued"],90)
                    if name=="recover":
                        # The previous driver already survived one overload.
                        self.assertGreater(peaks["load"],21000)
                        self.assertLess(peaks["strain"],7)
                    else:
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
            self.assertEqual(results["cab"]["score"],results["rescue"]["score"])
            game=Project(folder)
            traces=self.check_deployment(game,Path(work))
            self.check_alarm(game,traces)
            self.check_cab(traces)
            self.check_line(folder,Path(work))
            self.check_drivers(game,Path(work))

    def check_deployment(self,game,work):
        def replay(name):
            case=game.cases[name]
            trace=work/f"{name}.tsv"
            game.run("run",["--inputs",game.root/case["inputs"],"--ticks",str(case["ticks"]),
                            "--trace",trace,"--details","mounted","--hashes",work/f"{name}.states"],
                     capture_output=True,timeout=120)
            return name,trace

        with ThreadPoolExecutor(3) as pool:
            traces=dict(pool.map(replay,game.cases))
        fronts=line_check.noses(game.root)
        for name,trace in traces.items():
            count=hooked=0
            stretch=0
            with trace.open() as stream:
                for row in csv.DictReader(stream,delimiter="\t"):
                    tick=int(row["tick"])
                    where=(name,tick)
                    self.assertEqual(tick,count,where)
                    count+=1
                    values=dict(pair.split("=") for pair in row["values"].split())
                    parts=list(cable(row))
                    if values["hooked"]=="0":
                        self.assertFalse(parts,where)
                        continue
                    hooked+=1
                    self.assertEqual([k for k,_,_ in parts],SECTIONS,where)
                    m=line_check.measure(row,parts,fronts)
                    paid=float(values["length"])
                    # Above the rest length the spring stretches between the
                    # sockets. A loose line has to show every metre paid out.
                    extension=max(0,m["chord"]-paid)
                    stretch=max(stretch,extension)
                    self.assertLess(abs(m["drawn"]-paid-extension),.01,(where,m,paid))
                    self.assertLess(m["joins"],.00005,where)
                    self.assertLess(m["ends"],.00005,where)
                    self.assertGreater(m["turn"],0,where)
                    self.assertGreater(m["deck"],.03,where)
                    self.assertGreater(m["roller"],-.00005,where)
                    self.assertGreater(m["metal"],.02,where)
                    self.assertLess(m["unsupported"],.002,where)
                    if tick==3117 and name in ("recover","overrun"):
                        self.assertGreater(paid-m["chord"],15.5,where)
                        self.assertGreater(m["width"],2,where)
            self.assertEqual(count,game.cases[name]["ticks"]+1,name)
            self.assertEqual(bool(hooked),name not in ("idle","timeout","wash"),name)
            if name=="crew":
                self.assertGreater(stretch,.75)
        return traces

    def check_alarm(self,game,traces):
        def replay(name):
            trace=traces[name]
            states,alarms=[],[]
            with trace.open() as stream:
                for row in csv.DictReader(stream,delimiter="\t"):
                    t=int(row["tick"])
                    states.append(row["hash"])
                    fields=dict(s.split("=") for s in row["values"].split())
                    panels=row["panels"].split()[::10]
                    if "loose" in row["sounds"].split():
                        alarms.append(t)
                        self.assertIn("853",panels)
                        self.assertEqual(float(fields["tension"]),0)
                    if name=="overrun" and t==3370:
                        self.assertIn("844",panels)
                        self.assertGreater(float(fields["tension"]),21000)
                    if name=="overrun" and t==3376:
                        self.assertEqual(fields["end"],"3")
                    if name=="recover" and t>=3154:
                        self.assertLess(float(fields["tension"]),7000,t)
                        self.assertEqual(fields["hooked"],"1")
                        parts=list(cable(row))
                        self.assertEqual([k for k,_,_ in parts],SECTIONS,t)
                        for k,a,b in parts:
                            self.assertGreater(min(clearance(a,b)),.03,(t,k))
            self.assertEqual(alarms,[1712,3117])
            self.assertEqual(len(states),game.cases[name]["ticks"]+1)
            return states
        missed=replay("overrun")
        saved=replay("recover")
        self.assertEqual(saved[:3154],missed[:3154])
        self.assertNotEqual(saved[3154],missed[3154])

    def check_cab(self,traces):
        def replay(name):
            with traces[name].open() as stream:
                yield from csv.DictReader(stream,delimiter="\t")

        def poses(raw):
            p=raw.split()
            return {int(p[i]):list(map(float,p[i+1:i+8])) for i in range(0,len(p),8)}

        def local(q,p):
            # Rotate a world-space direction back into the truck's frame.
            x,y,z,w=q
            a,b,c=p
            i,j,k=2*(z*b-y*c),2*(x*c-z*a),2*(y*a-x*b)
            return (a+w*i+z*j-y*k,b+w*j+x*k-z*i,c+w*k+y*i-x*j)

        changes=[]
        view=cab_ticks=0
        for ref,row in zip(replay("rescue"),replay("cab"),strict=True):
            tick=int(row["tick"])
            for key in ("tick","bodies","contacts","sounds","outcome","panels"):
                self.assertEqual(row[key],ref[key],(tick,key))
            values=dict(s.split("=") for s in row["values"].split())
            mode=int(values["view"])
            if view!=mode:
                changes.append((tick,mode))
                view=mode
            parts=poses(row["mounts"])
            expected=set(range(31,38)) if mode else set()
            if values["hooked"]=="1":
                expected.update(k for k in SECTIONS if k>=31)
            self.assertEqual({k for k in parts if k>=31},expected,tick)
            if mode!=2:
                continue
            cab_ticks+=1
            body=poses(row["bodies"])[2]
            eye=map(float,row["view"].split()[1:4])
            head=local(body[3:],[a-b for a,b in zip(eye,body[:3],strict=True)])
            self.assertLess(math.dist(head,(-.43,.926,-.104)),.01,tick)
            for i,key in enumerate(("angle","revs","line_bar","reverse","truck_parked","hooked")):
                x,y,z,w=parts[32+i][3:]
                axis=local(body[3:],(1-2*(y*y+z*z),2*(x*y+w*z),2*(x*z-w*y)))
                angle=3*float(values[key])
                sine=-math.sin(angle)
                target=(math.cos(angle),sine,0) if i<3 else (math.cos(angle),0,sine)
                self.assertLess(math.dist(axis,target),1e-5,(tick,key))
        self.assertEqual(changes,[(304,2),(551,0),(773,2),(1231,1),(1468,0),(1669,2),(1848,0)])
        self.assertEqual(cab_ticks,884)

    def check_drivers(self,game,work):
        take=HERE/"drives/first.log"
        cue=braking.warning(game,work,take)
        for delay in (0,36):
            report=braking.stop(game,work,take,cue,delay)
            self.assertTrue(report["passed"],report)

        def watch(name,start,end):
            trace=work/f"{name}.tsv"
            game.run("run",["--inputs",HERE/f"drives/{name}.log","--from",str(start),
                            "--ticks",str(end-start),"--trace",trace,"--details","mounted",
                            "--hashes",work/f"{name}.states"],capture_output=True,timeout=60)
            with trace.open() as stream:
                frames={int(r["tick"]):r for r in csv.DictReader(stream,delimiter="\t")}
            self.assertEqual(set(frames),set(range(start,end+1)))
            return frames

        # The second driver chose the alternate camera. Both tow points and
        # the two vehicle centres should have room above the instructions.
        for frame in watch("partner",1110,1190).values():
            view=frame["view"].split()
            camera=dict(position=list(map(float,view[1:4])),target=" ".join(view[4:7]),fov=float(view[7]))
            poses=frame["bodies"].split()
            centres={poses[i]:list(map(float,poses[i+1:i+4])) for i in range(0,len(poses),8)}
            points=[centres["2"],centres["3"]]
            points.extend(end for _,a,b in cable(frame) for end in (a,b))
            self.assertEqual(len(points),2+2*len(SECTIONS))
            for point in points:
                uv=project(camera,point)
                self.assertIsNotNone(uv)
                self.assertTrue(.12<uv[0]<.88 and .16<uv[1]<.81,(frame["tick"],uv))
            self.assertTrue({"829","850","854"}<=set(frame["panels"].split()[::10]))

        # The fourth driver hid the instruments. The report still appears
        # before they touch H again, then Enter changes its actual controls.
        clean=watch("clean",1840,2020)
        self.assertEqual(clean[1840]["panels"],"")
        self.assertTrue({"861","867"}<=set(clean[1968]["panels"].split()[::10]))
        self.assertIn("868",clean[2020]["panels"].split()[::10])
        # A player with only the camera and keyboard filed this entire drive.
        inside=watch("inside",1938,1949)
        self.assertEqual(inside[1949]["outcome"],"won 6294")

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
                self.assertEqual([s[0] for s in sections],SECTIONS)
                last=None
                for ident,a,b in sections:
                    if last is not None:
                        self.assertLess(max(abs(v-u) for v,u in zip(last,a)),.00005)
                    self.assertGreater(min(clearance(a,b)),.03,(row["tick"],ident))
                    last=b
            self.assertEqual(count,571)


if __name__=="__main__":
    unittest.main()
