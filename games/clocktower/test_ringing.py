"""Run the Clocktower cue transitions in a temporary game on the native engine."""
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"auteur"


class Ringing(unittest.TestCase):
    def test_prompts(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)/"Chimes"
            subprocess.run([CLI,"new",folder,"--template","empty"],check=True,capture_output=True)
            source=(HERE/"guidance.ts").read_text()
            (folder/"rules/main.ts").write_text(source+"""
// Footwork and the freight stage supply these functions in the full project.
declare function mix(a:number,b:number,r:number):number;
declare function observePost(w:World):number;
declare function rescueHint(w:World,hint:string):string;
rule("check", w => {
  if(w.tick)return;
  function expect(actual:string, text:string) {
    if(actual!==text)throw new Error(actual+" instead of "+text);
  }
  expect(ringAward(1,6).caption,"DELIVERY +100   6 CALLS +60");
  expect(String(ringAward(1,6).total-3),"157");
  expect(ringScore(0), "ONE TAP PER KEY ON GO  MISS -1 POINT");
  expect(ringScore(1), "ONE TAP PER KEY ON GO  1 MISS -1");
  expect(ringScore(1,159), "HOME  159/160   1 MISS -1 PT");
  expect(ringScore(2,158), "HOME  158/160   2 MISSES -2 PTS");
  expect(ringScore(0,160), "HOME  160/160   PERFECT");
  expect(ringCue(0,1,76,0,0,0), "1/6   NO TAP   WAIT TO RETRY");
  expect(ringCue(0,1,2,0,0,0), "1/6   WAIT   NEXT E");
  expect(ringCue(1,2,43,0,0,1), "2/6   WAIT   NEXT ENTER");
  expect(ringCue(1,2,44,0,0,1), "2/6   GO   ENTER");
  expect(ringCue(2,3,43,0,0,1), "3/6   WAIT   NEXT E + ENTER");
  // A tap on local tick 134 is one tick early in bar two. Its animation
  // is already running when the player next checks the prompt.
  expect(ringCue(1,2,45,0,2,1,ringEarly(135,45,134)), "2/6   TOO EARLY   WAIT");
  expect(ringCue(1,2,85,0,2,-1,ringEarly(175,45,134)), "2/6   TOO EARLY   WAIT");
  expect(ringCue(1,2,50,0,2,1,ringEarly(140,45,135)), "2/6   MISS   WAIT TO RETRY");
  expect(String(ringEarly(135,90,-999)), "true");
  expect(String(ringEarly(180,45,134)), "false");
  expect(ringCue(0,1,3,2,0,0), "1/6   TOO EARLY   WAIT");
  expect(ringCue(0,1,48,2,0,0), "1/6   MISS   WAIT TO RETRY");
  expect(ringCue(0,1,57,0,0,0), "1/6   GO   E");
  expect(ringCue(0,1,60,1,0,0), "1/6   HIT   WAIT");
  expect(ringCue(0,1,61,2,0,0), "1/6   MISS   WAIT TO RETRY");
  expect(ringCue(1,2,79,1,0,1), "1/6   GOOD   WAIT");
  expect(ringCue(1,2,45,0,0,1), "2/6   GO   ENTER");
  expect(ringCue(1,2,48,1,0,1), "2/6   MISS   WAIT TO RETRY");
  expect(ringCue(2,3,50,0,0,1), "3/6   GO   E + ENTER");
  expect(ringCue(2,3,52,1,0,1), "3/6   GO   ENTER");
  expect(ringCue(2,3,52,0,1,1), "3/6   GO   E");
  expect(ringCue(5,3,73,0,0,1), "6/6   GO   E + ENTER");
  expect(ringCue(5,3,74,0,0,1), "6/6   GO  HOLD E + ENTER  1 TICK");
  expect(ringCue(5,3,74,1,0,1), "6/6   GO  HOLD ENTER  1 TICK");
  expect(ringCue(5,3,75,0,0,1), "6/6   NO TAP   WAIT TO RETRY");
  expect(ringCue(5,3,76,2,2,1,false,true), "6/6   LATE TAP   WAIT TO RETRY");
  expect(ringCue(5,3,77,2,2,-1,false,true), "6/6   LATE TAP   WAIT TO RETRY");
  expect(ringCue(2,3,75,1,1,1), "3/6   HIT   WAIT");
  expect(ringCue(2,3,76,1,0,1), "3/6   MISS   WAIT TO RETRY");
});
""")
            subprocess.run([CLI,"check",folder],check=True,stdout=subprocess.DEVNULL,timeout=60)


if __name__=="__main__":
    unittest.main()
