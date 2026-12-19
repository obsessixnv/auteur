"""One source suit can appear twice with separate health, bones and attack edges."""
from pathlib import Path
import tempfile
import unittest

from authoring import combat
from authoring.combat import roster
from authoring.combat.test_motion import node

PIVOTS = """20.body static
20.shape ball .02
20.position 0 0 0
20.rotation 0 0 0 1
20.collision off
20.deform art/20.gltf 21
21.body static
21.shape ball .013
21.position 0 1 0
21.rotation 0 0 0 1
21.collision off
21.model art/blade21.gltf
"""


def pose(base):
    return [dict(id=base+i, position=dict(x=21, y=1+i, z=20),
                 rotation=dict(x=0, y=0, z=0, w=1)) for i in range(2)]


class Roster(unittest.TestCase):
    def test_numeric_paths_and_poses_preserved(self):
        changed = roster.place(PIVOTS, pose(20))
        self.assertIn("20.position 21 1 20\n", changed)
        second = roster.instance(PIVOTS, 20, pose(570))
        self.assertIn("570.deform art/20.gltf 571\n", second)
        self.assertIn("571.model art/blade21.gltf\n", second)
        self.assertIn("571.position 21 2 20\n", second)
        self.assertIn("value.cb570_health 0\n", second)
        self.assertNotIn("value.cb20_", second)

    def test_partial_poses_external_joints_and_collisions_are_refused(self):
        with self.assertRaisesRegex(ValueError, "before fitting"):
            roster.place(PIVOTS.replace("gltf 21", "gltf 21 90"), pose(20))
        for bad in [PIVOTS+"21.fade t\n", PIVOTS+"571.body static\n",
                    PIVOTS+"value.cb570_health 0\n", PIVOTS.replace("gltf 21", "gltf 22"),
                    PIVOTS.replace("21.body static", "21.body dynamic"),
                    PIVOTS.replace("20.collision off\n", "")]:
            with self.assertRaises(ValueError):
                roster.instance(bad, 20, pose(570))
        for parts in ([], pose(21), pose(20)[:1], pose(570)+pose(580), pose(570)*2):
            with self.assertRaises(ValueError):
                roster.instance(PIVOTS, 20, parts)
        parts = pose(570)
        parts[0]["rotation"]["x"] = float('inf')
        with self.assertRaises(ValueError):
            roster.instance(PIVOTS, 20, parts)

    def test_strike_history_spans_the_complete_roster_in_both_directions(self):
        source = PIVOTS + combat.declarations([20, 85])
        extra = roster.instance(source, 20, pose(570))
        lines = [line for line in (source + extra).splitlines() if line.startswith("value.")]
        self.assertCountEqual(lines, combat.declarations([20, 85, 570]).splitlines())
        self.assertIn("value.cb20_hit570 0", extra)
        self.assertIn("value.cb570_hit85 0", extra)
        with self.assertRaises(ValueError):
            roster.instance(source+"value.cb85_hit570 0\n", 20, pose(570))

    def test_real_shield_and_sword_remap_without_changing_original(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            combat.rules(folder)
            roster.rules(folder)
            with self.assertRaises(ValueError):
                roster.rules(folder)
            source = "\n".join((folder / f).read_text() for f in (*combat.FILES, "roster.ts"))
        source += "\n" + (combat.ROOT.parents[1] / "scenes/combat/sparring.ts").read_text()
        result = node("""
const actor = sparringActor(1), before = JSON.stringify(actor)
const copy = combatInstance(actor, 965, motionVec(2,5,11), 1.6, 18)
let refused = 0
for (const n of [0, 3, 17]) {
    try { combatInstance(actor,965,motionVec(),0,n) } catch { refused++ }
}
console.log(JSON.stringify([before===JSON.stringify(actor), copy.id,
    copy.moves[0].edges[0].body,copy.guard.surfaces[0].body,
    copy.hurt.map((z,i)=>z.body-actor.hurt[i].body),copy.spawn,refused]))
""", source)
        self.assertEqual(result[:4], [True, 965, 981, 982])
        self.assertTrue(result[4] and all(x == 765 for x in result[4]))
        self.assertEqual(result[5:], [dict(x=2, y=5, z=11), 3])
