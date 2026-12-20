"""Public command tests. Run with python3 -B -m unittest authoring.test_project."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .project import ROOT, Project, read, write_json


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = Path(tmp.name)/"my game"
        self.run_cli("new","--template","switchback")

    def run_cli(self, action, *args, status=0, stdin=None):
        proc = subprocess.run([ROOT/"auteur", action, self.game, *args], input=stdin,
                              capture_output=True, text=True, timeout=100)
        self.assertEqual(proc.returncode, status, proc.stderr)
        return proc.stdout

    def test_window_options(self):
        from unittest.mock import patch
        from .cli import execute, parser
        def launch(action,*options):
            args=parser().parse_args([action,str(self.game),*options])
            with patch.object(Project,"run") as run:
                execute(args)
                run.assert_called_once()
                self.assertEqual(run.call_args.args[0],"play")
                return run.call_args.args[1]
        args=launch("play","--fresh","--for","28","--audio","off","--render","judge")
        self.assertEqual(args[args.index("--render")+1],"judge")
        self.assertEqual(args[args.index("--for")+1],"28")
        self.assertEqual(args[args.index("--audio")+1],"off")
        self.assertNotIn("--progress",args)
        args=launch("play")
        self.assertNotIn("--for",args)
        self.assertEqual(args[args.index("--render")+1],"pbr")
        self.assertNotIn("--audio",args)
        self.assertNotIn("--pacing",args)
        self.assertIn("--progress",args)
        case,spec=next(iter(Project(self.game).cases.items()))
        args=launch("demo","--case",case,"--audio","off","--render","balanced","--pacing")
        self.assertEqual(args[args.index("--render")+1],"balanced")
        self.assertEqual(args[args.index("--pacing")+1],"summary")
        self.assertEqual(args[args.index("--for")+1],str(spec["ticks"]))
        self.assertEqual(args[args.index("--audio")+1],"off")
        self.run_cli("play","--for","0",status=2)
        self.run_cli("play","--audio","bad",status=2)
        self.run_cli("play","--render","unknown",status=2)
        self.run_cli("demo","--for","28",status=2)

    def test_loading_art_stays_local_to_the_project_and_play_window(self):
        manifest = self.game/"auteur.json"
        data = read(manifest)
        project = Project(self.game)
        with project.command("play") as cmd:
            self.assertNotIn("--cover", cmd)
        art = self.game/"loading card.png"
        art.write_bytes((ROOT/"scenes/body/post/models/inks.png").read_bytes())
        write_json(manifest, dict(data, cover=art.name))
        self.assertEqual(Project(self.game).describe(view="brief")["cover"], art.name)
        for action in ("play","build","film","run","framing","player"):
            for stage in (None, project.first):
                with Project(self.game).command(action,stage) as cmd:
                    if action in ("play","build"):
                        self.assertEqual(cmd.count("--cover"),1)
                        self.assertEqual(cmd[cmd.index("--cover")+1],art)
                        self.assertEqual(cmd[cmd.index("--title")+1],data["title"])
                    else:
                        self.assertNotIn("--cover",cmd)
                        self.assertNotIn("--title",cmd)
        for title in ("", "one\ntwo", "one\n", "a\tb", "x\x9fy", 14):
            write_json(manifest, dict(data, cover=art.name, title=title))
            with self.assertRaisesRegex(ValueError, "title"):
                Project(self.game)
        art.rename(self.game.parent/art.name)
        for bad in (art.name, "../"+art.name, 5, "play.keys"):
            write_json(manifest, dict(data, cover=bad))
            with self.assertRaisesRegex(ValueError, "nonlocal|cover"):
                Project(self.game)

    def test_extensions(self):
        self.run_cli("new","--template","switchback",status=2)
        for key in ["motion","score"]:
            self.run_cli("extend",key)
        self.run_cli("extend","score",status=2)
        self.run_cli("extend","../escape",status=2)
        def pin(key, other, number):
            path = self.game/f"extensions/{key}/extension.json"
            write_json(path,dict(read(path),requires={other:number}))
        pin("motion","score",1)
        self.assertEqual(list(Project(self.game).components),["score","motion"])
        pin("score","motion",1)
        with self.assertRaisesRegex(ValueError,"cycle"):
            Project(self.game)
        pin("score","other",1)
        with self.assertRaisesRegex(ValueError,"Missing"):
            Project(self.game)
        pin("motion","score",2)
        with self.assertRaisesRegex(ValueError,"version"):
            Project(self.game)

    def test_recover_even_with_broken_working_manifest(self):
        self.run_cli("save","initial")
        self.run_cli("save","initial",status=2)
        self.run_cli("restore","initial",self.game,status=2)
        self.run_cli("restore","initial",self.game/"child",status=2)
        (self.game/"auteur.json").write_text("broken")
        restored = self.game.parent/"backup"
        self.run_cli("restore","initial",restored)
        self.assertEqual(Project(restored).data["title"],"Switchback")
        (self.game/".auteur/versions/initial/game/play.keys").write_text("corrupt")
        self.run_cli("restore","initial",self.game.parent/"another",status=2)

    def test_live_and_mcp(self):
        self.assertIn("ok",self.run_cli("live","--stage","pines",stdin="step 5\nquit\n"))
        requests = [("initialize",{}),("tools/list",{}),("tools/call",{"name":"inspect"}),
                    ("tools/call",{"name":"check","arguments":{"case":"fail"}}),
                    ("tools/call",{"name":"compare","arguments":{"case":"win","baseline":"initial"}}),
                    ("tools/call",{"name":"doctor"})]
        self.run_cli("save","initial")
        stdin = "".join(json.dumps(dict(id=i,jsonrpc="2.0",method=m,params=p))+"\n"
                        for i,(m,p) in enumerate(requests))
        replies = [json.loads(row)["result"] for row in self.run_cli("mcp",stdin=stdin).splitlines()]
        self.assertEqual({t["name"] for t in replies[1]["tools"]},
                         {"doctor","inspect","check","compare","find","dependencies","trace","batch","tools","sweep","react","replay-diff","align","parameters","tune","probe","collisions","raycast","assets","scene","timeline","moment","motion","checkpoint","retime","visits","sightline","framing","art","overlay","source","requests","screens","layout","soundcheck","rehearse","emitters","branches","alternatives","challenge","substitute","splice"})
        doctor=next(t["inputSchema"] for t in replies[1]["tools"] if t["name"]=="doctor")
        self.assertEqual(doctor["properties"],{})
        screens=next(t["inputSchema"] for t in replies[1]["tools"] if t["name"]=="screens")
        self.assertEqual(set(screens["properties"]),{"case","pictures","baseline","edge","size"})
        self.assertEqual(screens["properties"]["size"]["type"],"string")
        art=next(t["inputSchema"] for t in replies[1]["tools"] if t["name"]=="art")
        self.assertEqual(art["required"],["case"])
        self.assertEqual(set(art["properties"]),{"case","baseline","brief","view"})
        self.assertEqual(art["properties"]["view"]["enum"],["brief","full"])
        camera=next(t["inputSchema"] for t in replies[1]["tools"] if t["name"]=="framing")
        self.assertEqual(camera["required"],["case"])
        self.assertIn("max_turn_deg",camera["properties"])
        self.assertNotIn("recording",camera["properties"])
        schema=next(t["inputSchema"] for t in replies[1]["tools"] if t["name"]=="challenge")
        self.assertEqual(schema["required"],["case","control"])
        self.assertNotIn("keep",schema["properties"])
        self.assertNotIn("out",schema["properties"])
        info, check, compare, runtime = [json.loads(r["content"][0]["text"]) for r in replies[2:]]
        self.assertEqual(runtime,json.loads(self.run_cli("doctor")))
        self.assertEqual(info,json.loads(self.run_cli("inspect")))
        self.assertTrue(check["passed"])
        self.assertEqual(check["result"],"lost")
        self.assertEqual(compare["different_states"],0)
        self.assertEqual(compare["before"]["score"],400)

    def test_edit_and_replay(self):
        self.run_cli("extend","counter")
        self.run_cli("save","initial")
        self.assertTrue(json.loads(self.run_cli("check"))["passed"])
        # A change in the clip is visible even if no state hashes change.
        sounds = sorted((self.game/"sounds").glob("*.wav"))
        sounds[0].write_bytes(sounds[1].read_bytes())
        result = json.loads(self.run_cli("compare","initial"))
        self.assertEqual(result["changed_files"],["sounds/"+sounds[0].name])
        self.assertEqual(result["different_states"],0)
        (self.game/"takes/win.log").write_text("1 1 +up\n")
        self.run_cli("compare","initial",status=2)

    def test_project_index(self):
        def links(key, *flags):
            return json.loads(self.run_cli("dependencies", key, *flags))["links"]
        self.assertIn("key:space", {e["from"] for e in links("action:jump")})
        self.assertIn("asset:sounds/hop.wav", {e["to"] for e in links("sound:hop")})
        self.assertIn("function:roll", {e["to"] for e in links("rule:post")})
        self.assertIn("asset:models/courier.gltf", {e["to"] for e in links("body:1","--depth","2")})
        self.assertEqual(len(links("level:pines","--limit","2")),2)
        self.run_cli("dependencies","level:pines","--depth","5",status=2)
        self.run_cli("extend","special")
        src = self.game/"extensions/special/special.ts"
        src.write_text("""// w.set("imaginary", 0)
