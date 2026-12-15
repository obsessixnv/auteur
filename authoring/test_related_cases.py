from types import SimpleNamespace
import unittest

from .related_cases import related_cases


def route(*checks,ticks=60,expect="won",require=(),stage=None):
    return dict(checks={name:"Why "+name for name in checks},ticks=ticks,expect=expect,
                require=list(require),stage=stage)


class RelatedCases(unittest.TestCase):
    def test_prefer_specific_check_with_distinct_conditions(self):
        cases=dict(clean=route("start","ride","deliver","clean"),
                   other=route("start","ride","bells"),
                   recovery=route("start","deliver","snag","recover",ticks=70),
                   shorter=route("start","deliver","snag","recover",ticks=30),
                   stage=route("start","deliver","clean",stage="mill"),
                   same=route("start","ride","deliver","clean",ticks=90),
                   independent=route("fly"))
        guide=related_cases(SimpleNamespace(cases=cases),"clean")
        self.assertEqual(guide["total_conditions"],2)
        first,last=guide["alternatives"]
        self.assertEqual(first["case"],"recovery")
        self.assertEqual(first["shared"],["deliver","start"])
        self.assertEqual(first["other_checks"],{"recover":"Why recover","snag":"Why snag"})
        self.assertEqual(last["case"],"other")

    def test_exit_and_subset_can_explain_the_difference(self):
        cases=dict(clean=route("board","light"),retry=route("board","light",require=["exit box restart box tick 65"]),
                   later=route("board","light",ticks=120,require=["exit box restart box tick 75"]),
                   empty=route(),loss=route("board",expect="lost"),stall=route("board",expect="unfinished"),
                   extra=route("board","dark",expect="lost"))
        game=SimpleNamespace(cases=cases)
        self.assertIsNone(related_cases(game,"empty"))
        guide=related_cases(game,"clean")
        self.assertEqual(guide["total_conditions"],4)
        self.assertEqual(len(guide["alternatives"]),3)
        row=guide["alternatives"][0]
        self.assertEqual((row["case"],row["extra_exits"]),("retry",["exit box restart box"]))
        self.assertIsNone(related_cases(SimpleNamespace(cases=dict(clean=cases["clean"])),"clean"))
