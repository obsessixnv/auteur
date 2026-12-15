"""Generate the yard from scratch and verify the crane and mission independently."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

if __package__:
    from .stress import CLI, LIMITS
else:
    from stress import CLI, LIMITS


class Breakwater(unittest.TestCase):
    def test_from_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            game=Path(tmp)/'storm shift'
            subprocess.run([sys.executable,'-B',Path(__file__).with_name('make.py'),game],
                           check=True,timeout=140)
            batch=subprocess.run([CLI,'batch',game,'--jobs','3'],text=True,
                                 capture_output=True,timeout=300)
            self.assertEqual(batch.returncode,0,batch.stderr+batch.stdout[:900])
            summary=json.loads(batch.stdout)
            self.assertTrue(summary['passed'])
            runs={r['case']:r for r in summary['reports']}
            expected=dict(clean=1,oblique=1,strike=1,reset=1,idle=0,overrun=2,timeout=3)
            self.assertEqual(set(runs),set(expected))
            for name,end in expected.items():
                peaks=runs[name]['peaks']
                self.assertEqual(peaks['end'],end,name)
                for k,limit in LIMITS.items():
                    self.assertLessEqual(peaks[k],limit,(name,k))
                if end==1:
                    self.assertGreaterEqual(peaks['cleared'],14)
                    self.assertGreater(peaks['snags'],0)
                    self.assertGreater(peaks['hits'],0)
                    self.assertLessEqual(peaks['danger'],.42)
            self.assertEqual(runs['clean']['peaks'],runs['oblique']['peaks'])
            self.assertEqual(runs['clean']['score'],runs['reset']['score'])
            self.assertEqual(runs['reset']['events'],['exit scene reset scene tick 90 local 0','won tick 831 local 741'])
            self.assertEqual(runs['idle']['peaks']['elapsed'],0)
            self.assertEqual(runs['timeout']['peaks']['elapsed'],1800)
            self.assertEqual(runs['timeout']['peaks']['cleared'],0)
            self.assertGreater(runs['overrun']['peaks']['danger'],.42)


if __name__=='__main__':
    unittest.main()