rule("special", w => {
  const val = (s:string) => w.value(s);
  w.set("points", val("next") + w.player(2).value("steer"));
  w.sound(w.tick ? "hop" : "stamp");
});
""")
        cfg = read(self.game/"auteur.json")
        cfg["groups"] = {"pilot":dict(description="controls the runner",
                                      members=["action:steer","value:gone"])}
        write_json(self.game/"auteur.json",cfg)
        refs = json.loads(self.run_cli("dependencies","rule:special"))
        self.assertEqual({e["to"] for e in refs["links"]},
                         {"rule:special","value:points","value:next","player:2","action:steer"})
        self.assertEqual(refs["dynamic"][0]["kind"],"sound")
        self.assertEqual(links("group:pilot")[-1]["unresolved"],True)
        self.assertEqual(json.loads(self.run_cli("find","runner"))["matches"][0]["key"],"group:pilot")
        self.assertEqual(json.loads(self.run_cli("find","imaginary"))["total"],0)
        query = {"name":"dependencies","arguments":{"key":"rule:special","depth":1}}
        requests = [query, dict(query,arguments=dict(key="rule:special",depth=True))]
        stdin = "".join(json.dumps(dict(id=i,method="tools/call",params=p))+"\n"
                        for i,p in enumerate(requests))
        a,b = [json.loads(row)["result"] for row in self.run_cli("mcp",stdin=stdin).splitlines()]
        self.assertEqual(json.loads(a["content"][0]["text"]),refs)
        self.assertTrue(b["isError"])
        src.write_text(src.read_text().replace('"points"', '"balance"'))
        self.assertEqual(json.loads(self.run_cli("find","value:points"))["total"],0)
        self.assertEqual(links("value:balance")[0]["line"],4)

    def test_constant_index(self):
        path = self.game/"rules/post.ts"
        path.write_text("""const stops = [
  -1, 1
], count=stops.length;
const route = {stops};
const next = ((stops:number[]) => stops[0]) as (a:number[]) => number;
const first = function() { return stops[0]; };
let changeable = 0;
rule("train", w => {
  const town = {stops: 2}; type Route = typeof stops;
  { const stops = [0]; w.set("local", stops[0]); }
  w.set("route", town.stops + stops[0] + first() + next(stops));
});
""")
        found = json.loads(self.run_cli("find","stops"))
        hit, = found["matches"]
        self.assertEqual(hit["key"],"const:stops")
        self.assertEqual(hit["definitions"],[dict(file="rules/post.ts",line=1,end=3)])
        refs = json.loads(self.run_cli("dependencies",hit["key"]))
        reads = [(e["from"],e["line"],e["column"]) for e in refs["links"] if e["relation"]=="reads"]
        self.assertEqual(reads,[("const:count",3,10),("const:route",4,16),("function:first",6,35),
                                ("rule:train",11,31),("rule:train",11,57)])
        calls = json.loads(self.run_cli("dependencies","rule:train"))["links"]
        self.assertEqual([e["to"] for e in calls if e["relation"]=="calls"],["function:first","function:next"])
        self.assertEqual(json.loads(self.run_cli("find","changeable"))["total"],0)
        excerpt = json.loads(self.run_cli("source",hit["key"],"--radius","0"))
        self.assertEqual([row["line"] for part in excerpt["excerpts"] for row in part["lines"]],
                         [1,2,3,4,6,11])
        queries = [dict(name="find",arguments=dict(query="stops")),
                   dict(name="dependencies",arguments=dict(key="const:stops")),
                   dict(name="dependencies",arguments=dict(key="const:stops",limit=2))]
        stdin = "".join(json.dumps(dict(id=i,method="tools/call",params=p))+"\n" for i,p in enumerate(queries))
        a,b,short = [json.loads(json.loads(row)["result"]["content"][0]["text"])
                     for row in self.run_cli("mcp",stdin=stdin).splitlines()]
        self.assertEqual((a,b),(found,refs))
        self.assertTrue(short["truncated"])
        self.assertEqual(short["links"],refs["links"][:2])

    def test_repeated_symbol_queries(self):
        import os
        from unittest.mock import patch
        from .cli import operate

        source = self.game/"rules/post.ts"
        old = source.read_text()+'\nfunction north() {}\n'
        source.write_text(old)
        stamp = source.stat()
        with patch("authoring.index.subprocess.run", wraps=subprocess.run) as parser:
            first = operate(self.game, "find", query="function:north")
            self.assertEqual(first["total"], 1)
            operate(self.game, "source", key="function:north")
            operate(self.game, "dependencies", key="function:north")
            self.assertEqual(parser.call_count, 1)
            source.write_text(old.replace("function north", "function south"))
            os.utime(source, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
            self.assertEqual(operate(self.game, "find", query="function:north")["total"], 0)
            self.assertEqual(operate(self.game, "find", query="function:south")["total"], 1)
            self.assertEqual(parser.call_count, 2)

    def test_find_literal_sites(self):
        from .cli import operate

        path = self.game/"rules/post.ts"
        original = path.read_text()
        path.write_text(original+'''
// "No such banner"
const title = "Station   Closed";
function panel(n:number){return `Gate locked ${n} more steps`;}
rule("hud", w => {const warning = "BELL DROPPED";});
''')
        def find(query):
            return operate(self.game, "find", query=query)["matches"]
        self.assertEqual(find("No such banner"), [])
        self.assertEqual(find("station closed")[0]["key"], "file:rules/post.ts")
        self.assertEqual(find("gate locked")[0]["key"], "function:panel")
        self.assertEqual(find("more steps")[0]["key"], "function:panel")
        self.assertEqual(find("gate locked 3 more steps"), [])
        hit, = find("bell dropped")
        self.assertEqual(hit["key"],"rule:hud")
        site, = hit["literal_sites"]
        text = path.read_text().splitlines()[site["line"]-1]
        self.assertTrue(text[site["column"]-1:].startswith('"BELL DROPPED"'))
        rows = operate(self.game,"source",key="file:rules/post.ts",radius=0)["excerpts"]
        self.assertTrue(any("Station   Closed" in line["text"] for r in rows for line in r["lines"]))
        path.write_text(original)
        self.assertEqual(find("bell dropped"), [])

    def test_trace_queries(self):
        def query(*args):
            return json.loads(self.run_cli("trace",*args))
        marks = query("--case","win","--event","sound:stamp","--radius","1","--values","stamped")
        self.assertEqual(marks["markers"],[248,801,1406])
        self.assertEqual([p["level"] for p in marks["pictures"] if p["match"]],["pines","gorge","summit"])
        self.assertEqual(marks["pictures"][1]["pcm_frame"],248*800)
        self.assertEqual(marks["pictures"][1]["values"]["stamped"],"1")
        self.assertFalse(marks["cached"])
        self.assertIn("sound:stamp",marks["possible_sources"])
        stamp = marks["possible_sources"]["sound:stamp"]
        self.assertEqual(stamp["source_key"],"sound:stamp")
        item = next(o for o in stamp["locations"] if o["relation"]=="plays")
        context = item["context"]
        self.assertIn('w.sound("stamp")',context["lines"][item["line"]-context["first"]])
        self.assertFalse(context["shortened"])
        press = query("--event","input:1:up","--limit","1")
        self.assertTrue(press["cached"])
        self.assertTrue(press["truncated"])
        self.assertEqual(press["pictures"][0]["input_edits"],[dict(line=1,text="51 1 +up")])
        self.assertEqual(press["markers"],[52])
        rows = query("--event","input","--start","194","--end","195","--radius","1")["pictures"]
        self.assertEqual(rows[0]["raw_state"]["held_since_tick"],{"1:up":51,"1:right":91})
        self.assertEqual(rows[0]["next_input_edits"],
                         dict(input_tick=194,result_picture=195,lines=rows[1]["input_edits"]))
        self.assertEqual(rows[1]["raw_state"]["released"],["1:right"])
        self.assertEqual(press["pictures"][0]["raw_state"]["pressed"],["1:up"])
        ground = query("--event","contact:1:16","--limit","1")
        self.assertEqual(ground["markers"],[1])
        self.assertEqual(ground["pictures"][0]["touching"],[16])
        self.assertEqual(len(ground["pictures"][0]["body"]["position"]),3)
        self.assertNotIn("body_hint",ground)
        lost = query("--case","fail","--event","lost")
        self.assertEqual(lost["matches"],1)
        self.assertTrue(lost["pictures"][0]["outcome"].startswith("lost "))
        self.assertEqual(query("--event","value:stamped")["markers"],marks["markers"])
        self.run_cli("trace","--event","input:up","--at","52",status=2)
        (self.game/".auteur/observations/win.tsv").write_text("truncated")
        again = query("--at","52")
        self.assertFalse(again["cached"])
        self.assertEqual(again["sha256"],marks["sha256"])
        path = self.game/"takes/win.log"
        path.write_text(path.read_text().replace("51 1 +up","49 1 +up"))
        moved = query("--event","input:up","--limit","1")
        self.assertFalse(moved["cached"])
        self.assertNotEqual(moved["stamp"]["source"],again["stamp"]["source"])
        self.assertEqual(moved["markers"],[50])

    def test_visit_camera(self):
        from .visits import entry_motion
        left="90 1 0 0 0 0 0 52"
        right="90 0 0 1 0 0 0 60"
        delta=entry_motion(left,right)
        self.assertAlmostEqual(delta["distance"],2**.5)
        self.assertAlmostEqual(delta["turn_degrees"],90)
        self.assertEqual(delta["fov_change_degrees"],8)
        self.assertIsNone(entry_motion("-",right))
        self.assertIsNone(entry_motion(left,"90 0 0 0 0 0 0 60"))

    def test_visits(self):
        args=["visits","--case","win","--body","1","--contact","16","--limit","1"]
        result=json.loads(self.run_cli(*args))
        self.assertTrue(result["truncated"])
        self.assertEqual(result["total"],3)
        visit=result["visits"][0]
        self.assertEqual(visit["stage"],"pines")
        self.assertGreaterEqual(visit["entry_camera"]["distance"],0)
        self.assertEqual(visit["start"],0)
        self.assertEqual(visit["contact"]["first"],1)
        self.assertGreater(visit["contact"]["samples"],1)
        self.assertGreater(visit["contact"]["intervals"],0)
        request=dict(id=1,method="tools/call",jsonrpc="2.0",params=dict(name="visits",
                     arguments=dict(case="win",body=1,contact=16,limit=1)))
        reply=json.loads(self.run_cli("mcp",stdin=json.dumps(request)+"\n"))
        self.assertEqual(result,json.loads(reply["result"]["content"][0]["text"]))
        self.run_cli(*args[:5],status=2)
        self.run_cli(*args[:6],"1000000",status=2)
        self.run_cli("visits","--values","absent",status=2)

    def test_framing(self):
        from .motion import framing
        absent = framing([None,None],8)
        self.assertEqual(absent["longest_outside"],dict(start=8,end=9))
        self.assertIsNone(absent["nearest_edge"])
        self.assertIsNone(absent["peak_step"])
        report = framing([[.25,.25],[.5,.25],None,None,[.98,.5],None,None],40)
        self.assertEqual(report["longest_outside"],dict(start=42,end=43))
        self.assertEqual(report["nearest_edge"]["picture"],44)
        self.assertAlmostEqual(report["nearest_edge"]["pixels"],19.2)
        self.assertEqual(report["peak_step"],dict(start=40,end=41,pixels=240))
        self.assertEqual(report["on_screen"],3)
        self.assertEqual(report["outside"],4)
        self.assertIsNone(framing([[.5,.5],None,[.2,.7]],0)["peak_step"])

    def test_motion(self):
        from .motion import excursions
        values = excursions([5,1,7,6,2,7],20)
        self.assertEqual(values["fall"],dict(distance=5,start=22,end=24))
        self.assertEqual(values["rise"],dict(distance=6,start=21,end=22))
        self.assertEqual(excursions([1,2],0)["fall"]["distance"],0)
        args = ["--case","win","--start","0","--end","160","--body","1","--contact","16"]
        result = json.loads(self.run_cli("motion", *args))
        self.assertEqual(result["samples"],161)
        screen = result["framing"]
        self.assertEqual(screen["on_screen"]+screen["outside"],161)
        edge = screen["nearest_edge"]
        frame = json.loads(self.run_cli("moment","--case","win","--at",str(edge["picture"]),"--query","1"))
        for coord,pixel,dimension in zip(frame["bodies"][0]["screen_center"],edge["center"],screen["canvas"],strict=True):
            self.assertAlmostEqual(coord*dimension,pixel)
        self.assertEqual(result["stage"],"pines")
        self.assertEqual(result["contact"]["first"],1)
        self.assertGreater(result["contact"]["samples"],10)
        self.assertGreater(result["distance"],1)
        points = json.loads(self.run_cli("trace","--at","100","--radius","60","--body","1"))["pictures"]
        self.assertEqual(result["destination"],points[-1]["body"]["position"])
        self.assertEqual(result["last_hash"],points[-1]["hash"])
        for i,k in enumerate("xyz"):
            self.assertAlmostEqual(result["axes"][k]["delta"],result["destination"][i]-result["origin"][i])
        request = dict(id=1,method="tools/call",jsonrpc="2.0",
                       params=dict(name="motion",arguments=dict(case="win",start=0,end=160,body=1,contact=16)))
        reply = json.loads(self.run_cli("mcp",stdin=json.dumps(request)+"\n"))
        self.assertEqual(result,json.loads(reply["result"]["content"][0]["text"]))
        for key,value in [("--start","160"),("--end","3700"),("--body","14"),("--contact","1"),
                          ("--contact","999999"),("--end","850")]:
            bad = args.copy()
            bad[bad.index(key)+1] = value
            self.run_cli("motion",*bad,status=2)

    def test_isolated_trials(self):
        from .project import inventory
        sandbox = self.game.parent/"alternate"
        (self.game/".auteur").mkdir(exist_ok=True)
        save = self.game/".auteur/progress.save"
        save.write_bytes(b"untouched")
        files = inventory(self.game)
        self.run_cli("experiment",self.game/"sub",status=2)
        self.run_cli("experiment",sandbox)
        self.run_cli("experiment",sandbox,status=2)
        self.assertFalse((sandbox/".auteur/progress.save").exists())
        original, self.game = self.game, sandbox
        self.run_cli("batch","--jobs","5",status=2)
        self.run_cli("batch","--cases","absent",status=2)
        rule = sandbox/"rules/echo.ts"
        rule.write_text('rule("echo",w => { if(w.tick===10) w.sound("bell"); });\n')
        self.run_cli("save","early")
        rule.write_text(rule.read_text().replace("===10","===13"))
        result = json.loads(self.run_cli("batch","--cases","win,f*,win","--jobs","2","--baseline","early"))
        self.assertTrue(result["passed"])
        self.assertEqual(result["changed_files"],["rules/echo.ts"])
        self.assertEqual([r["case"] for r in result["reports"]],["win","fail"])
        for r in result["reports"]:
            self.assertEqual(r["different_states"],0)
            self.assertEqual(r["first_presentation"]["sounds"]["picture"],11)
            self.assertEqual(r["cues_before"][0]["decision_tick"],10)
            self.assertEqual(r["cues_after"][0]["picture"],14)
        (sandbox/"takes/win.log").write_text("1 1 +up\n")
        self.run_cli("batch","--baseline","base",status=2)
        failed = json.loads(self.run_cli("batch","--cases","win",status=1))
        self.assertEqual(failed["failed"],["win"])
        self.assertEqual(files, inventory(original))
        self.assertEqual(save.read_bytes(),b"untouched")

    def test_visit_checks(self):
        self.game=self.game.parent/"retry"
        self.run_cli("new","--template","empty")
        self.run_cli("extend","attempt")
        path=self.game/"extensions/attempt/extension.json"
        config=read(path)
        spec=dict(description="Check one attempt",stage="scene",case="smoke",visit=1,
                  checks=[dict(value="score",reduce="max",min=1)])
        config["tools"]={"score":spec}
        world=self.game/"scene.world"
        world.write_text("value.score 0\nvalue.again 0\n"+world.read_text())
        levels=self.game/"game.levels"
        levels.write_text(levels.read_text().replace("levels.complete","exit scene again scene\nlevels.complete"))
        (self.game/"rules/main.ts").write_text("""rule("round",w=>{
  if(w.player(1).pressed("retry"))w.set("again",1);
  if(w.player(1).pressed("done"))w.set("score",1);
});""")
        (self.game/"takes/smoke.log").write_text("12 1 +retry\n13 1 -retry\n18 1 +done\n19 1 -done\n")
        def run(visit,status):
            spec["visit"]=visit
            write_json(path,config)
            return json.loads(self.run_cli("tool","attempt.score",status=status))
        first=run(1,1)
        self.assertEqual(first["visit"],dict(number=1,requested=1,total=2,start=0,end=12))
        self.assertEqual(first["checks"][0]["samples"],13)
        second=run(2,0)
        self.assertEqual(second["visit"],dict(number=2,requested=2,total=2,start=13,end=60))
        self.assertEqual(second["checks"][0]["pictures"],[19])
        spans = json.loads(self.run_cli("visits","--values","score","--stage","scene"))
        self.assertEqual([(v["start"],v["end"]) for v in spans["visits"]],[(0,12),(13,60)])
        self.assertEqual(spans["visits"][1]["values"]["score"]["first_nonzero"],19)
        self.assertEqual(spans["visits"][0]["exit"],spans["visits"][1]["entry"])
        self.assertEqual(spans["visits"][0]["exit_picture"],13)
        self.assertEqual(spans["visits"][1]["binary_changes"],
                         [dict(value="score",first=19,initial=0,last=1,changes=1)])
        self.assertEqual(run("last",0)["checks"],second["checks"])
        self.assertEqual(run(3,1)["checks"][0]["samples"],0)
        for value in (0,-1,True,"newest"):
            spec["visit"]=value
            write_json(path,config)
            self.run_cli("tools",status=2)
        del spec["stage"]
        spec["visit"]=1
        write_json(path,config)
        self.run_cli("tools",status=2)

    def test_body_checks(self):
        self.game=self.game.parent/"retry"
        self.run_cli("new","--template","empty")
        self.run_cli("extend","attempt")
        path=self.game/"extensions/attempt/extension.json"
        config=read(path)
        spec=dict(description="Check movement",stage="scene",case="smoke",visit=1,checks=[
            dict(body=10,delta="x",min=-4,max=-4),dict(body=11,delta="y",max=0)])
        config["tools"]={"motion":spec}
        world=self.game/"scene.world"
        world.write_text("value.again 0\n10.body static\n10.shape box 1 1 1\n10.position 2 0 0\n"
                         "11.body static\n11.shape box 1 1 1\n11.position 0 -3 0\n"+world.read_text())
        levels=self.game/"game.levels"
        levels.write_text(levels.read_text().replace("levels.complete","exit scene again scene\nlevels.complete"))
        (self.game/"rules/main.ts").write_text("""rule("round",w=>{
  if(w.player(1).pressed("retry"))w.set("again",1);
  if(w.player(1).pressed("move"))w.body(10)!.place(-2,0,0);
  if(w.player(1).pressed("drop"))w.remove(11);
});""")
        (self.game/"takes/smoke.log").write_text("3 1 +move\n4 1 -move\n12 1 +retry\n13 1 -retry\n"
                                                "18 1 +drop\n19 1 -drop\n59 1 +retry\n")
        def run(visit,status):
            spec["visit"]=visit
            write_json(path,config)
            return json.loads(self.run_cli("tool","attempt.motion",status=status))["checks"]
        moved,still=run(1,0)
        self.assertEqual((moved["pictures"],moved["observed"]),([0,12],-4))
        self.assertEqual(still["observed"],0)
        reset,removed=run(2,1)
        self.assertEqual((reset["pictures"],reset["observed"]),([13,59],0))
        self.assertEqual((removed["pictures"],removed["observed"],removed["passed"]),([13],None,False))
        only=run("last",1)[1]
        self.assertEqual((only["pictures"],only["observed"],only["passed"]),([60],None,False))
        self.assertEqual(run(4,1)[0]["samples"],0)
        # Required movement checks must follow an alternative input file.
        from .evidence import replay
        manifest = self.game/"auteur.json"
        original = read(manifest)
        spec["visit"]=1
        write_json(path,config)
        bound = read(manifest)
        bound["cases"]["smoke"]["checks"]={"attempt.motion":"The crate should move to the left."}
        write_json(manifest,bound)
        self.assertTrue(json.loads(self.run_cli("check"))["required"][0]["passed"])
        empty = self.game.parent/"idle.log"
        empty.write_text("")
        trial,_,_ = replay(Project(self.game),"smoke",self.game.parent,inputs=empty)
        self.assertFalse(trial["passed"])
        self.assertEqual(trial["required"][0]["checks"][0]["observed"],0)
        write_json(manifest,original)
        del spec["visit"]
        write_json(path,config)
        self.run_cli("tools",status=2)
        spec["visit"]=1
        spec["checks"]=[dict(body=12,delta="z",max=0)]
        write_json(path,config)
        self.run_cli("tool","attempt.motion",status=2)
        for bad in (dict(body=True),dict(delta="w"),dict(event="won")):
            spec["checks"]=[dict(body=10,delta="x",min=0)|bad]
            write_json(path,config)
            self.run_cli("tools",status=2)

    def test_game_tools(self):
        self.run_cli("extend","mail")
        path = self.game/"extensions/mail/extension.json"
        config = read(path)
        spec = dict(description="Check all three stamps",case="win",checks=[
            dict(event="sound:stamp",min=3,max=3),
            dict(event="sound:stamp",on_increase="stamped"),
            dict(value="stamped",reduce="max",min=1)])
        config["tools"] = {"proof":spec}
        write_json(path,config)
        tools = json.loads(self.run_cli("tools"))["tools"]
        self.assertEqual(tools["mail.proof"]["ticks"],1800)
        passed = json.loads(self.run_cli("tool","mail.proof"))
        self.assertTrue(passed["passed"])
        self.assertEqual(passed["checks"][0]["pictures"],[248,801,1406])
        stamps=passed["checks"][1]
        self.assertEqual((stamps["samples"],stamps["observed"],stamps["pictures"]),(3,3,[]))
        req = [{"method":"tools/list"},{"method":"tools/call","params":{"name":"game.mail.proof"}},
               {"method":"tools/call","params":{"name":"game.mail.proof","arguments":{"command":"forbidden"}}}]
        stdin = "".join(json.dumps(dict(id=i,**q))+"\n" for i,q in enumerate(req))
        menu,call,bad = [json.loads(row)["result"] for row in self.run_cli("mcp",stdin=stdin).splitlines()]
        self.assertIn("game.mail.proof",{x["name"] for x in menu["tools"]})
        replay = json.loads(call["content"][0]["text"])
        self.assertTrue(replay["cached"])
        self.assertEqual(replay["checks"],passed["checks"])
        self.assertTrue(bad["isError"])
        # The stage number goes up only at cuts. A missing trigger cannot pass.
        spec["checks"]=[dict(event="sound:stamp",on_increase="stage")]
        write_json(path,config)
        cut=json.loads(self.run_cli("tool","mail.proof",status=1))["checks"][0]
        self.assertEqual((cut["samples"],cut["observed"],cut["pictures"]),(0,0,[]))
        spec["checks"]=[dict(event="sound:stamp",on_increase="typo")]
        write_json(path,config)
        self.run_cli("tool","mail.proof",status=2)
        for bad in (dict(on_increase=True),dict(min=0),dict(value="stamped")):
            spec["checks"]=[dict(event="sound:stamp",on_increase="stamped")|bad]
            write_json(path,config)
            self.run_cli("tools",status=2)
        spec["stage"]="summit"
        spec["checks"]=[dict(event="lost",max=0)]
        write_json(path,config)
        no_stage = json.loads(self.run_cli("tool","mail.proof","--case","fail",status=1))
        self.assertEqual(no_stage["checks"][0]["samples"],0)
        spec["checks"]=[dict(event="sound:misspelled",max=0)]
        write_json(path,config)
        self.run_cli("tool","mail.proof",status=2)
        spec["command"]="no executables"
        write_json(path,config)
        self.run_cli("tools",status=2)
        self.run_cli("tool","mail.proof",status=2)
        cfg = read(self.game/"auteur.json")
        cfg["extensions"]={}
        write_json(self.game/"auteur.json",cfg)
        self.assertEqual(json.loads(self.run_cli("tools"))["tools"],{})

    def test_native_trial_rejects_divergence(self):
        from .project import ENGINE, inventory
        self.run_cli("qualify",ENGINE,status=2)
        self.run_cli("qualify",self.game/"missing",status=2)
        # Controlled negative test. This executable feeds the wrong take to
        # the same runtime without editing either copy of the game.
        bad = self.game.parent/"incorrect build"
        bad.write_text("#!/usr/bin/env python3\nimport os,sys\n"
                       f"binary={str(ENGINE)!r}\n"
                       "args = sys.argv[1:]\n"
                       "args[args.index('--inputs')+1]='takes/fail.log'\n"
                       "os.execv(binary,[binary,*args])\n")
        bad.chmod(0o755)
        before = inventory(self.game)
        result = json.loads(self.run_cli("qualify",bad,"--cases","win",status=1))
        self.assertFalse(result["passed"])
        self.assertGreater(result["reports"][0]["different_states"],0)
        self.assertEqual(result["reports"][0]["after"]["result"],"lost")
        self.assertEqual(before,inventory(self.game))

    def test_empty_template(self):
        self.game = self.game.parent/"empty"
        self.run_cli("new","--template","empty")
        smoke = json.loads(self.run_cli("check"))
        self.assertEqual((smoke["passed"],smoke["result"],smoke["ticks"]),(True,"unfinished",60))
        self.assertEqual(json.loads(self.run_cli("find","body:"))["total"],0)
        self.run_cli("save","start")
        path = self.game/"scene.world"
        path.write_text(path.read_text().replace("world.complete",
            "2.body dynamic\n2.shape ball 0.3\n2.position 0 1 0\nworld.complete"))
        changed = json.loads(self.run_cli("compare","start"))
        self.assertEqual(changed["first"],0)
        self.assertEqual(changed["changed_files"],["scene.world"])

    def test_packaged_checkpoint_chain(self):
        folder = self.game.parent/"release"
        self.run_cli("build",folder)
        binary = folder/"linux/game"
        save = binary.parent/"progress.save"
        save.write_bytes(b"existing player save")
        args = ["verify-build",binary,"--cases","win","--resume-all"]
        self.run_cli(*args,"--resume",status=2)
        report = json.loads(self.run_cli(*args))
        self.assertTrue(report["passed"])
        run, = report["reports"]
        chain = run["resume"]["chain"]
        self.assertEqual(len(chain),5)
        self.assertEqual(chain[0]["picture"],248)
        self.assertEqual([x["event"].split()[0] for x in chain],["checkpoint","exit","checkpoint","exit","checkpoint"])
        self.assertEqual([x["end"] for x in chain],[x["picture"] for x in chain[1:]]+[1800])
        self.assertEqual(len({x["sha256"] for x in chain}),len(chain))
        self.assertEqual(run["resume"]["states"],1800-248+len(chain))
        for item in chain:
            self.assertIsNone(item["first"])
            self.assertEqual(item["states"],item["end"]-item["picture"]+1)
        self.assertEqual(save.read_bytes(),b"existing player save")

        # The old executable still earns this save. Neither the score nor
        # any state hash reflects the extra checkpoint.
        graph = self.game/"game.levels"
        graph.write_text(graph.read_text().replace("checkpoint gorge stamped\n",""))
        changed = json.loads(self.run_cli(*args,status=1))["reports"][0]
        self.assertEqual(changed["states_sha256"],run["states_sha256"])
        self.assertIsNone(changed["first"])
        self.assertFalse(changed["passed"])
        self.assertEqual(changed["event_difference"]["phase"],"full")
        self.assertIn("checkpoint stamped",changed["event_difference"]["actual"])
        self.assertEqual(save.read_bytes(),b"existing player save")

    def test_relocated_package(self):
        folder = self.game.parent/"release"
        self.run_cli("build",folder)
        binary = folder/"linux/game"
        save = binary.parent/"progress.save"
        save.write_bytes(b"existing player save")
        result = json.loads(self.run_cli("verify-build",binary,"--cases","win","--resume"))
        win = result["reports"][0]
        self.assertTrue(win["passed"])
        self.assertEqual(win["states"],1801)
        self.assertEqual(win["resume"]["picture"],248)
        self.assertEqual(win["resume"]["states"],1553)
        loss = json.loads(self.run_cli("verify-build",binary,"--cases","fail","--resume"))
        self.assertEqual(loss["reports"][0]["result"],"lost")
        self.assertIsNone(loss["reports"][0]["resume"]["first"])
        config = read(self.game/"auteur.json")
        config["cases"]["short"] = dict(inputs="takes/win.log",ticks=90,expect="unfinished")
        write_json(self.game/"auteur.json",config)
        self.run_cli("verify-build",binary,"--cases","short","--resume",status=2)
        source = self.game/"rules/post.ts"
        source.write_text(source.read_text().replace("mail * 100","mail * 105"))
        mismatch = json.loads(self.run_cli("verify-build",binary,"--cases","win",status=1))
        self.assertFalse(mismatch["passed"])
        self.assertIsNotNone(mismatch["reports"][0]["first"])
        self.assertEqual(save.read_bytes(),b"existing player save")

    def test_retime(self):
        self.game = self.game.parent/"shift"
        self.run_cli("new","--template","empty")
        def arrival(tick):
            text = (f"value.wait {tick}\nvalue.go 0\nvalue.inn 0\n"
                    "1.view 48\n1.position 0 4 8\n1.target 0 0 0\nworld.complete\n")
            (self.game/"scene.world").write_text(text)
        arrival(4)
        (self.game/"inn.world").write_text((self.game/"scene.world").read_text().replace("inn 0","inn 1"))
        (self.game/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevel inn inn.world\n"
                                              "exit scene go inn\nlevels.complete\n")
        (self.game/"rules/main.ts").write_text("""rule("gate",w=>{
  if(!w.value("inn")){
    if(w.tick===w.value("wait"))w.set("go",1);
  }else if(!w.outcome && w.tick===4){
    w.report(w.player(2).pressed("ring") && w.player(1).held("carry")?"won":"lost",0);
  }
});
""")
        cfg = read(self.game/"auteur.json")
        cfg["cases"]["smoke"].update(ticks=20,expect="won")
        write_json(self.game/"auteur.json",cfg)
        log = self.game/"takes/smoke.log"
        take = "1 1 +carry\n9 2 +ring\n10 2 -ring\n11 1 -carry\n"
        log.write_text(take)
        self.run_cli("save","start")
        args = ["retime","start","--case","smoke","--at","5"]
        self.run_cli(*args,status=2)
        arrival(7)
        folder = self.game.parent/"delay"
        self.run_cli(*args,"--out",self.game/"bad",status=2)
        result = json.loads(self.run_cli(*args,"--out",folder))
        self.assertEqual(result["shift"],3)
        self.assertEqual(result["ticks"],23)
        self.assertEqual(result["unchanged"]["result"],"lost")
        self.assertEqual(result["proposed"]["result"],"won")
        self.assertEqual(read(folder/"report.json"),result)
        self.assertIn("12 2 +ring",(folder/"take.log").read_text())
        self.run_cli(*args,"--out",folder,status=2)
        self.assertEqual(log.read_text(),take)
        request = dict(id=1,method="tools/call",jsonrpc="2.0",
                       params=dict(name="retime",arguments=dict(baseline="start",case="smoke",at=5)))
        reply = json.loads(self.run_cli("mcp",stdin=json.dumps(request)+"\n"))
        self.assertEqual(result,json.loads(reply["result"]["content"][0]["text"]))
        arrival(2)
        self.assertEqual(json.loads(self.run_cli(*args))["shift"],-2)
        self.run_cli(*args[:-1],"4",status=2)
        log.write_text(take.replace("1 1 +carry","4 1 +carry"))
        self.run_cli(*args,status=2)
        arrival(4)
        self.run_cli("save","held")
        arrival(2)
        self.run_cli("retime","held","--case","smoke","--at","5",status=2)

    def test_checkpoint_upgrade(self):
        self.run_cli("save","start")
        args = ["checkpoint","start","--case","win","--at","248"]
        save = self.game/".auteur/progress.save"
        save.write_bytes(b"untouched")
        normal = json.loads(self.run_cli(*args))
        self.assertTrue(normal["passed"])
        self.assertEqual(normal["direct"]["states"],1553)
        self.assertEqual(normal["replayed"],normal["original"])
        self.assertEqual(normal["before"]["carried"],{"mail":"0","bells":"1"})
        self.run_cli(*args[:-1],"247",status=2)
        source = self.game/"rules/post.ts"
        original = source.read_text()
        source.write_text(original.replace("mail * 100","mail * 105"))
        revised = json.loads(self.run_cli(*args,status=1))
        self.assertIn("revision",revised["direct"]["rejected"])
        self.assertTrue(revised["replayed"]["passed"])
        self.assertEqual(revised["after"]["score"],415)
        self.assertIsNone(revised["first"])
        source.write_text(original.replace("bells++;","bells+=2;"))
        changed = json.loads(self.run_cli(*args,status=1))
        self.assertIn("carried",changed["changed"])
        self.assertIsNone(changed["replayed"])
        self.assertEqual(changed["after"]["carried"]["bells"],"2")
        self.assertLess(changed["first"]["picture"],248)
        take = self.game/"takes/win.log"
        take.write_text(take.read_text().replace("51 1 +up","49 1 +up"))
        self.run_cli(*args,status=2)
        self.assertEqual(save.read_bytes(),b"untouched")

    def test_interruption_probe(self):
        from .project import inventory
        self.game = self.game.parent/"lab"
        self.run_cli("new","--template","empty")
        code = self.game/"rules/main.ts"
        code.write_text("""rule("test", w => {
  if(w.outcome) return;
  if(w.player(2).released("grip")) w.report("lost");
  else if(w.tick===44) w.report("won");
});
""")
        cfg = read(self.game/"auteur.json")
        cfg["cases"]["smoke"]["expect"]="won"
        write_json(self.game/"auteur.json",cfg)
        take = self.game/"takes/smoke.log"
        take.write_text("5 2 +grip +axis=-80\n17 2 -grip -axis\n18 2 +grip +axis=-80\n")
        before = inventory(self.game)
        self.run_cli("save","broken")
        take.write_text("5 2 +grip +axis=-80\n")
        self.assertEqual(json.loads(self.run_cli("probe"))["candidates"],0)
        data = json.loads(self.run_cli("probe","--baseline","broken"))
        self.assertEqual(data["control"]["result"],"lost")
        self.assertEqual(data["candidates"],2)
        axis,grip = data["trials"]
        self.assertEqual(axis["change"]["value"],-80)
        self.assertFalse(axis["restored_expectation"])
        self.assertEqual(grip["change"]["action"],"grip")
        self.assertEqual(grip["first"],18)
        self.assertTrue(grip["restored_expectation"])
        self.assertEqual(grip["result"]["result"],"won")
        short = json.loads(self.run_cli("probe","--baseline","broken","--budget","1"))
        self.assertEqual(short["untested"],1)
        self.run_cli("probe","--budget","9",status=2)
        self.assertEqual(inventory(self.game/".auteur/versions/broken/game"),before)
        self.assertEqual(take.read_text(),"5 2 +grip +axis=-80\n")

    def test_camera_dependencies(self):
        world = self.game/"pines.world"
        world.write_text("""world.focus focus_distance pupil
