# Nightly inventory sync failed

Severity: low

The 02:00 inventory sync job exited with code 1 and the stock counts were a day old until we reran it by hand at 08:15. The job's log stops without an error message. We don't know why yet; it's still being looked into.

Actions: reran the job manually; added an alert when the job exits non-zero.
