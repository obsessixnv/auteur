# 0071. Run the second Windows rendering check beside the main suite

**provisional, chosen unattended**

The [Windows suite at 8e5fee8](https://github.com/obsessixnv/auteur/actions/runs/49076107980/job/150960406894)
passed every test in the main Cargo invocation, including rendering.
The job hit 60 minutes during the second rendering invocation, after
10 minutes 49 seconds of that step. The [next Windows run](https://github.com/obsessixnv/auteur/actions/runs/49076523580/job/150961707827)
passed with 11 minutes 41 seconds of repeat rendering.

Keep the full suite on all three systems. Run the same separate Cargo
command with its adapter check in [one script](../../.github/rendering.sh).
On Windows the independent build job has already uploaded the tested
binary and trace after about 20 minutes. Use the rest of that job to
run the second rendering check in debug mode, in parallel with the
main test job. Linux and macOS continue to run it after the main
suite. All job limits, test selections, the one-thread setting for
software rendering and the rule deadlines stay the same.

Undo by running the script in the test job on all three systems and
removing the second call from the Windows build job.