world.grade stops chroma
value.focus_distance 4
value.pupil 8
value.stops 0
value.chroma 1
""" + world.read_text())
        links = json.loads(self.run_cli("dependencies","level:pines","--limit","200"))["links"]
        refs = {(e["relation"],e["to"]) for e in links if e["from"]=="level:pines"}
        self.assertTrue({("distance","value:focus_distance"),("aperture","value:pupil"),
                         ("exposure","value:stops"),("saturation","value:chroma")} <= refs)

    def test_mount_dependencies(self):
        world = self.game/"pines.world"
        world.write_text("""790.model models/courier.gltf
790.mount 1
790.rotate -y steer x roll
790.slide y lift
790.show awake
value.awake 1
value.lift .1
value.steer 0
value.roll 0
""" + world.read_text())
        links = json.loads(self.run_cli("dependencies","mount:pines:790"))["links"]
        refs = {e["to"] for e in links if e["from"] == "mount:pines:790"}
        self.assertEqual(refs, {"body:pines:1","asset:models/courier.gltf",
                                 "value:steer","value:roll","value:lift","value:awake"})
        report = json.loads(self.run_cli("assets","--query","courier.gltf"))
        self.assertIn("mount:pines:790",report["assets"][0]["usage"]["users"])

    def test_deforming_mesh_dependencies(self):
        ribbon = ROOT/"scenes/pennant"
        for name in ("ribbon.gltf","ribbon.recipe"):
            (self.game/"models"/name).write_bytes((ribbon/name).read_bytes())
        world = self.game/"pines.world"
        src = (ribbon/"ribbon.world").read_text().partition("20.view")[0]
        src = src.replace("ribbon.gltf","models/ribbon.gltf").replace("10.","710.").replace("11.","711.")
        world.write_text(src.replace("gltf 11","gltf 711")+world.read_text())
        links = json.loads(self.run_cli("dependencies","body:pines:710"))["links"]
        refs = {(e["relation"],e["to"]) for e in links if e["from"]=="body:pines:710"}
        self.assertIn(("deform","asset:models/ribbon.gltf"),refs)
        self.assertIn(("follows","body:pines:711"),refs)
        objects = json.loads(self.run_cli("scene","--query","ribbon.gltf"))["objects"]
        self.assertEqual([o["id"] for o in objects],["710"])
        report = json.loads(self.run_cli("assets","--query","ribbon.gltf"))
        self.assertIn("body:pines:710",report["assets"][0]["usage"]["users"])

    def test_body_mount_and_panel_opacity_links_keep_their_owners(self):
        world = self.game/"pines.world"
        world.write_text("""1.opacity screen
