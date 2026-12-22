# Orders stuck in the queue

Severity: medium

Order confirmations stopped going out at 16:40 and the orders queue grew to 12,000 messages. One malformed message (a null customer id) made the consumer throw, and it retried that same message forever, blocking everything behind it.

Fix: moved the bad message to a dead-letter queue by hand; the backlog drained in 20 minutes. Changed the consumer to send a message to the dead-letter queue after 5 failed attempts.
