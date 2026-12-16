"""A miniature reel map backed by real headless states. No video decoder or window."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from . import cli
from .jump import resolve
from .project import ROOT, Project, create, digest, inventory, write_json
from .reel import plan
from .trace import fingerprint


class Jump(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root=Path(work.name)
        create(root/"game","empty")
        self.reel=root/"my cut"
        self.reel.mkdir()
        self.make_reel()

    def make_reel(self):
        folder=self.reel
        root=folder.parent
        self.game=game=Project(root/"game")
        shots=[dict(case="smoke",start=1,end=2),dict(case="smoke",start=0,end=1),
               dict(case="smoke",start=60,end=60)]
        write_json(folder/"shots.json",shots)
        self.report=report=plan(game,shots,"320x180")
        report.update(source=fingerprint(inventory(game.root)),engine=digest(game.engine))
        game.run("run",["--inputs",game.root/"takes/smoke.log","--ticks","60","--hashes",root/"hashes"],
                 capture_output=True,text=True,timeout=30)
        states=dict(line.split() for line in (root/"hashes").read_text().splitlines())
        rows=["frame\tshot\tcase\tpicture\tstate\tpng_sha256"]
        for n,(shot,tick) in enumerate([(1,1),(1,2),(2,0),(2,1),(3,60)]):
            rows.append(f"{n}\t{shot}\tsmoke\t{tick}\t{states[str(tick)]}\t{'a'*64}")
        (folder/"frames.tsv").write_text("\n".join(rows)+"\n")
        for name in ("film.mp4","timeline.wav"):
            (folder/name).write_bytes(b"fixture")
        self.seal()

    def seal(self):
        self.report["files"]={name:dict(bytes=(self.reel/name).stat().st_size,sha256=digest(self.reel/name))
                              for name in ("film.mp4","timeline.wav","frames.tsv")}
        write_json(self.reel/"report.json",self.report)

    def test_motion_budgets_in_context(self):
        scene=self.game.root/"scene.world"
        scene.write_text("2.body dynamic\n2.shape box 1 1 1\n2.mass 1\n"+scene.read_text())
        self.game.data["cases"]["smoke"]["physics"]={"speed":.1,"spin":10}
        write_json(self.game.root/"auteur.json",self.game.data)
        self.make_reel()
        start=resolve(self.game,self.reel,2,context=True)["context"]
        self.assertIsNone(start["decision"])
        self.assertFalse(start["physics"]["speed"]["exceeded"])
        sample=resolve(self.game,self.reel,1,context=True)["context"]
        self.assertTrue(sample["physics"]["speed"]["exceeded"])
        self.assertEqual(sample["physics"]["speed"]["subject"],2)
        self.assertFalse(sample["physics"]["spin"]["exceeded"])
        self.assertEqual(sample["decision"]["tick"],1)

    def test_locate_a_missing_picture_across_reordered_shots(self):
        from .jump import locate_picture
        shots=[dict(case="a",start=80,end=99,offset=0),dict(case="b",start=30,end=79,offset=20),
               dict(case="a",start=10,end=29,offset=70),dict(case="a",start=29,end=29,offset=90)]
        self.assertEqual(locate_picture(shots,"a",40),dict(picture=40,in_original_reel=False,frames=[],
            earlier=dict(picture=29,frames=[89,90]),later=dict(picture=80,frames=[0])))
        self.assertEqual(locate_picture(shots,"a",29)["frames"],[89,90])
        self.assertNotIn("earlier",locate_picture(shots,"a",0))
        self.assertNotIn("later",locate_picture(shots,"a",100))

    def test_seek_and_launch(self):
        cmd=["jump",self.game.root,self.reel,"--frame","2"]
        result=json.loads(subprocess.check_output([ROOT/"auteur",*cmd],text=True,timeout=30))
        self.assertEqual((result["shot"],result["picture"],result["takeover_tick"]),(2,0,0))
        self.assertEqual(result["receipt"],digest(self.reel/"report.json"))
        self.assertNotIn("context",result)
        record=self.reel.parent/"new.log"
        def play(n):
            args=[*cmd[:-1],str(n),"--play","--record",record,"--hashes",record.with_suffix(".states")]
            cli.execute(cli.parser().parse_args(list(map(str,args))))
        with patch.object(cli,"takeover") as takeover:
            with self.assertRaisesRegex(ValueError,"read-only"):
                args=[*cmd,"--context","--play","--record",record]
                cli.execute(cli.parser().parse_args(list(map(str,args))))
            with self.assertRaisesRegex(ValueError,"read-only"):
                args=[*cmd,"--request","motor:63","--play","--record",record]
                cli.execute(cli.parser().parse_args(list(map(str,args))))
            with self.assertRaisesRegex(ValueError,"read-only"):
                args=[*cmd,"--history","lamps","--play","--record",record]
                cli.execute(cli.parser().parse_args(list(map(str,args))))
            play(3)
            self.assertEqual(takeover.call_args.args[1:],("smoke","all",1,record,"320x180",None,None))
            self.assertEqual(takeover.call_args.kwargs,dict(hashes=record.with_suffix(".states"),stdout=None,wait_for=None,live_ticks=None))
            with self.assertRaisesRegex(ValueError,"Final picture"):
                play(4)
            self.assertEqual(takeover.call_count,1)
            args=[*cmd,"--play","--player","1","--wait-for","1:forward,1:grab","--live-ticks","1","--record",record]
            cli.execute(cli.parser().parse_args(list(map(str,args))))
            self.assertEqual(takeover.call_args.args[1:4],("smoke",1,0))
            self.assertEqual(takeover.call_args.kwargs,dict(hashes=None,stdout=None,wait_for="1:forward,1:grab",live_ticks=1))

    def test_reject_stale_project_and_changed_movie(self):
        with patch.object(self.game,"run",side_effect=AssertionError("unexpected replay")):
            for n in (-1,5,True):
                with self.assertRaisesRegex(ValueError,"Choose reel frame"):
                    resolve(self.game,self.reel,n)
            for path,reason in ((self.game.root/"rules/main.ts","source"),(self.game.root/"takes/smoke.log","recording"),
                                (self.reel/"film.mp4","film.mp4"),(self.reel/"frames.tsv","frames.tsv")):
                data=path.read_bytes()
                path.write_bytes(data+b" ")
                with self.assertRaisesRegex(ValueError,reason):
                    resolve(self.game,self.reel,0)
                path.write_bytes(data)

    def test_frame_state_needs_replay(self):
        table=self.reel/"frames.tsv"
        table.write_text(table.read_text().replace(table.read_text().splitlines()[1].split("\t")[4],"f"*16))
        self.seal()
        for context in (False,True):
            with self.assertRaisesRegex(ValueError,"Replay differs"):
                resolve(self.game,self.reel,0,context=context)
        # The selected last picture still matches. Its earlier frames must also verify.
        with self.assertRaisesRegex(ValueError,"history at smoke picture 1"):
            resolve(self.game,self.reel,4,history="lamps")

    def test_context_across_exit(self):
        import wave
        game=self.game.root
        world=(game/"scene.world").read_text().split("world.complete")[0]
        for stage,name in enumerate(("scene","loft")):
            (game/f"{name}.world").write_text(world+f"value.stage {stage}\nvalue.cut 0\nsound.ping ping.wav\nworld.complete\n")
        (game/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevel loft loft.world\n"
                                         "timeline loft bell.timeline\nexit scene cut loft\nlevels.complete\n")
        (game/"bell.timeline").write_text("timeline 1\nsound 0 ping\ntimeline.complete\n")
        with wave.open(str(game/"ping.wav"),"wb") as w:
            w.setparams((1,2,24000,0,"NONE",""))
            w.writeframes(bytes(1600))
        (game/"takes/smoke.log").write_text("1 1 +grab\n2 1 -grab\n")
        (game/"rules/main.ts").write_text("""rule("door", w => {
  w.button("open","UPSTAIRS",{x:10,y:15,width:120,height:24});
  if (!w.value("stage") && w.player(1).pressed("grab")) {w.sound("ping"); w.set("cut",1);}
});
rule("quiet", w => {});
""")
        self.make_reel()
        with patch.object(self.game,"run",wraps=self.game.run) as run:
            info=resolve(self.game,self.reel,1,request="set:cut")["context"]
            self.assertEqual(run.call_count,1)
        self.assertEqual((info["level"],info["local"],info["event"]),("loft",0,"exit scene cut loft"))
        self.assertEqual(info["controls"],[])
        self.assertEqual([s["decision_tick"] for s in info["sounds"]],[1,None])
        self.assertEqual(info["sounds"][-1]["timeline"]["file"],"bell.timeline")
        step=info["decision"]
        self.assertEqual((step["level"],step["local"],step["tick"]),("scene",1,1))
        self.assertNotIn("writes",step)
        group,=info["requests"]["groups"]
        self.assertEqual(group["rule"],"door")
        self.assertEqual(group["commands"],[dict(ordinal=3,command="set cut 1")])
        self.assertEqual(step["prior_controls"][0]["caption"],"UPSTAIRS")
        self.assertEqual((step["raw"],step["applied"],step["pressed"]),("1:grab",None,["1:grab"]))
        self.assertEqual(step["edits"],[dict(line=1,text="1 1 +grab")])
        rule,=step["rules"]
        self.assertEqual((rule["rule"],rule["targets"]),("door",["control:open","sound:ping"]))
        self.assertEqual(rule["definitions"][0]["file"],"rules/main.ts")
        self.assertFalse(info["truncated"])

    def test_changed_values_and_filtered_requests(self):
        path=self.game.root/"scene.world"
        world=path.read_text().split("world.complete")[0]
        path.write_text(world+"value.lamps 3\nvalue.hold 0\nworld.complete\n")
        (self.game.root/"rules/main.ts").write_text("""rule("winch",w=>{
  w.set("hold",0);
  for (let i=0;i<10;i++) w.button("b"+i,"GO",{x:10,y:10+i*30,width:120,height:24});
  if (w.tick===1) w.set("lamps",4);
});
""")
        self.make_reel()
        with patch.object(self.game,"run",wraps=self.game.run) as run:
            info=resolve(self.game,self.reel,1,request="set:lamps")["context"]
            self.assertEqual(run.call_count,1)
        self.assertEqual(info["decision"]["writes"],[
            dict(rule="winch",key="lamps",requested="4",before="3",after="4")])
        hit=info["requests"]
        self.assertEqual((hit["issued"],hit["matches"],hit["truncated"]),(12,1,False))
        self.assertEqual(hit["groups"][0]["commands"],[dict(ordinal=12,command="set lamps 4")])
        self.assertEqual(hit["groups"][0]["definitions"][0]["file"],"rules/main.ts")
        self.assertTrue(info["truncated"])
        with self.assertRaisesRegex(ValueError,"command"):
            resolve(self.game,self.reel,1,request="set:")

    def test_value_history_through_restart_and_transfer(self):
        game=self.game.root
        world=(game/"scene.world").read_text().split("world.complete")[0]
        (game/"scene.world").write_text(world+"value.stage 0\nvalue.lamps 3\nvalue.retry 0\nvalue.cut 0\nworld.complete\n")
        (game/"loft.world").write_text(world+"value.stage 1\nvalue.lamps 0\nvalue.bell 1\nworld.complete\n")
        (game/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevel loft loft.world\n"
                                        "carry lamps\nexit scene retry scene\nexit scene cut loft\nlevels.complete\n")
        (game/"takes/smoke.log").write_text("1 1 +retry\n2 1 -retry\n3 1 +up\n4 1 -up\n")
        (game/"rules/main.ts").write_text("""rule("lift",w=>{
  if (!w.value("stage")) {
    if (w.tick===0) w.set("lamps",w.value("lamps")+1);
    if (w.player(1).pressed("retry")) w.set("retry",1);
    if (w.player(1).pressed("up")) w.set("cut",1);
  } else if (w.tick>=49) w.set("lamps",w.value("lamps")+1);
});
""")
        self.make_reel()

        def entry(picture,level,local,before,after):
            frames={0:[2],1:[0,3],2:[1],60:[4]}.get(picture,[])
            return dict(picture=picture,level=level,local=local,before=before,after=after,
                        boundary=local==0,frames=frames,in_original_reel=bool(frames))

        # Reel frame 1 is source picture 2. A restart is a new visit even
        # when both the level and the carried value stay the same.
        early=resolve(self.game,self.reel,1,history="lamps")["context"]
        self.assertEqual(early["event"],"exit scene retry scene")
        self.assertEqual(early["history"],dict(key="lamps",value="4",total=3,truncated=False,entries=[
            entry(0,"scene",0,None,"3"),entry(1,"scene",1,"3","4"),entry(2,"scene",0,"4","4")]))
        with self.assertRaisesRegex(ValueError,"Unknown value"):
            resolve(self.game,self.reel,1,history="bell")

        # Reel frame 4 is source picture 60. The transfer at picture 4 is
        # outside every shot, but it belongs to the source recording.
        gone=resolve(self.game,self.reel,4,history="retry")["context"]["history"]
        self.assertEqual(gone,dict(key="retry",value=None,total=3,truncated=False,entries=[
            entry(0,"scene",0,None,"0"),entry(2,"scene",0,"0","0"),entry(4,"loft",0,"0",None)]))
        cmd=[ROOT/"auteur","jump",game,self.reel,"--frame","4","--history","lamps"]
        final=json.loads(subprocess.check_output(cmd,text=True,timeout=30))["context"]
        expected=[entry(4,"loft",0,"5","5")]
        expected.extend(entry(54+i,"loft",50+i,str(5+i),str(6+i)) for i in range(7))
        self.assertEqual(final["history"],dict(key="lamps",value="12",total=12,truncated=True,entries=expected))
        self.assertEqual(final["decision"]["tick"],59)

    def test_context_late_controls(self):
        (self.game.root/"rules/main.ts").write_text("""rule("grid", w => {
  for (let i=0;i<10;i++) w.button("b"+i,"GO",{x:10,y:10+i*30,width:120,height:24});
});
""")
        (self.game.root/"takes/smoke.log").write_text("58 1 +grab\n59 1 -grab\n")
        self.make_reel()
        cmd=[ROOT/"auteur","jump",self.game.root,self.reel,"--frame","4","--request","control"]
        result=json.loads(subprocess.check_output(cmd,text=True,timeout=30))
        info=result["context"]
        self.assertEqual(result["picture"],60)
        self.assertTrue(info["truncated"])
        self.assertEqual(len(info["controls"]),8)
        self.assertEqual(info["requests"]["matches"],10)
        self.assertTrue(info["requests"]["truncated"])
        self.assertEqual(len(info["requests"]["groups"][0]["commands"]),8)
        self.assertEqual(info["controls"][0]["bounds"],[10,10,120,24])
        self.assertEqual(info["decision"]["released"],["1:grab"])
        self.assertEqual(info["decision"]["tick"],59)
        self.assertEqual(info["decision"]["edits"],[dict(line=2,text="59 1 -grab")])

    def test_paired_context(self):
        from .project import save
        from .review import read_notes
        world=self.game.root/"scene.world"
        world.write_text(world.read_text().split("world.complete")[0]+"value.visits 0\nworld.complete\n")
        rule=self.game.root/"rules/main.ts"
        rule.write_text("""rule("grid",w=>{
  if (w.tick===1) w.set("visits",1);
  for(let i=0;i<10;i++)w.button("b"+i,"GO",{x:10,y:10+i*30,width:120,height:24});
});""")
        (self.game.root/"takes/smoke.log").write_text("58 1 +grab\n59 1 -grab\n")
        self.make_reel()
        save(self.game,"old")
        note=dict(format=1,case="smoke",baseline="old",engine=self.report["engine"],
                  input_sha256=digest(self.game.root/"takes/smoke.log"),previous=self.report["source"])
        before=(self.reel/"frames.tsv").read_text().splitlines()[-1].split()[4]
        rule.write_text(rule.read_text().replace("GO","TURN").replace("x:10","x:410").replace('"visits",1','"visits",2'))
        self.make_reel()
        after=(self.reel/"frames.tsv").read_text().splitlines()[-1].split()[4]
        message=dict(picture=60,before=before,after=after,text="This button moved",
                     point=dict(tick=60,side="before",x=65/640,y=295/360))
        note.update(source=self.report["source"],notes=[message,dict(message,point=None)])
        path=self.reel.parent/"notes.json"
        write_json(path,note)
        calls=[]
        run=Project.run
        def count(game,*args,**kwargs):
            calls.append(args[0])
            return run(game,*args,**kwargs)
        with patch.object(Project,"run",count):
            pinned,plain=read_notes(self.game,path,request="control:b9",history="visits")["notes"]
        self.assertEqual(calls,["run","run"])
        for side in ("before","after"):
            self.assertEqual(pinned["context"][side]["requests"]["matches"],1)
        self.assertEqual(pinned["context"]["before"]["history"]["value"],"1")
        self.assertEqual(pinned["context"]["after"]["history"]["value"],"2")
        self.assertNotIn("pinned_controls",plain)
        self.assertTrue(pinned["context"]["before"]["truncated"])
        hit,=pinned["pinned_controls"]["matches"]
        self.assertEqual(hit["control"],"b9")
        self.assertTrue(hit["before"]["contains_pin"])
        self.assertFalse(hit["after"]["contains_pin"])
        self.assertEqual(hit["after"]["caption"],"TURN")
        self.assertEqual(plain["context"]["after"]["decision"]["released"],["1:grab"])
        note["notes"]=[message]*7
        write_json(path,note)
        with self.assertRaisesRegex(ValueError,"six"):
            read_notes(self.game,path,context=True)
        note["notes"]=[dict(message,before="0"*16)]
        write_json(path,note)
        with self.assertRaisesRegex(ValueError,"Replay differs"):
            read_notes(self.game,path,context=True)

    def test_reel_note_after_rule_edit(self):
        from .project import save
        from .review import read_notes
        root=self.game.root
        world=root/"scene.world"
        world.write_text(world.read_text().split("world.complete")[0]+"value.lamps 3\nworld.complete\n")
        rule=root/"rules/main.ts"
        rule.write_text('rule("award",w=>{if(w.tick===59) w.set("lamps",4);});\n')
        self.make_reel()
        save(self.game,"old")
        path=self.reel.parent/"comment.json"
        note=dict(kind="reel",format=1,frame=4,shot=3,picture=60,case="smoke",text="Why four lamps?",
                  source=self.report["source"],engine=self.report["engine"],receipt=digest(self.reel/"report.json"))
        write_json(path,note)
        before=(self.reel/"frames.tsv").read_text().splitlines()[-1].split()[4]
        rule.write_text(rule.read_text().replace('"lamps",4','"lamps",5'))
        self.game=Project(root)
        take=root/"takes/smoke.log"
        hashes=self.reel.parent/"revised.hashes"
        self.game.run("run",["--inputs",take,"--ticks","60","--hashes",hashes],
                      capture_output=True,text=True,timeout=30)
        after=hashes.read_text().splitlines()[-1].split()[1]
        self.assertNotEqual(before,after)

        def follow():
            return read_notes(self.game,path,reel=self.reel,against="old",history="lamps")

        result=follow()
        self.assertTrue(result["states_verified"])
        self.assertEqual((result["text"],result["picture"],result["state"]),(note["text"],60,before))
        self.assertEqual(result["context"]["history"]["value"],"4")
        revision=result["revision"]
        self.assertEqual((revision["baseline"],revision["state"]),("old",after))
        self.assertEqual(revision["context"]["history"]["value"],"5")
        self.assertEqual(revision["changed_files"],["rules/main.ts"])
        self.assertEqual(revision["states_compared"],61)
        self.assertEqual(revision["states_different"],1)
        self.assertEqual(revision["first_state_change"],60)
        comparison=result["comparison"]
        self.assertEqual(comparison["original_film"]["values"],{"lamps":"4"})
        self.assertEqual(comparison["edited_game"]["values"],{"lamps":"5"})
        edit,=comparison["first_rule_edits"]
        self.assertEqual(edit["file"],"rules/main.ts")
        self.assertIn('"lamps",4',edit["original_film"]["text"])
        self.assertIn('"lamps",5',edit["edited_game"]["text"])
        self.assertEqual(comparison["first_state_difference"],dict(picture=60,in_original_reel=True,frames=[4]))
        self.assertEqual(revision["fields"],["hash","state","values"])
        self.assertEqual(revision["values"],{"lamps":["4","5"]})
        self.assertIs(revision["pixels_checked"],False)
        self.assertIs(revision["audio_checked"],False)
        cmd=[ROOT/"auteur","notes",root,path,"--reel",self.reel,"--against","old","--history","lamps"]
        self.assertEqual(json.loads(subprocess.check_output(cmd,text=True,timeout=30)),result)

        write_json(path,dict(note,receipt="0"*64))
        with self.assertRaisesRegex(ValueError,"different reel"):
            follow()
        write_json(path,note)
        take.write_text("1 1 +grab\n2 1 -grab\n")
        with self.assertRaisesRegex(ValueError,"input changed"):
            follow()

    def test_bound_director_note_mcp(self):
        from .project import save
        from .review import read_notes
        root=self.game.root
        world=root/"scene.world"
        world.write_text(world.read_text().replace("world.complete","value.lamps 3\nworld.complete"))
        rule=root/"rules/main.ts"
        rule.write_text('rule("award",w=>{if(w.tick===59) w.set("lamps",4);});\n')
        self.make_reel()
        save(self.game,"old")
        path=self.reel.parent/"comment.json"
        write_json(path,dict(kind="reel",format=1,frame=4,shot=3,picture=60,case="smoke",text="Why four lamps?",
                             source=self.report["source"],engine=self.report["engine"],receipt=digest(self.reel/"report.json")))

        def server(flags,*calls):
            messages=[dict(id=0,jsonrpc="2.0",method="tools/list")]
            for i,args in enumerate(calls,1):
                params=dict(name="director_note",arguments=args)
                messages.append(dict(id=i,jsonrpc="2.0",method="tools/call",params=params))
            output=subprocess.check_output([ROOT/"auteur","mcp",root,*flags],text=True,timeout=30,
                                           input="".join(json.dumps(m)+"\n" for m in messages))
            listing,*results=[json.loads(line)["result"] for line in output.splitlines()]
            self.assertEqual(len(results),len(calls))
            return {t["name"]:t["inputSchema"] for t in listing["tools"]},results

        def text(result):
            self.assertFalse(result.get("isError"),result)
            item,=result["content"]
            self.assertEqual(item["type"],"text")
            return json.loads(item["text"])

        plain,[denied]=server([],{})
        self.assertNotIn("director_note",plain)
        self.assertTrue(denied["isError"])
        flags=["--note",path,"--reel",self.reel]
        bad=[dict(note=str(path)),dict(reel=str(self.reel)),dict(against="old"),
             dict(history=False),dict(request=[]),dict(image=0),dict(audio="")]
        tools,[answer,*errors]=server(flags,{},*bad)
        self.assertEqual(set(tools),set(plain)|{"director_note"})
        schema=tools["director_note"]
        self.assertEqual(schema["type"],"object")
        self.assertFalse(schema.get("required"))
        self.assertIs(schema["additionalProperties"],False)
        self.assertEqual({k:v["type"] for k,v in schema["properties"].items()},
                         dict(history="string",request="string",image="boolean",audio="boolean"))
        for args,error in zip(bad,errors):
            self.assertTrue(error.get("isError"),args)
        cmd=[ROOT/"auteur","notes",root,path,"--reel",self.reel,"--context"]
        self.assertEqual(text(answer),json.loads(subprocess.check_output(cmd,text=True,timeout=30)))

        rule.write_text(rule.read_text().replace('"lamps",4','"lamps",5'))
        query=dict(history="lamps",request="set:lamps")
        _,[answer]=server([*flags,"--against","old"],query)
        expected=read_notes(Project(root),path,reel=self.reel,against="old",**query)
        self.assertEqual(expected["revision"]["values"],{"lamps":["4","5"]})
        self.assertEqual(text(answer),expected)

    def test_bound_director_note_reuses_verified_replays(self):
        from .director_note import DirectorNote
        from .project import save
        root=self.game.root
        world=root/"scene.world"
        world.write_text(world.read_text().replace("world.complete","value.lamps 3\nworld.complete"))
        def award(n):
            (root/"rules/main.ts").write_text(f'rule("award",w=>{{if(w.tick===59) w.set("lamps",{n});}});\n')
        award(4)
        self.make_reel()
        save(self.game,"old")
        path=self.reel.parent/"comment.json"
        write_json(path,dict(kind="reel",format=1,frame=4,shot=3,picture=60,case="smoke",text="Why four lamps?",
                             source=self.report["source"],engine=self.report["engine"],receipt=digest(self.reel/"report.json")))
        award(5)
        session=DirectorNote(path,self.reel,"old")
        runs=[]
        run=Project.run
        def count(game,action,*args,**kwargs):
            runs.append(action)
            return run(game,action,*args,**kwargs)
        def ask(**args):
            item,=session.call(root,args)
            return json.loads(item["text"])
        def verify(current):
            result=ask(history="lamps",request="set:lamps")
            for side,value in ((result,"4"),(result["revision"],current)):
                context=side["context"]
                self.assertEqual([(e["picture"],e["after"]) for e in context["history"]["entries"]],
                                 [(0,"3"),(60,value)])
                self.assertEqual(context["requests"]["groups"][0]["commands"],
                                 [dict(ordinal=1,command="set lamps "+value)])

        with patch.object(Project,"run",count):
            self.assertEqual(ask()["revision"]["values"],{"lamps":["4","5"]})
            self.assertEqual(runs,["run","run"])
            verify("5")
            self.assertEqual(runs,["run","run"])
            award(6)
            verify("6")
            self.assertEqual(runs,["run","run","run"])
            (self.reel/"film.mp4").write_bytes(b"FIXTURE")
            with self.assertRaisesRegex(ValueError,"film.mp4"):
                verify("6")
            self.assertEqual(len(runs),3)

    def bind_saved_reel(self):
        from .director_note import DirectorNote
        from .project import save
        save(self.game,"old")
        path=self.reel.parent/"comment.json"
        write_json(path,dict(kind="reel",format=1,frame=4,shot=3,picture=60,case="smoke",text="Check this ending",
                             source=self.report["source"],engine=self.report["engine"],receipt=digest(self.reel/"report.json")))
        return DirectorNote(path,self.reel,"old")

    def test_bound_note_rejects_untracked_world_on_first_call(self):
        session=self.bind_saved_reel()
        root=self.game.root
        # A world inside review/ could change without changing the source fingerprint.
        (root/"review").mkdir()
        world=(root/"scene.world").read_text().replace("world.complete","value.enter 0\nworld.complete")
        (root/"scene.world").write_text(world)
        (root/"review/scene.world").write_text(world.replace("world.complete","value.lamps 5\nworld.complete"))
        (root/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevel tower review/scene.world\n"
                                        "exit scene enter tower\nlevels.complete\n")
        (root/"rules/main.ts").write_text('rule("enter",w=>{if(!w.tick) w.set("enter",1);});\n')
        with self.assertRaisesRegex(ValueError,"Missing or nonlocal file: review/scene[.]world"):
            session.call(root,{})

    def test_bound_note_rejects_movie_changed_during_revision(self):
        session=self.bind_saved_reel()
        root=self.game.root
        (root/"rules/main.ts").write_text('rule("edited",w=>{});\n')
        run=Project.run
        calls=[]
        def replace_movie(game,action,*args,**kwargs):
            calls.append(action)
            if len(calls)==2:
                (self.reel/"film.mp4").write_bytes(b"FIXTURE")
            return run(game,action,*args,**kwargs)
        with patch.object(Project,"run",replace_movie),self.assertRaisesRegex(ValueError,"changed"):
            session.call(root,{})
        self.assertEqual(calls,["run","run"])

    def test_pinned_comment(self):
        from .review import read_notes
        path=self.reel.parent/"comment.json"
        note=dict(kind="reel",format=1,frame=2,shot=2,picture=0,case="smoke",text="Hold this cut",
                  source=self.report["source"],engine=self.report["engine"],receipt=digest(self.reel/"report.json"))
        write_json(path,note)
        output=json.loads(subprocess.check_output([ROOT/"auteur","notes",self.game.root,path,"--reel",self.reel,"--request","motor:63"],
                                                  text=True,timeout=30))
        self.assertEqual((output["text"],output["takeover_tick"],output["shot"]),("Hold this cut",0,2))
        self.assertIsNone(output["context"]["decision"])
        self.assertEqual(output["context"]["requests"]["issued"],0)
        with self.assertRaisesRegex(ValueError,"--reel"):
            read_notes(self.game,path)
        with self.assertRaisesRegex(ValueError,"--against"):
            read_notes(self.game,path,reel=self.reel,against="old")
        write_json(path,dict(kind="layout"))
        with self.assertRaisesRegex(ValueError,"--context"):
            read_notes(self.game,path,context=True)
        for change in (dict(shot=1),dict(picture=1),dict(picture=False),dict(text=" "),dict(case="other"),
                       dict(receipt="wrong"),dict(text="a"*2001),dict(source="previous")):
            with self.subTest(change=change),self.assertRaises(ValueError):
                write_json(path,dict(note,**change))
                read_notes(self.game,path,reel=self.reel)
