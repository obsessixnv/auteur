"""Check the keyboard lesson without a window or encoder."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from authoring.project import create, digest, inventory, read, write_json
from authoring.trace import fingerprint
from starters.clocktower import lesson


class CarryLesson(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root=Path(temp.name)
        self.game=root/"small game"
        self.out=root/"lesson"
        create(self.game,"empty")
        self.take=self.game/"takes/demo.log"
        self.take.write_bytes(lesson.TAKE.read_bytes())
        manifest=read(self.game/"auteur.json")
        manifest["cases"]["four-keys"]=dict(inputs="takes/demo.log",ticks=11017,expect="won")
        write_json(self.game/"auteur.json",manifest)
        self.keys=self.game/"play.keys"
        self.keys.write_text("w forward\na left\ns back\nd right\ne grab\ne fire\ng hoist\n"
                             "up forward 2\nleft left 2\ndown back 2\nright right 2\n"
                             "enter grab 2\nenter fire 2\npad_south grab 2\npad_south fire 2\n")

    def test_paired_inputs_use_the_following_picture(self):
        events=lesson.changes(self.take,lesson.keyboard(self.keys))
        self.assertEqual(len(events),15)  # initial state plus 14 changes
        self.assertEqual([(e["frame"],e["tick"],e["picture"]) for e in events[:4]],
                         [(0,1618,1619),(181,1799,1800),(193,1811,1812),(360,1978,1979)])
        self.assertEqual(events[1]["press"],["g"])
        self.assertEqual(events[3]["press"],["e","enter"])
        self.assertEqual(events[4]["held"],["w","e","up","enter"])
        self.assertEqual(events[5]["release"],["w","up"])
        self.assertEqual(events[5]["held"],["e","enter"])
        self.assertEqual(events[6]["press"],["a","left"])
        self.assertEqual(events[-1]["release"],["e","enter"])
        self.assertEqual(max(len(e["held"]) for e in events),4)

    def test_cut_during_hold_and_partial_binding(self):
        keys=lesson.keyboard(self.keys)
        middle=lesson.changes(self.take,keys,2246,2376)
        self.assertEqual(len(middle),1)
        self.assertEqual(middle[0]["held"],["w","e","up","enter"])
        self.assertEqual(middle[0]["press"],[])
        edge,=lesson.changes(self.take,keys,2377,2377)
        self.assertEqual(edge["release"],["w","up"])
        self.take.write_text("1618 1 +grab\n")
        with self.assertRaisesRegex(ValueError,"exact keyboard"):
            lesson.changes(self.take,keys)

    def test_reject_drift_before_render(self):
        with patch.object(lesson,"reel",side_effect=AssertionError("unexpected render")):
            self.take.write_bytes(lesson.TAKE.read_bytes()+b"# edited\n")
            with self.assertRaisesRegex(ValueError,"four-keys"):
                lesson.lesson(self.game,self.out)
            self.take.write_bytes(lesson.TAKE.read_bytes())
            self.keys.write_text(self.keys.read_text().replace("w forward","w back"))
            with self.assertRaisesRegex(ValueError,"keyboard bindings"):
                lesson.lesson(self.game,self.out)
            self.assertFalse(self.out.exists())

    def test_atomic_publication_and_reuse(self):
        full=self.game.parent/"full"
        files=inventory(self.game)
        def render(game,shots,film,size,*,keep_frames,reuse):
            self.assertFalse(self.out.exists())
            self.assertEqual(shots,[dict(case="four-keys",start=1619,end=4109)])
            self.assertTrue(keep_frames)
            self.assertEqual((size,reuse),("960x540",full))
            film.mkdir()
            report=dict(width=960,height=540,pictures=2491,fps=60,kept_frames=True,
                        source=fingerprint(files),shots=[dict(inputs=digest(self.take))])
            write_json(film/"report.json",report)
            return report
        with patch.object(lesson,"reel",render):
            with patch.object(lesson,"page",side_effect=ValueError("page failed")):
                with self.assertRaisesRegex(ValueError,"page failed"):
                    lesson.lesson(self.game,self.out,full)
                self.assertFalse(self.out.exists())
            result=lesson.lesson(self.game,self.out,full)
            with self.assertRaisesRegex(ValueError,"Already exists"):
                lesson.lesson(self.game,self.out,full)
        self.assertEqual((result["pictures"],result["changes"],result["max_keys"]),(2491,14,4))
        page=(self.out/"index.html").read_text()
        payload=json.loads(page.split('id="data">',1)[1].split('</script>',1)[0])
        self.assertEqual(payload["receipt"],digest(self.out/"film/report.json"))
        self.assertEqual(payload["input_sha256"],digest(lesson.TAKE))
        self.assertEqual(payload["events"][3]["press"],["e","enter"])
        self.assertEqual(inventory(self.game),files)

    def test_embedded_data_stays_text(self):
        value="</script><img src=x>"
        html=lesson.page(dict(value=value))
        self.assertNotIn(value,html)
        self.assertEqual(json.loads(html.split('id="data">',1)[1].split('</script>',1)[0])["value"],value)
