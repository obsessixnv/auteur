"""Check that manual play supplies the demo loads and leaves movement to the player."""
from pathlib import Path


def main():
    root = Path("scenes/body/summit/shove")
    lines = (root / "play.log").read_bytes().splitlines(keepends=True)
    loads = b"".join(row for row in lines
                     if row.strip() and not row.lstrip().startswith(b"#") and row.split()[1] != b"1")
    if loads != (root / "push.log").read_bytes():
        raise ValueError("push.log differs from play.log with stream 1 removed")
    expected = (b"172 2 +force_x=100\n187 2 -force_x\n"
                b"398 2 +force_x=-100\n413 2 -force_x\n")
    if loads != expected:
        raise ValueError("expected two opposite 15-tick chest loads on stream 2")
    print("push.log matches the two demo loads, no player 1 commands")


if __name__ == "__main__":
    main()
