# 0053. Keep the Windows release measurements with the release build

**provisional, chosen unattended**

A [Windows test job](https://github.com/obsessixnv/auteur/actions/runs/49053410563/job/150887555152)
on `82514b4` finished all its regular tests and all 15 rendering
checks. At 02:42 UTC it began compiling the release program again
for T4. At 02:52 UTC the 60 minute job limit interrupted that build.
The final compilation line names the kernel. This timeout is separate
from the two processes which hung after their last answer.

Run the same T4, T5, isolated script benchmark and hash upload in the
existing Windows native build job. It has already compiled the release
program. Save the tested executable first. Keep the script benchmark in
its original debug profile with only the script package selected.
Preserve the 60 and 90 minute limits, package checks, test arguments,
artifact names, three operating systems and job count. The Linux and
macOS measurements stay on their original runners.

Undo in [the workflow](../../.github/workflows/ci.yml) by returning the
four Windows measurement steps to the test job as in `5b51135`.