790.opacity screen
790.mount 1
790.model models/courier.gltf
791.opacity screen
791.panel 0 0 10 10
791.crop 0 0 1 1
world.atlas models/matte.png
value.screen 1
""" + world.read_text())
        links = json.loads(self.run_cli("dependencies","value:screen"))["links"]
        owners = {(e["from"],e["line"]) for e in links if e["relation"] == "opacity"}
        self.assertEqual(owners, {("body:pines:1",1),("mount:pines:790",2),("panel:pines:791",5)})

    def test_panorama_dependencies(self):
        sky = self.game/"models/dawn.png"
        sky.write_bytes((self.game/"models/matte.png").read_bytes())
        world = self.game/"pines.world"
        world.write_text("world.horizon models/dawn.png 180 .8 -35\n" + world.read_text())
        report = json.loads(self.run_cli("assets","--query","dawn.png"))
        self.assertTrue(report["passed"])
        usage = report["assets"][0]["usage"]
        self.assertEqual(usage["users"], ["level:pines"])
        self.assertEqual(usage["levels"], ["pines"])
        self.assertEqual(usage["models"], [])
        sky.unlink()
        report = json.loads(self.run_cli("assets","--query","dawn.png",status=1))
        self.assertEqual(report["issues"][0]["file"], "models/dawn.png")

    def test_horizon_detail_has_its_own_asset_dependency(self):
        tile = self.game/"models/moon.png"
        tile.write_bytes((self.game/"models/matte.png").read_bytes())
        world = self.game/"pines.world"
        world.write_text("world.horizon models/matte.png 360 .8 -35 blend 5 "
                         "detail models/moon.png 30 18 10\n" + world.read_text())
        report = json.loads(self.run_cli("assets","--query","moon.png"))
        self.assertTrue(report["passed"])
        usage = report["assets"][0]["usage"]
        self.assertEqual(usage["users"], ["level:pines"])
        self.assertEqual(usage["levels"], ["pines"])
        tile.unlink()
        missing = json.loads(self.run_cli("assets","--query","moon.png",status=1))
        self.assertEqual(missing["issues"][0]["file"], "models/moon.png")

    def test_irradiance_dependencies(self):
        from .project import ENGINE
        grid = self.game/"models/light.irr"
        world = self.game/"pines.world"
        world.write_text("640.body static\n640.position 0 -1 0\n640.shape box 6 1 5\n" + world.read_text())
        subprocess.run([ENGINE,"bounce",world,"--include","640","--min","-2,0,-1",
                        "--max","2,3,1","--grid","4,3,2","--samples","32","--out",grid],
                       check=True, capture_output=True, timeout=30)
        world.write_text("world.irradiance models/light.irr 1\n" + world.read_text())
        report = json.loads(self.run_cli("assets","--query","light.irr"))
        self.assertTrue(report["passed"])
        asset, = report["assets"]
        self.assertEqual(asset["usage"]["users"], ["level:pines"])
        self.assertEqual(asset["usage"]["levels"], ["pines"])
        self.assertEqual(asset["current"]["bytes"],grid.stat().st_size)
        self.assertEqual(report["types"][".irr"],1)
        grid.unlink()
        report = json.loads(self.run_cli("assets","--query","light.irr",status=1))
        self.assertEqual(report["issues"][0]["file"], "models/light.irr")

    def test_projection_dependencies(self):
        slide = self.game/"models/window.png"
        slide.write_bytes((self.game/"models/matte.png").read_bytes())
        world = self.game/"pines.world"
        world.write_text("world.projections models/window.png\n1.projector 3 2 4 2 .3\n" + world.read_text())
        report = json.loads(self.run_cli("assets","--query","window.png"))
        self.assertTrue(report["passed"])
        usage = report["assets"][0]["usage"]
        self.assertEqual(sorted(usage["users"]), ["body:pines:1","level:pines"])
        self.assertEqual(usage["levels"], ["pines"])
        slide.unlink()
        report = json.loads(self.run_cli("assets","--query","window.png",status=1))
        self.assertEqual(report["issues"][0]["file"], "models/window.png")

    def test_decal_dependencies(self):
        sheet = self.game/"models/marks.png"
        sheet.write_bytes((self.game/"models/matte.png").read_bytes())
        world = self.game/"pines.world"
        world.write_text("1.decal 3 2 .3 2 .4\n1.fade alert\nvalue.alert 1\n"
                         "world.decals models/marks.png\n"+world.read_text())
        report = json.loads(self.run_cli("assets","--query","marks.png"))
        self.assertTrue(report["passed"])
        usage = report["assets"][0]["usage"]
        self.assertEqual(sorted(usage["users"]), ["body:pines:1","level:pines"])
        self.assertEqual(usage["levels"], ["pines"])
        sheet.unlink()
        report = json.loads(self.run_cli("assets","--query","marks.png",status=1))
        self.assertEqual(report["issues"][0]["file"], "models/marks.png")

    def test_asset_dependencies(self):
        def audit(*args, status=0):
            return json.loads(self.run_cli("assets",*args,status=status))
        initial = audit("--query","normal.png")
        self.assertTrue(initial["passed"])
        normal = initial["assets"][0]
        self.assertEqual(normal["usage"]["levels"],["gorge","pines","summit"])
        self.assertIn("models/courier.gltf",normal["usage"]["models"])
        self.assertIn("provider",audit("--query","courier.recipe")["assets"][0]["current"]["recipe"])
        self.run_cli("save","art")
        path = self.game/"models/normal.png"
        path.write_bytes((self.game/"models/matte.png").read_bytes())
        diff = audit("--baseline","art")
        self.assertEqual(diff["matches"],1)
        self.assertEqual(diff["assets"][0]["previous"],normal["current"])
        self.assertNotEqual(diff["assets"][0]["current"],normal["current"])
        wave = audit("--query","bell.wav")["assets"][0]
        self.assertIn("sound:bell",wave["usage"]["users"])
        self.assertGreater(wave["current"]["audio"]["frames"],0)
        path.unlink()
        self.assertEqual(audit(status=1)["issues"][0]["file"],"models/normal.png")
        src = self.game/"models/courier.gltf"
        obj = read(src)
        obj["images"][0]["uri"] = "../../outside.png"
        write_json(src,obj)
        self.assertTrue(any("Nonlocal" in e["error"] for e in audit(status=1)["issues"]))

    def test_mounted_preview_and_replay(self):
        manifest=self.game/"auteur.json"
        data=read(manifest)
        data["cases"]["win"]["ticks"]=10
        write_json(manifest,data)
        world=self.game/"pines.world"
        world.write_text("""790.model models/courier.gltf
790.mount 14
790.slide y lift
790.show awake
790.position 0 0 1
value.lift .25
value.awake 1
""" + world.read_text())
        (self.game/"rules/example.ts").write_text("""
        rule("example", w => {
            if(w.tick===1) w.body(14)!.place(8,0,4);
            if(w.tick===3) w.set("lift",1.25);
            if(w.tick===4) w.set("awake",0);
            if(w.tick===5) w.set("awake",1);
        });""")
        out=self.game.parent/"mounted.html"
        self.run_cli("studio",out,"--case","win","--at","4","--radius","2")
        data=json.loads(out.read_text().split('id="data">',1)[1].split('</script>',1)[0])
        part,=data["preview"]["mounts"]
        self.assertEqual(part["parent"],"14")
        self.assertEqual(part["offset"],[0,.25,1])
        self.assertNotIn("790",[o["id"] for o in data["objects"]])
        self.assertGreater(part["geometry"],0)
        frames=data["replay"]["frames"]
        self.assertEqual([len(s["mounts"]) for s in frames],[1,1,1,0,1])
        first,second=frames[0]["mounts"][0],frames[2]["mounts"][0]
        self.assertEqual(first,["790",8,.25,5,0,0,0,1])
        self.assertEqual(second,["790",8,1.25,5,0,0,0,1])
        report=json.loads(self.run_cli("moment","--case","win","--query","790","--at","4"))
        self.assertEqual(report["bodies"],[])
        self.assertEqual(report["mounts"][0]["position"],second[1:4])
        self.assertEqual(report["hash"],frames[2]["hash"])

    def test_span_preview_dependencies_and_measured_length(self):
        manifest=self.game/"auteur.json"
        data=read(manifest)
        data["cases"]["win"]["ticks"]=10
        write_json(manifest,data)
        world=self.game/"pines.world"
        world.write_text("""790.model models/courier.gltf
790.mount 14
790.span 791 2 0 -1
790.end_slide -x pull
790.section .5 1
790.sag drop
value.drop .5
value.pull 1
791.body static
791.shape ball .2
791.position 14 0 5
""" + world.read_text())
        (self.game/"rules/example.ts").write_text("""
        rule("example", w => {
            if(w.tick===1) w.body(14)!.place(8,0,4);
            if(w.tick===3){w.set("drop",4); w.set("pull",2);}
        });""")
        links=json.loads(self.run_cli("dependencies","mount:pines:790"))["links"]
        refs={e["to"] for e in links if e["from"]=="mount:pines:790"}
        self.assertEqual(refs,{"body:pines:14","body:pines:791","asset:models/courier.gltf","value:drop","value:pull"})
        out=self.game.parent/"line.html"
        self.run_cli("studio",out,"--case","win","--at","4","--radius","2")
        data=json.loads(out.read_text().split('id="data">',1)[1].split('</script>',1)[0])
        part,=data["preview"]["mounts"]
        self.assertEqual((part["parent"],part["target"],part["end"]),("14","791",[1,0,-1]))
        self.assertEqual((part["sag"],part["section"]),(.5,[.5,1]))
        frames=data["replay"]["frames"]
        self.assertAlmostEqual(frames[0]["stretch"]["790"],12.5**.5,places=5)
        self.assertEqual(frames[2]["stretch"],{"790":5.})
        report=json.loads(self.run_cli("moment","--case","win","--query","790","--at","4"))
        item,=report["mounts"]
        self.assertEqual((item["target"],item["position"],item["length"]),("791",[11,-4,4],5.))
        self.assertEqual(report["hash"],frames[2]["hash"])

    def test_screen_artwork_tracks_live_values_in_replay(self):
        manifest=self.game/"auteur.json"
        data=read(manifest)
        data["cases"]["win"]["ticks"]=10
        write_json(manifest,data)
        atlas=self.game/"models/dial.png"
        atlas.write_bytes((self.game/"models/matte.png").read_bytes())
        level=self.game/"pines.world"
        level.write_text("""world.atlas models/dial.png
