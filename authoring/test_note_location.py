import unittest

from .jump import locate_picture
from .note_location import orientation


def shots(*spans):
    rows=[]
    offset=0
    for start,end in spans:
        rows.append(dict(case="race",offset=offset,start=start,end=end))
        offset+=end-start+1
    return rows


class NoteLocation(unittest.TestCase):
    def test_change_in_multiple_and_reversed_shots(self):
        item=dict(picture=120,before="3",after="4")
        carry=dict(picture=122,before="4",after="4")
        note=dict(case="race",picture=125,frame=5,shot=2,
                  context=dict(history=dict(key="lamps",entries=[item,carry])))
        missing=orientation(note,shots((80,81),(122,125)))
        self.assertIn("frame 5 (00:00.083)",missing[0])
        self.assertIn("3 → 4 at source picture 120 (00:02.000), omitted",missing[1])
        self.assertIn("1 → 2 (00:00.033)",missing[2])
        reversed_cut=orientation(dict(note,frame=3,shot=1),shots((122,125),(80,81)))
        self.assertIn("reverse order",reversed_cut[2])
        repeated=orientation(dict(note,frame=8),shots((119,121),(120,125)))
        self.assertIn("frame 1 (00:00.017), 3 (00:00.050)",repeated[1])
        self.assertNotIn("omitted",repeated[1])

    def test_first_difference_is_separate_from_last_award(self):
        plan=shots((1,2),(4,6))
        note=dict(case="race",picture=6,frame=4,shot=2,
                  comparison=dict(first_state_difference=locate_picture(plan,"race",3)))
        summary=orientation(note,plan)
        self.assertIn("First state difference",summary[1])
        self.assertIn("Request history",summary[-1])
        note["context"]=dict(history=dict(key="score",entries=[dict(picture=5,before=None,after="100")]))
        summary=orientation(note,plan)
        self.assertIn("absent → 100",summary[1])
        self.assertIn("First state difference",summary[2])
