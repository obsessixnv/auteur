# 0064. Give the hosted tests separate time on a runner

**provisional, chosen unattended**

A Windows run stopped [at tick 17 of Topple](https://github.com/obsessixnv/auteur/actions/runs/49066762490/job/150930808615).
The score rule exceeded 250 ms while several other film tests
were drawing for over a minute. Prior runs also showed rare
timeouts in different rules during the standing and lobby tests.
No gameplay deadline has changed. Run one Rust test at a time
within the main CI test job. Tests that launch several clients,
workers or processes still do so. The job still has 60 minutes.
This controls one source of contention. It cannot guarantee the
runner will always schedule a rule in time.

An [Ubuntu job](https://github.com/obsessixnv/auteur/actions/runs/49069852631/job/150940627391)
failed while refreshing an unrelated Microsoft index. Both Linux
jobs need only Ubuntu packages for window and audio support.
The [install step](../../.github/linux-libraries.sh) uses Ubuntu's
signed index for both operations, with the older sources list as a
fallback. It changes no host configuration. A missing list or a
failed refresh stops the job.

Undo the scheduling choice by removing the test job's
`RUST_TEST_THREADS` setting. Undo the index selection by restoring
the two original apt commands in the workflow.