790.panel 14 27 90 12
790.crop 0 0 2 2
790.show gear 2
790.fill fuel x
790.opacity bright
value.gear 1
value.fuel .25
value.bright .5
""" + level.read_text())
        (self.game/"rules/example.ts").write_text("""
        rule("example", w => {
            if(w.tick===2) w.set("gear",2);
            if(w.tick===3) w.set("fuel",.75);
            if(w.tick===4) w.set("gear",0);
        });""")
        links=json.loads(self.run_cli("dependencies","panel:pines:790"))["links"]
        refs={e["to"] for e in links if e["from"]=="panel:pines:790"}
        self.assertEqual(refs,{"asset:models/dial.png","value:fuel","value:gear","value:bright"})
        report=json.loads(self.run_cli("assets","--query","dial.png"))
        self.assertEqual(report["assets"][0]["usage"]["users"],["level:pines","panel:pines:790"])
        clip=self.game.parent/"display.html"
        self.run_cli("studio",clip,"--case","win","--at","4","--radius","2")
        data=json.loads(clip.read_text().split('id="data">',1)[1].split('</script>',1)[0])
        from base64 import b64decode
        self.assertEqual(b64decode(data["replay"]["atlas"]),atlas.read_bytes())
        frames=data["replay"]["frames"]
        self.assertEqual([len(s.get("panels",[])) for s in frames],[0,1,1,0,0])
        self.assertEqual(frames[1]["panels"][0],["790",14,27,22.5,12,0,0,.5,2,.5])
        report=json.loads(self.run_cli("moment","--case","win","--query","790","--at","4"))
        self.assertEqual(report["total_panels"],1)
        self.assertEqual(report["panels"][0]["quads"],[dict(rect=[14,27,67.5,12],crop=[0,0,1.5,2],opacity=.5)])
        self.assertEqual(report["hash"],frames[2]["hash"])

    def test_offset_panel_clips_the_recording_without_taking_pointer_hover(self):
        manifest = self.game/"auteur.json"
        data = read(manifest)
        case = data["cases"]["win"]
        case["ticks"] = 6
        write_json(manifest, data)
        (self.game/case["inputs"]).write_text("0 1 +pointer_inside +pointer_x=8 +pointer_y=31\n")
        level = self.game/"pines.world"
        source = level.read_text()
        values = "value.dx 0\nvalue.dy 0\nvalue.fuel .5\n"
        level.write_text(values + """world.atlas models/matte.png
790.panel 14 27 64 16
790.crop 0 0 2 2
790.fill fuel x
790.offset dx dy
""" + source)
        (self.game/"rules/example.ts").write_text("""
        rule("example", w => {
            w.button("go","GO",{x:0,y:20,width:50,height:25});
            w.set("dx", [-30,604,626,0][w.tick] || 0);
            w.set("dy", w.tick===1 ? 325 : 0);
        });""")
        links = json.loads(self.run_cli("dependencies","panel:pines:790"))["links"]
        refs = {e["to"] for e in links if e["from"]=="panel:pines:790"}
        self.assertEqual(refs, {"asset:models/matte.png","value:fuel","value:dx","value:dy"})
        clip = self.game.parent/"offset.html"
        self.run_cli("studio",clip,"--case","win","--at","2","--radius","2")
        frames = json.loads(clip.read_text().split('id="data">',1)[1].split('</script>',1)[0])["replay"]["frames"]
        self.assertEqual(frames[1]["panels"], [["790",0,27,16,16,.5,0,.5,2,1]])
        self.assertEqual(frames[2]["panels"], [["790",618,352,22,8,0,0,.6875,1,1]])
        self.assertFalse(frames[3].get("panels"))
        self.assertEqual(frames[4]["panels"], frames[0]["panels"])
        report = json.loads(self.run_cli("moment","--case","win","--query","790","--at","2"))
        self.assertEqual(report["panels"][0]["quads"], [
            dict(rect=[618,352,22,8],crop=[0,0,.6875,1],opacity=1)])
        def layout():
            return json.loads(self.run_cli("layout","--case","win","--at","1"))
        over = layout()
        self.assertTrue(over["intervals"][0]["hovered"])
        self.assertEqual(over["hash"], frames[1]["hash"])
        level.write_text(values + source)
        bare = layout()
        self.assertEqual(bare["intervals"], over["intervals"])
        self.assertEqual(bare["hash"], over["hash"])

    def test_editor_geometry(self):
        import base64
        import zlib
        from .geometry import collect
        from .project import digest
        out=self.game.parent/"viewport.html"
        world=self.game/"pines.world"
        world.write_text(world.read_text().replace("world.complete",
            "98765.body static\n98765.shape box 1 1 1\nworld.complete"))
        original=world.read_bytes()
        self.run_cli("studio",out,"--view","3d","--stage","pines")
        text=out.read_text()
        self.assertIn("function openViewport()",text)
        data=json.loads(text.split('id="data">',1)[1].split('</script>',1)[0])
        objects={o["id"]:o for o in data["objects"]}
        self.assertEqual(objects["2"]["fov"],56)
        self.assertNotIn("98765",objects)
        preview=data["preview"]
        self.assertEqual(preview["engine"],digest(Project(self.game).engine))
        self.assertIn("98765",[o["id"] for o in preview["implicit"]])
        obj=objects["1"]
        self.assertEqual((obj["collider"],obj["dims"],obj["position"]),(1,[.5,0,0],[0,.5,0]))
        self.assertGreater(obj["geometry"],0)
        compact=self.game.parent/"shapes.bin"
        subprocess.run([Project(self.game).engine,"geometry",world,"--meshes","off","--out",compact],
                       check=True,capture_output=True,timeout=30)
        blob=compact.read_bytes()
        count=int.from_bytes(blob[8:12],"little")
        self.assertEqual(len(blob),16+count*84)
        self.assertEqual(blob[12:16],bytes(4))
        shapes={"objects":[{"id":"1"}]}
        self.assertEqual(collect(shapes,blob)["meshes"],[])
        shape=shapes["objects"][0]
        self.assertEqual(shape["geometry"],0)
        for key in ("collider","dims","quaternion","rgb","tint"):
            self.assertEqual(shape[key],obj[key])
        model=preview["meshes"][obj["geometry"]-1]
        self.assertGreater(model["width"]*model["height"],0)
        for mesh in preview["meshes"]:
            raw=zlib.decompress(base64.b64decode(mesh["deflate"],validate=True))
            self.assertEqual(len(raw),mesh["vertices"]*32+mesh["indices"]*4+mesh["width"]*mesh["height"]*4)
        self.run_cli("studio",out,status=2)
        self.assertEqual(out.read_text(),text)
        self.assertEqual(world.read_bytes(),original)
        for blob in (b"AUT3D001",b"AUT3D001"+bytes([1])+bytes(7),b"AUT3D001"+bytes(4)+bytes([1])+bytes(3)):
            with self.assertRaises(ValueError):
                collect(data,blob)

    def test_painted_and_plain_editor_vertices(self):
        import base64
        import struct
        import zlib
        from .geometry import collect
        data={"objects":[]}
        header=b"AUT3D004"+struct.pack("<3I",0,2,0)
        first=struct.pack("<5I",1,0,1,1,32)+struct.pack("<8f",1,2,3,0,1,0,.4,.7)+bytes(4)
        second=struct.pack("<4I",1,0,0,1)
        vertex=struct.pack("<11f",1,2,3,0,1,0,.4,.7,.5,.75,1)
        prefix=header+first+second
        full=prefix+struct.pack("<I",44)+vertex
        plain,painted=collect(data,full)["meshes"]
        self.assertNotIn("painted",plain)
        self.assertTrue(painted["painted"])
        self.assertEqual(painted["texture"],1)
        self.assertEqual(zlib.decompress(base64.b64decode(painted["deflate"])),vertex)
        for blob in (full[:-1],prefix,prefix+struct.pack("<I",36)+vertex[:-8]):
            with self.assertRaises(ValueError):
                collect(data,blob)

    def test_shared_editor_images(self):
        import base64
        import struct
        import zlib
        from .geometry import collect
        data={"objects":[]}
        pixel=bytes([17,71,180,255])
        image=struct.pack("<4I",0,0,1,1)+pixel
        vertices=struct.pack("<8f",1,2,3,0,1,0,.4,.7)
        shared=struct.pack("<4I",1,0,0,1)+vertices
        header=b"AUT3D003"+struct.pack("<3I",0,2,0)
        blob=header+image+shared
        meshes=collect(data,blob)["meshes"]
        self.assertNotIn("texture",meshes[0])
        self.assertEqual(meshes[1]["texture"],1)
        self.assertEqual([zlib.decompress(base64.b64decode(m["deflate"])) for m in meshes],
                         [pixel,vertices])
        self.assertEqual(collect(data,blob,include_meshes=False)["meshes"],[])
        for version in (1,2):
            legacy=f"AUT3D00{version}".encode()+struct.pack("<2I",0,1)
            if version==2:
                legacy+=bytes(4)
            self.assertEqual(collect(data,legacy+image)["meshes"],[meshes[0]])
        # Reject self and forward references, missing images, indirection,
        # truncated payloads and stray bytes, including in collider mode.
        bad=[header+shared+image,header+bytes(16)+shared,blob[:-1],blob+pixel,
             header+image+struct.pack("<4I",0,0,0,3),
             b"AUT3D003"+struct.pack("<3I",0,3,0)+image+shared+struct.pack("<4I",0,0,0,2)]
        for broken in bad:
            for include in (True,False):
                with self.assertRaises(ValueError):
                    collect(data,broken,include_meshes=include)

    def test_dialogue_branches(self):
        manifest=self.game/"auteur.json"
        data=read(manifest)
        data["cases"]={}
        for name,log in [("first","0 1 +ok\n2 1 -ok\n3 1 +ok\n4 1 -ok\n"),
                         ("last","0 1 +down\n1 1 -down\n2 1 +ok\n3 1 -ok\n4 1 +down\n5 1 -down\n6 1 +ok\n7 1 -ok\n"),
                         ("idle","")]:
            (self.game/f"takes/{name}.log").write_text(log)
            data["cases"][name]=dict(ticks=10,inputs=f"takes/{name}.log",expect="unfinished")
        write_json(manifest,data)
        self.run_cli("branches",status=2)
        levels=self.game/"game.levels"
        levels.write_text(levels.read_text().replace("levels.complete","dialogue pines ticket.dialogue\nlevels.complete"))
        (self.game/"ticket.dialogue").write_text(
            "dialogue 1\nstart 0 1 ticket\nnode ticket pilot question\nchoice hill book\nchoice lake book\n"
            "node book pilot ask\nchoice yes end mail 1\nchoice no ticket\ndialogue.complete\n")
        words=self.game/"ticket.strings"
        words.write_text("pilot Driver\nquestion Route?\nhill Hill #3\nlake Lake\nask Confirm?\nyes Yes\nno Again\n")
        report=json.loads(self.run_cli("branches","--cases","first","--limit","1",status=1))
        self.assertEqual((report["covered"],report["total"],report["truncated"]),(2,4,True))
        self.assertEqual(report["choices"][0]["route"],[2])
        self.assertEqual(report["choices"][0]["count"],0)
        self.run_cli("branches","--cases","first","--minimum","50")
        self.run_cli("branches","--cases","idle","--minimum","0",status=1)
        self.run_cli("branches","--minimum","101",status=2)
        all_cases=json.loads(self.run_cli("branches"))
        self.assertEqual(all_cases["covered"],4)
        self.assertEqual(all_cases["choices"][0]["text"],"Hill #3")
        self.assertEqual(all_cases["choices"][3]["route"],[1,2])
        self.assertEqual(all_cases["choices"][3]["first"]["picture"],7)
        trace=json.loads(self.run_cli("trace","--event","answer","--case","first"))
        self.assertEqual([x["answer"] for x in trace["pictures"]],["pines:4","pines:7"])
        source=trace["pictures"][0]["panel_sources"]
        self.assertEqual(source["message"],dict(file="ticket.strings",line=5,source_key="text:pines:ask"))
        self.assertEqual(source["replies"][1]["source_key"],"text:pines:no")
        self.assertEqual(source["speaker"]["source_key"],"text:pines:pilot")
        refs=json.loads(self.run_cli("dependencies","reply:pines:book:yes"))
        self.assertIn("value:mail",[x["to"] for x in refs["links"] if x["relation"]=="sets"])
        req=dict(jsonrpc="2.0",id=1,method="tools/call",params=dict(name="branches",arguments={}))
        reply=json.loads(self.run_cli("mcp",stdin=json.dumps(req)+"\n"))
        self.assertEqual(all_cases,json.loads(reply["result"]["content"][0]["text"]))
        words.write_text(words.read_text().replace("Hill #3","Summit"))
        changed=json.loads(self.run_cli("branches","--cases","first",status=1))
        self.assertNotEqual(changed["source"],report["source"])

    def test_dialogue_editor(self):
        manifest=self.game/"auteur.json"
        data=read(manifest)
        data["cases"]["win"]["ticks"]=10
        write_json(manifest,data)
        levels=self.game/"game.levels"
        levels.write_text(levels.read_text().replace("levels.complete","dialogue pines talk.dialogue\nlevels.complete"))
        (self.game/"talk.dialogue").write_text(
            "dialogue 1\nstart 0 1 ask\nnode ask driver question\nchoice yes end\nchoice no ask\ndialogue.complete\n")
        words=self.game/"talk.strings"
        original=b"driver Guest\r\n# Keep this line\r\n  question   Exit </script> now?   \r\nyes Yes\nno Again\nunused Extra"
        words.write_bytes(original)
        page=self.game.parent/"editor.html"
        self.run_cli("dialogue",page,"--cases","win")
        html=page.read_text()
        self.assertNotIn("Exit </script>",html)
        graph=json.loads(html.split('id="data">',1)[1].split('</script>',1)[0])["graph"]
        self.assertEqual(graph["words"]["question"]["text"],"Exit </script> now?")
        self.assertNotIn("unused",graph["words"])
        change={"key":"question","from":"Exit </script> now?","to":"Continue #2?"}
        other={"key":"yes","from":"Yes","to":"Of course"}
        patch=dict(format=1,stage="pines",file="talk.strings",words=[change,other])
        file=self.game.parent/"edits.json"
        for bad in ([change,change],[dict(change,key="unused")],[dict(change,to="Title\nno End")],
                    [change,dict(other,to="Again")],[change,dict(other,to="🍃")],[dict(other,to="X"*39)]):
            write_json(file,dict(patch,words=bad))
            self.run_cli("apply",file,status=2)
            self.assertEqual(words.read_bytes(),original)
        write_json(file,patch)
        self.run_cli("apply",file,"--dry-run")
        self.assertEqual(words.read_bytes(),original)
        result=json.loads(self.run_cli("apply",file))
        updated=original.replace(b"Exit </script> now?",b"Continue #2?").replace(b"Yes",b"Of course")
        self.assertEqual(words.read_bytes(),updated)
        self.run_cli("apply",file,status=2)
        words.write_bytes(updated.replace(b"Of course",b"Edited"))
        self.run_cli("undo",result["undo"],status=2)
        words.write_bytes(b"# New line\r\n"+updated)
        self.run_cli("undo",result["undo"])
        self.assertEqual(words.read_bytes(),b"# New line\r\n"+original)

    def test_emitters(self):
        manifest=self.game/"auteur.json"
        config=read(manifest)
        config["cases"]["win"]["ticks"]=82
        write_json(manifest,config)
        rule=self.game/"rules/ping.ts"
        rule.write_text("""rule("ping",w=>{
  if(w.tick===66 || w.tick===72)w.soundAt("stamp",w.body(1)!.position);
  if(w.tick===76)w.sound("hop");
});""")
        args=["emitters","--case","win","--stage","pines","--body","1","--sounds","stamp"]
        result=json.loads(self.run_cli(*args))
        self.assertEqual(result["counts"],{"stamp":2})
        self.assertLess(result["worst"]["error_mm"],1)
        self.assertEqual(result["examples"][0]["decision_tick"],66)
        self.assertEqual(result["examples"][0]["pcm_frame"],67*800)
        request=dict(id=1,method="tools/call",jsonrpc="2.0",params=dict(name="emitters",
                     arguments=dict(case="win",body=1,sounds="stamp",stage="pines")))
        reply=json.loads(self.run_cli("mcp",stdin=json.dumps(request)+"\n"))
        self.assertEqual(result,json.loads(reply["result"]["content"][0]["text"]))
        problem=json.loads(self.run_cli(*args[:-1],"stamp,hop,bell",status=1))
        self.assertEqual(problem["missing"],["bell"])
        self.assertEqual(problem["first_error"]["error"],"no spatial origin")
        self.run_cli(*args,"--tolerance-mm","-1",status=2)
        self.run_cli(*args[:6],"99",*args[7:],status=1)
        rule.write_text(rule.read_text().replace("w.body(1)!.position","{x:1,y:.5,z:0}"))
        wrong=json.loads(self.run_cli(*args,status=1))
        self.assertGreater(wrong["worst"]["error_mm"],900)
        self.assertEqual(wrong["failures"],2)

    def test_sightline(self):
        from .sightline import hit, project
        from math import sqrt
        pose=[0,0,0,0,0,0,1]
        self.assertAlmostEqual(hit((0,0,2),(0,0,-4),pose,1,(1,0,0)),.25)
        self.assertAlmostEqual(hit((0,3,0),(0,-6,0),pose,2,(.5,2,0)),.25)
        self.assertAlmostEqual(hit((0,0,2),(0,0,-4),pose,2,(.5,2,0)),.375)
        self.assertIsNone(hit((1,0,2),(0,0,-4),pose,2,(.5,2,0)))
        self.assertIsNone(hit((0,0,2),(0,0,-.5),pose,0,(1,1,1)))
        rotated=[0,0,0,0,sqrt(.5),0,sqrt(.5)]
        self.assertAlmostEqual(hit((0,0,2),(0,0,-4),rotated,0,(2,1,.5)),.25)
        camera=dict(position=(0,0,4),target="0 0 0",fov=90)
        self.assertIsNone(project(camera,(0,0,6)))
        self.assertAlmostEqual(project(camera,(0,4,0))[1],0)
        self.game = self.game.parent/"camera"
        self.run_cli("new","--template","empty")
        (self.game/"scene.world").write_text("""1.view 60
