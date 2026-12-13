"""Attack the checker in memory. Never write a replacement transcript."""
from pathlib import Path
import re
import unittest

import check

HERE = Path(__file__).parent


def change(text, pattern, replacement):
    result, count = re.subn(pattern, replacement, text, count=1, flags=re.MULTILINE)
    if count != 1 or result == text:
        raise AssertionError(f"mutation missed {pattern}")
    return result


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = (HERE / "hour.txt").read_text()
        cls.base = (HERE / "reference.txt").read_text()

    def test_complete_run(self):
        message = check.verify(self.data, self.base)
        self.assertIn("197711 with four clients, 845711 guest inputs", message)
        self.assertIn("61 checkpoints", message)

    def test_headers_and_clocks(self):
        start = self.data.splitlines()[0].split()[1]
        cases = [
            ("127[.]0[.]0[.]1:", "0.0.0.0:"),
            (r"^mode=hour", "mode=smoke"),
            (r"^minute=01 seconds=[0-9.]+", "minute=01 seconds=2.0"),
            (r"^minute=30 .*\n", ""),
            (r"^minute=12 .*\n", r"\g<0>\g<0>"),
            (r"^minute=58 (.*?tick=)\d+", r"minute=58 \g<1>216120"),
            (r"^(minute=01 .*max_gap_ms=)[0-9.]+", r"\g<1>2000.0"),
            (r"^(minute=01 .*max_gap_ms=)[0-9.]+", r"\g<1>0.0"),
            (r"^measured seconds=[0-9.]+", "measured seconds=3599.99"),
            (r"^end .*", "end " + start),
        ]
        for pattern, replacement in cases:
            with self.subTest(pattern=pattern, replacement=replacement):
                altered = change(self.data, pattern, replacement)
                with self.assertRaises(ValueError):
                    check.verify(altered, self.base)

    def test_roster_and_measurements(self):
        original = re.search(r"start seat=3 pid=(\d+)", self.data)[1]
        cases = [
            (r"^start seat=2 pid=\d+", "start seat=2 pid=" + original),
            (r"^return tick=760 seat=3 pid=\d+", "return tick=760 seat=3 pid=" + original),
            (r"^cut tick=", "leave tick="),
            (r"^leave tick=686", "leave tick=687"),
            (r"^return tick=760", "return tick=761"),
            (r"absent=73", "absent=72"),
            (r"remaining=\[2, 4, 5\]", "remaining=[2, 5]"),
            (r"^return .*\n", ""),
            (r"rss_KiB=\[\d+, ", "rss_KiB=["),
            (r"sum=\d+", "sum=0"),
            (r"views=\[\d+, ", "views=[0, "),
            (r"^(minute=01 .*travel_m=\[)[\d.]+", r"\g<1>0.0"),
            (r"^(minute=01 .*contacts=)\d+", r"\g<1>0"),
            (r"all_four=\d+", "all_four=216000"),
            (r"guest_inputs=\d+", "guest_inputs=864000"),
            (r"peak_sample_KiB=\d+", "peak_sample_KiB=1"),
        ]
        for pattern, replacement in cases:
            with self.subTest(pattern=pattern):
                altered = change(self.data, pattern, replacement)
                with self.assertRaises(ValueError):
                    check.verify(altered, self.base)

    def test_critic_changes_one_measurement_at_a_time(self):
        cases = [
            ("views=[3717,", "views=[3720,", "views delivered"),
            ("views=[3717,", "views=[3716,", "views delivered"),
            ("3717, 2954,", "3717, 2955,", "views delivered"),
            ("contacts=1940", "contacts=99999999999", "contact counts"),
            ("contacts=1940", "contacts=1941", "contact counts"),
            ("travel_m=[118.7", "travel_m=[9999999999.9", "per-ball travel"),
            ("travel_m=[118.7", "travel_m=[118.8", "per-ball travel"),
        ]
        for old, new, reason in cases:
            with self.subTest(replacement=new):
                self.assertEqual(self.data.count(old), 1)
                with self.assertRaisesRegex(ValueError, reason):
                    check.verify(self.data.replace(old, new), self.base)

    def test_reference_activity(self):
        raw = (HERE / "activity.txt").read_text()
        self.assertEqual(len(raw.splitlines()), 61)
        self.assertEqual(check.sha256(raw.encode()).hexdigest(), check.ACTIVITY[check.REFERENCE])

    def test_result_and_replay(self):
        cases = [
            (r"hash=\w+", "hash=0000000000000000"),
            (r"^seat=4 confirmed .*\n", ""),
            (r"^seat=5 confirmed final tick=\d+", "seat=5 confirmed final tick=216119"),
            ("outcome=complete", "outcome=unknown"),
            (r"^HOUR PASS.*\n", ""),
            (r"digest=\w+", "digest=0000000000000000"),
            ("tick 0 through", "tick 120 through"),
        ]
        for pattern, replacement in cases:
            with self.subTest(pattern=pattern):
                altered = change(self.data, pattern, replacement)
                with self.assertRaises(ValueError):
                    check.verify(altered, self.base)
        with self.assertRaises(ValueError):
            check.verify(self.data + "panic on exit\n", self.base)

    def test_two_matching_but_wrong_logs(self):
        original = re.search(r"reference tick=3720 hash=(\w+)", self.base)[1]
        bad = "0000000000000000"
        with self.assertRaisesRegex(ValueError, "independent trace"):
            check.verify(change(self.data, original, bad), change(self.base, original, bad))

    def test_relabelled_short_run_and_earlier_build(self):
        smoke = (HERE / "smoke.txt").read_text()
        header = "\n".join(self.data.splitlines()[:3]) + "\n"
        relabelled = smoke.replace("mode=smoke", "mode=hour").replace("SMOKE PASS", "HOUR PASS")
        with self.assertRaises(ValueError):
            check.verify(header + relabelled, self.base)
        earlier = HERE / "before"
        hour = (earlier / "hour.txt").read_text()
        baseline = (earlier / "reference.txt").read_text()
        with self.assertRaisesRegex(ValueError, "independent trace"):
            check.verify(hour, baseline)
        with self.assertRaisesRegex(ValueError, "reference at tick 3720"):
            check.verify(hour, self.base)
        # A coherent recording for the *old* simulation, if requested explicitly.
        message = check.verify(hour, baseline, reference_id=(
            "255812b1c5ee142c2d636241b6f4f81413a663504f89c428a5f3a5a2a137665e"
        ))
        self.assertIn("c2fd5c5f5cd42570", message)


if __name__ == "__main__":
    unittest.main()
