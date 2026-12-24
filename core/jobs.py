"""Cooperative per-user locks shared across game projects."""

import os
import sys
import time
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def lock(resource, timeout=900):
    if os.name != "posix":
        raise ValueError("Shared job locks require a POSIX host")
    import fcntl

    if timeout < 0:
        raise ValueError("Timeout must be nonnegative")
    directory = Path.home() / ".cache" / "auteur" / "locks"
    directory.mkdir(parents=True, exist_ok=True)
    end = time.monotonic() + timeout
    with (directory / resource).open("a+") as stream:
        waiting = False
        while True:
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if not waiting:
                    print(f"Waiting for {resource}", file=sys.stderr)
                    waiting = True
                if time.monotonic() >= end:
                    raise ValueError(f"{resource} busy after {timeout} seconds")
                time.sleep(0.25)
        yield