1.position 0 0 5
1.target 0 0 0
2.body static
2.shape box 1 1 1
2.position 0 0 0
3.body static
3.shape box .8 1 .8
3.position 0 0 3
world.complete
""")
        (self.game/"rules/main.ts").write_text("""rule("look",w=>{
  if(w.tick===3) w.body(3)!.place(8,0,3);
  if(w.tick===6) w.body(2)!.place(12,0,0);
});
""")
        args=["sightline","--case","smoke","--radius","5","--at","5","--body","2"]
        result=json.loads(self.run_cli(*args))
        self.assertEqual(result["counts"],dict(blocked=4,clear=3,outside=4))
        self.assertEqual(result["spans"][0]["blocker"],"3")
        # A projected center can be in frame even when its ray is blocked.
        shot=json.loads(self.run_cli("moment","--case","smoke","--at","1","--query","2"))
        self.assertEqual(shot["bodies"][0]["screen_center"],[.5,.5])
        self.assertEqual(result["at"]["screen"],[.5,.5])
        self.assertEqual(result["at"]["status"],"clear")
        self.run_cli(*args[:-1],"100",status=2)
        request = dict(id=1,method="tools/call",jsonrpc="2.0",
                       params=dict(name="sightline",arguments=dict(case="smoke",at=5,radius=5,body=2)))
        reply = json.loads(self.run_cli("mcp",stdin=json.dumps(request)+"\n"))
        self.assertEqual(result,json.loads(reply["result"]["content"][0]["text"]))

    def test_spatial_window(self):
        manifest=self.game/"auteur.json"
        data=read(manifest)
        data["cases"]["win"]["ticks"]=12
        write_json(manifest,data)
        (self.game/"rules/example.ts").write_text("""
        rule("example", w => {
            if(w.tick===1) w.body(14)!.place(8,0,4);
            if(w.tick===6) w.body(14)!.place(0,0,4);
        });""")
        out=self.game.parent/"moment.html"
        self.run_cli("studio",out,"--case","win","--at","5","--radius","2")
        data=json.loads(out.read_text().split('id="data">',1)[1].split('</script>',1)[0])
        clip=data["replay"]
        self.assertEqual(clip["stage"],"pines")
        self.assertEqual([x["picture"] for x in clip["frames"]],list(range(3,8)))
        def body(sample):
            return [o[1:4] for o in sample["updates"] if o[0]=="14"]
        self.assertEqual([body(row) for row in clip["frames"]],[[[8,0,4]],[],[],[],[[0,0,4]]])
        report=json.loads(self.run_cli("moment","--case","win","--at","5","--query","14"))
        self.assertEqual(report["file"],"pines.world")
        self.assertIsNone(report["bodies"][0]["screen_center"])
        trace=json.loads(self.run_cli("trace","--case","win","--at","5","--radius","1","--body","14"))
        self.assertTrue(trace["cached"])
        self.assertEqual(trace["body_hint"]["missing"],3)
        self.assertEqual(trace["body_hint"]["moment"],dict(case="win",at=5,query="14"))
        self.assertIsNone(trace["pictures"][1]["body"])
        self.assertEqual(report["hash"],clip["frames"][2]["hash"])
        self.assertEqual(report["stamp"],clip["stamp"])
        self.assertEqual(report["total"],1)
        self.assertEqual(report["bodies"][0]["position"],[8,0,4])
        self.assertEqual(report["bodies"][0]["authored"]["position"],[0,-.275,4])
        req=dict(jsonrpc="2.0",id=1,method="tools/call",
                 params=dict(name="moment",arguments=dict(case="win",at=5,query="14")))
        reply=json.loads(self.run_cli("mcp",stdin=json.dumps(req)+"\n"))
        self.assertEqual(report,json.loads(reply["result"]["content"][0]["text"]))
        for bad in (["--radius","121"],["--stage","pines"],["--view","top"]):
            self.run_cli("studio",out.with_suffix(".bad"),"--case","win","--at","5",*bad,status=2)
        self.run_cli("moment","--case","win","--at","13",status=2)

    def test_scene_edit(self):
        world = self.game/"pines.world"
        world.write_bytes(world.read_bytes().replace(b"1.position 0 0.5 0\n",
                          b"  1.position 0  0.50 0   # original\r\n"))
        original = world.read_bytes()
        obj = json.loads(self.run_cli("scene","--query","1"))["objects"][0]
        self.assertEqual(obj["id"],"1")
        patch = self.game.parent/"move.json"
        move = {"field":obj["field"],"from":obj["original"],"to":"1 0.5 -1"}
        data = dict(format=1,stage="pines",file="pines.world",moves=[move])
        write_json(patch,data)
        self.run_cli("apply",patch,"--dry-run")
        self.assertEqual(world.read_bytes(),original)
        result = json.loads(self.run_cli("apply",patch))
        moved = original.replace(b"0  0.50 0",b"1 0.5 -1")
        self.assertEqual(world.read_bytes(),moved)
        self.run_cli("apply",patch,status=2)
        world.write_bytes(b"# separate change\n"+moved)
        self.run_cli("undo",result["undo"])
        self.assertEqual(world.read_bytes(),b"# separate change\n"+original)
        self.run_cli("undo",result["undo"],status=2)
        before = world.read_bytes()
        for bad in ("0 0 0\nworld.complete", "NaN 2 3", "1e90 1 4", "0 0"):
            write_json(patch,dict(data,moves=[dict(move,to=bad)]))
            self.run_cli("apply",patch,status=2)
            self.assertEqual(world.read_bytes(),before)
        write_json(patch,dict(data,moves=[move,move]))
        self.run_cli("apply",patch,status=2)
        write_json(patch,data)
        for key in ["1.position","1"]:
            world.with_suffix(".director").write_text(f"590.fixed {key}\n")
            self.run_cli("apply",patch,status=2)
            self.assertEqual(world.read_bytes(),before)

    def test_independent_scene_edits(self):
        from unittest.mock import patch
        from .scene import undo
        world=self.game/"pines.world"
        original=world.read_bytes()
        first=self.game.parent/"player.json"
        second=self.game.parent/"platform.json"
        def proposal(path,field,before,after):
            move={"field":field,"from":before,"to":after}
            write_json(path,dict(format=1,stage="pines",file="pines.world",moves=[move]))
        proposal(first,"1.position","0 0.5 0","1 0.5 0")
        proposal(second,"14.position","0 -0.275 4","2 -0.275 4")
        a=json.loads(self.run_cli("apply",first))["undo"]
        # The second editor publishes after the first editor's undo has been
        # validated on an older copy. Force the order without a timing race.
        run=Project.run
        def intervening(candidate,*args,**kwargs):
            result=run(candidate,*args,**kwargs)
            self.other_undo=json.loads(self.run_cli("apply",second))["undo"]
            return result
        with patch.object(Project,"run",intervening):
            with self.assertRaisesRegex(ValueError,"Source changed during validation"):
                undo(Project(self.game),a)
        platform=original.replace(b"14.position 0 -0.275 4",b"14.position 2 -0.275 4")
        both=platform.replace(b"1.position 0 0.5 0",b"1.position 1 0.5 0")
        self.assertEqual(world.read_bytes(),both)
        edits=self.game/".auteur/edits"
        tokens=sorted(edits.iterdir())
        self.assertEqual(len(tokens),2)
        proposal(first,"1.position","0 0.5 0","-1 0.5 0")
        self.run_cli("apply",first,status=2)
        lock=edits/"publishing"
        lock.mkdir()
        with self.assertRaisesRegex(ValueError,"Retry"):
            undo(Project(self.game),a)
        lock.rmdir()
        self.assertEqual(world.read_bytes(),both)
        self.assertEqual(sorted(edits.iterdir()),tokens)
        self.run_cli("undo",a)
        self.assertEqual(world.read_bytes(),platform)
        self.run_cli("undo",self.other_undo)
        self.assertEqual(world.read_bytes(),original)

    def test_timing_edits(self):
        levels = self.game/"game.levels"
        levels.write_text(levels.read_text().replace("levels.complete","timeline pines start.timeline\nlevels.complete"))
        track = self.game/"start.timeline"
        original = b"timeline 1\r\ncut 0 2\r\n  sound  11 bell\r\ncut 21 2\r\n# cue sheet\r\ntimeline.complete\r\n"
        track.write_bytes(original)
        self.run_cli("save","early")
        cues = json.loads(self.run_cli("timeline"))
        row = cues["events"][1]
        edit = {"line":row["line"],"from":row["original"],"to":[14]}
        patch = self.game.parent/"timing.json"
        data = dict(format=1,stage="pines",file="start.timeline",timing=[edit])
        write_json(patch,data)
        report = json.loads(self.run_cli("apply",patch))
        self.assertEqual(track.read_bytes(),original.replace(b" 11 ",b" 14 "))
        self.run_cli("apply",patch,status=2)
        compare = json.loads(self.run_cli("compare","early","--case","win"))
        self.assertEqual(compare["different_states"],0)
        self.assertEqual(compare["first_presentation"]["sounds"]["picture"],11)
        self.assertIsNone(compare["cues_after"][0]["decision_tick"])
        self.assertEqual(compare["cues_after"][0]["picture"],14)
        self.run_cli("undo",report["undo"])
        self.assertEqual(track.read_bytes(),original)
        # Native timeline validation must refuse a second cut on the same tick.
        write_json(patch,dict(data,timing=[{"line":4,"from":"cut 21 2","to":[0]}]))
        self.run_cli("apply",patch,status=2)
        self.assertEqual(track.read_bytes(),original)
        write_json(patch,dict(data,timing=[dict(edit,to=["4\nrelease 19"])]))
        self.run_cli("apply",patch,status=2)
        self.assertEqual(track.read_bytes(),original)

    def test_engine_history(self):
        import os
        from .project import ENGINE, digest
        folder = self.game.parent/"trusted builds"
        self.assertEqual(json.loads(self.run_cli("versions"))["versions"],[])
        self.run_cli("save","early")
        self.run_cli("archive-engine",self.game/"archive",status=2)
        report = json.loads(self.run_cli("archive-engine",folder))
        copy = Path(report["path"])
        self.assertEqual(digest(copy),digest(ENGINE))
        self.assertEqual(json.loads(self.run_cli("archive-engine",folder)),report)
        # Simulate a later rebuild without changing the real executable.
        other = self.game.parent/"other"
        other.write_text("placeholder")
        def command(binary, action, *args):
            return subprocess.run([ROOT/"auteur",action,self.game,*args],
                    capture_output=True,text=True,env=dict(os.environ,AUTEUR_ENGINE=str(binary)))
        data = json.loads(command(other,"versions").stdout)
        self.assertTrue(data["versions"][0]["intact"])
        self.assertFalse(data["versions"][0]["engine_matches"])
        denied = command(other,"compare","early","--case","win")
        self.assertEqual(denied.returncode,2)
        self.assertIn(report["engine"],denied.stderr)
        accepted = command(copy,"compare","early","--case","win")
        self.assertEqual(accepted.returncode,0,accepted.stderr)
        self.assertEqual(json.loads(accepted.stdout)["different_states"],0)
        copy.write_text("damaged")
        self.run_cli("archive-engine",folder,status=2)
        self.assertEqual(copy.read_text(),"damaged")
        self.run_cli("save","later")
        (self.game/".auteur/versions/early/game/play.keys").unlink()
        (self.game/"auteur.json").write_text("unfinished")
        rows = json.loads(self.run_cli("versions",status=1))["versions"]
        self.assertEqual([r["intact"] for r in rows],[False,True])

    def test_action_sweep(self):
        from .project import digest, inventory
        self.game = self.game.parent/"timing"
        self.run_cli("new","--template","empty")
        (self.game/"rules/main.ts").write_text("""rule("gate",w=>{
  if(w.outcome) return;
  if(w.tick>=9 && w.tick<11 && w.player(2).pressed("brace") &&
      w.player(1).value("axis")===-11) w.report("won",w.tick);
  else if(w.tick>14) w.report("lost");
});
""")
        (self.game/"play.keys").write_text("f brace 2\nq axis\n")
        take=self.game/"takes/smoke.log"
        take.write_text("0 1 +axis=-11\n15 1 -axis\n")
        cfg=read(self.game/"auteur.json")
        cfg["cases"]["smoke"]["expect"]="lost"
        write_json(self.game/"auteur.json",cfg)
        saved=inventory(self.game)
        out=self.game.parent/"sweep"
        args=("2:brace","--start","8","--end","11","--goal","won","--duration","2")
        report=json.loads(self.run_cli("sweep",*args,"--out",out))
        self.assertEqual(read(out/"report.json"),report)
        self.assertEqual(report["matches"],[9,10])
        self.assertFalse(report["original_matched"])
        self.assertTrue(report["original"]["passed"])
        # Only two presses affect the world. The raw controls still differ in all four trials.
        self.assertEqual([r["first_input"] for r in report["trials"]],[8,9,10,11])
        self.assertEqual([r["first"] for r in report["trials"]],[None,10,11,None])
        for r in report["trials"]:
            self.assertEqual(digest(out/r["file"]),r["input_sha256"])
            self.assertEqual(r["changed_samples"],2)
        self.assertEqual(inventory(self.game),saved)
        scored=self.game.parent/"points"
        best=json.loads(self.run_cli("sweep",*args,"--min-score","10","--out",scored))
        self.assertEqual(best["matches"],[10])
        self.assertFalse(best["original_matched"])
        self.assertEqual([r["result"]["score"] for r in best["trials"]],[0,9,10,0])
        score_copy=self.game.parent/"score-copy"
        receipt=json.loads(self.run_cli("import-trial",scored,score_copy,"--case","best","--at","10"))
        self.assertEqual(receipt["min_score"],10)
        self.assertTrue(receipt["matched"])
        self.assertEqual(receipt["result"]["score"],10)
        self.run_cli("sweep",*args,"--out",out,status=2)
        self.run_cli("sweep",*args,"--out",self.game/"results",status=2)
        self.run_cli("sweep","2:typo","--start","0","--end","0",status=2)
        for option,value in [("end",40),("duration",60),("jobs",5),("step",0),("value",2**31)]:
            self.run_cli("sweep",*args,"--"+option,str(value),status=2)
        req=dict(jsonrpc="2.0",id=4,method="tools/call",params=dict(name="sweep",
                 arguments=dict(case="smoke",control="2:brace",start=9,end=9,goal="won")))
        reply=json.loads(self.run_cli("mcp",stdin=json.dumps(req)+"\n"))
        self.assertEqual(json.loads(reply["result"]["content"][0]["text"])["matches"],[9])
        req["params"]["arguments"]["min_score"]=10
        reply=json.loads(self.run_cli("mcp",stdin=json.dumps(req)+"\n"))
        self.assertEqual(json.loads(reply["result"]["content"][0]["text"])["matches"],[])
        req["params"]["arguments"]["out"]=str(self.game.parent/"outside")
        reply=json.loads(self.run_cli("mcp",stdin=json.dumps(req)+"\n"))
        self.assertTrue(reply["result"]["isError"])
        self.assertFalse((self.game.parent/"outside").exists())
        take.write_bytes((out/"tick-9.log").read_bytes())
        replay=json.loads(self.run_cli("check",status=1))
        self.assertEqual(replay["hash"],report["trials"][1]["result"]["hash"])
        self.assertEqual(replay["result"],"won")
        release=json.loads(self.run_cli("sweep","2:brace","--start","9","--end","9",
                                       "--duration","2","--value","0"))
        self.assertEqual(release["matches"],[9])
        self.assertEqual(release["trials"][0]["result"]["hash"],report["original"]["hash"])

    def test_joint_sweep(self):
        from .project import inventory
        self.game=self.game.parent/"together"
        self.run_cli("new","--template","empty")
        (self.game/"rules/main.ts").write_text("""rule("together",w=>{
  if(w.outcome || w.tick!==9)return;
  const ready= !w.player(1).held("go") && !w.player(2).held("go") && w.player(1).held("grab");
  w.report(ready?"won":"lost");
});""")
        (self.game/"play.keys").write_text("w go 1\nup go 2\ne grab 1\n")
        (self.game/"takes/smoke.log").write_text("0 1 +go +grab\n9 2 +go\n12 1 -go -grab\n12 2 -go\n")
        before=inventory(self.game)
        args=("--start","8","--end","8","--duration","2","--value","0","--goal","won")
        for single in ("1:go","2:go"):
            self.assertEqual(json.loads(self.run_cli("sweep",single,*args))["matches"],[])
        group="1:go,2:go"
        out=self.game.parent/"joint"
        report=json.loads(self.run_cli("sweep",group,*args,"--out",out))
        self.assertEqual(report["matches"],[8])
        trial,=report["trials"]
        self.assertEqual(trial["changed_samples"],2)
        self.assertEqual(trial["changed_by_control"],{"1:go":2,"2:go":1})
        self.assertEqual(trial["first_input"],8)
        self.assertEqual(trial["first"],10)
        req=dict(jsonrpc="2.0",id=4,method="tools/call",params=dict(name="sweep",
            arguments=dict(case="smoke",control=group,start=8,end=8,duration=2,value=0,goal="won")))
        reply=json.loads(self.run_cli("mcp",stdin=json.dumps(req)+"\n"))
        self.assertEqual(json.loads(reply["result"]["content"][0]["text"])["matches"],[8])
        # Release only at tick 9. Extending the hold instead cannot win.
        first=("--start","8","--end","8","--goal","won","--value","1","--duration","1")
        self.assertEqual(json.loads(self.run_cli("sweep",group,*first))["matches"],[])
        second=("--then-value","0","--then-duration","1")
        fixed=json.loads(self.run_cli("sweep",group,*first,*second))
        self.assertEqual(fixed["matches"],[8])
        self.assertEqual(fixed["trials"][0]["changed_by_control"],{"1:go":1,"2:go":2})
        req["params"]["arguments"].update(value=1,duration=1,then_value=0,then_duration=1)
        reply=json.loads(self.run_cli("mcp",stdin=json.dumps(req)+"\n"))
        self.assertEqual(json.loads(reply["result"]["content"][0]["text"])["matches"],[8])
        for options in (second[:2],second[2:],second[:-1]+("0",),second[:-1]+("60",),
                        ("--then-value",str(2**31),"--then-duration","1")):
            self.run_cli("sweep",group,*first,*options,status=2)
        for bad in ("1:go,","1:go,1:go","1:go,3:go",",".join(f"1:g{i}" for i in range(9))):
            self.run_cli("sweep",bad,*args,status=2)
        self.assertEqual(before,inventory(self.game))

    def test_import_trial(self):
        from .project import inventory, digest
        self.game=self.game.parent/"trial"
        self.run_cli("new","--template","empty")
        (self.game/"play.keys").write_text("g done 1\n")
        (self.game/"rules/main.ts").write_text('rule("finish",w=>{if(!w.outcome && w.player(1).pressed("done"))w.report("won");});\n')
        parent=inventory(self.game)
        folder=self.game.parent/"logs"
        data=json.loads(self.run_cli("sweep","1:done","--start","4","--end","5",
                                     "--duration","2","--goal","won","--out",folder))
        copy=self.game.parent/"candidate"
        def promote(at=4,case="timed",status=2):
            return self.run_cli("import-trial",folder,copy,"--case",case,"--at",str(at),status=status)
        promote(at=8)
        promote(case="smoke")
        promote(case="../late")
        take=folder/"tick-4.log"
        original=take.read_bytes()
        take.write_bytes(original+b"40 1 +done\n")
        promote()
        altered=read(folder/"report.json")
        altered["trials"][0]["input_sha256"]=digest(take)
        write_json(folder/"report.json",altered)
        promote()
        take.write_bytes(original)
        altered["trials"][0]["input_sha256"]=digest(take)
        altered["trials"][0]["states_sha256"]="0"*64
        write_json(folder/"report.json",altered)
        promote()
        write_json(folder/"report.json",data)
        game_rule=self.game/"rules/main.ts"
        rule=game_rule.read_bytes()
        game_rule.write_bytes(rule+b"\n")
        promote()
        game_rule.write_bytes(rule)
        self.assertFalse(copy.exists())
        # A sweep seeking a win from an unfinished parent needs its own expectations.
        self.run_cli("import-trial",folder,copy,"--case","timed","--at","4","--keep-checks",status=2)
        self.assertFalse(copy.exists())
        receipt=json.loads(promote(status=0))
        self.assertEqual(receipt["omitted"],{"expect":"unfinished"})
        self.assertEqual(receipt["retained"],{})
        self.assertEqual(receipt["states"],61)
        self.assertEqual(receipt["result"]["hash"],data["trials"][0]["result"]["hash"])
        self.assertEqual(receipt["states_sha256"],data["trials"][0]["states_sha256"])
        self.assertEqual(receipt["case"],"timed")
        self.assertEqual(receipt["parent"],"smoke")
        self.assertEqual((copy/"takes/timed.log").read_bytes(),original)
        self.assertEqual(read(copy/"auteur.json")["cases"]["smoke"],read(self.game/"auteur.json")["cases"]["smoke"])
        self.assertTrue((copy/".auteur/trial.json").is_file())
        self.assertEqual(parent,inventory(self.game))
        promote()

    def test_keep_trial_checks(self):
        folder=self.game.parent
        self.game=folder/"guarded"
        self.run_cli("new","--template","empty")
        self.run_cli("extend","signal")
        (self.game/"play.keys").write_text("f skip\n")
        world=self.game/"scene.world"
        world.write_text("2.body dynamic\n2.shape ball .2\n2.position 0 2 0\n"+world.read_text().replace("world.complete","value.lit 1\nworld.complete"))
        (self.game/"rules/main.ts").write_text("""rule("gate",w=>{
  const skip=w.player(1).held("skip");
  if(w.tick===2 && skip)w.body(2)!.push(40,0,0);
  if(w.tick===4 && skip)w.set("lit",0);
  if(w.tick===5)w.report("won",skip?8:9);
});""")
        meta=self.game/"extensions/signal/extension.json"
        lamp=dict(description="Check the lamp",case="smoke",checks=[dict(value="lit",reduce="last",min=1)])
        write_json(meta,dict(read(meta),tools=dict(lamp=lamp)))
        cfg=read(self.game/"auteur.json")
        guards=dict(expect="won",physics={"speed":20},require=["outcome won 9"],checks={"signal.lamp":"Keep the lamp on."})
        cfg["cases"]["smoke"].update(guards)
        write_json(self.game/"auteur.json",cfg)
        logs=folder/"logs"
        data=json.loads(self.run_cli("sweep","1:skip","--start","2","--end","5","--jobs","1",
                                     "--goal","won","--min-score","8","--out",logs))
        self.assertEqual(data["matches"],[2,3,4,5])
        self.assertEqual([t["result"]["passed"] for t in data["trials"]],[False,True,False,False])
        dest=folder/"kept"
        def promote(out,at,*flags,status=0):
            return self.run_cli("import-trial",logs,out,"--case","skip","--at",str(at),*flags,status=status)
        # A speed breach, missed lamp or missed score must block the copy even with a matching goal.
        self.assertFalse(data["trials"][0]["result"]["physics"]["speed"]["passed"])
        promote(dest,2,"--keep-checks",status=2)
        self.assertFalse(dest.exists())
        for at in (4,5):
            promote(dest,at,"--keep-checks",status=2)
            self.assertFalse(dest.exists())
        loose=json.loads(promote(folder/"loose",5))
        self.assertEqual(loose["retained"],dict(expect="won"))
        self.assertEqual(loose["omitted"],dict(require=guards["require"],checks=guards["checks"],physics=guards["physics"]))
        strict=json.loads(promote(dest,3,"--keep-checks"))
        self.assertEqual(strict["retained"],guards)
        self.assertEqual(strict["omitted"],{})
        self.assertEqual(strict["search_only"],dict(min_score=8))
        self.assertEqual(read(dest/".auteur/trial.json")["retained"],guards)
        self.assertEqual(strict["result"]["required"][0]["tool"],"signal.lamp")
        self.assertTrue(strict["result"]["physics"]["speed"]["passed"])
        kept=read(dest/"auteur.json")["cases"]["skip"]
        self.assertEqual(kept,dict(cfg["cases"]["smoke"],inputs="takes/skip.log"))

    def test_caption_capacity(self):
        self.game=self.game.parent/"screen"
        self.run_cli("new","--template","empty")
        self.run_cli("extend","ui")
        path=self.game/"extensions/ui/extension.json"
        checks=[dict(event="control:hint",min=60),dict(event="clipped:hint",max=0),
                dict(event="clipped:typo",max=0)]
        save=dict(description="Check all captions",case="smoke",checks=checks)
        write_json(path,dict(read(path),tools={"fit":save}))
        rule=self.game/"rules/main.ts"
        rule.write_text("""rule("draw",w=>{
  w.button("hint",w.tick===9 ? "TOO LONG" : "FITS",{x:10,y:15,width:68,height:24});
});""")
        marks=json.loads(self.run_cli("trace","--event","clipped","--radius","1"))
        self.assertEqual(marks["markers"],[10])
        self.assertEqual([p["clipped"] for p in marks["pictures"]],
                         [[],[dict(name="hint",length=8,fits=5)],[]])
        check=json.loads(self.run_cli("tool","ui.fit",status=1))["checks"]
        self.assertEqual(check[0]["observed"],60)
        self.assertEqual(check[1]["samples"],60)
        self.assertEqual(check[1]["pictures"],[10])
        self.assertFalse(check[2]["passed"])
        self.assertEqual(check[2]["samples"],0)
        rule.write_text(rule.read_text().replace("68","104"))
        checks.pop()
        write_json(path,dict(read(path),tools={"fit":save}))
        self.assertTrue(json.loads(self.run_cli("tool","ui.fit"))["passed"])

    def test_event_alignment(self):
        self.game=self.game.parent/"timing"
        self.run_cli("new","--template","empty")
        world=self.game/"scene.world"
        world.write_text(world.read_text().replace("world.complete","value.step 0\nvalue.fruit 0\nworld.complete"))
        code=self.game/"rules/main.ts"
        code.write_text("""rule("play",w=>{
  if(w.player(1).pressed("eat")) {
    w.set("step",w.value("step")+1);
    w.set("fruit",w.value("fruit")+2);
  }
});""")
        cfg=read(self.game/"auteur.json")
        for key,times in (("smoke",[4,11,18]),("slow",[4,23,42]),("short",[4])):
            cfg["cases"][key]=dict(cfg["cases"]["smoke"],inputs="takes/"+key+".log")
            (self.game/cfg["cases"][key]["inputs"]).write_text("".join(
                f"{tick} 1 +eat\n{tick+1} 1 -eat\n" for tick in times))
        write_json(self.game/"auteur.json",cfg)
        options=("--event","value:step","--values","step,fruit")
        def compare(*args):
            return json.loads(self.run_cli("align",*options,*args))
        self.run_cli("save","early")
        same=compare("--other","slow")
        self.assertTrue(same["same_observations"])
        self.assertEqual((same["timing_changes"],same["max_tick_offset"]),(2,24))
        self.assertEqual(same["before"]["count"],3)
        lost=compare("--other","short","--limit","1")
        self.assertEqual(lost["differences"],2)
        self.assertTrue(lost["truncated"])
        self.assertIsNone(lost["changes"][0]["after"])
        self.run_cli("align",*options,"--other","slow","--baseline","early",status=2)
        self.run_cli("align",*options,"--other","slow","--values","missing",status=2)
        self.run_cli("align",*options,"--other","slow","--event","value:missing",status=2)
        code.write_text(code.read_text().replace("+2","+1"))
        result=compare("--baseline","early")
        self.assertEqual(result["differences"],3)
        self.assertEqual(result["changes"][0]["changed"],["fruit"])
        self.assertEqual(result["changes"][0]["before"]["picture"],5)
        (self.game/"takes/smoke.log").write_text("2 1 +eat\n")
        self.run_cli("align",*options,"--baseline","early",status=2)

    def test_panel_detects_a_win_outside_the_required_limits(self):
        self.game=self.game.parent/"gust"
        self.run_cli("new","--template","empty")
        self.run_cli("extend","weather")
        world=self.game/"scene.world"
        world.write_text(world.read_text().replace("world.complete","value.wind 1\nworld.complete"))
        (self.game/"rules/main.ts").write_text('rule("test",w=>{if(w.tick===4)w.report("won",100);});')
        cfg=read(self.game/"auteur.json")
        reason="Watch gusts </script> before delivery"
        cfg["cases"]["smoke"].update(expect="won",checks={"weather.safe":reason})
        write_json(self.game/"auteur.json",cfg)
        meta=self.game/"extensions/weather/extension.json"
        setting=dict(label="Wind",stage="scene",value="wind",options=[1,2],cases=["smoke"])
        check=dict(description="Check the wind",case="smoke",
                   checks=[dict(value="wind",reduce="max",max=1)])
        write_json(meta,dict(read(meta),parameters=dict(gust=setting),tools=dict(safe=check)))
        page=self.game.parent/"wind.html"
        self.run_cli("panel","weather.gust",page)
        payload=page.read_text().split('id="data">',1)[1].split('</script>',1)[0]
        self.assertNotIn("<",payload)
        rows=json.loads(payload)["rows"]
        self.assertEqual([row["passed"] for row in rows],[True,False])
        for row in rows:
            case,=row["checks"]
            self.assertEqual((case["result"],case["score"]),("won",100))
            report,=case["required"]
            self.assertEqual(report["reason"],reason)
            self.assertEqual(report["checks"][0]["observed"],row["option"])
            self.assertEqual(report["passed"],row["passed"])

    def test_balance_panel(self):
        from .project import inventory
        folder=self.game.parent
        self.game=folder/"balance"
        self.run_cli("new","--template","empty")
        self.run_cli("extend","crop")
        world=self.game/"scene.world"
        world.write_bytes(world.read_bytes().replace(b"world.complete",
                          b"  value.rate  1.00  # retained\r\nworld.complete"))
        (self.game/"rules/main.ts").write_text("""rule("test",w=>{
  if(w.tick===4) w.report(w.value("rate")>=1?"won":"lost");
});""")
        cfg=read(self.game/"auteur.json")
        cfg["cases"]["smoke"]["expect"]="won"
        write_json(self.game/"auteur.json",cfg)
        meta=self.game/"extensions/crop/extension.json"
        spec=dict(label="Harvest </script> <b>test",stage="scene",value="rate",
                  options=[0.5,1,2],cases=["smoke"])
        config=dict(read(meta),parameters=dict(growth=spec))
        write_json(meta,config)
        key="crop.growth"
        before=inventory(self.game)
        listed=json.loads(self.run_cli("parameters"))["parameters"][key]
        self.assertEqual(listed["ticks"],180)
        page=folder/"panel.html"
        self.run_cli("panel",key,page,"--jobs","3")
        payload=page.read_text().split('id="data">',1)[1].split('</script>',1)[0]
        self.assertNotIn("<",payload)
        result=json.loads(payload)
        self.assertEqual(result["spec"]["label"],spec["label"])
        self.assertEqual([r["passed"] for r in result["rows"]],[False,True,True])
        self.assertIsNone(result["rows"][1]["patch"])
        self.run_cli("panel",key,page,status=2)
        self.run_cli("panel",key,self.game/"inside.html",status=2)
        req=dict(jsonrpc="2.0",method="tools/call",id=1,params=dict(name="tune",arguments=dict(key=key)))
        mcp=json.loads(self.run_cli("mcp",stdin=json.dumps(req)+"\n"))["result"]
        reports=json.loads(mcp["content"][0]["text"])["rows"]
        proposal=reports[0]["patch"]
        self.assertEqual(proposal,result["rows"][0]["patch"])
        patch=folder/"patch.json"
        for bad in ["2\nworld.complete","8","nan",1,True,"1e600","1.00"]:
            write_json(patch,dict(proposal,to=bad))
            self.run_cli("apply",patch,status=2)
        write_json(patch,proposal)
        self.assertEqual(inventory(self.game),before)
        self.run_cli("apply",patch,"--dry-run")
        changelog=self.game/"PLAY.md"
        prior=changelog.read_bytes()
        changelog.write_text("changed since review")
        self.run_cli("apply",patch,status=2)
        changelog.write_bytes(prior)
        token=json.loads(self.run_cli("apply",patch))["undo"]
        self.assertIn(b"  value.rate  0.5  # retained\r\n",world.read_bytes())
        self.run_cli("apply",patch,status=2)
        checked=json.loads(self.run_cli("check",status=1))
        self.assertEqual(checked["hash"],reports[0]["checks"][0]["hash"])
        self.run_cli("undo",token)
        self.assertEqual(inventory(self.game),before)
        world.with_suffix(".director").write_text("90.fixed value.rate\n")
        self.assertTrue(json.loads(self.run_cli("parameters"))["parameters"][key]["lock"])
        self.run_cli("tune",key,status=2)
        for options in [[1,1.0],[False,1],[0.25,2],[1]*9]:
            spec["options"]=options
            write_json(meta,config)
            self.run_cli("parameters",status=2)

    def test_map_overlay(self):
        self.run_cli("extend","mail")
        path = self.game/"extensions/mail/extension.json"
        config = read(path)
        spec = dict(title="Deliveries </script>",case="win",stage="pines",states=["Waiting","Ready"],
                    nodes={"office":dict(body=10,label="Stamp",value="stamped"),
                           "bell":dict(body=12,label="Bell",value="rung12")},
                    links={"bridge":{"from":"office","to":"bell","label":"Bridge","value":"rung12"}},
                    metrics={"bells":"Bells rung"})
        config["overlays"] = {"route":spec}
        write_json(path,config)
        key = "mail.route"
        overlay = json.loads(self.run_cli("tools"))["overlays"][key]
        self.assertEqual(overlay["positions"]["office"],[4.8,-20.0])
        self.assertIn("body:pines:12",self.run_cli("dependencies","overlay:"+key))
        self.run_cli("save","first")
        rule = self.game/"rules/post.ts"
        rule.write_text(rule.read_text().replace("bells++;","bells+=2;").replace('w.sound("bell");','w.sound("hop");'))
        args = ["overlay",key,"--at","247","--baseline","first"]
        report = json.loads(self.run_cli(*args))
        self.assertEqual(report["before"]["values"]["bells"],1)
        self.assertEqual(report["current"]["values"]["bells"],2)
        self.assertEqual(report["current"]["states"]["bridge"],report["current"]["states"]["bell"])
        self.assertEqual(report["first_difference"]["bells"],report["first_difference"]["sounds"])
        self.assertIn(report["first_difference"]["bells"],report["event_pictures"])
        req = {"id":1,"method":"tools/call","params":{"name":"overlay",
               "arguments":{"key":key,"baseline":"first","at":247}}}
        replay = json.loads(self.run_cli("mcp",stdin=json.dumps(req)+"\n"))["result"]
        self.assertEqual(json.loads(replay["content"][0]["text"]),report)
        req["params"]["name"]="map."+key
        req["params"]["arguments"].pop("key")
        listing = {"id":2,"method":"tools/list"}
        lines = self.run_cli("mcp",stdin=json.dumps(listing)+"\n"+json.dumps(req)+"\n").splitlines()
        self.assertIn("map."+key,{t["name"] for t in json.loads(lines[0])["result"]["tools"]})
        self.assertEqual(json.loads(json.loads(lines[1])["result"]["content"][0]["text"]),report)
        req["params"]["arguments"]["out"]="forbidden"
        self.assertTrue(json.loads(self.run_cli("mcp",stdin=json.dumps(req)+"\n"))["result"]["isError"])
        old = {r["picture"]:r for r in report["previous_history"]["rows"]}
        new = {r["picture"]:r for r in report["history"]["rows"]}
        bell = report["first_difference"]["bells"]
        self.assertEqual(old[bell]["sounds"],["bell"])
        self.assertEqual(new[bell]["sounds"],["hop"])
        self.assertEqual(new[bell]["metrics"]["bells"],2)
        self.assertEqual(new[248]["states"]["office"],"Ready")
        self.assertEqual(report["legend"]["office"],dict(label="Stamp",value="stamped"))
        out = self.game.parent/"map.html"
        self.run_cli(*args,"--out",out)
        self.assertIn("Deliveries \\u003c/script>",out.read_text())
        self.run_cli(*args,"--out",out,status=2)
        self.run_cli(*args,"--out",self.game/"map.html",status=2)
        self.assertEqual(report["current"]["states"]["office"],"Waiting")
        stamp = json.loads(self.run_cli("overlay",key,"--at","248"))
        self.assertEqual(stamp["current"]["states"]["office"],"Ready")
        self.assertIn("stamp",stamp["current"]["sounds"])
        self.run_cli("overlay",key,"--at","801",status=2)
        take = self.game/"takes/win.log"
        take.write_text(take.read_text()+"\n")
        self.run_cli(*args,status=2)
        for field,value in [("body",1),("body",False),("value","misspelled"),("value","speed")]:
            node = spec["nodes"]["office"]
            old,node[field] = node[field],value
            write_json(path,config)
            self.run_cli("overlay",key,status=2)
            node[field] = old
        spec["links"]["bridge"]["from"]="other"
        write_json(path,config)
        self.run_cli("tools",status=2)

    def test_source_excerpts(self):
        self.run_cli("extend","mail")
        rule = self.game/"extensions/mail/mail.ts"
        rule.write_text("""const load = (w:World) => {
  const x = w.value("bells");
  return x;
};
function announce(w:World) {
  // A bell announces the reward.
  if(load(w)>0) {
    w.sound("bell");
  }
}
rule("notice", w => {
  announce(w);
});
""")
        (self.game/"note.txt").write_text("private")
        def fetch(key,*opts):
            return json.loads(self.run_cli("source",key,*opts))
        def lines(report):
            return [(part["file"],row["line"],row["text"]) for part in report["excerpts"] for row in part["lines"]]
        self.run_cli("save","old")
        report = fetch("function:announce","--radius","0")
        rows = lines(report)
        self.assertEqual([line for _,line,_ in rows],[5,6,7,8,9,10,12])
        self.assertEqual([n for _,n,_ in lines(fetch("function:load","--radius","0"))],[1,2,3,4,7])
        self.assertEqual([n for _,n,_ in lines(fetch("rule:notice","--radius","0"))],[11,12,13])
        head = fetch("function:announce","--radius","0","--limit","4")
        tail = fetch("function:announce","--radius","0","--start",str(head["next"]))
        self.assertEqual(lines(head)+lines(tail),rows)
        self.assertIsNone(tail["next"])
        sound = fetch("sound:bell")
        self.assertIn(('extensions/mail/mail.ts',7,'  if(load(w)>0) {'),lines(sound))
        rule.write_text(rule.read_text().replace('load(w)>0','load(w)>1'))
        self.assertNotEqual(fetch("sound:bell")["source"],sound["source"])
        query = {"name":"source","arguments":{"key":"sound:bell","baseline":"old"}}
        req = dict(id=1,method="tools/call",params=query)
        reply = json.loads(self.run_cli("mcp",stdin=json.dumps(req)+"\n"))["result"]
        self.assertEqual(json.loads(reply["content"][0]["text"]),dict(sound,baseline="old"))
        for args in [("file:note.txt",),("../note.txt",),("file:rules/post.ts","--limit","0"),
                     ("sound:bell","--radius","9"),("sound:bell","--start","99999")]:
            self.run_cli("source",*args,status=2)

    def test_rule_requests(self):
        # Both call sites can reach the same cue. Only one runs on the target picture.
        self.run_cli("extend","extra")
        path = self.game/"extensions/extra/extra.ts"
        path.write_text("""function announce(w:World){w.sound("stamp");}
