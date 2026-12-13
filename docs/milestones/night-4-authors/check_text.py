"""Test the binding scorer against real keyboard events and impossible packets."""
from pathlib import Path
import tempfile
from bindings import binding, terms
from studio import ROOT

def check(folder):
    (folder/"play.keys").write_text("a choose\n")
    # The existing menu fixture types ROX, Backspace, MAN and Enter.
    sample = ROOT/"games/menu/pointer.log"
    rows = [token for row in terms(sample) for token in row if token.startswith("+text_")]
    assert rows == ["+text_0=82","+text_1=79","+text_2=88","+text_0=-1",
                    "+text_0=77","+text_1=65","+text_2=78","+text_0=-2"]
    assert binding(folder, sample)[0]=={1}
    invalid=[
        "+text_0=-3", "+text_0=1114112", "+text_0=55296", "+text_0=57343",
        "+text_0=0", "+text_0=10", "+text_0=127", "+text_0=159",
        "+text_1=65", "+text_0=65 +text_2=66", "+text_0=-2 +text_1=65",
        "+text_0=65 +pointer_click", "+text_00=65",
        " ".join(f"+text_{i}=65" for i in range(17)),
    ]
    for line in invalid:
        (folder/"probe.log").write_text(f"1 1 {line}\n")
        try:
            binding(folder, "probe.log")
        except (ValueError, AssertionError):
            continue
        raise AssertionError(line)
    (folder/"probe.log").write_text("1 1 +text_0=32 +text_1=1114111 +text_2=-1 +text_3=-2\n")
    assert binding(folder,"probe.log")[0]=={1}
    print(f"menu typed controls, scalar endpoints and {len(invalid)} impossible packets checked")

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    with tempfile.TemporaryDirectory(dir=ROOT/"target") as folder:
        check(Path(folder))
