# Inventory restarting every hour

Severity: high

Inventory pods were killed for running out of memory roughly once an hour from Saturday noon, and each restart dropped in-flight stock updates. A heap dump showed an in-memory cache of product records that never evicted anything, so it grew until the container hit its 2 GB limit.

Actions: capped the cache at 10,000 entries with LRU eviction, added a memory usage alert at 85% of the limit, and replayed the dropped updates.