rule("first",w=>{if(w.tick===8)announce(w);});
rule("second",w=>{if(w.tick===9)announce(w);});
rule("both",w=>{if(w.tick===9)announce(w);});
""")
        args = ["requests","--case","win","--at","10","--query","sound:stamp"]
        report = json.loads(self.run_cli(*args))
        self.assertEqual(report["matches"],2)
        self.assertEqual(report["verified_states"],11)
        self.assertEqual(report["decision_tick"],9)
        self.assertEqual([g["rule"] for g in report["groups"]],["both","second"])
        self.assertEqual(report["groups"][1]["definitions"][0]["line"],3)
        req = {"id":1,"method":"tools/call","params":{"name":"requests",
               "arguments":{"case":"win","at":10,"query":"sound:stamp"}}}
        reply = json.loads(self.run_cli("mcp",stdin=json.dumps(req)+"\n"))["result"]
        self.assertEqual(json.loads(reply["content"][0]["text"]),report)
        short = json.loads(self.run_cli(*args,"--limit","1"))
        self.assertEqual(len(short["groups"]),1)
        self.assertTrue(short["truncated"])
        self.assertEqual(short["matches"],2)
        self.run_cli("requests","--case","win","--at","0",status=2)
        self.run_cli("requests","--case","win","--at","10","--query","sound:",status=2)
        # On exit, the issuing rule ran on the old level and the picture shows the next one.
        exit = json.loads(self.run_cli("requests","--case","win","--at","508","--query","set:delivered"))
        self.assertEqual((exit["stage"],exit["destination"],exit["local_tick"]),("pines","gorge",507))
        self.assertEqual(exit["groups"][0]["commands"][0]["command"],"set delivered 1")
