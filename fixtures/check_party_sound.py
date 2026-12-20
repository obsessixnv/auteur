"""Check both course-selection notes at the private ALSA output on Linux."""
from pathlib import Path
import tempfile
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1] / "scenes/sound"))
import check_play


def pitch(samples):
    # A shorter rise and release guard removes clicks and the silent
    # tail. Tub Club bends up, so compare two events from the same game.
    blocks = []
    for i in range(0,len(samples),441):
        if max(map(abs,samples[i:i+441])) > .005:
            if not blocks or i > blocks[-1][1]+4410:
                blocks.append([i,i])
            else:
                blocks[-1][1] = i
    assert len(blocks) == 2, blocks
    for start,end in blocks:
        part = samples[start+441:end]
        assert len(part) >= 3000
        upward = sum(x <= 0 < y for x,y in zip(part,part[1:]))
        yield round(upward*check_play.RATE / len(part))

if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for game in ("sundae","piggy","tub"):
        with tempfile.TemporaryDirectory(dir=Path("target").resolve()) as tmp:
            log = Path(tmp)/"listen.log"
            log.write_text("15 1 +left\n18 1 -left\n65 1 +right\n68 1 -right\n")
            d = Path("fixtures")/game
            check_play.ENGINE = ["target/debug/eng", "play",d/"game.world","--rules",d/"rules",
                                 "--inputs",log,"--for","120","--size","640x360","--pad","off"]
            low,high = pitch(check_play.capture(Path(tmp)))
            print(game, "left",low,"Hz right",high,"Hz",flush=True)
            assert 240 < low < 720 and 1.40 < high/low < 1.60
