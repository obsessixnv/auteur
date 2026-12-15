"""Reel comments distinguish the source that made the film from the edited game."""
from pathlib import Path
import tempfile
import unittest

from .evidence import differences
from .project import Project, create, inventory, write_json
from .source import rule_edits
from .templates import extension


class RuleEdits(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.old,self.new=(Path(work.name)/name for name in ("film","game"))
        for root in (self.old,self.new):
            create(root,"empty")

    def compare(self):
        files,current=inventory(self.old),inventory(self.new)
        return rule_edits(Project(self.old),Project(self.new),files,current,differences(files,current))

    def test_shared_sources_only(self):
        for root,cap in ((self.old,4),(self.new,3)):
            for name in ("disabled","enabled"):
                extension(root,name,"Limit",f"// Rule\nconst cap = {cap};\n")
            data=Project(root).data
            data["extensions"]={"enabled":1}
            if root==self.old:
                data["extensions"]["disabled"]=1
            write_json(root/"auteur.json",data)
            (root/"unindexed.ts").write_text(str(cap))
        (self.old/"rules/gone.ts").write_text("// Removed")
        (self.new/"rules/added.ts").write_text("// New")
        (self.old/"rules/main.ts").write_bytes(b"// Same\r\n")
        (self.new/"rules/main.ts").write_bytes(b"// Same\n")
        self.assertEqual(self.compare(),[dict(file="extensions/enabled/enabled.ts",
            original_film=dict(line=2,text="const cap = 4;"),edited_game=dict(line=2,text="const cap = 3;"))])

    def test_insert_delete_and_bounds(self):
        for root,cap in ((self.old,4),(self.new,3)):
            for name,insert in (("a",root==self.new),("b",root==self.old)):
                extra="// New line\n" if insert else ""
                (root/f"rules/{name}.ts").write_text("// Start\n"+extra+"// End\n")
            (root/"rules/c.ts").write_text(" "*300+f"const cap = {cap};\n// {cap}\n")
            (root/"rules/main.ts").write_text(f"// Omitted {cap}")
        added,removed,edited=self.compare()
        line=dict(line=2,text="// New line")
        self.assertEqual(added,dict(file="rules/a.ts",original_film=None,edited_game=line))
        self.assertEqual(removed,dict(file="rules/b.ts",original_film=line,edited_game=None))
        self.assertEqual(edited["file"],"rules/c.ts")
        for key,cap in (("original_film",4),("edited_game",3)):
            row=edited[key]
            self.assertTrue(row["shortened"])
            self.assertEqual((row["line"],len(row["text"])),(1,240))
            self.assertTrue(row["text"].endswith(f"const cap = {cap};"))

    def test_stale_rule(self):
        path=self.new/"rules/main.ts"
        path.write_text("// First edit")
        files,current=inventory(self.old),inventory(self.new)
        path.write_text("// Later edit")
        with self.assertRaisesRegex(ValueError,"Rule source changed"):
            rule_edits(Project(self.old),Project(self.new),files,current,["rules/main.ts"])
