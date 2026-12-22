# Slow checkout pages

Severity: medium

From 09:30 to 11:10, checkout p95 latency rose from 350 ms to 2.4 s. No errors, just slow. A config change at 09:28 set the price cache TTL to 0 by mistake (it was meant to be 60), so every page load went to the pricing database.

Actions: set the TTL back to 60 seconds; added a config check that rejects a TTL of 0; added a latency alert at 1 s.
