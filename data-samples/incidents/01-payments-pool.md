# Payments failing after Tuesday deploy

Severity: high

At 14:05 payments started returning 500s on about 40% of charge requests, right after the 14:00 deploy. Logs showed "timeout waiting for connection from pool" on every failing request. The deploy had raised the worker count from 8 to 32, but the database pool stayed at 10 connections, so workers queued for a connection until they timed out.

Root cause: the connection pool was far smaller than the new worker count.

What we did: rolled back the deploy at 14:22, which cleared the errors. Raised the pool size to 40 and redeployed on Wednesday. Added an alert on pool wait time.
