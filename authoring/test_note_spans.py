"""Source writes can be off screen even when the value persists across many cuts."""
import unittest

from .note_spans import value_spans


def shots(*cuts):
    plan=[]
    offset=0
    for case,start,end in cuts:
        plan.append(dict(case=case,start=start,end=end,offset=offset))
        offset+=end-start+1
    return plan


def history(*changes):
    entries=[]
    value=None
    for picture,after in changes:
        entries.append(dict(picture=picture,before=value,after=after))
        value=after
    return dict(key="lamps",value=value,entries=entries[-8:],truncated=len(entries)>8)


class NoteSpans(unittest.TestCase):
    def test_write_outside_film_and_unverified_ending(self):
        plan=shots(*[("lantern",a,b) for a,b in [(302,858),(2388,2793),(3630,3985),
                                                   (4450,4653),(6993,7310),(8848,9406)]])
        changes=history((0,"0"),(660,"0"),(1498,"0"),(3044,"0"),(3998,"0"),
                        (6528,"3"),(6618,"3"),(8625,"4"),(8639,"4"))
        report=value_spans(plan,"lantern",9166,changes)
        self.assertEqual(report["frames_with_selected_value"],319)
        self.assertEqual(report["ranges"][-1],dict(shot=6,first_frame=1841,last_frame=2159,
                         first_picture=8848,last_picture=9166,value="4"))
        self.assertEqual(report["unknown_after_picture"],240)
        # 660 is the first retained entry. Its before value proves 659 only.
        self.assertEqual(report["unknown_before_history"],357)
        self.assertEqual(report["known_frames"],2400-357-240)
        self.assertEqual([r["value"] for r in report["ranges"]],["0","0","0","0","3","4"])

    def test_repeated_reordered_and_other_cases(self):
        plan=shots(("a",5,7),("a",1,3),("b",1,2),("a",2,4),("a",4,4))
        report=value_spans(plan,"a",4,history((0,"0"),(2,"1"),(3,"1")))
        self.assertEqual([(r["shot"],r["first_frame"],r["last_frame"],r["value"])
                          for r in report["ranges"]],[(2,3,3,"0"),(2,4,5,"1"),(4,8,10,"1"),(5,11,11,"1")])
        self.assertEqual(report["frames_with_selected_value"],6)
        self.assertEqual(report["known_frames"],7)
        self.assertEqual(report["unknown_after_picture"],3)

    def test_missing_value_known_on_both_sides_of_visit(self):
        plan=shots(("a",0,10))
        report=value_spans(plan,"a",7,history((2,"1"),(4,None)))
        self.assertEqual([(r["first_frame"],r["last_frame"],r["value"])
                          for r in report["ranges"]],[(0,1,None),(2,3,"1"),(4,7,None)])
        self.assertEqual(report["frames_with_selected_value"],6)
        self.assertEqual(report["unknown_after_picture"],3)
        self.assertEqual(report["unknown_before_history"],0)

    def test_last_ranges_retained_and_totals_unclipped(self):
        plan=shots(*[("a",0,0)]*13)
        report=value_spans(plan,"a",0,history((0,"0")),limit=2)
        self.assertEqual([r["shot"] for r in report["ranges"]],[12,13])
        self.assertEqual(report["total"],13)
        self.assertTrue(report["truncated"])
        self.assertEqual(report["frames_with_selected_value"],13)
        with self.assertRaises(ValueError):
            value_spans(plan,"a",0,history((0,"0")),limit=0)

    def test_unknown_ranges_are_counted_even_if_no_writes_appear(self):
        plan=shots(("a",0,2),("a",16,18))
        changes=history(*[(t,str(t)) for t in range(6,15)])
        report=value_spans(plan,"a",15,changes)
        self.assertEqual(report["ranges"],[])
        self.assertEqual(report["known_frames"],0)
        self.assertEqual((report["unknown_before_history"],report["unknown_after_picture"]),(3,3))
        with self.assertRaises(ValueError):
            value_spans(plan,"a",12,changes)
