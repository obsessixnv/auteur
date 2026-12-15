"""An explicit Project engine must survive saved versions and replay copies."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from .project import Project, create, digest, save
from .trace import media_replay, recorded


class TraceEngine(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)
        create(home/"game","empty")
        self.first = Project(home/"game",engine=home/"one")
        self.second = Project(home/"game",engine=home/"two")
        self.first.engine.write_bytes(b"first")
        self.second.engine.write_bytes(b"second")
        self.runs = []

        def run(game,action,args,*unused,**kwargs):
            self.runs.append(game.engine)
            state = digest(game.engine)[:16]
            count = int(args[args.index("--ticks")+1])+1
            args[args.index("--hashes")+1].write_text("".join(f"{n} {state}\n" for n in range(count)))
            if "--trace" in args:
                args[args.index("--trace")+1].write_text("tick\tlevel\tlocal\thash\traw\tvalues\tsounds\tevent\n"+
                    "".join(f"{n}\tscene\t{n}\t{state}\t0 0 0\t\t\t\n" for n in range(count)))
            return subprocess.CompletedProcess(args,0,stdout="")

        self.enterContext(patch.object(Project,"run",run))

    def test_digest_controls_cache_and_private_copies(self):
        for project,hit in [(self.first,False),(self.first,True),(self.second,False)]:
            with recorded(project,"smoke") as (game,stream,info):
                self.assertEqual(info["stamp"]["engine"],digest(project.engine))
                self.assertEqual(info["cached"],hit)
                self.assertEqual(info["result"]["hash"],digest(project.engine)[:16])
        self.assertEqual(self.runs,[self.first.engine,self.second.engine])

    def test_baseline_and_media(self):
        save(self.first,"original")
        with recorded(self.first,"smoke","original") as (game,stream,info):
            self.assertEqual(game.engine,self.first.engine)
            with tempfile.TemporaryDirectory() as work:
                rows=list(media_replay(game,"smoke",stream,info["stamp"],Path(work),0,1,[]))
                self.assertEqual(len(rows),2)
            with tempfile.TemporaryDirectory() as work,self.assertRaisesRegex(ValueError,"[Ee]ngine"):
                list(media_replay(self.second,"smoke",stream,info["stamp"],Path(work),0,1,[]))
        with self.assertRaisesRegex(ValueError,"Engine mismatch"):
            with recorded(self.second,"smoke","original"):
                self.fail("A cached baseline must still enforce the engine lock")
        self.assertEqual(self.runs,[self.first.engine,self.first.engine])

    def test_failed_query_cannot_publish_new_cache(self):
        with self.assertRaisesRegex(ValueError,"changed during query"):
            with recorded(self.first,"smoke"):
                self.first.engine.write_bytes(b"replaced")
        self.first.engine.write_bytes(b"first")
        with recorded(self.first,"smoke") as (_,_,info):
            self.assertFalse(info["cached"])
