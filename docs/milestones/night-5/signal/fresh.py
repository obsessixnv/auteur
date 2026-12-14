"""After grading the original 20, try a separate 20 unseen starts."""
from pathlib import Path
import sys
import takes
import score

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("The audit requires Python assertions")
    root=Path(sys.argv[1])
    takes.SEEDS=score.SEEDS=range(85031,85051)
    takes.run(root)
    score.grade(root)
