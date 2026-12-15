"""Look up a referenced TypeScript line without confusing it with a result offset."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .project import ROOT, Project, create, digest, save, write_json
from .source import source
from .templates import extension


class SourceJump(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)/"game"
        create(self.root,"empty")

    def test_mcp_source_schema_matches_line_and_page_bounds(self):
        (self.root/"rules/main.ts").write_text("// Context\n"*180)
        requests=[dict(id=0,method="tools/list")]
        def call(key,**options):
            requests.append(dict(id=len(requests),method="tools/call",
                                 params=dict(name="source",arguments=dict(key=key,**options))))
        call("rules/main.ts:12",radius=8)
        call("rules/main.ts",start=1,limit=160)
        for radius in (-1,9,25,30):
            call("rules/main.ts:12",radius=radius)
        output=subprocess.check_output([ROOT/"auteur","mcp",self.root],text=True,timeout=30,
            input="".join(json.dumps(r)+"\n" for r in requests))
        listing,context,page,*errors=[json.loads(line)["result"] for line in output.splitlines()]
        props=next(t["inputSchema"]["properties"] for t in listing["tools"] if t["name"]=="source")
        self.assertIn("rules/main.ts:12",props["key"]["examples"])
        for field,low,high in (("radius",0,8),("limit",1,160)):
            self.assertEqual((props[field]["minimum"],props[field]["maximum"]),(low,high))
        self.assertEqual(props["start"]["minimum"],0)
        lines=json.loads(context["content"][0]["text"])["excerpts"][0]["lines"]
        self.assertEqual([row["line"] for row in lines],list(range(4,21)))
        self.assertEqual(lines[8]["role"],"target")
        self.assertEqual(json.loads(page["content"][0]["text"])["next"],161)
        self.assertEqual(len(errors),4)
        for error in errors:
            self.assertTrue(error["isError"])
            self.assertIn("0–8 context lines",error["content"][0]["text"])

    def test_paged_path_and_line_across_revisions(self):
        path=self.root/"rules/main.ts"
        path.write_text("// Context\n"*61+"const cap = 4;\n// End\n")
        saved=digest(path)
        save(Project(self.root),"old")
        path.write_text(path.read_text().replace("4;","3;"))
        query="rules/main.ts:62"
        def call(i,**args):
            return json.dumps(dict(id=i,jsonrpc="2.0",method="tools/call",
                              params=dict(name="source",arguments=args)))+"\n"
        requests=(call(1,key="rules/main.ts",limit=60)+call(2,key="rules/main.ts",start=60)+
                  call(3,key=query,limit=1)+call(4,key=query,radius=0,baseline="old"))
        output=subprocess.check_output([ROOT/"auteur","mcp",self.root],input=requests,text=True,timeout=30)
        head,tail,edited,old=[json.loads(json.loads(row)["result"]["content"][0]["text"])
                              for row in output.splitlines()]
        self.assertEqual((head["total"],head["next"],tail["next"]),(63,60,None))
        self.assertEqual([r["line"] for r in tail["excerpts"][0]["lines"]],[61,62,63])
        self.assertEqual(head["source"],edited["source"])
        self.assertNotEqual(edited["source"],old["source"])
        for result,stamp,value in ((old,saved,4),(edited,digest(path),3)):
            self.assertEqual(result["excerpts"],[dict(file="rules/main.ts",sha256=stamp,
                lines=[dict(line=62,text=f"const cap = {value};",role="target")])])
        cmd=[ROOT/"auteur","source",self.root,query,"--baseline","old","--radius","0"]
        self.assertEqual(json.loads(subprocess.check_output(cmd,text=True,timeout=30)),old)

    def test_only_enabled_sources(self):
        for key in ("active","inactive"):
            extension(self.root,key,"Test","// Heading\n// "+"x"*500+"\n// End\n")
        data=Project(self.root).data
        data["extensions"]={"active":1}
        write_json(self.root/"auteur.json",data)
        (self.root/"private.ts").write_text("private")
        game=Project(self.root)
        report=source(game,"extensions/active/active.ts:2",radius=1)
        rows=report["excerpts"][0]["lines"]
        self.assertEqual([row["line"] for row in rows],[1,2,3])
        self.assertTrue(rows[1]["shortened"])
        self.assertEqual(len(rows[1]["text"]),400)
        for key in ("private.ts","extensions/inactive/inactive.ts:1","engine.d.ts:1",
                    "rules/../private.ts:1",str(self.root/"rules/main.ts"),"rules/main.ts:0",
                    "rules/main.ts:4","rules/main.ts:-1","rules/main.ts:2:1"):
            with self.subTest(key=key),self.assertRaises(ValueError):
                source(game,key)
